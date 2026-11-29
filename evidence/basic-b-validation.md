# Basic B integrated validation

Source baseline: US4 commit `ff14865` on `002-basic-b-us1`, plus validation tooling recorded
by SHA-256 in `basic-b-results.json`. Date: 2026-11-27. Local Fedora Linux 45, Node v24.19.0, Python 3.15.2,
Git 2.56.1. Native checks use the designated `factory-guard-test` n8n 2.48.8 container after
read-only image/loopback port verification. No workflow import, service provisioning,
operational activation, actual model call or genuine factory task occurred.

## Actual checks

- Runner suite: 81 discovered, 80 passed, one opt-in real Ubuntu elapsed deadline test skipped.
- All four generators: passed source consistency checks.
- Basic B packaging: four inactive copies generated and byte-checked with synthetic mappings;
  missing/unknown/operational targets rejected. Private hashes/exact node deltas are under
  ignored `factory/local/basic-b-test/manifest.json`; live isolation remains unverified.
- Retained policies: 35 refinement, 19 historical reservation and 25 tracking groups passed.
- Generated US1–US4 graphs: 14 scenarios passed using real temporary SQLite/ASGI API and fake
  GitHub/agent/service adapters. Separate question/review protocol assertions passed.
- Final combined command: passed all local checks and 14 combined graph scenarios.
- Native VM: 583 reserve + 621 collect + 324 track + 171 refine = 1,699 checks.
  Actual core waits were 10,009 ms and 30,000 ms; cancellation completed in 502 ms.
  The isolated container production concurrency limit was verified as 1.
  Synthetic contexts and core timers establish no scheduled workflow/credential behavior.

## Coverage and pending acceptance

| Criterion | Local evidence | Remaining acceptance |
| --- | --- | --- |
| SC-001 | Approved async fixture to exact result PR/QA | Genuine owner task/automated PR/acceptance (T044) |
| SC-002 | Question/answer/context and invalid/replayed answer fixtures | Scheduled isolated cycle |
| SC-003 | Duplicate/lost writes, restart, slot and effect holds | Scheduled outages, actual host/user manager restart |
| SC-004 | Failure/retry/deadline policy and fake process fixtures | Elapsed Ubuntu deadline passed in isolation; scheduled faults remain open |
| SC-005 | Closure/cancellation/stopped-proof fixtures | Scheduled real process/effect observation |
| SC-006 | Versioned input/result/manual-review fixtures and adoption record | Owner review/manual import and real evidence |
| SC-007 | Waiting/Stuck/QA release and answer/retry priority fixtures | Scheduled isolated queue exercise |

The full quickstart edge-case matrix is retained in `basic-b-results.json`; each row separates
local coverage from unrun scheduled/provisioned acceptance. The local backup suite rehearsed
coherent restore, stale restore refusal, active-slot refusal and retained pause/history.
Diagnostic canary sanitization and publication allowlists have local tests, not a scheduled
secret-canary result. No private material is published.

## Failures retained

The first sandboxed combined invocation timed out spawning the Python bridge. Approved execution
outside the sandbox passed the graph cases. The initial documentation check incorrectly required
`notes` on sticky notes; it now checks their content. The initial Wait check treated an expression
as a numeric constant; it now evaluates the real Wait node in VM contexts at 10 and 30 seconds.
These are validation-tool failures, not failed live factory runs.

## Remaining boundaries

T041 passed with local/native checks, isolated scheduled fake HTTP and fault
fixtures, scratch backup/restore, and separate Ubuntu runner restart tests. T042 passed with the isolated real Codex
smoke, private reachability and bearer rejection, and elapsed Ubuntu deadline.
T044 requires owner review/manual matching import, Basic A pause/drain/manual
execution reconciliation and a genuine operational task. See `basic-b-adoption.md`.
Basic A evidence and the
five-genuine-run project requirement are unchanged. No extension hooks are registered.

## Isolated scheduled idle check

All four workflows were imported inactive into the designated n8n instance with a
separate table, test repository, and authenticated private runner endpoint. The first
scheduled sweep passed refine (1713), collect (1714), and track (1715). Reserve (1716)
failed at Validate continuation queue because n8n requires an object in the item JSON
field. The guard held. The generator now validates both queue arrays and wraps each in
an object. Focused empty, populated, and malformed response checks passed.

After verified drain and a guard release tied to execution 1716, the second scheduled
sweep passed refine (1717), collect (1718), track (1719), and reserve (1720) with an
empty test repository. The workflows were deactivated and the guard read back idle.
These results verify idle scheduling and integration; they do not exercise a real
coding attempt or the scheduled fault matrix. The reserve generator fix changes its
artifact fingerprint and needs renewed review before operational import.

The isolated Ubuntu real elapsed systemd test passed both tests. The transient
shell and sleep descendant cgroup stopped after 1795.919 seconds (1801-second
assertion limit including observation tolerance). This validates the exercised
transient unit policy; the scheduled end-to-end Codex result remains separate.

## Isolated real Codex smoke

Owner-approved test issue [#2](https://github.com/MBroholm/software-factory-test/issues/2)
completed with scheduled reserve execution 1740 and collect execution 1741. The runner
committed the retained verified worktree change and pushed
`707a79185ce174410f89b93fc8d3a30aa926f468`. Collection opened exactly one
[review PR #3](https://github.com/MBroholm/software-factory-test/pull/3) and set Your QA.
PR readback showed only the requested one-line marker file. The n8n guard and runner
slot were verified idle (generation 5) and test schedules deactivated.

Earlier owner-approved attempts exercised missing Codex tool prerequisites, the
commit requirement, the legacy non-issued push recovery and sandbox read-only linked
Git metadata. Their evidence and the retained work were preserved. This is an isolated
acceptance smoke and adds no operational project run.

Owner `MBroholm` merged isolated PR #3 at the verified head. The next isolated
tracking poll (execution 1743) succeeded and issue #2 read back with the sole
managed label Done. The issue itself remains open. All isolated schedules were
inactive and the guard was idle after observation. This completes the isolated
smoke and owner-review loop. It does not establish the full scheduled fault
matrix, operational adoption, or a genuine operational project run.

## Isolated outage and recovery rehearsal

The runner service was stopped temporarily with only the isolated collector scheduled.
Execution 1744 failed at Read runner slot and kept its guard held. The collector was
deactivated, the service restarted, and the runner slot was observed empty. After
checking for running and waiting executions, the guard tied to 1744 was released and
read back idle. No test issue or runner reservation was created in this exercise.

The Ubuntu backup/restore rehearsal used a disposable ledger and checkout/work
directories under the isolated account. Restore rejected overwrite, restored both
markers to their original scratch paths, and left the scratch ledger paused. The
temporary fixture and backup were removed. No live state was restored.

The focused local recovery graph run passed three scenarios. It injected a synthetic
secret into the worker failure reason and verified that the collector's simulated
GitHub failure comment included the redaction marker and excluded the canary. A separate scheduled n8n canary check is recorded below.

## Scheduled redaction check

Isolated n8n execution 1745 ran the generated Plan collection node on the normal
workflow schedule with synthetic read results and a fake API key in the failure
reason. The assertion observed the redaction marker and no canary in the
planned failure comment. The fixture had no credentials or HTTP nodes and did
not post to GitHub. A separate local graph check exercised simulated publication.
The temporary scheduled workflow was deactivated and deleted after verification.

The updated exports passed a fresh combined run after the receipt fixes and
strict item-shape checks: 14 generated graph scenarios, 1,699 native n8n 2.48.8
checks, isolated production concurrency set to 1, 10,011 ms and 30,008 ms
non-durable core waits, and 503 ms cancellation. The VM run used synthetic
inputs and did not execute scheduled workflows.

Isolated n8n execution 1746 ran seven generated collection decisions on schedule
with captured synthetic inputs. It passed new and existing PR, question, and
failure cases, plus closed issue cancellation. The workflow had only a schedule
and a Code node and was deactivated and deleted after readback. This exercised
scheduled policy decisions. Executing their effects against fake external
adapters on the full scheduled graphs remains open.

The full reserve and collect graphs ran on the isolated n8n scheduler against a
loopback HTTP simulator (1747 and 1748). Both completed with an empty simulated
runner slot and issue queue. The simulator saw GET only: slot, questions, retries,
issues and issue events. Workflow guard writes used the dedicated test Data Table,
which read back idle. Both credential-free imports were deactivated and deleted.
The simulator used a bounded loopback listener and published no ports. Scheduled
nonempty state-changing fault scenarios still remain open.

The full stopped-failure collection path passed on the isolated scheduler
(execution 1749). Its loopback replay matched all 17 HTTP requests by method,
path and JSON body, including the failure comment, label transition to Stuck,
effect confirmations, and reservation release. The real n8n test guard read back
idle. The temporary workflow was removed and the listener closed. External
mutations were simulated; this was not a GitHub or runner-ledger write.

Five further full collector replays passed in isolated n8n, using a temporary
10-second test schedule and the dedicated guard: new PR (1750), existing PR
reconciliation (1751), new question (1752), existing question reconciliation
(1753), and closed issue cancellation (1754). Across 92 HTTP requests the loopback
server checked method, path, body and order. The reconciliations omitted duplicate
creation and the cancellation followed its own release path. The guard read back
idle and the fixture workflow was deleted. This is scheduled HTTP replay evidence,
with no live GitHub mutations or worker dispatch.

Five full reservation replays passed in isolated n8n on a temporary 10-second
schedule: initial approval (1755), answer (1756), retry (1757), occupied runner
slot (1758), and empty candidate queue (1759). The loopback server matched 69
requests by method, path, body and order. The first three accepted a simulated
dispatch, while the last two made no start request. The temporary workflow was
deactivated and deleted, and the real test guard read back idle. Worker process
restart and duplicate-dispatch behavior remain separately assessed.

## Ubuntu controller restart and duplicate dispatch

A disposable SQLite ledger tracked a real Ubuntu user-systemd transient unit with
a shell and sleep descendant. After the first controller process exited, a fresh
process reopened the ledger, observed the same live invocation, preserved its
original deadline, and refused a duplicate dispatch. After natural unit exit it
recorded a terminal Stuck result with empty-cgroup proof for the same invocation.
The fixture cleaned up its unit and files. It did not restart the NAS or use the
live test runner ledger. The separate Ubuntu runner suite passed 82 tests with
one elapsed test skipped there and run separately. Its first upload omitted the
reviewed schema and unit templates, which were included in the successful rerun.

Scheduled protocol requests were checked against loopback responses; runner fault
semantics were checked separately with disposable ledgers. A NAS reboot, real
GitHub outages, and an operational run were not exercised.

## Phase 8 convergence validation

The working tree based on `9149de1` passed 89 runner tests with one opt-in
Ubuntu deadline test skipped. All four workflow generators passed consistency
checks after rebuilding the three exports that embed the changed collection
source. The first combined check stopped on stale generated exports. After
the rebuild, 14 generated workflow scenarios and 1,699 n8n 2.48.8 VM checks
passed. A separate local rerun passed all 15 generated workflow scenarios
with the added closure-at-PR-recheck regression. The core waits took 10,010 ms
and 30,008 ms, and cancellation took
502 ms. The VM used synthetic contexts on the isolated container.

The linked question and continuation scenario ran on the isolated n8n
scheduler in executions 1760–1767. Eight temporary workflow copies made 106
ordered HTTP calls to a credential-free container-loopback simulator. The
sequence reserved the original attempt, posted one question, released Waiting,
persisted a matching owner answer before Approved, reserved a distinct
continuation ahead of an ordinary task, skipped reserve while occupied, and
collected one QA result. The simulator matched each request method, path and
body against the local graph trace. The isolated Data Table guard was idle
after each execution, and all eight fixture copies were removed. The scheduler
replayed recorded runner responses. A separate local graph run used real
temporary SQLite/API state to verify answer consumption, the new attempt's
payload, and the absence of duplicate question publication.

Scheduled fault executions 1768–1777 matched another 161 ordered loopback
requests. Execution 1769 lost the PR create response after the simulated
write. Execution 1770 reconciled that exact PR, omitted a second create, and
released to QA. Execution 1772 observed closure between PR intent and create,
issued no create, and held the guard. Both expected failures were verified
against their own execution IDs before an isolated guard reset after drain.
Executions 1773–1777 exercised stopped failure, Stuck release, and a distinct
owner-authorized retry through QA. The initial fault harness launch found
the earlier listener still bound, before any workflow import. The rerun
used a fresh loopback port and closed its listener after the final request.
All ten fixture copies were removed and the test guard read back idle.

The acceptance matrix in `basic-b-results.json` records the scope and
remaining gaps for each exercise. In particular, end-to-end scheduled faults
with actual worker interruption, an in-flight external push or PR write, and
the real timeout-to-Stuck retry chain have no linked acceptance receipt.
The fifth genuine run subsequently completed after the Phase 8 rollout.
See the [operational run record](basic-b-real-run.md#third-operational-basic-b-run).

## Phase 9 convergence validation

The working tree based on `e84872c0049e08c3e4f99b2541a8bc0ba0634249` passed
all four workflow generator checks, 17 generated graph scenarios using SQLite
and fake external effects, and 1,804 synthetic expression and pagination checks
on the isolated n8n 2.48.8 VM. The 10- and 30-second native waits took 10,010
and 30,008 ms. The Python 3.15.2 runner suite passed 89 of 90 tests with the
opt-in Ubuntu elapsed deadline skipped. The first local graph run timed out in
the sandbox's Python bridge. The outside-sandbox check then found Refine retained
its old held output. After the generator was updated to use the shared guard
report, the full native command passed.

| Scheduled exercise | Execution | Observed outcome |
| --- | --- | --- |
| Track read recovery | 1780 | Issue #17 discovered on page two. A 502 followed by 200 on the exact issue GET allowed the simulated Done transition and final readback. One POST and one DELETE. Guard released. |
| Track read exhaustion | 1781 | Exactly two 502s on the issue GET. Sanitized HTTP status at the response validation node, no mutations, guard retained for issue #17. |
| Refine, Reserve, Track and Collect while held | 1782–1785 | Each stopped at Report existing hold with `skipped_held`, `work_completed: false`, issue #17, execution 1781 and its private API lookup. No HTTP calls from the skipped executions. Exact guard row retained through all four. |

The six temporary copies used a five-second schedule, the separate Basic B test
Data Table, and a credential-free HTTP listener bound to loopback inside
`factory-guard-test`. Only schedule, table reference and HTTP origins/auth
were changed from source. The fixture did not contact GitHub or a runner.
The local SQLite graph additionally proved that a separately occupied runner
slot survives the skip. The first scheduled attempt recovered the read (1778)
but reused the resulting Done state in the exhaustion scenario, so that
scenario ran as no-work. Both copies were removed. The passing rerun used
independent issue state. After drain, the isolated guard was reset against the
exact holding execution and all six temporary workflows were removed.

The same-PR handoff example emitted the expected fresh approval and sole exact
PR baseline using synthetic GitHub snapshots. The review fixtures validated
tracking of that same PR. The upgrade procedure was checked by building the
runner wheel with the existing locked environment, installing it in a scratch
directory, loading its CLI and regenerating and checking four inactive mapped
copies. Operational import and a service upgrade were outside this fixture.
The PR #20 regression verified the authoritative branch and pushed SHA, retained
pre-commit worktree wording in check provenance and matched an older journaled
body byte for byte.

T049 and T055 remained open at the initial Phase 9 checkpoint. The existing isolated Ubuntu user manager was shown
as lingering, but direct SSH for `factory-test` was refused and host-side
account switching requires interactive authentication. The scheduled n8n-only
fixture could run independently. It could not link a real worker interruption,
an in-flight external-write/cancellation race, or an elapsed timeout through
Stuck and a fresh authorized retry. Earlier replay and separately observed
runner timing remain recorded above and in the matrix.

### Linked scheduled worker acceptance after access was restored

The temporary restricted SSH key restored access to the existing isolated
Ubuntu account. The configured test runner targeted `software-factory-test`
and its own database and work root. Its slot was empty and unheld and there
were no running attempt units. The fixtures used disposable ledgers and
transient user units under that account. The reviewed runner's Worker,
Reconciler, API, and ledger were exercised with fake Codex, Git and GitHub
adapters. The generated n8n copies used a 12-second schedule, the dedicated
isolated Data Table, and a credential-free container-loopback relay. The relay
forwarded runner requests to the disposable ASGI app over SSH and simulated
GitHub. Neither the configured runner ledger nor GitHub was written.

| Exercise | Scheduled executions | Observed outcome |
| --- | --- | --- |
| Real worker interruption | 1788–1789 | Active collection reported no work and left the worker's reservation in place. After SIGKILL, collection matched the original invocation and its empty cgroup, published one Stuck failure, confirmed state and released the same generation. The guard read back idle. |
| PR write acknowledgement lost across closure | 1790–1792 | A single PR POST reached the simulator with the exact pending intent. The issue closed while the response was in flight. The simulator retained the PR and dropped the response. After resetting the failed guard against execution 1790, collection recorded cancellation and read back stopped proof. Release was refused while the PR effect was pending. After exact body, branch, base and pushed SHA were checked and the original effect confirmed, collection released to Done with one PR and no result comment. |

The preliminary interruption fixture also passed (1786–1787) with a transient
shell process. The final interruption rerun and elapsed fixture used the real
runner Worker entry point. The preliminary elapsed process was stopped before
its deadline and is excluded from elapsed acceptance.

| Additional scheduled exercise | Executions | Observed outcome |
| --- | --- | --- |
| Accepted start with its HTTP acknowledgement dropped | 1793, 1795–1796 | A committed HTTP 202 started one real worker. After the guard was cleared against the failed execution, an exact replay returned 200 with the same invocation and deadline. Reserve did no queue work while the slot was occupied. Collection released only after the original worker was stopped and Stuck was confirmed. |
| Guard and slot independence during the elapsed run | 1797–1798 | Collect released the short guard while the cgroup was populated. Reserve observed the still-occupied slot before queue discovery. An exact start replay returned 200 without changing the invocation or deadline. |
| Unauthorised candidates | 1799–1801 | Non-owner issue was skipped. Edited source and attempted use of derived authorization for initial approval stopped before reservation. No writes were issued, no attempt ran and the isolated guard was reset only after the expected failed executions were drained. |

Host evidence used Python 3.14.4 and Ubuntu systemd 259.9. While active, the
elapsed unit reported `RuntimeMaxSec=1795s`, `TimeoutStopSec=5s`, and
`KillMode=control-group`. Its populated cgroup contained the actual Worker
entry point, a shell and a sleep descendant.

The shortened deadline rehearsal (1802–1804) exercised the Stuck, retry
priority, and cleanup sequence with a 3.103-second systemd timeout. It was
used to validate the fixture before the full-duration check.

Scheduled negative answer cases (1805–1811) started from a real fixture
worker's published question and released Waiting state. Non-owner, unrelated
and stale replies did no work. Refine held edited and competing replies.
Changed scope routed to Ideas with no approved continuation. The ledger
recorded zero answer claims or subsequent attempts in these cases.

The linked question loop (1812–1816) used a single disposable ledger for both
real worker invocations. Collect published the question once and released
Waiting. Refine independently verified the marked owner reply and durably
claimed it before Approved. Reserve chose the continuation ahead of an older
ordinary approval and did no queue work while that continuation owned the
slot. The new worker's prompt contained the question context, exact answer and
approved acceptance criteria. The claim was consumed once by the new attempt.
Collect published one simulated PR, confirmed Your QA, and released the slot.

Collect also reconciled a lost result-comment response (1817–1818) and a lost
Building-label removal response (1820–1821). Each first execution left the
guard and runner slot held. After exact guard recovery, the next collection
verified the existing comment or already-completed QA state, issued no
duplicate write for the lost response, and released with one PR and one
result comment. The comment fixture queued an extra tick (1819) during
teardown. It failed at its runner read after the relay closed. The test
guard was reset against that exact drained execution and both inactive
copies were deleted. Later fixtures used a 25-second schedule and waited
for drain before closing the relay.

The full-duration systemd run measured **1795.037 seconds** from the
Worker process's monotonic start to exit and reported `Result=timeout`.
Collect (1822) observed the original invocation and empty cgroup, published
Stuck and released generation 1. With a fresh simulated owner approval,
Reserve (1823) selected the retry ahead of an older ordinary approval. It
started a distinct Worker invocation in generation 2 with the timed-out
attempt as predecessor and the prior stopped result still readable. The
fixture then stopped that retry and Collect (1824) confirmed its release.
The final slot and guard were empty and unheld.

T049 and T055 are complete. The linked evidence covers the scheduled Worker,
uncertain-write and cancellation, question and answer, elapsed timeout, and
release and priority scenarios. The matrix still identifies variants outside
these fixtures, including a host reboot and live GitHub rate-limit and outage
exercises. Final readback found no temporary workflows or fixture units and
the configured test runner slot remained empty. Both disposable runner
directories were removed after their evidence was captured.

## Phase 10 acceptance boundaries

Local validation used Fedora Linux 45, Python 3.15.2, Uvicorn 0.54.0,
Node 24.19.0 and Git 2.56.1. The tested worktree is based on
`e84872c0049e08c3e4f99b2541a8bc0ba0634249`; the exact tested runner, fixture
and generated workflow fingerprints are in [the results matrix](basic-b-results.json).

| Boundary | Observed result |
| --- | --- |
| Interrupted Reserve before Building, during the label transition, and before submission | All three cases kept the original slot and generation. The first two required owner receipt reconciliation. The last revalidated the confirmed Building and exact marker and dispatched the same attempt once. |
| Concurrent delivery and API exit before acceptance | An isolated API subprocess exited before committing the start. After restart, a competing reservation returned 409. Eight concurrent exact HTTP starts returned one 202 and seven 200 responses with one dispatch. |
| API exits before dispatch, after dispatch, and before result delivery | Before dispatch, committed acceptance led to stopped Stuck with zero launches. After dispatch, a lost acknowledgement retained the same invocation and stopped result with one launch. Lost result delivery replayed the original result and confirmed effects after restart. |
| Closure before PR or comment write | Tested the PR, result marker, question and failure comment gates. Each recorded cancellation and avoided the new publication. A separate lost in-flight PR response left the slot held until the exact receipt was confirmed. |
| Closure around QA, Waiting and Stuck | Pending effects with an exact sole remote label and confirmed effects remained in history alongside Done. Mixed labels remained unresolved and retained the slot. Track policy leaves exact pending labels available to Collect. |
| Conflicting Git worktree | The Worker used an actual temporary Git worktree. It retained the dirty file, recorded stopped Stuck, preserved the slot and made no model call. |
| Unknown landed push | An absent, divergent or ambiguous remote was rejected. The exact journaled SHA and branch were confirmed by read-only Git commands, with the stopped and cancelled result preserved. |

The runner suite passed 92 tests and skipped its opt-in elapsed test, which
has recorded Ubuntu evidence from Phase 9. All four generators matched their
inactive JSON and 31 local generated-graph scenarios passed. The designated
isolated n8n 2.48.8 container reported concurrency one and passed 2,575
synthetic VM parameter and pagination checks, plus core Wait checks.
No Phase 10 workflow was imported for these VM checks. The prior linked
scheduled and elapsed runs remain the evidence for Ubuntu supervision and
scheduler behavior. Host reboot, live GitHub rate-limit and outage variants,
and concurrent delivery through scheduled n8n remain unrun.

To repeat the local live API fixture, run
`factory/local/basic-b-venv/bin/python factory/runner/tests/live_attempt_boundaries.py`.
It binds an ephemeral loopback socket, uses disposable ledgers and fake
adapters, and stops and reaps the API subprocesses.

### Phase 11 isolated HTTP 429 exercise

The local generated Collect graph ran against the real runner ASGI handlers and a
disposable SQLite ledger on Fedora Linux 45 with Node 24.19.0, Python 3.15.2 and Git
2.56.1. The [machine-readable record](basic-b-results.json) identifies base revision
`e84872c0049e08c3e4f99b2541a8bc0ba0634249` and hashes the tested working-tree files.

The simulator applied one PR POST and returned HTTP 429 with `Retry-After`. Collect
reported an unconfirmed PR write, retained the pending intent and Building reservation,
and skipped the next poll while the guard remained held. After simulated owner guard
recovery, Collect first saw no PR and retained the reservation. Once the exact PR
became visible, Collect confirmed the original intent, moved the issue to Your QA and
released the reservation. The simulator counted one PR POST across all polls.

Run the fixture with `PYTHONPATH=factory/runner node factory/tests/basic-b-workflows.cjs --rate-limit`.
The exercise used simulated GitHub responses and no live or scheduled workflow execution.
