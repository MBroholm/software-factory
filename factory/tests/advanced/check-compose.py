"""Validate actual Compose merges without contacting an Engine or starting apps."""
import json
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[3]


def main():
    with tempfile.TemporaryDirectory(prefix='factory-compose-config-') as folder:
        root=Path(folder)
        env={'FACTORY_DEPLOYMENT_ID':'11111111-1111-4111-8111-111111111111',
            'FACTORY_ENGINE_SOCKET':'/run/user/1000/docker.sock','FACTORY_N8N_VOLUME':'reviewed-existing-n8n',
            'N8N_ENCRYPTION_KEY':'synthetic-config-validation-only-0000000000000000'}
        for role in ('RUNNER','EXECUTOR','GATEWAY','N8N'):
            env['FACTORY_'+role+'_IMAGE']='example.invalid/'+role.lower()+'@sha256:'+'a'*64
        for key in ('RUNNER_PRIVATE','EXECUTOR_PRIVATE','GATEWAY_PRIVATE','RUNNER_STATE','EXECUTOR_STATE','TASK_ROOT','CAPABILITY_ROOT','GATEWAY_AUDIT_ROOT','OWNERSHIP_ROOT'):
            env['FACTORY_'+key]=str(root/key.lower())
        path=root/'fixture.env';path.write_text('\n'.join(k+'='+v for k,v in env.items())+'\n');path.chmod(0o600)
        base=['docker','compose','--env-file',str(path)]
        for name in ('compose.yaml','compose.advanced.yaml'):base+=['-f',str(ROOT/'factory'/name)]
        for isolated in (False,True):
            argv=base+(['-f',str(ROOT/'factory/compose.advanced-test.yaml')] if isolated else [])
            config=json.loads(subprocess.check_output([*argv,'config','--format','json'],timeout=10))
            services=config['services'];volume=config['volumes']['n8n_data']
            assert volume.get('external',False) is (not isolated)
            assert volume['name']==('factory-advanced-test-n8n' if isolated else 'reviewed-existing-n8n')
            assert services['n8n']['ports'][0]['host_ip']=='127.0.0.1'
            assert services['n8n']['ports'][0]['published']==('5680' if isolated else '5678')
            assert services['n8n']['depends_on']['runner']['condition']=='service_healthy'
            assert services['runner']['depends_on']['executor']['condition']=='service_healthy'
            assert services['executor']['depends_on']['model-gateway']['condition']=='service_healthy'
            for name in ('runner','executor','model-gateway'):
                service=services[name]
                assert service['read_only'] and not service.get('privileged',False)
                assert service['cap_drop']==['ALL'] and not service.get('ports')
                assert service['labels']['factory.control-deployment']==env['FACTORY_DEPLOYMENT_ID']
                assert 'factory.deployment' not in service['labels']  # Job inventory namespace only.
                assert '@sha256:' in service['image'] and service['pull_policy']=='never'
                assert not any(key.startswith(('GH_','GITHUB_','OPENAI_')) for key in service.get('environment',{}))
                engine=[mount for mount in service.get('volumes',[]) if mount['source']==env['FACTORY_ENGINE_SOCKET']]
                assert len(engine)==(1 if name=='executor' else 0)
            for name in ('n8n','runner','executor','model-gateway'):
                mounts=[m for m in services[name].get('volumes',[]) if m['source']==env['FACTORY_GATEWAY_AUDIT_ROOT']]
                assert len(mounts)==(1 if name in ('executor','model-gateway') else 0)
                if mounts:assert mounts[0].get('read_only',False) is (name=='executor')
            for name in ('n8n','runner','executor','model-gateway'):
                mounts=[m for m in services[name].get('volumes',[]) if m['source']==env['FACTORY_OWNERSHIP_ROOT']]
                assert len(mounts)==(1 if name=='runner' else 0)
            assert set(services['model-gateway']['networks'])=={'model-egress'}
            assert set(services['executor']['networks'])=={'executor-control'}
            assert config['networks']['control']['internal'] and config['networks']['executor-control']['internal']
            assert services['executor']['stop_grace_period']=='20s'
        print('Operational and isolated Compose boundary checks passed; no services started.')


if __name__=='__main__':main()
