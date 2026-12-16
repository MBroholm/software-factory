'use strict';
// Source-owned credential cutover. Preserves node names and graph control flow.
const fs=require('fs');
const expression=s=>typeof s==='string'&&s.startsWith('={{')?s.slice(3,-2).trim():JSON.stringify(s);
function scope(kind,name){
 let a,extra={};
 if(kind==='reserve')a="$('Reserve runner').first().json.body";
 if(kind==='collect')a="$('Read attempt').first().json.body";
 if(kind==='refine'&&/answered|changed scope/.test(name))a="$('Read question registry').first().json.body.find(a=>a.id===$('Plan owner answer').first().json.predecessor)";
 if(a){
  let generation=kind==='reserve'?'a.generation':kind==='collect'?"$('Read runner slot').first().json.body.generation":'a.release_evidence.generation';
  if(kind==='reserve')extra={from_state:"'Approved'",to_state:"'Building'",purpose:"'attempt'"};
  if(kind==='collect'){
   extra={from_state:"'Building'",to_state:"'Your QA'",purpose:JSON.stringify(name==='Post owner question'?'question':name==='Post failure'?'failure':'result'),issue_number:'a.payload.issue_number',sha:'a.result?.pushed_sha'};
   if(/Waiting|question Building/.test(name))extra.to_state="'Waiting for you'";
   if(name.startsWith('Failure')){extra.from_state="$('Failure transition').first().json.current";extra.to_state="'Stuck'";}
   if(name.startsWith('Closure')){extra.from_state="$('Closure transition').first().json.current";extra.to_state="'Done'";}
  }
  if(kind==='refine')extra={from_state:"'Waiting for you'",to_state:"'Ideas'",special:JSON.stringify(name==='Add answered Approved'?'resume_answer':name==='Remove answered Waiting'?'complete_answer':null)};
  return `(()=>{const a=${a};return {effect:{attempt_id:a.id,generation:${generation},source_digest:a.payload.source.source_digest},${Object.entries(extra).map(([k,v])=>k+':'+v).join(',')}};})()`;
 }
 if(kind==='refine' && /refinement (failure|Ideas)|refinement Ideas source/.test(name))return `{effect:{guard_execution_id:'refine:'+String($execution.id),source_digest:$('Plan revision').first().json.meta.source_digest},purpose:'failure',from_state:'Refining',to_state:'Ideas'}`;
 if(kind==='refine')return `{effect:{guard_execution_id:'refine:'+String($execution.id),source_digest:$('Plan revision').first().json.meta.source_digest},purpose:'refinement',from_state:${name==='Add Refining'?"$('Plan revision').first().json.original_state":"'Refining'"},to_state:${name==='Remove Refining source'?"'Refining'":"'Ready for approval'"}}`;
 if(kind==='track')return `(()=>{const s=$('Read attach ledger').first().json,p=$('Compare snapshot').first().json;return {effect:{guard_execution_id:'track:'+String($execution.id),source_digest:brokerSourceDigest(s.issue,s.comments)},purpose:'handoff',from_state:p.from,to_state:p.target};})()`;
 throw Error('Missing write scope '+kind+':'+name);
}
function brokerize(workflow,kind){
 const prefix=fs.readFileSync('factory/scripts/refinement-runtime.cjs','utf8').split('function state(')[0];
 const runtime=fs.readFileSync('factory/scripts/broker-runtime.cjs','utf8').split('module.exports =')[0];
 for(const n of workflow.nodes){
  if(!n.type.endsWith('.httpRequest')||!n.parameters.url.includes('api.github.com'))continue;
  const old=n.parameters,method=old.method??'GET';
  const call=page=>`(()=>{${prefix}\n${runtime}\nreturn brokerRequest(${JSON.stringify(n.name)},${JSON.stringify(method)},${expression(old.url)},${old.jsonBody?expression(old.jsonBody):'null'},${method==='GET'?'null':scope(kind,n.name)},$execution.id,${page});})()`;
  const wrap=s=>'={{ '+s.replace(/}}/g,'} }')+' }}';
  const p={method:'POST',url:'http://RUNNER_PRIVATE_HOST:8787/v2/github/dispatch',authentication:'genericCredentialType',genericAuthType:'httpHeaderAuth',
   sendHeaders:true,headerParameters:{parameters:[]},sendBody:true,specifyBody:'json',jsonBody:wrap(call(1)),
   options:{timeout:60000,redirect:{redirect:{followRedirects:false}},response:{response:{responseFormat:'json',fullResponse:true,neverError:true}}}};
  if(old.options?.pagination){
   const pagination=structuredClone(old.options.pagination.pagination);
   // The native internal resolver retains dynamic values captured inside the
   // large translator IIFE. Keep pagination variables in small expressions
   // over the original request instead. XOR the page index into the UUID's
   // low 48 bits: page identities stay distinct without discarding entropy.
   pagination.parameters={parameters:[
    {type:'body',name:'parameters',value:'={{ ({...$request.body.parameters,page:$pageCount + 1}) }}'},
    {type:'body',name:'request_id',value:"={{ $request.body.request_id.slice(0,24)+(BigInt('0x'+$request.body.request_id.slice(24)) ^ BigInt($pageCount)).toString(16).padStart(12,'0') }}"}
   ]};
   p.options.pagination={pagination};
   n.notes=(n.notes??'')+' Pagination advances the typed page and its request identity from the original request with small native expressions; every page is fetched before planning, up to 100 pages. Identical responses or incomplete reads stop before treating evidence as complete.';
  }
  n.parameters=p;n.credentials={httpHeaderAuth:{id:'OWNER_SELECT_RUNNER_BEARER_CREDENTIAL',name:'Factory runner bearer'}};
  n.retryOnFail=false;n.notes=(n.notes??'')+' Typed runner broker request; n8n holds no GitHub token. A 60-second request budget covers bounded database contention and receipt persistence; timeout never authorizes replay. The runner independently checks source/effect identity and retains unknown writes for reconciliation. Only Refine has an n8n table guard.';
  if(kind==='track' && ['Add result state','Remove previous state'].includes(n.name))n.notes+=' While task admission is paused, only merged Your QA to Done tracking is permitted, with an empty unheld runner slot, valid deployment ownership, reconciled broker effects and an independently verified released factory result. Other writes remain paused.';
 }
 // Include direct runner reads added by individual workflow builders as well
 // as translated GitHub requests. Neither path may time out before SQLite.
 for(const n of workflow.nodes){
  if(n.type.endsWith('.httpRequest') && /RUNNER/.test(n.credentials?.httpHeaderAuth?.id??'')){
   n.parameters.options.timeout=60000;
   if(!n.notes.includes('bounded database contention'))n.notes+=' Runner requests allow 60 seconds for bounded database contention and receipt persistence; timeout never authorizes replay.';
  }
 }
 workflow.meta??={};workflow.meta.factory={protocol_version:2,result_version:3,github_access:'runner-broker',coordination:kind==='refine'?'refinement-table':'runner-owned'};
 workflow.settings??={};workflow.settings.executionOrder='v1';workflow.active=false;
 return workflow;
}
module.exports={brokerize};
