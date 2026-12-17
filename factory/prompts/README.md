# Factory prompts

- `coding-agent.md`: fixed coding instructions. The executor appends the approved
  task JSON and passes the result to Codex through standard input. Native model
  verification reads the same file.
- `refinement.md`: refinement instructions, already stored here. The workflow
  builder combines these with `factory/templates/task.md` and the refinement
  schema. Small transport/layout instructions remain in
  `factory/scripts/refinement-runtime.cjs`.

Edit these source files for developer changes. Coding prompt changes require a
runner image rebuild/redeployment and fresh readiness verification: prompt bytes
are included in the executor package identity. Refinement changes require running
`node factory/scripts/build-refine.cjs`, checking the generated workflow and owner
manual import. Local edits do not change the running deployment.

## Checks and boundaries

For coding prompt changes, run the executor unit suite with the locked runner
Python dependencies installed:

```sh
python -m unittest discover -s factory/executor/tests
```

For refinement changes, regenerate and verify the workflow, then run its fixtures:

```sh
node factory/scripts/build-refine.cjs
node factory/scripts/build-refine.cjs --check
node factory/tests/check-refinement.cjs
```

Schemas remain in `factory/runner/schemas/agent-result.json` (coding) and
`factory/templates/refinement.schema.json` (refinement). The task layout remains
in `factory/templates/task.md`. Codex supplies built-in agent instructions;
`factory/containers/agent_launcher.py` supplies runtime settings and disables
loading user configuration/repository rules. These are separate from the main
prompt prose. Approved task content remains dynamic.

The 2026-12-15 extraction was deployed through the owner-authorized Compose rebuild,
full native qualification and resume. Installed prompt/loader hashes matched and
all four fresh workflow polls passed. See `evidence/maintenance/adoption-2026-12-15.md`. Future
changes follow the [maintenance update procedure](../../docs/operations.md);
preserve existing volumes and history.


The QA-feedback extension adds a coding instruction for `review.feedback`:
continue the supplied workspace, apply the captured approved corrections, preserve
the task constraints and ask a structured question if scope conflicts. This later
prompt change was adopted separately on 2026-12-16 with full native qualification.
See `docs/qa-feedback.md` and `evidence/qa-feedback-adoption-2026-12-16.json`.
