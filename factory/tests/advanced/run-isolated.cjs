'use strict';
// Isolated acceptance boundary. Reading a target never authorizes arbitrary
// resources; an execution driver is invoked only after positive identity checks.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const keys=['VERSION','TARGET_KIND','TARGET_IDENTITY','DEPLOYMENT_ID','DAEMON_ID','DOCKER_CONTEXT','PROJECT','EXECUTOR_ORIGIN','EXECUTOR_BEARER_FILE'];
function configuration(file){
 const full=path.resolve(file),st=fs.lstatSync(full);
 if(!st.isFile() || st.isSymbolicLink() || st.uid!==process.getuid() || (st.mode&0o077))throw Error('Owner-only regular acceptance configuration required');
 if(st.size>16384)throw Error('Acceptance configuration ceiling');
 const result={};
 for(const raw of fs.readFileSync(full,'utf8').split(/\r?\n/)){
  const line=raw.trim();if(!line || line.startsWith('#'))continue;
  const match=/^([A-Z][A-Z0-9_]*)=([^\r\n]*)$/.exec(line);
  if(!match || !keys.includes(match[1]) || Object.hasOwn(result,match[1]))throw Error('Unknown/duplicate acceptance field');
  let value=match[2];if((value.startsWith('"')&&value.endsWith('"'))||(value.startsWith("'")&&value.endsWith("'")))value=value.slice(1,-1);
  if(!value || /[\x00-\x1f`$]/.test(value))throw Error('Literal nonempty acceptance value required');result[match[1]]=value;
 }
 assert.deepEqual(Object.keys(result).sort(),keys.slice().sort(),'Exact acceptance fields required');
 if(result.VERSION!=='1'||result.TARGET_KIND!=='isolated-test'||result.TARGET_IDENTITY!=='factory-advanced-test')throw Error('Designated isolated target required');
 if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(result.DEPLOYMENT_ID))throw Error('Canonical deployment required');
 if(result.DOCKER_CONTEXT!=='factory-isolated'||!/^factory-advanced-test(?:-[a-z0-9-]{1,40})?$/.test(result.PROJECT))throw Error('Explicit isolated context/project required');
 if(!/^[A-Za-z0-9_.:-]{1,160}$/.test(result.DAEMON_ID))throw Error('Pinned daemon identity required');
 const origin=new URL(result.EXECUTOR_ORIGIN);
 if(origin.protocol!=='http:'||origin.hostname!=='127.0.0.1'||!origin.port||Number(origin.port)<1024||origin.username||origin.password||origin.search||origin.hash||origin.pathname!=='/')throw Error('Loopback-only standalone test executor origin required');
 if(!path.isAbsolute(result.EXECUTOR_BEARER_FILE))throw Error('Private executor bearer file reference required');
 return result;
}
function docker(context,args){
 const raw=execFileSync('docker',['--context',context,...args],{encoding:'utf8',timeout:10000,maxBuffer:1024*1024});
 if(args[0]==='container'&&args[1]==='ls')return raw.trim()?raw.trim().split('\n').map(line=>JSON.parse(line)):[];
 return JSON.parse(raw);
}
function verifyTarget(config,read=docker){
 const contexts=read(config.DOCKER_CONTEXT,['context','inspect',config.DOCKER_CONTEXT]);
 if(contexts.length!==1||contexts[0].Endpoints?.docker?.Host!==`unix:///run/user/${process.getuid()}/docker.sock`)throw Error('Unexpected isolated daemon endpoint');
 const info=read(config.DOCKER_CONTEXT,['info','--format','{{json .}}']);
 if(info.ID!==config.DAEMON_ID||!info.SecurityOptions?.includes('name=rootless')||String(info.CgroupVersion)!=='2')throw Error('Pinned rootless cgroup-v2 daemon required');
 const resources=read(config.DOCKER_CONTEXT,['container','ls','--all','--filter','label=factory.deployment='+config.DEPLOYMENT_ID,'--format','{{json .}}']);
 // read() uses an array envelope for this particular inventory. No Compose
 // labels are required: positively scoped standalone fixture services are valid.
 if(!Array.isArray(resources)||!resources.length)throw Error('Prepared standalone fixture resources required');
 const ids=resources.map(r=>r.ID);
 if(ids.some(id=>typeof id!=='string'||!/^[a-f0-9]{12,64}$/.test(id))||new Set(ids).size!==ids.length)throw Error('Exact fixture resource identities required');
 const inspected=read(config.DOCKER_CONTEXT,['inspect',...ids]);
 if(!Array.isArray(inspected)||inspected.length!==ids.length)throw Error('Complete fixture inspection required');
 for(const resource of inspected){
  const labels=resource.Config?.Labels||{};
  if(labels['factory.deployment']!==config.DEPLOYMENT_ID||labels['factory.target']!=='isolated-test'||labels['factory.project']!==config.PROJECT||resource.HostConfig?.Privileged||resource.HostConfig?.PidMode==='host')throw Error('Foreign/unsafe fixture resource');
  if(typeof resource.Id!=='string'||!/^[a-f0-9]{64}$/.test(resource.Id)||ids.filter(id=>resource.Id.startsWith(id)).length!==1)throw Error('Inspected resource identity mismatch');
 }
 if(new Set(inspected.map(r=>r.Id)).size!==ids.length)throw Error('Duplicate fixture inspection');
 const executors=inspected.filter(r=>r.Config.Labels['factory.role']==='executor'&&r.State?.Running);
 if(executors.length!==1)throw Error('One running designated executor fixture required');
 const published=executors[0].NetworkSettings?.Ports?.['8788/tcp'];
 if(!Array.isArray(published)||published.length!==1||published[0].HostIp!=='127.0.0.1'||published[0].HostPort!==new URL(config.EXECUTOR_ORIGIN).port)throw Error('Executor origin does not match positively identified loopback fixture');
 return {deployment_id:config.DEPLOYMENT_ID,daemon_id:config.DAEMON_ID,resource_ids:inspected.map(r=>r.Id)};
}
function main(){
 const args=process.argv.slice(2),options={};
 const componentDrivers={'--paused-compose':'probe-compose.py'};
 if(Object.hasOwn(componentDrivers,args[0])){
  if(args.length!==1)throw Error('Component rehearsal accepts only its explicit mode; full acceptance remains separate');
  const python=process.env.FACTORY_TEST_PYTHON;
  if(!python||!path.isAbsolute(python))throw Error('Explicit locked FACTORY_TEST_PYTHON required');
  const result=require('node:child_process').spawnSync(python,[path.join(__dirname,componentDrivers[args[0]])],{stdio:'inherit',timeout:8*60*1000});
  if(result.error)throw result.error;process.exitCode=result.status??2;return;
 }
 if(args[0]==='--standalone-config'){
  if(args.length<2||args.length>4||new Set(args.slice(2)).size!==args.length-2||args.slice(2).some(a=>!['--run','--live-model'].includes(a)))throw Error('Usage: run-isolated.cjs --standalone-config private/batch.json [--run] [--live-model]');
  const python=process.env.FACTORY_TEST_PYTHON;
  if(!python||!path.isAbsolute(python))throw Error('Explicit locked FACTORY_TEST_PYTHON required');
  const result=require('node:child_process').spawnSync(python,[path.join(__dirname,'batch-isolation.py'),'--config',path.resolve(args[1]),...args.slice(2)],{stdio:'inherit',timeout:30*60*1000});
  if(result.error)throw result.error;process.exitCode=result.status??2;return;
 }
 for(let i=0;i<args.length;i+=2){if(!['--context','--env','--suite'].includes(args[i])||!args[i+1]||Object.hasOwn(options,args[i]))throw Error('Usage: run-isolated.cjs --context factory-isolated --env private/acceptance.env --suite isolation|lifecycle|deadline');options[args[i]]=args[i+1];}
 if(Object.keys(options).length!==3||!['isolation','lifecycle','deadline'].includes(options['--suite']))throw Error('Exact isolated acceptance selection required');
 const config=configuration(options['--env']);if(options['--context']!==config.DOCKER_CONTEXT)throw Error('Context mismatch');
 const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures/isolation/manifest.json'),'utf8'));
 if(manifest.version!==1||manifest.target_kind!=='isolated-test'||manifest.cases.length!==17||new Set(manifest.cases.map(x=>x.id)).size!==17)throw Error('Reviewed isolation probe inventory required');
 verifyTarget(config);
 // Shared-service acceptance is separate from the standalone component driver.
 // Never report an empty/static check as passing an isolation/lifecycle suite.
 throw Error('Target verified. Use --standalone-config for fixed native isolation batches; full shared-service fresh lifecycle/recovery acceptance remains incomplete. No cases ran in this mode.');
}
if(require.main===module){try{main();}catch(error){process.stderr.write(String(error.message)+'\n');process.exitCode=2;}}
module.exports={configuration,verifyTarget};
