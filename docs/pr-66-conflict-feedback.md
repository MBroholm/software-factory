# PR #66 conflict — completed owner QA revision

**Completed 2026-12-17:** the owner posted this feedback on issue #53 and granted
fresh QA approval. The new head 9f1df06 passed all 619 independent checks; PR #66
was owner-merged as d12666f and issue #53 reached Done. See
`evidence/issue-53-endgame-completion-20261217.json`. The remaining text is the
prepared feedback and procedure retained for provenance, not a pending action.

Only `factory/tests/check-refinement.cjs` conflicts. Main's d1ae9dc and PR head
0e949987 implement the same memory correction with different names/layout.
The local resolution uses main's complete version of that file and preserves
all product work. Its file contents match the already-passing #53 diagnostic
copy (619 passing checks across 16 groups). This is supporting diagnostic evidence,
not an official verification receipt for a new PR head.

## Owner steps

1. Post the feedback below as a new comment on **issue #53**, while Your QA.
   The factory reads issue comments for QA feedback, not PR review comments.
2. Move Your QA to Approved. This grants an unchanged-scope QA revision on the
   same branch/PR, preserving the existing product work.
3. Wait for fresh independent verification and return to Your QA. Confirm the
   conflict is gone, inspect the current diff/Flagged warning, then decide merge.

At preparation time the feedback had not been posted; the owner subsequently
posted it as comment 7800318080 and completed the QA-return flow. No task approval, remote branch
update or merge was performed by this review. A direct unverified head change
would need verification before the exact-candidate publication/merge handoff.

## Comment to copy

Resolve the merge conflict in PR #66 by making factory/tests/check-refinement.cjs exactly match main's harness version from d1ae9dc. This is the same approved memory repair, with main's variable names/layout. Keep all retained endgame/product changes, all behavioral checks, and all memory limits unchanged.

Apply the following patch to the currently verified PR head 0e949987b375af5a7d700cc0acccf8ff12ea1c49. Then let the normal independent verifier check and publish the new candidate on the same branch/PR. Do not remove tests or change limits.

```diff
diff --git a/factory/tests/check-refinement.cjs b/factory/tests/check-refinement.cjs
index e68774c..d242847 100644
--- a/factory/tests/check-refinement.cjs
+++ b/factory/tests/check-refinement.cjs
@@ -17,14 +17,16 @@ const final = {goal:'Document setup.',rationale:'Reason not supplied.',constrain
 const model = () => ({candidates:[{finishReason:'STOP',content:{role:'model',parts:[{text:JSON.stringify(final)}]}}],usageMetadata:{promptTokenCount:1000,candidatesTokenCount:100,totalTokenCount:1100},modelVersion:'fixture-model'});
 const template = fs.readFileSync('factory/templates/task.md','utf8');
 let count=0;
-// Native contexts retain cloned run history; ordinary behavioral checks do not need it.
-const collectNativeFixtures=process.argv.includes('--native-fixtures');
+// Full native parameter snapshots are an explicit diagnostic export, not part
+// of ordinary verifier runs. Retaining them exhausts the verifier's Node heap.
+const prepareNativeFixtures=process.argv.includes('--native-fixtures');
 const nativeFixtures=[];
 function test(name,fn) { fn(); count++; console.log(`PASS ${name}`); }
 function run({issues=[issue()],comments={},events={},row=idle(),fault,from='Manual isolated test',response=model(),generationResponses,countResponse={totalTokens:1000},nativeLabel,execution='test'}={}) {
   const outputs=new Map(), trace=[], calls=[], waits=[];
   let queue=[], current=null, name=from, input=[{json:{}}], error=null, previous=null;
   const nativeRunData={};
+  const captureNative=prepareNativeFixtures && Boolean(nativeLabel);
   const environment = json => ({$json:json,$execution:{id:execution},$input:{all:()=>input,first:()=>input[0]},
     $:ref=>({first:()=>outputs.get(ref)?.[0],all:()=>outputs.get(ref) ?? []})});
   const evaluate = (s,json) => typeof s==='string' && s.startsWith('={{') ? vm.runInNewContext(`(${s.slice(3,-2).trim()})`,environment(json)) : s;
@@ -33,7 +35,7 @@ function run({issues=[issue()],comments={},events={},row=idle(),fault,from='Manu
       assert(step<500,'unexpected graph cycle'); trace.push(name);
       const n=nodes.get(name), p=n.parameters;
       let result=input, branch=0;
-      if(collectNativeFixtures && nativeLabel) {
+      if(captureNative) {
         const collect=(value,path=[])=>{
           // Pagination expressions use the HTTP node's special response context, tested separately.
           if(path.includes('pagination')) return;
@@ -95,13 +97,14 @@ function run({issues=[issue()],comments={},events={},row=idle(),fault,from='Manu
       }
       if(fault?.at===name && fault.result) result=fault.result(result);
       outputs.set(name,result);
-      if(collectNativeFixtures && nativeLabel) {
+      if(captureNative){
         const main=Array.from({length:branch+1},()=>[]);main[branch]=clone(result);
         nativeRunData[name]??=[];
         nativeRunData[name].push({data:{main},executionStatus:'success',startTime:0,executionTime:0,source:[]});
+        previous={name,branch,runIndex:nativeRunData[name].length-1};
       }
       const next=graph.connections[name]?.main?.[branch]??[];
-      assert(next.length<=1,'unreviewed fanout');previous={name,branch,runIndex:(nativeRunData[name]?.length??0)-1};name=next[0]?.node;input=result;
+      assert(next.length<=1,'unreviewed fanout');name=next[0]?.node;input=result;
     }
   } catch(e) {error=e;}
   return {row,error,issues,comments,events,trace,calls,waits,outputs};
@@ -395,7 +398,7 @@ test('competing hold after discovery is not overwritten or released',()=>{
 });
 
 console.log(`${count} local refinement scenario groups passed; native/live T012/T014 checks UNRUN.`);
-if(collectNativeFixtures) {
+if(prepareNativeFixtures) {
   // Synthetic successful/no-work/held contexts for every parameter, never live issue/model data.
   good(run({nativeLabel:'initial-refinement'}));
   good(run({generationResponses:[unavailable(),unavailable(),accepted()],nativeLabel:'retry-twice'}));
```
