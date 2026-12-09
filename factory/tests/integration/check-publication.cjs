'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const text=fs.readFileSync('factory/scripts/collection-runtime.cjs','utf8').split('module.exports =')[0]+'\n'+fs.readFileSync('factory/scripts/publication-runtime.cjs','utf8').split('module.exports =')[0];
const f=vm.runInNewContext(`(()=>{${text};return {factoryVerificationSection};})()`);
const r={candidate_sha:'a'.repeat(40),policy_hash:'b'.repeat(64),environment:'fixture',
  verdict:'passed',flagged_paths:['tests/changed.py'],suites:[{id:'unit',argv:['python','-m','unittest'],
  verdict:'passed',counts:{passed:2,failed:0,errored:0,skipped:0}}]};
const body=f.factoryVerificationSection(r);
assert.match(body,/Runner verification/);
assert.match(body,/may have made tests pass by changing the tests/);
assert.match(body,/passed: 2/);
const noProduct={...r,suites:[{...r.suites[0],counts:{...r.suites[0].counts,skipped:1,skipped_test_ids:['product.no-tests-available']}}]};
assert.match(f.factoryVerificationSection(noProduct),/No automated product tests available; owner QA required/);
assert.match(body,/a{40}/);
assert.doesNotMatch(f.factoryVerificationSection({...r,flagged_paths:[]}),/may have made tests pass/);
assert.throws(()=>f.factoryVerificationSection({...r,verdict:'incomplete'}));
console.log('Factory publication evidence/warning fixtures passed.');

const fixture=require('../task-fixture.cjs');
const runtime=['refinement-runtime','reservation-runtime','attempt-protocol','collection-runtime','question-runtime','tracking-runtime','publication-runtime']
 .map(n=>fs.readFileSync('factory/scripts/'+n+'.cjs','utf8').split('module.exports =')[0]).join('\n');
const g=vm.runInNewContext(`(()=>{${runtime};return {attemptBody,attemptMetadata,collectionPlan,trackingPlan,factoryResultMetadata,factoryStopped,retryPayload};})()`);
const clone=x=>JSON.parse(JSON.stringify(x));
const id=fixture.input.id,owner=fixture.issue.user.id,repo=fixture.input.payload.repository;
const ref={job_id:'11111111-1111-4111-8111-111111111111',deployment_id:'22222222-2222-4222-8222-222222222222',
 attempt_id:id,generation:1,stage:'agent',configuration_hash:'c'.repeat(64)};
const proof={backend:'docker-v1',execution:ref,daemon_id:'fixture',daemon_session:'fixture',container_id:'d'.repeat(64),
 inspection:{sha256:'e'.repeat(64),running:false,finished_at:'2026-11-29T20:00:00Z',exit_code:0,oom_killed:false},
 descendants_terminated:true,evidence_path:'normal',supervisor_receipt:{job_id:ref.job_id,configuration_hash:ref.configuration_hash,sha256:'f'.repeat(64),descendants_terminated:true}};
const verifierRef={...ref,job_id:'44444444-4444-4444-8444-444444444444',stage:'verification'};
const verifierProof={...clone(proof),execution:verifierRef,supervisor_receipt:{...proof.supervisor_receipt,job_id:verifierRef.job_id}};
const verification={verification_id:'33333333-3333-4333-8333-333333333333',policy_hash:'b'.repeat(64),candidate_sha:'a'.repeat(40),content_hash:'c'.repeat(64)};
const counts={discovered:2,executed:2,passed:2,failed:0,errored:0,skipped:0,test_ids:['x.one','x.two'],skipped_test_ids:[]};
const a={id,payload:{...fixture.input.payload,contract_version:2},status:'terminal',cancellation:null,protocol_version:2,execution_backend:'docker-v1',
 executions:[ref,verifierRef],verification,effects:[{kind:'push',status:'confirmed',external:{sha:verification.candidate_sha}}],
 result:{id:id+'-result',attempt:id,outcome:'done',protocol_version:2,execution_backend:'docker-v1',summary:'Fixture change',checks:[],
  source:clone(fixture.input.payload.source),
  verification,candidate:{candidate_sha:verification.candidate_sha,content_hash:verification.content_hash,tree_id:'d'.repeat(40)},
  runner_checks:{...r,...verification,suites:[{...r.suites[0],counts}]},agent_reported_checks:[{command:'agent check',outcome:'passed'}],
  flagged:true,pushed_sha:verification.candidate_sha,stopped_proof:proof,stopped_proofs:[proof,verifierProof],cancelled:false,unchecked_criteria:[]}};
const marker={id:55,body:g.attemptBody(a),user:{id:owner},created_at:'2026-11-27T11:00:00Z',updated_at:'2026-11-27T11:00:00Z'};
const issue={...fixture.issue,labels:[{name:'Building'}]},comments=[fixture.comment,marker];
const plan=g.collectionPlan(issue,comments,[],a);
assert.match(plan.pr_body,/## Runner verification/);assert.match(plan.pr_body,/## Agent-reported checks/);
assert.equal(plan.flag_action,'add');assert.equal(plan.flag_content.label,'Flagged');
assert.match(plan.pr_body,/may have made tests pass by changing the tests/);
const pr={number:3,body:plan.pr_body,user:{id:owner},head:{ref:a.payload.branch,sha:a.result.pushed_sha,repo:{full_name:repo}},base:{ref:'main',repo:{full_name:repo}},state:'open',merged:false};
const lostPR={...clone(a),effects:[...a.effects,{kind:'pr',status:'unknown',content:plan.pr_content}]};
assert.throws(()=>g.collectionPlan(issue,comments,[],lostPR));
assert.equal(g.collectionPlan(issue,comments,[pr],lostPR).action,'confirm_pr');
const oldResultBody=`<!-- factory:result:v3 ${JSON.stringify(g.factoryResultMetadata(a,3))} -->\nPreviously journaled wording must remain exact.\n`;
const oldResult={id:56,user:{id:owner},created_at:'unchanged',updated_at:'unchanged',body:oldResultBody};
const lostComment={...clone(a),effects:[...a.effects,{kind:'comment',status:'unknown',content:{body:oldResultBody}}]};
assert.equal(g.collectionPlan(issue,[...comments,oldResult],[pr],lostComment).result_body,oldResultBody);
const lostFlag={...clone(a),effects:[...a.effects,{kind:'flagged',status:'unknown',content:plan.flag_content}]};
assert.throws(()=>g.collectionPlan(issue,comments,[],lostFlag));
assert.equal(g.collectionPlan({...issue,labels:[...issue.labels,{name:'Flagged'}]},comments,[],lostFlag).flag_action,'confirm');
for(const mutate of [x=>x.result.verification.content_hash='d'.repeat(64),x=>x.result.stopped_proofs=[],
 x=>x.result.stopped_proof={cgroup_empty:true},x=>x.result.runner_checks.suites[0].counts.passed=100,
 x=>x.result.runner_checks.verdict='incomplete']){
 const bad=clone(a);mutate(bad);let blocked=false;try{blocked=!['create_pr','confirm_pr'].includes(g.collectionPlan(issue,comments,[],bad).action);}catch{blocked=true;}assert(blocked,'Invalid evidence reached publication');
}
assert.throws(()=>g.collectionPlan(issue,[fixture.comment,{...marker,body:marker.body.replace(':v3 ',':v2 ')}],[],a));
console.log('Factory v3 association, separate evidence, additive flag, lost acknowledgements and stale-proof fixtures passed.');
const resultComment={id:56,user:{id:owner},created_at:'2026-11-27T11:01:00Z',updated_at:'2026-11-27T11:01:00Z',
 body:`<!-- factory:result:v3 ${JSON.stringify(g.factoryResultMetadata(a,3))} -->\nResult ready for owner review. Runner verification and agent-reported checks are separate.\n`};
const accepted=clone(a);accepted.status='released';accepted.effects.push(
 {kind:'pr',status:'confirmed',content:plan.pr_content,external:{number:3,sha:a.result.pushed_sha}},
 {kind:'comment',status:'confirmed',content:{body:resultComment.body},external:{comment_id:56}},
 {kind:'state',status:'confirmed',external:{state:'Your QA',issue_number:issue.number}},
 {kind:'flagged',status:'confirmed',content:plan.flag_content,external:{issue_number:issue.number,label:'Flagged'}});
const qa={...issue,labels:[{name:'Your QA'},{name:'Flagged'}]};
const approvedEvents=[...fixture.events,{id:43,event:'unlabeled',label:{name:'Approved'},actor:{id:owner},created_at:'2026-11-27T10:01:00Z'}];
assert.equal(g.trackingPlan(qa,[...comments,resultComment],approvedEvents,[pr],accepted).target,'Your QA');
assert.equal(g.trackingPlan(qa,[...comments,resultComment],approvedEvents,[{...pr,state:'closed',merged:true,merged_at:'2026-11-27T12:00:00Z'}],accepted).target,'Done');
assert.throws(()=>g.trackingPlan({...qa,labels:[{name:'Your QA'}]},[...comments,resultComment],approvedEvents,[pr],accepted));
assert.throws(()=>g.trackingPlan(qa,[...comments,{...resultComment,body:resultComment.body.replace(':v3 ',':v2 ')}],approvedEvents,[pr],accepted));
// A previous Collect failure must not let a later Track poll finish partial publication.
for(const incomplete of [
 {...clone(accepted),status:'terminal'},
 {...clone(accepted),effects:accepted.effects.map(e=>e.kind==='state'?{...e,status:'pending'}:e)},
])assert.throws(()=>g.trackingPlan(qa,[...comments,resultComment],approvedEvents,[{...pr,state:'closed',merged:true,merged_at:'2026-11-27T12:00:00Z'}],incomplete),/unresolved effects/);
console.log('Factory QA/merge tracking and missing-warning/cross-version rejection fixtures passed.');

const failed=clone(a);failed.status='released';failed.result.outcome='stuck';failed.result.flagged=false;failed.effects=[];
const failurePlan=g.collectionPlan(issue,comments,[],failed);
const failure={id:60,user:{id:owner},created_at:'2026-11-27T11:02:00Z',updated_at:'2026-11-27T11:02:00Z',body:failurePlan.body};
failed.effects=[{kind:'comment',status:'confirmed',content:{body:failure.body},external:{comment_id:60}}];
const retryEvents=[...approvedEvents,
 {id:44,event:'labeled',label:{name:'Stuck'},actor:{id:owner},created_at:'2026-11-27T11:02:01Z'},
 {id:45,event:'unlabeled',label:{name:'Stuck'},actor:{id:owner},created_at:'2026-11-27T11:03:00Z'},
 {id:46,event:'labeled',label:{name:'Approved'},actor:{id:owner},created_at:'2026-11-27T11:04:00Z'}];
const next=g.retryPayload({...issue,labels:[{name:'Approved'}]},[...comments,failure],retryEvents,failed,a.payload.base_sha,'current-reviewed-policy');
assert.equal(next.payload.model_config,'current-reviewed-policy');
assert.equal(next.payload.predecessor,failed.id);
assert.equal(JSON.stringify(next.payload.source),JSON.stringify(failed.payload.source));
assert.equal(next.payload.authorization.initial_approval_event,failed.payload.authorization.initial_approval_event);
assert.equal(next.payload.authorization.approval_event,46);
assert.notEqual(failed.payload.model_config,'current-reviewed-policy');
console.log('Factory fresh-approval retry preserves source/history and selects current reviewed policy.');
