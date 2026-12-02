'use strict';
// Local independent US1 checkpoint: disposable Git/SQLite and fake transports.
// Does not authorize Docker isolation or operational workflow adoption.
const path=require('node:path'),assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'../../..');
const args=process.argv.slice(2);
if(args.length && (args.length!==2 || args[0]!=='--python'))throw Error('Usage: check-verification.cjs [--python /path/to/python]');
const python=args[1]||process.env.FACTORY_TEST_PYTHON||'python3';
function run(command,argv){
 const result=spawnSync(command,argv,{cwd:root,env:{...process.env,FACTORY_TEST_PYTHON:python},encoding:'utf8',timeout:60000,maxBuffer:2*1024*1024});
 if(result.error)throw result.error;
 process.stdout.write(result.stdout||'');process.stderr.write(result.stderr||'');
 assert.equal(result.status,0,'Verification checkpoint failed: '+command+' '+argv.join(' '));
}
for(const file of ['test_verification.py','test_advanced_worker.py','test_advanced_contracts.py']){
 run(python,['-m','unittest','discover','-s','factory/runner/tests','-p',file,'-v']);
}
run(process.execPath,['factory/tests/advanced/check-publication.cjs']);
run(process.execPath,['factory/tests/check-runner-review.cjs']);
run(process.execPath,['factory/tests/check-questions.cjs']);
run(process.execPath,['factory/tests/advanced/check-collector-journey.cjs']);
console.log('US1 fake-transport verification/publication checkpoint passed. Real isolation and operational adoption remain pending.');
