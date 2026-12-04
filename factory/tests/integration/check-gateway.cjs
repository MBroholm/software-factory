'use strict';
// Gateway/capability contracts with synthetic auth and upstream, no inference.
const {spawnSync}=require('node:child_process');
const path=require('node:path'),assert=require('node:assert/strict');
const args=process.argv.slice(2);
if(args.length && (args.length!==2 || args[0]!=='--python'))throw Error('Usage: check-gateway.cjs [--python /path/to/python]');
const python=args[1]||process.env.FACTORY_TEST_PYTHON||'python3';
const result=spawnSync(python,['-m','unittest','discover','-s','factory/gateway/tests','-v'],
 {cwd:path.resolve(__dirname,'../../..'),encoding:'utf8',timeout:60000,maxBuffer:1024*1024});
if(result.error)throw result.error;
process.stdout.write(result.stdout||'');process.stderr.write(result.stderr||'');
assert.equal(result.status,0,'Gateway capability/transport contracts failed');
console.log('Gateway contracts passed with synthetic authentication/upstream. Network isolation and executor lifecycle integration remain pending.');
