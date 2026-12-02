// Package inactive fixture workflows offline. This command never contacts n8n.
const args=process.argv.slice(2);
const usage='Usage: node factory/tests/prepare-test-artifacts.cjs --isolated --env PATH [--check]';
let isolated=false,check=false,envFile;
for(let i=0;i<args.length;i++){
 if(args[i]==='--isolated')isolated=true;
 else if(args[i]==='--check')check=true;
 else if(args[i]==='--env'&&args[i+1]&&!args[i+1].startsWith('--'))envFile=args[++i];
 else throw Error(usage);
}
if(!isolated||!envFile)throw Error(usage);
const fs=require('node:fs'),{parseEnv}=require('node:util'),{createHash}=require('node:crypto');
const config=parseEnv(fs.readFileSync(envFile,'utf8')),files={};
const hash=s=>createHash('sha256').update(s).digest('hex');
const manifest={target:'test',mode:config.FACTORY_MODE??'legacy',active:false,live_isolation_verified:false,workflows:{}};
for(const name of ['refine','reserve','track','collect']){
 const source=fs.readFileSync(`factory/workflows/${name}.json`,'utf8'),graph=JSON.parse(source);
 const mapped=require('./test-artifacts.cjs').mapIsolatedWorkflow(graph,config),content=JSON.stringify(mapped,null,2)+'\n';
 files[name+'.json']=content;
 manifest.workflows[name]={source_sha256:hash(source),mapped_sha256:hash(content),deltas:graph.nodes.flatMap((n,i)=>JSON.stringify(n)===JSON.stringify(mapped.nodes[i])?[]:[{node:n.name,before:n,after:mapped.nodes[i]}])};
}
files['manifest.json']=JSON.stringify(manifest,null,2)+'\n';
const out=config.FACTORY_MODE==='advanced'?'factory/local/mapped/advanced/test':'factory/local/mapped/test';
if(!check)fs.mkdirSync(out,{recursive:true,mode:0o700});
for(const [name,content]of Object.entries(files)){
 if(check){
  if(!fs.existsSync(out+'/'+name)||fs.readFileSync(out+'/'+name,'utf8')!==content)throw Error('Missing or stale isolated test copy '+name);
 } else {
  fs.writeFileSync(out+'/'+name,content,{mode:0o600});
  fs.chmodSync(out+'/'+name,0o600);
 }
}
console.log((check?'Verified':'Generated')+' four inactive isolated copies in '+out+'/ (offline).');
