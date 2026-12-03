"""Private local graph-test bridge over stdin/stdout; never listens on a socket."""
import json
import sys
from pathlib import Path
from support import ASGIClient, GitHub, Git, Codex, Services, outcome
from factory_runner.ledger import Ledger
from factory_runner.api import create_app
from factory_runner.worker import Worker
from factory_runner.github import GitHub as CurrentGitHub
from types import SimpleNamespace

request=json.load(sys.stdin)
ledger=Ledger(Path(sys.argv[1])); bearer='fixture-only-bearer-not-a-real-secret'
if request.get('action')=='seed_advanced':
    # Disposable acceptance fixtures only: real local Git/SQLite, fake execution
    # and push. This entry point never contacts Docker, GitHub or a model.
    import subprocess
    from test_advanced_worker import Execution, Push
    from test_verification import policy
    from factory_runner.worker import AdvancedWorker
    from factory_runner.git import CandidateRepository
    from factory_runner.verification import Policy, VerificationService
    from factory_runner.contracts import attempt_uuid
    from factory_runner.task_files import export_bundle
    root=Path(sys.argv[1]).parent
    repo=root/'candidates';subprocess.run(['git','init','--bare',str(repo)],check=True,capture_output=True)
    candidates=CandidateRepository(repo);p=request['payload'];p['contract_version']=2;p['base_sha']=candidates.empty_base()
    if request.get('flagged'):
        baseline=root/'baseline';(baseline/'tests').mkdir(parents=True);(baseline/'tests/test_old.py').write_text('old\n')
        bundle,receipt=export_bundle(baseline)
        p['base_sha']=candidates.candidate(p['base_sha'],bundle,receipt,attempt='baseline-fixture',
            repository=p['repository'],issue=p['issue_number'],predecessor=None)['candidate_sha']
    id=attempt_uuid(p);ledger.reserve(id,p)
    ledger.accept(id,{'generation':1,'building':{'issue_number':p['issue_number'],'state':'Building',
        'source_digest':p['source']['source_digest'],'marker_comment_id':55}})
    policy_data=policy();policy_data['repository']=p['repository'];approved=Policy.from_mapping(policy_data)
    execution=Execution(root,ledger);verifier=VerificationService(ledger,execution,ledger.clock)
    worker=AdvancedWorker(ledger,GitHub(p),candidates,execution,verifier,approved,Push())
    worker.dispatch(id);worker.run(id);print(json.dumps(ledger.get(id)))
elif request.get('action')=='worker':
    id=request['id']; p=ledger.get(id)['payload']
    result=outcome()
    if request.get('outcome')=='question': result.update(outcome='question',question={'text':'Which format?','context':'Choose approved format.'})
    if request.get('outcome')=='stuck': result.update(outcome='stuck',stuck_reason='Fixture failure, partial work retained')
    canary=request.get('redaction_canary')
    if canary:
        result['stuck_reason'] += ': '+canary
    worker=Worker(ledger,GitHub(p),Git(),Codex(result),Services(),(canary,) if canary else ())
    worker.run(id); print(json.dumps(ledger.get(id)))
else:
    def dispatch(id):
        p=ledger.get(id)['payload']
        Worker(ledger,GitHub(p),Git(),Codex(outcome()),Services()).dispatch(id)
    world=request.get('github')
    def read(path):
        if path.startswith('issues/comments/'):
            return next(c for c in world['comments'] if c['id']==int(path.rsplit('/',1)[1]))
        number=int(path.split('/')[1]);issue=next(i for i in world['issues'] if i['number']==number)
        if '/comments?' in path: return world['comments'] if 'page=1' in path else []
        if '/events?' in path: return [e for e in world['events'] if not e.get('issue') or e['issue']['number']==number] if 'page=1' in path else []
        return issue
    verifier=CurrentGitHub(SimpleNamespace(repository='MBroholm/software-factory',owner_id=202449424),read) if world else None
    advanced=request.get('mode')=='advanced'
    client=ASGIClient(create_app(ledger,bearer,'MBroholm/software-factory',202449424,{'OWNER_CONFIGURE_MODEL_ID','fixture'},dispatch,
        ready=(lambda:True) if advanced else None,github=verifier,advanced=advanced))
    response=client.request(request['method'],request['path'],json=request.get('body'),headers={'Authorization':'Bearer '+bearer})
    print(json.dumps({'statusCode':response.status_code,'body':response.json(),'headers':{}}))
