"""Manage the prepared real-repository stack without importing or activating workflows."""
import argparse
import json
import os
from pathlib import Path
import subprocess

REPO=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('up','stop','status','inspect','pause','preflight'))
    args=parser.parse_args()
    v=json.loads((REPO/'factory/local/operational/current.json').read_bytes())
    if v['repository']!='MBroholm/software-factory' or v['project']!='software-factory-operational':raise ValueError('Prepared operational identity required')
    root=Path(v['root']);env=Path(v['compose_env'])
    for path in (root,env):
        if any(p.is_symlink() for p in (path,*path.parents)) or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
            raise ValueError('Private real owner configuration required')
    D=['docker','--context','factory-isolated']
    def run(argv,capture=False):return subprocess.run(argv,cwd=REPO,check=True,text=True,capture_output=capture)
    context=json.loads(run([*D,'context','inspect','factory-isolated'],True).stdout)[0]
    info=json.loads(run([*D,'info','--format','{{json .}}'],True).stdout)
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:
        raise ValueError('Dedicated owner rootless Engine required')
    C=[*D,'compose','--env-file',str(env),'-p',v['project']]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):C+=['-f',str(REPO/'factory'/name)]
    model=json.loads(run([*C,'config','--format','json'],True).stdout)
    for name in ('n8n','runner','executor','model-gateway'):
        labels=model['services'][name]['labels']
        if labels.get('factory.control-deployment')!=v['deployment_id'] or labels.get('factory.target')!='operational' or labels.get('factory.repository')!=v['repository']:
            raise ValueError('Operational Compose identity mismatch')
    cli=[*C,'exec','-T','runner','python','-m','factory_runner','--advanced']
    if args.action=='up':
        run([*C,'up','-d','--wait','--wait-timeout','90'])
        state=json.loads(run([*cli,'pause','--config','/run/factory/runner.toml'],True).stdout)
        if not state['paused']:raise ValueError('Pause not confirmed')
        print('Stack healthy and paused. Owner review, import, qualification, approval and deliberate activation remain separate.')
    elif args.action=='status':run([*C,'ps','-a'])
    elif args.action=='stop':
        run([*C,'stop','--timeout','15','n8n'])
        if run([*C,'ps','--status','running','-q','runner'],True).stdout.strip():
            state=json.loads(run([*cli,'pause','--config','/run/factory/runner.toml'],True).stdout)
            if not state['paused']:raise ValueError('Pause not confirmed')
        run([*C,'stop','--timeout','30','runner','executor','model-gateway'])
        print('Operational services stopped; containers, networks, volumes and histories retained.')
    else:run([*cli,args.action,'--config','/run/factory/runner.toml'])


if __name__=='__main__':main()
