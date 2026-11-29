// Local pure protocol fixtures: no credentials, network, imports or live writes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const refined=fs.readFileSync('factory/scripts/refinement-runtime.cjs','utf8');
const shared=refined.split('function analyze(')[0]+refined.slice(refined.indexOf('function pages('),refined.indexOf('module.exports ='));
const context={module:{exports:{}}};vm.createContext(context);
vm.runInContext(shared+fs.readFileSync('factory/scripts/reservation-runtime.cjs','utf8').split('module.exports =')[0]+fs.readFileSync('factory/scripts/basic-b-protocol.cjs','utf8').split('module.exports =')[0]+fs.readFileSync('factory/scripts/collection-runtime.cjs','utf8').split('module.exports =')[0]+`\nmodule.exports={initialPayload,attemptUUID,attemptBody,attemptMetadata,collectionPlan,validateV2Association,sortedJSON,pages,sha256};`,context);
const f=context.module.exports;
const hash=s=>createHash('sha256').update(s).digest('hex');
const owner=202449424,repo='MBroholm/software-factory';
const issue={number:23,title:'Fixture',body:'Approved source',state:'open',user:{id:owner},labels:[{name:'Approved'}]};
const source=JSON.stringify({title:issue.title,body:issue.body,owner_comments:[]}),spec='## Goal\nChange fixture.\n## Acceptance\nRun actual checks.\n';
const meta={issue_number:23,source_digest:hash(source),captured_comment_ids:[],last_included_owner_comment_id:0,prompt_version:'v3',template_version:'v1',source_key:`23:${hash(source)}:0:v3`,content_sha256:hash(spec)};
const comment={id:12,body:`<!-- factory:refinement:v1 ${JSON.stringify(meta)} -->\n${spec}`,user:{id:owner},created_at:'2026-11-27T09:00:00Z',updated_at:'2026-11-27T09:00:00Z',html_url:`https://github.com/${repo}/issues/23#issuecomment-12`};
const events=[{id:42,event:'labeled',label:{name:'Approved'},actor:{id:owner},created_at:'2026-11-27T10:00:00Z'}];
const input=f.initialPayload(issue,[comment],events,'a'.repeat(40),'fixture');
assert.equal(input.id,f.attemptUUID(input.payload));assert.equal(f.sha256(f.sortedJSON(input.payload)),hash(f.sortedJSON(input.payload)));
assert.throws(()=>f.initialPayload({...issue,user:{id:9}},[comment],events,'a'.repeat(40),'fixture'));
assert.throws(()=>f.initialPayload({...issue,body:'changed'},[comment],events,'a'.repeat(40),'fixture'));
assert.throws(()=>f.initialPayload(issue,[comment],[{...events[0],actor:{id:9}}],'a'.repeat(40),'fixture'));
assert.throws(()=>f.initialPayload(issue,[{...comment,updated_at:'2026-11-27T11:00:00Z'}],events,'a'.repeat(40),'fixture'));
assert.throws(()=>f.initialPayload(issue,[comment,comment],events,'a'.repeat(40),'fixture'));
// Pagination cannot silently accept a full final page or duplicate IDs.
assert.throws(()=>f.pages([{statusCode:200,body:Array.from({length:100},(_,id)=>({id}))}]));
const pages=f.pages([{statusCode:200,body:Array.from({length:100},(_,id)=>({id}))},{statusCode:200,body:[{id:100}]}]);assert.equal(pages.length,101);
const a={id:input.id,payload:input.payload,status:'terminal',cancellation:null,effects:[],result:{id:input.id+'-result',attempt:input.id,outcome:'done',summary:'Fixture done',checks:[],unchecked_criteria:['Real Codex not run'],pushed_sha:'b'.repeat(40),stopped_proof:{cgroup_empty:true}}};
const attempt={id:55,user:{id:owner},body:f.attemptBody(a),created_at:'2026-11-27T11:00:00Z',updated_at:'2026-11-27T11:00:00Z'};
const building={...issue,labels:[{name:'Building'}]};
const plan=f.collectionPlan(building,[comment,attempt],[],a);
assert.equal(plan.action,'create_pr');assert.match(plan.pr_body,/Refs #23/);assert.match(plan.pr_body,/agent-reported/);
const pr={number:3,body:plan.pr_body,user:{id:owner},head:{ref:'issue-23',sha:'b'.repeat(40),repo:{full_name:repo}},base:{ref:'main',repo:{full_name:repo}},state:'open',merged:false};
assert.equal(f.collectionPlan(building,[comment,attempt],[pr],a).action,'confirm_pr');
assert.throws(()=>f.collectionPlan(building,[comment,attempt],[{...pr,head:{...pr.head,sha:'c'.repeat(40)}}],a));
assert.throws(()=>f.collectionPlan(building,[comment,attempt],[pr,{...pr,number:4}],a));
assert.throws(()=>f.collectionPlan(building,[comment,{...attempt,updated_at:'changed'}],[],a));
const pending={...a,effects:[{kind:'pr',status:'pending',content:{body:plan.pr_body}}]};
assert.throws(()=>f.collectionPlan(building,[comment,attempt],[],pending));
const worktree='/fixture/private/tasks/23';
const pathResult={...a,result:{...a.result,
 manifest:{artifacts:['/fixture/private/snapshots/'+a.id]},
 summary:'The change is unstaged in the worktree. Documented clickable service links in '+worktree+'/README.md.',
 checks:[{command:'python '+worktree+'/tests/check.py',outcome:'passed',
  tested_revision:'pre-commit worktree',environment:'isolated Linux',
  details:'Checked the unstaged change in [fixture]('+worktree+'/src/fixture.py)'}]}};
const formatted=f.collectionPlan(building,[comment,attempt],[],pathResult);
assert(!formatted.pr_body.includes(worktree));
assert.match(formatted.pr_body,/Runner verified branch `issue-23` at pushed SHA `b{40}`/);
assert.match(formatted.pr_body,/Documented clickable service links in README\.md/);
assert(!formatted.pr_body.includes('The change is unstaged'));
assert.match(formatted.pr_body,/Checks[\s\S]+Checked the unstaged change/);
assert.match(formatted.pr_body,/\[fixture\]\(src\/fixture\.py\)/);
assert.match(formatted.pr_body,/isolated Linux/);
assert.match(formatted.pr_body,/pre-commit worktree/);
const oldContent={...formatted.pr_content,body:formatted.pr_body.replace(/\n## Change summary\n[\s\S]*?(?=\n## Approved criteria)/,'')};
const journaled={...pathResult,effects:[{kind:'pr',status:'pending',content:oldContent}]};
const oldPR={...pr,body:oldContent.body};
assert.equal(f.collectionPlan(building,[comment,attempt],[oldPR],journaled).pr_body,oldContent.body);
assert.throws(()=>f.collectionPlan(building,[comment,attempt],[{...oldPR,body:formatted.pr_body}],journaled));
assert.throws(()=>f.collectionPlan(building,[comment,attempt],[],journaled));
assert.equal(f.collectionPlan({...building,state:'closed'},[comment,attempt],[],a).action,'cancel');
assert.throws(()=>f.collectionPlan({...building,labels:[{name:'Approved'}]},[comment,attempt],[],a));
console.log('Basic B protocol fixtures passed: approval, pagination, marker identity, exact PR, duplicate/lost collection and closure.');
module.exports={input,issue,comment,events};
