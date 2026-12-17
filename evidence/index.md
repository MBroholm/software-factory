# Software Factory evidence index

This index links to completed tasks and supporting validation, maintenance and
recovery evidence. Entries retain their original dates; later completion records
supersede earlier pending statuses. Manual review, including visual browser
acceptance, preceded every merge from Your QA and is distinct from automated
verification. See [evidence conventions](README.md#review-and-acceptance).

## Completed game tasks

Eighteen game tasks have merged PRs and the **Done** label, confirmed by a
[read-only GitHub completion inventory](game-task-completions-20261217.json).
The report discusses six selected tasks, not the full task history. This index
also includes validation, deployment, maintenance and recovery evidence; those
records and repeated attempts do not count as additional completed tasks.
Closed superseded issue #35 and run-instructions issue #63 are excluded.

| Game task | Merged PR | Supporting evidence |
| --- | --- | --- |
| [#36](https://github.com/MBroholm/software-factory/issues/36): Start a Scrabble-style game | [#37](https://github.com/MBroholm/software-factory/pull/37) | [Task record](issue-36-model-and-collection-failure.json) |
| [#38](https://github.com/MBroholm/software-factory/issues/38): running score | [#39](https://github.com/MBroholm/software-factory/pull/39) | [Task record](issue-38-tracking-blocked.json) |
| [#40](https://github.com/MBroholm/software-factory/issues/40): Show the points for the current turn | [#41](https://github.com/MBroholm/software-factory/pull/41) | [Task record](issue-40-turn-score.json) |
| [#42](https://github.com/MBroholm/software-factory/issues/42): Show the remaining tiles | [#43](https://github.com/MBroholm/software-factory/pull/43) | [Task record](qa-feedback-recovery-2026-12-16.json) |
| [#44](https://github.com/MBroholm/software-factory/issues/44): display tile point value | [#46](https://github.com/MBroholm/software-factory/pull/46) | [Task record](issue-44-tile-points.json) |
| [#45](https://github.com/MBroholm/software-factory/issues/45): fit desktop view | [#47](https://github.com/MBroholm/software-factory/pull/47) | [Task record](issue-45-desktop-view.json) |
| [#48](https://github.com/MBroholm/software-factory/issues/48): Validate tile placement | [#60](https://github.com/MBroholm/software-factory/pull/60) | [Task record](issues-48-49-completion-20261216.json) |
| [#49](https://github.com/MBroholm/software-factory/issues/49): Validate words against an English dictionary | [#61](https://github.com/MBroholm/software-factory/pull/61) | [Task record](issues-48-49-completion-20261216.json) |
| [#50](https://github.com/MBroholm/software-factory/issues/50): Implement complete Scrabble scoring | [#62](https://github.com/MBroholm/software-factory/pull/62) | [Task record](issue-50-complete-scoring-20261216.json) |
| [#51](https://github.com/MBroholm/software-factory/issues/51): Add blank tiles | [#64](https://github.com/MBroholm/software-factory/pull/64) | [Task record](issue-51-blank-tiles-20261216.json) |
| [#52](https://github.com/MBroholm/software-factory/issues/52): Allow players to exchange tiles | [#65](https://github.com/MBroholm/software-factory/pull/65) | [Public completion snapshot](game-task-completions-20261217.json) |
| [#53](https://github.com/MBroholm/software-factory/issues/53): End the game and calculate final scores | [#66](https://github.com/MBroholm/software-factory/pull/66) | [Task record](issue-53-endgame-completion-20261217.json) |
| [#54](https://github.com/MBroholm/software-factory/issues/54): Save and resume a game locally | [#67](https://github.com/MBroholm/software-factory/pull/67) | [Task record](issue-54-save-resume-completion-20261217.json) |
| [#55](https://github.com/MBroholm/software-factory/issues/55): Add an optional turn timer | [#68](https://github.com/MBroholm/software-factory/pull/68) | [Task record](issue-55-turn-timer-completion-20261217.json) |
| [#56](https://github.com/MBroholm/software-factory/issues/56): Add an easy computer opponent | [#69](https://github.com/MBroholm/software-factory/pull/69) | [Task record](issue-56-completion-20261217.json) |
| [#57](https://github.com/MBroholm/software-factory/issues/57): Add medium and hard computer opponents | [#70](https://github.com/MBroholm/software-factory/pull/70) | [Task record](issues-57-59-completion-20261217.json) |
| [#58](https://github.com/MBroholm/software-factory/issues/58): Track local player statistics | [#71](https://github.com/MBroholm/software-factory/pull/71) | [Task record](issues-57-59-completion-20261217.json) |
| [#59](https://github.com/MBroholm/software-factory/issues/59): Add local player ratings | [#72](https://github.com/MBroholm/software-factory/pull/72) | [Task record](issues-57-59-completion-20261217.json) |

The inventory establishes merges and Done labels, not equivalent verification
coverage across all tasks. Earlier verifier limitations and interventions remain
recorded below. For #52, the inventory and linked PR supersede the older
in-progress observation; no separate detailed runtime completion record is claimed.

**Latest completed tasks — #57–59 / PRs #70–72, 2026-12-17:**
[Completion evidence](issues-57-59-completion-20261217.json) records owner merges
and Done for medium/hard opponents (639 checks), local statistics (645 checks)
and local unofficial ratings (649 checks). Final verified heads match the merged
PR heads. #58 has two passing attempts, including the owner's desktop-fit QA
request; its final verification is in the rework comment, not the original PR
body. #57 retains Flagged and its earlier refinement-outage history. These are
three genuine tasks across four coding attempts. Owner review/visual acceptance
is confirmed; no fresh private runtime inspection or additional browser test is claimed.

**Earlier completed task — #56 / PR #69, 2026-12-17:**
[Completion](issue-56-completion-20261217.json) records owner merge `fd81ee4`, the
original verified candidate `228d05b`, 632 passing independent checks and Done.
Supervised reboot/publication recovery remains part of this one task's history.
The completion record includes manual review and visual browser acceptance before
merge, based on the owner's clarification. This acceptance is recorded directly
with the task, separately from automated verification. No current live health or
workflow-publication claim is inferred from merge/Done.

**Earlier completed task — #55 / PR #68, 2026-12-17:**
[Turn timer completion](issue-55-turn-timer-completion-20261217.json) records owner
merge edac14d and Done/Flagged. One genuine task spans two attempts: the initial
timer implementation and owner-requested desktop layout QA revision. Both passed
627 independent checks. Final verified head 8612c88 matches the merged PR head;
its verification is in the rework issue comment, while the PR body retains the
initial candidate. The owner subsequently confirmed completing visual acceptance
in this session; the assistant did not repeat browser testing.

**Earlier issue #54 failure — subsequently resolved, 2026-12-17:**
[Size diagnosis](issue-54-candidate-evidence-limit-20261217.json) records the
safely released failed attempt, retained candidate b130365 and measured duplicate
inventory size above 256 KiB. No test suite or publication completed. The local
worker correction keeps one candidate manifest, references the existing baseline
and retains receipt metadata. Subsequent retry and completion are recorded in
[the #54 completion evidence](issue-54-save-resume-completion-20261217.json);
this earlier diagnosis performed no history deletion or limit increase.

**Earlier completed task — #53 / PR #66, 2026-12-17:**
[Endgame completion](issue-53-endgame-completion-20261217.json) records owner merge
d12666f and verified Done/Flagged. One genuine task spans four attempts: two
retained OOM failures, a successful repaired build, and the owner-approved QA
conflict revision. The final head 9f1df06 passed all 619 independent checks and
matches the merged PR head. Its harness matches main's exact repair. Original
failures and the incorrect assistant comment-order guidance remain recorded;
this is not a no-intervention run or new browser acceptance review.

**Earlier #53 conflict review — resolved through QA revision:**
[Conflict diagnosis](pr-66-conflict-review-20261217.json) and
`docs/pr-66-conflict-feedback.md` retain the prepared main-version patch. Owner
feedback comment 7800318080 and fresh QA approval produced a new verified head
on the same branch/PR before owner merge; no stale-head verification exception
is needed for the final recorded head.

**Issue #53 second retry — repair comment excluded, 2026-12-17:**
[Comment-capture diagnosis](issue-53-retry-comment-capture-20261217.json) records
that the owner's repair comment preceded Ideas by 16 seconds, following incorrect
assistant instructions. The stage filter excluded it, reused the old refinement,
and the retry again hit the same OOM with identical candidate content. Both
attempts are stopped/released; this is one task with two failed attempts. Corrected
instructions require a new repair comment while Ready, then review of a new
refinement before owner approval. No live retry, label or comment change performed.

**Issue #53 Stuck — confirmed verifier OOM, local correction, 2026-12-17:**
[Failure and diagnostic evidence](issue-53-refinement-harness-oom-20261217.json)
records 618 passed/one errored in original verification, retained V8 heap-OOM logs,
a stopped/released attempt and no pushed candidate. Only the refinement harness
was changed in the diagnostic copy; all 619 checks then passed. Native export
still passes. Original failure is preserved and no task retry or approval occurred;
the fix must reach the reviewed retry input, which retains its original baseline.

**Track label cleanup — observed 2026-12-16; confirmed 2026-12-17:**
[Issue #63 resolution](track-issue63-label-resolution-20261216.json) records the
owner's Done label change and eleven successful subsequent Track polls. Earlier
alternate failures selected closed Ready issue #63 and requested a nonexistent
attempt (`null`, HTTP 422). Generic closed never-started handling remains open.
A separate discovery connection failure the next morning was followed by success;
current inspection was clear. No source fix or additional genuine task is claimed.

**Gemini fallback — adopted, 2026-12-16:**
`gemini-refinement-retry-validation.json` records isolated workflow, runner/broker
and native n8n checks of three primary calls plus one separately counted fallback,
then checked Ideas return on four confirmed 503s. Later polls retry normally.
This supersedes the unadopted Stuck design in `gemini-fallback-validation.json`.
`gemini-refinement-adoption-2026-12-16.json` records owner-authorized existing-ID
Refine import, installed source/graph readback, qualification/resume and fresh polls.
No live fallback call, old guard recovery or additional genuine task is claimed.

**Question-publication correction — adopted, 2026-12-16:**
[Validation evidence](question-publication-fix.json) records an old-code failure
with corrected question/refinement chronology and a narrow exact-terminal-question
publication exception. Fresh initial admission, foreign/edited/duplicate questions,
missing markers and source/approval edits remain refused. The existing question,
Waiting, release and answer-derived approval journey is covered. No workflow
import was needed. [Owner-authorized adoption](question-publication-adoption-2026-12-16.json)
verified installed source, current-package qualification, exact publication
restoration and fresh polls. No genuine live question handoff was injected.

**Earlier completed task — #51 / PR #64, 2026-12-16:**
[Blank-tile evidence](issue-51-blank-tiles-20261216.json) records one released
attempt, 601 passing independent checks with no failures/errors/skips, exact
candidate 2412104, owner merge e7a6098 and verified Done. Flagged remains because
existing product tests changed. This recording is not a new code/browser review;
agent-noted browser checks remain unverified here. The next task #52 was already
running at final inspection; it is separate from completed #51.

**Earlier completed task — #50 / PR #62, 2026-12-16:**
[Scoring task evidence](issue-50-complete-scoring-20261216.json) records one
successful attempt, 596 passing independent checks, owner merge eb71850 and Done.
The retained Flagged warning reflects existing-test changes; no new code/browser
review is claimed by this recording. The owner also moved closed historical #35
to Done; Track subsequently succeeds and current inspection has no blockers.
The question-publication bug was still unfixed at that recording checkpoint;
prior #49 recovery was a workaround. The subsequent source fix and owner-authorized adoption are recorded above.

**Earlier completed product tasks — #48 and #49, 2026-12-16:**
[Final completion evidence](issues-48-49-completion-20261216.json) verifies
[PR #60](https://github.com/MBroholm/software-factory/pull/60) placement validation
(580 passing checks), and [PR #61](https://github.com/MBroholm/software-factory/pull/61)
dictionary validation plus its documentation QA correction (587 passing checks).
Both were owner-merged and reached Done. #49 is one genuine task across four
attempts; its question recovery and failed verifier remain intervention evidence.
That recording found a separate Track error on historical closed #35 / unknown
archived attempt (HTTP 404). The owner later moved #35 to Done and Track recovered;
see the newer #50 record. Generic archived-task handling remains an open review.

**Issue #49 verification error — diagnostic, 2026-12-16:**
[The retained failure and rerun](issue-49-verification-error-20261216.json)
record 584 passed and one errored factory refinement check in the safely released
attempt. The exact candidate subsequently passed that checker alone and all 16
offline groups (585 passing events). Original detailed diagnostics were no longer
retained; no precise cause is asserted. The original failure remains immutable,
and normal owner-approved retry was separate from this diagnostic pass. The later
retry and documentation QA revision passed 587 checks, then owner merge/Done
completed #49; see the completion evidence above.

**Earlier exhausted Gemini 503 recovery — 2026-12-16:**
Execution 18964 / issue #57 received three HTTP 503 / UNAVAILABLE generation
responses and retained the global guard. That subsequently blocked #49's owner
answer. [Recovery evidence](refinement-18964-503-recovery-20261216.json) records
explicit owner-authorized unpublish/drain, exact lease/guard recovery and restored
workflow versions. Fresh run 19253 then completed #49 refinement with generation
responses 503, 503, 200; the owner subsequently approved and completed #49. [Follow-ups and resolution updates](maintenance/refinement-reliability-follow-ups.md)
retain this failure history. This recovery did not implement either source fix;
the later question-publication and Gemini corrections are adopted as recorded above.
This maintenance event is not an additional genuine task.

**Earlier clean product runs — #44 and #45, 2026-12-16:**
[Issue #44 / PR #46](https://github.com/MBroholm/software-factory/pull/46) added tile
point values; [issue #45 / PR #47](https://github.com/MBroholm/software-factory/pull/47)
adjusted desktop fit. Both reached owner merge and Done with one attempt each,
574 passing independent checks each, no attempt recovery events and 100 successful
retained workflow polls across the recorded window. See
[the two-run summary](product-runs-44-45-2026-12-16.md),
[tile-values evidence](issue-44-tile-points.json) and
[desktop-layout evidence](issue-45-desktop-view.json). These are two additional
genuine tasks; browser acceptance limits and the deferred occupied-restart
observation remain explicit. No runtime or GitHub mutation was performed while
recording these runs.

**Completed-task shutdown correction — adopted, 2026-12-16:**
`completed-task-restart.json` records completed-result preservation, all-job stop
proof checks and narrowly gated publication while new admission remains paused.
Owner-authorized idle deployment/readback is recorded in
`completed-task-restart-adoption-2026-12-16.json`; an actual occupied-container
restart is not claimed. The motivating
incident remains in `qa-feedback-recovery-2026-12-16.json`.

**QA feedback extension — adopted, 2026-12-16:**
`qa-feedback-extension.json` records 16 passing isolated groups / 565 events;
individual outcomes are in `qa-feedback-regression.json`. The subsequent owner-
authorized import/rebuild, full native qualification and resume are recorded in
`qa-feedback-adoption-2026-12-16.json`. The subsequent real issue #42 / PR #43
QA revision and supervised publication recovery are recorded in
`qa-feedback-recovery-2026-12-16.json`; the owner subsequently merged the clarified
final revision as `3440d59` and Done was verified. The earlier recovery is
intervention evidence, not an autonomous-success claim or an additional task.

**Workflow and staged coding-prompt adoption — 2026-12-15:**
`docs/adoption-2026-12-15.md` and
`evidence/workflow-and-prompt-adoption-2026-12-15.json` record the owner-authorized
existing-ID imports, Compose rebuild, 557 passing regression events, full native
qualification and explicit resume. The original staged changes were subsequently
committed and pushed as `c5b9d1e` on 2026-12-16.
This adoption supersedes earlier pending-import/source-only status records.

**Remaining workflow paths — local planned work complete, 2026-12-14:**
`docs/collect-other-paths.md`, `docs/refine-empty-poll.md` and
`evidence/workflow-remaining-paths.json` record retained Collect responsibilities
and the read-only empty Refine exit. All 16 regression groups, 40 final refinement
scenario groups and pinned-n8n VM checks passed. Import was deferred at this
source checkpoint and completed in the 2026-12-15 adoption above.

**Collect successful-build path — local follow-up ready, 2026-12-14:**
`docs/collect-success-path.md` and `evidence/collect-success-path.json` trace the
path, remove one duplicate closure test and clarify build success versus issue
Done. Collect has 166 executable nodes in ten explanatory bands. All 16 groups
and 184 pinned-n8n VM checks passed. This source checkpoint preceded the
2026-12-15 import and verified deployment above.

**Workflow comprehension — local source ready, 2026-12-14:**
[Review guide](../docs/workflow-guide.md) and [validation](workflow-clarity.json)
record purpose-based canvas bands, clearer stage names/notes and removal of three
Track copy nodes. All 16 groups / 556 events and pinned-n8n VM checks passed.
Owner review/import was pending at this source checkpoint; the 2026-12-15
authorized import and adoption above supersede that status.

**Record review and retention scan retry — adopted, 2026-12-14:**
[Review and validation](retention-scan-retry.json) records the current decision to
keep both store formats, a reproduced scan-level notifier crash and seven focused
/ 277 runner tests after its fix. [Adoption](retention-scan-retry-adoption.json)
verified installed source, unchanged protected qualification reuse and healthy
resumed readback. No history was removed.

**Qualification reuse — adopted, 2026-12-14:**
[Validation evidence](qualification-reuse.json) separates isolated regression and
installed-helper checks from the [full-then-reuse adoption trial](qualification-reuse-adoption.json).
No prior native observations or acceptance timestamps are refreshed.

**Current-saved maintenance — adopted, 2026-12-14:**
[Validation evidence](current-saved-maintenance.json) records the owner-authorized
active-subset/current-saved publication contract, 16 passing regression groups,
46 final affected tests and a real isolated n8n API edit-while-paused trial. Legacy
receipts and uncertain outcomes stay protected. [Adoption readback](current-saved-maintenance-adoption.json)
confirmed installed sources, completed publication and fresh polls. The
[qualification review](qualification-reuse-review.json) records existing protected
reuse, repeated identical execution identities and the remaining input/ceremony
review; no shortcut or fresh native run was introduced by that review.

**Discovery before guard — adopted, 2026-12-14:**
[Validation evidence](discovery-before-guard.json) records initial discovery before
conditional Refine acquisition, bounded read diagnostics, 38 local scenarios,
all 16 offline regression groups and 388 pinned-n8n expression/pagination/timer
checks. Existing/competing holds and uncertain writes remain protected.
[Adoption follow-up](discovery-before-guard-adoption.json) confirms owner import,
publication of the reviewed saved version and fresh polls. Deliberate failure
cases remain isolated evidence; no live failure was injected.

**Explicit native controller — adopted, 2026-12-13:**
[Validation evidence](explicit-native-controller.json) records the installed shared
controller, eight new adapter tests, 16 passing offline groups / 535 events and
exact old/new registration comparisons. [Adoption evidence](explicit-native-controller-adoption.json)
records owner native stages, installed/native source hashes and exact publication
restoration. [Stability window](stability-window-2026-12-13.json) records a later
held guard and explicit one-field recovery. Its completed three-hour assessment
passed sampled idle polling: 180 samples, no gaps/health failures/new errors,
unchanged ledger and no queue accumulation. This is not coding-load evidence or
a resolution of the original discovery-read failure.

**Independent image inputs — adopted, 2026-12-13:**
[Validation evidence](independent-image-inputs.json) records 16 passing offline
groups / 527 events, final offline Compose rendering, unchanged verifier/gateway
references across actual runner-only Compose builds, own-input invalidation and
real supervised verifier/gateway probes. Automatic timestamped attestations are
disabled; existing digest/native gates remain. [Adoption readback](independent-image-inputs-adoption.json)
confirmed installed artifacts, owner-performed native qualification, exact workflow
restoration and fresh successful polls. This is not a genuine task or multi-hour
stability proof.

**Refinement recovery packaging — adopted 2026-12-13:**
[Validation evidence](packaged-refinement-recovery.json) records the unchanged
validator, shared installed entry, 16 passing offline groups / 527 events and
installed-image checks. No live lease recovery, n8n busy reset or GitHub write
was performed. [Adoption readback](packaged-refinement-recovery-adoption.json)
confirmed matching installed source/help, native qualification evidence, exact
publication restoration and fresh polls. These checks are not a genuine product task.

**Failed-task recovery packaging — adopted 2026-12-13:**
[Packaging evidence](packaged-task-recovery.json) records unchanged moved checks,
38 focused recovery tests, 16 offline groups / 521 passing events and an isolated
installed-entry/hash check. [Operational adoption](packaged-task-recovery-adoption.json)
subsequently passed owner rebuild/native qualification/resume, installed-source
and exact-publication readback, and fresh successful polls for all four workflows.
No live task recovery or GitHub mutation was performed; these are not a product task.

**Owner inspection — 2026-12-13:**
[Read-only inspection evidence](owner-inspection.json) records the host view,
253 passing runner tests, final 18 diagnostic checks and a live read without
findings. Retained databases/receipts were unchanged in isolated tests. A stopped
runner no longer prevents retained-state inspection; unavailable sources stay
unknown. This is diagnostic evidence, not admission authority or a new task.

**Latest owner controls — 2026-12-13:**
[Regular pause/resume evidence](regular-pause-resume.json) records 20 affected
checks and a live regular-command cycle: preview unchanged state, unpublish/drain,
runner pause, resume preview and exact-version restoration with healthy readback.
The preceding Compose down/up/native-qualification cycle is owner-reported.
[Poll-retention transition](poll-retention-transition.json) separately records
16 offline groups, 10,000 synthetic reads without ledger growth, native
qualification, an owner-authorized private archive/reset and two successful
scheduled polls per workflow after closed issue #26 cleanup. These maintenance
checks are not genuine product tasks or long-term reliability proof.


**Owner-published workflow coordination — 2026-12-09:**
[Runner-owned coordination evidence](runner-owned-workflow-coordination.json)
keeps the existing refinement row and removes table coordination from
Reserve/Collect/Track. All sixteen groups (447 events) and native VM checks
passed. Owner imports, resume/health and publishing were verified. Fresh
scheduled runs `3838`–`3841` succeeded; only Refine accessed the table. These
polls are not another genuine task or live build/refinement-overlap test.


**Earlier Collect-only candidate, superseded before import — 2026-12-09:**
[Collect polling/layout checks](workflow-polling-simplification.json) reduce
executable nodes from 196 to 185, keep the short guard separate from the task slot
and exercise refinement with another Building issue. Native strict If/VM checks
passed for that candidate. It was superseded before owner import/publishing;
it is not a genuine task run.


**Earlier product run — 2026-12-12:**
[Issue #40 / PR #41](https://github.com/MBroholm/software-factory/pull/41)
added current-turn scoring and reached owner merge and Done. The independent
verifier passed 449 checks, including eight Node product tests. See
[the task record](issue-40-turn-score.json) for exact candidate, policy, verification,
merge/Done evidence and the browser-QA limitation. This is a genuine task;
it does not retroactively strengthen the earlier game-task verifiers.

**Earlier product runs on the combined runner:**
[issue #36 / PR #37](https://github.com/MBroholm/software-factory/pull/37)
created the browser game, and
[issue #38 / PR #39](https://github.com/MBroholm/software-factory/pull/39)
added scoring. Both reached owner merge and Done after supervised recovery. See
[the #36 record](issue-36-model-and-collection-failure.json),
[the #38 record](issue-38-tracking-blocked.json) and
[session handoff](session-handoff.md). Issue #29 /
[PR #30](https://github.com/MBroholm/software-factory/pull/30) is earlier evidence
on the current volume-based deployment.

**Verification limitation found 2026-12-08:** the earlier generic verifier ran
factory regression and discovered Python product tests under `product/tests`. It
did not discover Scrabble's `product/game.test.mjs`, and its default existing-test
warning paths omitted that file. Issue #38 changed it. Six Node game
tests passed when explicitly invoked locally at that time, but that is not retrospective proof
that the factory independently ran them. Native qualification is separate evidence,
not an additional genuine task. There is no per-task trusted acceptance image.
The [Node product verification fix](node-product-verification.json) passed local
and separate-image positive/negative checks, is installed and qualified, and the
runner resumed after explicit owner authorization. It now supports the game tests
and existing-JavaScript-test warnings. The owner published all four workflows; subsequent scheduled polls succeeded.
That new evidence does not change what the earlier task verifiers actually ran.

**Earlier, now-retired Fedora Compose cycle:** [advanced foundations](advanced-foundations.md)
records real repository issue #23 / [PR #24](https://github.com/MBroholm/software-factory/pull/24):
Gemini refinement, explicit approval, GPT-6.1-Sol low coding, 12 trusted acceptance
checks plus 10 product tests, exact-SHA PR, owner merge and Done. Failures,
recoveries and deployment identities remain recorded. This one completed product
task does not establish unsupervised reliability. Separate isolated issue #6 / PR #7
checks remain fixture evidence, not additional genuine tasks.

**Historical Basic A/B tally: five of five genuine runs.** Two Basic A runs and three operational Basic B runs are linked below.

**Historical 2026-11-26 snapshot: two genuine issue/PR-linked tasks demonstrated.** US1–US4 implementation and
story/guard/recovery validation are recorded below. The final-project minimum is **five** real
runs: at least **three more** genuine issue/PR-linked tasks remain. Synthetic fixtures, isolated
fault injections, repeated polls and bootstrap PRs do not increase that count. Basic B, final
report/submission and full final-project acceptance are not claimed complete. Current operational
tracking adoption and real QA/Done are recorded below; the earlier failure/recovery is retained.

[Project audit](project-audit.md) records later GitHub readback of all five runs and the current repository dispositions. Dated snapshots below retain their original conclusions.

## Genuine task 1 — document SSH editor access

| Step | Durable reference / actual observation |
|---|---|
| Input and scope | [Issue #1](https://github.com/MBroholm/software-factory/issues/1): documentation-only SSH example, private editor, placeholder connection details. |
| Refined task | [Refinement 7161366810](https://github.com/MBroholm/software-factory/issues/1#issuecomment-7161366810), prompt v3/template v1, four acceptance criteria; prior revisions retained on issue. |
| Explicit initial approval | Owner label event 37246567614, actor 202449424 at 2026-11-25T11:45:26Z, verified against the exact refinement/source in [US2 evidence](manual-build-validation.md). |
| Reservation | [Handoff 7169659105](https://github.com/MBroholm/software-factory/issues/1#issuecomment-7169659105), native 1275; Building before launch, single slot preserved across idle/repeated/restart polls. |
| Manual launch and material decision | Owner-launched Codex on Fedora, `issue-1`; [question/answer/decision 7170400632](https://github.com/MBroholm/software-factory/issues/1#issuecomment-7170400632) selects the existing localhost endpoint/placeholder SSH command, explicitly unchanged scope. |
| Result and actual checks | [PR #5](https://github.com/MBroholm/software-factory/pull/5), head d0101c4011a1b1a2f29a2b3bc17a7828008a348f; one README changed (+15), content/fence/diff and isolated SSH parse checks. Initial SSH configuration-permission failure and fallback retained; live SSH/browser check unrun. |
| Owner acceptance | Owner MBroholm merged at 2026-11-25T19:04:05Z, merge bb474bda2544fcc8c19695460c1f2ad1dea6c055; all four PR criteria checked. [T034 closeout](review-validation.md#t034-real-task-owner-review-closeout--2026-11-26) records current approval/branch/content/secret/permission evidence. No separate formal PR review submission is inferred. |
| Tracking limit | Issue #1 still open/Building at final US4 read-only observation. Real QA/Done workflow processing is not demonstrated by that task; native synthetic tracking cases separately establish the implemented rules. |

[US1 validation](refinement-validation.md) preserves failures, inspected recovery, provider usage,
revision history and exact tested/imported source hashes. [US2 validation](manual-build-validation.md)
preserves native reservation, manual coding, actual checks and intervention. No private session
transcript or credential is required to follow the documented decision.

Issue #4 was refined/approved and demonstrated waiting behind #1; it has no completed linked
result in this evidence and is **not** counted as a second run. Bootstrap development PRs are
not factory-task runs.

## Genuine task 2 — daily health checklist

| Step | Durable reference / actual observation |
|---|---|
| Idea and refinement | [Issue #9](https://github.com/MBroholm/software-factory/issues/9), [refinement 7196784571](https://github.com/MBroholm/software-factory/issues/9#issuecomment-7196784571), prompt v3/template v1; documentation-only checklist and root README link |
| Approval and reservation | Owner approval event 37386569261, 15:53:24 UTC; [handoff 7196897416](https://github.com/MBroholm/software-factory/issues/9#issuecomment-7196897416), issue-9; Building before manual coding |
| Material decision | [Session summary 7197318202](https://github.com/MBroholm/software-factory/issues/9#issuecomment-7197318202): owner clarifies missing README contents within approved documentation scope |
| Result and actual checks | [PR #10](https://github.com/MBroholm/software-factory/pull/10), head b84bfef4d438f7631f51045521ca59c207490d2f; two documentation files, ten relative links/anchors and whitespace/scope checks reported in PR; live health checks were not run for the documentation task |
| Failure and intervention | Tracking 133 safely held when PR appeared during no-work reads; owner paused, manually imported reviewed fix, recovered and resumed. [Race validation](tracking-race-validation.md) and [PR #11](https://github.com/MBroholm/software-factory/pull/11) retain failure, synthetic regression checks, exact version/mapping verification and limits |
| Real QA | Exactly one [result marker 7198327427](https://github.com/MBroholm/software-factory/issues/9#issuecomment-7198327427), 16:58:22 UTC; QA label at 16:58:23, Building removed at 16:58:24 |
| Owner acceptance and real Done | MBroholm merged PR #10 at 17:01:15 UTC, merge 59977d3c13e991af1cb3416cbba8b788de41f846; Done at 17:01:22 while issue remains open. Successful production trigger execution 191/version 6dcd3b8e overlaps this transition; later observed singleton idle |

This is a real approved task and owner-accepted result, with a demonstrated operational
Building -> Your QA -> Done path. It includes a failure and manual recovery; it is not described
as an uninterrupted run. Successful per-node QA/Done traces were not captured by the filtered
collector; owner observations, public events and retained Done execution metadata establish the
recorded outcome. Three additional genuine runs remain required. Bootstrap fix PR #11 is not
counted as an extra factory-task run.

## Supporting validation — fixtures and component evidence

| Evidence | What it establishes / limit |
|---|---|
| [Gemini evaluation](gemini-evaluation.md), [v3 owner review](gemini-v3-review.md), [local failed trials](ollama-evaluation.md) | Actual provider decision/quality, server access and historical failures. Version-specific prompt results retained; no invented hosted memory/cold-load measurements. |
| [Refinement native results](refinement-native-results.json), [scheduled results](refinement-scheduled-results.json) | Synthetic source/retry/failure/unchanged behavior and original scheduled entry mapped to real issue exercises. Fixtures are not additional task runs. |
| [Reservation native](reservation-native-results.json), [fault](reservation-fault-results.json), [scheduled](reservation-scheduled-results.json) | Real reservation plus synthetic fault/queue/restart/schedule coverage, with source/instance distinctions. |
| [Review validation](review-validation.md), [native results](review-native-results.json) | Synthetic open/merged/closed-unmerged/closed-issue/rework/ambiguous cases and original 60-second scheduled QA/unchanged polls; T034 real owner decision recorded separately. |
| [Guard coverage](guard-validation.md), [US4 results](us4-guard-results.json) | All three finished graphs: valid/no-work release, invalid/unconfirmed acquisition, failure holds, unknown release, ownership loss, three crashes and cross-workflow held polls. Earlier skeleton evidence retained with clear scope. |
| [Recovery validation](recovery-validation.md), [actual results](us4-recovery-results.json) | Explicit pause/drain/inspect/repair/reset/resume for simulated outage, partial label and unknown POST; stopped-volume restore into network-disabled clone, exact hashes/state and disposable encrypted-credential round trip. |
| [Acceptance ledger](acceptance.md) | T029 consolidated matrix, tested fingerprints, retained failures, current verified operational versions and real QA/Done evidence. Three more final-project runs and unaudited credential scopes remain explicit. |

## Evidence portability audit

The [2026-11-26 audit](local-evidence-audit.md) maps local references to committed records
and documents remaining provenance limits. Model comparison outputs and the tracking incident
now have sanitized extracts. Private traces, environment files and backups are supporting
operator records; their availability is not assumed for review of this index.

## Reproduction and boundaries

[Architecture](../docs/architecture.md), [operations](../docs/operations.md),
[permissions](../docs/permissions.md), [review](../docs/review.md) and the
[current test guide](../factory/tests/README.md) identify supported operation.
The [earlier quickstart](https://github.com/MBroholm/software-factory/blob/7662d27df8bd2aeb7c5ebc14c87c8b129d9cd691/specs/001-basic-a-factory/quickstart.md) is historical;
the former manual-coding and US4 test-guide files were retired. Use actual source/imported hashes and environment in each
record. Reuse valid unchanged-source evidence; rerun only missing/change-affected checks.

Raw traces, fixture state, environment files, API keys and backups stay private/ignored. Public
results contain whitelisted observations and links. Operational adoption requires owner PR
review/manual import of matching reviewed JSON; no automated test substitutes for it. The
stopped restore clone and inactive test workflows process no ordinary factory tasks.

## Basic B implementation increment

[Setup, Foundation and US1 validation](basic-b-us1-validation.md) records local runner/generated-
graph checks and read-only n8n VM parameter checks for T001–T020, with
[source fingerprints](basic-b-us1-sources.json). This is fake-adapter implementation evidence,
not operational adoption or an additional genuine factory run. Later Basic B acceptance remains open.

[US2 question/answer validation](basic-b-us2-validation.md) records the next increment's durable
answer authorization, Waiting release, scoped continuation/partial-work preservation and priority
checks, with [source fingerprints](basic-b-us2-sources.json). US1 commit `46bb2c7` is pushed;
US2 fixture evidence adds no real-run or operational-adoption claim.

- [Basic B US3 recovery/cancellation/retry validation](basic-b-us3-validation.md): local/fake and synthetic native checks; real Ubuntu deadline, provisioning/adoption and genuine Basic B evidence remain pending.

- [Basic B US4 local review and adoption-boundary validation](basic-b-us4-validation.md): exact v2/historical review, explicit manual QA rework, 14 fake-adapter graph scenarios and remaining adoption gates; source fingerprints in `basic-b-us4-sources.json`. No new genuine factory run.

- [Basic B integrated validation](basic-b-validation.md) and [machine-readable results](basic-b-results.json): T039–T040 local/native tooling, exact fixture-copy mappings, retained failures and pending scheduled/provisioned checks. [Adoption preparation](basic-b-adoption.md) records four source fingerprints and uncompleted owner gates. No additional genuine run.

- [First operational Basic B run](basic-b-real-run.md): issue #13 reached automatic PR #14 and owner merge after an audited credential recovery. Three of five genuine project runs are now recorded.

- [Second operational Basic B run](basic-b-real-run.md#second-operational-basic-b-run): issue #15 incorporated owner feedback, then reached automatic PR #16, owner merge, and Done. Four of five genuine runs are recorded.

- [Third operational Basic B run](basic-b-real-run.md#third-operational-basic-b-run). Issue #19 reached automatic PR #20, owner merge, and Done. Five genuine runs are recorded.

## Submission documentation — 2026-12-17

The owner confirms that the English report has been submitted. Its Markdown
source is [docs/report.md](../docs/report.md); see [submission status and retained
limitations](../docs/submission-checklist.md). No submission receipt or uploaded
file was independently inspected.
The superseded 8 December report and its renderer/PDF were removed during
[submission cleanup](submission-cleanup-20261217.md). Original dated run evidence
remains; the report makes no new live verification claim. A five-page PDF was
generated and visually checked locally under ignored `output/pdf/`. Preserve
the report source rather than revising it to describe subsequent development.

- [Issue #54 / PR #67 save/resume completion, 2026-12-17](issue-54-save-resume-completion-20261217.json):
  one genuine task across three attempts; 623 final checks, exact-head owner merge,
  Done/Flagged and owner-reported browser acceptance; both factory failures preserved.

## Coding token usage sample

[Retained coding usage for #57–59](coding-token-usage-20261217.json) records
Codex-reported input/output counters for four coding attempts across three tasks,
including #58 QA rework. Each retained log hash matches its protected supervisor
receipt and its attempt maps to the recorded task. This excludes refinement and
interactive development; repeated/cached context and subscription billing remain
separate concepts. No cost per task or complete project total is inferred.
