"""Owner forward recovery of a failure journal whose broker POST was never issued.

No replay: a new bounded publication is allowed only if no durable failure broker
intent exists, and the original source/result/proofs and exact pending body match.
"""
import argparse
import inspect
import json
from pathlib import Path
import runpy
import subprocess

REPO=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(REPO))
from factory.setup.deployment import metadata_path
_helpers=runpy.run_path(str(Path(__file__).with_name('recover-not-started.py')))
failure_plan=_helpers['failure_plan']
publish_failure=_helpers['publish_failure']


def recover(ledger,client,policy,broker,metadata,attempt_id,execution_id,owner_record,apply=False):
    import copy
    import time
    from factory_runner.contracts import digest
    from factory_runner.ledger import Conflict
    from factory_runner.ownership import unresolved_broker

    def require(ok,message):
        if not ok:raise Conflict(message)

    require(isinstance(owner_record,str) and 1<=len(owner_record.strip())<=512,'Explicit owner publication review required')
    require(not metadata['writers'] and len(metadata['workflows'])==4,'Four workflows and no active writers required')
    inactive=all(not w['active'] and not w['activeVersionId'] for w in metadata['workflows'])
    if apply:require(inactive,'Deactivate/unpublish all workflows before apply')
    require(str(metadata['failed']['id'])==execution_id and metadata['failed']['status']=='error' and
            isinstance(metadata.get('collect_workflow_id'),str) and
            metadata['failed'].get('workflowId')==metadata['collect_workflow_id'],'Exact failed Collect execution required')
    a=ledger.get(attempt_id);slot=ledger.slot()
    require(a['payload'].get('contract_version')==2 and a['status']=='terminal' and a['result'] and
            a['result']['outcome']=='stuck' and not a['cancellation'] and not a['result']['pushed_sha'] and
            slot['attempt_id']==attempt_id and not slot['hold_reason'],'Owned unheld terminal failure required')
    rows=metadata['rows']
    require(len(rows)==1 and rows[0]['key']=='global' and rows[0]['busy']==0,
            'Free refinement guard required for owner maintenance')
    pending=[e for e in a['effects'] if e['status']!='confirmed']
    require(len(pending)==1 and pending[0]['kind']=='comment' and pending[0]['status']=='pending' and
            {e['kind'] for e in a['effects']}=={'building','attempt','comment'},'Only one pending failure comment is recoverable')
    with ledger.connect() as c:
        require(not unresolved_broker(c),'Uncertain broker effects require exact receipt reconciliation')
        requests=c.execute("SELECT body FROM advanced_events WHERE kind='broker_intent'").fetchall()
        for row in requests:
            request=__import__('json').loads(row[0])['request']
            require(not ((request.get('effect') or {}).get('attempt_id')==attempt_id and
                         request['operation']=='post_comment' and request['arguments'].get('purpose')=='failure'),
                    'A failure broker intent already exists; reconcile the original request instead')
    inventory=client.recovery()
    require(inventory.get('inventory_verified') is True and inventory.get('quiescent') is True,'Fresh quiescent executor inventory required')
    proofs={p['execution']['job_id']:p for p in a['result']['stopped_proofs']}
    require(a['executions'] and len(proofs)==len(a['executions']),'Complete registered stopped proofs required')
    for ref in a['executions']:
        job=client.status(ref,deadline=a['deadline'])
        require(job.get('execution')==ref and job.get('state')=='stopped' and
                job.get('stopped_proof')==proofs.get(ref['job_id']) and not job.get('output_hold') and
                (job.get('result') or {}).get('output_artifact_id'),'Exact stopped job and retained output required')
    with policy.transport.bounded(time.monotonic()+8):snapshot=policy._snapshot(a['issue_number'])
    require([l['name'] for l in snapshot['issue']['labels'] if l['name'] in ('Ideas','Refining','Ready for approval','Approved','Building','Your QA','Done','Waiting for you','Stuck')]==['Building'],
            'Building issue required')
    policy._verifier(snapshot).verify(a['payload'],building=True)
    clean=copy.deepcopy(a);clean['effects']=[e for e in a['effects'] if e['kind']!='comment']
    plan=failure_plan(policy,snapshot,clean)
    require(pending[0]['content']=={'body':plan['body']},'Existing pending body differs from trusted failure plan')
    report={'verified':True,'applied':False,'workflows_inactive':inactive,'attempt':attempt_id,
            'issue_number':a['issue_number'],'target':'Stuck','coding_retried':False,'approval_granted':False}
    if not apply:return report
    with ledger.tx() as c:
        require(ledger._get(c,attempt_id)==a and dict(ledger._owned(c,attempt_id))==slot and
                not unresolved_broker(c),'Attempt or ownership changed during recovery')
        policy._event(c,'owner_unissued_failure_publication',attempt_id,
                      {'execution_id':execution_id,'owner_record':owner_record.strip(),'pending_body_hash':digest(plan['body']),
                       'result_hash':digest(a['result']),'inventory':inventory,'no_prior_broker_intent':True})
    return {**report,'applied':True,**publish_failure(ledger,policy,broker,a,slot,plan)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--attempt',required=True);p.add_argument('--execution',required=True)
    p.add_argument('--owner-record',required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    v=json.loads(metadata_path().read_bytes())
    subprocess.run(['python3',str(REPO/'factory/scripts/compose-operational.py'),'status'],check=True,stdout=subprocess.DEVNULL)
    c=['docker','--context','factory-isolated','compose','--env-file',v['compose_env'],'-p',v['project']]
    c+=['-f',str(REPO/'compose.yml')]
    table=v['control_table_id']
    if not table.isalnum() or not a.execution.isdigit():raise ValueError('Exact table and execution identities required')
    js="const {DatabaseSync}=require('node:sqlite');const d=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:d.prepare('SELECT id,active,activeVersionId FROM workflow_entity').all(),rows:d.prepare('SELECT key,busy,execution_id,issue_number FROM data_table_user_"+table+"').all(),writers:d.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all(),failed:d.prepare('SELECT id,status,workflowId FROM execution_entity WHERE id=?').get("+json.dumps(a.execution)+")}));d.close()"
    m=json.loads(subprocess.run(c+['exec','-T','n8n','node','-e',js],check=True,capture_output=True,text=True,timeout=20).stdout)
    if {w['id'] for w in m['workflows']}!=set(v['workflow_ids'].values()):raise ValueError('Exact workflow identities required')
    m['collect_workflow_id']=v['workflow_ids']['collect']
    payload=json.dumps([m,a.attempt,a.execution,a.owner_record,a.apply])
    code=inspect.getsource(failure_plan)+'\n'+inspect.getsource(publish_failure)+'\n'+inspect.getsource(recover)+'\n'+'''
import json
from factory_runner.config import Config,preflight,secret
from factory_runner.ledger import Ledger
from factory_runner.state_fence import attach
from factory_runner.execution import LocalExecution
from factory_runner.github_broker import Broker,GitHubTransport
from factory_runner.broker_policy import BrokerPolicy
c=Config.load('/run/factory/runner.toml');l=Ledger(c.paths['ledger']);attach(l,c)
x=LocalExecution.from_config(c.execution_config)
p=BrokerPolicy(l,c.repository,c.owner_id,GitHubTransport(c.repository,c.credentials['github_orchestrator']))
def ready():return preflight(c,l,x,allow_occupied=True)['ok']
if not ready():raise ValueError('Current accepted deployment and executor package readiness required')
b=Broker(l,c.repository,c.owner_id,p.transport,authorize=p,write_ready=ready)
print(json.dumps(recover(l,x,p,b,*json.loads('''+repr(payload)+'''))))
'''
    r=subprocess.run(c+['exec','-T','runner','python','-c',code],capture_output=True,text=True,timeout=60)
    if r.returncode:raise SystemExit((r.stderr.strip().splitlines() or ['Recovery refused'])[-1][:512])
    print(r.stdout.strip())


if __name__=='__main__':main()
