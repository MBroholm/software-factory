"""One owner-authorized recovery of #42's pre-dispatch result-comment denial.

No CLI/API extension, automatic retry or slot reset. Used only with drained,
unpublished workflows and the exact installed broker fix. All old receipts stay.
"""
import json
from factory_runner.contracts import canonical,digest
from factory_runner.ledger import Conflict

ATTEMPT='2926bd69-e928-576e-bf68-18fba40d08f9'
SHUTDOWN={'closure_reference':'factory-service-shutdown','reason':'Container service stopping'}
HEAD='21e9ec422d22db351ba927298ebd299d7f1c20f5'
BODY_HASH='91346bd1376bf4f1e3f898b1461747674c81fcf641cfe85d3a7b37cf0bdb4109'


def require(ok,message):
    if not ok:raise Conflict(message)


def recover(ledger,policy,broker,attempt,*,apply=False,expected_head=None,expected_body_hash=None):
    a=ledger.get(attempt);slot=ledger.slot()
    require(slot['attempt_id']==attempt and not slot['hold_reason'] and a['status']=='terminal' and a['cancellation'] in (None,SHUTDOWN) and a['result']['outcome']=='done' and not a['result']['cancelled'],'Exact owned completed attempt required')
    require(a['result']['pushed_sha']==expected_head,'Verified head changed')
    pending=[e for e in a['effects'] if e['status']!='confirmed']
    require(len(pending)==1 and pending[0]['kind']=='comment' and digest(pending[0]['content'])==expected_body_hash,'Only exact pending result comment permitted')
    with ledger.connect() as c:
        rows=c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent' AND json_extract(body,'$.request.operation')='post_comment' AND json_extract(body,'$.request.arguments.purpose')='result' AND json_extract(body,'$.request.effect.attempt_id')=?",(attempt,)).fetchall()
    require(len(rows)==1,'Exactly one original result request required')
    intent=json.loads(rows[0][0]);r=intent['request'];rid=r['request_id']
    require(r['effect']=={'attempt_id':attempt,'generation':slot['generation'],'source_digest':a['payload']['source']['source_digest']} and r['arguments']=={'issue_number':a['issue_number'],'purpose':'result','body':pending[0]['content']['body']},'Original request/effect changed')
    method,path,body,page=broker.plan(r,'orchestrator')
    require(method=='POST' and path==intent['path'] and intent['method']=='POST' and body==pending[0]['content'] and page is None,'Original fixed comment route required')
    history=ledger.evidence_history('broker_request',rid)
    require(len(history)==2 and history[0]['body']['state']=='intent' and history[1]['body']['state']=='definitive_failure' and history[1]['body']['upstream_status']==403 and 'completed_at' not in history[1]['body'],'Only exact local pre-dispatch denial is recoverable; no replay after dispatch/uncertainty')
    receipt=history[0]['body']
    require(receipt['request_hash']==digest(r) and receipt['intended_effect_hash']==digest({'method':method,'path':path,'body':body}),'Original request receipt changed')
    import time
    with policy.transport.bounded(time.monotonic()+15):snapshot=policy._snapshot(a['issue_number'])
    require(not any(c.get('body')==body['body'] or ('factory:result:v3 ' in c.get('body','') and attempt in c['body']) for c in snapshot['comments']),'Existing result comment requires readback, not a POST')
    policy._verifier(snapshot).verify(a['payload'],building=True)
    report={'verified':True,'applied':False,'attempt':attempt,'request_id':rid,'issue':a['issue_number'],'verified_head':expected_head,'pending_content_hash':expected_body_hash,'coding_retried':False,'service_shutdown_marker_to_reconcile':a['cancellation']}
    if not apply:return report
    with ledger.tx() as c:
        require(ledger._get(c,attempt)==a and dict(ledger._owned(c,attempt))==slot,'Attempt/slot changed')
        latest=c.execute("SELECT body FROM advanced_events WHERE kind='broker_request' AND identity=? ORDER BY sequence DESC LIMIT 1",(rid,)).fetchone()
        require(json.loads(latest[0])==history[-1]['body'],'Original receipt changed; never repeat recovery')
        policy._event(c,'owner_denied_result_recovery',rid,{'authorization':'Owner 2026-12-16 explicitly authorized exact pending comment and QA handoff','prior_receipt_hash':digest(history[-1]['body']),'attempt':attempt,'body_hash':expected_body_hash,'verified_head':expected_head,'upstream_not_dispatched':True})
        if a['cancellation']:
            policy._event(c,'owner_completed_shutdown_reconciliation',attempt,{'original_cancellation':a['cancellation'],'result_hash':digest(a['result']),'verified_head':expected_head,'owner_authorized_completion':True})
            c.execute('UPDATE attempts SET cancellation=NULL WHERE id=?',(attempt,))
        receipt={**receipt,'recorded_at':ledger.clock()}
        broker._event(c,rid,receipt)
    # Fresh normal independent policy and readiness checks immediately before POST.
    try:broker._authorize(r)
    except Exception:
        with ledger.tx() as c:broker._event(c,rid,{**receipt,'state':'definitive_failure','upstream_status':403})
        raise
    try:
        status,data=broker._request(method,path,body)
        result=broker._outcome(r,receipt,status,data,page)
    except Exception:
        result={**receipt,'state':'unknown'}
    result['completed_at']=ledger.clock()
    with ledger.tx() as c:broker._event(c,rid,result)
    require(result['state']=='confirmed','Publication uncertain/failed; inspect original request; do not repeat')
    policy.confirmed(r,result)
    # Independently read the exact unedited owner comment before confirming effect.
    with policy.transport.bounded(time.monotonic()+15):after=policy._snapshot(a['issue_number'])
    matches=[c for c in after['comments'] if c['body']==body['body']]
    require(len(matches)==1 and matches[0]['id']==result['data']['id'] and matches[0]['user']['id']==policy.owner_id and matches[0]['created_at']==matches[0]['updated_at'],'Exact comment readback required')
    ledger.effect(attempt,'comment',{'phase':'confirmed','content':body,'external':{'comment_id':matches[0]['id']}})
    return {**report,'applied':True,'comment_id':matches[0]['id'],'comment_confirmed':True,'slot_retained_for_normal_QA_collection':True}


def finish_handoff(ledger,policy,broker,attempt,expected_head,comment_id):
    import time,uuid
    a=ledger.get(attempt);slot=ledger.slot()
    require(slot['attempt_id']==attempt and not slot['hold_reason'] and not a['cancellation'] and a['status']=='terminal' and a['result']['outcome']=='done' and a['result']['pushed_sha']==expected_head,'Exact completed task required for QA')
    require(all(e['status']=='confirmed' for e in a['effects']) and not any(e['kind']=='state' for e in a['effects']),'Only first QA handoff with all existing effects confirmed permitted')
    comment=next(e for e in a['effects'] if e['kind']=='comment')
    require(comment['external']=={'comment_id':comment_id},'Exact recovered comment required')
    with policy.transport.bounded(time.monotonic()+15):snapshot=policy._snapshot(a['issue_number'])
    require([l['name'] for l in snapshot['issue']['labels'] if l['name'] in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')]==['Building'],'Exact Building state required')
    pr=next(e for e in a['effects'] if e['kind']=='pr')
    ledger.effect(attempt,'state',{'phase':'intent','content':{'state':'Your QA'},'external':None})
    scope={'attempt_id':attempt,'generation':slot['generation'],'source_digest':a['payload']['source']['source_digest']}
    for op in ('add_state','remove_state'):
        req={'contract_version':2,'request_id':str(uuid.uuid4()),'repository':policy.repository,'operation':op,'arguments':{'issue_number':a['issue_number'],'from_state':'Building','to_state':'Your QA'},'effect':scope}
        receipt=broker.execute(req,role='orchestrator')
        require(receipt['state']=='confirmed','QA transition unconfirmed; inspect original request, never repeat')
    with policy.transport.bounded(time.monotonic()+15):after=policy._snapshot(a['issue_number'])
    require(after['issue']['state']=='open' and [l['name'] for l in after['issue']['labels'] if l['name'] in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')]==['Your QA'],'Final QA state readback required')
    pulls=[p for p in after['pulls'] if p['number']==pr['external']['number']]
    require(len(pulls)==1 and pulls[0]['head']['sha']==expected_head and pulls[0]['body']==pr['content']['body'],'Final exact PR/head required')
    ledger.effect(attempt,'state',{'phase':'confirmed','content':{'state':'Your QA'},'external':{'issue_number':a['issue_number'],'state':'Your QA'}})
    ledger.release(attempt,{'generation':slot['generation'],'stopped_proof':a['result']['stopped_proof'],'stopped_proofs':a['result']['stopped_proofs'],'publication':{'state':'Your QA','pr_number':pr['external']['number']}})
    return {'attempt':attempt,'issue':a['issue_number'],'pr':pr['external']['number'],'comment_id':comment_id,'verified_head':expected_head,'state':'Your QA','slot_released':True,'coding_retried':False,'approval_granted':False,'merge_performed':False}


def main():
    import sys
    from factory_runner.config import Config,preflight
    from factory_runner.ledger import Ledger
    from factory_runner.state_fence import attach
    from factory_runner.execution import LocalExecution
    from factory_runner.broker_policy import BrokerPolicy
    from factory_runner.github_broker import Broker,GitHubTransport
    metadata=json.load(sys.stdin)
    require(not metadata['active'] and len(metadata['workflows'])==4 and all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows']) and len(metadata['guard'])==1 and metadata['guard'][0]['busy']==0,'Four unpublished workflows, no writers and free guard required')
    c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);attach(l,c);client=LocalExecution.from_config(c.execution_config)
    try:
        ready=lambda:preflight(c,l,client,allow_occupied=True)['ok']
        require(ready(),'Current occupied package readiness required')
        inventory=client.recovery();require(inventory.get('quiescent') and inventory.get('inventory_verified'),'Fresh stopped inventory required')
        a=l.get(ATTEMPT);proofs={p['execution']['job_id']:p for p in a['result']['stopped_proofs']}
        require(len(proofs)==len(a['executions']) and len(proofs)>0,'All registered stopped proofs required')
        for ref in a['executions']:
            j=client.status(ref,deadline=a['deadline']);require(j['state']=='stopped' and j['stopped_proof']==proofs[ref['job_id']] and not j.get('output_hold'),'Original stopped job proof required')
        p=BrokerPolicy(l,c.repository,c.owner_id,GitHubTransport(c.repository,c.credentials['github_orchestrator']))
        b=Broker(l,c.repository,c.owner_id,p.transport,authorize=p,write_ready=ready)
        if '--finish' in sys.argv:
            print(json.dumps(finish_handoff(l,p,b,ATTEMPT,HEAD,7769885587)))
        else:print(json.dumps(recover(l,p,b,ATTEMPT,apply='--apply' in sys.argv,expected_head=HEAD,expected_body_hash=BODY_HASH)))
    finally:client.close()

if __name__=='__main__':main()
