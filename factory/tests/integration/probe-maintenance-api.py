"""Opt-in real n8n publication probe; only a labelled isolated fixture is accepted.

Runner/qualification are synthetic dependencies. Workflows are inert test webhooks;
no operational keys, workflows, volumes, GitHub or model requests are used.
"""
import argparse
import copy
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request
import uuid

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from factory.setup.maintenance import Api, Maintenance, workflow
from factory.setup.n8n_binding import KINDS, NAMES


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--container',required=True);p.add_argument('--port',type=int,required=True)
    p.add_argument('--state-dir',type=Path,required=True);a=p.parse_args()
    def docker(*argv): return subprocess.check_output(['docker','--context','factory-isolated',*argv],text=True)
    container=json.loads(docker('inspect',a.container))[0]
    assert container['Config']['Labels'].get('factory.test')=='maintenance'
    assert not container['Config']['Labels'].get('factory.target')
    assert all(m.get('Name')!='software-factory-settings' for m in container['Mounts'])
    bindings=container['HostConfig']['PortBindings']['5678/tcp']
    assert bindings==[{'HostIp':'127.0.0.1','HostPort':str(a.port)}]
    for id in container['NetworkSettings']['Networks']:
        network=json.loads(docker('network','inspect',id))[0]
        assert network['Internal'] and network['Labels'].get('factory.test')=='maintenance'
    base='http://127.0.0.1:'+str(a.port)
    a.state_dir.mkdir(mode=0o700,parents=True,exist_ok=True)
    assert a.state_dir.stat().st_uid==os.getuid() and not a.state_dir.stat().st_mode&0o077
    # Rootless Docker does not expose host ports on internal networks. Keep
    # the fixture isolated and transport HTTP over docker exec/stdin instead.
    cookie = ''
    def request(method,path,body=None,key=None):
        nonlocal cookie
        headers={'Content-Type':'application/json','Origin':'http://127.0.0.1:5678'}
        if key:headers['X-N8N-API-KEY']=key
        if cookie:headers['Cookie']=cookie
        code="const x=JSON.parse(require('node:fs').readFileSync(0,'utf8'));fetch('http://127.0.0.1:5678'+x.path,{method:x.method,headers:x.headers,body:x.body===null?undefined:JSON.stringify(x.body),redirect:'error',signal:AbortSignal.timeout(20000)}).then(async r=>console.log(JSON.stringify({status:r.status,cookie:r.headers.getSetCookie(),body:await r.json()}))).catch(e=>{console.error(e.message);process.exit(1)});"
        raw=subprocess.check_output(['docker','--context','factory-isolated','exec','-i',a.container,'node','-e',code],
            input=json.dumps({'method':method,'path':path,'body':body,'headers':headers}),text=True,timeout=30)
        result=json.loads(raw)
        if result['cookie']:cookie='; '.join(c.split(';',1)[0] for c in result['cookie'])
        if result['status'] not in (200,201):
            raise ValueError('Fixture API HTTP '+str(result['status'])+': '+str(result['body'].get('message','request failed')))
        return result['body']
    keyfile=a.state_dir/'api-key'
    if not keyfile.exists():
        request('POST','/rest/owner/setup',{'email':'maintenance@example.invalid','firstName':'Maintenance','lastName':'Fixture','password':secrets.token_urlsafe(24)+'Aa1!'})
        value=request('POST','/rest/api-keys',{'label':'Isolated maintenance probe','scopes':['workflow:read','workflow:create','workflow:update','workflow:activate','workflow:deactivate'],'expiresAt':int(time.time())+3600})
        key=value.get('data',value)['rawApiKey']
        fd=os.open(keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as stream:stream.write(key)
    else:key=keyfile.read_text().strip()
    class FixtureApi(Api):
        def request(self,method,id,action=None,body=None):
            return request(method,'/api/v1/workflows/'+id+('/'+action if action else ''),body if method=='POST' else None,self.key)
    api=FixtureApi(keyfile,base)
    idsfile=a.state_dir/'workflows.json'
    if idsfile.exists():ids=json.loads(idsfile.read_text())
    else:
        ids={}
        for k in KINDS:
            value=request('POST','/api/v1/workflows',{'name':NAMES[k],'nodes':[{'id':str(uuid.uuid4()),'name':'Inert test webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'parameters':{'httpMethod':'GET','path':'maintenance-fixture-'+uuid.uuid4().hex,'responseMode':'onReceived'}}],'connections':{},'settings':{'executionOrder':'v1'}},key)
            ids[k]=value['id']
        idsfile.write_text(json.dumps(ids));idsfile.chmod(0o600)
    assert len(set(ids.values()))==4
    for k in KINDS:
        current=api.get(ids[k])
        if current['activeVersionId']:api.publication(ids[k],None)
        if k!='track':api.publication(ids[k],current['versionId'])
    # Keep a newer draft, then edit/import again while paused. Resume must
    # preview/publish the saved version and preserve the inactive subset.
    current=api.get(ids['refine']);draft={k:copy.deepcopy(current[k]) for k in ('name','nodes','connections','settings')}
    draft['nodes'][0]['position'][0]+=10
    request('PUT','/api/v1/workflows/'+ids['refine']+'?publishIfActive=false',draft,key)
    original={k:workflow(api.get(ids[k])) for k in KINDS}
    assert original['refine']['versionId']!=original['refine']['activeVersionId']
    class Runtime:
        paused=False
        def runner(self):return {'paused':self.paused,'slot':{'attempt_id':None,'hold_reason':None}}
        def idle(self,state):assert state['slot']['attempt_id'] is None
        def n8n(self):return {'guard':[{'key':'global','busy':False}],'active':[]}
        def pause_idle(self):self.paused=True
        def pause(self):self.paused=True
        def resume(self,apply):
            assert all(not api.get(id)['activeVersionId'] for id in ids.values())
            if apply:self.paused=False
        def health(self):assert not self.paused
    path=a.state_dir/('maintenance-'+uuid.uuid4().hex+'.json')
    maintenance=Maintenance({'deployment_id':'isolated-maintenance','workflow_ids':ids},path,api,Runtime())
    assert maintenance.pause(False)['apply'] is False
    assert not path.exists()
    maintenance.pause(True)
    assert all(not api.get(id)['activeVersionId'] for id in ids.values())
    current=api.get(ids['refine']);edited={k:copy.deepcopy(current[k]) for k in ('name','nodes','connections','settings')}
    edited['nodes'][0]['position'][0]+=10
    request('PUT','/api/v1/workflows/'+ids['refine']+'?publishIfActive=false',edited,key)
    reviewed=api.get(ids['refine'])['versionId']
    before=path.read_bytes();plan=maintenance.resume(False)
    assert plan['publish_saved_versions']['refine']==reviewed and path.read_bytes()==before
    maintenance.resume(True)
    after={k:workflow(api.get(ids[k])) for k in KINDS}
    assert after['refine']['activeVersionId']==reviewed and after['track']['activeVersionId'] is None
    assert all(w['activeVersionId']==w['versionId'] for k,w in after.items() if k!='track')
    maintenance.resume(True)
    result={'passed':True,'container':a.container,'image':container['Image'],'workflow_ids':ids,'original':original,'restored':after,'receipt':path.name,'deltas':'Real isolated n8n API/version readback over docker-exec loopback HTTP; runner pause/qualification and free guard are synthetic. Inert test webhooks never invoked.'}
    (a.state_dir/'evidence.json').write_text(json.dumps(result,indent=2)+'\n')
    for id in ids.values():
        if api.get(id)['activeVersionId']:api.publication(id,None)
    print(json.dumps({'passed':True,'current_saved_versions_published':True,'preexisting_inactive_preserved':True,'workflows':4,'fixture_workflows_left_unpublished':True}))


if __name__=='__main__':main()
