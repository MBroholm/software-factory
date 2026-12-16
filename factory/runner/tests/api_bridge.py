"""Private local graph-test bridge over stdin/stdout; never listens on a socket."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from support import ASGIClient, GitHub
from factory_runner.ledger import Ledger
from factory_runner.api import create_app
from factory_runner.github import GitHub as CurrentGitHub
from types import SimpleNamespace

request=json.load(sys.stdin)
ledger=Ledger(Path(sys.argv[1])); bearer='fixture-only-bearer-not-a-real-secret'
if request.get('action') in ('seed_task','seed_rework'):
    # Disposable acceptance fixtures only: real local Git/SQLite, fake execution
    # and push. This entry point never contacts Docker, GitHub or a model.
    import subprocess
    from test_worker import Execution, Push
    from test_verification import policy
    from factory_runner.worker import Worker
    from factory_runner.git import CandidateRepository
    from factory_runner.verification import Policy, VerificationService
    from factory_runner.contracts import attempt_uuid
    from factory.executor.task_files import export_bundle
    root=Path(sys.argv[1]).parent
    repo=root/'candidates';subprocess.run(['git','init','--bare',str(repo)],check=True,capture_output=True)
    candidates=CandidateRepository(repo);p=request['payload'];p['contract_version']=2
    if request['action']=='seed_task':p['base_sha']=candidates.empty_base()
    if request.get('flagged'):
        baseline=root/'baseline';(baseline/'tests').mkdir(parents=True);(baseline/'tests/test_old.py').write_text('old\n')
        bundle,receipt=export_bundle(baseline)
        p['base_sha']=candidates.candidate(p['base_sha'],bundle,receipt,attempt='baseline-fixture',
            repository=p['repository'],issue=p['issue_number'],predecessor=None)['candidate_sha']
    id=attempt_uuid(p);ledger.reserve(id,p)
    ledger.accept(id,{'generation':ledger.slot()['generation'],'building':{'issue_number':p['issue_number'],'state':'Building',
        'source_digest':p['source']['source_digest'],'marker_comment_id':55}})
    policy_data=policy();policy_data['repository']=p['repository'];approved=Policy.from_mapping(policy_data)
    execution=Execution(root,ledger);verifier=VerificationService(ledger,execution,ledger.clock)
    github=GitHub(p)
    if request['action']=='seed_rework':
        github.verify_review_head=lambda _:None  # Actual remote-head checks have separate real-Git and GitHub-read tests.
        assert p['review']['feedback'] and p['manifest']['head_sha']==p['review']['head_sha']
    worker=Worker(ledger,github,candidates,execution,verifier,approved,Push())
    worker.dispatch(id);worker.run(id);print(json.dumps(ledger.get(id)))
else:
    world=request.get('github')
    def read(path):
        if path.startswith('issues/comments/'):
            return next(c for c in world['comments'] if c['id']==int(path.rsplit('/',1)[1]))
        number=int(path.split('/')[1]);issue=next(i for i in world['issues'] if i['number']==number)
        if '/comments?' in path: return world['comments'] if 'page=1' in path else []
        if '/events?' in path: return [e for e in world['events'] if not e.get('issue') or e['issue']['number']==number] if 'page=1' in path else []
        return issue
    verifier=CurrentGitHub(SimpleNamespace(repository='MBroholm/software-factory',owner_id=202449424),read) if world else None
    client=ASGIClient(create_app(ledger,bearer,'MBroholm/software-factory',202449424,{'fixture'},ready=lambda:True,github=verifier))
    response=client.request(request['method'],request['path'],json=request.get('body'),headers={'Authorization':'Bearer '+bearer})
    print(json.dumps({'statusCode':response.status_code,'body':response.json(),'headers':{}}))
