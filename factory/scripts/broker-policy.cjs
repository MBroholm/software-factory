'use strict';
// Trusted fixed policy evaluator. Input is data, never code or an upstream URL.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
function evaluate(input){
 const files=['refinement-runtime','reservation-runtime','attempt-protocol','collection-runtime','question-runtime','tracking-runtime','publication-runtime'];
 let source=files.map(n=>fs.readFileSync(path.join(__dirname,n+'.cjs'),'utf8').split('module.exports =')[0]).join('\n');
 source=source.replace('const OWNER_ID = 202449424;',`const OWNER_ID = ${JSON.stringify(input.owner_id)};`).replace("const REPOSITORY = 'MBroholm/software-factory';",`const REPOSITORY = ${JSON.stringify(input.repository)};`);
 const program=`
const r=_input.request,s=_input.snapshot,a=_input.attempt,op=r.operation,x=r.arguments;
const live=s.issue,labels=live.labels.map(l=>typeof l==='string'?l:l.name).filter(l=>STATES.includes(l));
demand(live.number===x.issue_number && live.user?.id===OWNER_ID && !live.pull_request,'Wrong owner issue');
const normalized=name=>({...live,labels:[...live.labels.filter(l=>!STATES.includes(typeof l==='string'?l:l.name)),{name}]});
const labelSet=values=>sortedJSON([...values].sort());
const pair=(from,to)=>demand(labelSet(labels)===labelSet(op==='remove_state'?[from,to]:[from]),'Changed/partial task state');
let guard=_input.guard,finish=false;
if(a){
 demand(a.payload.repository===REPOSITORY && a.payload.issue_number===live.number && a.payload.source.source_digest===r.effect.source_digest,'Changed attempt source');
 const clean=JSON.parse(JSON.stringify(a));
 clean.effects=clean.effects.filter(e=>!(e.status==='pending' && e.kind===_input.effect_kind));
 if(op==='resume_answer'||op==='complete_answer'){
  demand(eligible(live) && a.status==='released' && a.question?.claim && !a.question.consumed_by_attempt,'Released answer required');
  demand(labelSet(labels)===labelSet(op==='resume_answer'?['Waiting for you']:['Approved','Waiting for you']),'Changed answer state');
  const plan=answerPlan(normalized('Waiting for you'),s.comments,a);
  demand(plan.action==='claim_answer' && sortedJSON(plan.claim)===sortedJSON(a.question.claim),'Changed scoped answer');
 }else if(_input.effect_kind==='scope_refinement'){
  demand(a.status==='released' && !a.question?.consumed_by_attempt,'Released changed-scope question required');
  pair('Waiting for you','Ideas');demand(answerPlan(normalized('Waiting for you'),s.comments,a).action==='refine_changed_scope','Explicit changed-scope answer required');
 }else if(op==='post_comment' && x.purpose==='attempt'){
  demand(eligible(live) && state(live)==='Building' && a.status==='reserved' && x.body===attemptBody(a),'Exact reserved attempt marker required');
  demand(!s.comments.some(c=>c.body===x.body),'Existing attempt comment must be reconciled');
 }else if(['add_state','remove_state'].includes(op) && x.to_state==='Building'){
  demand(a.status==='reserved' && eligible(live),'Reserved approved input required');pair('Approved','Building');
 }else if(['add_state','remove_state'].includes(op) && x.to_state==='Done'){
  demand(live.state==='closed' && a.cancellation && factoryStopped(a),'Cancelled stopped closure required');pair(x.from_state,'Done');
 }else{
  demand(eligible(live) && factoryStopped(a),'Stopped current factory publication required');
  if(['add_state','remove_state'].includes(op))pair(x.from_state,x.to_state);
  const issue=normalized('Building');
  const plan=factoryCollectionPlan(issue,s.comments,s.pulls,clean);
  if(op==='create_pr')demand(plan.action==='create_pr' && sortedJSON(plan.pr_content)===sortedJSON({title:x.title,body:x.body,head:x.head,base:x.base}) && x.sha===a.result.pushed_sha,'Exact verified PR required');
  else if(op==='post_comment'){
   const body=a.result.outcome==='done'?plan.result_body:plan.body;
   const purpose={done:'result',question:'question',stuck:'failure'}[a.result.outcome];
   demand(x.purpose===purpose && x.body===body && !s.comments.some(c=>c.body===body),'Exact new outcome comment required');
  }else if(op==='add_flagged')demand(a.result.flagged && plan.flag_action==='add','Verified additive warning required');
  else if(['add_state','remove_state'].includes(op)){
   demand(x.from_state==='Building' && x.to_state===plan.target,'Exact outcome transition required');
   if(plan.target==='Your QA')demand(!a.result.flagged || live.labels.some(l=>(typeof l==='string'?l:l.name)==='Flagged'),'Flagged must precede QA');
  }else demand(false,'Unsupported attempt write');
 }
}else{
 const kind=r.effect.guard_execution_id.split(':')[0];
 demand(['refine','track'].includes(kind),'Explicit reviewed workflow scope required');
 if(kind==='refine'){
  demand(eligible(live),'Open refinement required');
  if(!guard){
   demand(op==='add_state' && x.to_state==='Refining','Refinement must begin at explicit entry');
   const plan=analyze(live,s.comments,s.events);plan.issue_comment_watermark=Math.max(0,...s.comments.map(c=>c.id));
   demand(plan.work && plan.original_state===x.from_state && plan.meta.source_digest===r.effect.source_digest,'No fresh refinement source');
   guard={kind,plan,source_digest:plan.meta.source_digest};
  }
  demand(guard.kind===kind && guard.source_digest===r.effect.source_digest,'Guard source changed');
  const p=guard.plan;unchanged(p,normalized('Refining'),s.comments,'Refining');
  if(x.purpose==='failure' || x.to_state==='Ideas'){
   unpublished(p,normalized('Refining'),s.comments);
   const notices=s.comments.filter(c=>c.body===refinementFailure(p,r.effect.guard_execution_id));
   if(op==='post_comment')demand(x.purpose==='failure' && state(live)==='Refining' && x.body===refinementFailure(p,r.effect.guard_execution_id) && notices.length===0,'Exact new provider failure notice required');
   else{
    demand(['add_state','remove_state'].includes(op) && x.from_state==='Refining' && x.to_state==='Ideas','Exact refinement failure transition required');pair('Refining','Ideas');
    demand(notices.length===1 && notices[0].user?.id===OWNER_ID && notices[0].created_at===notices[0].updated_at,'Exact unchanged failure notice required');finish=op==='remove_state';
   }
  }else if(op==='post_comment'){
   demand(x.purpose==='refinement' && state(live)==='Refining' && !p.existing,'New refinement publication required');
   const candidate={id:Math.max(0,...s.comments.map(c=>c.id))+1,body:x.body,user:{id:OWNER_ID},created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'};
   demand(bytes(x.body).length<=20000 && x.body.includes('Issue: https://github.com/'+REPOSITORY+'/issues/'+live.number+'\\n') && x.body.includes('Input digest: '+p.meta.source_digest+'\\n'),'Trusted source layout required');
   const h=history([candidate],live);demand(h.length===1 && sortedJSON(Object.fromEntries(Object.entries(h[0].meta).filter(([k])=>k!=='content_sha256')))===sortedJSON(p.meta),'Refinement source marker changed');
   demand(!s.comments.some(c=>c.body===x.body) && !/[<>@]/.test(x.body.split('\\n').slice(1).join('\\n').replace('<!-- Runtime task template v1; rendered by the workflow, not filled with model authority. -->','').replace('<!-- Workflow-supplied metadata only; the model does not generate this section. -->','')),'Unsafe/duplicate rendered refinement');
  }else{
   demand(['add_state','remove_state'].includes(op),'Refinement only writes its comment/state');
   const from=x.to_state==='Refining'?p.original_state:'Refining',to=x.to_state;
   demand(x.from_state===from && ['Refining','Ready for approval'].includes(to),'Wrong refinement transition');pair(from,to);
   if(to==='Ready for approval'){
    const h=history(s.comments,live).filter(v=>v.meta.source_key===p.meta.source_key);
    demand(h.length===1 && h[0].meta.source_digest===p.meta.source_digest,'Exact persisted refinement required');
    finish=op==='remove_state';
   }
  }
 }else{
  const meta=source(live,s.comments.filter(c=>c.user?.id===OWNER_ID && !factoryComment(c)));
  demand(meta.source_digest===r.effect.source_digest,'Tracked source changed');
  if(!guard){const plan=trackingPlan(live,s.comments,s.events,s.pulls,_input.tracked_attempt);guard={kind,plan,source_digest:meta.source_digest};}
  demand(guard.kind===kind && guard.source_digest===meta.source_digest,'Tracked guard changed');
  const plan=trackingPlan(normalized(guard.plan.from),s.comments,s.events,s.pulls,_input.tracked_attempt);
  demand(plan.target===guard.plan.target && sortedJSON(plan.result)===sortedJSON(guard.plan.result),'Tracked association changed');
  if(op==='post_comment')demand(x.purpose==='handoff' && x.body===guard.plan.body && plan.body===x.body,'Exact historical tracking marker required');
  else{demand(['add_state','remove_state'].includes(op) && x.from_state===guard.plan.from && x.to_state===plan.target && plan.target!==plan.from,'Exact tracked transition required');pair(x.from_state,x.to_state);finish=op==='remove_state';}
 }
}
JSON.stringify({allowed:true,guard:guard??null,finish});`;
 return JSON.parse(vm.runInNewContext(source+'\n'+program,{_input:input},{timeout:1000}));
}
if(require.main===module){
 let data='';process.stdin.setEncoding('utf8');process.stdin.on('data',part=>{data+=part;if(Buffer.byteLength(data)>262144)process.exit(2);});
 process.stdin.on('end',()=>{try{process.stdout.write(JSON.stringify(evaluate(JSON.parse(data))));}catch{process.stderr.write('Broker policy refused input\n');process.exitCode=2;}});
}
module.exports={evaluate};
