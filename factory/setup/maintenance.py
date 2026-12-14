"""Owner-invoked scheduling maintenance for the four already-imported workflows."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import subprocess
import stat
import tempfile
import time
import urllib.error
import urllib.request
import uuid

from .deployment import metadata_path
from .initialization import _regular_private
from .n8n_binding import KINDS, NAMES
from .recovery import private_json, quiescent

REPO = Path(__file__).resolve().parents[2]


def save(path, value):
    fd, name = tempfile.mkstemp(prefix='.maintenance-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(value, stream, sort_keys=True); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(directory)
        finally: os.close(directory)
    finally:
        Path(name).unlink(missing_ok=True)


class ApiRejected(ValueError):
    """Authentication/authorization middleware definitively refused the write."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('n8n API redirect refused')


class Api:
    def __init__(self, key_file, base='http://127.0.0.1:5678'):
        # The maintenance API is deliberately local; never forward a key to a
        # task-selected host, redirect or environment proxy.
        from urllib.parse import urlsplit
        url = urlsplit(base)
        if url.scheme != 'http' or url.hostname != '127.0.0.1' or url.path or url.query or url.username or url.fragment:
            raise ValueError('Fixed loopback n8n API required')
        self.base = base
        self.key = _regular_private(key_file).strip()
        if not self.key or any(c in self.key for c in '\r\n'):
            raise ValueError('Private n8n API key required')
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, method, id, action=None, body=None):
        if not isinstance(id, str) or not id.isalnum() or action not in (None, 'publish', 'unpublish'):
            raise ValueError('Exact bound workflow and publication action required')
        data = json.dumps(body or {}).encode() if method == 'POST' else None
        request = urllib.request.Request(self.base + '/api/v1/workflows/' + id + ('/' + action if action else ''),
            data=data, method=method, headers={'X-N8N-API-KEY': self.key, 'Content-Type': 'application/json'})
        try:
            with self.http.open(request, timeout=15) as response:
                raw = response.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024: raise ValueError('Oversized n8n API response')
                return json.loads(raw)
        except urllib.error.HTTPError as error:
            kind = ApiRejected if error.code in (401, 403) else ValueError
            raise kind('n8n API request failed (HTTP %s)' % error.code) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ValueError('n8n API transport failed; publication outcome requires readback') from None

    def get(self, id):
        return self.request('GET', id)

    def publication(self, id, version):
        self.request('POST', id, 'publish' if version else 'unpublish', {'versionId': version} if version else {})


def workflow(value):
    result = {k: value.get(k) for k in ('id', 'name', 'versionId', 'activeVersionId')}
    active = value.get('active')
    if type(active) is not bool or bool(result['activeVersionId']) != active or not result['versionId']:
        raise ValueError('Consistent saved and published n8n versions required')
    return result


class Runtime:
    def __init__(self, deployment, *, owner_record=None):
        self.v = deployment
        self.owner_record = owner_record
        self.compose = ['docker', '--context', 'factory-isolated', 'compose', '--env-file', deployment['compose_env'],
                        '-p', deployment['project'], '-f', str(REPO / 'compose.yml')]
        self.cli = [*self.compose, 'exec', '-T', 'runner', 'python', '-m', 'factory_runner']

    def run(self, args, timeout=60):
        return subprocess.check_output(args, cwd=REPO, text=True, timeout=timeout)

    def runner(self):
        return json.loads(self.run([*self.cli, 'inspect', '--config', '/run/factory/runner.toml']))

    def n8n(self, *, execution_id=None, execution_ids=None):
        table = self.v['control_table_id']
        if not table.isalnum(): raise ValueError('Typed control table required')
        if execution_id is not None and execution_ids is not None:
            raise ValueError('Choose a single execution or an exact execution pair')
        selected = [execution_id] if execution_id is not None else ([] if execution_ids is None else execution_ids)
        if (not isinstance(selected, list) or len(selected) > 2 or
                any(not isinstance(id, str) or not id.isascii() or not id.isdigit() for id in selected) or len(set(selected)) != len(selected)):
            raise ValueError('Exact distinct numeric execution identities required')
        code = """const {DatabaseSync}=require('node:sqlite');
const d=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});
const snapshot={
 workflows:d.prepare('SELECT id,active,versionId,activeVersionId FROM workflow_entity').all(),
 guard:d.prepare('SELECT key,busy,execution_id,issue_number,started_at FROM data_table_user_TABLE').all(),
 active:d.prepare("SELECT id,workflowId,status FROM execution_entity WHERE status IN ('new','running','waiting')").all(),
 latest_finished:d.prepare("SELECT id,workflowId,status FROM execution_entity WHERE id IN (SELECT max(id) FROM execution_entity WHERE status NOT IN ('new','running','waiting') GROUP BY workflowId)").all()
};
const selected=EXECUTION_IDS;
if(selected.length){
 const rows=d.prepare('SELECT id,status,workflowId FROM execution_entity WHERE id IN ('+selected.map(()=>'?').join(',')+')').all(...selected);
 snapshot.selected_executions=rows;
 if(SINGLE_EXECUTION)snapshot.failed=rows[0]||null;
}
console.log(JSON.stringify(snapshot));""".replace('TABLE', table).replace('EXECUTION_IDS', json.dumps(selected)).replace('SINGLE_EXECUTION', json.dumps(execution_id is not None))
        result = json.loads(self.run([*self.compose, 'exec', '-T', 'n8n', 'node', '-e', code]))
        if {w['id'] for w in result['workflows']} != set(self.v['workflow_ids'].values()):
            raise ValueError('Exact four bound workflows required')
        if len(result['guard']) != 1 or result['guard'][0]['key'] != 'global':
            raise ValueError('Original refinement row required')
        return result

    def idle(self, state):
        if state['slot']['attempt_id'] or state['slot']['hold_reason']:
            raise ValueError('Let the owned task finish and collect before maintenance')

    def pause_idle(self):
        # Works with the previously deployed runner too. The transaction makes
        # the empty-slot check and pause atomic against competing reservation.
        code = """from factory_runner.config import Config
from factory_runner.ledger import Ledger
from factory_runner.state_fence import attach
from factory_runner.ownership import assert_quiescent
c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);attach(l,c)
with l.tx() as db:
 db.execute('UPDATE control SET paused=1 WHERE id=1')
 assert_quiescent(db)
"""
        self.run([*self.compose, 'exec', '-T', 'runner', 'python', '-c', code])

    def pause(self):
        self.run([*self.cli, 'pause', '--config', '/run/factory/runner.toml'])

    def resume(self, apply):
        args = ['python3', str(REPO / 'factory/scripts/resume-operational.py')]
        if apply: args += ['--apply', '--owner-record', self.owner_record or 'Owner reviewed currently saved workflows and requested resume/publication of the previously active set']
        return json.loads(self.run(args, timeout=180))

    def health(self):
        code = """import http.client,json
from factory_runner.config import Config,secret
c=Config.load('/run/factory/runner.toml');h=http.client.HTTPConnection('127.0.0.1',8787,timeout=5)
h.request('GET','/v2/health',headers={'Authorization':'Bearer '+secret(c.credentials['orchestrator_bearer'])});r=h.getresponse();print(json.dumps({'status':r.status,'body':json.loads(r.read())}))
"""
        value = json.loads(self.run([*self.compose, 'exec', '-T', 'runner', 'python', '-c', code]))
        if value['status'] != 200 or not value['body'].get('healthy'):
            raise ValueError('Healthy resumed runner required before restoring schedules')


class Maintenance:
    def __init__(self, deployment, path, api, runtime, *, sleep=time.sleep, clock=time.monotonic):
        self.v, self.path, self.api, self.runtime = deployment, Path(path), api, runtime
        self.sleep, self.clock = sleep, clock
        self.state = private_json(self.path) if self.path.exists() else None
        if self.state and (self.state['deployment_id'] != deployment['deployment_id'] or
                           self.state['workflow_ids'] != deployment['workflow_ids']):
            raise ValueError('Maintenance receipt belongs to a different deployment/binding')

    def persist(self):
        save(self.path, self.state)

    def read(self, kind):
        value = workflow(self.api.get(self.v['workflow_ids'][kind]))
        if value['id'] != self.v['workflow_ids'][kind] or value['name'] != NAMES[kind]:
            raise ValueError('Bound workflow identity changed')
        return value

    def published_set(self):
        # Old receipts retain their audit data; only active/inactive status is
        # carried into a new resume decision. No graph/version pin migration.
        values = self.state.get('published')
        if values is None:
            values = {k: bool(w['activeVersionId']) for k,w in self.state['original'].items()}
        if set(values) != set(KINDS) or any(type(v) is not bool for v in values.values()):
            raise ValueError('Complete previous publication set required')
        return values

    def recorded_targets(self):
        if 'targets' in self.state:
            targets=self.state['targets']
        elif 'original' in self.state:
            # Preserve the exact outcome of an already-started older restoration.
            targets={k:w['activeVersionId'] for k,w in self.state['original'].items()}
        elif self.state['phase']=='restore_failed':
            targets={k:None for k in KINDS}  # Failure before any target was selected.
        else:raise ValueError('Recorded publication targets required')
        if set(targets)!=set(KINDS) or any(v is not None and (not isinstance(v,str) or not v) for v in targets.values()):
            raise ValueError('Complete exact publication targets required')
        return targets

    def plan(self):
        published = self.published_set()
        return {k: self.read(k)['versionId'] if published[k] else None for k in KINDS}

    def publication(self, kind, version, phase):
        current = self.read(kind)
        key = phase + ':' + kind
        intent = self.state['actions'].get(key)
        if intent and intent['version'] != version:
            raise ValueError('Publication intent target changed; inspect original outcome')
        if current['activeVersionId'] == version:
            if intent and intent['state'] == 'intent':
                intent['state'] = 'confirmed'; self.persist()
            return
        if intent and intent['state'] != 'rejected':
            raise ValueError('Unresolved or changed publication outcome for ' + kind + '; inspect before retrying')
        # Resume never replaces an unexpected publication. Failure cleanup only
        # removes this attempt's published target, not a concurrent owner's work.
        if version and current['activeVersionId'] is not None:
            raise ValueError('Unexpected published version; maintenance will not replace it')
        if phase.startswith('cleanup') and current['activeVersionId'] not in (None, self.recorded_targets().get(kind)):
            raise ValueError('Unexpected publication during cleanup; inspect it')
        rejections = intent.get('rejections', []) if intent else []
        self.state['actions'][key] = {'version': version, 'state': 'intent', 'rejections': rejections}
        self.persist()
        error = None
        try: self.api.publication(current['id'], version)
        except Exception as failure:
            error = failure
            if isinstance(error, ApiRejected):
                self.state['actions'][key]['state'] = 'rejected'
                self.state['actions'][key]['rejections'].append(str(error))
                self.persist()
        if self.read(kind)['activeVersionId'] != version:
            if error: raise error
            raise ValueError('n8n publication readback mismatch')
        self.state['actions'][key]['state'] = 'confirmed'; self.persist()

    def drain(self, timeout, *, refine_only=False):
        end = self.clock() + timeout
        while True:
            value = self.runtime.n8n()
            active = [x for x in value['active'] if not refine_only or x['workflowId'] == self.v['workflow_ids']['refine']]
            if not active:
                if value['guard'][0]['busy']:
                    raise ValueError('Refinement guard is held without a running execution; inspect it, never reset automatically')
                return
            if self.clock() >= end: raise ValueError('Executions did not drain; maintenance remains incomplete')
            self.sleep(1)

    def pause(self, apply=False, timeout=120):
        self.runtime.idle(self.runtime.runner())
        self.runtime.n8n()
        if not self.state or self.state['phase'] == 'complete':
            original = {k: self.read(k) for k in KINDS}
            if not apply: return {'apply': False, 'operation': 'pause', 'published': [k for k in KINDS if original[k]['activeVersionId']]}
            if self.state:
                os.replace(self.path, self.path.with_name('maintenance-' + self.state['id'] + '.json'))
            self.state = {'id': uuid.uuid4().hex, 'deployment_id': self.v['deployment_id'],
                          'workflow_ids': self.v['workflow_ids'], 'phase': 'entering',
                          'published': {k:bool(w['activeVersionId']) for k,w in original.items()}, 'actions': {}}
            self.persist()
        if self.state['phase'] not in ('entering', 'paused'):
            raise ValueError('Existing maintenance restoration requires inspection')
        if not apply: return {'apply': False, 'operation': 'pause', 'phase': self.state['phase']}
        # Finish Refine's existing writes before pausing the runner broker.
        self.publication('refine', None, 'pause')
        self.drain(timeout, refine_only=True)
        self.runtime.pause_idle()
        for kind in ('reserve', 'collect', 'track'):
            self.publication(kind, None, 'pause')
        self.drain(timeout)
        current = self.runtime.runner(); self.runtime.idle(current)
        if not current['paused']: raise ValueError('Runner pause not confirmed')
        self.state['phase'] = 'paused'; self.persist()
        return {'maintenance_paused': True, 'workflows_published': False, 'receipt': str(self.path)}

    def resume(self, apply=False):
        if not self.state: raise ValueError('No saved maintenance publication receipt')
        self.published_set()
        if self.state['phase'] == 'complete':
            self.runtime.health()
            for k,version in self.recorded_targets().items():
                if self.read(k)['activeVersionId'] != version:
                    raise ValueError('Completed maintenance publication state changed')
            return {'maintenance_resumed': True, 'already_complete': True}
        if self.state['phase'] == 'restore_failed':
            if any(a['state'] == 'intent' for a in self.state['actions'].values()):
                raise ValueError('Uncertain publication remains; exact outcome inspection required')
            if any(self.read(k)['activeVersionId'] for k in KINDS):
                raise ValueError('Failed restoration still has published workflows; inspect cleanup')
            if apply:
                self.state['phase'] = 'paused'; self.persist()
            else:
                self.runtime.resume(False)
                return {'apply': False, 'operation': 'resume', 'retry_after_refusal': True,
                        'publish_saved_versions': self.plan()}
        if self.state['phase'] not in ('paused', 'restoring'):
            raise ValueError('Maintenance pause incomplete or restoration failed; inspect retained receipt')
        if self.state['phase'] == 'paused':
            if any(self.read(k)['activeVersionId'] for k in KINDS):
                raise ValueError('Keep workflows unpublished until maintenance resume')
            self.drain(1)
            self.runtime.resume(False)
        if not apply:
            return {'apply': False, 'operation': 'resume', 'phase': self.state['phase'],
                    'publish_saved_versions': self.plan() if self.state['phase']=='paused' else self.recorded_targets()}
        try:
            if self.state['phase'] == 'paused':
                self.runtime.resume(True)
                self.runtime.health()
                if any(self.read(k)['activeVersionId'] for k in KINDS):
                    raise ValueError('Unexpected publication during runner resume')
                # Bind API intents to the saved versions sampled for this apply.
                # Imports between pause/preview/apply do not pin old versions.
                self.state['targets'] = self.plan()
                self.state['generation'] = self.state.get('generation', 0) + 1
                self.state['phase'] = 'restoring'; self.persist()
            self.runtime.health()
            for k in ('refine', 'track', 'collect', 'reserve'):
                version = self.recorded_targets()[k]
                if version: self.publication(k, version, 'resume' + str(self.state['generation']))
            for k,version in self.recorded_targets().items():
                if self.read(k)['activeVersionId'] != version:
                    raise ValueError('Restored publication set changed; inspect before continuing')
            self.state['phase'] = 'complete'; self.persist()
        except Exception as error:
            self.state['phase'] = 'restore_failed'
            self.state['last_error'] = str(error)
            self.persist()
            try: self.runtime.pause()
            except Exception: pass
            for k in KINDS:
                try: self.publication(k, None, 'cleanup' + str(self.state.get('generation', 0)))
                except Exception: pass
            raise ValueError('Maintenance resume failed; runner pause and schedule cleanup attempted. Inspect receipt before retrying.') from None
        return {'maintenance_resumed': True, 'restored': [k for k,v in self.recorded_targets().items() if v],
                'task_approval_granted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('pause', 'resume', 'status'))
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--owner-record')
    parser.add_argument('--timeout', type=int, default=120)
    parser.add_argument('--api-key-file', type=Path, default=REPO / 'factory/local/operational/n8n-api-key')
    args = parser.parse_args()
    if not 1 <= args.timeout <= 300: parser.error('Timeout must be 1..300 seconds')
    if args.owner_record is not None and not 1 <= len(args.owner_record.strip()) <= 512: parser.error('Bounded nonempty owner record required')
    v = private_json(metadata_path())
    if v['repository'] != 'MBroholm/software-factory' or v['project'] != 'software-factory':
        raise ValueError('Exact operational deployment required')
    path = Path(v['root']) / 'maintenance.json'
    lock = path.with_suffix('.lock')
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077: raise ValueError('Private maintenance lock required')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        runtime = Runtime(v, owner_record=args.owner_record)
        # Initial adoption has no saved publication set. The existing validator
        # requires all workflows unpublished and never activates them itself.
        # Keep this path usable before the owner configures the n8n API key.
        if args.action == 'resume' and not path.exists():
            print(json.dumps(runtime.resume(args.apply)))
            return
        api = Api(args.api_key_file) if args.action != 'status' else None
        maintenance = Maintenance(v, path, api, runtime)
        if args.action == 'status': result = {'phase': maintenance.state['phase'] if maintenance.state else None}
        elif args.action == 'pause':
            quiescent(Path(v['root']))
            result = maintenance.pause(args.apply, args.timeout)
        else: result = maintenance.resume(args.apply)
        print(json.dumps(result))
    finally: os.close(fd)
