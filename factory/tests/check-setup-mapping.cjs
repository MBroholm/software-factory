// Exercise the real CLI in a disposable repository, never operational artifacts.
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const assert=require('node:assert/strict'),{spawnSync}=require('node:child_process');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'factory-setup-mapping-'));
try{
 const scripts=path.join(root,'factory/scripts'),workflows=path.join(root,'factory/workflows');
 fs.mkdirSync(scripts,{recursive:true});fs.mkdirSync(workflows,{recursive:true});
 fs.copyFileSync('factory/scripts/map-workflows.cjs',path.join(scripts,'map-workflows.cjs'));
 for(const name of ['refine','reserve','track','collect'])fs.copyFileSync(`factory/workflows/${name}.json`,path.join(workflows,`${name}.json`));
 const env=path.join(root,'.env'),output=path.join(root,'factory/local/mapped/operational');
 const config={
  FACTORY_CONTROL_TABLE_ID:'setup_table',FACTORY_RUNNER_CREDENTIAL_ID:'setup_runner',FACTORY_GEMINI_CREDENTIAL_ID:'setup_gemini',
  FACTORY_POLICY_HASH:'a'.repeat(64),N8N_ENCRYPTION_KEY:'DO_NOT_EMBED_PRIVATE_COMPOSE_SETTINGS'};
 const save=values=>fs.writeFileSync(env,Object.entries(values).map(([k,v])=>`${k}=${v}`).join('\n'),{mode:0o600});
 const run=(...args)=>spawnSync(process.execPath,[path.join(scripts,'map-workflows.cjs'),'--env',env,...args],{cwd:root,encoding:'utf8'});
 save({});
 let result=run();assert.notEqual(result.status,0);
 for(const key of ['FACTORY_CONTROL_TABLE_ID','FACTORY_RUNNER_CREDENTIAL_ID','FACTORY_GEMINI_CREDENTIAL_ID','FACTORY_POLICY_HASH'])assert(result.stderr.includes(key),`${key}: ${result.stderr}`);
 assert(!fs.existsSync(output),'Missing mappings must not create output');
 save(config);result=run();assert.equal(result.status,0,result.stderr);
 assert.equal(fs.readdirSync(output).length,5);
 for(const name of ['refine','reserve','track','collect']){
  const file=path.join(output,`${name}.json`),raw=fs.readFileSync(file,'utf8'),workflow=JSON.parse(raw);
  assert.equal(workflow.active,false);assert(!workflow.id);assert(!workflow.versionId);
  assert(!raw.includes(config.N8N_ENCRYPTION_KEY));assert(!raw.includes('OWNER_SELECT_'));
  assert.equal(fs.statSync(file).mode&0o777,0o600);
 }
 assert.equal(fs.statSync(output).mode&0o777,0o700);
 assert(!fs.readFileSync(path.join(output,'manifest.json'),'utf8').includes(config.N8N_ENCRYPTION_KEY));
 assert.equal(run('--check').status,0);
 const previous=fs.readFileSync(path.join(output,'manifest.json'),'utf8');
 save({...config,FACTORY_GEMINI_CREDENTIAL_ID:config.FACTORY_RUNNER_CREDENTIAL_ID});
 assert.notEqual(run().status,0);
 assert.equal(fs.readFileSync(path.join(output,'manifest.json'),'utf8'),previous,'Invalid mappings must retain previous artifacts');
 save(config);fs.appendFileSync(path.join(output,'collect.json'),' ');
 assert.notEqual(run('--check').status,0,'Readback must detect changed artifacts');
 console.log('Setup mapper CLI: missing references, four inactive outputs, private settings, permissions, role rejection and stale checks passed.');
}finally{fs.rmSync(root,{recursive:true,force:true});}
