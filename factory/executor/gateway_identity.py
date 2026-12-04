"""Resolve a configured Compose gateway before constructing executor authority.

Only trusted configuration can supply the project selector. Exact labels, image,
daemon and running-state readback bind the resolved container to this deployment.
No container is created, modified, pulled, started or stopped here.
"""
import re
import time
from .errors import Held


def gateway_labels_match(config, labels):
    expected={'factory.role':'model-gateway'}
    project=config.get('gateway_project')
    if project:
        if not isinstance(project,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,62}',project):return False
        expected.update({'factory.control-deployment':'compose:'+project,'factory.instance':project,
            'com.docker.compose.project':project,'com.docker.compose.service':'model-gateway'})
    else:expected['factory.control-deployment']=config['deployment_id']
    return all(labels.get(k)==v for k,v in expected.items())


def resolve_gateway(config, *, transport=None, clock=time.monotonic, observe=True):
    reference = config['gateway_container_id']
    if isinstance(reference, str) and re.fullmatch(r'[a-f0-9]{64}', reference):
        return config
    match = re.fullmatch(r'compose:([a-z0-9][a-z0-9_-]{0,62})', reference) if isinstance(reference, str) else None
    if not match or not re.fullmatch(r'sha256:[a-f0-9]{64}', config.get('gateway_image', '')):
        raise Held('Exact gateway identity or reviewed Compose gateway required')
    if not observe:
        # Liveness can still be checked when the gateway/Engine is unavailable.
        # Runtime construction and readiness never use this path.
        return config
    project = match[1]
    if transport is None:
        from .engine import UnixHTTP
        transport = UnixHTTP(config['engine_socket'])
    end = clock() + 2

    def read(path):
        remaining = end - clock()
        if remaining <= 0:
            raise Held('Gateway identity observation timed out')
        status, value = transport.request('GET', path, timeout=min(2, remaining))
        if status != 200 or not isinstance(value, dict):
            raise Held('Gateway identity unavailable; task admission remains closed')
        return value

    info = read('/info')
    if info.get('ID') != config['daemon_id'] or 'name=rootless' not in info.get('SecurityOptions', []):
        raise Held('Gateway must belong to the configured rootless daemon')
    container = read('/containers/' + project + '-model-gateway-1/json')
    labels = container.get('Config', {}).get('Labels', {})
    expected = {'com.docker.compose.project': project,
                'com.docker.compose.service': 'model-gateway',
                'factory.role': 'model-gateway'}
    container_id = container.get('Id')
    if (not gateway_labels_match(config,labels) or any(labels.get(key) != value for key, value in expected.items())
            or not isinstance(container_id, str) or not re.fullmatch(r'[a-f0-9]{64}', container_id)
            or container.get('Image') != config['gateway_image']
            or container.get('State', {}).get('Running') is not True
            or container.get('HostConfig', {}).get('Privileged') is not False
            or container.get('HostConfig', {}).get('NetworkMode', '').split(':')[0] in ('host', 'container')
            or container.get('HostConfig', {}).get('PidMode', '') not in ('', 'private')):
        raise Held('Gateway identity does not match the reviewed deployment')
    # Native readiness/package hashing receives the immutable instance ID, never
    # the mutable name. Replacement cannot reuse the previous instance's proofs.
    return {**config, 'gateway_container_id': container_id}
