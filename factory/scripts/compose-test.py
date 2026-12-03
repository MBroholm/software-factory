#!/usr/bin/env python3
"""Manage the designated isolated Compose stack without granting task admission."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

REPO=Path(__file__).resolve().parents[2]


def run(args,*,capture=False):
    return subprocess.run(args,cwd=REPO,check=True,text=True,capture_output=capture)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('up','stop','status','inspect','resume','pause'))
    parser.add_argument('--owner-record')
    parser.add_argument('--env-file',type=Path)
    parser.add_argument('--project')
    args=parser.parse_args()
    if args.action=='resume' and (not args.owner_record or not 1<=len(args.owner_record.strip())<=512):
        parser.error('resume requires --owner-record describing the reviewed deployment')
    if bool(args.env_file)!=bool(args.project):parser.error('provide both --env-file and --project')
    if args.env_file is None:
        pointer=json.loads((REPO/'factory/local/advanced-test/mvp-current.json').read_bytes())
        args.env_file=Path(pointer['compose_env']);args.project=pointer['project']
    if not re.fullmatch(r'factory-advanced-test(?:-[a-z0-9]+)?',args.project):
        parser.error('designated factory-advanced-test project required')
    env=args.env_file.absolute()
    if not env.is_file() or any(p.is_symlink() for p in (env,*env.parents)):
        parser.error('existing real private Compose env file required')
    docker=['docker','--context','factory-isolated']
    context=json.loads(run([*docker,'context','inspect','factory-isolated'],capture=True).stdout)[0]
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock':
        parser.error('factory-isolated must use this user\'s rootless socket')
    info=json.loads(run([*docker,'info','--format','{{json .}}'],capture=True).stdout)
    if 'name=rootless' not in info['SecurityOptions']:parser.error('rootless Engine required')
    compose=[*docker,'compose','--env-file',str(env),'-p',args.project]
    for name in ('compose.yaml','compose.advanced.yaml','compose.advanced-test.yaml'):
        compose+=['-f',str(REPO/'factory'/name)]
    model=json.loads(run([*compose,'config','--format','json'],capture=True).stdout)
    for name in ('runner','executor','model-gateway','n8n'):
        labels=model['services'][name]['labels']
        if labels.get('factory.target')!='isolated-test' or labels.get('factory.project')!=args.project:
            parser.error('Compose service test identity mismatch')
    cli=[*compose,'exec','-T','runner','python','-m','factory_runner','--advanced']
    def pause():
        value=json.loads(run([*cli,'pause','--config','/run/factory/runner.toml'],capture=True).stdout)
        if value.get('paused') is not True:raise RuntimeError('runner pause not confirmed')
    if args.action=='up':
        run([*compose,'up','-d','--wait','--wait-timeout','60'])
        pause()
        print('Stack healthy; task admission paused. Resume requires reviewed readiness and owner authorization.')
    elif args.action=='stop':
        # Stop new n8n polls first, then pause task admission. Compose preserves
        # volumes; runner/executor shutdown handlers retain unresolved work.
        run([*compose,'stop','--timeout','15','n8n'])
        ids=run([*compose,'ps','--status','running','-q','runner'],capture=True).stdout.strip()
        if ids:pause()
        # Retain service identities and networks: executor/gateway bindings are
        # immutable deployment inputs, so routine stop must not recreate them.
        run([*compose,'stop','--timeout','30','runner','executor','model-gateway'])
        print('Stack stopped; containers, networks and persistent data retained. Dynamic jobs remain executor-managed.')
    elif args.action=='resume':
        value=json.loads(run([*cli,'inspect','--config','/run/factory/runner.toml'],capture=True).stdout)
        if not value['paused'] or value['slot']['attempt_id'] or value['slot']['hold_reason']:
            parser.error('resume requires a paused empty unheld runner slot')
        source=next(v['source'] for v in model['services']['executor']['volumes'] if v['target']=='/run/factory')
        path=Path(source)/'executor.json'
        if any(p.is_symlink() for p in (path,*path.parents)) or path.stat().st_mode&0o077:
            parser.error('private real executor configuration required')
        config=json.loads(path.read_bytes());config['admission_enabled']=True
        path.write_text(json.dumps(config,sort_keys=True));path.chmod(0o600)
        try:
            run([*compose,'restart','--timeout','30','executor'])
            run([*compose,'up','-d','--no-deps','--wait','--wait-timeout','60','executor'])
            result=json.loads(run([*cli,'resume','--config','/run/factory/runner.toml',
                '--owner-record',args.owner_record],capture=True).stdout)
            if result.get('paused') is not False:raise RuntimeError('resume was not confirmed')
        except Exception:
            config['admission_enabled']=False;path.write_text(json.dumps(config,sort_keys=True));path.chmod(0o600)
            pause()
            run([*compose,'restart','--timeout','30','executor'])
            raise
        print('Reviewed deployment resumed. Task approval and deliberate workflow activation remain separate owner actions.')
    elif args.action=='pause':
        pause();print('Task admission paused. Active work remains owned; terminal merge tracking may continue.')
    elif args.action=='status':run([*compose,'ps','-a'])
    else:run([*cli,'inspect','--config','/run/factory/runner.toml'])


if __name__=='__main__':main()
