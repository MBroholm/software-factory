// Execute the generated reserve/collect/track graphs against real SQLite API + fake externals.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const fixture=require('./check-attempt-protocol.cjs'),clone=x=>JSON.parse(JSON.stringify(x));
const python=process.env.FACTORY_TEST_PYTHON||'factory/local/runner-venv/bin/python';
function setup(){
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'factory-graph-')),db=path.join(tmp,'ledger.db');
 const world={time:'2026-11-27T11:00:00Z',issues:[clone(fixture.issue)],comments:[clone(fixture.comment)],events:clone(fixture.events),pulls:[],calls:[],writes:[],trace:[],row:{id:1,key:'global',busy:false,execution_id:'',issue_number:null,started_at:''},tmp,db};
 world.runner=request=>{
  const input=path.join(tmp,'request.json');
  fs.writeFileSync(input,JSON.stringify({...request,github:{issues:world.issues,comments:world.comments,events:world.events}}));
  const fd=fs.openSync(input,'r');
  try{
   return JSON.parse(execFileSync(python,['factory/runner/tests/bridge.py',db],{
    stdio:[fd,'pipe','pipe'],encoding:'utf8',timeout:10000
   }));
  }finally{fs.closeSync(fd);}
 };
 return world;
}
let execution=0;const nativeSets=new Map();
function run(kind,w,fault=null){
 const graph=require('./advanced/fake-broker.cjs').legacyGraph(JSON.parse(fs.readFileSync(`factory/workflows/${kind}.json`))),nodes=new Map(graph.nodes.map(n=>[n.name,n])),outputs=new Map();
 let name='Manual isolated test',input=[{json:{}}],error=null,previous=null;const runData={};const exec='graph-'+(++execution),trace=[];
 const env=()=>({$json:input[0]?.json,$input:{first:()=>input[0],all:()=>input},$execution:{id:exec},$:ref=>({first:()=>outputs.get(ref)?.[0],all:()=>outputs.get(ref)??[]})});
 const evaluate=v=>typeof v==='string'&&v.startsWith('={{')?vm.runInNewContext('('+v.slice(3,-2).trim()+')',env()):v;
 try{for(let i=0;name;i++){
  assert(i<200,'graph loop');trace.push(name);const n=nodes.get(name),p=n.parameters;let result=input,branch=0;
  if(fault?.at===name && fault.before)fault.before(w);
  if(process.argv.includes('--native-fixtures') && !fault){
   if(!nativeSets.has(kind))nativeSets.set(kind,{graph,fixtures:[]});
   const collect=(value,parts=[])=>{
    if(parts.includes('pagination'))return;
    if(typeof value==='string' && value.startsWith('={{'))nativeSets.get(kind).fixtures.push({label:kind,node:name,path:parts.join('.'),runIndex:0,execution_id:exec,expected:clone(evaluate(value)),input:clone(input),runData:clone(runData),source:previous?{previousNode:previous,previousNodeOutput:0,previousNodeRun:0}:null});
    else if(value && typeof value==='object')for(const [key,v] of Object.entries(value))collect(v,[...parts,key]);
   };collect(p);
  }
  if(n.type.endsWith('.code')){
   result=vm.runInNewContext('(()=>{'+p.jsCode+'\n})()',env(),{timeout:1000});
   assert(Array.isArray(result),name+' must return an array of n8n items');
   for(const item of result)assert(item?.json && typeof item.json==='object' && !Array.isArray(item.json),name+' must return an object in each item.json');
  }
  else if(n.type.endsWith('.splitInBatches')){result=[input[0]];branch=1;}
  else if(n.type.endsWith('.if'))branch=evaluate(p.conditions.conditions[0].leftValue)?0:1;
  else if(n.type.endsWith('.dataTable')){
   let selected=[w.row];if(p.operation==='update'){
    selected=selected.filter(r=>p.filters.conditions.every(c=>c.condition==='isTrue'?r[c.keyName]===true:c.condition==='isFalse'?r[c.keyName]===false:String(r[c.keyName])===String(evaluate(c.keyValue))));
    for(const r of selected)for(const [k,v]of Object.entries(p.columns.value))r[k]=evaluate(v);
   }result=selected.length?selected.map(r=>({json:clone(r)})):[{json:{}}];
  }else if(n.type.endsWith('.httpRequest')){
   const {url,body,method}=require('./advanced/fake-broker.cjs').decode(evaluate(p.url),p.method,p.sendBody?evaluate(p.jsonBody):null);
   w.calls.push({name,method,url,body});let response;
   if(url.startsWith('http://RUNNER_PRIVATE_HOST'))response=w.runner({method,path:new URL(url).pathname,body});
   else{
    let data,statusCode=200;const number=Number(url.match(/\/issues\/(\d+)/)?.[1]),issue=w.issues.find(x=>x.number===number);
    if(url.includes('/issues?'))data=w.issues;
    else if(url.endsWith('/issues/events'))data=w.events.map(e=>({...e,issue:e.issue??{number:w.issues[0].number}}));
    else if(url.includes('/git/ref/heads/main'))data={object:{sha:'a'.repeat(40)}};
    else if(url.includes('/pulls?'))data=w.pulls;
    else if(/\/pulls\/\d+$/.test(url))data=w.pulls.find(pr=>pr.number===Number(url.split('/').at(-1)));
    else if(url.endsWith('/pulls') && method==='POST'){
     data={number:w.pulls.length+1,user:{id:202449424},body:body.body,head:{ref:body.head,sha:'b'.repeat(40),repo:{full_name:'MBroholm/software-factory'}},base:{ref:'main',repo:{full_name:'MBroholm/software-factory'}},state:'open',merged:false,merged_at:null};w.pulls.push(data);statusCode=201;
    }else if(url.endsWith('/comments') && method==='GET')data=w.comments;
    else if(url.endsWith('/comments')){
     data={id:100+w.comments.length,user:{id:202449424},body:body.body,created_at:w.time,updated_at:w.time};w.comments.push(data);statusCode=201;
    }else if(url.endsWith('/events'))data=w.events.filter(e=>!e.issue||e.issue.number===number);
    else if(url.endsWith('/labels') && method==='POST'){
     for(const label of body.labels){if(!issue.labels.some(x=>x.name===label))issue.labels.push({name:label});w.events.push({id:Math.max(99,...w.events.map(e=>e.id))+1,event:'labeled',label:{name:label},actor:{id:202449424},created_at:w.time});}data=issue.labels;
    }else if(method==='DELETE'){
     const label=decodeURIComponent(url.split('/').at(-1));issue.labels=issue.labels.filter(x=>x.name!==label);w.events.push({id:Math.max(99,...w.events.map(e=>e.id))+1,event:'unlabeled',label:{name:label},actor:{id:202449424},created_at:w.time});data=issue.labels;
    }else data=issue;
    if(method!=='GET')w.writes.push({name,method,url,body});response={statusCode,body:clone(data),headers:{}};
   }
   if(fault?.status?.[name]){
    const statusCode=fault.status[name];
    response={statusCode,body:{message:statusCode===429?'Fixture rate limit':'Fixture gateway failure'},
              headers:statusCode===429?{'retry-after':'60'}:{}};
   }
   if(fault?.at===name && fault.after)throw Error('Lost acknowledgement after '+name);
   result=[{json:response}];
  }
  outputs.set(name,clone(result));runData[name]=[{startTime:0,executionTime:0,source:previous?[{previousNode:previous}]:[],data:{main:n.type.endsWith('.splitInBatches')?[[],clone(result)]:[clone(result)]}}];input=result;previous=name;name=graph.connections[name]?.main?.[branch]?.[0]?.node;
 }}catch(e){error=e;}
 w.trace.push(...trace);return {error,trace,outputs};
}
function must(kind,w,fault){const r=run(kind,w,fault);assert.equal(r.error,null,r.error?.stack);return r;}
function slot(w){return w.runner({method:'GET',path:'/v1/slot'}).body;}
function build(w){must('reserve',w);const id=slot(w).attempt_id;assert(id);assert.equal(w.row.busy,false);assert.equal(w.issues[0].labels[0].name,'Building');assert(w.trace.indexOf('Reserve runner')<w.trace.indexOf('Add Building'));assert(w.trace.indexOf('Final Building issue')<w.trace.indexOf('Start attempt'));const a=w.runner({method:'GET',path:'/v1/attempts/'+id}).body;assert.equal(a.status,'dispatching');return id;}
let count=0;
function test(name,fn){if(process.argv.includes('--rate-limit') && !name.startsWith('rate limit'))return;if(process.argv.includes('--state-closure') && !name.startsWith('closure preserves'))return;if(process.argv.includes('--publication-closure') && !name.startsWith('closure cancels before publication'))return;if(process.argv.includes('--submission-recovery') && !name.startsWith('reserved submission recovery'))return;if(process.argv.includes('--review-only') && !/v2 review|explicit owner manual/.test(name))return;if(process.argv.includes('--recovery-only') && !/stopped failure|lost failure|closed released/.test(name))return;const w=setup();try{fn(w);count++;console.log('PASS '+name);}finally{fs.rmSync(w.tmp,{recursive:true,force:true});}}
test('reserve async, blocked second task, supervised fake agent, exact PR, QA and safe release',w=>{
 const id=build(w);must('reserve',w);assert.equal(slot(w).attempt_id,id);
 w.runner({action:'worker',id});must('collect',w);assert.equal(slot(w).attempt_id,null);assert.equal(w.pulls.length,1);assert.equal(w.issues[0].labels[0].name,'Your QA');assert.equal(w.row.busy,false);
 must('collect',w);must('track',w);assert.equal(w.pulls.length,1);assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:result:v2')).length,1);
 w.pulls[0].state='closed';must('track',w);assert.equal(w.issues[0].labels[0].name,'Your QA');
 w.pulls[0].merged=true;w.pulls[0].merged_at='2026-11-27T12:00:00Z';must('track',w);assert.equal(w.issues[0].labels[0].name,'Done');
});
if(process.argv.includes('--submission-recovery') || process.argv.includes('--recovery')){
 for(const boundary of ['Reserve runner','Add Building','Start attempt']){
  test('reserved submission recovery at '+boundary,w=>{
   const beforeStart=boundary==='Start attempt';
   const fault=beforeStart?{at:boundary,before:()=>{throw Error('Interrupted before start');}}:{at:boundary,after:true};
   assert(run('reserve',w,fault).error);
   const original=slot(w), writes=w.writes.length;
   assert(original.attempt_id);
   w.row.busy=false;
   const recovered=run('reserve',w);
   assert.equal(w.writes.length,writes);
   assert.equal(slot(w).attempt_id,original.attempt_id);
   assert.equal(slot(w).generation,original.generation);
   const attempt=w.runner({method:'GET',path:'/v1/attempts/'+original.attempt_id}).body;
   if(beforeStart){
    assert.equal(recovered.error,null,recovered.error?.stack);
    assert.equal(attempt.status,'dispatching');
    assert.equal(w.calls.filter(c=>c.name==='Recover reserved start').length,1);
   }else{
    assert.match(recovered.error?.message??'',/needs owner recovery/);
    assert.equal(attempt.status,'reserved');
   }
  });
 }
}
test('lost PR acknowledgement holds then reconciles exact existing PR without duplicate POST',w=>{
 const id=build(w);w.runner({action:'worker',id});const r=run('collect',w,{at:'Create review PR',after:true});assert(r.error);assert(w.row.busy);assert.equal(slot(w).attempt_id,id);assert.equal(w.pulls.length,1);
 // Simulate explicit owner guard recovery, preserving the independent ledger and remote effects.
 w.row.busy=false;must('collect',w);assert.equal(w.pulls.length,1);assert.equal(slot(w).attempt_id,null);
});
test('rate limit on PR creation holds intent and requires exact readback before release',w=>{
 const id=build(w);
 w.runner({action:'worker',id});
 const pushResult=()=>w.runner({method:'GET',path:'/v1/attempts/'+id}).body;
 const prEffect=()=>pushResult().effects.find(e=>e.kind==='pr');
 const prPosts=()=>w.calls.filter(c=>c.name==='Create review PR' && c.method==='POST').length;
 const failed=run('collect',w,{status:{'Create review PR':429}});
 assert.match(failed.error?.message??'',/Unconfirmed Create review PR/);
 assert.equal(failed.outputs.get('Create review PR')[0].json.statusCode,429);
 assert.equal(prEffect().status,'pending');
 assert.equal(slot(w).attempt_id,id);
 assert.equal(prPosts(),1);
 assert(w.row.busy);
 assert.deepEqual(w.issues[0].labels.map(l=>l.name),['Building']);
 assert.equal(must('collect',w).outputs.get('Report existing hold')[0].json.status,'skipped_held');

 // The simulator applied the mutation before returning 429. Hide it from the
 // recovering read first, then make the exact same PR visible for reconciliation.
 const published=w.pulls.pop();
 w.row.busy=false;
 assert.match(run('collect',w).error?.message??'',/prior PR|unknown|uncertain/i);
 assert.equal(prEffect().status,'pending');
 assert.equal(slot(w).attempt_id,id);
 assert.equal(prPosts(),1);

 w.pulls.push(published);
 w.row.busy=false;
 must('collect',w);
 assert.equal(prEffect().status,'confirmed');
 assert.equal(prEffect().external.number,published.number);
 assert.equal(prPosts(),1);
 assert.equal(slot(w).attempt_id,null);
 assert.deepEqual(w.issues[0].labels.map(l=>l.name),['Your QA']);
});
test('closure after stopped result records cancellation, Done and safe release',w=>{
 const id=build(w);w.runner({action:'worker',id});w.issues[0].state='closed';must('collect',w);assert.equal(w.pulls.length,0);assert.equal(slot(w).attempt_id,null);assert.equal(w.issues[0].labels[0].name,'Done');assert(w.runner({method:'GET',path:'/v1/attempts/'+id}).body.cancellation);
});
test('non-owner and stale approval do not launch',w=>{
 w.issues[0].user.id=9;must('reserve',w);assert.equal(slot(w).attempt_id,null);
 w.issues[0].user.id=202449424;w.issues[0].body='changed';assert(run('reserve',w).error);assert.equal(slot(w).attempt_id,null);
});
test('Track recovers a transient issue read and completes closure',w=>{
 w.issues[0].state='closed';w.issues[0].labels=[{name:'Your QA'}];
 must('track',w,{status:{'Read issue':502}});
 assert.equal(w.issues[0].labels[0].name,'Done');assert.equal(w.row.busy,false);
 assert.equal(w.calls.filter(c=>c.name==='Read issue retry' && c.method==='GET').length,1);
 assert.deepEqual(w.writes.map(c=>c.name),['Add result state','Remove previous state']);
});
test('exhausted Track read retains the guard and every schedule reports a skip',w=>{
 const id=build(w);w.issues[0].state='closed';
 const failed=run('track',w,{status:{'Read issue':502,'Read issue retry':502}});
 assert.match(failed.error?.message??'',/Read issue failed with HTTP 502/);
 assert(!failed.trace.includes('Read comments'));assert(w.row.busy);
 const held=clone(w.row),calls=w.calls.length;
 for(const kind of ['refine','reserve','track','collect']){
  const skip=must(kind,w).outputs.get('Report existing hold')[0].json;
  assert.equal(skip.status,'skipped_held');assert.equal(skip.work_completed,false);
  assert.equal(skip.holding_execution_id,held.execution_id);
  assert.equal(skip.issue_number,w.issues[0].number);
  assert.equal(skip.failure_diagnostic_api,'/api/v1/executions/'+held.execution_id);
 }
 assert.deepEqual(w.row,held);assert.equal(w.calls.length,calls);assert.equal(slot(w).attempt_id,id);
});
test('orphan Building blocks empty-ledger activation',w=>{w.issues[0].labels=[{name:'Building'}];assert(run('reserve',w).error);assert.equal(slot(w).attempt_id,null);});
test('stale QA result cannot overwrite renewed owner Approved',w=>{
 const id=build(w);w.runner({action:'worker',id});w.issues[0].labels=[{name:'Approved'}];assert(run('collect',w).error);assert.equal(w.pulls.length,0);assert.equal(slot(w).attempt_id,id);
});
test('question once, stopped Waiting release, durable answer before Approved and fresh priority continuation',w=>{
 const id=build(w);w.runner({action:'worker',id,outcome:'question'});must('collect',w);
 assert.equal(slot(w).attempt_id,null);assert.equal(w.issues[0].labels[0].name,'Waiting for you');
 const questions=()=>w.comments.filter(c=>c.body.startsWith('<!-- factory:question:v2'));
 assert.equal(questions().length,1);must('collect',w);assert.equal(questions().length,1);
 w.comments.push({id:200,user:{id:202449424},body:`answer ${id}-q1: Use JSON.\nscope: unchanged`,created_at:'2026-11-27T12:00:00Z',updated_at:'2026-11-27T12:00:00Z'});w.time='2026-11-27T13:00:00Z';
 const refined=must('refine',w);assert.equal(w.issues[0].labels[0].name,'Approved');assert(refined.trace.indexOf('Persist scoped answer')<refined.trace.indexOf('Add answered Approved'));
 const predecessor=w.runner({method:'GET',path:'/v1/attempts/'+id}).body;assert(predecessor.question.claim);
 w.issues.push({...clone(fixture.issue),number:1});w.events.push({...clone(fixture.events[0]),id:1,issue:{number:1},created_at:'2026-11-27T09:30:00Z'});
 must('reserve',w);const next=slot(w).attempt_id;assert.notEqual(next,id);const blocked=must('reserve',w);assert(!blocked.trace.includes('Discover all issues'));assert.equal(slot(w).attempt_id,next);
 const a=w.runner({method:'GET',path:'/v1/attempts/'+next}).body;assert.equal(a.payload.authorization.kind,'answer');assert.equal(a.payload.continuation.answer.text,'Use JSON.');assert.equal(a.payload.predecessor,id);
 w.runner({action:'worker',id:next});must('collect',w);assert.equal(w.issues[0].labels[0].name,'Your QA');assert.equal(w.pulls.length,1);must('track',w);
});
test('missing scope stays Waiting; changed scope returns to refinement without approval',w=>{
 const id=build(w);w.runner({action:'worker',id,outcome:'question'});must('collect',w);
 const reply={id:200,user:{id:202449424},body:`answer ${id}-q1: Expand scope.`,created_at:'2026-11-27T12:00:00Z',updated_at:'2026-11-27T12:00:00Z'};w.comments.push(reply);w.time='2026-11-27T13:00:00Z';
 const waiting=must('refine',w);assert.equal(w.issues[0].labels[0].name,'Waiting for you');assert(waiting.trace.includes('Report unanswered question'));
 reply.body+=`\nscope: changed`;must('refine',w);assert.equal(w.issues[0].labels[0].name,'Ideas');assert(!w.writes.some(x=>x.name==='Add answered Approved'));
 const a=w.runner({method:'GET',path:'/v1/attempts/'+id}).body;assert.equal(a.question.claim,null);
});
test('lost question acknowledgement reconciles one marker and releases only with readback',w=>{
 const id=build(w);w.runner({action:'worker',id,outcome:'question'});assert(run('collect',w,{at:'Post owner question',after:true}).error);assert.equal(slot(w).attempt_id,id);assert(w.row.busy);
 w.row.busy=false;must('collect',w);assert.equal(slot(w).attempt_id,null);assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:question:v2')).length,1);
});
if(process.argv.includes('--recovery')) {
 for(const boundary of ['Recheck issue before PR','Recheck issue before marker','Read before question','Read before failure']){
  test('closure cancels before publication at '+boundary,w=>{
   const id=build(w);
   const outcome=boundary==='Read before question'?'question':boundary==='Read before failure'?'stuck':'done';
   w.runner({action:'worker',id,outcome});
   must('collect',w,{at:boundary,before:world=>{world.issues[0].state='closed';}});
   assert.equal(w.pulls.length,boundary==='Recheck issue before marker'?1:0);
   assert.equal(w.comments.filter(c=>/^<!-- factory:(result|question|failure):v2/.test(c.body)).length,0);
   assert.equal(slot(w).attempt_id,null);
   const a=w.runner({method:'GET',path:'/v1/attempts/'+id}).body;
   assert(a.cancellation);
   assert(!a.effects.some(e=>e.status!=='confirmed'));
   assert.equal(w.issues[0].labels[0].name,'Done');
  });
 }
 test('closure retains an in-flight PR until its exact receipt is confirmed',w=>{
  const id=build(w);
  w.runner({action:'worker',id});
  assert(run('collect',w,{at:'Create review PR',after:true,before:world=>{world.issues[0].state='closed';}}).error);
  w.row.busy=false;
  assert.match(run('collect',w).error?.message??'',/Unconfirmed Closure release/);
  const route='/v1/attempts/'+id;
  const attempt=w.runner({method:'GET',path:route}).body;
  const pending=attempt.effects.find(e=>e.kind==='pr');
  assert(attempt.cancellation);
  assert.equal(pending.status,'pending');
  assert.equal(slot(w).attempt_id,id);
  assert.equal(w.pulls.length,1);
  const pr=w.pulls[0];
  assert.equal(pr.body,pending.content.body);
  assert.equal(pr.head.ref,pending.content.head);
  assert.equal(pr.base.ref,pending.content.base);
  assert.equal(pr.head.sha,attempt.result.pushed_sha);
  assert.equal(w.runner({method:'PUT',path:route+'/effects/pr',body:{phase:'confirmed',content:pending.content,
    external:{number:pr.number,sha:pr.head.sha}}}).statusCode,200);
  w.row.busy=false;
  must('collect',w);
  assert.equal(slot(w).attempt_id,null);
  assert.equal(w.pulls.length,1);
  assert(!w.writes.some(x=>x.name==='Post result marker'));
 });
 for(const [outcome,target,remove,release] of [
  ['done','Your QA','Remove Building','Release task reservation'],
  ['question','Waiting for you','Remove question Building','Release Waiting reservation'],
  ['stuck','Stuck','Failure remove source','Failure release']
 ]){
  for(const status of ['pending','confirmed']){
   test('closure preserves '+status+' '+target+' state',w=>{
    const id=build(w);
    w.runner({action:'worker',id,outcome});
    const interruption=status==='pending'?{at:remove,after:true}:{at:release,before:()=>{throw Error('Interrupted before release');}};
    assert(run('collect',w,interruption).error);
    const read=()=>w.runner({method:'GET',path:'/v1/attempts/'+id}).body;
    assert.equal(read().effects.find(e=>e.kind==='state').status,status);
    w.row.busy=false;
    w.issues[0].state='closed';
    must('collect',w);
    const effects=read().effects;
    assert.equal(effects.find(e=>e.kind==='state').external.state,target);
    assert.equal(effects.find(e=>e.kind==='closure_state').external.state,'Done');
    assert.equal(slot(w).attempt_id,null);
   });
  }
 }
 test('closure preserves an ambiguous earlier state and retains the slot',w=>{
   const id=build(w);
   w.runner({action:'worker',id});
   assert(run('collect',w,{at:'Add Your QA',after:true}).error);
   w.row.busy=false;
   w.issues[0].state='closed';
   assert.match(run('collect',w).error?.message??'',/Earlier publication state uncertain/);
   assert.equal(slot(w).attempt_id,id);
   assert(!w.writes.some(x=>x.name==='Closure add label'));
 });
 test('stopped failure publishes once, releases Stuck and fresh owner retry preserves predecessor',w=>{
  const canary='fixture-secret-canary-not-a-real-credential';
  const id=build(w);w.runner({action:'worker',id,outcome:'stuck',redaction_canary:canary});must('collect',w);
  const published=w.comments.find(c=>c.body.startsWith('<!-- factory:failure:v2'));
  assert(published?.body.includes('[redacted]'));assert(!published.body.includes(canary));
  assert.equal(slot(w).attempt_id,null);assert.equal(w.issues[0].labels[0].name,'Stuck');
  must('collect',w);assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:failure:v2')).length,1);
  w.issues[0].labels=[{name:'Approved'}];w.time='2026-11-27T13:00:00Z';
  w.events.push({id:900,event:'labeled',label:{name:'Approved'},actor:{id:202449424},issue:{number:w.issues[0].number},created_at:w.time});
  must('reserve',w);const next=slot(w).attempt_id;assert.notEqual(next,id);
  const a=w.runner({method:'GET',path:'/v1/attempts/'+next}).body;assert.equal(a.payload.authorization.kind,'retry');assert.equal(a.payload.predecessor,id);
  w.runner({action:'worker',id:next});must('collect',w);assert.equal(w.pulls.length,1);
 });
 test('lost failure response reconciles without duplicate POST',w=>{
  const id=build(w);w.runner({action:'worker',id,outcome:'stuck'});assert(run('collect',w,{at:'Post failure',after:true}).error);
  assert.equal(slot(w).attempt_id,id);w.row.busy=false;must('collect',w);assert.equal(slot(w).attempt_id,null);assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:failure:v2')).length,1);
 });
 test('closed released Waiting and Stuck tasks are cancelled and labelled Done',w=>{
  const id=build(w);w.runner({action:'worker',id,outcome:'question'});must('collect',w);w.issues[0].state='closed';must('track',w);
  assert.equal(w.issues[0].labels[0].name,'Done');assert(w.runner({method:'GET',path:'/v1/attempts/'+id}).body.cancellation);assert.equal(slot(w).attempt_id,null);
 });
}
if(process.argv.includes('--review')) {
 test('v2 review keeps unmerged closure in QA and recognizes owner merge',w=>{
  const id=build(w);w.runner({action:'worker',id});must('collect',w);
  w.pulls[0].state='closed';must('track',w);assert.equal(w.issues[0].labels[0].name,'Your QA');
  w.pulls[0].merged=true;w.pulls[0].merged_at='2026-11-27T14:00:00Z';must('track',w);assert.equal(w.issues[0].labels[0].name,'Done');
 });
 test('explicit owner manual QA rework preserves the exact existing PR and old runner result',w=>{
  const id=build(w);w.runner({action:'worker',id});must('collect',w);
  const old=w.runner({method:'GET',path:'/v1/attempts/'+id}).body;
  w.time='2026-11-27T13:00:00Z';w.issues[0].labels=[{name:'Approved'}];
  const approved={id:900,event:'labeled',label:{name:'Approved'},actor:{id:202449424},created_at:w.time};w.events.push(approved);
  // Owner performs the paused, explicit manual handoff; no factory launch creates it.
  const source=fs.readFileSync('factory/scripts/refinement-runtime.cjs','utf8').split('module.exports =')[0]+fs.readFileSync('factory/scripts/reservation-runtime.cjs','utf8').split('module.exports =')[0];
  const policy=vm.runInNewContext('(()=>{'+source+';return {approval,handoff};})()');
  const plan=policy.approval(w.issues[0],w.comments,w.events),body=policy.handoff(plan,w.pulls,'2026-11-27T13:01:00Z').body;
  w.comments.push({id:950,body,user:{id:202449424},created_at:'2026-11-27T13:01:00Z',updated_at:'2026-11-27T13:01:00Z'});
  w.issues[0].labels=[{name:'Building'}];w.events.push({...approved,id:901,event:'unlabeled',created_at:'2026-11-27T13:02:00Z'});
  w.pulls[0].head.sha='c'.repeat(40);w.pulls[0].updated_at='2026-11-27T14:00:00Z';w.time='2026-11-27T14:01:00Z';
  const tracked=must('track',w);assert(tracked.trace.includes('Post result marker'));assert.equal(w.issues[0].labels[0].name,'Your QA');assert.equal(w.pulls.length,1);
  assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:result:v1 ')).length,1);
  must('track',w);assert.equal(w.comments.filter(c=>c.body.startsWith('<!-- factory:result:v1 ')).length,1);
  assert.deepEqual(w.runner({method:'GET',path:'/v1/attempts/'+id}).body.result,old.result);assert.equal(slot(w).attempt_id,null);
 });
}
console.log(`${count} generated runner workflow scenarios passed using real SQLite/API and fake external effects.`);

if(process.argv.includes('--native-fixtures')){fs.mkdirSync('factory/local/runner-native',{recursive:true});for(const [kind,set]of nativeSets)fs.writeFileSync(`factory/local/runner-native/${kind}-expressions.json`,JSON.stringify(set));}
