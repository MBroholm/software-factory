"""One owner-approved test issue through real worker, executor, checks and broker.

No n8n or operational adoption is claimed. Only fixed issue4 is accepted, with
live independent approval/source checks and production effect journals. This
trusted test controller is private, not a production admission/readiness bypass.
"""
import json
from pathlib import Path
import subprocess
import uuid
from factory_runner.config import Config
from factory_runner.worker import Runner
from factory_runner.git import ScopedGitTransport
from factory_runner.contracts import digest

REPO='MBroholm/software-factory-test';OWNER=202449424;NUMBER=4


def transform(kind,data):
    program="""const fs=require('fs'),vm=require('vm');const input=JSON.parse(fs.readFileSync(0,'utf8'));
const names=['refinement-runtime','reservation-runtime','attempt-protocol','collection-runtime','question-runtime','tracking-runtime','publication-runtime'];
let code=names.map(n=>fs.readFileSync('/opt/factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\\n');
code=code.replace('const OWNER_ID = 202449424;','const OWNER_ID = '+input.owner+';').replace("const REPOSITORY = 'MBroholm/software-factory';",'const REPOSITORY = '+JSON.stringify(input.repo)+';');
const expressions={freeze:'initialPayload(d.issue,d.comments,d.events,d.sha,d.policy,2)',retry:'retryPayload(d.issue,d.comments,d.events,d.attempt,d.sha,d.policy)',attempt:'attemptBody(d.attempt)',collect:'factoryCollectionPlan(d.issue,d.comments,d.pulls,d.attempt)'};
if(!expressions[input.kind])throw Error('fixed transform required');process.stdout.write(vm.runInNewContext(code+'\\nJSON.stringify('+expressions[input.kind]+')',{d:input.data},{timeout:1000}));"""
    raw=subprocess.check_output(['/usr/local/bin/node','-e',program],input=json.dumps({'repo':REPO,'owner':OWNER,'kind':kind,'data':data}).encode(),timeout=3)
    return json.loads(raw)


class ScopedFixtureGit(ScopedGitTransport):
    def push_candidate(self,p,candidate,dispatch):
        before={v['path']:v for v in candidate['baseline_manifest']};after={v['path']:v for v in candidate['manifest']}
        changed={name for name in set(before)|set(after) if before.get(name)!=after.get(name)}
        if changed!={'factory_probe.py','tests','tests/test_factory_probe.py'}:
            raise ValueError('fixed fixture changed unexpected source paths')
        return super().push_candidate(p,candidate,dispatch)


def main():
    config=Config.load('/run/factory/runner.toml')
    if config.repository!=REPO or config.owner_id!=OWNER or config.target_kind!='isolated-test':raise ValueError('fixed owner test target required')
    from factory_runner.execution import LocalExecution
    from factory.executor.runtime import Runtime,load_config
    runtime=Runtime(load_config(config.execution_config),admission=lambda:not Path('/run/factory/recover-existing').exists())
    client=LocalExecution(runtime)
    runtime.supervise()
    runner=Runner(config,transport=ScopedFixtureGit(config),ready=lambda:True,client=client)
    # An injected Git transport normally denotes an entirely fake graph. This
    # fixture supplies a real scoped transport plus independently built broker.
    from factory_runner.github_broker import Broker,GitHubTransport
    from factory_runner.broker_policy import BrokerPolicy
    rest=GitHubTransport(REPO,config.credentials['github_orchestrator'])
    authorizer=BrokerPolicy(runner.ledger,REPO,OWNER,rest)
    runner.broker=Broker(runner.ledger,REPO,OWNER,rest,authorize=authorizer,write_ready=lambda:True)
    ledger=runner.ledger;broker=runner.broker
    try:
        recover=Path('/run/factory/recover-existing').exists()
        if recover:
            id=ledger.slot()['attempt_id']
            if not id:raise ValueError('retained owned attempt required')
            attempt=ledger.get(id)
            if attempt['payload']['issue_number']!=NUMBER or attempt['result']['outcome']!='stuck':raise ValueError('only exact interrupted fixture recovery allowed')
            if not runner.reconciler.reconcile(id):raise ValueError('independent stopped ownership remains unresolved')
            attempt=ledger.get(id);frozen={'payload':attempt['payload']}
        else:
            snapshot=authorizer._snapshot(NUMBER)
            status,reference=rest.request('GET','git/ref/heads/main')
            if status!=200 or reference['object']['sha']!=runner.worker.policy.data['reviewed_revision']:
                raise ValueError('reviewed main baseline changed before isolated reservation')
            retry=Path('/run/factory/retry-existing').exists()
            data={**snapshot,'sha':reference['object']['sha'],'policy':config.policy_hash}
            if retry:
                predecessors=ledger.retries()
                if len(predecessors)!=1 or predecessors[0]['payload']['issue_number']!=NUMBER:raise ValueError('exact released retry predecessor required')
                data['attempt']=predecessors[0]
            frozen=transform('retry' if retry else 'freeze',data)
            if frozen['payload']['issue_number']!=NUMBER:raise ValueError('wrong frozen issue')
        # This is a private one-issue fixture controller, with no public runner
        # API, active n8n workflow or ordinary task caller. Approval comes only
        # from the real owner event validated by the production freeze logic.
        if not recover:
            with ledger.tx() as connection:connection.execute('UPDATE control SET paused=0 WHERE id=1')
            _,attempt=ledger.reserve(frozen['id'],frozen['payload']);id=attempt['id']
        generation=ledger.slot()['generation']
        effect={'attempt_id':id,'generation':generation,'source_digest':frozen['payload']['source']['source_digest']}
        def operation(op,args):
            request={'contract_version':2,'request_id':str(uuid.uuid4()),'repository':REPO,'operation':op,'arguments':args,'effect':effect}
            response=broker.execute(request,role='orchestrator')
            if response['state']!='confirmed':raise ValueError('live effect unconfirmed; original request must be reconciled')
            return response['data']
        def intent(kind,content):ledger.effect(id,kind,{'phase':'intent','content':content,'external':None})
        def confirm(kind,content,external):ledger.effect(id,kind,{'phase':'confirmed','content':content,'external':external})
        if not recover:
            building={'state':'Building'};intent('building',building)
            for op in ('add_state','remove_state'):operation(op,{'issue_number':NUMBER,'from_state':'Approved','to_state':'Building'})
            confirm('building',building,{'state':'Building','issue_number':NUMBER})
            marker=transform('attempt',{'attempt':ledger.get(id)});content={'body':marker};intent('attempt',content)
            posted=operation('post_comment',{'issue_number':NUMBER,'purpose':'attempt','body':marker})
            confirm('attempt',content,{'comment_id':posted['id']})
            ledger.accept(id,{'generation':generation,'building':{'issue_number':NUMBER,'state':'Building',
                'source_digest':effect['source_digest'],'marker_comment_id':posted['id']}})
            runner.worker.dispatch(id);runner.worker.run(id)
        attempt=ledger.get(id)
        def plan():
            return transform('collect',{**authorizer._snapshot(NUMBER),'attempt':ledger.get(id)})
        publication=plan();result=attempt['result'];pr=None
        if publication['action']=='wait':raise ValueError('exact stopped ownership remains held; recovery only, never restart')
        if result['outcome']=='done':
            if publication['action']!='create_pr':raise ValueError('fresh attributable review PR required')
            content=publication['pr_content'];intent('pr',content)
            pr=operation('create_pr',{'issue_number':NUMBER,'sha':result['pushed_sha'],**content})
            confirm('pr',content,{'number':pr['number'],'sha':result['pushed_sha']})
            publication=plan()
        if result.get('flagged'):raise ValueError('fixed new-file fixture unexpectedly needs Flagged')
        comment=publication['result_body'] if result['outcome']=='done' else publication['body']
        content={'body':comment};intent('comment',content)
        posted=operation('post_comment',{'issue_number':NUMBER,'purpose':{'done':'result','question':'question','stuck':'failure'}[result['outcome']],'body':comment})
        confirm('comment',content,{'comment_id':posted['id']})
        target=publication['target'];content={'state':target};intent('state',content)
        for op in ('add_state','remove_state'):operation(op,{'issue_number':NUMBER,'from_state':'Building','to_state':target})
        confirm('state',content,{'issue_number':NUMBER,'state':target})
        attempt=ledger.get(id)
        ledger.release(id,{'generation':generation,'stopped_proofs':attempt['result']['stopped_proofs'],
            'stopped_proof':attempt['result']['stopped_proof'],'publication':{'state':target,**({'pr_number':pr['number']} if pr else {})}})
        evidence={'fixture':'owner-approved-isolated-task','repository':REPO,'issue_number':NUMBER,'attempt_id':id,
            'outcome':result['outcome'],'state':target,'pr_url':pr['html_url'] if pr else None,'pushed_sha':result['pushed_sha'],
            'runner_checks':result.get('runner_checks'),'stopped_proofs':result['stopped_proofs'],
            'predecessor':frozen['payload']['predecessor'],
            'owner_retry_approval_event':frozen['payload']['authorization'].get('approval_event'),
            'owner_initial_approval_event':frozen['payload']['authorization']['initial_approval_event'],
            'recovery_only':recover,'new_coding_executions':0 if recover else len(attempt['executions']),
            'n8n_tested':False,'operational_adoption':False,'genuine_operational_run':False}
        Path('/evidence/result.json').write_text(json.dumps(evidence,indent=2))
    finally:
        from factory_runner.lifecycle import pause
        pause(ledger);runtime.shutdown();runner.close(timeout=0)


if __name__=='__main__':main()
