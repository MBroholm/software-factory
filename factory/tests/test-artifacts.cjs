// Offline test packaging inputs. Configuration selects a table; it does not verify isolation.
const fs=require('node:fs'),path=require('node:path'),{parseEnv}=require('node:util');
const root=path.resolve(__dirname,'../..');
function mapping(story,args=process.argv.slice(2)) {
 const index=args.indexOf('--env');
 const mapped=args.includes('--mapped')||index>=0;
 const placeholder=`OWNER_SELECT_ISOLATED_${story}_CONTROL_TABLE`;
 if(!mapped)return {mapped:false,control:{__rl:true,mode:'id',value:placeholder}};
 const file=index>=0?args[index+1]:'factory/local/test.env';
 if(!file||file.startsWith('--'))throw Error('--env requires a test configuration path');
 let config;
 try{config=parseEnv(fs.readFileSync(path.resolve(root,file),'utf8'));}
 catch(error){throw Error(`Cannot read test configuration ${file}. Copy factory/config/test.env.example and fill the isolated test table ID. ${error.code??error.message}`);}
 if(config.FACTORY_TARGET!=='test')throw Error('Test artifacts require FACTORY_TARGET=test');
 const id=config.FACTORY_CONTROL_TABLE_ID;
 if(!id||! /^[A-Za-z0-9_-]+$/.test(id)||/OWNER_SELECT|PLACEHOLDER|REPLACE|YOUR_/i.test(id))throw Error('Fill FACTORY_CONTROL_TABLE_ID with the isolated test table ID; placeholders are not accepted');
 return {mapped:true,control:{__rl:true,mode:'id',value:id}};
}
function readGenerated(file,command){
 try{return fs.readFileSync(path.resolve(root,file),'utf8');}
 catch(error){if(error.code==='ENOENT')throw Error(`Missing generated test artifact ${file}. Run from the repository root: ${command}`);throw error;}
}
module.exports={mapping,readGenerated};

// Offline fixture mapping only: live identity/storage/credential scope still need readback.
function mapIsolatedWorkflow(source,config){
 const advanced=source.meta?.advanced?.protocol_version===2;
 if(advanced?config.FACTORY_MODE!=='advanced':config.FACTORY_MODE&&config.FACTORY_MODE!=='legacy')throw Error('Explicit matching fixture mode required');
 if(advanced&&config.FACTORY_GITHUB_CREDENTIAL_ID?.trim())throw Error('Advanced fixture must not map GitHub credentials');
 const need=key=>{const v=config[key]?.trim();if(!v||/OWNER_SELECT|PLACEHOLDER|REPLACE|YOUR_/i.test(v))throw Error('Missing test mapping '+key);return v;};
 if(need('FACTORY_TARGET')!=='test'||need('FACTORY_TEST_INSTANCE')!==(advanced?'factory-advanced-test':'factory-guard-test')||!(advanced?/^http:\/\/(127\.0\.0\.1|localhost):5680\/?$/:/^http:\/\/(127\.0\.0\.1|localhost):5679\/?$/).test(need('N8N_BASE_URL')))throw Error('Unknown isolated n8n target');
 const id=key=>{const v=need(key);if(!/^[A-Za-z0-9_-]+$/.test(v))throw Error('Invalid ID '+key);return v;};
 const table=id('FACTORY_CONTROL_TABLE_ID');if(table===id('FACTORY_OPERATIONAL_CONTROL_TABLE_ID'))throw Error('Operational control table rejected');
 const operational=need('FACTORY_OPERATIONAL_CREDENTIAL_IDS').split(',');
 const roles={};for(const role of (advanced?['GEMINI','RUNNER']:['GITHUB','GEMINI','RUNNER'])){roles[role]=id(`FACTORY_${role}_CREDENTIAL_ID`);if(operational.includes(roles[role]))throw Error('Operational credential rejected');}
 if(new Set(Object.values(roles)).size!==(advanced?2:3))throw Error('Separate role credentials required');
 const urls={};for(const role of (advanced?['RUNNER','MODEL']:['RUNNER','GITHUB','MODEL'])){
  const value=need(`FACTORY_TEST_${role}_URL`),u=new URL(value);
  if(u.protocol!=='http:'||!(['127.0.0.1','localhost'].includes(u.hostname)||advanced&&role==='RUNNER'&&u.hostname==='runner'&&u.port==='8787')||!u.port||['5678','5679','5680'].includes(u.port)||(!advanced&&u.port==='8787')||u.pathname!=='/'||u.search||u.hash||u.username||u.password)throw Error('Unknown fixture destination '+role);
  urls[role]=u.origin;
 }
 if(new Set(Object.values(urls)).size!==(advanced?2:3))throw Error('Separate fixture destinations required');
 const w=structuredClone(source);if(w.id||w.versionId||w.active)throw Error('Expected inactive portable source');w.active=false;w.pinData={};
 for(const n of w.nodes){
  if(n.type.endsWith('.dataTable')){if(n.parameters.dataTableId?.value!=='OWNER_SELECT_ISOLATED_CONTROL_TABLE')throw Error('Unknown table reference');n.parameters.dataTableId={__rl:true,mode:'id',value:table};}
  for(const [type,c]of Object.entries(n.credentials??{})){
   const role=/^OWNER_SELECT_(GITHUB|GEMINI|RUNNER)_(?:HEADER|BEARER)_CREDENTIAL$/.exec(c.id)?.[1];
   if(type!=='httpHeaderAuth'||!role||advanced&&role==='GITHUB')throw Error('Unknown credential reference');c.id=roles[role];c.name='Isolated '+role;
  }
  if(advanced){
   const repo=need('FACTORY_TEST_REPOSITORY'),owner=Number(need('FACTORY_TEST_OWNER_ID')),policy=need('FACTORY_POLICY_HASH');
   if(!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo)||repo==='MBroholm/software-factory'||!Number.isSafeInteger(owner)||owner<=0||! /^[a-f0-9]{64}$/.test(policy))throw Error('Explicit isolated repository/owner/policy required');
   const mapped=value=>typeof value==='string'?value.replaceAll('MBroholm/software-factory',repo).replaceAll('const OWNER_ID = 202449424;',`const OWNER_ID = ${owner};`).replaceAll('OWNER_CONFIGURE_POLICY_HASH',policy):Array.isArray(value)?value.map(mapped):value&&typeof value==='object'?Object.fromEntries(Object.entries(value).map(([k,v])=>[k,mapped(v)])):value;
   n.parameters=mapped(n.parameters);
  }
  if(n.type.endsWith('.httpRequest')){
   const original=n.parameters.url;
   let url=original.replaceAll('http://RUNNER_PRIVATE_HOST:8787',urls.RUNNER).replaceAll('https://api.github.com',urls.GITHUB??'https://api.github.com').replaceAll('https://generativelanguage.googleapis.com',urls.MODEL);
   if(url===original)throw Error('Unknown HTTP destination '+n.name);
   n.parameters.url=url;
  }
 }
 return w;
}
module.exports.mapIsolatedWorkflow=mapIsolatedWorkflow;
