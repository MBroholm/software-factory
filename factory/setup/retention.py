"""Owner-run expiry of acknowledged job payloads; ownership history is retained."""
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

UUID = re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')


def private(path):
    path = Path(path)
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Real owner storage required')
    s = path.stat()
    if s.st_uid != os.getuid() or s.st_mode & 0o077:
        raise ValueError('Private owner storage required')
    return path


def database(path):
    return sqlite3.connect(private(path).as_uri() + '?mode=ro', uri=True)


def candidate_file(path):
    """Only known regular payloads, never links, directories or foreign files."""
    if not path.exists() and not path.is_symlink():
        return None
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Payload symlink refused')
    try: s = path.lstat()
    except FileNotFoundError: return None
    if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_nlink != 1:
        raise ValueError('Owned regular payload required')
    return {'path': str(path), 'bytes': s.st_size, 'device': s.st_dev,
            'inode': s.st_ino, 'mtime_ns': s.st_mtime_ns}


def plan(root, deployment, days, *, now=None):
    if type(days) is not int or not 0 <= days <= 36500:
        raise ValueError('Retention days must be between 0 and 36500')
    root = private(root)
    cutoff = (time.time() if now is None else now) - days * 86400
    executor = root / 'executor-state'
    with database(root / 'runner-state/ledger.sqlite3') as ledger:
        attempts = {}
        for id, status, stopped, result, release in ledger.execute(
                'SELECT id,status,stopped_at,result,release_evidence FROM attempts'):
            if status != 'released' or stopped is None or stopped > cutoff:
                continue
            result = json.loads(result or '{}')
            if result.get('outcome') not in ('done', 'stuck'):
                continue
            release = json.loads(release or '{}')
            proofs = release.get('stopped_proofs', []) + [release.get('stopped_proof')]
            attempts[id] = [p for p in proofs if isinstance(p, dict)]
    entries = []
    with database(executor / 'registry.sqlite3') as db:
        identity = db.execute('SELECT deployment FROM identity WHERE singleton=1').fetchone()
        if not identity or identity[0] != deployment:
            raise ValueError('Executor deployment identity mismatch')
        for (body,) in db.execute('SELECT body FROM jobs'):
            job = json.loads(body)
            ref = job['execution']; id = ref['job_id']
            if not UUID.fullmatch(id) or ref.get('deployment_id') != deployment:
                continue
            if db.execute("SELECT 1 FROM events WHERE kind='job_payload_retired' AND identity=?", (id,)).fetchone():
                continue
            if (ref['attempt_id'] not in attempts or job['state'] != 'stopped'
                    or job.get('output_hold') or not job.get('stopped_proof')
                    or job['stopped_proof'] not in attempts[ref['attempt_id']]
                    or not job['stopped_proof'].get('descendants_terminated')):
                continue
            returned = db.execute("SELECT body FROM events WHERE kind='workspace_returned' AND identity=?",
                                  (id,)).fetchone()
            if not returned or json.loads(returned[0]).get('execution') != ref:
                continue
            output = (job.get('result') or {}).get('output_artifact_id')
            if not output:
                continue
            artifacts = []
            registered = []
            files = []
            for aid, raw in db.execute("SELECT id,body FROM artifacts WHERE json_extract(body,'$.metadata.execution.job_id')=?", (id,)):
                a = json.loads(raw)
                if a['metadata'].get('execution') != ref:
                    continue
                if not UUID.fullmatch(aid) or a['state'] != 'accepted':
                    raise ValueError('Acknowledged artifact identity/state changed')
                registered.append(aid)
                f = candidate_file(executor / 'artifacts' / aid)
                if f:
                    files.append(f); artifacts.append(aid)
                elif not db.execute("SELECT 1 FROM events WHERE kind='artifact_expired' AND identity=?", (aid,)).fetchone():
                    raise ValueError('Artifact missing without prior owner expiry')
            if output not in registered:
                raise ValueError('Acknowledged output registration missing')
            log = candidate_file(executor / 'retired' / id / 'payload.log')
            if log:
                files.append(log)
            container = job.get('container_id')
            if container and not re.fullmatch('[a-f0-9]{64}', container):
                raise ValueError('Immutable container ID required')
            entries.append({'job_id': id, 'attempt_id': ref['attempt_id'], 'execution': ref,
                            'container_id': container, 'artifacts': artifacts, 'files': files})
    return {'retention_days': days, 'jobs': entries,
            'payload_bytes': sum(f['bytes'] for j in entries for f in j['files'])}


def validate_container(job, container):
    ref = job['execution']
    expected = {'factory.deployment': ref['deployment_id'], 'factory.attempt': ref['attempt_id'],
                'factory.job': ref['job_id'], 'factory.generation': str(ref['generation']),
                'factory.stage': ref['stage'], 'factory.configuration_hash': ref['configuration_hash']}
    labels = container['Config'].get('Labels') or {}
    state = container['State']
    if (container['Id'] != job['container_id'] or state['Running'] or state.get('Pid', 0) != 0
            or state['Status'] not in ('exited', 'dead')
            or any(labels.get(k) != val for k, val in expected.items())):
        raise ValueError('Exact stopped job container required')


def require_quiescent(root):
    with database(root / 'runner-state/ledger.sqlite3') as db:
        paused = db.execute('SELECT paused FROM control WHERE id=1').fetchone()
        slot = db.execute('SELECT attempt_id,hold_reason FROM reservation WHERE id=1').fetchone()
        active = db.execute("SELECT 1 FROM attempts WHERE status!='released' LIMIT 1").fetchone()
        uncertain = db.execute("SELECT 1 FROM effects WHERE status!='confirmed' LIMIT 1").fetchone()
        effects = set(); latest = {}
        for kind, id, body in db.execute("SELECT kind,identity,body FROM advanced_events WHERE kind IN ('broker_effect','broker_request') ORDER BY sequence"):
            value = json.loads(body)
            if kind == 'broker_effect': effects.add(value['request_id'])
            else: latest[id] = value.get('state')
        broker_pending = any(latest.get(id) not in ('confirmed', 'definitive_failure') for id in effects)
        if not paused or not paused[0] or not slot or any(slot) or active or uncertain or broker_pending:
            raise ValueError('Paused empty unheld runner and resolved writes required')


def expire(root, report, remove_container):
    """Caller holds maintenance locks with control services stopped.

    An immutable tombstone precedes deletion. Interrupted deletions are retryable;
    compact metadata is never removed or rewritten.
    """
    require_quiescent(root)
    # Validate all payload identities before making any change.
    for job in report['jobs']:
        for item in job['files']:
            if candidate_file(Path(item['path'])) != item:
                raise ValueError('Payload changed since preview')
    dbpath = private(root / 'executor-state/registry.sqlite3')
    with sqlite3.connect(dbpath) as db:
        db.execute('BEGIN IMMEDIATE')
        for job in report['jobs']:
            for aid in job['artifacts']:
                if not db.execute("SELECT 1 FROM events WHERE kind='artifact_expired' AND identity=?", (aid,)).fetchone():
                    db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                               ('artifact_expired', aid, json.dumps({'job_id': job['job_id'], 'expired_at': time.time()})))
    for job in report['jobs']:
        # Never force-remove: an unexpectedly running container must fail closed.
        if job['container_id']:
            remove_container(job)
        for item in job['files']:
            path = Path(item['path'])
            if candidate_file(path) != item:
                raise ValueError('Payload changed during cleanup')
            path.unlink()
        with sqlite3.connect(dbpath) as db:
            if not db.execute("SELECT 1 FROM events WHERE kind='job_payload_retired' AND identity=?", (job['job_id'],)).fetchone():
                db.execute('INSERT INTO events(kind,identity,body) VALUES(?,?,?)',
                           ('job_payload_retired', job['job_id'], json.dumps(
                               {'execution': job['execution'], 'retired_at': time.time()})))
