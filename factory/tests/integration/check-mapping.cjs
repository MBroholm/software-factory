'use strict';
const fs=require('fs'),assert=require('assert/strict');
const {mapWorkflow}=require('../../scripts/map-workflows.cjs'),{mapIsolatedWorkflow}=require('../test-artifacts.cjs');
let checks=0;const test=(name,fn)=>{fn();checks++;console.log('PASS '+name);};
const operational={FACTORY_CONTROL_TABLE_ID:'ops_table',FACTORY_RUNNER_CREDENTIAL_ID:'ops_runner',FACTORY_GEMINI_CREDENTIAL_ID:'ops_gemini',FACTORY_RUNNER_URL:'http://runner:8787',FACTORY_POLICY_HASH:'a'.repeat(64),N8N_API_KEY:'NEVER_EMBED_THIS_SECRET'};
const isolated={FACTORY_TEST_INSTANCE:'factory-test',N8N_BASE_URL:'http://127.0.0.1:5680',FACTORY_CONTROL_TABLE_ID:'test_table',FACTORY_OPERATIONAL_CONTROL_TABLE_ID:'ops_table',FACTORY_OPERATIONAL_CREDENTIAL_IDS:'ops_runner,ops_gemini',FACTORY_RUNNER_CREDENTIAL_ID:'test_runner',FACTORY_GEMINI_CREDENTIAL_ID:'test_gemini',FACTORY_TEST_RUNNER_URL:'http://runner:8787',FACTORY_TEST_MODEL_URL:'http://127.0.0.1:8791',FACTORY_TEST_REPOSITORY:'test/fixture',FACTORY_TEST_OWNER_ID:'7',FACTORY_POLICY_HASH:'b'.repeat(64),N8N_API_KEY:'NEVER_EMBED_THIS_SECRET'};
for(const kind of ['refine','reserve','collect','track']){
 const source=JSON.parse(fs.readFileSync('factory/workflows/'+kind+'.json')),original=JSON.stringify(source);
 test(kind+' factory role/origin mapping changes only declared parameters',()=>{
  const changes=[],mapped=mapWorkflow(source,operational,changes);assert.equal(mapped.active,false);assert.deepEqual(mapped.connections,source.connections);assert.deepEqual(mapped.settings,source.settings);
  for(const node of mapped.nodes){
   const expected=structuredClone(source.nodes.find(n=>n.name===node.name));
   if(expected.type.endsWith('.dataTable'))expected.parameters.dataTableId={__rl:true,mode:'id',value:'ops_table'};
   for(const c of Object.values(expected.credentials??{})){assert(!c.id.includes('GITHUB'));if(c.id.includes('RUNNER')){c.id='ops_runner';expected.parameters.url=expected.parameters.url.replaceAll('http://RUNNER_PRIVATE_HOST:8787',operational.FACTORY_RUNNER_URL);}else c.id='ops_gemini';}
   if(expected.parameters.jsCode)expected.parameters.jsCode=expected.parameters.jsCode.replaceAll('OWNER_CONFIGURE_POLICY_HASH',operational.FACTORY_POLICY_HASH);
   assert.deepEqual(node,expected);
  }
  assert.equal(JSON.stringify(source),original);assert(!JSON.stringify(mapped).includes('NEVER_EMBED_THIS_SECRET'));assert(!JSON.stringify(mapped).includes('OWNER_SELECT_'));
 });
 test(kind+' isolated target requires separate table, roles and repository',()=>{
  const mapped=mapIsolatedWorkflow(source,isolated);assert.equal(mapped.active,false);assert.deepEqual(mapped.connections,source.connections);
  assert(!JSON.stringify(mapped).includes('MBroholm/software-factory'));assert(!JSON.stringify(mapped).includes('OWNER_CONFIGURE_POLICY_HASH'));
  assert(!JSON.stringify(mapped).includes('NEVER_EMBED_THIS_SECRET'));assert.equal(JSON.stringify(source),original);
  for(const bad of [{FACTORY_TEST_INSTANCE:'factory-guard-test'},{N8N_BASE_URL:'http://127.0.0.1:5678'},{FACTORY_CONTROL_TABLE_ID:'ops_table'},{FACTORY_RUNNER_CREDENTIAL_ID:'ops_runner'},{FACTORY_RUNNER_CREDENTIAL_ID:'test_gemini'},{FACTORY_GITHUB_CREDENTIAL_ID:'github_credential'},{FACTORY_TEST_REPOSITORY:'MBroholm/software-factory'},{FACTORY_TEST_OWNER_ID:'0'},{FACTORY_POLICY_HASH:'unknown'},{FACTORY_TEST_RUNNER_URL:'http://public.example:8787'}])assert.throws(()=>mapIsolatedWorkflow(source,{...isolated,...bad}));
 });
 test(kind+' factory mapping rejects role confusion and public destinations',()=>{
  for(const bad of [{FACTORY_GITHUB_CREDENTIAL_ID:'github_credential'},{FACTORY_RUNNER_CREDENTIAL_ID:'ops_gemini'},...['http://8.8.8.8:8787','http://u:p@runner:8787','http://runner:8787/path','http://executor:8788','http://127.0.0.1:8787'].map(FACTORY_RUNNER_URL=>({FACTORY_RUNNER_URL}))])assert.throws(()=>mapWorkflow(source,{...operational,...bad}));
  if(kind==='reserve')for(const FACTORY_POLICY_HASH of ['','invalid',"bad'quote"])assert.throws(()=>mapWorkflow(source,{...operational,FACTORY_POLICY_HASH}));
 });
}
console.log(checks+' factory mapping groups passed (offline).');
module.exports={operational,isolated};
