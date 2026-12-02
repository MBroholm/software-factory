"""Owner-run exact CLI import of the reviewed inactive operational workflows.

Default is read-only review/preparation. Only the owner runs --apply after PR
review. This command never publishes/activates workflows or resumes admission.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

REPO=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--reviewed-commit',required=True);a=p.parse_args()
    root=REPO/'factory/local/operational';v=json.loads((root/'current.json').read_bytes())
    if v['repository']!='MBroholm/software-factory' or v['project']!='software-factory-operational':raise ValueError('Prepared operational deployment required')
    revision=subprocess.check_output(['git','rev-parse',a.reviewed_commit+'^{commit}'],cwd=REPO,text=True).strip()
    manifest=json.loads((REPO/'factory/local/mapped/advanced/operational/manifest.json').read_bytes())
    D=['docker','--context','factory-isolated'];C=[*D,'compose','--env-file',v['compose_env'],'-p',v['project']]
    for name in ('compose.yaml','compose.advanced.yaml','compose.operational.yaml'):C+=['-f',str(REPO/'factory'/name)]
    def run(argv,**kwargs):return subprocess.run(argv,cwd=REPO,check=True,capture_output=True,text=True,timeout=60,**kwargs)
    context=json.loads(run([*D,'context','inspect','factory-isolated']).stdout)[0]
    info=json.loads(run([*D,'info','--format','{{json .}}']).stdout)
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info['SecurityOptions']:
        raise ValueError('Dedicated owner rootless Engine required')
    state=json.loads(run([*C,'exec','-T','runner','python','-m','factory_runner','--advanced','inspect','--config','/run/factory/runner.toml']).stdout)
    if not state['paused'] or state['slot']['attempt_id'] or state['slot']['hold_reason']:raise ValueError('Paused empty unheld runner required')
    id=v['control_table_id']
    if not id.isalnum():raise ValueError('Valid control table ID required')
    code="const {DatabaseSync}=require('node:sqlite');const db=new DatabaseSync('/home/node/.n8n/database.sqlite',{readOnly:true});console.log(JSON.stringify({workflows:db.prepare('SELECT id,name,active,activeVersionId FROM workflow_entity').all(),table:db.prepare('SELECT id,projectId FROM data_table WHERE id=?').get('"+id+"'),rows:db.prepare('SELECT key,busy,execution_id,started_at FROM data_table_user_"+id+"').all(),writers:db.prepare(\"SELECT id FROM execution_entity WHERE status IN ('new','running','waiting')\").all()}));db.close();"
    current=json.loads(run([*C,'exec','-T','n8n','node','-e',code]).stdout)
    if current['writers'] or len(current['rows'])!=1 or current['rows'][0]['key']!='global' or current['rows'][0]['busy']!=0 or not all(isinstance(current['rows'][0][k],str) for k in ('execution_id','started_at')):
        raise ValueError('No active executions and one free global guard required')
    if len(current['workflows'])!=4 or any(w['active'] or w['activeVersionId'] for w in current['workflows']):
        raise ValueError('Exactly four inactive unpublished owner-imported workflows required')
    result=[]
    for name in ('refine','reserve','collect','track'):
        entry=manifest['workflows'][name]
        committed=subprocess.check_output(['git','show',revision+':factory/workflows/'+name+'.json'],cwd=REPO)
        if hashlib.sha256(committed).hexdigest()!=entry['source_sha256']:raise ValueError('Reviewed workflow revision does not match mapped source')
        file=REPO/'factory/local/mapped/advanced/operational'/(name+'.json');raw=file.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=entry['mapped_sha256']:raise ValueError('Mapped artifact changed')
        w=json.loads(raw);matches=[old for old in current['workflows'] if old['name']==w['name']]
        if len(matches)!=1 or w.get('active') is not False:raise ValueError('Unique matching inactive workflow required')
        # Instance ID is the only package delta: update existing imports in place.
        result.append({**w,'id':matches[0]['id']})
    package=root/'reviewed-owner-import.json';package.write_text(json.dumps(result));package.chmod(0o600)
    receipt={'reviewed_commit':revision,'workflows':len(result),'instance_delta':'Existing workflow IDs only; nodes/connections/settings unchanged','activation':False}
    if not a.apply:print(json.dumps({**receipt,'applied':False,'package':str(package)}));return
    container=run([*C,'ps','-q','n8n']).stdout.strip()
    if not container:raise ValueError('Running operational n8n required')
    destination='/tmp/factory-reviewed-'+hashlib.sha256(package.read_bytes()).hexdigest()[:16]+'.json'
    run([*D,'cp',str(package),container+':'+destination])
    uid=int(run([*C,'exec','-T','n8n','id','-u']).stdout);gid=int(run([*C,'exec','-T','n8n','id','-g']).stdout)
    permission="const fs=require('fs');const p="+json.dumps(destination)+";fs.chownSync(p,"+str(uid)+","+str(gid)+");fs.chmodSync(p,0o600);"
    run([*C,'exec','-T','--user','0:0','n8n','node','-e',permission])
    imported=run([*C,'exec','-T','n8n','n8n','import:workflow','--input',destination,'--projectId',current['table']['projectId']])
    log=root/'owner-import.log';log.write_text(imported.stdout+imported.stderr);log.chmod(0o600)
    # The CLI updates the saved package; restart refreshes n8n's cached metadata.
    run([*C,'restart','--timeout','15','n8n'])
    run([*C,'up','-d','--no-deps','--wait','--wait-timeout','60','n8n'])
    record=root/'owner-exact-import.json';record.write_text(json.dumps({**receipt,'applied':True},indent=2));record.chmod(0o600)
    print(json.dumps({**receipt,'applied':True,'next':'Verify saved nodes/connections/settings; keep all workflows inactive.'}))


if __name__=='__main__':main()
