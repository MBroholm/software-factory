# Software Factory

**Latest recorded product completions, 17 December:** [#57–59 / PRs #70–72](../evidence/issues-57-59-completion-20261217.json)
reached owner merge and Done. #58 demonstrated same-PR desktop-layout rework;
final verified heads match all three merges. This is task evidence, not a fresh
runtime health or unattended-reliability claim.

**Gemini fallback adopted — 2026-12-16:** bounded fallback and checked Ideas
return are deployed after owner-authorized rebuild, existing-ID Refine import,
qualification/resume and successful fresh polls. See `../docs/gemini-fallback.md`.
Live fallback provider access/quality remain unobserved.

**QA feedback adopted — 2026-12-16:** owner issue comments plus fresh Approved
authorization continue the same branch and PR. Rebuild, existing-ID imports, full
native qualification and resume passed under explicit owner authorization. See
`../docs/qa-feedback.md` and `evidence/qa-feedback-adoption-2026-12-16.json`. Issue #42 / PR #43 later demonstrated a QA revision with supervised publication
recovery; see `evidence/qa-feedback-recovery-2026-12-16.json`. Owner visual QA and
merge remain; older observations below retain their dates.

Root `compose.yml` builds the factory images and runs n8n, the combined runner and
model gateway. Agent/verifier image jobs prepare task images; initialization
creates missing settings once in persistent volumes. There is one factory codebase. Docker job management lives inside the runner;
`factory/executor/` is now an internal module. See
[consolidation adoption status](../evidence/maintenance/adopt-combined-runner.md) before upgrading.

Start with [the setup walkthrough](../docs/compose-setup.md). After the one-time
rootless Docker/dependency/storage prerequisites and owner `.env` inputs:

```sh
docker --context factory-isolated compose up -d --build
```

n8n keeps its own settings/credentials/history volume; factory keys, configuration,
ledgers and output history use another named volume. Quota-backed task workspaces
remain on the host. An update preserves stores and never migrates retired state.

Verifier and gateway now have explicit build inputs instead of inheriting all
runner source. The verifier retains offline Docker/Compose tools and tests the
mounted checkout. The owner adopted these image inputs on 2026-12-13;
see [image inputs](../docs/compose-setup.md#image-build-inputs).

For ordinary work, read [one task and its owner decisions](../docs/architecture.md#follow-one-task):
review refinement, grant task approval, answer questions if needed, then review
the verified PR and decide on merge. Runtime pause/resume does not approve a task.

Owner commands (`inspect` now explains observed blockers; add `--json` for data):

```sh
python3 factory/scripts/manage.py status
python3 factory/scripts/manage.py inspect
python3 factory/scripts/manage.py pause
python3 factory/scripts/manage.py stop
```

Regular pause unpublishes/drains the workflows and pauses the idle runner. Use
`pause --plan` to preview. `resume` previews, and `resume --apply` restores the
previously active workflow subset using current saved versions after validation.
The preview lists publication targets; reviewed imports while paused need no
receipt retirement. This simpler contract was adopted on 2026-12-14, with
installed-source/publication and fresh-poll readback.
Initial workflow import/publishing,
native qualification, task approval and merge remain explicit owner actions. Startup alone does not grant ordinary task admission.
Use `manage.py recover-task --help` for narrow owner recovery procedures. The two
failed-task cases and `refinement-lease` case were adopted on 2026-12-13.
No live recovery was exercised by deployment. See
[targeted recovery](../docs/operations.md#targeted-failed-task-recovery); the command
verifies by default and is not a general retry. Do not use `down -v` to update or
troubleshoot the factory.

## Editing model prompts

The main prompt sources are [coding-agent.md](prompts/coding-agent.md) and
[refinement.md](prompts/refinement.md). See the [prompt editing guide](prompts/README.md)
for assembly, checks and adoption steps. The coding prompt extraction was deployed
and fully native-qualified on 2026-12-15; see `evidence/maintenance/adoption-2026-12-15.md`. Editing
these files alone does not update the running factory.

## Development checks

```sh
python3 factory/tests/run.py
```

See [the test guide](tests/README.md) for dependencies, included offline checks and
separate native probes. The same full regression suite runs in the isolated task
verifier for every task. Product discovery covers Python `product/tests/test*.py`
and named Node `product/**/*.test.js`, `.test.cjs`, `.test.mjs` tests; it does not
automatically run arbitrary package scripts or browser QA. Missing supported
product tests are reported explicitly; existing
test or `.github/` changes are flagged. The previous task-specific verifier and
host-generated runtime/image setup scripts are removed.

Maintain workflow JSON through the four `factory/scripts/build-*.cjs` generators,
including node notes following [authoring guidance](AGENTS.md). Generator `--check`
commands are included in the unified test suite. Private inputs, mapped outputs and
local probe receipts stay under ignored `factory/local/`; they are not Docker build
inputs. Runtime identity/settings now live in volumes, not a local pointer file.

The combined runner completed product issues #36/PR #37 and #38/PR #39 through
owner merge and Done after supervised recovery. Their independent verifier ran
factory checks but did not yet discover Node game tests. Node discovery and
JavaScript test warnings were subsequently corrected and adopted with separate
positive/negative native checks. Issue #29/PR #30 is earlier separate-executor
volume-based evidence; #23/PR #24 belongs to the retired deployment. See
[the dated handoff](../evidence/session-handoff.md) and
[verification evidence](../evidence/node-product-verification.json).

The [submission checklist](../docs/simplification-plan.md) records cleanup,
reporting and remaining limitations. The [English report](../docs/report.md) is the
editable submission draft. Successful checks and merged tasks do not establish
unattended reliability.

Released jobs clean up automatically: stopped containers promptly, bundles/logs
after seven days. Active/unresolved work, questions, compact history and Git
candidates stay protected. `python3 factory/scripts/manage.py cleanup` shows a
short read-only storage preview; add `--verbose` for details. See
[retention instructions](../docs/operations.md#automatic-job-cleanup) for adoption
and optional early manual expiry.

## Qualification reuse — adopted (2026-12-14)

Qualify can reuse an existing exact owner-accepted collection with matching private
inputs, preserving timestamps and making no new model calls. Legacy evidence needs
one full run. Pause/drain and normal resume gates remain. See [operations](../docs/operations.md#qualification-reuse--adopted-2026-12-14)
for the verified full-then-reuse deployment trial; no workflow import is needed.


For the owner's current canvas-comprehension work, see the
[workflow reading/review guide](../docs/workflow-review.md). The new purpose bands
and Track's three removed copy nodes were imported on 2026-12-15 under the owner's
explicit authorization. Existing workflow IDs were preserved; fresh polls passed.


The remaining local workflow review is complete: `evidence/maintenance/collect-other-paths.md`
explains question/failure/closure responsibilities, and `evidence/maintenance/refine-empty-poll.md`
explains the read-only empty discovery exit. These changes were adopted on
2026-12-15, including live verification of empty Refine without guard updates.
See `evidence/maintenance/adoption-2026-12-15.md`. Further visual feedback can follow when convenient.


The completed-task shutdown correction was adopted on 2026-12-16; see
`../evidence/maintenance/completed-task-restart.md` for paused-admission versus completion
publication behavior and adoption evidence. No workflow import was required.
