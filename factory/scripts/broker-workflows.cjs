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
 if(kind==='refine')return `{effect:{guard_execution_id:'refine:'+String($execution.id),source_digest:$('Plan revision').first().json.meta.source_digest},purpose:'refinement',from_state:${name==='Add Refining'?"$('Plan revision').first().json.original_state":"'Refining'"},to_state:${name==='Remove Refining source'?"'Refining'":"'Ready for approval'"}}`;
 if(kind==='track')return `(()=>{const s=$('Read ledger snapshot').first().json,p=$('Compare snapshot').first().json;return {effect:{guard_execution_id:'track:'+String($execution.id),source_digest:brokerSourceDigest(s.issue,s.comments)},purpose:'handoff',from_state:p.from,to_state:p.target};})()`;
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
   options:{timeout:20000,redirect:{redirect:{followRedirects:false}},response:{response:{responseFormat:'json',fullResponse:true,neverError:true}}}};
  if(old.options?.pagination){
   const pagination=structuredClone(old.options.pagination.pagination);
   pagination.parameters={parameters:[{type:'body',name:'parameters',value:wrap(call('$pageCount + 1')+'.parameters')},{type:'body',name:'request_id',value:wrap(call('$pageCount + 1')+'.request_id')}]};
   p.options.pagination={pagination};
  }
  n.parameters=p;n.credentials={httpHeaderAuth:{id:'OWNER_SELECT_RUNNER_BEARER_CREDENTIAL',name:'Factory runner bearer'}};
  n.retryOnFail=false;n.notes=(n.notes??'')+' Typed runner broker request; n8n holds no GitHub token. The runner independently checks source/effect identity; an unknown receipt retains the guard.';
  if(kind==='track' && ['Add result state','Remove previous state'].includes(n.name))n.notes+=' While task admission is paused, only merged Your QA to Done tracking is permitted, with an empty unheld runner slot, valid deployment ownership, reconciled broker effects and an independently verified released advanced result. Other writes remain paused.';
 }
 workflow.meta??={};workflow.meta.advanced={protocol_version:2,result_version:3,github_access:'runner-broker'};
 workflow.settings??={};workflow.settings.executionOrder='v1';workflow.active=false;
 return workflow;
}
module.exports={brokerize};
