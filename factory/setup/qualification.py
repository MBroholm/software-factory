"""Reuse exact owner-accepted native evidence; never refresh or grant acceptance."""
import hashlib
import json
import re
from pathlib import Path

from .initialization import _regular_private

NATIVE_FIELDS = ('collection_id', 'package_hash', 'boot_id', 'evidence_hash', 'checked_at', 'qualified_at')


def inputs(deployment, auth):
    owner = _regular_private(auth).encode()
    gateway = _regular_private(Path(deployment['root'])/'gateway-private/auth.json').encode()
    if owner != gateway:
        raise ValueError('Gateway sign-in differs; full qualification must synchronize it')
    bootstrap = deployment.get('package', {}).get('inputs_sha256')
    if 'package' in deployment and (not isinstance(bootstrap,str) or not re.fullmatch('[a-f0-9]{64}',bootstrap)):
        raise ValueError('Prepared private input identity required')
    return {'auth_sha256': hashlib.sha256(owner).hexdigest(), 'bootstrap_inputs_sha256': bootstrap}


def reusable(deployment, auth, check):
    """Legacy/unbound proof never establishes unchanged private inputs."""
    try:
        expected = inputs(deployment, auth)
        candidates = []
        for path in Path(deployment['root']).glob('native-bootstrap-*/evidence.json'):
            try:value = json.loads(_regular_private(path))
            except (ValueError,OSError):continue
            if not isinstance(value,dict) or not isinstance(value.get('reuse_binding'),dict):continue
            if (value.get('passed') is True and value.get('deployment') == deployment['deployment_id'] and
                    value.get('reuse_binding', {}).get('inputs') == expected):
                candidates.append(value['reuse_binding']['native'])
        if not candidates: return None
        current = check()
        if current.get('reusable') is not True or inputs(deployment,auth) != expected: return None
        identity = {k:current[k] for k in NATIVE_FIELDS}
        return identity if identity in candidates else None
    except (ValueError, KeyError, OSError):
        return None  # Full probe path retains its existing stopped-work checks.


def bind(proof, deployment, before, after, current):
    """Finish only this successful full run's host evidence, after workspace return."""
    if before != after: raise ValueError('Qualification inputs changed during probes; inspect before retrying')
    if (proof.get('passed') is not True or proof.get('deployment') != deployment['deployment_id'] or
            current.get('reusable') is not True or proof['sealed']['collection_id'] != current['collection_id']):
        raise ValueError('Exact completed owner-qualified collection required')
    return {**proof, 'reuse_binding': {'inputs': after, 'native': {k:current[k] for k in NATIVE_FIELDS}}}


def current():
    """Installed non-launching check, called only after host pause/drain validation."""
    from factory.executor.runtime import Runtime, load_config
    from factory.executor.readiness import qualification_matches
    runtime = None
    try:
        runtime = Runtime(load_config('/run/factory-execution/executor.json'))
        if (not runtime.jobs.reconcile_all()['ready'] or
                any(j['state'] not in ('stopped','not_started') or j.get('output_hold') for j in runtime.registry.all())):
            return {'reusable': False, 'reason': 'unreconciled_jobs'}
        runtime.preflight.check()
        evidence = runtime.preflight.read_evidence()
        if not qualification_matches(runtime.registry, evidence, runtime.registry.clock()):
            return {'reusable': False, 'reason': 'owner_acceptance_missing'}
        with runtime.registry.transaction() as connection:
            row = connection.execute("SELECT body FROM events WHERE kind='native_qualification' AND identity=? ORDER BY seq DESC LIMIT 1",
                                     (runtime.registry.deployment_id,)).fetchone()
        accepted = json.loads(row[0])
        if runtime.preflight.read_evidence() != evidence:
            return {'reusable':False,'reason':'evidence_changed'}
        runtime.preflight.check()
        return {'reusable': True, 'collection_id': evidence['collection_id'],
                'package_hash': evidence['package_hash'], 'boot_id': evidence['boot_id'],
                'evidence_hash': accepted['evidence_hash'], 'checked_at': evidence['checked_at'],
                'qualified_at': accepted['qualified_at']}
    except Exception as error:
        return {'reusable': False, 'reason': type(error).__name__}
    finally:
        if runtime is not None: runtime.close()


if __name__ == '__main__':
    print(json.dumps(current()))
