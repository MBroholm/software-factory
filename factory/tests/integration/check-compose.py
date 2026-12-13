"""Offline Compose rendering checks: build targets, persisted roles and authority."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[3]


def main():
    with tempfile.TemporaryDirectory(prefix='factory-compose-config-') as temporary:
        env=Path(temporary)/'owner.env';env.write_text('FACTORY_CONTROL_TABLE_ID=\n');env.chmod(0o600)
        environment={k:v for k,v in os.environ.items() if not k.startswith(('FACTORY_','COMPOSE_','N8N_'))}
        environment['COMPOSE_PROJECT_NAME']='factory-test-config'
        model=json.loads(subprocess.check_output(['docker','compose','--env-file',str(env),'-f',str(ROOT/'compose.yml'),'--profile','setup','config','--format','json'],env=environment,timeout=15))
        services=model['services']
        assert model['name']=='factory-test-config'
        for name,target in [('runner','runner'),('model-gateway','gateway'),('initialize','initialize'),('agent-image','agent'),('verifier-image','verifier')]:
            assert services[name]['build']['target']==target
            assert services[name]['build']['dockerfile']=='factory/containers/compose.Dockerfile'
            assert services[name]['build']['provenance'] in (False, 'false')
        assert not services['n8n'].get('build') and not services['n8n'].get('depends_on')
        assert 'N8N_ENCRYPTION_KEY' not in services['n8n']['environment']
        assert model['volumes']['settings']['name']=='factory-test-config-settings'
        assert model['volumes']['n8n_data']['name']=='factory-test-config-n8n'
        assert not any(v.get('external',False) for v in model['volumes'].values())
        def mounts(name):return {m['target']:m for m in services[name].get('volumes',[])}
        for role,private,state in [('runner','runner-private','runner-state'),('model-gateway','gateway-private',None)]:
            service=services[role];volume=mounts(role)
            assert service['read_only'] and service['cap_drop']==['ALL']
            assert volume['/run/factory']['volume']['subpath']==private and volume['/run/factory']['read_only']
            assert not service.get('ports')
            assert 'initialize' in service['depends_on']
            assert all(m.get('volume',{}).get('subpath') not in ('runner-private','runner-state') for m in volume.values()) if role!='runner' else True
            if state:assert any(m.get('volume',{}).get('subpath')==state for m in volume.values())
        sockets=[name for name in services if '/run/factory-engine.sock' in mounts(name)]
        assert set(sockets)=={'runner','initialize'}
        assert 'executor' not in services
        assert mounts('runner')['/run/factory-execution']['volume']['subpath']=='executor-private'
        assert mounts('runner')['/run/factory-execution']['read_only']
        assert mounts('runner')['/var/lib/factory-executor']['volume']['subpath']=='executor-state'
        assert services['initialize']['network_mode']=='none'
        assert set(services['runner']['networks'])=={'control','runner-egress'}
        assert set(services['model-gateway']['networks'])=={'model-egress'}
        assert model['networks']['control']['internal']
        assert 'executor-control' not in model['networks']
        for name in ('agent-image','verifier-image','map-workflows'):
            assert services[name]['network_mode']=='none'
            assert '/run/factory-engine.sock' not in mounts(name)
        mapper=mounts('map-workflows')
        assert mapper['/run/mapping']['read_only'] and mapper['/run/mapping']['volume']['subpath']=='mapping'
        assert mapper['/inputs/owner.env']['read_only']
        assert not services['map-workflows'].get('depends_on')
        assert not services['map-workflows'].get('ports')
        ignore=(ROOT/'.dockerignore').read_text()
        for excluded in ('.git','.env','factory/local','.codex','.aws'):assert excluded in ignore.splitlines()
        print('Compose build, volume persistence and role isolation checks passed; no Engine calls.')


if __name__=='__main__':main()
