"""Track only the retained isolated issue4/PR5 merge through the real broker.

No coding, merge, approval, operational workflow or ordinary task is executed.
Stable persisted request IDs allow exact readback after an unknown write.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'factory/runner'))
from factory_runner.ledger import Ledger
from factory_runner.github_broker import Broker,GitHubTransport,STATES
from factory_runner.broker_policy import BrokerPolicy

REPO='MBroholm/software-factory-test';OWNER=202449424

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt-directory',required=True,type=Path);args=parser.parse_args()
    root=args.receipt_directory.absolute()
    if root.parent!=ROOT/'factory/local/advanced-test' or not root.name.startswith('approved-task-') or root.is_symlink():raise ValueError('exact retained fixture required')
    result=json.loads((root/'evidence/result.json').read_text())
    if result['outcome']!='done' or result['issue_number']!=4 or result['pr_url']!='https://github.com/'+REPO+'/pull/5':raise ValueError('fixed successful isolated handoff required')
    ledger_path=root/'runner-state/ledger.sqlite3'
    fd=os.open(str(ledger_path)+'.controller.lock',os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ledger=Ledger(ledger_path);slot=ledger.slot()
        if slot['attempt_id'] or slot['hold_reason']:raise ValueError('tracking requires released unheld slot')
        attempt=ledger.get(result['attempt_id'])
        if attempt['status']!='released' or attempt['result']['pushed_sha']!=result['pushed_sha']:raise ValueError('retained handoff differs')
        rest=GitHubTransport(REPO,ROOT/'factory/local/advanced-test/github-roles/orchestrator.token')
        status,pr=rest.request('GET','pulls/5')
        if status!=200 or not pr['merged'] or pr['state']!='closed' or pr['head']['sha']!=result['pushed_sha']:raise ValueError('exact verified test PR must already be merged by owner')
        policy=BrokerPolicy(ledger,REPO,OWNER,rest,script=str(ROOT/'factory/scripts/broker-policy.cjs'),node=str(Path(shutil.which('node')).resolve()))
        broker=Broker(ledger,REPO,OWNER,rest,authorize=policy,write_ready=lambda:True)
        path=root/'tracking-requests.json'
        if path.exists():requests=json.loads(path.read_text())
        else:
            guard='track:isolated:'+uuid.uuid4().hex
            requests=[{'contract_version':2,'request_id':str(uuid.uuid4()),'repository':REPO,'operation':op,
                'arguments':{'issue_number':4,'from_state':'Your QA','to_state':'Done'},
                'effect':{'guard_execution_id':guard,'source_digest':attempt['payload']['source']['source_digest']}}
                for op in ('add_state','remove_state')]
            path.write_text(json.dumps(requests,indent=2));path.chmod(0o600)
        for request in requests:
            response=broker.execute(request,role='orchestrator')
            if response['state']!='confirmed':raise ValueError('tracking write unresolved; reconcile same persisted request')
        status,issue=rest.request('GET','issues/4')
        if status!=200 or {v['name'] for v in issue['labels'] if v['name'] in STATES}!={'Done'}:raise ValueError('exact final tracking readback required')
        evidence={'fixture':'isolated-approved-merge-tracking','issue':4,'pr':5,'verified_sha':result['pushed_sha'],
            'merge_sha':pr.get('merge_commit_sha'),'merged_at':pr['merged_at'],'state':'Done',
            'new_coding_executions':0,'merged_by_fixture':False,'n8n_tested':False}
        p=root/'tracking-evidence.json';p.write_text(json.dumps(evidence,indent=2));p.chmod(0o600)
        print(json.dumps(evidence))
    finally:os.close(fd)

if __name__=='__main__':main()
