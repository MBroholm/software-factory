'use strict';
// Durable executor/API contracts with a fake Engine. No Docker or task code.
const {spawnSync}=require('node:child_process');
const assert=require('node:assert/strict'),path=require('node:path');
const args=process.argv.slice(2);
if(args.length && (args.length!==2 || args[0]!=='--python'))throw Error('Usage: check-executor.cjs [--python /path/to/python]');
const python=args[1]||process.env.FACTORY_TEST_PYTHON||'python3';
for(const argv of [
 ['-m','unittest','discover','-s','factory/executor/tests','-v'],
 ['-m','unittest','discover','-s','factory/runner/tests','-p','test_docker_execution.py','-v'],
]){
 const result=spawnSync(python,argv,{cwd:path.resolve(__dirname,'../../..'),encoding:'utf8',timeout:60000,maxBuffer:1024*1024});
 if(result.error)throw result.error;
 process.stdout.write(result.stdout||'');process.stderr.write(result.stderr||'');
 assert.equal(result.status,0,'Executor fake-Engine contract check failed');
}
console.log('Durable executor/API contracts passed. Real Engine profiles, supervisor, quotas and isolation acceptance remain pending.');
