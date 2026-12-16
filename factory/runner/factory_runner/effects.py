"""Intent-before-write journal. An unknown write never becomes permission to retry."""
from contextlib import contextmanager
from .contracts import canonical, digest, validate_execution
from .ledger import Conflict
KINDS = {'attempt', 'building', 'dispatch', 'push', 'pr', 'comment', 'state', 'closure_state', 'scope_refinement', 'flagged'}
WARNING = 'The agent changed existing tests or repository automation and may have made tests pass by changing the tests. Review these changes.'

def require_verification(c, a, sha=None):
    reference = a.get('verification')
    if not reference:
        raise Conflict('passing verification reference required')
    row = c.execute("SELECT body FROM advanced_events WHERE kind='verification' AND identity=? ORDER BY sequence DESC LIMIT 1", (reference['verification_id'],)).fetchone()
    candidate = c.execute("SELECT body FROM advanced_events WHERE kind='candidate' AND identity=? ORDER BY sequence DESC LIMIT 1", (a['id'],)).fetchone()
    if not row or not candidate:
        raise Conflict('runner-owned candidate/verification missing')
    import json
    record = json.loads(row[0])
    source = json.loads(candidate[0])
    if record['verdict'] != 'passed' or record['attempt_id'] != a['id']:
        raise Conflict('exact attempt has no passing verification')
    for key in ('verification_id', 'policy_hash', 'candidate_sha', 'content_hash'):
        if record[key] != reference[key]:
            raise Conflict('verification reference changed')
    if any((record[k] != source[k] for k in ('attempt_id', 'candidate_sha', 'tree_id', 'content_hash'))):
        raise Conflict('candidate changed after verification')
    agent = source.get('stopped_agent_proof')
    if not agent or agent.get('backend') != 'docker-v1' or agent.get('evidence_path') != 'normal' or (agent['inspection']['exit_code'] != 0) or agent['inspection']['oom_killed']:
        raise Conflict('normally completed agent proof required')
    if sha is not None and sha != record['candidate_sha']:
        raise Conflict('publication SHA is not verified')
    return record

def journal(ledger, id, kind, b):
    if kind not in KINDS:
        raise ValueError('unknown effect kind')
    conflict = False
    with ledger.tx() as c:
        a = ledger._get(c, id)
        if kind == 'flagged':
            if not a['result'] or not a['result'].get('flagged'):
                raise Conflict('Flagged requires matching factory result')
            record = require_verification(c, a, a['result']['pushed_sha'])
            if b['content'] != {'label': 'Flagged', 'body': WARNING, 'marker': record['verification_id']}:
                raise Conflict('Flagged warning/result identity mismatch')
            if b['phase'] == 'confirmed' and b['external'] != {'issue_number': a['issue_number'], 'label': 'Flagged'}:
                raise Conflict('Flagged label readback required')
        if kind in ('push', 'pr') or (kind == 'state' and b['content'].get('state') == 'Your QA'):
            record = require_verification(c, a, b['content'].get('sha') if kind == 'push' else None)
            if kind == 'pr' and (not a['result'] or a['result']['outcome'] != 'done' or a['result']['pushed_sha'] != record['candidate_sha']):
                raise Conflict('verified pushed result required for PR')
            if (a.get('result') or {}).get('flagged'):
                if kind == 'pr' and not a['payload'].get('review') and WARNING not in b['content'].get('body', ''):
                    raise Conflict('verified test-change warning required')
                if kind == 'state' and (not any((e['kind'] == 'flagged' and e['status'] == 'confirmed' for e in a['effects']))):
                    raise Conflict('Flagged readback must precede QA transition')
        if kind=='pr' and a['payload'].get('review'):
            review=a['payload']['review']
            if b['content']!={'body':review['pr_body'],'title':review['pr_title'],'head':a['payload']['branch'],'base':'main'}:raise Conflict('existing review PR content changed')
        if kind == 'closure_state' and (not a['cancellation'] or b['content'] != {'state': 'Done'}):
            raise Conflict('closure state requires cancelled attempt and Done intent')
        old = next((e for e in a['effects'] if e['kind'] == kind), None)
        if not old:
            if not (kind == 'scope_refinement' and a['status'] == 'released' and a['question'] and (not a['question']['consumed_by_attempt'])):
                ledger._owned(c, id)
            if b['phase'] != 'intent' or b['external'] is not None:
                raise Conflict('intent required first')
            if a['cancellation'] and kind not in {'state', 'closure_state'}:
                raise Conflict('publication cancelled')
            c.execute('INSERT INTO effects VALUES(?,?,?,?,?,?,?)', (id, kind, digest(b['content']), canonical(b['content']), 'pending', None, ledger.clock()))
        elif old['intent_hash'] != digest(b['content']) or (old['status'] == 'confirmed' and (b['phase'] == 'unknown' or (b['phase'] == 'confirmed' and old['external'] != b['external']))):
            conflict = True
            c.execute('UPDATE reservation SET hold_reason=? WHERE attempt_id=?', ('effect conflict: ' + kind, id))
        elif b['phase'] == 'confirmed':
            if not b['external']:
                raise Conflict('external confirmation required')
            c.execute("UPDATE effects SET status='confirmed',external=?,observed_at=? WHERE attempt_id=? AND kind=?", (canonical(b['external']), ledger.clock(), id, kind))
        elif b['phase'] == 'unknown':
            c.execute("UPDATE effects SET status='unknown',observed_at=? WHERE attempt_id=? AND kind=?", (ledger.clock(), id, kind))
            c.execute('UPDATE reservation SET hold_reason=? WHERE attempt_id=?', ('unknown effect: ' + kind, id))
        if b['phase'] == 'confirmed':
            unresolved = c.execute("SELECT 1 FROM effects WHERE attempt_id=? AND status='unknown'", (id,)).fetchone()
            if not unresolved:
                c.execute('UPDATE reservation SET hold_reason=NULL WHERE attempt_id=? AND hold_reason=?', (id, 'unknown effect: ' + kind))
        result = ledger._get(c, id)
    if conflict:
        raise Conflict('effect content/confirmation conflict; held')
    return result

@contextmanager
def push_dispatch(ledger, attempt_id, content):
    with ledger.tx() as c:
        ledger._owned(c, attempt_id)
        attempt = ledger._get(c, attempt_id)
        push = next((e for e in attempt['effects'] if e['kind'] == 'push'), None)
        if attempt['status'] != 'running' or not push or push['status'] != 'pending' or (push['intent_hash'] != digest(content)):
            raise Conflict('matching pending push intent required')
        cancelled = bool(attempt['cancellation'])
        require_verification(c, attempt, content['sha'])
        if attempt['phase'] not in ('verified', 'pushing'):
            raise Conflict('verified phase required before push')
        if cancelled:
            c.execute("UPDATE effects SET status='confirmed', external=?, observed_at=? WHERE attempt_id=? AND kind='push'", (canonical({'outcome': 'not_issued'}), ledger.clock(), attempt_id))
        yield (not cancelled)

def release(ledger, id, b):
    with ledger.tx() as c:
        a = ledger._get(c, id)
        s = c.execute('SELECT * FROM reservation WHERE id=1').fetchone()
        if a['status'] == 'released' and s['attempt_id'] is None and (s['generation'] == b['generation']) and (a['release_evidence'] == b):
            return a
        ledger._owned(c, id, b['generation'])
        if s['hold_reason']:
            raise Conflict('reservation held')
        r = a['result']
        if a['status'] != 'terminal' or not r or r['stopped_proof'] != b['stopped_proof']:
            raise Conflict('no trusted terminal stopped proof')
        if r.get('stopped_proofs') != b.get('stopped_proofs'):
            raise Conflict('all-job stopped proof mismatch')
        refs = a['executions']
        proofs = r.get('stopped_proofs', [])
        by_job = {}
        for proof in proofs:
            validate_execution('stopped_proof', proof)
            if proof['backend'] != 'docker-v1' or proof['execution']['job_id'] in by_job:
                raise Conflict('invalid/duplicate Docker proof')
            by_job[proof['execution']['job_id']] = proof
        if len(by_job) != len(refs) or any((by_job.get(ref['job_id'], {}).get('execution') != ref for ref in refs)):
            raise Conflict('not every registered execution is stopped')
        if not refs and (not r.get('not_dispatched')):
            raise Conflict('no undispatched proof')
        if any((e['status'] != 'confirmed' for e in a['effects'])):
            raise Conflict('effects unresolved')
        effects = {e['kind']: e for e in a['effects']}
        target = b['publication']['state']
        expected = 'Done' if a['cancellation'] else {'done': 'Your QA', 'question': 'Waiting for you', 'stuck': 'Stuck'}[r['outcome']]
        if target != expected:
            raise Conflict('publication outcome mismatch')
        state_effect = effects.get('closure_state', effects.get('state', {})) if a['cancellation'] else effects.get('state', {})
        state = state_effect.get('external', {})
        if state.get('state') != target or state.get('issue_number') != a['issue_number']:
            raise Conflict('state unconfirmed')
        if expected == 'Your QA':
            record = require_verification(c, a, r['pushed_sha'])
            if any((p['evidence_path'] != 'normal' or p['inspection']['exit_code'] != 0 or p['inspection']['oom_killed'] for p in r['stopped_proofs'])):
                raise Conflict('abnormal termination cannot publish success')
            if r.get('flagged'):
                if effects.get('flagged', {}).get('external') != {'issue_number': a['issue_number'], 'label': 'Flagged'}:
                    raise Conflict('Flagged must be confirmed before QA')
                if WARNING not in effects.get('comment' if a['payload'].get('review') else 'pr', {}).get('content', {}).get('body', ''):
                    raise Conflict('PR warning missing')
            pr = effects.get('pr', {}).get('external', {})
            push = effects.get('push', {}).get('external', {})
            if not r['pushed_sha'] or push.get('sha') != r['pushed_sha'] or pr.get('sha') != r['pushed_sha'] or (pr.get('number') != b['publication'].get('pr_number')):
                raise Conflict('PR/push mismatch')
        elif expected != 'Done' and (not effects.get('comment', {}).get('external', {}).get('comment_id')):
            raise Conflict('comment unconfirmed')
        c.execute("UPDATE attempts SET status='released',release_evidence=? WHERE id=?", (canonical(b), id))
        c.execute('UPDATE reservation SET attempt_id=NULL,release_evidence=? WHERE id=1', (canonical(b),))
        ledger._phase(c, id, 'released', a['executions'], a.get('verification'))
        return ledger._get(c, id)
