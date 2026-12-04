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
 for(const n of graph.nodes){
  assert(n.type.endsWith('.stickyNote')?n.parameters.content?.trim():n.notes?.trim(),'Missing note '+n.name);
  for(const output of graph.connections[n.name]?.main??[])for(const edge of output??[])assert(names.has(edge.node));
  for(const c of Object.values(n.credentials??{})){assert(!c.id.includes('GITHUB'),'GitHub credential leaked');assert(/RUNNER|GEMINI/.test(c.id),'Unexpected role');}
  if(n.type.endsWith('.httpRequest')){
   assert(!n.parameters.url.includes('api.github.com'));assert.equal(n.retryOnFail,false);
   if(n.parameters.url.endsWith('/v2/github/dispatch')){
    assert.equal(n.parameters.method,'POST');assert.match(n.credentials.httpHeaderAuth.id,/RUNNER/);
    if(n.parameters.options.pagination){const p=n.parameters.options.pagination.pagination;assert.deepEqual(p.parameters.parameters.map(x=>[x.type,x.name]),[['body','parameters'],['body','request_id']]);assert.equal(p.maxRequests,100);}
   }
  }
 }
 const frozen=graph.nodes.find(n=>n.name==='Freeze approved input');if(frozen){assert(frozen.parameters.jsCode.includes('contract_version===2'));assert(frozen.parameters.jsCode.includes('OWNER_CONFIGURE_POLICY_HASH'));assert(graph.nodes.find(n=>n.name==='Reserve runner').parameters.url.includes('/v2/attempts/'));}
 const original={fixtures:require('./broker-fixtures.cjs').fixtures(graph)};
 const fixtures=[];const covered=new Set();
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
  const f=structuredClone(original.fixtures.at(-1));f.runData=structuredClone(merged);f.input=[{json:{number:23,body:'Synthetic parameter-only comment',source:node.name.includes('Ready')?'Refining':'Ideas'}}];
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
