// Offline packaging only; never imports, activates or runs workflows.
const fs=require('node:fs'),{createHash}=require('node:crypto');
const hash=s=>createHash('sha256').update(s).digest('hex');
const read=p=>fs.readFileSync(p,'utf8');
const file='factory/workflows/track.json';
// Reuse trigger/settings defaults only; this workflow does not acquire a table guard.
const w=JSON.parse(read('factory/scripts/guard-template.json'));
w.nodes=w.nodes.filter(n=>['Manual isolated test','Poll inactive'].includes(n.name));w.connections={};
const refinement=read('factory/scripts/refinement-runtime.cjs');
const runtime=refinement.split('function analyze(')[0]+refinement.slice(refinement.indexOf('function pages('),refinement.indexOf('module.exports ='))+read('factory/scripts/reservation-runtime.cjs').split('module.exports =')[0]+read('factory/scripts/attempt-protocol.cjs').split('module.exports =')[0]+read('factory/scripts/question-runtime.cjs').split('module.exports =')[0]+read('factory/scripts/tracking-runtime.cjs').split('module.exports =')[0]+read('factory/scripts/publication-runtime.cjs').split('module.exports =')[0];
function add(name,type,parameters,notes){const n={id:hash('reserve:'+name).slice(0,32),name,type:'n8n-nodes-base.'+type,typeVersion:{code:2,httpRequest:4.2,if:2.2,stickyNote:1}[type],position:[0,0],parameters,notes};w.nodes.push(n);return n;}
function code(name,body,notes){return add(name,'code',{mode:'runOnceForAllItems',jsCode:runtime+'\n'+body},notes);}
function chain(...names){for(let i=1;i<names.length;i++)connect(names[i-1],names[i]);}
function connect(a,b,branch=0){w.connections[a]??={main:[]};w.connections[a].main[branch]=[{node:b,type:'main',index:0}];}
function http(name,url,{method='GET',body,paginated=false,runner=false}={},notes){const p={method,url,authentication:'genericCredentialType',genericAuthType:'httpHeaderAuth',sendHeaders:true,headerParameters:{parameters:[{name:'Accept',value:'application/vnd.github+json'},{name:'X-GitHub-Api-Version',value:'2026-03-10'}]},options:{timeout:10000,redirect:{redirect:{followRedirects:false}},response:{response:{responseFormat:'json',fullResponse:true,neverError:true}}}};
 if(body)Object.assign(p,{sendBody:true,specifyBody:'json',jsonBody:body});
 if(paginated){p.sendQuery=true;p.queryParameters={parameters:[{name:'per_page',value:'100'}]};p.options.pagination={pagination:{paginationMode:'updateAParameterInEachRequest',parameters:{parameters:[{type:'qs',name:'page',value:'={{ $pageCount + 1 }}'}]},paginationCompleteWhen:'other',completeExpression:'={{ $response.statusCode !== 200 || !Array.isArray($response.body) || $response.body.length < 100 }}',limitPagesFetched:true,maxRequests:100,requestInterval:200}};}
 return Object.assign(add(name,'httpRequest',p,notes),{credentials:{httpHeaderAuth:{id:runner?'OWNER_SELECT_RUNNER_BEARER_CREDENTIAL':'OWNER_SELECT_GITHUB_HEADER_CREDENTIAL',name:runner?'Factory runner bearer':'Factory GitHub orchestrator'}},retryOnFail:false,executeOnce:true});}
const base='https://api.github.com/repos/MBroholm/software-factory';
const vals=n=>`pages($('${n}').all().map(i=>i.json))`;
const selected="$('Select tracked issue').first().json.issue";
const issueUrl=`('${base}/issues/' + ${selected}.number)`;
function condition(name,expr,notes){return add(name,'if',{conditions:{options:{caseSensitive:true,typeValidation:'strict',version:2},conditions:[{id:name,leftValue:expr,rightValue:true,operator:{type:'boolean',operation:'true',singleValue:true}}],combinator:'and'},options:{}},notes);}
// Retry only single-resource GitHub reads, once, after a transient gateway response.
function detailRead(name,url,notes){
 const primary=http(name,url,{},notes+' A gateway failure permits one bounded read retry.');
 const retry=name+' retry', route=name+' gateway failure', ready=name+' response';
 http(retry,url,{},'Repeat the same GitHub GET once after HTTP 502, 503 or 504. No further retry.');
 condition(route,'={{ [502, 503, 504].includes($json.statusCode) }}','Retry only an explicit transient gateway status. Other responses go straight to validation.');
 add(ready,'code',{mode:'runOnceForAllItems',jsCode:
  `const response = $input.first().json;
if (response.statusCode !== 200) throw new Error(${JSON.stringify(name+' failed with HTTP ')} + response.statusCode + '; inspect runner receipts');
return [{json:response}];`},'Validate the final response before later calls or writes. Report only the HTTP status on failure.');
 chain(primary.name,route,retry,ready);
 connect(route,ready,1);
}
http('Discover tracked issues',base+'/issues?state=all&sort=created&direction=asc',{paginated:true},'Read all pages, including closed owner tasks. Failed or truncated discovery stops this poll.');
code('Select tracked issue',`const candidates=trackingCandidates(pages($input.all().map(i=>i.json)));return [{json:{issue:candidates.length?candidates[Math.floor(Date.now()/60000)%candidates.length]:null}}];`,'Rotate across sorted owner Building/QA and closed Waiting/Stuck/active tasks by UTC minute, so unchanged QA cannot starve another result. Approved tasks cannot be overwritten by stale PRs.');
condition('Have tracked issue',`={{ ${selected} !== null }}`,'No tracked task ends this poll as no-work.');
code('No work',"return [{json:{outcome:'no_work',acknowledged:true,issue_number:null}}];",'No candidate: release this execution only.');
for(const prefix of ['Read','Recheck','Final']) {
 detailRead(prefix+' issue',`={{ ${issueUrl} }}`,'Read current issue state, owner and captured title/body; concurrent changes must stop processing.');
 http(prefix+' comments',`={{ ${issueUrl} + '/comments' }}`,{paginated:true},'Read complete source/handoff/result evidence; edited, duplicate or missing association holds.');
 http(prefix+' events',`={{ ${issueUrl} + '/events' }}`,{paginated:true},'Read full owner approval history so a newer reapproval takes precedence over old results.');
 http(prefix+' pulls',base+'/pulls?state=all&sort=created&direction=asc',{paginated:true},'Paginate all PRs; list results are discovery only and never establish merged status.');
 // Detailed result data is obtained for every PR via HTTP pagination over issue-specific head list
 // below: the list API lacks merged boolean, so read candidate detail separately.
 code(prefix+' association',`const response=$('${prefix} issue response').first().json;demand(response.statusCode===200,'Issue read failed');const prs=${vals(prefix+' pulls')};return [{json:{issue:response.body,comments:${vals(prefix+' comments')},events:${vals(prefix+' events')},pulls:prs.map(p=>({...p,merged:!!p.merged_at})),runner_id:v3marked(${vals(prefix+' comments')},'attempt',response.body.number).at(-1)?.meta.attempt??null}}];`,'Prepare complete discovery snapshot. Detailed current PR will verify merge before transition.');
 http(prefix+' runner attempt',`={{ 'http://RUNNER_PRIVATE_HOST:8787/v2/attempts/' + $('${prefix} association').first().json.runner_id }}`,{runner:true},'Read current marked attempt from the runner, never infer validity from owner-owned factory token alone.');
 code(prefix+' attach ledger',`const r=$input.first().json;demand(r.statusCode===200,'Runner result read failed');return [{json:{...$('${prefix} association').first().json,ledger:r.body}}];`,'Attach only authenticated durable attempt/result. Unknown runner identity stops tracking.');
 chain(prefix+' association',prefix+' runner attempt',prefix+' attach ledger',prefix+' plan');
 code(prefix+' plan',`const s=$('${prefix} attach ledger').first().json;return [{json:trackingPlan(s.issue,s.comments,s.events,s.pulls,s.ledger)}];`,'Require exact current ledger association and verification receipts. Unknown predecessor effects hold; closed issue never proves slot release.');
 condition(prefix+' has result',`={{ $json.result !== null }}`,'Associated PR requires detailed read; closed issue or no-result paths skip that request.');
 detailRead(prefix+' result detail',`={{ '${base}/pulls/' + $('${prefix} plan').first().json.result.pr_number }}`,'Read detailed PR merged boolean/time and current head; never infer merge from closed state or list response.');
 code(prefix+' verified plan',`const r=$input.first().json,s=$('${prefix} attach ledger').first().json,p=$('${prefix} plan').first().json;demand(r.statusCode===200 && r.body.number===p.result.pr_number,'PR detail failed');s.pulls=s.pulls.map(x=>x.number===r.body.number?r.body:x);const verified=trackingPlan(s.issue,s.comments,s.events,s.pulls,s.ledger);demand(JSON.stringify(verified.result)===JSON.stringify(p.result),'PR changed during discovery');return [{json:verified}];`,'Verify detail association/head and authoritative merge evidence. Changed discovery head holds.');
 code(prefix+' ready',`return [{json:$input.first().json}];`,'Join only validated snapshot paths. No errors are routed here.');
 chain(prefix+' issue response',prefix+' comments',prefix+' events',prefix+' pulls',prefix+' association');connect(prefix+' plan',prefix+' has result');connect(prefix+' has result',prefix+' result detail');chain(prefix+' result detail response',prefix+' verified plan',prefix+' ready');connect(prefix+' has result',prefix+' ready',1);
}
condition('Have tracking work',"={{ $json.body !== null || ($json.target !== null && $json.target !== $json.from) }}",'A validated read with no marker or state change completes as no-work now. New PRs or merges arriving afterward wait for the next poll; only planned writes need rechecks.');
code('No tracked changes',"const p=$('Read ready').first().json;demand(p.body===null && (p.target===null || p.target===p.from),'Unexpected pending tracking write');return [{json:{acknowledged:true,outcome:'no_work',issue_number:p.issue_number}}];",'Acknowledge this read-only snapshot and end this poll. Preserve Building/QA and all markers; later external changes are handled by a fresh poll.');
code('Compare snapshot',`const a=$('Read ready').first().json,b=$('Recheck ready').first().json;demand(JSON.stringify(a)===JSON.stringify(b),'Tracking evidence changed before write');return [{json:b}];`,'Repeat source/history/result reads immediately before writes; changes hold rather than guessing.');
condition('Need marker','={{ $json.body !== null }}','Existing current-attempt marker suppresses duplicate comments.');
http('Post result marker',`={{ ${issueUrl} + '/comments' }}`,{method:'POST',body:"={{ {body:$('Compare snapshot').first().json.body} }}"},'Post one current approval/PR/head marker. Unknown POST outcome stops this poll without retry.');
code('Check marker receipt',`const r=$input.first().json;demand(r.statusCode===201 && Number.isSafeInteger(r.body?.id) && r.body.user?.id===OWNER_ID && r.body.body===$('Compare snapshot').first().json.body,'Result POST unconfirmed');return [{json:r.body}];`,'Confirm exact body, actor and created-comment receipt before labels.');
condition('Need transition',"={{ $('Compare snapshot').first().json.target !== null && $('Compare snapshot').first().json.target !== $('Compare snapshot').first().json.from }}",'Unchanged QA/no result skips all label writes.');
http('Add result state',`={{ ${issueUrl} + '/labels' }}`,{method:'POST',body:"={{ {labels:[$('Compare snapshot').first().json.target]} }}"},'Add QA/Done before removing source. Preserve unrelated labels; partial transitions hold.');
code('Check target receipt',`const r=$input.first().json,p=$('Compare snapshot').first().json;demand(r.statusCode===200 && Array.isArray(r.body) && r.body.some(l=>l.name===p.target) && r.body.some(l=>l.name===p.from),'Target label unconfirmed');return [{json:p}];`,'Require acknowledged source and target labels before source removal.');
http('Remove previous state',`={{ ${issueUrl} + '/labels/' + encodeURIComponent($('Compare snapshot').first().json.from) }}`,{method:'DELETE'},'Remove only prior managed state. Never closes an issue, merges a PR or adds Approved.');
code('Check state receipt',`const r=$input.first().json,p=$('Compare snapshot').first().json;demand(r.statusCode===200 && Array.isArray(r.body) && r.body.filter(l=>STATES.includes(l.name)).length===1 && r.body.some(l=>l.name===p.target),'Result transition unconfirmed');return [{json:p}];`,'Unknown/partial label outcome stops this poll for owner inspection.');
code('Complete tracked result',`const p=$('Compare snapshot').first().json,f=$('Final ready').first().json;demand(f.from===(p.target??p.from) && JSON.stringify(f.result)===JSON.stringify(p.result) && f.body===null,'Final result readback changed');return [{json:{acknowledged:true,outcome:p.target?'success':'no_work',issue_number:p.issue_number}}];`,'Require final source/result/marker/state readback before completing this poll; runner issue ownership protects interrupted tracking.');
// Done tasks no longer need current handoff validation on final readback.
const final=w.nodes.find(n=>n.name==='Final plan');final.parameters.jsCode=runtime+`\nconst s=$('Final attach ledger').first().json,p=$('Compare snapshot').first().json;if(state(s.issue)==='Done'){demand(p.target==='Done','Unexpected Done');if(p.body)demand(s.comments.filter(c=>c.body===p.body && c.user?.id===OWNER_ID && c.created_at===c.updated_at).length===1,'Missing final marker');if(p.result){const checked=trackingPlan({...s.issue,labels:s.issue.labels.map(l=>(typeof l==='string'?l:l.name)==='Done'?{name:'Your QA'}:l)},s.comments,s.events,s.pulls,s.ledger);demand(JSON.stringify(checked.result)===JSON.stringify(p.result),'Final association changed');}return [{json:{...p,from:'Done',body:null}}];}return [{json:trackingPlan(s.issue,s.comments,s.events,s.pulls,s.ledger)}];`;
// Final Done must not re-enter result detail policy (already verified twice).
w.nodes.find(n=>n.name==='Final has result').parameters.conditions.conditions[0].leftValue="={{ $json.result !== null && $json.from !== 'Done' }}";
chain('Manual isolated test','Discover tracked issues','Select tracked issue','Have tracked issue');connect('Have tracked issue','Read issue');connect('Have tracked issue','No work',1);chain('Read ready','Check closure cancellation');connect('Have tracking work','Recheck issue');connect('Have tracking work','No tracked changes',1);connect('No tracked changes','Require acknowledged completion');chain('Recheck ready','Compare snapshot','Need marker');connect('Need marker','Post result marker');chain('Post result marker','Check marker receipt','Need transition');connect('Need marker','Need transition',1);connect('Need transition','Add result state');chain('Add result state','Check target receipt','Remove previous state','Check state receipt','Final issue');connect('Need transition','Final issue',1);chain('Final ready','Complete tracked result','Require acknowledged completion');connect('No work','Require acknowledged completion');
condition('Check closure cancellation',"={{ $('Read attach ledger').first().json.issue.state === 'closed' && !!$('Read attach ledger').first().json.ledger }}",'Closed runner tasks record idempotent cancellation before Done writes. Waiting/Stuck/QA closure never proves the slot is free.');
http('Cancel closed attempt',"={{ 'http://RUNNER_PRIVATE_HOST:8787/v2/attempts/' + $('Read attach ledger').first().json.ledger.id + '/cancellation' }}",{runner:true,method:'PUT',body:"={{ {reason:'issue closed',closure_reference:'issue:' + $('Read attach ledger').first().json.issue.number + ':closed'} }}"},'Persist closure and request termination of all registered executions. Keep already-issued effects for collector reconciliation; never release by labels.');
code('Check closed cancellation',"const r=$input.first().json;demand([200,202].includes(r.statusCode),'Cancellation unconfirmed');return [{json:$('Read ready').first().json}];",'Cancellation acknowledgement is durable intent, not stopped proof. Leave pending publication labels for Collect to reconcile. Track can mark other closed issues Done; Collect owns safe slot release.');
connect('Check closure cancellation','Cancel closed attempt');chain('Cancel closed attempt','Check closed cancellation','Have tracking work');connect('Check closure cancellation','Have tracking work',1);
connect('Poll inactive','Discover tracked issues');
code('Require acknowledged completion',"const items=$input.all();demand(items.length===1 && items[0].json.acknowledged===true && ['success','no_work'].includes(items[0].json.outcome),'Tracking incomplete; inspect runner receipts');return items;",'Finish an acknowledged tracking poll. Durable issue ownership and write receipts remain in the runner; this does not change the refinement row.');
w.name='Factory Track';w.active=false;w.pinData={};
for(const n of w.nodes)if(!n.notes)n.notes=({'Manual isolated test':'Run only with verified isolated resources; no refinement guard is acquired.','Poll inactive':'Scheduled runner-coordinated tracking; no refinement table access.'})[n.name];
require('./workflow-layout.cjs').layoutWorkflow(w,'track');
require('./broker-workflows.cjs').brokerize(w,'track');
const output=JSON.stringify(w,null,2)+'\n';if(process.argv.includes('--check')){if(read(file)!==output)throw Error('track.json stale');console.log('track.json matches source');}else fs.writeFileSync(file,output);
