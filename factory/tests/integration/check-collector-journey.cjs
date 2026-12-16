'use strict';
// Generated collector graph + real SQLite/API, seeded by a fake executor journey.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const fixture=require('../task-fixture.cjs');
const python=process.env.FACTORY_TEST_PYTHON||'python3',clone=x=>JSON.parse(JSON.stringify(x));
const runtime=['refinement-runtime','reservation-runtime','attempt-protocol','question-runtime','publication-runtime'].map(n=>fs.readFileSync('factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\n');
const protocol=vm.runInNewContext(`(()=>{${runtime};return {attemptBody,factoryRetryPayload,trackingV3Plan};})()`);
function bridge(w,request){
 return JSON.parse(execFileSync(python,['factory/runner/tests/api_bridge.py',w.db],
  {input:JSON.stringify(request),encoding:'utf8',timeout:15000,maxBuffer:2*1024*1024}));
}
function world(){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'factory-factory-collector-'));
 const w={root,db:path.join(root,'ledger.db'),issue:{...clone(fixture.issue),labels:[{name:'Building'}]},
  comments:[clone(fixture.comment)],pulls:[],writes:[],row:{id:1,key:'global',busy:true,execution_id:'refine-failed',issue_number:99,started_at:'2026-12-09T00:00:00Z'},trace:[]};
 try{
  w.a=bridge(w,{action:'seed_task',payload:clone(fixture.input.payload),flagged:true});
  assert.equal(w.a.result.outcome,'done',w.a.result.stuck_reason);
  w.comments.push({id:55,user:{id:202449424},body:protocol.attemptBody(w.a),
   created_at:'2026-11-30T00:00:00Z',updated_at:'2026-11-30T00:00:00Z'});
  return w;
 }catch(e){fs.rmSync(root,{recursive:true,force:true});throw e;}
}
let execution=0;
function run(w,fault=null){
 const graph=JSON.parse(fs.readFileSync('factory/workflows/collect.json')),nodes=new Map(graph.nodes.map(n=>[n.name,n]));
 const outputs=new Map(),exec='factory-collector-'+(++execution);let name='Manual isolated test',input=[{json:{}}];
 const env=()=>({$json:input[0]?.json,$input:{first:()=>input[0],all:()=>input},$execution:{id:exec},$:n=>({first:()=>outputs.get(n)?.[0],all:()=>outputs.get(n)??[]})});
 const evaluate=v=>typeof v==='string'&&v.startsWith('={{')?vm.runInNewContext('('+v.slice(3,-2).trim()+')',env()):v;
 try{for(let step=0;name;step++){
  assert(step<250,'collector graph loop');w.trace.push(name);const n=nodes.get(name),p=n.parameters;let result=input,branch=0;
  if(fault?.at===name && fault.before)fault.before(w);
  if(n.type.endsWith('.code'))result=vm.runInNewContext('(()=>{'+p.jsCode+'\n})()',env(),{timeout:1000});
  else if(n.type.endsWith('.if')){const value=evaluate(p.conditions.conditions[0].leftValue);if(typeof value!=='boolean')throw Error(String(value));branch=value?0:1;}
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
     data={number:1,user:{id:202449424},body:body.body,title:body.title,head:{ref:body.head,sha:w.a.result.pushed_sha,repo:{full_name:w.a.payload.repository}},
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
   if(fault?.responses?.[name])response=fault.responses[name](clone(response));
   result=[{json:response}];if(fault?.at===name && fault.after)throw Error('lost acknowledgement: '+name);
  }
  outputs.set(name,clone(result));input=result;name=graph.connections[name]?.main?.[branch]?.[0]?.node;
 }return null;}catch(e){return e;}
}
if(!process.argv.includes('--qa-only')){
for(const lost of [null,'Add Flagged','Create review PR']){
 const w=world();try{
  const first=run(w,lost?{at:lost,after:true}:null);
  if(lost){
   assert(first);assert.equal(w.row.execution_id,'refine-failed');
   // Exact existing publication is read back on the next poll; no guard reset.
   assert.equal(run(w),null);
  }else assert.equal(first,null,first?.stack);
  const a=bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body;
  assert.equal(a.status,'released');assert.equal(w.row.busy,true);
  assert(w.issue.labels.some(l=>l.name==='Flagged'));assert(w.issue.labels.some(l=>l.name==='Your QA'));
  assert.equal(w.writes.filter(x=>x.name==='Add Flagged').length,1);
  assert.equal(w.writes.filter(x=>x.name==='Create review PR').length,1);
  assert(w.trace.indexOf('Confirm Flagged')<w.trace.indexOf('Journal QA state'));
  console.log('PASS generated factory collector: '+(lost?'lost '+lost+' acknowledgement, exact readback, no duplicate write':'verified PR, additive Flagged before QA, all-job release'));
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}

{
 const w=world();try{
  const error=run(w,{at:'Read before QA',before:w=>{w.issue.labels=w.issue.labels.filter(l=>l.name!=='Flagged');}});
  assert.match(String(error),/Flagged warning removed/);
  assert(!w.issue.labels.some(l=>l.name==='Your QA'));
  assert.notEqual(bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body.status,'released');
  console.log('PASS generated factory collector: removed Flagged blocks QA and release');
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}

// A real seeded ledger remains reserved while only its poll response represents
// running/uncertain execution. No external service or operational state is used.
for(const uncertain of [false,true]){
 const w=world();try{
  const responses={'Read attempt':r=>({...r,body:{...r.body,status:'running',result:uncertain?{...r.body.result,stopped_proofs:[]}:null}})};
  assert.equal(run(w,{responses}),null);
  assert.equal(w.row.busy,true,'Held refinement guard remains untouched');
  assert.equal(w.writes.length,0);
  assert(!w.trace.includes('Read result comments')&&!w.trace.includes('Read result pulls'));
  assert.notEqual(bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body.status,'released','Poll must keep the build slot');
  console.log('PASS collector running/uncertain build polls independently of held refinement guard');
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}
{
 const w=world();try{
  w.issue.state='closed';
  const responses={'Read attempt':r=>({...r,body:{...r.body,status:'running',result:null}})};
  const error=run(w,{responses,at:'Record closure cancellation',before:()=>{throw Error('closure reached');}});
  assert.match(String(error),/closure reached/);
  assert(!w.trace.includes('Check result readiness'),'Closure must be handled before the running shortcut');
  assert.equal(w.row.execution_id,'refine-failed','Cancellation failure must not change refinement ownership');
  console.log('PASS running build still observes closure before early poll release');
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}

// A stopped result is cancelled before planning if the initial issue is closed.
// Closure after that read must be caught by a fresh pre-write read, not by
// re-testing the old snapshot in another branch.
for(const closeAfterRead of [false,true]){
 const w=world();try{
  if(!closeAfterRead)w.issue.state='closed';
  const responses=closeAfterRead?{'Read result issue':r=>{w.issue.state='closed';return r;}}:{};
  const error=run(w,{responses,at:'Record closure cancellation',before:()=>{throw Error('closure reached');}});
  assert.match(String(error),/closure reached/);
  assert.equal(w.writes.length,0,'Closure must precede GitHub publication');
  assert.equal(w.trace.includes('Plan collection'),closeAfterRead);
  assert(!w.trace.includes('Create review PR')&&!w.trace.includes('Post result marker')&&!w.trace.includes('Add Your QA'));
  assert.equal(w.row.execution_id,'refine-failed');
  console.log('PASS stopped collector closure '+(closeAfterRead?'after initial snapshot is caught by fresh pre-write read':'is routed before collection planning'));
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}

for(const bad of [{statusCode:503},{body:{number:24,user:{id:202449424},state:'open'}},{body:{number:23,user:{id:7},state:'open'}}]){
 const w=world();try{
  const error=run(w,{responses:{'Read result issue':r=>({...r,...bad})}});
  assert.match(String(error),/Publication target read failed/);
  assert.equal(w.row.busy,true);assert.equal(w.writes.length,0);
  assert(!w.trace.includes('Check result readiness'));
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}
console.log('PASS invalid issue evidence stops publication without changing refinement guard');


}

// A real released SQLite attempt is returned from QA with frozen issue feedback.
// Fake execution/push are explicit; real transport ancestry/races are tested separately.
{
 const w=world();try{
  assert.equal(run(w),null);const old=bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body,pr=w.pulls[0];
  const qa={id:100,event:'labeled',label:{name:'Your QA'},actor:{id:202449424},created_at:'2026-12-01T10:00:00Z'};
  const approved={id:101,event:'labeled',label:{name:'Approved'},actor:{id:202449424},created_at:'2026-12-01T10:02:00Z'};
  const feedback={id:500,user:{id:202449424},body:'Please handle empty input.',created_at:'2026-12-01T10:01:00Z',updated_at:'2026-12-01T10:01:00Z'};
  w.comments.push(feedback);w.issue.labels=w.issue.labels.filter(l=>l.name!=='Your QA');w.issue.labels.push({name:'Approved'});
  const events=[...clone(fixture.events),qa,approved],frozen=protocol.factoryRetryPayload(w.issue,w.comments,events,old,old.payload.base_sha,old.payload.model_config);
  assert.equal(frozen.payload.authorization.kind,'rework');assert.equal(frozen.payload.review.feedback[0].body,feedback.body);assert.equal(frozen.payload.branch,old.payload.branch);
  for(const bad of [{...feedback,body:'edited',updated_at:'2026-12-01T10:03:00Z'},null]){
   const comments=w.comments.filter(c=>c.id!==feedback.id);if(bad)comments.push(bad);
   assert.throws(()=>protocol.factoryRetryPayload(w.issue,comments,events,old,old.payload.base_sha,old.payload.model_config),/feedback|comments|Feedback|comment/);
  }
  w.issue.labels=w.issue.labels.filter(l=>l.name!=='Approved');w.issue.labels.push({name:'Building'});
  events.push({id:102,event:'unlabeled',label:{name:'Approved'},actor:{id:202449424},created_at:'2026-12-01T10:03:00Z'});
  w.a=bridge(w,{action:'seed_rework',payload:JSON.parse(JSON.stringify(frozen.payload))});assert.equal(w.a.result.outcome,'done',w.a.result.stuck_reason);
  w.comments.push({id:501,user:{id:202449424},body:protocol.attemptBody(w.a),created_at:'2026-12-01T10:03:00Z',updated_at:'2026-12-01T10:03:00Z'});
  pr.head.sha=w.a.result.pushed_sha;assert.notEqual(pr.head.sha,old.result.pushed_sha);
  const originalBody=pr.body;assert.equal(run(w),null);
  assert.equal(w.pulls.length,1);assert.equal(pr.body,originalBody);assert.equal(w.writes.filter(x=>x.name==='Create review PR').length,1);
  assert.equal(w.writes.filter(x=>x.name==='Post result marker').length,2);
  const completed=bridge(w,{method:'GET',path:'/v2/attempts/'+w.a.id}).body;assert.equal(completed.status,'released');assert.equal(completed.effects.find(e=>e.kind==='pr').external.number,pr.number);
  assert(w.comments.at(-1).body.includes(w.a.result.pushed_sha),'Latest result carries current verification');
  assert.equal(run(w),null);assert.equal(w.writes.filter(x=>x.name==='Post result marker').length,2);
  pr.state='closed';pr.merged=true;pr.merged_at='2026-12-01T10:10:00Z';
  assert.equal(protocol.trackingV3Plan(w.issue,w.comments,events, w.pulls,completed).target,'Done');
  console.log('PASS QA feedback: new verified attempt, same branch/PR, latest result comment, repeated poll and owner-merge tracking');
 }finally{fs.rmSync(w.root,{recursive:true,force:true});}
}
