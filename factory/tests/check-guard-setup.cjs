// Actual guard code must reject UI nulls and replace pristine setup placeholders.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const workflow=JSON.parse(fs.readFileSync('factory/scripts/guard-template.json','utf8'));
const code=name=>workflow.nodes.find(n=>n.name===name).parameters.jsCode;
const execute=(name,row)=>vm.runInNewContext('(function(){'+code(name)+'})()',{$input:{all:()=>[{json:row}],first:()=>({json:row})},$execution:{id:'fixture-execution'}})[0].json;
const row={id:1,key:'global',busy:false,execution_id:null,issue_number:null,started_at:null};
assert.throws(()=>execute('Validate entry',row),/Invalid control row/);
const initialized={...row,execution_id:'setup',started_at:'setup'};
assert.equal(execute('Validate entry',initialized).guard_action,'acquire');
const acquired=execute('Prepare acquisition',initialized);
assert.equal(acquired.execution_id,'fixture-execution');assert.equal(acquired.busy,true);
assert.ok(Number.isFinite(Date.parse(acquired.started_at)));assert.notEqual(acquired.started_at,'setup');
for(const key of ['execution_id','started_at'])assert.throws(()=>execute('Validate entry',{...initialized,[key]:null}),/Invalid control row/);
console.log('Initial UI nulls rejected; setup strings accepted and replaced before acquisition.');
