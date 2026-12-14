// Canvas only: outcome lanes replace the old row-wrapped creation-order layout.
// Every execution node must belong to exactly one visible stage.
function layoutCollection(w){
 const stages=[
  {title:'1. Read the reserved task and choose its outcome',roots:['Manual isolated test','Poll inactive'],summary:'Read the one-task slot, authenticated attempt and issue. Check closure before readiness. Running work ends this poll without publication history; stopped results select verified work, question or failure. No refinement table access.'},
  {title:'2. Preserve any Flagged warning',roots:['Flag warning required'],summary:'Verified work only. If existing tests or repository automation changed, preserve Flagged before QA. Read the current issue, journal a new warning if needed, then independently read back and confirm it. False goes directly to stage 3.'},
  {title:'3. Create or reconcile the verified PR',roots:['Need PR create'],summary:'Reuse the exact existing PR or recheck the issue, record intent and create it once. Read back the candidate head, body, actor and base before confirming the PR. A lost acknowledgement must not cause another POST.'},
  {title:'4. Publish or reconcile the result comment',roots:['Plan result marker'],summary:'The result marker is a machine-readable association comment, not owner approval. Reuse an exact comment or recheck the issue and post once after intent. Read back its body and actor before confirming.'},
  {title:'5. Move Building to Your QA',roots:['Read before QA'],summary:'Recheck the current open issue and retain Flagged if required. Record state intent, add Your QA before removing Building, then verify the final issue and exact PR association. Already-QA skips label writes, not verification.'},
  {title:'6. Release the completed build slot',roots:['Release task reservation'],summary:'Ask the runner to release only after every job is stopped and push, PR, comment and state effects are confirmed. Confirm the release response. The issue stays Your QA for owner review; only Track can later mark a verified owner merge Done.'},
  {title:'7. Ask the owner a question',roots:['Question ready'],summary:'Alternative to a successful build: publish one exact question, confirm Waiting for you, and release only with stopped-work and publication evidence.'},
  {title:'8. Report a stopped failure',roots:['Failure ready'],summary:'Alternative to success or a question: publish the failure once and confirm Stuck. Unknown writes stay held for inspection.'},
  {title:'9. Handle issue closure',roots:['Record closure cancellation'],summary:'Any fresh closure check may enter here. Persist cancellation first; acknowledgement alone is not stopped proof. Reconcile stopped executions and existing effects before terminal publication and task release.'},
  {title:'10. End this poll',roots:['No work','Complete read only','Require acknowledged completion'],summary:'End only after acknowledged no-work or confirmed collection. A running task keeps its build slot; unknown effects remain retained. The separate Refine guard is never read, reset or released here.'},
 ];
 require('./workflow-layout.cjs').layoutStages(w,'collect',stages);
}
module.exports={layoutCollection};
