// Canvas only: outcome lanes replace the old row-wrapped creation-order layout.
// Every execution node must belong to exactly one visible stage.
function layoutCollection(w){
 w.nodes=w.nodes.filter(n=>!n.type.endsWith('.stickyNote'));
 const stages=[
  {title:'1. Poll and choose an outcome',roots:['Manual isolated test','Poll inactive'],summary:'Read the reserved attempt and issue closure. Running work ends this poll without comment or PR history. The runner retains its reservation. No refinement table access. Stopped results select one outcome below.'},
  {title:'2. Publish verified work for review',roots:['Flag warning required'],summary:'Preserve Flagged, journal and read back the exact PR and result marker, then confirm Your QA and release the build slot. Owner decides merge.'},
  {title:'3. Ask the owner a question',roots:['Question ready'],summary:'Publish one exact question, confirm Waiting for you, and release only with stopped-work and publication evidence.'},
  {title:'4. Report a stopped failure',roots:['Failure ready'],summary:'Publish the failure once and confirm Stuck. Unknown writes stay held for inspection.'},
  {title:'5. Handle issue closure',roots:['Record closure cancellation'],summary:'Persist cancellation first. Wait for stopped executions; reconcile existing effects before terminal publication and task release.'},
  {title:'6. Complete this poll',roots:['No work','Complete read only','Require acknowledged completion'],summary:'End after acknowledged work or a read-only poll. Durable runner receipts retain unresolved operations; a running task keeps its slot. The refinement guard is untouched.'},
 ];
 const roots=new Map(stages.flatMap((s,i)=>s.roots.map(n=>[n,i]))),assigned=new Map();
 function visit(name,i){
  if(roots.has(name)&&roots.get(name)!==i)return;
  if(assigned.has(name)){if(assigned.get(name)!==i)throw Error('Shared collection stage '+name);return;}
  assigned.set(name,i);
  for(const branch of w.connections[name]?.main??[])for(const edge of branch??[])visit(edge.node,i);
 }
 stages.forEach((s,i)=>s.roots.forEach(n=>visit(n,i)));
 for(const n of w.nodes)if(!assigned.has(n.name))throw Error('Unassigned collection node '+n.name);
 let y=0;
 stages.forEach((s,i)=>{
  const nodes=w.nodes.filter(n=>assigned.get(n.name)===i),height=180+Math.ceil(nodes.length/4)*220;
  // One stage per band; alternating row direction keeps adjacent chain nodes nearby.
  nodes.forEach((n,j)=>{const row=Math.floor(j/4),col=row%2?3-j%4:j%4;n.position=[100+col*340,y+170+row*220];});
  w.nodes.push({id:'collect-stage-'+(i+1),name:s.title,type:'n8n-nodes-base.stickyNote',typeVersion:1,position:[0,y],parameters:{content:'## '+s.title+'\n\n'+s.summary,width:1500,height,color:[4,5,3,6,2,7,4][i]}});
  y+=height+160;
 });
}
module.exports={layoutCollection};
