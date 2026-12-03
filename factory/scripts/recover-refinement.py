"""Owner-only retirement of a failed, unpublished refinement lease; default is read-only.

Never resets n8n control, changes GitHub, replays a request or grants task approval.
"""
import argparse
import inspect
import json
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[2]


def recover(policy, metadata, issue, previous, current, owner_record, apply=False):
    import json
    import subprocess
    import uuid
    from factory_runner.contracts import canonical, digest
    from factory_runner.github_broker import Forbidden

    def require(ok, message):
        if not ok:
            raise Forbidden(message)

    require(isinstance(owner_record, str) and 1 <= len(owner_record.strip()) <= 512,
            'Explicit bounded owner recovery record required')
    require(previous != current and previous.isdigit() and current.isdigit(), 'Distinct exact failed executions required')
    require(not metadata['writers'] and len(metadata['workflows']) == 4 and
            all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows']),
            'Deactivate all four workflows; no active writers permitted')
    require({str(e['id']): e['status'] for e in metadata['failed']} == {previous: 'error', current: 'error'},
            'Both exact executions must have failed')
    rows = metadata['rows']
    require(len(rows) == 1 and rows[0]['key'] == 'global' and rows[0]['busy'] == 1 and
            rows[0]['execution_id'] == current and rows[0]['issue_number'] == issue,
            'Retain the current held n8n row until lease recovery finishes')
    slot = policy.ledger.slot()
    require(not slot['attempt_id'] and not slot['hold_reason'], 'Empty unheld coding slot required')
    key = policy.repository + ':' + str(issue)
    old_id, current_id = 'refine:' + previous, 'refine:' + current
    lease = policy._latest('broker_guard_lease', key)
    require(lease == {'owner': old_id, 'state': 'active'}, 'Exact unresolved previous lease required')
    guard = policy._latest('broker_guard', old_id)
    require(guard and guard['kind'] == 'refine' and not policy._latest('broker_guard', current_id),
            'Only the previous execution may own a refinement plan')
    with policy.transport.bounded(__import__('time').monotonic() + 8):
        snapshot = policy._snapshot(issue)
    require(not any(c.get('body', '').startswith('<!-- factory:') for c in snapshot['comments']),
            'Unpublished first refinement only; published history requires separate reconciliation')
    request = {'contract_version': 2, 'request_id': str(uuid.uuid4()), 'repository': policy.repository,
               'operation': 'add_state', 'arguments': {'issue_number': issue, 'from_state': 'Ideas', 'to_state': 'Refining'},
               'effect': {'guard_execution_id': current_id, 'source_digest': guard['source_digest']}}
    data = {'owner_id': policy.owner_id, 'repository': policy.repository, 'request': request,
            'snapshot': snapshot, 'attempt': None, 'effect_kind': None, 'guard': None, 'tracked_attempt': None}
    from factory_runner.contracts import MAX_BODY
    raw = canonical(data).encode()
    require(len(raw) <= MAX_BODY, 'Bounded source required')
    result = subprocess.run([policy.node, str(policy.script)], input=raw, capture_output=True, timeout=3,
                            env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG': 'C.UTF-8'})
    require(result.returncode == 0 and len(result.stdout) <= MAX_BODY and
            json.loads(result.stdout).get('allowed') is True, 'Issue must be Ideas with unchanged independently verified source')
    with policy.ledger.tx() as c:
        require(policy._latest('broker_guard_lease', key) == lease, 'Lease changed during recovery')
        slot = dict(c.execute('SELECT * FROM reservation WHERE id=1').fetchone())
        require(not slot['attempt_id'] and not slot['hold_reason'], 'Coding slot changed during recovery')
        latest = {}
        for row in c.execute("SELECT identity,body FROM advanced_events WHERE kind='broker_request' ORDER BY sequence"):
            latest[row['identity']] = json.loads(row['body'])
        relevant = [r for r in latest.values() if (r.get('effect') or {}).get('guard_execution_id') in (old_id, current_id)]
        require(relevant and all(r['state'] in ('confirmed', 'definitive_failure') for r in relevant),
                'Unknown or pending broker effects require exact reconciliation')
        confirmed = [r for r in relevant if r['state'] == 'confirmed']
        require(len(confirmed) == 2 and {r['operation'] for r in confirmed} == {'add_state', 'remove_state'} and
                all(r['effect']['guard_execution_id'] == old_id for r in confirmed),
                'Only the previous confirmed entry label pair may have occurred')
        for receipt in confirmed:
            row = c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent' AND identity=? ORDER BY sequence DESC LIMIT 1",
                            (receipt['request_id'],)).fetchone()
            intent = json.loads(row[0])['request'] if row else None
            require(intent and digest(intent) == receipt['request_hash'] and
                    intent['arguments'] == {'issue_number': issue, 'from_state': 'Ideas', 'to_state': 'Refining'},
                    'Exact confirmed entry intents required')
        proof = {'previous_execution': previous, 'failed_execution': current, 'issue_number': issue,
                 'owner_record': owner_record.strip(), 'source_digest': guard['source_digest'],
                 'confirmed_requests': sorted(r['request_id'] for r in confirmed), 'snapshot_sha256': digest(snapshot)}
        if apply:
            policy._event(c, 'broker_guard_recovery', key, proof)
            policy._event(c, 'broker_guard', old_id, {'kind': 'retired', 'source_digest': guard['source_digest'], 'recovery': proof})
            policy._event(c, 'broker_guard_lease', key, {'owner': old_id, 'state': 'abandoned'})
    return {'verified': True, 'lease_retired': bool(apply), 'issue_number': issue,
            'n8n_guard_changed': False, 'github_write_attempted': False, 'workflow_replayed': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--issue', type=int, required=True)
    p.add_argument('--previous-execution', required=True)
    p.add_argument('--failed-execution', required=True)
    p.add_argument('--owner-record', required=True)
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    v = json.loads((REPO/'factory/local/operational/current.json').read_bytes())
    subprocess.run(['python3', str(REPO/'factory/scripts/compose-operational.py'), 'status'], check=True, stdout=subprocess.DEVNULL)
    c = ['docker', '--context', 'factory-isolated', 'compose', '--env-file', v['compose_env'], '-p', v['project']]
    for name in ('compose.yaml', 'compose.advanced.yaml', 'compose.operational.yaml'):
        c += ['-f', str(REPO/'factory'/name)]
    table = v['control_table_id']
    if not table.isalnum() or not all(x.isdigit() for x in (a.previous_execution, a.failed_execution)):
        p.error('Exact table and numeric execution identities required')
    js = "const {DatabaseSync}=require('node:sqlite');const d=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:d.prepare('SELECT id,active,activeVersionId FROM workflow_entity').all(),rows:d.prepare('SELECT key,busy,execution_id,issue_number FROM data_table_user_" + table + "').all(),writers:d.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all(),failed:d.prepare('SELECT id,status FROM execution_entity WHERE id IN (?,?)').all(" + json.dumps(a.previous_execution) + ',' + json.dumps(a.failed_execution) + ")}));d.close()"
    meta = json.loads(subprocess.run(c+['exec','-T','n8n','node','-e',js],check=True,capture_output=True,text=True,timeout=20).stdout)
    if {w['id'] for w in meta['workflows']} != set(v['workflow_ids'].values()):
        raise ValueError('Exact operational workflow set required')
    payload = json.dumps([meta, a.issue, a.previous_execution, a.failed_execution, a.owner_record, a.apply])
    code = inspect.getsource(recover) + "\n" + '''
from factory_runner.config import AdvancedConfig
from factory_runner.ledger import Ledger
from factory_runner.state_fence import attach
from factory_runner.github_broker import GitHubTransport
from factory_runner.broker_policy import BrokerPolicy
import json
c=AdvancedConfig.load('/run/factory/runner.toml')
l=Ledger(c.paths['ledger']);attach(l,c)
p=BrokerPolicy(l,c.repository,c.owner_id,GitHubTransport(c.repository,c.credentials['github_orchestrator']))
print(json.dumps(recover(p,*json.loads(''' + repr(payload) + '''))))
'''
    result = subprocess.run(c+['exec','-T','runner','python','-c',code],capture_output=True,text=True,timeout=30)
    if result.returncode:
        raise SystemExit((result.stderr.strip().splitlines() or ['Recovery refused'])[ -1 ][:512])
    print(result.stdout.strip())


if __name__ == '__main__':
    main()
