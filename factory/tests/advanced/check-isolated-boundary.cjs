'use strict';
// Test the acceptance boundary without contacting Docker or executing payloads.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict');
const {configuration,verifyTarget}=require('./run-isolated.cjs');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'factory-isolated-boundary-'));
try{
 const file=path.join(root,'acceptance.env');
 const values={VERSION:'1',TARGET_KIND:'isolated-test',TARGET_IDENTITY:'factory-advanced-test',
  DEPLOYMENT_ID:'b592b4e0-18a7-4be7-86a8-b53b3e57e2d3',DAEMON_ID:'fixture-daemon',DOCKER_CONTEXT:'factory-isolated',
  PROJECT:'factory-advanced-test-fixture',EXECUTOR_ORIGIN:'http://127.0.0.1:48788',EXECUTOR_BEARER_FILE:path.join(root,'bearer')};
 function write(value=values){fs.writeFileSync(file,Object.entries(value).map(([k,v])=>k+'='+v).join('\n'),{mode:0o600});fs.chmodSync(file,0o600);}
 write();const config=configuration(file);assert.equal(config.DOCKER_CONTEXT,'factory-isolated');
 for(const [key,value] of [['TARGET_KIND','operational'],['DOCKER_CONTEXT','default'],['PROJECT','nextcloud'],
  ['EXECUTOR_ORIGIN','http://192.168.3.20:8788'],['EXECUTOR_ORIGIN','http://127.0.0.1:48788?token=bad'],['VERSION','$(touch unsafe)']]){
  write({...values,[key]:value});assert.throws(()=>configuration(file));
 }
 write();fs.chmodSync(file,0o644);assert.throws(()=>configuration(file));write();
 fs.appendFileSync(file,'\nDOCKER_CONTEXT=factory-isolated');assert.throws(()=>configuration(file));write();
 const resource={Id:'a'.repeat(64),Config:{Labels:{'factory.deployment':values.DEPLOYMENT_ID,'factory.target':'isolated-test',
   'factory.project':values.PROJECT,'factory.role':'executor'}},HostConfig:{Privileged:false,PidMode:''},State:{Running:true},
   NetworkSettings:{Ports:{'8788/tcp':[{HostIp:'127.0.0.1',HostPort:'48788'}]}}};
 const calls=[];let rootless=true,endpoint=`unix:///run/user/${process.getuid()}/docker.sock`,inventory=[{ID:'a'.repeat(12)}],current=resource;
 function read(context,args){
  calls.push(args);assert.equal(context,'factory-isolated');
  if(args[0]==='context')return [{Endpoints:{docker:{Host:endpoint}}}];
  if(args[0]==='info')return {ID:'fixture-daemon',SecurityOptions:rootless?['name=rootless']:[],CgroupVersion:'2'};
  if(args[0]==='container')return inventory;
  if(args[0]==='inspect')return [current];
  throw Error('Unexpected mutation');
 }
 assert.equal(verifyTarget(config,read).resource_ids[0],resource.Id);
 rootless=false;assert.throws(()=>verifyTarget(config,read));rootless=true;
 endpoint='unix:///var/run/docker.sock';assert.throws(()=>verifyTarget(config,read));endpoint=`unix:///run/user/${process.getuid()}/docker.sock`;
 inventory=[];assert.throws(()=>verifyTarget(config,read));inventory=[{ID:'a'.repeat(12)}];
 for(const mutate of [r=>r.Config.Labels['factory.target']='operational',r=>r.HostConfig.Privileged=true,
  r=>r.NetworkSettings.Ports['8788/tcp'][0].HostIp='0.0.0.0',r=>r.Id='b'.repeat(64)]){
  current=JSON.parse(JSON.stringify(resource));mutate(current);assert.throws(()=>verifyTarget(config,read));
 }
 assert(calls.every(args=>['context','info','container','inspect'].includes(args[0])));
 console.log('Isolated target boundary passed: private config, exact rootless daemon/resource/origin checks; no Docker calls or payloads.');
}finally{fs.rmSync(root,{recursive:true,force:true});}
