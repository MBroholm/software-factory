"""Owner diagnostics from retained read-only snapshots, never admission authority."""
import argparse
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess

from .deployment import metadata_path
from .maintenance import Maintenance, Runtime
from .recovery import private_json

LIMIT = 10
SERVICES = ('runner', 'n8n', 'model-gateway')


@contextmanager
def database(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Real private database required')
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError('Owner-only database required')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        yield db


def ledger_snapshot(root):
    with database(root / 'runner-state/ledger.sqlite3') as db:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version != 2: raise ValueError('Unsupported ledger schema')
        paused = bool(db.execute('SELECT paused FROM control WHERE id=1').fetchone()[0])
        slot = dict(db.execute('SELECT attempt_id,generation,hold_reason FROM reservation WHERE id=1').fetchone())
        attempts = [dict(r) for r in db.execute("SELECT a.id,a.issue_number,t.branch,a.status,a.deadline FROM attempts a LEFT JOIN tasks t ON t.repository=a.repository AND t.issue_number=a.issue_number WHERE a.status!='released' ORDER BY a.id")]
        effects = [dict(r) for r in db.execute("SELECT attempt_id,kind,status FROM effects WHERE status!='confirmed'")]
        # Read only write-effect receipts, not historical polling response bodies.
        writes = [dict(r) for r in db.execute("""
            WITH effects AS (
                SELECT DISTINCT json_extract(body,'$.request_id') AS request_id
                FROM advanced_events WHERE kind='broker_effect'
            ), latest AS (
                SELECT identity,max(sequence) AS seq FROM advanced_events
                WHERE kind='broker_request' AND identity IN (SELECT request_id FROM effects)
                GROUP BY identity
            )
            SELECT e.request_id,json_extract(r.body,'$.operation') AS operation,
                   json_extract(r.body,'$.state') AS state
            FROM effects e LEFT JOIN latest l ON l.identity=e.request_id
            LEFT JOIN advanced_events r ON r.sequence=l.seq
            WHERE json_extract(r.body,'$.state') IS NULL OR
                  json_extract(r.body,'$.state') NOT IN ('confirmed','definitive_failure')
        """)]
        leases = [dict(r) for r in db.execute("""
            SELECT e.identity AS issue_key,json_extract(e.body,'$.owner') AS owner
            FROM advanced_events e JOIN (
                SELECT identity,max(sequence) AS seq FROM advanced_events
                WHERE kind='broker_guard_lease' GROUP BY identity
            ) latest ON latest.seq=e.sequence
            WHERE json_extract(e.body,'$.state')='active'
        """)]
        return {'paused': paused, 'schema_version': version, 'slot': slot,
                'unreleased_attempts': attempts[:LIMIT], 'unreleased_count': len(attempts),
                'unresolved_effects': effects[:LIMIT], 'unresolved_effect_count': len(effects),
                'unresolved_writes': writes[:LIMIT], 'unresolved_write_count': len(writes),
                'active_issue_leases': leases[:LIMIT], 'active_issue_lease_count': len(leases)}


def registry_snapshot(root, deployment):
    with database(root / 'executor-state/registry.sqlite3') as db:
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError('Unsupported registry schema')
        if db.execute('SELECT deployment FROM identity WHERE singleton=1').fetchone()[0] != deployment:
            raise ValueError('Foreign job registry')
        states = Counter(); pending = []
        for (body,) in db.execute('SELECT body FROM jobs ORDER BY id'):
            job = json.loads(body); ref = job['execution']
            if ref['deployment_id'] != deployment: raise ValueError('Foreign job record')
            states[job['state']] += 1
            proof = job.get('stopped_proof') if job['state'] == 'stopped' else job.get('not_started_proof') if job['state'] == 'not_started' else None
            matching = bool(proof and proof.get('execution') == ref and (job['state'] != 'stopped' or proof.get('descendants_terminated') is True))
            if job.get('output_hold') or not matching:
                pending.append({'job_id': ref['job_id'], 'attempt_id': ref['attempt_id'],
                    'stage': ref['stage'], 'state': job['state'], 'output_held': bool(job.get('output_hold')),
                    'matching_stop_proof_recorded': matching})
        row = db.execute("SELECT body FROM events WHERE kind='inventory' AND identity=? ORDER BY seq DESC LIMIT 1", (deployment,)).fetchone()
        inventory = json.loads(row[0]) if row else None
        if inventory is not None and (not isinstance(inventory, dict) or not isinstance(inventory.get('orphans'), list) or type(inventory.get('uncertain')) is not bool):
            raise ValueError('Malformed retained inventory')
        return {'states': dict(states), 'pending_jobs': pending[:LIMIT], 'pending_count': len(pending),
                'inventory_recorded': inventory is not None,
                'inventory_uncertain': inventory.get('uncertain', False) if inventory else None,
                'orphan_count': len(inventory.get('orphans', [])) if inventory else None,
                'orphan_fingerprints': inventory.get('orphans', [])[:LIMIT] if inventory else []}


def receipt_snapshot(v):
    state = Maintenance(v, Path(v['root']) / 'maintenance.json', None, None).state
    if state is None: return {'phase': None, 'unresolved_publications': []}
    if state['phase'] not in ('entering', 'paused', 'restoring', 'restore_failed', 'complete'):
        raise ValueError('Unknown maintenance phase')
    if set(state['original']) != set(v['workflow_ids']):
        raise ValueError('Incomplete original publication set')
    return {'phase': state['phase'],
            'unresolved_publications': [k for k, action in state['actions'].items() if action['state'] == 'intent'],
            'original': {k: {'published': w['activeVersionId'], 'saved': w['versionId']} for k, w in state['original'].items()}}


class Docker:
    def run(self, *args):
        return subprocess.check_output(['docker', '--context', 'factory-isolated', *args],
                                       text=True, stderr=subprocess.PIPE, timeout=15)

    def services(self, v):
        ids = self.run('ps', '-aq', '--filter', 'label=factory.control-deployment=compose:' + v['project']).split()
        if len(ids) > 32: raise ValueError('Unexpected service inventory')
        items = json.loads(self.run('inspect', *ids)) if ids else []
        result = {k: {'state': 'missing', 'running': False, 'container_health': None} for k in SERVICES}
        for item in items:
            role = item['Config']['Labels'].get('com.docker.compose.service')
            if role not in SERVICES: continue
            if (item['Name'] != '/' + v['project'] + '-' + role + '-1' or
                item['Config']['Labels'].get('factory.target') != 'operational' or
                item['Config']['Labels'].get('factory.repository') != v['repository']):
                raise ValueError('Unexpected service identity')
            state = item['State']
            result[role] = {'state': state['Status'], 'running': state['Running'],
                            'container_health': state.get('Health', {}).get('Status')}
        return result

    def live_tasks(self, v):
        ids = self.run('ps', '-q', '--filter', 'label=factory.deployment=' + v['deployment_id']).split()
        return {'count': len(ids), 'container_ids': ids[:LIMIT]}


def observe(read):
    try: return {'available': True, 'data': read()}
    except FileNotFoundError:
        reason = 'Required retained file or command is missing.'
    except sqlite3.Error:
        reason = 'Database is busy, unreadable or has an unsupported schema.'
    except subprocess.SubprocessError:
        reason = 'Read-only Docker/n8n command failed or timed out.'
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        reason = 'Private source identity, format or access could not be verified.'
    # No raw subprocess/database exception or record body goes to the console.
    return {'available': False, 'data': None, 'reason': reason}


def inspect_deployment(v, *, docker=None, runtime=None):
    root = Path(v['root'])
    if v['repository'] != 'MBroholm/software-factory' or v['project'] != 'software-factory':
        raise ValueError('Exact operational deployment required')
    if not root.is_dir() or any(p.is_symlink() for p in (root, *root.parents)) or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError('Private real settings root required')
    docker = docker or Docker()
    if runtime is None:
        runtime = Runtime(v)
        def quiet_run(args, timeout=60):
            return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=min(timeout, 15))
        runtime.run = quiet_run
    sources = {'services': observe(lambda: docker.services(v)),
               'ledger': observe(lambda: ledger_snapshot(root)),
               'jobs': observe(lambda: registry_snapshot(root, v['deployment_id'])),
               'maintenance': observe(lambda: receipt_snapshot(v)),
               'live_tasks': observe(lambda: docker.live_tasks(v))}
    services = sources['services']['data'] or {}
    bindings = v.get('workflow_ids', {})
    bound = isinstance(bindings, dict) and set(bindings) == {'refine', 'reserve', 'collect', 'track'} and all(isinstance(id, str) and id for id in bindings.values())
    def read_n8n():
        data = runtime.n8n()
        if any(p['workflowId'] not in bindings.values() for p in data['active'] + data['latest_finished']):
            raise ValueError('Foreign workflow execution')
        data['active_count'] = len(data['active'])
        data['active_counts'] = dict(Counter(x['status'] for x in data['active']))
        data['guard_owner_active'] = any(str(x['id']) == str(data['guard'][0].get('execution_id')) and x['workflowId'] == bindings['refine'] for x in data['active'])
        data['active'] = data['active'][:LIMIT]
        return data
    if not bound:
        sources['n8n'] = {'available': False, 'data': None, 'reason': 'Workflow bindings are incomplete; finish owner mapping/import and bind before scheduling.'}
    elif services.get('n8n', {}).get('running'):
        sources['n8n'] = observe(read_n8n)
    else:
        sources['n8n'] = {'available': False, 'data': None, 'reason': 'n8n is not known to be running; its database was not read.'}
    report = {'observed_at': datetime.now(timezone.utc).isoformat(), 'readiness': 'not_checked',
              'snapshot_note': 'Sources sampled separately. History/ownership, native readiness and actual stop/write proofs are not validated; use normal resume/recovery checks.',
              'sources': sources, 'workflow_ids': dict(bindings) if bound else {}, 'findings': []}
    diagnose(report)
    return report


def diagnose(report):
    sources = report['sources']; findings = report['findings']
    def add(code, message, action): findings.append({'code': code, 'message': message, 'next_action': action})
    for key, source in sources.items():
        if not source['available']:
            add(key + '_unknown', key + ' could not be inspected: ' + source['reason'],
                'Check the existing service/files and retry inspect. Preserve retained state; do not infer that work stopped.')
    services = sources['services']['data'] or {}
    for name, state in services.items():
        if not state['running']:
            add('service_stopped', name + ' is ' + state['state'] + '.',
                'Start the existing stack with docker --context factory-isolated compose up -d when appropriate; inspect retained work before resuming.')
        elif state['container_health'] != 'healthy':
            add('service_health_unconfirmed', name + ' container health is ' + str(state['container_health'] or 'not recorded') + '.',
                'Read docker --context factory-isolated compose logs --tail 60 ' + name + '; health alone does not establish admission readiness.')
    ledger = sources['ledger']['data']; jobs = sources['jobs']['data']; n8n = sources['n8n']['data']; maintenance = sources['maintenance']['data']
    if ledger:
        slot = ledger['slot']
        if slot['hold_reason']:
            add('slot_held', 'Runner slot is held: ' + json.dumps(str(slot['hold_reason'])[:512]),
                'Inspect the original attempt and exact stopped/effect evidence before release; do not replace the attempt.')
        if slot['attempt_id'] or ledger['unreleased_count']:
            ids = ', '.join(a['id'] + ' (issue #' + str(a['issue_number']) + ')' for a in ledger['unreleased_attempts'])
            add('task_owned', 'Runner retains work: ' + (ids or str(slot['attempt_id'])),
                'If progressing, let the task finish and collect. Otherwise inspect its original jobs/effects; do not rebuild or clear the slot.')
        for row in ledger['unresolved_effects']:
            add('task_effect_unresolved', row['kind'] + ' is ' + row['status'] + ' for attempt ' + row['attempt_id'],
                'Read back the exact original effect before retrying; a timeout is not permission to repeat a write.')
        for row in ledger['unresolved_writes']:
            add('github_write_unresolved', 'GitHub request ' + row['request_id'] + ' is ' + str(row['state'] or 'missing its receipt') + '.',
                'Inspect that request receipt and exact GitHub result. Never submit the write again under a fresh request ID.')
        for lease in ledger['active_issue_leases']:
            add('issue_lease_active', 'Broker issue lease ' + lease['issue_key'] + ' is held by ' + str(lease['owner']) + '.',
                'Correlate that owner with its n8n execution and original write receipts. A live cycle may finish normally; never invent a new owner or clear an uncertain lease.')
    if jobs:
        if not jobs['inventory_recorded'] or jobs['inventory_uncertain'] or jobs['orphan_count']:
            add('job_inventory_unresolved', 'Job inventory is absent, uncertain or retains orphan fingerprints.',
                'Reconcile the original job/container identities and independent stop evidence; disappearance alone cannot clear ownership.')
        for job in jobs['pending_jobs']:
            add('job_unreconciled', job['stage'] + ' job ' + job['job_id'] + ' for attempt ' + job['attempt_id'] + ' is ' + job['state'] + '.',
                'Inspect the original job; live work may need to finish, or stopped output may need collection. Do not remove unconfirmed output.')
    if sources['live_tasks']['data'] and sources['live_tasks']['data']['count'] and ledger and not ledger['slot']['attempt_id']:
        add('live_jobs_without_slot', 'Live task containers exist while the runner slot is empty.',
            'Check whether owner qualification is in progress and identify each job before any maintenance. An empty slot does not prove stopped jobs.')
    if n8n:
        guard = n8n['guard'][0]
        if guard['busy']:
            owner = str(guard.get('execution_id'))
            active = n8n['guard_owner_active']
            add('refinement_busy', 'Refinement guard owner ' + owner + (' is listed active.' if active else ' is not listed active; its stopped state is unproven.'),
                'Inspect that n8n execution and its effects. Wait for normal completion if progressing; never reset busy automatically.')
        counts = n8n['active_counts']
        if counts.get('new') or counts.get('waiting'):
            add('polls_pending', 'n8n pending executions: ' + ', '.join(k + '=' + str(v) for k, v in counts.items()),
                'Observe whether the queue drains and inspect n8n logs if it persists. Do not cancel or replay executions from a snapshot alone.')
        for poll in n8n.get('latest_finished', []):
            if poll['status'] != 'success':
                add('poll_failed', 'Latest finished poll for workflow ' + poll['workflowId'] + ' is ' + poll['status'] + ' (execution ' + str(poll['id']) + ').',
                    'Inspect that n8n execution and runner receipts before retrying. Older failures followed by a successful poll are not reported here.')
    if maintenance:
        phase = maintenance['phase']
        if phase == 'paused' and ledger and not ledger['paused']:
            add('pause_state_mismatch', 'Receipt says paused but runner admission is resumed.',
                'Inspect the receipt and finish a coordinated regular pause after work is reconciled; do not assume scheduling and admission agree.')
        if maintenance['unresolved_publications'] or phase in ('entering', 'restoring', 'restore_failed'):
            add('maintenance_incomplete', 'Pause/resume receipt phase: ' + str(phase) + '; unresolved intents: ' + ', '.join(maintenance['unresolved_publications']),
                'Inspect the retained maintenance.json and exact n8n publication state. Do not discard the receipt or blindly repeat a publication.')
        if n8n and phase in ('paused', 'complete'):
            for w in n8n['workflows']:
                kind = next(k for k, id in report['workflow_ids'].items() if id == w['id'])
                old = maintenance['original'][kind]
                expected = None if phase == 'paused' else old['published']
                if w['activeVersionId'] != expected or w['versionId'] != old['saved']:
                    add('publication_changed', kind + ' no longer matches the saved pause/restore set.',
                        'Review the saved/published versions and receipt. Intentional graph changes require owner manual adoption; never publish a newer draft automatically.')
    if ledger and ledger['paused']:
        action = 'After other findings are resolved, run manage.py resume to validate the plan; apply only if it passes. Initial publication remains manual without a saved set.'
        if maintenance and maintenance['phase'] == 'complete':
            action = 'Admission was paused outside the completed scheduling cycle. After work is reconciled, use regular manage.py pause to coordinate a new cycle, then resume plan/apply.'
        add('runner_paused', 'Runner admission is paused.', action)
    report['summary'] = 'Inspection found conditions to review.' if findings else 'No blockers observed in these snapshots; admission readiness was not checked.'


def render(report):
    lines = [report['summary']]
    for name, state in (report['sources']['services']['data'] or {}).items():
        lines.append(name + ': ' + state['state'] + ', container health ' + str(state['container_health'] or 'not recorded'))
    ledger = report['sources']['ledger']['data']
    if ledger: lines.append('Runner admission: ' + ('paused' if ledger['paused'] else 'resumed') + '; slot: ' + str(ledger['slot']['attempt_id'] or 'empty'))
    n8n = report['sources']['n8n']['data']
    if n8n: lines.append('Workflows published: ' + str(sum(bool(w['activeVersionId']) for w in n8n['workflows'])) + '/' + str(len(n8n['workflows'])) + '; active/queued executions: ' + str(n8n['active_count']))
    if n8n:
        lines.append('Refinement guard: ' + ('busy (owner ' + str(n8n['guard'][0].get('execution_id')) + ')' if n8n['guard'][0]['busy'] else 'free'))
        kinds = {id: kind for kind, id in report['workflow_ids'].items()}
        lines.append('Latest finished polls: ' + (', '.join(kinds[p['workflowId']] + ' ' + p['status'] + ' #' + str(p['id']) for p in n8n.get('latest_finished', [])) or 'none recorded'))
    jobs = report['sources']['jobs']['data']
    if jobs: lines.append('Retained jobs: ' + str(sum(jobs['states'].values())) + '; needing review: ' + str(jobs['pending_count']))
    maintenance = report['sources']['maintenance']['data']
    if maintenance: lines.append('Pause/resume receipt: ' + str(maintenance['phase'] or 'absent'))
    for finding in report['findings']:
        lines += ['', finding['message'], 'Next: ' + finding['next_action']]
    lines += ['', 'At most ' + str(LIMIT) + ' records per diagnostic category are shown; --json includes counts.', report['snapshot_note']]
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Structured diagnostic snapshots and findings')
    args = parser.parse_args()
    try:
        v = private_json(metadata_path())
        report = inspect_deployment(v)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError):
        parser.exit(1, 'Inspection unavailable: check the dedicated factory-isolated Engine and private deployment metadata. No retained state was changed.\n')
    print(json.dumps(report, indent=2) if args.json else render(report))
