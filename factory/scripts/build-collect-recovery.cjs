// Offline failure/closure branches; cancellation is not proof of termination.
function recoveryStages(b,attempt,issueUrl,a,plan,closureGate){
 const {code,cond,http,receipt,chain,connect,response:r,val:v,vals,releaseBody}=b;
 const base='https://api.github.com/repos/MBroholm/software-factory';
 function effect(name,kind,phase,content,external){http(name,`={{ ${attempt} + '/effects/' + ${kind} }}`,{runner:true,method:'PUT',body:`={{ {phase:'${phase}',content:${content},external:${external}} }}`},'Record recovery intent before external write; reconcile exact evidence. Unknown writes retain the slot.');receipt(name+' receipt',name,[200]);chain(name,name+' receipt');}
 cond('Failure ready',"={{ ['post_failure','confirm_failure'].includes($json.action) }}",'True: publish or reconcile the stopped failure and move it to Stuck. False: end this poll without releasing an active or uncertain task.');
 effect('Journal failure',"'comment'",'intent',`{body:${plan}.body}`,'null');
 cond('Need failure post',`={{ ${plan}.action === 'post_failure' }}`,'True: recheck the issue, record intent and post one failure comment. False: read back the exact existing comment. An absent comment with a prior uncertain POST cannot be reposted.');
 http('Read before failure',`={{ ${issueUrl} }}`,{},'Re-read closure and current Building immediately before posting failure.');
 code('Allow failure post',`const x=${r('Read before failure')};demand(x.statusCode===200 && eligible(x.body) && state(x.body)==='Building','Failure target changed');return [{json:${plan}}];`,'Observed closure or renewed approval suppresses stale failure publication.');
 http('Post failure',`={{ ${issueUrl} + '/comments' }}`,{method:'POST',body:`={{ {body:${plan}.body} }}`},'Post the sanitized failure reason and retained-work references once after intent. Stuck preserves partial work; it neither approves a retry nor discards the original attempt.');receipt('Check failure post','Post failure',[201]);
 http('Read failure comments',`={{ ${issueUrl} + '/comments' }}`,{paginated:true},'Read back unedited exact failure marker and actor.');
 code('Verify failure comment',`const p=failurePlan(${v('Read result issue')},${vals('Read failure comments')},${a});demand(p.action==='confirm_failure','Failure readback missing');return [{json:p}];`,'Require current trusted attempt and exact comment before Stuck transition.');
 effect('Confirm failure',"'comment'",'confirmed',`{body:${plan}.body}`,"{comment_id:$('Verify failure comment').first().json.existing}");
 chain('Failure ready','Need failure post');
 connect('Need failure post','Read before failure');closureGate('Read before failure','Allow failure post');chain('Allow failure post','Journal failure','Journal failure receipt','Post failure','Check failure post','Read failure comments');connect('Need failure post','Read failure comments',1);
 chain('Read failure comments','Verify failure comment','Confirm failure');
 // Closure cancellation is durable and actively stops the named unit. Read its latest proof.
 http('Read cancelled attempt',`={{ ${attempt} }}`,{runner:true},'Read stopped proof after durable cancellation and all-execution stop; acknowledgement alone is insufficient.');receipt('Check cancelled attempt','Read cancelled attempt',[200]);
 code('Validate cancelled execution proof',`const a=${v('Read cancelled attempt')};return [{json:{stopped:factoryStopped(a)}}];`,'Inspect stopped evidence for every registered job. A successful cancellation response only records the request; it does not prove that the processes stopped.');
 cond('Cancelled stopped','={{ $json.stopped }}','True: all required stopped evidence is present, so reconcile closure publication. False: end this poll and keep the task slot; a later poll must check again.');
 const cancelled=v('Read cancelled attempt');
 code('Inspect prior publication state',`const x=${r('Closure fresh issue')},a=${cancelled};demand(x.statusCode===200 && x.body.state==='closed' && x.body.number===a.payload.issue_number && x.body.user?.id===OWNER_ID,'Closure readback failed');const previous=a.effects.find(e=>e.kind==='state');const target=previous?.content.state;const reconcile=!!previous && target!=='Done' && previous.status!=='confirmed';if(reconcile){const managed=x.body.labels.map(l=>typeof l==='string'?l:l.name).filter(l=>STATES.includes(l));demand(managed.length===1 && managed[0]===target,'Earlier publication state uncertain; verify its exact effect before closure');}return [{json:{reconcile,target,kind:target==='Done'?"state":"closure_state"}}];`,'Inspect any earlier state write before publishing closure. Confirm a pending earlier transition only when its exact remote target already persists. Ambiguous or mixed labels stop; closing the issue cannot erase unknown writes.');
 const history="$('Inspect prior publication state').first().json";
 cond('Confirm prior publication state',`={{ ${history}.reconcile }}`,'True: confirm the earlier pending state from exact persisted labels. False: there is no such confirmation to make. Both paths refresh the closed issue before planning its final state.');
 effect('Reconcile prior publication state',"'state'",'confirmed',`{state:${history}.target}`,`{state:${history}.target,issue_number:${a}.payload.issue_number}`);
 chain('Closure fresh issue','Inspect prior publication state','Confirm prior publication state');
 connect('Confirm prior publication state','Reconcile prior publication state');
 chain('Reconcile prior publication state receipt','Closure verify reconciled issue');
 http('Closure verify reconciled issue',`={{ ${issueUrl} }}`,{},'Refresh the closed issue and its labels after confirming the earlier state.');
 chain('Closure verify reconciled issue','Closure transition');
 connect('Confirm prior publication state','Closure verify reconciled issue',1);
 for(const [prefix,target,start,source] of [['Failure','Stuck','Confirm failure receipt',a],['Closure','Done','Cancelled stopped',v('Read cancelled attempt')]]){
  const content=`{state:'${target}'}`;
  const kind=target==='Done'?`${history}.kind`:"'state'";
  effect(prefix+' state intent',kind,'intent',content,'null');
  http(prefix+' fresh issue',`={{ ${issueUrl} }}`,{},'Re-read target state immediately before label changes; closure is independent of free-slot proof.');
  code(prefix+' transition',`const x=${target==='Done'?'$input.first().json':r(prefix+' fresh issue')};demand(x.statusCode===200 && x.body.user?.id===OWNER_ID ${target==='Done'?"&& x.body.state==='closed'":"&& eligible(x.body)"},'Recovery target changed');const current=state(x.body);demand(${target==='Done'?"STATES.includes(current)":"['Building','Stuck'].includes(current)"},'Stale recovery state');return [{json:{current,needed:current!=='${target}'}}];`,target==='Done'?'Require the same owner-closed issue and current managed state. Closure Done records reconciled stopped work; it is not evidence that a PR was merged.':'Require current Building or already-Stuck on an open owner issue. A newer approval must not be overwritten by an old failure.');
  cond(prefix+' labels needed',`={{ $('${prefix} transition').first().json.needed }}`,'Already-persisted target skips mutation, then verifies state and stopped proof.');
  http(prefix+' add label',`={{ ${issueUrl} + '/labels' }}`,{method:'POST',body:`={{ {labels:['${target}']} }}`},'Add target label first; uncertainty holds without automatic retry.');receipt(prefix+' label receipt',prefix+' add label',[200]);
  http(prefix+' remove source',`={{ ${issueUrl} + '/labels/' + encodeURIComponent($('${prefix} transition').first().json.current) }}`,{method:'DELETE'},'Remove only observed prior managed label after target addition acknowledgement.');receipt(prefix+' removal receipt',prefix+' remove source',[200]);
  http(prefix+' final issue',`={{ ${issueUrl} }}`,{},'Read back sole target state before confirming state effect.');
  code(prefix+' verify state',`const x=${r(prefix+' final issue')};demand(x.statusCode===200 && x.body.user?.id===OWNER_ID && state(x.body)==='${target}' && x.body.state==='${target==='Done'?'closed':'open'}','Recovery state readback failed');return [{json:x.body}];`,'Complete state readback is required; a label never proves the worker stopped.');
  effect(prefix+' state confirmed',kind,'confirmed',content,`{state:'${target}',issue_number:${a}.payload.issue_number}`);
  http(prefix+' release',`={{ ${attempt} + '/release' }}`,{runner:true,method:'POST',body:releaseBody(target==='Done'?v('Read cancelled attempt'):source,`${v('Read runner slot')}.generation`,target)},'Compare generation, original all-job stopped proof and every effect. Unknown push/PR/comment cannot be discarded by closure.');receipt(prefix+' release receipt',prefix+' release',[200]);
  code(prefix+' complete',`demand(${v(prefix+' release')}.status==='released','Recovery release unconfirmed');return [{json:{acknowledged:true,outcome:'success',issue_number:${a}.payload.issue_number}}];`,'Acknowledge this collection only after confirmed slot release. Retain the original result and partial work. Stuck needs fresh owner approval for retry; closed Done records reconciliation, not a successful owner-merged build.');
  chain(start,prefix+' fresh issue');
  if(target!=='Done')closureGate(prefix+' fresh issue',prefix+' transition');
  chain(prefix+' transition',prefix+' state intent',prefix+' state intent receipt',prefix+' labels needed');
  connect(prefix+' labels needed',prefix+' add label');chain(prefix+' add label',prefix+' label receipt',prefix+' remove source',prefix+' removal receipt',prefix+' final issue');connect(prefix+' labels needed',prefix+' final issue',1);
  if(target==='Done')chain(prefix+' final issue',prefix+' verify state');
  else closureGate(prefix+' final issue',prefix+' verify state');
  chain(prefix+' verify state',prefix+' state confirmed');chain(prefix+' state confirmed receipt',prefix+' release',prefix+' release receipt',prefix+' complete','Require acknowledged completion');
 }
 connect('Question ready','Failure ready',1);connect('Failure ready','Complete read only',1);
 chain('Validate cancellation','Read cancelled attempt','Check cancelled attempt','Validate cancelled execution proof','Cancelled stopped');connect('Cancelled stopped','Complete read only',1);
}
module.exports={recoveryStages};
