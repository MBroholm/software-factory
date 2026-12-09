// Shared offline packaging. Never imports workflows or contacts a runner.
const fs=require('node:fs'),{createHash}=require('node:crypto');
const read=p=>fs.readFileSync(p,'utf8'),hash=s=>createHash('sha256').update(s).digest('hex');
function builder(kind){
 const releaseBody=(a,generation,state,pr=null)=>{
  const publication=`{state:${JSON.stringify(state)}${pr===null?'':',pr_number:'+pr}}`;
  const common=`generation:${generation},stopped_proof:${a}.result.stopped_proof`;
  return `={{ {${common},stopped_proofs:${a}.result.stopped_proofs,publication:${publication}} }}`;
 };
 const w=JSON.parse(read('factory/scripts/guard-template.json'));
 w.nodes=w.nodes.filter(n=>['Manual isolated test','Poll inactive'].includes(n.name));w.connections={};
 const refinement=read('factory/scripts/refinement-runtime.cjs');
 const runtime=refinement.split('function analyze(')[0]+refinement.slice(refinement.indexOf('function pages('),refinement.indexOf('module.exports ='))+['reservation-runtime','attempt-protocol','collection-runtime','question-runtime','publication-runtime'].map(name=>read('factory/scripts/'+name+'.cjs').split('module.exports =')[0]).join('\n');
 const add=(name,type,parameters,notes)=>{const n={id:hash(kind+':'+name).slice(0,32),name,type:'n8n-nodes-base.'+type,typeVersion:{code:2,httpRequest:4.2,if:2.2,stickyNote:1}[type],position:[0,0],parameters,notes};w.nodes.push(n);return n;};
 const code=(name,body,notes)=>add(name,'code',{mode:'runOnceForAllItems',jsCode:runtime+'\n'+body},notes);
 const connect=(a,b,branch=0)=>{w.connections[a]??={main:[]};w.connections[a].main[branch]=[{node:b,type:'main',index:0}];};
 const chain=(...names)=>{for(let i=1;i<names.length;i++)connect(names[i-1],names[i]);};
 const cond=(name,expression,notes)=>add(name,'if',{conditions:{options:{caseSensitive:true,leftValue:'',typeValidation:'strict',version:2},conditions:[{id:hash(name).slice(0,12),leftValue:expression,rightValue:true,operator:{type:'boolean',operation:'true',singleValue:true}}],combinator:'and'},options:{}},notes);
 function http(name,url,{method='GET',body,paginated=false,runner=false}={},notes){
  const p={method,url,authentication:'genericCredentialType',genericAuthType:'httpHeaderAuth',sendHeaders:true,headerParameters:{parameters:runner?[]:[{name:'Accept',value:'application/vnd.github+json'},{name:'X-GitHub-Api-Version',value:'2026-03-10'}]},options:{timeout:10000,redirect:{redirect:{followRedirects:false}},response:{response:{responseFormat:'json',fullResponse:true,neverError:true}}}};
  // Keep nested object closings separate from n8n's expression terminator.
  // VM tokenization treats adjacent `}}` as the end even inside an object expression.
  if(body)Object.assign(p,{sendBody:true,specifyBody:'json',jsonBody:'={{ '+body.slice(3,-2).trim().replace(/}}/g,'} }')+' }}'});
  if(paginated){p.sendQuery=true;p.queryParameters={parameters:[{name:'per_page',value:'100'}]};p.options.pagination={pagination:{paginationMode:'updateAParameterInEachRequest',parameters:{parameters:[{type:'qs',name:'page',value:'={{ $pageCount + 1 }}'}]},paginationCompleteWhen:'other',completeExpression:'={{ $response.statusCode !== 200 || !Array.isArray($response.body) || $response.body.length < 100 }}',limitPagesFetched:true,maxRequests:100,requestInterval:200}};}
  return Object.assign(add(name,'httpRequest',p,notes),{credentials:{httpHeaderAuth:{id:runner?'OWNER_SELECT_RUNNER_BEARER_CREDENTIAL':'OWNER_SELECT_GITHUB_HEADER_CREDENTIAL',name:runner?'Factory runner bearer':'Factory GitHub orchestrator'}},retryOnFail:false,executeOnce:true});
 }
 const response=name=>`$('${name}').first().json`,val=name=>response(name)+'.body',vals=name=>`pages($('${name}').all().map(i=>i.json))`;
 function receipt(name,previous,statuses){code(name,`const r=${response(previous)};demand(${JSON.stringify(statuses)}.includes(r.statusCode),'Unconfirmed ${previous}; stop this poll; preserve runner ownership');return [{json:Array.isArray(r.body)?{entries:r.body}:r.body}];`,'Require expected acknowledgement; timeout/unknown response holds without blind retries.');}
 code('No work',"return [{json:{acknowledged:true,outcome:'no_work',issue_number:null}}];",'End this poll without changing the refinement row or durable runner reservation.');connect('No work','Require acknowledged completion');
 // The runner owns task/issue coordination. This workflow has no table guard.
 code('Require acknowledged completion',"const items=$input.all();demand(items.length===1 && items[0].json.acknowledged===true && ['success','no_work'].includes(items[0].json.outcome),'Poll incomplete; inspect runner receipts');return items;",'Finish only an acknowledged poll. This never clears a refinement guard or releases the runner task slot.');
 function finish(){
  for(const n of w.nodes){
   if(!n.notes)n.notes=({'Manual isolated test':'Run only with identified isolated resources. No refinement table access.','Poll inactive':'60-second runner-coordinated poll; inactive until owner adoption.'})[n.name];
   if(!n.notes)throw Error('Missing note '+n.name);
  }

  w.name=`Factory ${kind[0].toUpperCase()+kind.slice(1)}`;w.active=false;w.pinData={};
  let i=0;for(const n of w.nodes){n.position=[i%7*320,Math.floor(i/7)*250];i++;}
  for(const [i,title,summary] of [[0,'Start a runner-coordinated poll','No n8n control-table access. Atomic reservation and durable effect receipts remain in the runner.'],[1,'Read durable task state','Authenticated runner reads and complete GitHub history; unknown target or evidence stops.'],[2,'Journal and apply effects',kind==='collect'?'Exact candidate/policy evidence; additive Flagged before QA. Journal every write and reconcile lost acknowledgements without replay.':'Intent before write; no blind POST replay. Exact marker/head/base and source readback.'],[3,'Confirm and release','Reserve only acknowledges submission; collect releases durable slot only with stopped/publication proof. Owner reviews and manually imports matching artifacts.']])add(`${i+1}. ${title}`,'stickyNote',{content:`## ${i+1}. ${title}\n\n${summary}`,height:230,width:450}).position=[-500,i*850];
  if(kind==='collect')require('./collection-layout.cjs').layoutCollection(w);
  require('./broker-workflows.cjs').brokerize(w,kind);
  const path=`factory/workflows/${kind}.json`,output=JSON.stringify(w,null,2)+'\n';if(process.argv.includes('--check')){if(read(path)!==output)throw Error(kind+'.json stale');console.log(kind+'.json matches source');}else fs.writeFileSync(path,output);
 }
 return {w,code,connect,chain,cond,http,receipt,response,val,vals,finish,releaseBody,base:'https://api.github.com/repos/MBroholm/software-factory',runner:'http://RUNNER_PRIVATE_HOST:8787/v2'};
}
module.exports={builder};
