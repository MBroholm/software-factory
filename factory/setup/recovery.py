"""Owner-invoked recovery of the existing Compose workspace filesystem.

No formatting, quota creation, job release, workflow writes or history reset.
The ordinary runner still decides readiness after the paused restart.
"""
import argparse
from contextlib import closing
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import uuid

REPO = Path(__file__).resolve().parents[2]
ROOT = Path('/var/lib/software-factory/workspaces')
IMAGE = ROOT.parent / 'filesystem.img'


def run(argv, *, timeout=60):
    return subprocess.check_output(list(map(str, argv)), cwd=REPO, text=True, timeout=timeout)


def private_json(path):
    path = Path(path)
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Recovery requires original real paths, not symlinks')
    st = path.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077 or st.st_size > 1024 * 1024:
        raise ValueError('Recovery requires original private owner metadata')
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def mount_state(root, image, command=run):
    result = json.loads(command(['findmnt', '--json', '--target', root, '--output', 'TARGET,FSTYPE,SOURCE,OPTIONS']))
    mounts = result['filesystems']
    if len(mounts) != 1:
        raise ValueError('Unambiguous workspace mount required')
    mount = mounts[0]
    if mount['target'] != str(root):
        return {'mounted': False}
    loops = json.loads(command(['losetup', '--list', '--json', '--output', 'NAME', '--associated', image]))['loopdevices']
    if (mount['fstype'] != 'btrfs' or mount['source'].split('[', 1)[0] not in {x['name'] for x in loops}
            or not {'rw', 'nosuid', 'nodev'} <= set(mount['options'].split(','))):
        raise ValueError('Exact original writable loop-backed btrfs mount required')
    return {'mounted': True}


def quiescent(root):
    """Inspect persisted state without opening a writable ledger or resetting it."""
    def connect(path):
        return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    with closing(connect(root / 'runner-state/ledger.sqlite3')) as c:
        if any(c.execute('SELECT attempt_id,hold_reason FROM reservation WHERE id=1').fetchone()):
            raise ValueError('Runner slot is occupied or held; inspect the original task first')
        if c.execute("SELECT 1 FROM attempts WHERE status!='released' LIMIT 1").fetchone():
            raise ValueError('Unreleased attempts require ordinary collection or reconciliation')
        if c.execute("SELECT 1 FROM effects WHERE status!='confirmed' LIMIT 1").fetchone():
            raise ValueError('Unresolved task effects require readback before recovery')
        effects = set(); latest = {}
        for kind, identity, body in c.execute("SELECT kind,identity,body FROM advanced_events WHERE kind IN ('broker_effect','broker_request') ORDER BY sequence"):
            value = json.loads(body)
            if kind == 'broker_effect': effects.add(value['request_id'])
            else: latest[identity] = value['state']
        if any(latest.get(id) not in ('confirmed', 'definitive_failure') for id in effects):
            raise ValueError('Unresolved GitHub writes require readback before recovery')
    with closing(connect(root / 'executor-state/registry.sqlite3')) as c:
        for (body,) in c.execute('SELECT body FROM jobs'):
            job = json.loads(body)
            proof = job.get('stopped_proof') if job['state'] == 'stopped' else job.get('not_started_proof') if job['state'] == 'not_started' else None
            if not proof or proof.get('execution') != job['execution'] or job.get('output_hold'):
                raise ValueError('A job lacks reconciled stopped evidence; inspect it first')


def workflow_check(deployment, command=run):
    table = deployment['control_table_id']
    if not re.fullmatch('[A-Za-z0-9]+', table): raise ValueError('Typed control table required')
    code = """const {DatabaseSync}=require('node:sqlite');const d=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:d.prepare('SELECT id,active,activeVersionId FROM workflow_entity').all(),guard:d.prepare('SELECT key,busy FROM data_table_user_TABLE').all(),active:d.prepare("SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')").all()}));""".replace('TABLE', table)
    result = json.loads(command(['docker', '--context', 'factory-isolated', 'exec', deployment['project'] + '-n8n-1', 'node', '-e', code]))
    if (set(x['id'] for x in result['workflows']) != set(deployment['workflow_ids'].values())
            or any(x['active'] or x['activeVersionId'] for x in result['workflows'])
            or result['active'] or len(result['guard']) != 1
            or result['guard'][0]['key'] != 'global' or result['guard'][0]['busy']):
        raise ValueError('Owner must unpublish all four workflows; executions must finish and the guard must be free')
    running = command(['docker', '--context', 'factory-isolated', 'ps', '-q', '--filter',
                       'label=factory.deployment=' + deployment['deployment_id']]).strip()
    if running:
        raise ValueError('Live task containers remain; inspect their stopped state first')


def validate_slots(root, deployment, command=run):
    marker = private_json(root / '.deployment.json')
    original = private_json(root / '.provisioning.json')['plan']
    if (marker['deployment_id'] != deployment or original['deployment_id'] != deployment
            or original['storage_root'] != str(root) or original['image'] != str(root.parent / 'filesystem.img')
            or original['uid'] != os.getuid()):
        raise ValueError('Original provisioning/deployment identity required')
    slots = marker['slots']
    for path in (root, root / '.pool'):
        st = path.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError('Original private real quota directories required')
    if not 1 <= len(slots) <= 256 or set(p.name for p in (root / '.pool').iterdir()) != set(slots):
        raise ValueError('All original slots must be present in the pool; occupied or missing slots are retained')
    changes = []
    for name, old in sorted(slots.items()):
        if not re.fullmatch('slot-[0-9]{4}', name): raise ValueError('Typed slot name required')
        path = root / '.pool' / name
        st = path.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077 or any(path.iterdir()):
            raise ValueError('Original private empty quota slots required')
        if (old['driver'] != 'btrfs-qgroup' or st.st_ino != old['inode']
                or old['quota_id'] != '0/' + command(['btrfs', 'inspect-internal', 'rootid', path]).strip()
                or type(old['limit_bytes']) != int or not 1024 <= old['limit_bytes'] <= 64 * 1024**2):
            raise ValueError('Quota subvolume/inode changed; device-only recovery refused')
        if st.st_dev != old['device']: changes.append(name)
    return marker, changes


def save(path, value):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as stream:
        stream.write(json.dumps(value, sort_keys=True) + '\n'); stream.flush(); os.fsync(stream.fileno())


def rebind_slots(root, deployment, owner_record, command=run):
    """Only changed device receipts are refreshed; all original values are audited."""
    fd = os.open(root / '.pool.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        st = os.fstat(fd)
        if st.st_uid != os.getuid() or st.st_mode & 0o077 or not stat.S_ISREG(st.st_mode):
            raise ValueError('Private owner pool lock required')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before, changes = validate_slots(root, deployment, command)
        if not changes: return {'changed_slots': 0, 'audit': None}
        after = json.loads(json.dumps(before)); proofs = []
        for name in changes:
            old = before['slots'][name]; path = root / '.pool' / name
            proof = json.loads(command([sys.executable, '-I', REPO / 'factory/executor/quota_probe.py', path, old['limit_bytes']]))
            if proof.get('quota_denial') != 'EDQUOT' or any(path.iterdir()): raise ValueError('Kernel quota proof failed; receipts retained')
            quota = {k: v for k, v in old.items() if k != 'owner_receipt_hash'}; quota['device'] = path.stat().st_dev
            receipt = {'operation': 'owner-stopped-remount', 'slot': name, 'quota': quota, 'kernel_probe': proof,
                       'prior_owner_receipt_hash': old['owner_receipt_hash'], 'owner_record': owner_record}
            proofs.append(receipt); after['slots'][name] = {**quota, 'owner_receipt_hash': digest(receipt)}
        current, current_changes = validate_slots(root, deployment, command)
        if current != before or current_changes != changes: raise ValueError('Quota metadata changed during recovery')
        audit = root / ('.remount-rebind-' + uuid.uuid4().hex + '.json')
        save(audit, {'deployment_id': deployment, 'before': before, 'after': after, 'proofs': proofs,
                     'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'recorded_at': time.time()})
        fd2, name = tempfile.mkstemp(prefix='.deployment-recovery-', dir=root)
        try:
            with os.fdopen(fd2, 'w') as stream:
                json.dump(after, stream, sort_keys=True); stream.flush(); os.fsync(stream.fileno())
            os.replace(name, root / '.deployment.json')
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(directory)
            finally: os.close(directory)
        finally:
            if Path(name).exists(): Path(name).unlink()
        return {'changed_slots': len(changes), 'audit': str(audit)}
    finally: os.close(fd)


def ledger_recovery(compose, deployment, *, apply=False, expected=None,
                    owner_record='', command=run):
    """Use the reviewed runner package's Python dependencies, not host installs.

    This short-lived maintenance process never starts the runner or task jobs.
    Only --apply can write retained state, after the serving runner is stopped.
    """
    argv = [*compose, 'run', '--rm', '--no-deps', '-T', '--entrypoint', 'python',
            'runner', '-m', 'factory.setup.ledger_recovery',
            '--deployment-id', deployment]
    if apply:
        argv += ['--apply', '--expected-snapshot', expected,
                 '--owner-record', owner_record]
    return json.loads(command(argv, timeout=90))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--owner-record', default='Owner requested recovery of existing factory storage')
    args = parser.parse_args()
    if os.geteuid() == 0: parser.error('Run as the factory owner, not sudo; only the fixed mount command uses sudo')
    if not 1 <= len(args.owner_record.strip()) <= 512: parser.error('A bounded owner record is required')
    from .deployment import metadata_path
    v = private_json(metadata_path())
    if v['project'] != 'software-factory' or v['repository'] != 'MBroholm/software-factory' or Path(v['storage_root']) != ROOT:
        raise ValueError('Original operational factory required')
    workflow_check(v); quiescent(Path(v['root']))
    C = ['docker', '--context', 'factory-isolated', 'compose', '--env-file', v['compose_env'], '-p', v['project'], '-f', REPO / 'compose.yml']
    ledger_plan = ledger_recovery(C, v['deployment_id'])
    mounted = mount_state(ROOT, IMAGE)
    slots = validate_slots(ROOT, v['deployment_id'])[1] if mounted['mounted'] else None
    if not args.apply:
        print(json.dumps({'apply': False, 'deployment_id': v['deployment_id'], **mounted,
                          'device_receipts_to_refresh': slots, 'ledger': ledger_plan, 'next': 'Review, then run manage.py recover --apply; stack will restart paused.'})); return
    # No task is active; stopping the trusted controller closes its launch path.
    run([*C, 'stop', '--timeout', '40', 'runner', 'model-gateway'])
    workflow_check(v); quiescent(Path(v['root']))
    if not mounted['mounted']:
        if any(p.is_symlink() for p in (IMAGE, ROOT, *ROOT.parents)) or not IMAGE.is_file() or not ROOT.is_dir():
            raise ValueError('Original backing image and mountpoint required; no storage creation')
        subprocess.run(['sudo', '--', 'mount', '-o', 'loop,nosuid,nodev,compress=no', str(IMAGE), str(ROOT)], check=True)
    mount_state(ROOT, IMAGE)
    result = rebind_slots(ROOT, v['deployment_id'], args.owner_record)
    workflow_check(v); quiescent(Path(v['root']))
    ledger_result = ledger_recovery(
        C, v['deployment_id'], apply=True,
        expected=ledger_plan['snapshot_sha256'], owner_record=args.owner_record)
    workflow_check(v); quiescent(Path(v['root']))
    subprocess.run(list(map(str, [*C, 'up', '-d', '--wait', '--wait-timeout', '90'])), cwd=REPO, check=True)
    subprocess.run([sys.executable, str(REPO / 'factory/scripts/manage.py'), 'pause'], cwd=REPO, check=True)
    print(json.dumps({'recovered': True, 'deployment_id': v['deployment_id'], **result,
                      'ledger': ledger_result,
                      'workflows_published': False, 'next': 'manage.py qualify; manage.py resume; manage.py resume --apply. Owner publishes only after success.'}))


if __name__ == '__main__': main()
