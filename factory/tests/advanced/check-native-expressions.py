"""Read-only n8n VM checks in disposable network-disabled Fedora containers.

No editor, workflow import, credentials, host mounts or external HTTP requests.
Generate synthetic runner-native fixtures before invoking this script.
"""
import json
import os
from pathlib import Path
import subprocess
import uuid

CONTEXT='factory-isolated'
IMAGE='docker.n8n.io/n8nio/n8n@sha256:e0df076a41076127d5f765e05acb8ba746bddff86442a92269c0f5a7219a7e4b'
docker=['docker','--context',CONTEXT]


def main():
    endpoint=json.loads(subprocess.check_output(['docker','context','inspect',CONTEXT],timeout=5))[0]['Endpoints']['docker']['Host']
    if endpoint!=f'unix:///run/user/{os.getuid()}/docker.sock':raise SystemExit('Unexpected local test daemon endpoint')
    info=json.loads(subprocess.check_output([*docker,'info','--format','{{json .SecurityOptions}}'],timeout=5))
    if 'name=rootless' not in info:raise SystemExit('Rootless test daemon required')
    script=Path('factory/tests/check-runner-native-expressions.cjs').read_text()
    fixtures=[Path('factory/local/runner-native/collect-expressions.json'),
              Path('factory/local/runner-native/advanced-collect-expressions.json')]
    for path in fixtures:
        data=path.read_bytes();fixture=json.loads(data)
        if fixture['graph'].get('active') is not False:raise SystemExit('Inactive synthetic graph required')
        name='factory-native-'+uuid.uuid4().hex
        argv=[*docker,'run','--rm','-i','--name',name,'--network','none','--read-only','--user','1000:1000',
              '--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m','--cpus','1','--pids-limit','128',
              '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=64m',
              '--tmpfs','/home/node/.n8n:rw,nosuid,nodev,size=1m,uid=1000,gid=1000,mode=700',
              '--label','factory.role=native-expression-probe','--entrypoint','node',IMAGE,'-e',script]
        try:
            result=subprocess.run(argv,input=data,capture_output=True,timeout=55)
            print(result.stdout.decode()[:4096],end='')
            if result.returncode:
                print(result.stderr.decode()[:4096]);raise SystemExit(result.returncode)
        finally:
            subprocess.run([*docker,'rm','--force',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)


if __name__=='__main__':main()
