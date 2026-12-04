// Local pure protocol fixtures: no credentials, network, imports or live writes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const refined=fs.readFileSync('factory/scripts/refinement-runtime.cjs','utf8');
const shared=refined.split('function analyze(')[0]+refined.slice(refined.indexOf('function pages('),refined.indexOf('module.exports ='));
const context={module:{exports:{}}};vm.createContext(context);
vm.runInContext(shared+fs.readFileSync('factory/scripts/reservation-runtime.cjs','utf8').split('module.exports =')[0]+fs.readFileSync('factory/scripts/attempt-protocol.cjs','utf8').split('module.exports =')[0]+fs.readFileSync('factory/scripts/collection-runtime.cjs','utf8').split('module.exports =')[0]+`\nmodule.exports={initialPayload,attemptUUID,attemptBody,attemptMetadata,collectionPlan,sortedJSON,pages,sha256};`,context);
const f=context.module.exports;
const hash=s=>createHash('sha256').update(s).digest('hex');
const owner=202449424,repo='MBroholm/software-factory';
const issue={number:23,title:'Fixture',body:'Approved source',state:'open',user:{id:owner},labels:[{name:'Approved'}]};
const source=JSON.stringify({title:issue.title,body:issue.body,owner_comments:[]}),spec='## Goal\nChange fixture.\n## Acceptance\nRun actual checks.\n';
const meta={issue_number:23,source_digest:hash(source),captured_comment_ids:[],last_included_owner_comment_id:0,prompt_version:'v3',template_version:'v1',source_key:`23:${hash(source)}:0:v3`,content_sha256:hash(spec)};
const comment={id:12,body:`<!-- factory:refinement:v1 ${JSON.stringify(meta)} -->\n${spec}`,user:{id:owner},created_at:'2026-11-27T09:00:00Z',updated_at:'2026-11-27T09:00:00Z',html_url:`https://github.com/${repo}/issues/23#issuecomment-12`};
const events=[{id:42,event:'labeled',label:{name:'Approved'},actor:{id:owner},created_at:'2026-11-27T10:00:00Z'}];
const input=f.initialPayload(issue,[comment],events,'a'.repeat(40),'fixture');
module.exports={issue,comment,events,input};
