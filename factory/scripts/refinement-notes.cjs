// Documentation and canvas layout only. Packaged by build-refine.cjs; no runtime I/O.
// Each entry: node name, owner-facing explanation, optional visible canvas subtitle.
module.exports = [
  {
    title: '1. Acquire the refinement guard',
    summary: 'Both triggers enter here. Read the refinement control row and claim busy before refinement writes or model requests. Reserve, Collect and Track use runner coordination and do not read this row. An existing hold exits unchanged. An invalid row or uncertain acquisition stops processing. The final release is in stage 8.',
    color: 4,
    nodes: [
      ['Manual isolated test', 'Starts a whole-workflow test manually. Use only while all factory schedules are paused and executions have drained; manual runs are outside production serialization.'],
      ['Poll inactive', 'Scheduled entry, every 60 seconds after owner activation. The exported workflow is inactive, so importing it does not start polling.'],
      ['Read control', 'Reads up to two rows from the mapped control table. The next node requires exactly one valid global row; reading two exposes accidental duplicates.'],
      ['Validate entry', 'Checks the control row structure and chooses held or acquire. Missing, duplicate or malformed rows stop the workflow before remote work.'],
      ['Already held', 'True: preserve the existing hold and exit. False: attempt acquisition.', true],
      ['Report existing hold', 'Reports skipped_held with the holding execution, selected issue and private execution lookup. Does not update the row, call GitHub/Gemini or release another execution\'s hold.'],
      ['Prepare acquisition', 'Builds this execution\'s guard context: execution ID, start time and no selected issue yet. No table or remote write occurs here.'],
      ['Acquire control', 'Updates the idle global row to busy=true with this execution\'s context. An unsuccessful or uncertain update must not authorize remote work.'],
      ['Check acquire receipt', 'Checks that the update returned exactly the expected busy row and execution context. Stops if acquisition was not acknowledged.'],
      ['Read acquired control', 'Reads the control table again after acquisition. This independently checks persisted state rather than trusting only the update response.'],
      ['Verify acquisition', 'Requires the persisted singleton row to match this execution\'s acquisition. Only a confirmed hold reaches candidate inspection; failure leaves recovery to the owner.'],
    ],
  },
  {
    title: '2. Find a task and a new revision',
    summary: 'Read all pages, select open owner-authored Ideas/Ready tasks, and inspect one candidate at a time. Capture only relevant owner discussion. An unchanged candidate loops to the next; no eligible work takes the normal release path.',
    color: 5,
    nodes: [
      ['Use discovered candidates', 'After confirmed acquisition, restores the read-only discovery snapshot to the candidate gate; later issue/source checks still run before writes.'],
      ['Discover issues', 'Reads all pages of open repository issues. No GitHub write occurs. A pagination cap, API error or incomplete list is rejected downstream rather than treated as an empty queue.'],
      ['Discover candidates', 'Excludes PR objects, closed/non-owner issues and unlabelled ordinary issues. Orders Ideas/Ready candidates by issue number. Conflicting managed labels or stranded Refining stop for inspection.'],
      ['Have candidates', 'True: inspect candidates in sequence. False: report acknowledged no-work so the acquired guard can be released.'],
      ['Each candidate', 'Loop output: inspect one issue. Done output: release as no-work. An unchanged candidate loops back here; successful refinement exits after one task per execution.'],
      ['Read stage events', 'Builds the URL from the incoming candidate issue number, without looking back through the loop output. Reads all event pages; the latest Ideas/Ready label event identifies when the current discussion stage began.'],
      ['Read source comments', 'Reads all comment pages for the latest candidate on the loop output. Uses the default latest run; explicit negative run indices fail in the deployed VM expression evaluator. Discussion and marked output identify revisions and repeats.'],
      ['Plan revision', 'Validates prior refinement markers and captured source, then computes the canonical SHA-256/source key. Retains captured discussion and includes eligible new owner comments; excludes factory markers and intervening coding/QA discussion.'],
      ['New revision', 'True: prepare this revision. False: inspect the next candidate.', true],
      ['No work', 'Acknowledges an ordinary no-work poll and follows the guard release path.', true],
    ],
  },
  {
    title: '3. Recheck source and enter Refining',
    summary: 'Record the selected issue in the held guard, then reread GitHub before changing state. Add Refining first and remove the old state only after acknowledgement. Partial transitions stop with busy held; they are never repaired automatically.',
    color: 3,
    nodes: [
      ['Set issue context', 'Writes the selected issue number into this execution\'s busy control row for diagnosis. This is still the same shared guard, not a separate reservation or task ledger.'],
      ['Check issue context', 'Requires an acknowledged context update matching this execution, start time and selected issue. Stops before GitHub mutations if the guard context is uncertain.'],
      ['Reread source issue', 'Fetches current issue content, author, open/closed state and labels immediately before the first transition.'],
      ['Reread stage events', 'Fetches current issue events again to detect a changed source-stage label event since planning.'],
      ['Reread source comments', 'Fetches current discussion again so new comments, edits/deletions and changed refinement history can be detected before mutation.'],
      ['Validate before Refining', 'Compares current issue, discussion, stage event and refinement history with the planned snapshot. Any mismatch stops with busy held rather than processing stale input.'],
      ['Add Refining', 'GitHub write: adds Refining while preserving existing labels. The source label remains temporarily; if interrupted here, the owner must reconcile the two-state issue.'],
      ['Check added Refining', 'Requires a successful label-add response containing both the expected old state and Refining, with no other managed state. An uncertain or unexpected response stops.'],
      ['Remove Refining source', 'GitHub write: removes only the previous Ideas/Ready label after Refining was acknowledged. Unrelated labels are preserved.'],
      ['Check removed Refining', 'Requires the removal response to confirm Refining as the only managed state. Failure retains the guard for owner inspection.'],
    ],
  },
  {
    title: '4. Reuse output or ask Gemini',
    summary: 'Reuse an exact revision or count the prepared request once. Generation may retry explicit 503/UNAVAILABLE twice, after 10s/30s, under the same held guard. Recheck guard and source before every attempt. After three primary 503s, count and try Gemini 3.1 Flash-Lite once. Four confirmed 503s route through a checked failure notice and Ideas transition before normal release. Other failures stop for manual recovery. Only validated output proceeds to publication.',
    color: 6,
    nodes: [
      ['Read Refining issue', 'Fetches the issue after the label transition. The next validation requires it to remain open, owner-authored and solely Refining.'],
      ['Read Refining comments', 'Fetches discussion after entering Refining to detect changed captured source or new owner input before inference/reuse.'],
      ['Prepare Gemini', 'Revalidates source and builds the unchanged prompt v3/template v1/schema request. Enforces a separate 32 KiB transport cap without truncation; actual token counting gates inference. An exact existing revision skips both provider calls.'],
      ['Reuse marked output', 'True: verify existing output. False: count tokens before inference.', true],
      ['Gemini countTokens', 'Sends the complete prepared generateContentRequest to the same model\'s countTokens endpoint using the saved Gemini header credential. Counts input without generating a refinement. Errors/timeouts hold the guard; no retry or fallback.'],
      ['Check token budget', 'Requires a positive integer provider count. Reserves fixed schema allowance, 768 output tokens and 256 overhead within 4096 total. Oversize/invalid counts stop before inference. Passes the identical counted payload to generation and retains budget/digest evidence.'],
      ['Initialize generation attempts', 'Creates attempt 1 with empty history after counting. No persistent retry ledger or external work occurs here. The counter and original payload stay inside this execution.'],
      ['Generation state', 'Validates attempt 1–4, fixed primary/fallback models, prior explicit-503 history, permitted 0/10/30/30s delay and unchanged counted payload/budget. Both initial and post-backoff paths enter here; invalid state stops without release.'],
      ['Read generation guard', 'Rereads the singleton control table before every generation attempt, including retries. This node must map to the same control table as all other guard nodes.'],
      ['Verify generation guard', 'Requires busy and this execution\'s row/start/selected-issue context. Stops if ownership changed while waiting; never releases a changed or foreign hold.'],
      ['Read before generation', 'Fetches current issue content/status/labels before each model attempt. Together with the next comment read, detects owner changes during backoff.'],
      ['Comments before generation', 'Runs once per activation despite upstream page items, then reads all current discussion before each model attempt, so captured edits/deletions, new owner instructions and changed refinement history stop a retry.'],
      ['Prepare generation attempt', 'Requires the original source, intact revision history and an open owner-authored Refining issue. Revalidates the exact counted request before sending it; changed source during backoff stops before another model call.'],
      ['Gemini generateContent', 'One HTTP attempt on the fixed primary model for attempts 1–3, or Gemini 3.1 Flash-Lite for attempt 4. The fallback uses separately counted input and the identical prompt/schema; no arbitrary model or URL is accepted.', true],
      ['Evaluate generation attempt', 'Records status, fixed model, token budget and delay for each attempt. Explicit 503/UNAVAILABLE permits two primary retries and one fallback. Honors Retry-After within the next delay; longer/invalid values retain the hold. Four confirmed 503s produce an exhausted result; other errors hold. HTTP 200 goes to unchanged output validation.'],
      ['Retry unavailable', 'True: take the bounded backoff. False: distinguish confirmed exhaustion from successful output.', true],
      ['Retry backoff', 'Waits 10s, 30s, then 30s before fallback, within the live execution; busy stays held. No resume webhook, durable offload or automatic restart recovery. After waiting, guard/source checks run again. An interruption keeps the hold for manual recovery.'],
      ['Fallback input count', 'Attempt 4: count the fallback model input separately. Earlier attempts go straight to the counted generation state.', true],
      ['Gemini fallback countTokens', 'Counts the identical prepared payload with the fixed fallback Gemini 3.1 Flash-Lite model. A failed count retains the hold and makes no fallback generation call.'],
      ['Check fallback budget', 'Applies the same 4096-token budget and allowances to the fallback count. Invalid or oversized input holds; no truncation.'],
      ['Counted generation attempt', 'Joins primary and separately counted fallback state. The evaluator records this exact budget for the ensuing call.'],
      ['Generation exhausted', 'True only after four confirmed 503/UNAVAILABLE responses: enter checked failure completion. False: validate HTTP 200 output. Timeouts and other errors never enter completion.', true],
      ['Validate and render', 'Requires one STOP candidate, valid final JSON/schema, acceptable size, actual token counts and model version. Excludes thought content and escapes model text into fixed Markdown with workflow-generated source metadata.'],
    ],
  },
  {
    title: '5. Finish confirmed provider exhaustion',
    summary: 'Only four explicit generation 503s enter here. Recheck unchanged source and absence of new refinement, post an exact failure notice, then confirm Ideas before normal guard release. Lost responses, changed source, conflicting ownership or uncertain writes keep the hold. A later scheduled poll can retry from Ideas; no failed-execution replay or task approval.',
    color: 3,
    nodes: [
      ['Read failed refinement issue', 'Reads the issue after provider exhaustion; it must still be solely Refining.'],
      ['Read failed refinement comments', 'Reads complete discussion to prove captured source and prior output history stayed unchanged.'],
      ['Validate exhausted refinement', 'Requires four confirmed 503s, unchanged source, no reused output and identical prior refinement history. Builds the fixed notice without provider error text.'],
      ['Post refinement failure', 'GitHub write: posts the exact source-linked provider failure notice once. A lost acknowledgement holds; never replay blindly.'],
      ['Check refinement failure receipt', 'Requires HTTP 201, owner author, comment ID and exact notice body before changing state.'],
      ['Add refinement Ideas', 'GitHub write: returns the task to Ideas after the failure notice is confirmed. A later poll may retry refinement. Refining remains until acknowledged removal.'],
      ['Check added refinement Ideas', 'Requires exactly the Refining/Ideas pair; an uncertain or changed response retains the hold.'],
      ['Remove refinement Ideas source', 'GitHub write: removes only Refining after Ideas was acknowledged. Independent broker readback completes this issue lease.'],
      ['Check removed refinement Ideas', 'Requires Ideas as the sole managed state before final reads.'],
      ['Read exhausted final issue', 'Reads final Ideas state before acknowledging provider failure completion.'],
      ['Read exhausted final comments', 'Rereads discussion and the failure notice before releasing the workflow guard.'],
      ['Exhausted refinement complete', 'Confirms unchanged source/history, sole Ideas state and the exact unedited owner-authored notice ID. Acknowledges provider_unavailable for the existing ownership-checked release path; does not reset a foreign guard.'],
    ],
  },
  {
    title: '6. Publish and return to Ready',
    summary: 'Check the source after inference before posting. Verify the comment receipt or reused output, then add Ready and remove Refining. This refinement path never grants initial approval; scoped answer continuation uses the separate durable-claim stage. Source changes, uncertain writes or inconsistent evidence retain busy for manual recovery.',
    color: 7,
    nodes: [
      ['Read before comment', 'Fetches current issue status/content after inference and before publishing. Helps detect edits, closure or state changes while Gemini was working.'],
      ['Comments before post', 'Reads all discussion again before publication to detect source edits/deletions, new owner instructions or changed refinement history during inference.'],
      ['Validate before comment', 'Rechecks issue, captured source, new owner discussion and prior refinement history after Gemini finishes. A mismatch stops publication and leaves busy held for owner inspection.'],
      ['Post refinement', 'GitHub write: posts the validated, marked Markdown as a new comment; prior revisions remain intact. A lost response is uncertain even if GitHub accepted the comment: never retry blindly.'],
      ['Check comment receipt', 'Requires HTTP 201, a comment ID, the configured owner author and exact rendered body. Failure stops before Ready; the owner must inspect GitHub before deciding whether another POST is safe.'],
      ['Read before Ready', 'Fetches the current issue before the Ready transition. Both newly posted and reused-output paths converge here.'],
      ['Comments before Ready', 'Reads all discussion to verify that exactly one matching, intact refinement is current before leaving Refining.'],
      ['Validate before Ready', 'Requires unchanged source, an open Refining issue and exactly one latest matching output. Checks the comment body against the posted/reused version. Failure holds rather than marking stale content Ready.'],
      ['Add Ready', 'GitHub write: adds Ready for approval after output is verified. This requests owner review; it does not grant Approved. Refining remains until the next acknowledged removal.'],
      ['Check added Ready', 'Requires the label response to contain Ready for approval and Refining as the only managed states. An uncertain add stops before removing Refining.'],
      ['Remove Ready source', 'GitHub write: removes only Refining after Ready for approval was acknowledged. Preserves unrelated labels; never adds Approved.'],
      ['Check removed Ready', 'Requires the removal response to confirm Ready for approval as the only managed state. Failure leaves the guard held for inspection.'],
      ['Read final issue', 'Fetches the final issue after the Ready transition, before declaring successful work.'],
      ['Read final comments', 'Reads discussion one last time to confirm captured input and the matching output still exist before the release path.'],
      ['Success', 'Confirms open owner-authored Ready state, unchanged source and one matching refinement. Produces acknowledged success with source/comment references, budget and generation attempt history (null when reusing output); does not itself release busy.'],
    ],
  },
  {
    title: '7. Release only acknowledged work',
    summary: 'Successful work and ordinary no-work join here. Check guard ownership, clear busy, verify the update receipt and reread the row. Failures never flow through an unconditional cleanup; an uncertain release requires inspection even if the update may have committed.',
    color: 4,
    nodes: [
      ['Require acknowledged completion', 'Accepts one acknowledged success, no-work or checked provider_unavailable result. Unexpected failures never enter normal release; missing acknowledgement stops here with the guard held.'],
      ['Read before release', 'Reads the singleton control table before release to verify this execution still owns the hold.'],
      ['Verify release ownership', 'Requires the row, busy flag, execution ID, start time and expected issue context to match this run. Refuses to release a changed or foreign hold.'],
      ['Release control', 'Clears busy only after acknowledged completion and ownership checks.', true],
      ['Check release receipt', 'Requires the update response to show this execution\'s row with busy=false and unchanged context. An uncertain receipt cannot be reported as idle; inspect the actual row before recovery.'],
      ['Read released control', 'Reads the table after release to independently confirm persisted idle state. No new remote task work follows.'],
      ['Confirm idle', 'Requires one persisted idle row with the expected execution/start/issue context. Failure does not claim completion or assume a safe reset.'],
      ['Report completion', 'Reports released only after receipt and persisted idle checks. Includes final guard context, source/comment references, token budget and generation attempt/status/delay history for new output; reuse has no new provider calls.'],
    ],
  },
];

module.exports.splice(2,0,{
 title:'3. Continue scoped owner answers',color:3,
 summary:'Waiting questions use exact ledger-bound markers and one unchanged-scope owner reply. Persist and independently verify the derived authorization before adding Approved. A changed-scope answer returns to Ideas/refinement and renewed explicit owner approval. No reply is initial approval.',
 nodes:Object.entries({
  'Question revision':'Route Waiting tasks to the question path; Ideas/Ready keep the established refinement path.',
  'Read question registry':'Authenticated read of unconsumed durable questions. Unknown or ambiguous ledger identity stops.',
  'Read Waiting issue':'Read current author, closure and sole Waiting state before considering a reply.',
  'Read Waiting comments':'Read every comment page; exact question, captured source and owner answer must remain intact.',
  'Plan owner answer':'Require one fresh unedited owner reply with the exact question id and literal scope line. Missing scope is reported with required grammar; competing replies hold. Factory markers cannot answer or grant initial approval.',
  'Have scoped answer':'Only an exact unchanged-scope reply can enter durable authorization. Others wait or route to refinement.',
  'Changed answer scope':'Changed scope returns to Ideas, never Approved. Missing scope stays Waiting and reports required confirmation.',
  'Report unanswered question':'Report waiting or missing-confirmation guidance; the published question already contains exact instructions. Release only this workflow guard.',
  'Persist scoped answer':'Commit unique answer claim through the runner, which independently rereads GitHub/source. No Approved write precedes this acknowledgement.',
  'Verify answer claim':'Require the exact committed question/answer/source lineage, not merely a successful HTTP status.',
  'Recheck answered issue':'Read current issue after the durable claim and immediately before derived approval.',
  'Recheck answered comments':'Recheck exact question/answer, authorship, edits/deletions and source before the label write.',
  'Validate before derived approval':'Compare the full unchanged claim with current GitHub evidence. A changed answer or approved source stops.',
  'Add answered Approved':'Add Approved only for a persisted answer-derived authorization of previously explicitly approved scope. Never grants initial approval.',
  'Check answered Approved':'Require both Waiting and Approved as the only managed labels before removing Waiting.',
  'Remove answered Waiting':'Remove only Waiting after acknowledged derived Approved addition; preserve unrelated labels.',
  'Check answered Waiting removal':'Require sole Approved receipt. Unknown or partial write keeps the fail-stop guard.',
  'Read answered final issue':'Read back open owner-authored sole Approved before reporting the continuation eligible.',
  'Read answered final comments':'Revalidate exact current question/answer and approved source after transition.',
  'Read answered final events':'Read complete Approved-entry history; bind the derived event without confusing it with initial approval.',
  'Verify answered approval':'Assemble the distinct deterministic continuation UUID with original approval, exact answer and retained work. Release only the workflow guard.',
  'Journal changed scope':'Commit the changed-scope label intent against the old question before any external mutation.',
  'Verify changed scope intent':'Require durable intent acknowledgement before routing expanded scope back to refinement.',
  'Recheck changed scope issue':'Observe closure and current Waiting state before changed-scope routing.',
  'Recheck changed scope comments':'Re-read the exact changed-scope owner answer so edits cannot trigger stale routing.',
  'Validate changed scope routing':'Require the same valid question and changed-scope reply immediately before writes.',
  'Add changed scope Ideas':'Add Ideas for renewed refinement; this path never adds Approved.',
  'Check changed scope Ideas':'Require only Waiting and Ideas managed labels before removing the source.',
  'Remove changed scope Waiting':'Remove only Waiting after Ideas acknowledgement, retaining the prior question and partial work.',
  'Check changed scope removal':'Require the removal acknowledgement; unknown effects hold for owner recovery.',
  'Read changed scope final issue':'Read back the changed-scope task before confirming the journal.',
  'Verify changed scope state':'Require an open owner-authored sole Ideas state; renewed specification and explicit owner approval are still required.',
  'Confirm changed scope':'Confirm exact Ideas state in the durable effect journal; never erase historical question/answer evidence.',
  'Complete changed scope':'Release the short guard after confirmed routing. The next refinement captures the changed-scope reply and does not infer approval.'
 })
});
module.exports.forEach((stage,index)=>{stage.title=stage.title.replace(/^\d+\./,`${index+1}.`);});
module.exports[1].summary='Read all pages, inspect owner-authored Ideas/Ready revisions and Waiting questions. Unchanged revisions loop; questions require durable scoped authorization. No eligible work releases the short guard.';
for(const stage of module.exports)for(const entry of stage.nodes){
 if(entry[0]==='Discover candidates')entry[1]='Select open owner-authored Ideas/Ready/Waiting tasks by issue number. Conflicting labels or stranded Refining stop; question replies cannot enter ordinary refinement as factory output.';
 if(entry[0]==='Plan revision')entry[1]='Dispatch Waiting to the exact question policy. For Ideas/Ready, validate prior refinement/captured source and compute the canonical revision; include applicable changed-scope owner replies for renewed refinement.';
}

for(const stage of module.exports) {
 for(const entry of stage.nodes) {
  if(entry[0]==='Discover issues')entry[1]='Before acquiring the refinement guard, reads all bounded issue pages. Transport, HTTP or malformed-page failure stops without changing the idle row. Existing held rows skip discovery.';
  if(entry[0]==='Discover candidates')entry[1]='Before guard acquisition, validates discovery pages and selects open owner-authored Ideas/Ready/Waiting tasks. Read failures include only bounded status/category/request identity. Conflicting state and incomplete discovery stop without acquisition.';
  if(entry[0]==='Prepare acquisition')entry[1]='After successful discovery, prepares ownership from the originally validated row. Conditional acquisition and its readback still refuse a changed or foreign hold.';
 }
}

const discovery=module.exports[1].nodes.filter(e=>['Discover issues','Discover candidates'].includes(e[0]));
module.exports[1].nodes=module.exports[1].nodes.filter(e=>!['Discover issues','Discover candidates'].includes(e[0]));
module.exports[0].nodes.splice(module.exports[0].nodes.findIndex(e=>e[0]==='Prepare acquisition'),0,...discovery);
module.exports[0].title='1. Discover before acquiring';
module.exports[0].summary='Validate the original row and skip an existing hold. Read and validate issue discovery before acquiring anything; failures leave idle unchanged. Then acquire conditionally and verify ownership before issue-specific work. No cleanup or automatic guard reset is added.';
for(const entry of module.exports[0].nodes){
 if(entry[0]==='Already held')entry[1]='True: preserve the existing hold and exit without reads. False: perform initial read-only discovery before attempting acquisition.';
 if(entry[0]==='Verify acquisition')entry[1]='Requires persisted row and execution/start context to match acknowledged acquisition. Restores discovered candidates only after ownership is confirmed; later failures retain the guard.';
}
module.exports[1].summary='Use the initial discovery snapshot only after confirmed guard acquisition, then inspect owner-authored candidates in sequence. Recheck issue/source/history before every relevant write. No eligible work releases the owned guard normally.';

// Present the ordinary refinement route before its separate owner-answer branch.
const answers=module.exports.splice(2,1)[0];
const questionGate=answers.nodes.find(e=>e[0]==='Question revision');
answers.nodes=answers.nodes.filter(e=>e!==questionGate);
module.exports[1].nodes.push(questionGate);
module.exports.splice(6,0,answers);
const headings=[
 'Check the hold, discover tasks and claim the guard',
 'Choose a task or route an owner answer',
 'Recheck the task and enter Refining',
 'Reuse a refinement or ask Gemini',
 'Finish confirmed provider exhaustion',
 'Publish the refinement and return to Ready',
 'Continue an approved task after an owner answer',
 'Verify completion and release this guard',
];
module.exports.forEach((stage,i)=>{stage.title=`${i+1}. ${headings[i]}`;});

// Empty discovery is a read-only terminal path; only selected work acquires a hold.
const candidateGate=module.exports[1].nodes.find(e=>e[0]==='Have candidates');
module.exports[1].nodes=module.exports[1].nodes.filter(e=>e!==candidateGate);
candidateGate[1]='True: at least one candidate was discovered, so attempt conditional guard acquisition. False: finish this read-only poll without acquiring, releasing or claiming the row is still idle.';
module.exports[0].nodes.splice(module.exports[0].nodes.findIndex(e=>e[0]==='Prepare acquisition'),0,candidateGate,
 ['Empty discovery complete','Acknowledge validated empty discovery without any table update, issue write or model call. Another execution may have acquired the row since entry; preserve it unchanged. This is not a guard-release result.']);
module.exports[0].summary='Validate the row and preserve any existing hold. Read and validate discovery before acquiring. Empty discovery ends read-only; candidates proceed to conditional acquisition and ownership readback. Invalid discovery stops without acquisition. No automatic guard reset.';
