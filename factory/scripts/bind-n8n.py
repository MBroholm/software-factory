"""Record manually imported workflow IDs after readiness checks; never changes n8n.

Run after manual import, before quota connection and qualification.
Default is read-only; --apply records metadata only.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

REPO=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(REPO))
from factory.setup.deployment import metadata_path
sys.path.insert(0,str(REPO))
from factory.setup.initialization import owner_settings
from factory.setup.n8n_binding import control_table,workflow_binding


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    pointer=metadata_path();parent=pointer.parent
    deployment=json.loads(pointer.read_bytes())
    if deployment['repository']!='MBroholm/software-factory' or not deployment['project'].startswith(('software-factory','factory-test-')):
        raise ValueError('Prepared operational deployment required')
    if not deployment.get('mapping_env'):raise ValueError('Fresh setup with saved owner environment required')
    table=control_table(owner_settings(deployment['mapping_env']),deployment)
    def run(argv):return subprocess.check_output(argv,cwd=REPO,text=True,timeout=60)
    docker=['docker','--context','factory-isolated']
    context=json.loads(run([*docker,'context','inspect','factory-isolated']))[0]
    info=json.loads(run([*docker,'info','--format','{{json .}}']))
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:
        raise ValueError('Dedicated owner rootless Engine required')
    compose=[*docker,'compose','--env-file',deployment['compose_env'],'-p',deployment['project'],'-f',str(REPO/'compose.yml')]
    state=json.loads(run([*compose,'exec','-T','runner','python','-m','factory_runner','inspect','--config','/run/factory/runner.toml']))
    if not state['paused'] or state['slot']['attempt_id'] or state['slot']['hold_reason']:
        raise ValueError('Paused empty unheld runner required')
    code="const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:db.prepare('SELECT id,name,active,activeVersionId FROM workflow_entity').all(),table:db.prepare('SELECT id,projectId FROM data_table WHERE id=?').get('"+table+"'),rows:db.prepare('SELECT key,busy,execution_id,started_at FROM data_table_user_"+table+"').all(),writers:db.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all()}));db.close();"
    binding=workflow_binding(deployment,table,json.loads(run([*compose,'exec','-T','n8n','node','-e',code])))
    receipt={'applied':args.apply,'workflows':4,'activation':False,'source_comparison_performed':False,**binding}
    if args.apply:
        path=parent/'workflow-binding.json';path.write_text(json.dumps(receipt,indent=2));path.chmod(0o600)
        deployment.update(binding,operational_imported=True)
        pointer.write_text(json.dumps(deployment,indent=2));pointer.chmod(0o600)
    print(json.dumps({**receipt,'next':'Connect quota storage, qualify the exact package, then owner resume. Workflows remain unpublished.'}))


if __name__=='__main__':main()
