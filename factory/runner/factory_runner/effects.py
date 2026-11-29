"""Intent-before-write journal. An unknown write never becomes permission to retry."""
from contextlib import contextmanager

from .contracts import canonical, digest
from .ledger import Conflict

KINDS={'attempt','building','dispatch','push','pr','comment','state','closure_state','scope_refinement'}
def journal(ledger,id,kind,b):
    if kind not in KINDS: raise ValueError('unknown effect kind')
    conflict=False
    with ledger.tx() as c:
        a=ledger._get(c,id)
        if kind=='closure_state' and (not a['cancellation'] or b['content']!={'state':'Done'}):
            raise Conflict('closure state requires cancelled attempt and Done intent')
        old=next((e for e in a['effects'] if e['kind']==kind),None)
        if not old:
            if not (kind=='scope_refinement' and a['status']=='released' and a['question'] and not a['question']['consumed_by_attempt']): ledger._owned(c,id)
            if b['phase']!='intent' or b['external'] is not None: raise Conflict('intent required first')
            if a['cancellation'] and kind not in {'state','closure_state'}: raise Conflict('publication cancelled')
            c.execute('INSERT INTO effects VALUES(?,?,?,?,?,?,?)',(id,kind,digest(b['content']),canonical(b['content']),'pending',None,ledger.clock()))
        elif old['intent_hash']!=digest(b['content']) or (old['status']=='confirmed' and (b['phase']=='unknown' or (b['phase']=='confirmed' and old['external']!=b['external']))):
            conflict=True
            c.execute('UPDATE reservation SET hold_reason=? WHERE attempt_id=?',('effect conflict: '+kind,id))
        elif b['phase']=='confirmed':
            if not b['external']: raise Conflict('external confirmation required')
            c.execute("UPDATE effects SET status='confirmed',external=?,observed_at=? WHERE attempt_id=? AND kind=?",(canonical(b['external']),ledger.clock(),id,kind))
        elif b['phase']=='unknown':
            c.execute("UPDATE effects SET status='unknown',observed_at=? WHERE attempt_id=? AND kind=?",(ledger.clock(),id,kind))
            c.execute('UPDATE reservation SET hold_reason=? WHERE attempt_id=?',('unknown effect: '+kind,id))
        if b['phase']=='confirmed':
            unresolved=c.execute("SELECT 1 FROM effects WHERE attempt_id=? AND status='unknown'",(id,)).fetchone()
            if not unresolved:
                c.execute('UPDATE reservation SET hold_reason=NULL WHERE attempt_id=? AND hold_reason=?',(id,'unknown effect: '+kind))
        # Replaying an intent returns the existing state; callers must inspect it before external IO.
        result=ledger._get(c,id)
    if conflict: raise Conflict('effect content/confirmation conflict; held')
    return result

@contextmanager
def push_dispatch(ledger, attempt_id, content):
    # Order cancellation and process spawn with the same SQLite writer lock.
    # The caller waits for Git outside this transaction.
    with ledger.tx() as c:
        ledger._owned(c, attempt_id)
        attempt = ledger._get(c, attempt_id)
        push = next((e for e in attempt['effects'] if e['kind'] == 'push'), None)
        if (attempt['status'] != 'running' or not push or push['status'] != 'pending'
                or push['intent_hash'] != digest(content)):
            raise Conflict('matching pending push intent required')
        cancelled = bool(attempt['cancellation'])
        if cancelled:
            c.execute(
                "UPDATE effects SET status='confirmed', external=?, observed_at=? "
                "WHERE attempt_id=? AND kind='push'",
                (canonical({'outcome':'not_issued'}), ledger.clock(), attempt_id),
            )
        yield not cancelled


def release(ledger,id,b):
    with ledger.tx() as c:
        a=ledger._get(c,id); s=c.execute('SELECT * FROM reservation WHERE id=1').fetchone()
        if a['status']=='released' and s['attempt_id'] is None and s['generation']==b['generation'] and a['release_evidence']==b: return a
        ledger._owned(c,id,b['generation'])
        if s['hold_reason']: raise Conflict('reservation held')
        r=a['result']
        if a['status']!='terminal' or not r or not r['stopped_proof'] or r['stopped_proof']!=b['stopped_proof']: raise Conflict('no trusted stopped proof')
        if any(e['status']!='confirmed' for e in a['effects']): raise Conflict('effects unresolved')
        effects={e['kind']:e for e in a['effects']}; target=b['publication']['state']
        expected='Done' if a['cancellation'] else {'done':'Your QA','question':'Waiting for you','stuck':'Stuck'}[r['outcome']]
        if target!=expected: raise Conflict('publication outcome mismatch')
        state_effect=effects.get('closure_state',effects.get('state',{})) if a['cancellation'] else effects.get('state',{})
        state=state_effect.get('external',{})
        if state.get('state')!=target or state.get('issue_number')!=a['issue_number']: raise Conflict('state unconfirmed')
        if expected=='Your QA':
            pr=effects.get('pr',{}).get('external',{}); push=effects.get('push',{}).get('external',{})
            if not r['pushed_sha'] or push.get('sha')!=r['pushed_sha'] or pr.get('sha')!=r['pushed_sha'] or pr.get('number')!=b['publication'].get('pr_number'): raise Conflict('PR/push mismatch')
        elif expected!='Done' and not effects.get('comment',{}).get('external',{}).get('comment_id'): raise Conflict('comment unconfirmed')
        c.execute("UPDATE attempts SET status='released',release_evidence=? WHERE id=?",(canonical(b),id))
        c.execute('UPDATE reservation SET attempt_id=NULL,release_evidence=? WHERE id=1',(canonical(b),))
        return ledger._get(c,id)
