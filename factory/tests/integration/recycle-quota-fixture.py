"""Return only a completed native fixture's exact slot; retain all proof data."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import uuid
ROOT=Path(__file__).resolve().parents[3]
DOCKER=['docker','--context','factory-isolated']


def call(args):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=30)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt-directory',required=True,type=Path);parser.add_argument('--job-id');parser.add_argument('--deployment',default='2b21b576-0dde-45ce-8c37-544a327432c3');parser.add_argument('--image-prefix',default='factory');args=parser.parse_args()
    root=args.receipt_directory.absolute()
    if root.parent!=ROOT/'factory/local/factory-test' or not root.name.startswith('quota-job-') or root.is_symlink():raise ValueError('exact retained native fixture directory required')
    target=json.loads(call(['context','inspect','factory-isolated']))[0]
    if target['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock':raise ValueError('isolated endpoint mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions']:raise ValueError('rootless daemon required')
    config=json.loads((root/'config/executor.json').read_text())
    if str(uuid.UUID(args.deployment))!=args.deployment:raise ValueError('canonical deployment UUID required')
    if config['deployment_id']!=args.deployment or config['daemon_id']!=info['ID']:raise ValueError('owner test deployment mismatch')
    pool=Path('/var/lib')/('factory-isolated-quota-'+args.deployment)/'workspaces'
    if Path(config['storage_root'])!=pool or json.loads((pool/'.deployment.json').read_text())['deployment_id']!=args.deployment:
        raise ValueError('separate matching test quota pool required')
    if call(['ps','-aq','--filter','label=factory.deployment='+config['deployment_id']]).strip():raise ValueError('fixture containers must be retired first')
    script=ROOT/'factory/tests/integration/fixtures/isolation/recycle_workspace.py'
    import re
    if not re.fullmatch(r'factory(?:-test-[a-z0-9-]+)?',args.image_prefix):raise ValueError('isolated image prefix required')
    image=json.loads(call(['image','inspect',args.image_prefix+'-runner'+(':factory-dev' if args.image_prefix=='factory' else ':local')]))[0]['RepoDigests'][0]
    evidence=root/'evidence.json'
    if evidence.exists() and json.loads(evidence.read_text()).get('images',{}).get('runner')!=image:
        raise ValueError('fixture runner image changed before quota return')
    argv=['run','--rm','--pull','never','--network','none','--read-only','--cap-drop','ALL','--cap-add','CHOWN',
        '--security-opt','no-new-privileges','--security-opt','label=disable','--memory','128m','--pids-limit','32',
        '--label','factory.control-deployment='+config['deployment_id'],'--label','factory.target=isolated-test',
        '--name','factory-fixture-recycle-'+uuid.uuid4().hex,'--entrypoint','/usr/local/bin/python']
    for source,destination,mode in ((root/'config','/run/factory','ro'),(root/'state','/state','rw'),
            (config['storage_root'],config['storage_root'],'rw'),(script,'/probe/recycle.py','ro')):
        argv+=['-v',str(source)+':'+str(destination)+':'+mode]
    if 'gateway_audit_root' in config:
        argv+=['-v',str(root/'gateway-audit')+':'+config['gateway_audit_root']+':ro']
    if args.job_id:
        id=str(uuid.UUID(args.job_id))
        argv+=['-v',str(root/'native-receipts')+':'+config['preflight_receipt_root']+':ro','-v',str(root/'capabilities')+':'+config['capability_root']+':ro']
        command=['-c',"import runpy;runpy.run_path('/probe/recycle.py')['main']("+repr(id)+")"]
    else:command=['/probe/recycle.py']
    receipt=json.loads(call([*argv,image,*command]))
    path=root/('slot-return-'+args.job_id+'.json' if args.job_id else 'slot-return.json')
    if not path.exists():path.write_text(json.dumps(receipt,indent=2));path.chmod(0o600)
    print(json.dumps(receipt))


if __name__=='__main__':main()
