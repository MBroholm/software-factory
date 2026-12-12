"""Stopped, owner-invoked device-only ledger recovery; never a startup reset.

Executed in the existing runner image by setup.recovery. Planning opens retained
state read-only. Apply holds the deployment lease and uses ordinary acceptance.
"""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace
import uuid

from factory_runner.config import Config, private
from factory_runner.contracts import digest
from factory_runner.ledger import Conflict, Ledger
from factory_runner.lifecycle import pause
from factory_runner.ownership import (
    DeploymentOwnership, accept_deployment, assert_quiescent,
    ledger_identity, lock_identity, package_identity,
)
from factory_runner.state_fence import StateFence, history_hash
from factory_runner.state_validation import validate_database


def inspect_ledger(config):
    """Require exact accepted history and inode; only device fields may differ."""
    path = config.paths['ledger']
    private(path)
    validate_database(path)
    ledger = SimpleNamespace(path=str(path))
    identity = ledger_identity(ledger)
    lock = lock_identity(config)
    fence = StateFence(ledger, config)._read()
    if fence is None or fence['pending'] is not None:
        raise Conflict('Existing history fence with no pending write required')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('BEGIN')
        assert_quiescent(db, require_paused=False)
        paused = bool(db.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])
        current = history_hash(db)
        accepted = [json.loads(r[0]) for r in db.execute(
            "SELECT body FROM advanced_events WHERE kind='lifecycle' ORDER BY sequence")]
    accepted = [a for a in accepted if a.get('operation') == 'accept-deployment']
    if not accepted:
        raise Conflict('Existing owner acceptance required; recovery cannot initialize it')
    accepted = accepted[-1]
    if (current != fence['history_hash']
            or accepted['ledger_identity'] != fence['ledger_identity']
            or accepted['lineage_id'] != fence['lineage_id']
            or accepted['deployment_id'] != config.deployment_id
            or accepted['package_hash'] != package_identity(config)):
        raise Conflict('Exact accepted package and retained history required')
    if identity['inode'] != fence['ledger_identity']['inode']:
        raise Conflict('Ledger inode changed; device-only recovery refused')
    if {k: v for k, v in lock.items() if k != 'device'} != {
            k: v for k, v in accepted['lock_identity'].items() if k != 'device'}:
        raise Conflict('Ownership record changed; device-only recovery refused')
    if (ledger_identity(ledger) != identity or lock_identity(config) != lock
            or StateFence(ledger, config)._read() != fence):
        raise Conflict('Ledger ownership changed during inspection')
    snapshot = {'fence': fence, 'acceptance': accepted, 'ledger_identity': identity,
                'lock_identity': lock, 'history_hash': current}
    changed = (identity != fence['ledger_identity'] or lock != accepted['lock_identity'])
    return {'device_reacceptance_required': changed, 'paused': paused,
            'before_identity': fence['ledger_identity'], 'current_identity': identity,
            'snapshot_sha256': digest(snapshot), 'snapshot': snapshot}


def recover_ledger(config, expected_snapshot, owner_record):
    """No history is discarded; failed/partial acceptance stays auditable."""
    if not isinstance(owner_record, str) or not 1 <= len(owner_record.strip()) <= 512:
        raise ValueError('Explicit bounded owner recovery record required')
    with DeploymentOwnership(config) as ownership:
        before = inspect_ledger(config)
        if before['snapshot_sha256'] != expected_snapshot:
            raise Conflict('Ledger recovery plan changed; inspect again before apply')
        ledger = Ledger(config.paths['ledger'])
        # The serving runner is stopped and no work/effects remain. Pause only
        # control metadata; this does not change or reset historical task facts.
        pause(ledger)
        audit = None
        if before['device_reacceptance_required']:
            audit = Path(config.ownership_file).parent / ('.device-reaccept-' + uuid.uuid4().hex + '.json')
            from factory.setup.recovery import save
            save(audit, {'before': before, 'owner_record': owner_record.strip(),
                         'recorded_at': time.time(),
                         'operation': 'stopped-device-only-ledger-reacceptance'})
            directory = os.open(audit.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            # Refuse races after audit creation as well as between plan/apply.
            if inspect_ledger(config)['snapshot_sha256'] != expected_snapshot:
                raise Conflict('Ledger changed after audit; recovery stopped')
            proof = {'source_manifest_sha256': digest({
                'package_hash': package_identity(config),
                'planned_snapshot': expected_snapshot}),
                'workers_stopped': True, 'launch_path_disabled': True,
                'owner_reference': owner_record.strip()}
            accept_deployment(ledger, config, proof, owner_record, ownership=ownership)
        after = inspect_ledger(config)
        if (after['snapshot']['history_hash'] != before['snapshot']['history_hash']
                or after['device_reacceptance_required'] or not after['paused']):
            raise Conflict('Paused exact-history recovery not confirmed')
        return {'device_reaccepted': audit is not None,
                'audit': str(audit) if audit else None, 'paused': True,
                'history_unchanged': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default='/run/factory/runner.toml')
    parser.add_argument('--deployment-id', required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected-snapshot')
    parser.add_argument('--owner-record', default='Owner requested existing ledger recovery')
    args = parser.parse_args()
    config = Config.load(args.config)
    if config.deployment_id != args.deployment_id:
        raise ValueError('Exact recovery deployment required')
    if args.apply:
        result = recover_ledger(config, args.expected_snapshot, args.owner_record)
    else:
        result = {k: v for k, v in inspect_ledger(config).items() if k != 'snapshot'}
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main()
    except (Conflict, ValueError) as error:
        raise SystemExit('Ledger recovery stopped: ' + str(error)) from None
