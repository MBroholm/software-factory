'use strict';
// Generated collector graph + real SQLite/API, seeded by a fake executor journey.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const fixture=require('../check-attempt-protocol.cjs');
const python=process.env.FACTORY_TEST_PYTHON||'python3',clone=x=>JSON.parse(JSON.stringify(x));
const runtime=['refinement-runtime','reservation-runtime','attempt-protocol'].map(n=>fs.readFileSync('factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\n');
const protocol=vm.runInNewContext(`(()=>{${runtime};return {attemptBody};})()`);
function bridge(w,request){
 return JSON.parse(execFileSync(python,['factory/runner/tests/bridge.py',w.db],
  {input:JSON.stringify({...request,mode:'advanced'}),encoding:'utf8',timeout:15000,maxBuffer:2*1024*1024}));
}
function world(){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'factory-advanced-collector-'));
 const w={root,db:path.join(root,'ledger.db'),issue:{...clone(fixture.issue),labels:[{name:'Building'}]},
  comments:[clone(fixture.comment)],pulls:[],writes:[],row:{id:1,key:'global',busy:false,execution_id:'',issue_number:null,started_at:''},trace:[]};
 try{
  w.a=bridge(w,{action:'seed_advanced',payload:clone(fixture.input.payload),flagged:true});
  assert.equal(w.a.result.outcome,'done',w.a.result.stuck_reason);
  w.comments.push({id:55,user:{id:202449424},body:protocol.attemptBody(w.a),
   created_at:'2026-11-30T00:00:00Z',updated_at:'2026-11-30T00:00:00Z'});
  return w;
 }catch(e){fs.rmSync(root,{recursive:true,force:true});throw e;}
}
let execution=0;
function run(w,fault=null){
 const graph=JSON.parse(fs.readFileSync('factory/workflows/collect.json')),nodes=new Map(graph.nodes.map(n=>[n.name,n]));
 const outputs=new Map(),exec='advanced-collector-'+(++execution);let name='Manual isolated test',input=[{json:{}}];
 const env=()=>({$json:input[0]?.json,$input:{first:()=>input[0],all:()=>input},$execution:{id:exec},$:n=>({first:()=>outputs.get(n)?.[0],all:()=>outputs.get(n)??[]})});
 const evaluate=v=>typeof v==='string'&&v.startsWith('={{')?vm.runInNewContext('('+v.slice(3,-2).trim()+')',env()):v;
 try{for(let step=0;name;step++){
  assert(step<250,'collector graph loop');w.trace.push(name);const n=nodes.get(name),p=n.parameters;let result=input,branch=0;
  if(fault?.at===name && fault.before)fault.before(w);
  if(n.type.endsWith('.code'))result=vm.runInNewContext('(()=>{'+p.jsCode+'\n})()',env(),{timeout:1000});
  else if(n.type.endsWith('.if'))branch=evaluate(p.conditions.conditions[0].leftValue)?0:1;
  else if(n.type.endsWith('.dataTable')){
   let rows=[w.row];
   if(p.operation==='update'){
    rows=rows.filter(r=>p.filters.conditions.every(c=>c.condition==='isTrue'?r[c.keyName]===true:c.condition==='isFalse'?r[c.keyName]===false:String(r[c.keyName])===String(evaluate(c.keyValue))));
    for(const r of rows)for(const [k,v] of Object.entries(p.columns.value))r[k]=evaluate(v);
   }
   result=rows.length?rows.map(r=>({json:clone(r)})):[{json:{}}];
  }else if(n.type.endsWith('.httpRequest')){
   const {url,body,method}=require('./fake-broker.cjs').decode(evaluate(p.url),p.method,p.sendBody?evaluate(p.jsonBody):null);let response;
   if(url.startsWith('http://RUNNER_PRIVATE_HOST'))response=bridge(w,{method,path:new URL(url).pathname,body});
   else{
    let data,statusCode=200;
    if(url.includes('/pulls?'))data=w.pulls;
    else if(url.endsWith('/pulls') && method==='POST'){
     data={number:1,user:{id:202449424},body:body.body,head:{ref:body.head,sha:w.a.result.pushed_sha,repo:{full_name:w.a.payload.repository}},
      base:{ref:'main',repo:{full_name:w.a.payload.repository}},state:'open',merged:false};w.pulls.push(data);statusCode=201;
    }else if(url.endsWith('/comments') && method==='GET')data=w.comments;
    else if(url.endsWith('/comments')){
     data={id:100+w.comments.length,user:{id:202449424},body:body.body,created_at:'2026-11-30T00:01:00Z',updated_at:'2026-11-30T00:01:00Z'};
     w.comments.push(data);statusCode=201;
    }else if(url.endsWith('/labels') && method==='POST'){
     for(const label of body.labels)if(!w.issue.labels.some(l=>l.name===label))w.issue.labels.push({name:label});data=w.issue.labels;
    }else if(method==='DELETE'){
     const label=decodeURIComponent(url.split('/').at(-1));w.issue.labels=w.issue.labels.filter(l=>l.name!==label);data=w.issue.labels;
    }else data=w.issue;
    if(method!=='GET')w.writes.push({name,method,url,body});
    response={statusCode,body:clone(data),headers:{}};
   }
   result=[{json:response}];if(fault?.at===name && fault.after)throw Error('lost acknowledgement: '+name);
  }
  outputs.set(name,clone(result));input=result;name=graph.connections[name]?.main?.[branch]?.[0]?.node;
 }return null;}catch(e){return e;}
}
for(const lost of [null,'Add Flagged','Create review PR']){
 const w=world();try{
  const first=run(w,lost?{at:lost,after:true}:null);
  if(lost){
   assert(first);assert.equal(w.row.busy,true);
   // Explicit fixture-owner recovery after observing the exact remote effect.
   // No production guard reset or automatic error-release is implemented.
   w.row.busy=false;assert.equal(run(w),null);
  }else assert.equal(first,null,first?.stack);
  const a=bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body;
  assert.equal(a.status,'released');assert.equal(w.row.busy,false);
  assert(w.issue.labels.some(l=>l.name==='Flagged'));assert(w.issue.labels.some(l=>l.name==='Your QA'));
  assert.equal(w.writes.filter(x=>x.name==='Add Flagged').length,1);
  assert.equal(w.writes.filter(x=>x.name==='Create review PR').length,1);
  assert(w.trace.indexOf('Confirm Flagged')<w.trace.indexOf('Journal QA state'));
  console.log('PASS generated advanced collector: '+(lost?'lost '+lost+' acknowledgement, exact readback, no duplicate write':'verified PR, additive Flagged before QA, all-job release'));
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}

{
 const w=world();try{
  const error=run(w,{at:'Read before QA',before:w=>{w.issue.labels=w.issue.labels.filter(l=>l.name!=='Flagged');}});
  assert.match(String(error),/Flagged warning removed/);
  assert(!w.issue.labels.some(l=>l.name==='Your QA'));
  assert.notEqual(bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body.status,'released');
  console.log('PASS generated advanced collector: removed Flagged blocks QA and release');
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}
