"""Exercise startup identity binding with disposable no-network gateway stand-ins.

No provider sign-in, model requests, job launches or operational services are used.
Only containers created by this probe with exact synthetic labels are removed.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from factory.executor.gateway_identity import resolve_gateway
from factory.executor.preflight import package_identity
from factory.executor.registry import Held

D = ['docker', '--context', 'factory-isolated']
IMAGE = 'docker.io/library/node@sha256:a9f5f7c91a432850b2a8a7797adf5eadb6c733ceed61167806cee7ea7fbc29df'


def call(args):
    return subprocess.check_output([*D, *args], stderr=subprocess.PIPE, timeout=15).decode().strip()


def main():
    context = json.loads(call(['context','inspect','factory-isolated']))[0]
    socket = f'/run/user/{os.getuid()}/docker.sock'
    if context['Endpoints']['docker']['Host'] != 'unix://' + socket:
        raise ValueError('Dedicated owner rootless endpoint required')
    info = json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions']:
        raise ValueError('Rootless Engine required')
    image = json.loads(call(['image','inspect',IMAGE]))[0]['Id']
    deployment = str(uuid.uuid4())
    project = 'factory-startup-probe-' + uuid.uuid4().hex[:12]
    name = project + '-model-gateway-1'
    created = []

    def remove(id):
        data = json.loads(call(['inspect',id]))[0]
        labels = data['Config']['Labels']
        if data['Id'] != id or labels.get('factory.control-deployment') != deployment or labels.get('factory.target') != 'isolated-test' or labels.get('com.docker.compose.project') != project:
            raise ValueError('Probe cleanup refused a foreign container')
        call(['rm','-f',id])

    def start():
        id = call(['run','-d','--pull','never','--name',name,
                   '--network','none','--read-only','--user','1000:1000',
                   '--cap-drop','ALL','--security-opt','no-new-privileges',
                   '--memory','64m','--pids-limit','32','--cpus','0.25',
                   '--label','factory.target=isolated-test',
                   '--label','factory.control-deployment='+deployment,
                   '--label','factory.role=model-gateway',
                   '--label','com.docker.compose.project='+project,
                   '--label','com.docker.compose.service=model-gateway',
                   '--entrypoint','node',IMAGE,'-e','setInterval(()=>{},1000)'])
        created.append(id)
        return id

    with tempfile.TemporaryDirectory(prefix='factory-startup-probe-') as folder:
        config = {'deployment_id':deployment, 'daemon_id':info['ID'],
                  'daemon_session':'synthetic-identity-test-only',
                  'engine_socket':socket, 'storage_root':folder,
                  'gateway_container_id':'compose:'+project, 'gateway_port':8080,
                  'gateway_image':image, 'profiles':{}, 'launch_policies':{}}
        try:
            first = start()
            resolved = resolve_gateway(config)
            if resolved['gateway_container_id'] != first:
                raise AssertionError('Fresh gateway resolution mismatch')
            for changed in [{'deployment_id':str(uuid.uuid4())}, {'gateway_image':'sha256:'+'0'*64}]:
                try:
                    resolve_gateway({**config, **changed})
                except Held:
                    pass
                else:
                    raise AssertionError('Foreign gateway binding accepted')
            before = package_identity(resolved)
            remove(first)
            created.remove(first)
            second = start()
            rebound = resolve_gateway(config)
            if rebound['gateway_container_id'] != second or before == package_identity(rebound):
                raise AssertionError('Replacement reused the previous native package identity')
            print('Native startup identity checks passed: exact gateway, foreign binding rejection and replacement invalidation; no model or job requests.')
        finally:
            for id in created:
                remove(id)


if __name__ == '__main__':
    main()
