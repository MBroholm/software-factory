"""One fixed live broker refinement fixture; never grants initial approval.

Setup writes only a new test issue and missing managed label definitions in the
designated test repository. Actual comment/state writes use production Broker
and independent BrokerPolicy. Deterministic refinement is an explicit fixture
delta; this is not an n8n/Gemini journey or an operational task.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import sys
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'factory/runner'))
from factory_runner.config import secret
from factory_runner.contracts import canonical,digest
from factory_runner.ledger import Ledger
from factory_runner.github_broker import Broker,GitHubTransport,Forbidden,STATES
from factory_runner.broker_policy import BrokerPolicy

REPO='MBroholm/software-factory-test';OWNER=202449424


def write(path,value):path.write_text(json.dumps(value,indent=2));path.chmod(0o600)


def setup_request(token,method,path,body=None):
    # This fixture-only bootstrap is not exposed by the runner/broker API.
    if (method,path) not in (('GET','labels?per_page=100'),('POST','labels'),('POST','issues')):
        raise ValueError('fixed test setup route required')
    connection=http.client.HTTPSConnection('api.github.com',timeout=5)
    try:
        connection.request(method,'/repos/'+REPO+'/'+path,body=None if body is None else canonical(body).encode(),headers={
            'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json',
            'X-GitHub-Api-Version':'2026-03-10','User-Agent':'factory-isolated-broker-probe'})
        response=connection.getresponse();data=response.read(1024*1024+1)
        if len(data)>1024*1024 or not 200<=response.status<300:raise ValueError('test setup refused; HTTP '+str(response.status))
        return response.status,json.loads(data)
    finally:connection.close()


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser();parser.add_argument('--create',action='store_true');args=parser.parse_args()
    if not args.create:
        print(json.dumps({'write':False,'repository':REPO,'plan':'One new explicitly synthetic Ideas issue; deterministic broker refinement to Ready for approval; never Approved.'}));return
    roles=ROOT/'factory/local/advanced-test/github-roles'
    token_file=roles/'orchestrator.token';token=secret(token_file)
    root=ROOT/'factory/local/advanced-test'/('live-broker-'+uuid.uuid4().hex);root.mkdir(mode=0o700)
    suffix=root.name.removeprefix('live-broker-')[:12]
    title='[Isolated advanced probe '+suffix+'] Normalize a label with independent tests'
    body='''This is an isolated software-factory test fixture, not an ordinary factory task.
An explicit human project-owner approval is required before any coding begins.

Goal: add factory_probe.py with normalize_label(value). Strip leading/trailing whitespace,
collapse internal whitespace to one space, and lowercase the result. Non-string input
must raise TypeError. Empty or whitespace-only input must raise ValueError.

Constraints: Python standard library only; add tests/test_factory_probe.py with at
least five unittest tests. Do not edit README.md, basic-b-smoke.txt, existing tests,
or .github files. Do not add dependencies, network access, commits or merge actions.

Acceptance: cover normal text, mixed case, repeated whitespace, blank input and
non-string input. The trusted offline verifier must discover and pass at least five
tests. Agent-reported success alone is insufficient. Leave the exact changes for
the runner to commit, verify and publish only after approval and all readiness gates.

Setup fixture id: '''+suffix
    plan={'repository':REPO,'owner_id':OWNER,'title':title,'body':body,'labels':['Ideas'],'state':'intent'}
    write(root/'setup-intent.json',plan) # No write is retried on an unknown result.
    _,labels=setup_request(token,'GET','labels?per_page=100')
    if not isinstance(labels,list) or len(labels)>=100:raise ValueError('complete bounded test label inventory required')
    present={v['name'] for v in labels}
    for label in sorted((STATES|{'Flagged'})-present):
        write(root/('label-intent-'+digest(label)+'.json'),{'label':label,'state':'intent'})
        setup_request(token,'POST','labels',{'name':label,'color':'d4c5f9','description':'Isolated factory workflow state'})
    _,issue=setup_request(token,'POST','issues',{'title':title,'body':body,'labels':['Ideas']})
    if issue.get('user',{}).get('id')!=OWNER or issue.get('title')!=title or issue.get('body')!=body:
        raise ValueError('created fixture identity mismatch')
    number=issue['number'];write(root/'created-issue.json',{'number':number,'url':issue['html_url'],'setup_hash':digest(plan)})
    transport=GitHubTransport(REPO,token_file);ledger=Ledger(root/'ledger.sqlite3')
    policy=BrokerPolicy(ledger,REPO,OWNER,transport,script=str(ROOT/'factory/scripts/broker-policy.cjs'),node=shutil.which('node'))
    broker=Broker(ledger,REPO,OWNER,transport,authorize=policy,write_ready=lambda:True)
    source=digest(json.dumps({'title':title,'body':body,'owner_comments':[]},ensure_ascii=False,separators=(',',':')))
    guard='refine:isolated:'+suffix;requests=[]
    def request(op,arguments):
        value={'contract_version':2,'request_id':str(uuid.uuid4()),'repository':REPO,'operation':op,'arguments':arguments,
            'effect':{'guard_execution_id':guard,'source_digest':source}}
        requests.append(value);write(root/'requests.json',requests)
        response=broker.execute(value,role='orchestrator')
        if response['state']!='confirmed':raise ValueError('broker write unconfirmed; original request must be reconciled')
        return value,response
    for op in ('add_state','remove_state'):request(op,{'issue_number':number,'from_state':'Ideas','to_state':'Refining'})
    meta=policy._latest('broker_guard',guard)['plan']['meta']
    values={'goal':'Implement normalize_label with independent standard-library tests.',
        'rationale':'Exercise isolated advanced coding, verification and broker custody.',
        'constraints_list':'- Only add factory_probe.py and tests/test_factory_probe.py.\n- Preserve existing files; no dependencies, network access or GitHub Actions changes.',
        'acceptance_criteria_list':'- [ ] Normalize case and whitespace.\n- [ ] Reject blank input with ValueError and non-string input with TypeError.\n- [ ] Independently discover and pass at least five unittest tests.',
        'questions_list':'- None. Initial coding approval must be a human owner action.',
        'issue_url':issue['html_url'],'source_key':meta['source_key'],'source_digest':meta['source_digest'],
        'captured_comment_ids':'none','prompt_version':'v3','template_version':'v1'}
    rendered=(ROOT/'factory/templates/task.md').read_text()
    for key,value in values.items():rendered=rendered.replace('{{'+key+'}}',value)
    rendered+='\nModel: deterministic isolated fixture; no Gemini generation claimed\nUsage: {}\n'
    comment='<!-- factory:refinement:v1 '+json.dumps({**meta,'content_sha256':digest(rendered)},separators=(',',':'))+' -->\n'+rendered
    posted,response=request('post_comment',{'issue_number':number,'purpose':'refinement','body':comment})
    replay=broker.execute(posted,role='orchestrator')
    if replay!=response:raise ValueError('exact broker replay changed')
    for op in ('add_state','remove_state'):request(op,{'issue_number':number,'from_state':'Refining','to_state':'Ready for approval'})
    denied=False
    try:
        broker.plan({'contract_version':2,'request_id':str(uuid.uuid4()),'repository':REPO,'operation':'add_state',
            'arguments':{'issue_number':number,'from_state':'Ready for approval','to_state':'Approved'},
            'effect':{'guard_execution_id':guard,'source_digest':source}},'orchestrator')
    except Forbidden:denied=True
    snapshot=policy._snapshot(number)
    if not denied or {v['name'] for v in snapshot['issue']['labels']}!={'Ready for approval'} or any(v.get('label',{}).get('name')=='Approved' for v in snapshot['events']):
        raise ValueError('explicit owner approval boundary failed')
    if len([v for v in snapshot['comments'] if v['body']==comment])!=1:raise ValueError('comment replay duplicated publication')
    write(root/'evidence.json',{'fixture':'live-typed-broker-refinement','passed':True,'repository':REPO,'issue_number':number,
        'issue_url':issue['html_url'],'confirmed_writes':5,'replay_duplicate_writes':0,'initial_approval_denied':True,
        'state':'Ready for approval','coding_started':False,'n8n_tested':False,'refinement_model':'deterministic fixture',
        'source_digest':source,'broker_guard':guard})
    print(json.dumps({'passed':True,'fixture':'live-typed-broker-refinement','issue_url':issue['html_url'],
        'coding_started':False,'initial_approval_granted':False,'private_receipts':str(root.relative_to(ROOT))}))


if __name__=='__main__':main()
