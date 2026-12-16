// Explicit parameter-only contexts. No claim of a successful remote workflow.
function fixtures(graph){
 const id='11111111-1111-4111-8111-111111111111',source={source_digest:'a'.repeat(64)};
 const issue={number:23,title:'Synthetic',body:'Parameter data',state:'open',user:{id:202449424},labels:[{name:'Building'}]};
 const a={id,generation:1,payload:{contract_version:2,repository:'MBroholm/software-factory',issue_number:23,source,branch:'issue-23'},result:{pushed_sha:'b'.repeat(40)},release_evidence:{generation:1}};
 return graph.nodes.filter(n=>n.parameters.url?.endsWith('/v2/github/dispatch')).map(node=>{
  const base={id,number:23,issue,payload:a.payload,generation:1,result:{pr_number:3,pushed_sha:'b'.repeat(40)},body:'Synthetic parameter-only comment',current:'Building',source:'Ideas'};
  const values={};for(const n of graph.nodes)values[n.name]=n.type.endsWith('.httpRequest')?{statusCode:200,body:base}:structuredClone(base);
  Object.assign(values,{
   'Read runner slot':{statusCode:200,body:{attempt_id:id,generation:1,hold_reason:null}},'Reserve runner':{statusCode:201,body:a},'Read attempt':{statusCode:200,body:a},
   'Read question registry':{statusCode:200,body:[a]},'Plan owner answer':{predecessor:id},'Plan revision':{issue,original_state:'Ideas',meta:source},
   'Read attach ledger':{issue,comments:[],events:[],pulls:[],ledger:a},'Compare snapshot':{from:'Building',target:'Your QA',body:'Synthetic historical marker'},
   'Plan collection':{body:'Synthetic failure',pr_content:{head:'issue-23',base:'main',title:'Synthetic PR',body:'Synthetic PR body'}},
   'Select candidate':{issue},'Select tracked issue':{issue},'Freeze approved input':{id,payload:a.payload},
  });
  const runData={};for(const [name,v]of Object.entries(values))runData[name]=[{data:{main:[[{json:v}]]}}];
  if(runData['Each candidate'])runData['Each candidate'][0].data.main[1]=[{json:issue}];
  return {node:node.name,runIndex:0,execution_id:'synthetic-broker-execution',input:[{json:{...base,source:(/Ready|refinement Ideas/.test(node.name))?'Refining':'Ideas'}}],runData,source:null,label:'parameter-only'};
 });
}
module.exports={fixtures};
