// Pure factory evidence rendering; integrated into generated workflows at T020/T037.
function factoryVerificationSection(record) {
 if(record?.verdict!=='passed' || !/^[a-f0-9]{40}$/.test(record.candidate_sha??'')
  || !/^[a-f0-9]{64}$/.test(record.policy_hash??'') || !Array.isArray(record.suites) || !record.suites.length)
  throw Error('Passing exact-source runner evidence required');
 const safe=value=>publicText(value).replace(/[<>`]/g,'').replace(/[\r\n]/g,' ');
 const suites=record.suites.map(s=>{
  if(s.verdict!=='passed' || !Array.isArray(s.argv) || !s.counts ||
     !['passed','failed','errored','skipped'].every(k=>Number.isSafeInteger(s.counts[k]) && s.counts[k]>=0))
   throw Error('Incomplete runner suite receipt');
  return `- ${safe(s.id)}: ${s.argv.map(safe).join(' ')}; cwd: ${safe(s.cwd??'.')}; image: ${safe(s.image??'unavailable')}; environment: ${safe(s.environment??'unavailable')}; passed: ${s.counts.passed}, failed: ${s.counts.failed}, errored: ${s.counts.errored}, skipped: ${s.counts.skipped}.${s.counts.skipped_test_ids?.includes('product.no-tests-available')?' **No automated product tests available; owner QA required.**':''}`;
 }).join('\n');
 const warning=record.flagged_paths?.length
  ? '\n\n**Warning:** The agent changed existing tests or repository automation and may have made tests pass by changing the tests. Review these changes.' : '';
 return `## Runner verification\nCandidate: ${record.candidate_sha}\nPolicy: ${record.policy_hash}\nEnvironment: ${safe(record.environment??record.target_kind)}\n\n${suites}${warning}\n`;
}
function exactFactoryKeys(value,keys) {
 return value && typeof value==='object' && !Array.isArray(value)
  && JSON.stringify(Object.keys(value).sort())===JSON.stringify([...keys].sort());
}
function validExecutionReference(ref) {
 return exactFactoryKeys(ref,['job_id','deployment_id','attempt_id','generation','stage','configuration_hash'])
  && ['job_id','deployment_id','attempt_id'].every(k=>/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(ref[k]??''))
  && Number.isSafeInteger(ref.generation) && ref.generation>0 && ['agent','verification'].includes(ref.stage)
  && /^[a-f0-9]{64}$/.test(ref.configuration_hash??'');
}
function validDockerProof(p) {
 if(!p || !['normal','abnormal'].includes(p.evidence_path))return false;
 const field=p.evidence_path==='normal'?'supervisor_receipt':'executor_recovery_receipt';
 if(!exactFactoryKeys(p,['backend','execution','daemon_id','daemon_session','container_id','inspection','descendants_terminated','evidence_path',field])
  || p.backend!=='docker-v1' || !validExecutionReference(p.execution) || p.descendants_terminated!==true
  || typeof p.daemon_id!=='string' || !p.daemon_id || typeof p.daemon_session!=='string' || !p.daemon_session
  || !/^[a-f0-9]{64}$/.test(p.container_id??''))return false;
 const i=p.inspection,r=p[field];
 if(!exactFactoryKeys(i,['sha256','running','finished_at','exit_code','oom_killed']) || i.running!==false
  || !Number.isSafeInteger(i.exit_code) || typeof i.oom_killed!=='boolean' || !Number.isFinite(Date.parse(i.finished_at))
  || !/^[a-f0-9]{64}$/.test(i.sha256??''))return false;
 const normal=p.evidence_path==='normal';
 if(!exactFactoryKeys(r,normal?['job_id','configuration_hash','sha256','descendants_terminated']:
  ['job_id','configuration_hash','container_id','inspection_hash','namespace_terminated','sha256'])
  || r.job_id!==p.execution.job_id || r.configuration_hash!==p.execution.configuration_hash || !/^[a-f0-9]{64}$/.test(r.sha256??''))return false;
 return normal?r.descendants_terminated===true:r.namespace_terminated===true && r.container_id===p.container_id && r.inspection_hash===i.sha256;
}
function factoryStopped(a) {
 const r=a?.result,refs=a?.executions;
 if(a?.payload?.contract_version!==2 || a.execution_backend!=='docker-v1' || a.protocol_version!==2 ||
  !r || r.protocol_version!==2 || r.execution_backend!=='docker-v1' || r.attempt!==a.id || r.id!==a.id+'-result'
  || !Array.isArray(refs) || refs.length>100 || !Array.isArray(r.stopped_proofs) || r.stopped_proofs.length!==refs.length)return false;
 if(!refs.length)return r.not_dispatched===true && r.stopped_proof===null;
 if(!refs.every(validExecutionReference) || new Set(refs.map(x=>x.job_id)).size!==refs.length ||
   !r.stopped_proofs.every(validDockerProof) || new Set(r.stopped_proofs.map(p=>p.execution.job_id)).size!==refs.length)return false;
 return refs.every(ref=>ref.attempt_id===a.id && r.stopped_proofs.some(p=>sortedJSON(p.execution)===sortedJSON(ref)))
  && sortedJSON(r.stopped_proof)===sortedJSON(r.stopped_proofs[0]);
}
function factoryResultMetadata(a,prNumber=null) {
 const r=a.result,v=r.verification;
 return {...attemptMetadata(a),result:r.id,sha:r.pushed_sha,pr_number:prNumber,
  verification_id:v.verification_id,policy_hash:v.policy_hash,content_hash:v.content_hash,candidate_sha:v.candidate_sha};
}
function requireFactorySuccess(a) {
 const r=a.result,v=r?.verification,c=r?.candidate,checks=r?.runner_checks;
 demand(factoryStopped(a) && !a.cancellation && !r.cancelled && r.outcome==='done' && r.stopped_proofs.length>0
  && r.stopped_proofs.every(p=>p.evidence_path==='normal' && p.inspection.exit_code===0 && !p.inspection.oom_killed)
  && a.executions.some(ref=>ref.stage==='agent') && a.executions.some(ref=>ref.stage==='verification'),'Factory result is not normally stopped');
 demand(sortedJSON(r.source)===sortedJSON(a.payload.source),'Factory result source identity changed');
 demand(v && c && checks?.verdict==='passed' && v.candidate_sha===r.pushed_sha && c.candidate_sha===r.pushed_sha
  && v.content_hash===c.content_hash && checks.candidate_sha===r.pushed_sha && checks.content_hash===c.content_hash
  && checks.policy_hash===v.policy_hash && checks.verification_id===v.verification_id
  && sortedJSON(a.verification)===sortedJSON(v),'Stale/cross-version verification');
 demand(Array.isArray(checks.suites) && checks.suites.length>0 && new Set(checks.suites.map(s=>s.id)).size===checks.suites.length,'Missing required suite receipts');
 for(const suite of checks.suites){const n=suite.counts;
  demand(suite.verdict==='passed' && n && ['discovered','executed','passed','failed','errored','skipped'].every(k=>Number.isSafeInteger(n[k]) && n[k]>=0)
   && n.passed>0 && n.failed===0 && n.errored===0 && n.executed===n.passed+n.failed+n.errored && n.discovered===n.executed+n.skipped
   && Array.isArray(n.test_ids) && new Set(n.test_ids).size===n.discovered && n.test_ids.length===n.discovered
   && Array.isArray(n.skipped_test_ids) && new Set(n.skipped_test_ids).size===n.skipped && n.skipped_test_ids.length===n.skipped
   && n.skipped_test_ids.every(id=>n.test_ids.includes(id)),'Incomplete runner test counts');
 }
 const push=a.effects.find(e=>e.kind==='push');
 demand(push?.status==='confirmed' && push.external?.sha===r.pushed_sha,'Exact verified push not confirmed');
 return checks;
}
function validateV3Association(issue,comments,pulls,a) {
 demand(a && a.payload.repository===REPOSITORY && a.payload.issue_number===issue.number && a.payload.owner_author_id===OWNER_ID,'Factory task mismatch');
 requireFactorySuccess(a);
 const attempts=v3marked(comments,'attempt',issue.number).filter(m=>m.meta.attempt===a.id);
 demand(attempts.length===1 && sortedJSON(attempts[0].meta)===sortedJSON(attemptMetadata(a)),'Factory attempt marker changed');
 const metadata=factoryResultMetadata(a);delete metadata.pr_number;
 const marker=`<!-- factory:pr:v3 ${JSON.stringify(metadata)} -->`;
 const branch=pulls.filter(pr=>pr.head?.repo?.full_name===REPOSITORY && pr.head.ref===a.payload.branch);
 demand(branch.length<=1 && branch.every(pr=>a.payload.review ? pr.number===a.payload.review.pr_number && pr.body===a.payload.review.pr_body && pr.title===a.payload.review.pr_title && pr.user?.id===OWNER_ID : pr.body?.startsWith(marker+'\n')),'Unrelated/ambiguous factory PR');
 if(a.payload.review)demand(branch.length===1,'Existing review PR missing; never create a replacement');
 if(branch.length){const pr=branch[0];demand(pr.base?.repo?.full_name===REPOSITORY && pr.base.ref==='main' && pr.head.sha===a.result.pushed_sha,'Factory PR SHA/base changed');}
 const results=v3marked(comments,'result',issue.number).filter(m=>m.meta.attempt===a.id);
 demand(results.length<=1 && (!results.length || branch.length===1 && sortedJSON(results[0].meta)===sortedJSON(factoryResultMetadata(a,branch[0].number))),'Existing factory result marker/PR conflict');
 return {pr:branch[0]??null,marker:a.payload.review?a.payload.review.pr_body.split('\n')[0]:marker};
}
function factoryCollectionPlan(issue,comments,pulls,a) {
 demand(a.payload.repository===REPOSITORY && a.payload.issue_number===issue.number && issue.user?.id===OWNER_ID,'Wrong factory publication target');
 if(issue.state==='closed')return {action:'cancel',issue_number:issue.number};
 demand(!a.cancellation,'Cancelled factory result cannot publish');
 if(!a.result || !factoryStopped(a))return {action:'wait',issue_number:issue.number};
 if(a.payload.authorization.kind==='answer')validateContinuationComments(a.payload,comments);
 if(a.result.outcome==='question')return factoryQuestionPlan(issue,comments,a);
 if(a.result.outcome==='stuck')return factoryFailurePlan(issue,comments,a);
 demand(['Building','Your QA','Stuck'].includes(state(issue)),'Stale factory state');
 const p=a.payload,refined=comments.find(c=>c.id===p.source.refinement_comment_id);
 demand(refined && sha256(refined.body)===p.source.refinement_body_sha256,'Approved refinement changed');
 const captured=p.source.captured_comment_ids.map(id=>{const c=comments.find(c=>c.id===id && c.user?.id===OWNER_ID && !factoryComment(c));demand(c,'Captured source missing');return c;});
 demand(source(issue,captured).source_digest===p.source.source_digest,'Approved source changed');
 const {pr,marker}=validateV3Association(issue,comments,pulls,a),r=a.result;
 if(p.review)demand(pr.state==='open' && !pr.merged_at,'Review PR closed before collection');
 const prior=a.effects.find(e=>e.kind==='pr');
 const body=prior?.content.body??p.review?.pr_body??`${marker}\nRefs #${issue.number}\n\n## Change summary\n${publicText(r.summary)}\n\n${factoryVerificationSection(r.runner_checks)}\n## Agent-reported checks\n${r.agent_reported_checks.map(c=>'- '+publicText(c.command)+': '+publicText(c.outcome)).join('\n')||'None reported.'}\n\n## Unchecked criteria\n${r.unchecked_criteria.map(c=>'- '+publicText(c)).join('\n')||'None reported.'}\n\nOwner decides review and merge.\n`;
 const content={body,head:p.branch,base:'main',title:p.review?.pr_title??`Issue #${issue.number}: verified agent result`};
 if(prior)demand(sortedJSON(prior.content)===sortedJSON(content) && body.startsWith(marker+'\nRefs #'+issue.number+'\n'),'Factory PR intent changed');
 if(pr)demand(pr.user?.id===OWNER_ID && pr.body===body,'Factory PR actor/body changed');
 demand(pr || !prior,'Unknown factory PR write; no blind POST retry');
 const flag=a.effects.find(e=>e.kind==='flagged'),hasFlag=issue.labels.some(l=>(typeof l==='string'?l:l.name)==='Flagged');
 demand(!r.flagged || hasFlag || !flag,'Flagged acknowledgement absent; hold for readback');
 const resultMeta=factoryResultMetadata(a,pr?.number??null),priorComment=a.effects.find(e=>e.kind==='comment');
 const resultBody=priorComment?.content.body??`<!-- factory:result:v3 ${JSON.stringify(resultMeta)} -->\nResult ready for owner review. Runner verification and agent-reported checks are separate.\n${p.review?'\n## Rework on PR #'+p.review.pr_number+'\nThe PR description records the original run. Current verification and summary follow.\n\n'+publicText(r.summary)+'\n\n'+factoryVerificationSection(r.runner_checks)+'\n## Agent-reported checks\n'+(r.agent_reported_checks.map(c=>'- '+publicText(c.command)+': '+publicText(c.outcome)).join('\n')||'None reported.')+'\n\n## Unchecked criteria\n'+(r.unchecked_criteria.map(c=>'- '+publicText(c)).join('\n')||'None reported.')+'\n':''}`;
 if(priorComment){
  const parsed=v3marked([{body:resultBody,user:{id:OWNER_ID},created_at:'unchanged',updated_at:'unchanged'}],'result',issue.number);
  demand(parsed.length===1 && sortedJSON(parsed[0].meta)===sortedJSON(resultMeta),'Journaled factory result identity changed');
 }
 return {action:pr?'confirm_pr':'create_pr',issue_number:issue.number,pr_number:pr?.number??null,pr_body:body,pr_content:content,
  flagged:r.flagged,flag_action:r.flagged?(hasFlag?'confirm':'add'):null,
  flag_content:r.flagged?{label:'Flagged',body:'The agent changed existing tests or repository automation and may have made tests pass by changing the tests. Review these changes.',marker:r.verification.verification_id}:null,
  result_body:resultBody,target:'Your QA'};
}
function factoryQuestionPlan(issue,comments,a) {
 demand(eligible(issue) && !a.cancellation && factoryStopped(a) && a.result.outcome==='question'
  && ['Building','Waiting for you'].includes(state(issue)),'Unsafe factory question');
 const attempt=v3marked(comments,'attempt',issue.number).filter(x=>x.meta.attempt===a.id);
 demand(attempt.length===1 && sortedJSON(attempt[0].meta)===sortedJSON(attemptMetadata(a)),'Factory question attempt changed');
 const body=questionBody(a),marked=v3marked(comments,'question',issue.number).filter(x=>x.meta.attempt===a.id);
 demand(marked.length<=1 && (!marked.length || marked[0].comment.body===body),'Factory question marker changed');
 demand(marked.length || !a.effects.some(e=>e.kind==='comment'),'Unknown factory question write');
 return {action:marked.length?'confirm_question':'post_question',body,existing:marked[0]?.comment.id??null,target:'Waiting for you',issue_number:issue.number};
}
function factoryFailurePlan(issue,comments,a) {
 demand(eligible(issue) && !a.cancellation && factoryStopped(a) && ['Building','Stuck'].includes(state(issue)),'Unsafe factory failure');
 const attempts=v3marked(comments,'attempt',issue.number).filter(x=>x.meta.attempt===a.id);
 demand(attempts.length===1 && sortedJSON(attempts[0].meta)===sortedJSON(attemptMetadata(a)),'Factory failure attempt changed');
 const meta={...attemptMetadata(a),result:a.result.id};
 const checks=a.result.runner_checks;
 const suites=checks?.suites?.map(s=>`- ${publicText(s.id)}: ${publicText(s.verdict)}; ${publicText(s.reason??'')}${s.counts?'; passed: '+s.counts.passed+', failed: '+s.counts.failed+', errored: '+s.counts.errored+', skipped: '+s.counts.skipped:''}`).join('\n')??'No required suite completed.';
 const body=`<!-- factory:failure:v3 ${JSON.stringify(meta)} -->\n## Build stopped\n\n${publicText(a.result.stuck_reason)}\n\nRunner verification: ${publicText(checks?.verdict??'not completed')}. No successful review handoff.\n${suites}\n\nAcceptance remains unchecked. Owner approval is required for a new retry.\n`;
 const marked=v3marked(comments,'failure',issue.number).filter(x=>x.meta.attempt===a.id);
 demand(marked.length<=1 && (!marked.length || marked[0].comment.body===body),'Factory failure marker changed');
 demand(marked.length || !a.effects.some(e=>e.kind==='comment'),'Unknown factory failure write');
 return {action:marked.length?'confirm_failure':'post_failure',body,existing:marked[0]?.comment.id??null,issue_number:issue.number,target:'Stuck'};
}
function trackingV3Plan(issue,comments,events,pulls,a) {
 demand(a?.payload?.contract_version===2 && issue.user?.id===OWNER_ID && !issue.pull_request,'Factory tracking identity missing');
 const current=state(issue);
 if(issue.state==='closed')return {issue_number:issue.number,from:current,target:null,result:null,body:null};
 demand(['Building','Your QA'].includes(current),'Factory tracking cannot override approval');
 if(a.cancellation || !a.result || a.result.outcome!=='done' || !factoryStopped(a)){
  demand(current==='Building','QA requires verified stopped result');return {issue_number:issue.number,from:current,target:null,result:null,body:null};
 }
 const approvalSnapshot=approval({...issue,labels:issue.labels.map(l=>(typeof l==='string'?l:l.name)===current?{name:'Building'}:l)},comments,events,'Building');
 demand(approvalSnapshot.approval_event_id===(a.payload.authorization.approval_event??a.payload.authorization.initial_approval_event)
  && approvalSnapshot.source_digest===a.payload.source.source_digest,'Factory approval/source changed');
 const {pr}=validateV3Association(issue,comments,pulls,a),markers=v3marked(comments,'result',issue.number).filter(x=>x.meta.attempt===a.id);
 if(!markers.length){demand(current==='Building','Missing factory QA result marker');return {issue_number:issue.number,from:current,target:null,result:null,body:null};}
 demand(markers.length===1 && pr && sortedJSON(markers[0].meta)===sortedJSON(factoryResultMetadata(a,pr.number)),'Factory result association changed');
 demand(a.status==='released' && a.effects.every(e=>e.status==='confirmed'),'Factory result has unresolved effects');
 const prEffect=a.effects.find(e=>e.kind==='pr'),comment=a.effects.find(e=>e.kind==='comment'),publication=a.effects.find(e=>e.kind==='state');
 demand(prEffect?.external?.number===pr.number && prEffect.external.sha===a.result.pushed_sha && prEffect.content.body===pr.body
  && comment?.external?.comment_id===markers[0].comment.id && comment.content.body===markers[0].comment.body
  && publication?.external?.state==='Your QA' && publication.external.issue_number===issue.number,'Factory release/publication receipts changed');
 if(a.result.flagged)demand(issue.labels.some(l=>(typeof l==='string'?l:l.name)==='Flagged') && a.effects.some(e=>e.kind==='flagged' && e.status==='confirmed'),'Flagged warning lost');
 demand(typeof pr.merged==='boolean' && (!pr.merged || pr.state==='closed' && Number.isFinite(Date.parse(pr.merged_at))),'Factory merge detail missing');
 return {issue_number:issue.number,from:current,target:current==='Building'?null:(pr.merged?'Done':'Your QA'),
  result:{issue_number:issue.number,attempt:a.id,pr_number:pr.number,head_sha:a.result.pushed_sha},body:null};
}
function factoryReworkPayload(issue,comments,events,a,model,expectedState='Approved') {
 requireFactorySuccess(a);
 demand(a.status==='released' && a.effects.every(e=>e.status==='confirmed'),'Review predecessor unresolved');
 const plan=approval(issue,comments,events,expectedState),old=a.payload;
 demand(plan.source_digest===old.source.source_digest && plan.refinement_body_sha256===old.source.refinement_body_sha256,'Review changed approved task; refine separately');
 const stateEffect=a.effects.find(e=>e.kind==='state'),pr=a.effects.find(e=>e.kind==='pr');
 demand(stateEffect?.external?.state==='Your QA' && pr?.external?.sha===a.result.pushed_sha,'Review requires confirmed QA/PR');
 const previous=events.filter(e=>e.id<plan.approval_event_id && e.event==='labeled' && STATES.includes(e.label?.name)).sort((a,b)=>a.id-b.id).at(-1);
 demand(previous?.label?.name==='Your QA' && previous.actor?.id===OWNER_ID && previous.id>(old.authorization.approval_event??old.authorization.initial_approval_event),'Return must be directly from a new Your QA entry');
 const feedback=comments.filter(c=>c.user?.id===OWNER_ID && !/^(?:<!--\s*)?factory:/.test(lf(c.body).trimStart()) && Date.parse(c.created_at)>Date.parse(previous.created_at) && Date.parse(c.created_at)<Date.parse(plan.approval_timestamp)).sort((a,b)=>a.id-b.id).map(c=>{
  demand(Date.parse(c.updated_at)<Date.parse(plan.approval_timestamp),'Feedback edited after approval');
  return {id:c.id,body:c.body,body_sha256:sha256(c.body),created_at:c.created_at,updated_at:c.updated_at};
 });
 demand(feedback.length>0 && feedback.length<=20 && new Set(feedback.map(c=>c.id)).size===feedback.length,'One to twenty owner feedback comments required before approval');
 const p=JSON.parse(JSON.stringify(old));
 p.predecessor=a.id;p.manifest=a.result.manifest;p.model_config=model;
 p.history=[...(p.history??[]),...(p.continuation?[p.continuation]:[])];delete p.continuation;
 p.authorization={id:`rework:${a.id}:${plan.approval_event_id}`,kind:'rework',initial_approval_event:old.authorization.initial_approval_event,approval_event:plan.approval_event_id,approved_entered_at:plan.approval_timestamp,references:[old.authorization.initial_approval_event,plan.approval_event_id]};
 p.review={pr_number:pr.external.number,pr_body:pr.content.body,pr_title:pr.content.title,head_sha:a.result.pushed_sha,qa_event_id:previous.id,qa_entered_at:previous.created_at,approval_event_id:plan.approval_event_id,approved_at:plan.approval_timestamp,feedback};
 const ids=new Set(p.discussion.map(c=>c.id));for(const c of feedback)if(!ids.has(c.id))p.discussion.push({id:c.id,body:c.body,body_sha256:c.body_sha256});
 return {id:attemptUUID(p),payload:p,plan};
}
function factoryRetryPayload(issue,comments,events,a,base,model,expectedState='Approved') {
 if(a.result?.outcome==='done')return factoryReworkPayload(issue,comments,events,a,model,expectedState);
 demand(a.status==='released' && !a.cancellation && a.result?.outcome==='stuck' && factoryStopped(a)
  && a.effects.every(e=>e.status==='confirmed'),'Factory retry predecessor unresolved');
 const plan=approval(issue,comments,events,expectedState);
 const failures=v3marked(comments,'failure',issue.number).filter(x=>x.meta.attempt===a.id);
 const recorded=a.effects.find(e=>e.kind==='comment');
 demand(failures.length===1 && recorded?.status==='confirmed' && recorded.external.comment_id===failures[0].comment.id
  && recorded.content.body===failures[0].comment.body && Date.parse(failures[0].comment.created_at)<Date.parse(plan.approval_timestamp)
  && events.some(e=>e.event==='labeled' && e.label?.name==='Stuck' && e.id<plan.approval_event_id),'Factory retry needs exact failure and fresh owner approval');
 const same=plan.source_digest===a.payload.source.source_digest && plan.refinement_body_sha256===a.payload.source.refinement_body_sha256;
 const p=same?JSON.parse(JSON.stringify(a.payload)):initialPayload(issue,comments,events,base,model,2).payload;
 p.predecessor=a.id;p.manifest=a.result.manifest;p.base_sha=a.payload.base_sha;
 // A fresh owner approval freezes the currently reviewed execution policy.
 // Preserve source/history, while avoiding a retired verifier policy on retry.
 p.model_config=model;
 if(same)p.history=[...(a.payload.history??[]),...(a.payload.continuation?[a.payload.continuation]:[])];
 delete p.continuation;
 const initial=same?a.payload.authorization.initial_approval_event:plan.approval_event_id;
 p.authorization={id:`retry:${a.id}:${plan.approval_event_id}`,kind:'retry',initial_approval_event:initial,approval_event:plan.approval_event_id,
  approved_entered_at:plan.approval_timestamp,references:[initial,plan.approval_event_id]};
 return {id:attemptUUID(p),payload:p,plan};
}
function releaseRequest(a,generation,state,prNumber=null) {
 const request={generation,stopped_proof:a.result.stopped_proof,publication:{state}};
 if(prNumber!==null)request.publication.pr_number=prNumber;
 demand(factoryStopped(a),'Incomplete stopped proof');request.stopped_proofs=a.result.stopped_proofs;
 return request;
}
module.exports = {factoryVerificationSection,factoryCollectionPlan,factoryStopped,validateV3Association,trackingV3Plan};
