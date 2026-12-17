# Candidate evidence size correction — 2026-12-17

Subsequent #54 retry confirms the corrected worker is installed and compact
candidate evidence was stored successfully. The original implementation record
below describes the first failure. Issue #54 “Save and resume a game locally”
stopped after the agent completed, while the worker tried to save candidate
evidence. Independent verification did not start and nothing was pushed. The
attempt stopped and released safely with its candidate/partial work retained.
See `evidence/issue-54-candidate-evidence-limit-20261217.json`.

## One task through the change

The worker already stores an immutable baseline row before launching the agent.
After the agent stops, trusted Git plumbing validates its bundle and fixes an
exact candidate commit, tree and content hash. The full in-memory candidate has
both file inventories for verification and an import receipt with another copy
of the candidate inventory. Writing all three inventories into one ledger event
made the entry exceed the existing 256 KiB evidence ceiling as the repository grew.

For #54 the baseline inventory has 613 entries / 86,985 bytes and the candidate
has 615 entries / 87,262 bytes. The reconstructed event is at least 263,202 bytes,
above 262,144, even before a few small artifact fields. This is serialized
bookkeeping duplication, not a Node heap failure or a failed gameplay check.

`candidate_evidence` in `factory/runner/factory_runner/worker.py` now persists:

- One complete candidate manifest, its content hash, commit/tree identity and
  the stopped-agent proof used by existing publication checks.
- The existing immutable baseline event identity and baseline manifest hash.
- Import receipt metadata (bundle hash and counts); its manifest is already the
  complete candidate manifest, and equality is checked before compacting it.
- Existing source artifact, snapshot and partial-work references.

The full candidate remains unchanged in memory for independent verification.
Publication still requires an exact normally stopped agent, passing verification,
matching candidate/hash and normal GitHub readbacks. Readers of older full records
continue using the same identity/proof fields. No history is rewritten/deleted,
no limit is raised, and no new service, table, migration or operating mode is added.
The simpler option is to stop repeating already-retained data, rather than grow
an unrelated network/body/evidence ceiling.

## Checks

A real Git/SQLite worker regression with fake execution and push adapters creates
a large candidate whose duplicated
representation exceeds 256 KiB, then verifies and publishes its exact candidate
using compact evidence. The original size limit still rejects the duplicated
record. Existing baseline/hash references and publication proofs remain checked;
a conflicting import manifest is refused. The complete runner suite checks the
remaining admission, source, broker, verification, release and recovery paths.
All 16 focused worker tests and all 305 runner tests passed. See the dated
evidence for test identities and source hashes.

## Adoption and retry

This changes trusted runner code. Adopt through normal idle maintenance:
pause/drain, rebuild runner images, qualify, preview resume and explicitly resume.
No workflow graph changed, so no workflow import is required. Existing failed
records remain untouched.

After deployment and owner review, #54 can use a normal Stuck → Approved retry.
The task scope is unchanged and retained work/baseline are preserved. The fix is
in the trusted running worker, so it does not depend on inserting a repository
test repair into the old checkout as #53 did. No label change, task approval,
retry or operational deployment was performed during this implementation.

The later retry reached verification and failed separately in the refinement
harness. Its retained checkout now needs the additional explicitly approved test
repair in `docs/refinement-harness-memory.md`; the normal retry guidance above
applies only to the trusted-worker correction in isolation.


### #54 recovery completed — 2026-12-17

Issue #54 / PR #67 is complete: owner merged verified head
`e750300f4cc759a048672366ecea34593b021e4a` as
`8e8a3c3776460c15cd23f44b31b13fd882fdf9b7` on 2026-12-17 at 12:19:31 UTC.
The final attempt passed 623 checks; Done and retained Flagged were read back.
The owner reported successful real-browser testing; the assistant did not repeat
that browser acceptance. This is one genuine task across three attempts, including
the preserved evidence-size and intermittent harness OOM failures. The new
refinement captured owner repair comment 7805298298 and received fresh approval.
The final harness matches main's exact reviewed patch. See
`evidence/issue-54-save-resume-completion-20261217.json`.

Earlier retry instructions describe the recovery sequence and are no longer
pending adoption for #54.
