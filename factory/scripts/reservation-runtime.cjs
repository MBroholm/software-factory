// Reservation policy: durable ownership and approval-time ordering.
function reservationCandidates(issues,queueEvents) {
  demand(Array.isArray(queueEvents),'Complete queue approval events required');
  demand(new Set(issues.map(i=>i.number)).size===issues.length,'Duplicate issue pages');
  // Closed, non-owner and conflicting Building tasks also reserve the slot.
  if (issues.some(i=>!i.pull_request && i.labels?.some(l=>(typeof l==='string'?l:l.name)==='Building'))) return [];
  return issues.filter(i=>eligible(i) && i.labels?.some(l=>(typeof l==='string'?l:l.name)==='Approved'))
    .map(i=>{demand(state(i)==='Approved','Conflicting approval state');return i;}).sort((a,b)=>{
      const entered=issue=>{
        const relevant=queueEvents.filter(e=>e.issue?.number===issue.number && e.label?.name==='Approved' && ['labeled','unlabeled'].includes(e.event)).sort((a,b)=>a.id-b.id);
        const event=relevant.at(-1);demand(event?.event==='labeled' && event.actor?.id===OWNER_ID && Number.isFinite(Date.parse(event.created_at)),'Missing queue approval history');
        return Date.parse(event.created_at);
      };
      return entered(a)-entered(b) || a.number-b.number;
    });
}
function approval(issue,comments,events,expectedState='Approved') {
  demand(eligible(issue) && state(issue)===expectedState,'Issue no longer eligible');
  demand(new Set(comments.map(c=>c.id)).size===comments.length,'Duplicate comments');
  demand(new Set(events.map(e=>e.id)).size===events.length,'Duplicate approval history');
  const relevant=events.filter(e=>['labeled','unlabeled'].includes(e.event) && e.label?.name==='Approved').sort((a,b)=>a.id-b.id);
  demand(relevant.every(e=>Number.isSafeInteger(e.id) && Number.isFinite(Date.parse(e.created_at))),'Invalid approval history');
  // After our transition, the last Approved event is our removal, not new approval.
  if(expectedState==='Building') {
    const removed=relevant.pop(); demand(removed?.event==='unlabeled' && removed.actor?.id===OWNER_ID,'Approval removal missing');
  }
  const event=relevant.at(-1);
  demand(event?.event==='labeled' && event.actor?.id===OWNER_ID,'Missing current explicit owner approval');
  const latest=history(comments,issue).at(-1);
  demand(latest,'Missing successful refinement');
  demand(Date.parse(latest.comment.created_at)<Date.parse(event.created_at)
    && Date.parse(latest.comment.updated_at)<Date.parse(event.created_at),'Refinement not before approval');
  demand(latest.comment.html_url===`https://github.com/${REPOSITORY}/issues/${issue.number}#issuecomment-${latest.comment.id}`,'Invalid refinement URL');
  const included=latest.meta.captured_comment_ids.map(id=>{
    const c=comments.find(c=>c.id===id);
    demand(c?.user?.id===OWNER_ID && !factoryComment(c) && typeof c.body==='string','Captured source missing/changed');return c;
  });
  demand(source(issue,included).source_digest===latest.meta.source_digest,'Approved source edited/deleted');
  return {issue_number:issue.number,approval_event_id:event.id,approval_actor_id:event.actor.id,approval_timestamp:event.created_at,
    refinement_comment_id:latest.comment.id,refinement_url:latest.comment.html_url,
    refinement_created_at:latest.comment.created_at,refinement_updated_at:latest.comment.updated_at,
    refinement_content_sha256:latest.meta.content_sha256,refinement_body_sha256:sha256(latest.comment.body),
    source_digest:latest.meta.source_digest,branch:`issue-${issue.number}`};
}
function sameApproval(original,current) {
  demand(JSON.stringify(original)===JSON.stringify(current),'Approval/refinement/source changed; inspect manually');
}
module.exports = {reservationCandidates,approval,sameApproval};
