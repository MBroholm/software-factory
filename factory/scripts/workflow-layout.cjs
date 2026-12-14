// Build-time canvas presentation only; never edits execution nodes or connections.
// Explicit stage roots stop traversal across stage boundaries. Every node is covered once.
function layoutStages(w,kind,stages){
 w.nodes=w.nodes.filter(n=>!n.type.endsWith('.stickyNote'));
 const byName=new Map(w.nodes.map(n=>[n.name,n]));
 if(byName.size!==w.nodes.length)throw Error('Duplicate workflow node names');
 for(const n of w.nodes)if(typeof n.notes!=='string'||!n.notes.trim())throw Error('Missing notes '+n.name);
 const roots=new Map(),assigned=new Map(),ordered=stages.map(()=>[]);
 stages.forEach((s,i)=>s.roots.forEach(name=>{
  if(!byName.has(name)||roots.has(name))throw Error('Invalid stage root '+name);
  roots.set(name,i);
 }));
 function visit(name,i){
  if(roots.has(name)&&roots.get(name)!==i)return;
  if(assigned.has(name)){if(assigned.get(name)!==i)throw Error('Shared stage '+name);return;}
  if(!byName.has(name))throw Error('Unknown canvas node '+name);
  assigned.set(name,i);ordered[i].push(byName.get(name));
  for(const branch of w.connections[name]?.main??[])for(const edge of branch??[])visit(edge.node,i);
 }
 stages.forEach((s,i)=>s.roots.forEach(name=>visit(name,i)));
 for(const n of w.nodes)if(!assigned.has(n.name))throw Error('Unassigned canvas node '+n.name);
 let y=0;
 stages.forEach((s,i)=>{
  // Keep the manual/scheduled entry points adjacent before their shared path.
  const trigger=n=>/\.(manualTrigger|scheduleTrigger)$/.test(n.type);
  const nodes=[...ordered[i].filter(trigger),...ordered[i].filter(n=>!trigger(n))];
  const height=200+Math.ceil(nodes.length/4)*240;
  nodes.forEach((n,j)=>{const row=Math.floor(j/4),col=row%2?3-j%4:j%4;n.position=[100+col*360,y+200+row*240];});
  w.nodes.push({id:kind+'-stage-'+(i+1),name:s.title,type:'n8n-nodes-base.stickyNote',typeVersion:1,position:[0,y],parameters:{content:'## '+s.title+'\n\n'+s.summary,width:1600,height,color:[4,5,3,6,2,7,4][i%7]}});
  y+=height+160;
 });
}
function layoutWorkflow(w,kind){
 const definitions={
 reserve:[
  ['Check whether a task owns the runner',['Manual isolated test','Poll inactive'],'Read the one-task slot. An empty unheld slot may select approved work; an occupied slot enters submission recovery below. No task is approved here.'],
  ['Choose owner-approved work',['Read continuation queue'],'Read answers, safe retries and issue approval history. Choose one eligible task; an empty queue ends this poll. Orphan Building state stops for inspection.'],
  ['Freeze input and reserve the slot',['Read approval events'],'Recheck the approval, discussion and base commit; capture the runner policy and immutable task input. Atomically claim the slot before any Building writes.'],
  ['Publish Building and the attempt marker',['Prepare attempt journal'],'Record write intent, add Building before removing Approved, then publish the exact attempt marker. Confirm each write. An uncertain effect keeps the slot held.'],
  ['Recheck and start the worker',['Read Building events'],'Read current history, comments and issue again after publication. Start only the same approved input and acknowledged attempt. Start acknowledgement is not task completion.'],
  ['Recover an interrupted submission',['Slot occupied'],'Inspect the existing reservation only. Reconcile its exact receipts before repeating a start request; never select a second task or reset an uncertain hold.'],
  ['End this poll',['No work','Complete submission','Complete recovered submission','Require acknowledged completion'],'Acknowledge no work or accepted submission. The runner retains the task slot while the worker runs; Collect later releases it with stopped and publication evidence.'],
 ],
 track:[
  ['Choose an issue to track',['Manual isolated test','Poll inactive'],'Rotate across eligible tracked issues. No issue ends this poll. Tracking never merges a PR or grants task approval.'],
  ['Read the current result',['Read issue','Have tracking work'],'Read issue, comments, approval history, PRs and the marked runner attempt. A separate PR detail read proves merge status. No changed result ends this poll; closure goes to cancellation.'],
  ['Recheck before publication',['Recheck issue'],'Repeat the relevant snapshot only when a write is planned. Compare source, attempt, verified head and result; a changed snapshot stops publication.'],
  ['Publish the marker and state',['Need marker'],'Post only a missing result marker. Add the target state before removing the old state. Unknown responses stop; there are no blind write retries. Done requires the owner-merged verified PR.'],
  ['Verify the published result',['Final issue'],'Read the final issue, marker and association after writes. Require the exact intended state and verified result before acknowledging completion. This is readback, not a second publication.'],
  ['Cancel a closed issue',['Cancel closed attempt'],'Tell the runner that the issue closed and validate its acknowledgement, then return to the tracking decision. Cancellation does not prove containers stopped or release the task slot.'],
  ['End this poll',['No work','No tracked changes','Complete tracked result','Require acknowledged completion'],'End only an acknowledged read or confirmed transition. No refinement guard is acquired or released. Task execution and stopped-job reconciliation remain in the runner.'],
 ]};
 const stages=definitions[kind];if(!stages)throw Error('Unknown workflow layout '+kind);
 layoutStages(w,kind,stages.map(([title,roots,summary],i)=>({title:(i+1)+'. '+title,roots,summary})));
}
module.exports={layoutStages,layoutWorkflow};
