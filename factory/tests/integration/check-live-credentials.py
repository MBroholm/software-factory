"""Read-only validation of the two owner-provisioned isolated GitHub roles.

No token values, bodies, OAuth login secrets or repository contents are printed.
Permission declarations are owner-provisioned; these checks prove read access,
fixed target/owner and a matching authenticated Git/REST main head, not writes.
"""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import uuid
import argparse
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'factory/runner'))
from factory_runner.config import secret
from factory_runner.github_broker import GitHubTransport
from factory_runner.git import ScopedGitTransport,CandidateRepository
import os
import subprocess

REPOSITORY='MBroholm/software-factory-test'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--container',action='store_true');args=parser.parse_args()
    roles=ROOT/'factory/local/factory-test/github-roles'
    if roles.is_symlink() or roles.stat().st_mode&0o077:raise ValueError('owner-private role directory required')
    orchestrator=roles/'orchestrator.token';git=roles/'git.token'
    if secret(orchestrator)==secret(git):raise ValueError('distinct scoped GitHub roles required')
    transport=GitHubTransport(REPOSITORY,orchestrator)
    status,reference=transport.request('GET','git/ref/heads/main')
    if status!=200 or reference.get('ref')!='refs/heads/main':raise ValueError('orchestrator main read refused')
    sha=reference['object']['sha']
    status,issues=transport.request('GET','issues?state=all&per_page=1&page=1')
    if status!=200 or not isinstance(issues,list):raise ValueError('orchestrator issues read refused')
    other=GitHubTransport(REPOSITORY,git)
    status,value=other.request('GET','git/ref/heads/main')
    if status!=200 or value.get('object',{}).get('sha')!=sha:raise ValueError('Git role contents read refused')
    with tempfile.TemporaryDirectory(prefix='factory-role-read-') as folder:
        root=Path(folder)
        config=SimpleNamespace(repository=REPOSITORY,paths={'work':root,'checkout':root},credentials={'github_git':git})
        remote=ScopedGitTransport(config).run(['ls-remote','--heads','https://github.com/'+REPOSITORY+'.git','refs/heads/main'],transport=True)
        if remote.split()!=[sha,'refs/heads/main']:raise ValueError('fixed Git/REST head mismatch')
        store=root/'objects.git'
        subprocess.run(['git','init','--bare',str(store)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
            env={'PATH':os.defpath,'HOME':str(root),'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null'},timeout=5)
        candidates=CandidateRepository(store)
        transport=ScopedGitTransport(config)
        transport.fetch_base({'repository':REPOSITORY,'base_sha':sha},candidates)
        bundle,receipt=candidates.export(sha) # Inert bounded data only; no tests/code execution.
        if not receipt['file_count'] or not bundle:raise ValueError('nonempty approved source export required')
    output=ROOT/'factory/local/factory-test'/('github-role-check-'+uuid.uuid4().hex);output.mkdir(mode=0o700)
    receipt={'probe':'scoped-GitHub-role-reads','passed':True,'repository':REPOSITORY,
        'distinct_role_values':True,'private_modes':True,'orchestrator_contents_read':True,
        'orchestrator_issues_read':True,'git_authenticated_main_read':True,'matching_main_head':True,
        'approved_commit_import_and_inert_export':True,
        'write_permissions_tested':False,'external_writes':0}
    if args.container:
        docker=['docker','--context','factory-isolated']
        def call(argv):return subprocess.check_output([*docker,*argv],stderr=subprocess.PIPE,timeout=60)
        target=json.loads(call(['context','inspect','factory-isolated']))[0]
        info=json.loads(call(['info','--format','{{json .}}']))
        if target['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:
            raise ValueError('designated rootless endpoint required')
        image=json.loads(call(['image','inspect','factory-runner:factory-dev']))[0]
        script=ROOT/'factory/tests/integration/fixtures/lifecycle/runner_roles.py'
        result=call(['run','--rm','--pull','never','--network','bridge','--read-only','--cap-drop','ALL',
            '--security-opt','no-new-privileges','--memory','256m','--pids-limit','64',
            '--tmpfs','/tmp:rw,nosuid,nodev,size=64m','--label','factory.role=runner-role-read-probe',
            '--label','factory.target=isolated-test','-v',str(roles)+':/run/factory/roles:ro,Z',
            '-v',str(script)+':/probe/runner_roles.py:ro,Z','--entrypoint','/usr/local/bin/python',
            image['Id'],'/probe/runner_roles.py'])
        receipt['native_runner']=json.loads(result);receipt['runner_image']=image['RepoDigests'][0]
    path=output/'evidence.json';path.write_text(json.dumps(receipt,indent=2));path.chmod(0o600)
    print(json.dumps({'passed':True,'probe':receipt['probe'],'external_writes':0,'private_receipts':str(output.relative_to(ROOT))}))


if __name__=='__main__':main()
