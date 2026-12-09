// Read-only native VM evaluation of synthetic US1–US4 parameters. No workflow imports or HTTP.
const fs=require('node:fs'),assert=require('node:assert/strict');
const root=process.argv[2]||'/usr/local/lib/node_modules/n8n';
assert.equal(require(root+'/package.json').version,'2.48.8','Native n8n baseline mismatch');
const {Workflow,Expression,MAX_IN_PROCESS_WAIT_MS}=require(root+'/node_modules/n8n-workflow');
const {NodeExecutionContext}=require(root+'/node_modules/n8n-core/dist/execution-engine/node-execution-context/node-execution-context.js');
const {HttpRequestV3}=require(root+'/node_modules/n8n-nodes-base/dist/nodes/HttpRequest/V3/HttpRequestV3.node.js');
const {Wait}=require(root+'/node_modules/n8n-nodes-base/dist/nodes/Wait/Wait.node.js');
const wait=new Wait();
const {IfV2}=require(root+'/node_modules/n8n-nodes-base/dist/nodes/If/V2/IfV2.node.js');
const ifNode=new IfV2({name:'if',displayName:'If',group:['transform'],version:2.2,defaults:{name:'If'}});
const set=JSON.parse(fs.readFileSync(0,'utf8'));
const http=new HttpRequestV3({name:'httpRequest',displayName:'HTTP Request',group:['transform'],version:4.2,defaults:{name:'HTTP Request'},inputs:['main'],outputs:['main']});
const nodeTypes={getByNameAndVersion:type=>type.endsWith('.httpRequest')?http:type.endsWith('.wait')?wait:type.endsWith('.if')?ifNode:{description:{name:type.split('.').at(-1),properties:[],inputs:['main'],outputs:['main','main']}}};
async function main(){
 await Expression.initExpressionEngine({engine:'vm',poolSize:1,maxCodeCacheSize:256,bridgeTimeout:5000,bridgeMemoryLimit:128,sharedCaller:true});
 let checks=0;
 try{
  for(const n of set.graph.nodes){assert(n.type.endsWith('.stickyNote')?n.parameters.content?.trim():n.notes?.trim(),'Missing notes '+n.name);if(n.type.endsWith('.wait')){assert.equal(n.parameters.options?.acceptsResumeRequest??false,false);assert.equal(n.parameters.unit,'seconds');assert(MAX_IN_PROCESS_WAIT_MS>30000,'Durable wait threshold');}}
  assert(set.graph.nodes.some(n=>n.type.endsWith('.stickyNote')&&/^[0-9]+\./.test(n.name)),'Numbered stages required');
  const workflow=new Workflow({...structuredClone(set.graph),id:'offline-runner-fixture',active:false,nodeTypes});
  for(const n of set.graph.nodes)workflow.getNode(n.name).parameters=structuredClone(n.parameters);
  for(const f of set.fixtures){
   const node=workflow.getNode(f.node),context={workflow,node,nodeType:nodeTypes.getByNameAndVersion(node.type),mode:'manual',runIndex:f.runIndex,runExecutionData:{resultData:{runData:f.runData}},connectionInputData:f.input,additionalKeys:{$execution:{id:f.execution_id},...(f.additionalKeys??{})},executeData:{source:{main:f.source?[f.source]:[]}}};
   let value;try{value=NodeExecutionContext.prototype._getNodeParameter.call(context,f.path,0);}catch(e){if(f.error){assert.match(e.message,new RegExp(f.error));checks++;continue;}throw Error(f.node+'.'+f.path+': '+e.message);}
   if(f.error){
    // Exercise the real strict If node: the diagnostic string must be rejected
    // as a non-boolean, never converted into the open/false branch.
    assert.equal(value,f.error);
    await assert.rejects(ifNode.execute.call({getInputData:()=>f.input,getNode:()=>node,continueOnFail:()=>false,getNodeParameter:(...args)=>NodeExecutionContext.prototype._getNodeParameter.call(context,...args)}));
    checks++;continue;
   }
   assert.deepEqual(JSON.parse(JSON.stringify(value)),f.expected,f.node+'.'+f.path);checks++;
   if(node.type.endsWith('.wait')&&f.path==='amount'){
    assert(Number.isFinite(value)&&value>0&&value*1000<MAX_IN_PROCESS_WAIT_MS,'Unsafe resolved Wait');
    let requested=false;await wait.execute({getNodeParameter:(name)=>NodeExecutionContext.prototype._getNodeParameter.call(context,name,0),getInputData:()=>f.input,putExecutionToWait:async(until,options)=>{assert.equal(options.acceptsResumeRequest,false);assert(Math.abs(until.getTime()-Date.now()-value*1000)<1000);requested=true;}});assert(requested);checks++;
   }
  }
  for(const node of set.graph.nodes.filter(n=>n.type.endsWith('.wait')))for(const seconds of [10,30]){
   const input=[{json:{retry_delay_seconds:seconds}}];let requested=false;
   await wait.execute({getInputData:()=>input,getNodeParameter:(name)=>workflow.expression.getParameterValue(node.parameters[name],null,0,0,node.name,input,'manual'),putExecutionToWait:async(until,options)=>{assert.equal(options.acceptsResumeRequest,false);const delta=until.getTime()-Date.now();assert(Math.abs(delta-seconds*1000)<1000);assert(delta<MAX_IN_PROCESS_WAIT_MS);requested=true;}});assert(requested);checks++;
  }
  const {getRequestHelperFunctions}=require(root+'/node_modules/n8n-core/dist/execution-engine/node-execution-context/utils/request-helpers/factory.js');
  for(const node of set.graph.nodes.filter(n=>n.parameters.options?.pagination && n.parameters.url?.endsWith('/v2/github/dispatch'))){
   const f=set.fixtures.find(f=>f.node===node.name);assert(f,'Missing paginated broker fixture');
   const p=node.parameters.options.pagination.pagination,request={body:{}};
   for(const parameter of p.parameters.parameters)request.body[parameter.name]=parameter.value;
   const resolve=(value,item,run,execute,keys)=>workflow.expression.getParameterValue(value,{resultData:{runData:f.runData}},item,run,node.name,f.input,'manual',{$execution:{id:f.execution_id},...keys},execute);
   const initial=resolve(node.parameters.jsonBody,0,0,undefined,{}),seen=[];
   const fakeRequest=async(_type,options)=>{
    const body=structuredClone(options.body);seen.push(body);
    assert.deepEqual(body.parameters,{...initial.parameters,page:seen.length},node.name+': native HTTP page advances while preserving filters');
    assert.match(body.request_id,/^[a-f0-9]{8}-[a-f0-9]{4}-5[a-f0-9]{3}-a[a-f0-9]{3}-[a-f0-9]{12}$/);
    if(seen.length===1)assert.equal(body.request_id,initial.request_id);
    assert.equal(new Set(seen.map(r=>r.request_id)).size,seen.length,node.name+': each page needs its own request identity');
    return {statusCode:200,headers:{},body:Array.from({length:seen.length<3?100:1},(_,i)=>({id:100*(seen.length-1)+i+1}))};
   };
   const helpers=getRequestHelperFunctions(workflow,node,{}, {resultData:{runData:f.runData}},f.input);
   const context={getExecutionCancelSignal:()=>undefined,helpers:{...helpers,requestWithAuthentication:fakeRequest}};
   await helpers.requestWithAuthenticationPaginated.call(context,{uri:'http://synthetic-broker.invalid/v2/github/dispatch',method:'POST',body:initial,json:true},0,
    {request,continue:'={{ !('+p.completeExpression.slice(3,-2)+') }}',requestInterval:0,maxRequests:100},'httpHeaderAuth');
   assert.equal(seen.length,3,node.name+': all 201 synthetic rows must be read');checks+=3;
  }
  console.log(`PASS ${set.graph.name}: ${checks} native VM typed-broker parameter checks. Synthetic inputs only.`);
 }finally{await Expression.disposeExpressionEngine();}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
