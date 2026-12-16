"""Dated owner-authorized recovery of #57's exhausted Gemini 503 execution.

Not automatic recovery. Keep stopped-execution, source and all receipt checks.
"""
import json,hashlib,time
ISSUE=57
EXECUTION='18964'
OWNER='refine:'+EXECUTION
STATES={'Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck'}

def require(ok,message):
    if not ok:raise ValueError(message)

def source_hash(snapshot):
    i=snapshot['issue'];lf=lambda x:x.replace('\r\n','\n').replace('\r','\n')
    value={'title':lf(i['title']),'body':lf(i['body']),'owner_comments':[]}
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def validate(metadata,slot,lease,guard,snapshot,receipts,allowed_state='Refining'):
    require(len(metadata['workflows'])==4 and not metadata['active'] and all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows']),'Four inactive workflows and no writers required')
    failed=metadata['failure']
    require(str(failed['id'])==EXECUTION and failed['status']=='error' and failed['last']=='Evaluate generation attempt' and failed['error']=='Gemini HTTP 503 UNAVAILABLE after 3 attempts; retries exhausted; retain guard [line 41]','Exact stopped exhausted-503 execution required')
    require(not any(n in failed['nodes'] for n in ('Validate and render','Post refinement','Post refined task','Add Ready','Release control')),'No possible refinement publication allowed')
    rows=metadata['guard'];require(len(rows)==1 and rows[0]['key']=='global' and rows[0]['busy']==1 and rows[0]['execution_id']==EXECUTION and rows[0]['issue_number']==ISSUE,'Exact held guard owner required')
    require(slot['attempt_id'] is None and not slot['hold_reason'],'Empty coding slot required')
    require(lease=={'owner':OWNER,'state':'active'} and guard and guard['kind']=='refine' and guard['plan']['original_state']=='Ideas','Exact active original refinement lease required')
    i=snapshot['issue'];require(i['number']==ISSUE and i['state']=='open' and [l['name'] for l in i['labels'] if l['name'] in STATES]==[allowed_state],'Exact live issue state required')
    require(not snapshot['comments'] and source_hash(snapshot)==guard['source_digest'],'Unchanged first-refinement source and no comments required')
    require(len(receipts)==2 and {r['operation'] for r in receipts}=={'add_state','remove_state'} and all(r['state']=='confirmed' and r['effect']['guard_execution_id']==OWNER and r['arguments']=={'issue_number':ISSUE,'from_state':'Ideas','to_state':'Refining'} for r in receipts),'Only two confirmed entry-label writes permitted')
    return {'verified':True,'execution':EXECUTION,'issue':ISSUE,'source_digest':guard['source_digest'],'confirmed_entry_requests':sorted(r['request_id'] for r in receipts),'no_published_refinement':True}

def main():
    import sys
    from factory_runner.config import Config
    from factory_runner.ledger import Ledger
    from factory_runner.state_fence import attach
    from factory_runner.broker_policy import BrokerPolicy
    from factory_runner.github_broker import GitHubTransport
    from factory_runner.contracts import digest
    metadata=json.load(sys.stdin);c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);attach(l,c)
    t=GitHubTransport(c.repository,c.credentials['github_orchestrator']);p=BrokerPolicy(l,c.repository,c.owner_id,t)
    lease=p._latest('broker_guard_lease',c.repository+':57');guard=p._latest('broker_guard',OWNER)
    with t.bounded(time.monotonic()+15):snapshot=p._snapshot(ISSUE)
    require(snapshot['issue']['user']['id']==c.owner_id,'Configured owner issue required')
    latest={}
    with l.connect() as db:
        rows=db.execute("SELECT body FROM advanced_events WHERE kind='broker_request' AND json_extract(body,'$.effect.guard_execution_id')=? ORDER BY sequence",(OWNER,)).fetchall()
        for row in rows:
            r=json.loads(row[0]);latest[r['request_id']]=r
        receipts=[]
        for rid,r in latest.items():
            intent=l.evidence_history('broker_intent',rid)[0]['body']['request'];require(digest(intent)==r['request_hash'],'Entry request identity changed')
            receipts.append({**r,'arguments':intent['arguments']})
    report=validate(metadata,l.slot(),lease,guard,snapshot,receipts)
    if '--apply' not in sys.argv:print(json.dumps({**report,'applied':False}));return
    key=c.repository+':57'
    def audit(action,value):
        with l.tx() as db:p._event(db,'owner_refine_503_recovery',key,{'execution':EXECUTION,'action':action,'owner_authorization':'Owner explicitly authorized exact lease/guard recovery, temporary unpublish/drain and restore','proof':value})
    audit('rollback_Refining_to_Ideas_intent',report)
    # No write retries: any uncertain result stops for readback, retaining busy.
    with t.bounded(time.monotonic()+15):
        status,_=t.request('POST','issues/57/labels',{'labels':['Ideas']});require(status==200,'Ideas addition unconfirmed; inspect, do not repeat')
        current=p._snapshot(ISSUE);require(source_hash(current)==report['source_digest'] and not current['comments'],'Source changed during rollback')
        require({x['name'] for x in current['issue']['labels'] if x['name'] in STATES}=={'Ideas','Refining'},'Partial rollback state unexpected')
        audit('remove_Refining_intent',{'source_digest':report['source_digest']})
        status,_=t.request('DELETE','issues/57/labels/Refining');require(status==200,'Refining removal unconfirmed; inspect, do not repeat')
        current=p._snapshot(ISSUE)
    validate(metadata,l.slot(),lease,guard,current,receipts,allowed_state='Ideas')
    with l.tx() as db:
        require(p._latest('broker_guard_lease',key)==lease and p._latest('broker_guard',OWNER)==guard,'Refinement lease/plan changed')
        slot=db.execute('SELECT attempt_id,hold_reason FROM reservation WHERE id=1').fetchone();require(not any(slot),'Coding ownership changed')
        p._event(db,'broker_guard_recovery',key,{**report,'owner_authorized':True,'rollback_to_Ideas_confirmed':True})
        p._event(db,'broker_guard',OWNER,{'kind':'retired','source_digest':guard['source_digest'],'recovery':report})
        p._event(db,'broker_guard_lease',key,{'owner':OWNER,'state':'abandoned'})
    print(json.dumps({**report,'applied':True,'issue_state':'Ideas','lease_retired':True,'n8n_guard_changed':False}))

if __name__=='__main__':main()
