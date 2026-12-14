// Canvas only: outcome lanes replace the old row-wrapped creation-order layout.
// Every execution node must belong to exactly one visible stage.
function layoutCollection(w){
 const stages=[
  {title:'1. Poll and choose an outcome',roots:['Manual isolated test','Poll inactive'],summary:'Read the reserved attempt and issue closure. Running work ends this poll without comment or PR history. The runner retains its reservation. No refinement table access. Stopped results select one outcome below.'},
  {title:'2. Publish verified work for review',roots:['Flag warning required'],summary:'Preserve Flagged, journal and read back the exact PR and result marker, then confirm Your QA and release the build slot. Owner decides merge.'},
  {title:'3. Ask the owner a question',roots:['Question ready'],summary:'Publish one exact question, confirm Waiting for you, and release only with stopped-work and publication evidence.'},
  {title:'4. Report a stopped failure',roots:['Failure ready'],summary:'Publish the failure once and confirm Stuck. Unknown writes stay held for inspection.'},
  {title:'5. Handle issue closure',roots:['Record closure cancellation'],summary:'Persist cancellation first. Wait for stopped executions; reconcile existing effects before terminal publication and task release.'},
  {title:'6. Complete this poll',roots:['No work','Complete read only','Require acknowledged completion'],summary:'End after acknowledged work or a read-only poll. Durable runner receipts retain unresolved operations; a running task keeps its slot. The refinement guard is untouched.'},
 ];
 require('./workflow-layout.cjs').layoutStages(w,'collect',stages);
}
module.exports={layoutCollection};
