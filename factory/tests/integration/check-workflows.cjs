'use strict';
// Structural/typed parameter tests plus native fixture preparation; no HTTP/import.
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),cp=require('child_process');
const {brokerRequest}=require('../../scripts/broker-runtime.cjs');
const native=process.argv.includes('--native-fixtures');
const output=native?'factory/local/factory-test/broker-native':fs.mkdtempSync(require('node:path').join(require('node:os').tmpdir(),'factory-broker-native-'));
if(native)fs.mkdirSync(output,{recursive:true,mode:0o700});
function evaluate(expression,f,extra={}){
 const rows=(name,branch=0)=>{const runs=f.runData[name];assert(runs?.length,'Missing synthetic '+name);return runs.at(-1).data.main[branch]??[];};
 const $=name=>({first:(branch=0)=>rows(name,branch)[0],all:(branch=0)=>rows(name,branch)});
 return vm.runInNewContext('('+expression.slice(3,-2).trim()+')',{$,$json:f.input[0]?.json??{},$input:{first:()=>f.input[0],all:()=>f.input},$execution:{id:f.execution_id},...extra},{timeout:1000});
}
let count=0;const requests=[];
for(const kind of ['refine','reserve','collect','track']){
 const graph=JSON.parse(fs.readFileSync('factory/workflows/'+kind+'.json'));
 assert.equal(graph.active,false);assert.equal(graph.meta.factory.protocol_version,2);assert.deepEqual(graph.pinData,{});
 const names=new Set(graph.nodes.map(n=>n.name));assert.equal(names.size,graph.nodes.length);
 if(kind==='refine')assert(graph.nodes.some(n=>n.type.endsWith('.dataTable')));
 else{
  assert.equal(graph.meta.factory.coordination,'runner-owned');
  assert(!graph.nodes.some(n=>n.type.endsWith('.dataTable')),'Only Refine owns the n8n control row');
  assert(!JSON.stringify(graph).includes('Prepare acquisition'));
  for(const trigger of ['Manual isolated test','Poll inactive'])assert(graph.connections[trigger]?.main?.[0]?.length===1);
 }

 for(const n of graph.nodes){
  assert(n.type.endsWith('.stickyNote')?n.parameters.content?.trim():n.notes?.trim(),'Missing note '+n.name);
  for(const output of graph.connections[n.name]?.main??[])for(const edge of output??[])assert(names.has(edge.node));
  for(const c of Object.values(n.credentials??{})){assert(!c.id.includes('GITHUB'),'GitHub credential leaked');assert(/RUNNER|GEMINI/.test(c.id),'Unexpected role');}
  if(n.type.endsWith('.httpRequest')){
   assert(!n.parameters.url.includes('api.github.com'));assert.equal(n.retryOnFail,false);
   if(/RUNNER/.test(n.credentials?.httpHeaderAuth?.id??'')){
    assert.equal(n.parameters.options.timeout,60000,'Runner budget must cover bounded SQLite waits');
    assert.match(n.notes,/bounded database contention/);
   }
   if(n.parameters.url.endsWith('/v2/github/dispatch')){
    assert.equal(n.parameters.method,'POST');assert.match(n.credentials.httpHeaderAuth.id,/RUNNER/);
    if(n.parameters.options.pagination){const p=n.parameters.options.pagination.pagination;assert.deepEqual(p.parameters.parameters.map(x=>[x.type,x.name]),[['body','parameters'],['body','request_id']]);assert.equal(p.maxRequests,100);}
   }
  }
 }
 const frozen=graph.nodes.find(n=>n.name==='Freeze approved input');if(frozen){assert(frozen.parameters.jsCode.includes('contract_version===2'));assert(!frozen.parameters.jsCode.includes('OWNER_CONFIGURE_POLICY_HASH'));assert(frozen.parameters.jsCode.includes("$('Read runner policy').first().json.body.policy_hash"));assert(graph.nodes.find(n=>n.name==='Read runner policy').parameters.url.endsWith('/v2/policy'));assert(graph.nodes.find(n=>n.name==='Reserve runner').parameters.url.includes('/v2/attempts/'));}
 if(kind==='reserve'){
  const task=require('../task-fixture.cjs');
  const rows={'Read main base':{statusCode:200,body:{object:{sha:'a'.repeat(40)}}},
   'Read QA predecessor':{body:{attempt:null}},'Read retry queue':{body:[]},'Read continuation queue':{body:[]},'Select candidate':{issue:task.issue},
   'Read approved comments':{statusCode:200,body:[task.comment]},'Read approval events':{statusCode:200,body:task.events}};
  const run=name=>new Function('$',graph.nodes.find(n=>n.name===name).parameters.jsCode)(name=>({first:()=>({json:rows[name]}),all:()=>[{json:rows[name]}]}));
  const queue=issues=>{rows['Discover all issues']={statusCode:200,body:issues,headers:{}};return run('Check approved queue')[0].json.approved;};
  assert.equal(queue([]),false);
  assert.equal(queue([{...task.issue,labels:[{name:'Your QA'}]}]),false);
  assert.equal(queue([{...task.issue,labels:[{name:'Stuck'}]}]),false,'A retry still requires owner Approved');
  assert.equal(queue([{...task.issue,state:'closed'}]),false);
  assert.equal(queue([{...task.issue,user:{id:7}}]),false);
  assert.equal(queue([{...task.issue,pull_request:{}}]),false);
  assert.equal(queue([task.issue]),true,'Approved work must still read full event history');
  assert.throws(()=>queue([{...task.issue,state:'closed',user:{id:7},labels:[{name:'Building'}]}]),/Orphan Building/);
  rows['Discover all issues']={statusCode:503,body:[],headers:{}};
  assert.throws(()=>run('Check approved queue'),/Invalid paginated response/);
  assert.equal(graph.connections['Approved work exists'].main[0][0].node,'Read queue events');
  assert.equal(graph.connections['Approved work exists'].main[1][0].node,'No work');
  const policy={protocol_version:2,repository:'MBroholm/software-factory',owner_id:202449424,policy_hash:'a'.repeat(64)};
  const read=body=>{rows['Read runner policy']={statusCode:200,body};return run('Validate runner policy');};
  for(const body of [{},{attempt:{}},{attempt:null,unexpected:true}]){
   rows['Read QA predecessor']={statusCode:200,body};assert.throws(()=>run('Validate QA predecessor'),/QA predecessor/);
  }
  rows['Read QA predecessor']={statusCode:200,body:{attempt:null}};run('Validate QA predecessor');
  read(policy);const first=run('Freeze approved input')[0].json;
  read({...policy,policy_hash:'b'.repeat(64)});const second=run('Freeze approved input')[0].json;
  assert.equal(first.payload.model_config,'a'.repeat(64));assert.equal(second.payload.model_config,'b'.repeat(64));assert.equal(first.id,second.id,'Approval identity stays stable');assert.notEqual(JSON.stringify(first.payload),JSON.stringify(second.payload));
  for(const body of [null,{}, {...policy,repository:'foreign/repo'}, {...policy,owner_id:7}, {...policy,policy_hash:['a'.repeat(64)]}, {...policy,policy_hash:'invalid'}])assert.throws(()=>read(body));
  rows['Read runner policy']={statusCode:503,body:policy};assert.throws(()=>run('Validate runner policy'));
  assert.equal(first.payload.model_config,'a'.repeat(64),'Previously frozen attempt must not change after a policy update');
 }
 const original={fixtures:require('./broker-fixtures.cjs').fixtures(graph)};
 const fixtures=[];const covered=new Set();
 if(kind==='collect'){
  const run=value=>[{data:{main:[[{json:value}]]}}];
  for(const node of graph.nodes.filter(n=>n.name.startsWith('Closed at '))){
   assert(node.type.endsWith('.if'));
   const read=node.name.slice('Closed at '.length),issue={number:23,user:{id:202449424},state:'open'};
   for(const [response,expected,error] of [
    [{statusCode:200,body:issue},false,null],
    [{statusCode:200,body:{...issue,state:'closed'}},true,null],
    [{statusCode:503,body:issue},null,'Publication target read failed'],
    [{statusCode:200,body:{...issue,number:24}},null,'Publication target read failed'],
    [{statusCode:200,body:{...issue,user:{id:7}}},null,'Publication target read failed'],
    [{statusCode:200,body:null},null,'Publication target read failed'],
    [null,null,'Publication target read failed'],
   ]){
    const f={node:node.name,path:'conditions.conditions.0.leftValue',runIndex:0,execution_id:'synthetic-closure',input:[{json:{}}],runData:{[read]:run(response),'Read attempt':run({body:{payload:{issue_number:23}}})},expected,...(error?{error}:{}),label:'combined-closure-gate'};
    if(error){assert.equal(evaluate(node.parameters.conditions.conditions[0].leftValue,f),error);assert.equal(node.parameters.conditions.options.typeValidation,'strict');}
    else assert.equal(evaluate(node.parameters.conditions.conditions[0].leftValue,f),expected);
    fixtures.push(f);count++;
   }
  }
 }

 for(const f of original.fixtures){
  const node=graph.nodes.find(n=>n.name===f.node);
  if(!node?.parameters.url?.endsWith('/v2/github/dispatch')||covered.has(node.name))continue;
  covered.add(node.name);
  const expected=JSON.parse(JSON.stringify(evaluate(node.parameters.jsonBody,f)));
  assert.equal(expected.contract_version,2);assert.equal(expected.repository,'MBroholm/software-factory');
  assert.match(expected.request_id,/^[a-f0-9-]{36}$/);assert(!Object.hasOwn(expected,'url'));
  fixtures.push({...f,path:'jsonBody',expected});requests.push(expected);count++;
  const pagination=node.parameters.options.pagination?.pagination;
  if(pagination)for(const page of [0,1])for(const [index,p]of pagination.parameters.parameters.entries()){
   const expected=JSON.parse(JSON.stringify(evaluate(p.value,f,{$pageCount:page,$request:{body:evaluate(node.parameters.jsonBody,f)}})));
   fixtures.push({...f,path:`options.pagination.pagination.parameters.parameters.${index}.value`,additionalKeys:{$pageCount:page,$request:{body:evaluate(node.parameters.jsonBody,f)}},expected});count++;
  }
 }
 // Fill branch-only/static parameters with explicit synthetic data. These
 // validate expression/contract compatibility, not source authorization.
 const merged={};for(const f of original.fixtures)Object.assign(merged,f.runData);
 const run=value=>[{data:{main:[[{json:value}]]}}];
 for(const node of graph.nodes.filter(n=>n.parameters.url?.endsWith('/v2/github/dispatch')&&!covered.has(n.name))){
  const f=structuredClone(original.fixtures.at(-1));f.runData=structuredClone(merged);f.input=[{json:{number:23,body:'Synthetic parameter-only comment',source:(/Ready|refinement Ideas/.test(node.name))?'Refining':'Ideas'}}];
  if(kind==='refine')f.runData['Plan revision']=run({issue:{number:23},original_state:'Ideas',meta:{source_digest:'a'.repeat(64)}});
  if(kind==='collect'){
   f.runData['Plan collection']=run({body:'Synthetic parameter-only failure'});f.runData['Failure transition']=run({current:'Building'});
  }
  if(kind==='track'){
   for(const prefix of ['Read','Recheck','Final'])f.runData[prefix+' plan']=run({result:{pr_number:3}});
   const prior=f.runData['Compare snapshot']?.at(-1)?.data.main[0][0].json??{};
   f.runData['Compare snapshot']=run({...prior,from:'Building',target:'Your QA',body:'Synthetic historical marker'});
  }
  const expected=JSON.parse(JSON.stringify(evaluate(node.parameters.jsonBody,f)));
  fixtures.push({...f,node:node.name,path:'jsonBody',expected,label:'synthetic-branch-parameter-only'});requests.push(expected);count++;covered.add(node.name);
  const pagination=node.parameters.options.pagination?.pagination;
  if(pagination)for(const page of [0,1])for(const [index,p]of pagination.parameters.parameters.entries()){
   const expected=JSON.parse(JSON.stringify(evaluate(p.value,f,{$pageCount:page,$request:{body:evaluate(node.parameters.jsonBody,f)}})));
   fixtures.push({...f,node:node.name,path:`options.pagination.pagination.parameters.parameters.${index}.value`,additionalKeys:{$pageCount:page,$request:{body:evaluate(node.parameters.jsonBody,f)}},expected,label:'synthetic-branch-parameter-only'});count++;
  }
 }
 assert.equal(covered.size,graph.nodes.filter(n=>n.parameters.url?.endsWith('/v2/github/dispatch')).length);
 assert(covered.size>0,'No native broker contexts for '+kind);
 const file=output+'/'+kind+'.json';fs.writeFileSync(file,JSON.stringify({graph,fixtures}),{mode:0o600});fs.chmodSync(file,0o600);
 console.log('PASS '+kind+': '+covered.size+' typed broker nodes; '+fixtures.length+' native parameters prepared');
}
const checker=`import json,sys,tempfile\nfrom pathlib import Path\nsys.path.insert(0,'factory/runner')\nfrom factory_runner.ledger import Ledger\nfrom factory_runner.github_broker import Broker\nwith tempfile.TemporaryDirectory() as root:\n b=Broker(Ledger(Path(root)/'db'),'MBroholm/software-factory',202449424,object())\n for r in json.load(sys.stdin):\n  r['arguments']=r.pop('parameters');b.plan(r,'orchestrator')\nprint('All generated requests pass independent Python closed-operation planning')\n`;
const result=cp.spawnSync(process.env.FACTORY_TEST_PYTHON||'python3',['-c',checker],{input:JSON.stringify(requests),encoding:'utf8',timeout:30000});
if(result.status!==0)throw Error(result.stderr||String(result.error));process.stdout.write(result.stdout);
console.log('PASS '+count+' broker parameter checks; no HTTP, activation or workflow import.');

if(!native)fs.rmSync(output,{recursive:true,force:true});
