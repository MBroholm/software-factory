# Software Factory

Software Factory turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect runner results,
and track review and closure. A private single-slot runner supervises Codex.
The owner approves scope and decides what merges.

The clean-install design uses `docker --context factory-isolated compose up -d --build` with persistent
settings volumes. Follow [the setup guide](docs/compose-setup.md) for one-time host
prerequisites and owner n8n setup; existing deployments are not migrated.

The current source uses three long-running services: n8n, a combined runner and
model gateway. Agent and independent verifier containers run per task; setup
containers exit after preparation. Coding uses GPT-6.1-Sol low via ChatGPT sign-in;
refinement uses Gemini. The runner holds GitHub credentials and Docker authority;
the coding agent receives task files and model-only access.

**Current refinement recovery, deployed 2026-12-16:** after three confirmed primary
Gemini generation 503s, Refine tries Gemini 3.1 Flash-Lite once with a separate
input count. Four confirmed 503s post a failure notice, return the issue to Ideas
and release the owned guard after readback. Later scheduled polls may retry;
initial task approval remains yours. Deployment/polls passed; live fallback access
and quality remain unobserved. See [the behavior and limits](docs/gemini-fallback.md).

**Workflow update, deployed and polling — 2026-12-09:** Refine retains its existing guard
row; Reserve, Collect and Track now coordinate through runner records without
Data Table nodes. Owner publishing and fresh scheduled polls passed for all four. At that check the runner was
healthy and idle; only Refine accessed the table in those traces. See
[the package and manual steps](docs/operations.md#runner-coordination-update--2026-12-09).

The main model instructions live in [`factory/prompts/`](factory/prompts/README.md).
The editing guide explains how changes reach the runner or Refine workflow.

**Current work:** keep the documentation aligned with the code and continue
simplifying the factory. Consolidation, shared snapshots, guarded reboot recovery
and Node product-test discovery are implemented. State, recovery and startup
complexity still need review. Report writing is paused; optional advanced features
will be considered when the core is easier to explain and operate.

**Earlier controls check, 2026-12-13:** regular `pause` unpublishes/drains
the workflows and pauses the idle runner; `resume` previews, and `resume --apply`
restores their recorded versions after validation. The live cycle passed with
all four original versions restored and healthy resumed readback. No rebuild or
workflow reimport is needed for this host-side command change. See
[the command evidence](evidence/regular-pause-resume.json). The later same-day
[packaged task-recovery adoption](evidence/packaged-task-recovery-adoption.json)
also passed installed-source checks, native qualification, exact workflow
restoration and fresh polls. The recovery operations themselves remain tested
with isolated fixtures, not a manufactured production failure.

**Earlier product milestone, 2026-12-12:** issue #40 / PR #41 added current-turn scoring
and reached owner merge and Done. Its independent verifier included all eight
Node product tests. Earlier #36/PR #37 and #38/PR #39 predate Node test discovery;
their limits remain recorded. Runtime history was separately archived/reset with
owner authorization for the poll-retention transition. That maintenance is not
another genuine task. See [the dated handoff](evidence/session-handoff.md).

**Latest recorded product completion, 2026-12-17:** issue #54 / PR #67 added
explicit browser-local save/load and start-fresh confirmation. Final verified
head e750300 passed 623 checks and was owner-merged as 8e8a3c3; Done and Flagged
remain recorded. The owner reported successful browser testing. Three attempts
include two preserved factory failures; this was supervised recovery. See
[completion and limitations](evidence/issue-54-save-resume-completion-20261217.json)
and [earlier task evidence](evidence/index.md).

Regular pause/resume now uses the owner-selected 2026-12-14 contract: pause
remembers the previously published workflow subset; resume previews the current
saved versions, and explicit apply publishes those owner-reviewed versions.
Imports remain manual unless separately authorized for a deployment. The
2026-12-16 Gemini deployment verified this flow and fresh polls for all four.

For routine maintenance, run one command at a time and stop on failure:

```sh
python3 factory/scripts/manage.py pause
# Stop/start or rebuild as needed; qualify if package, gateway or host boot changed.
python3 factory/scripts/manage.py resume
python3 factory/scripts/manage.py resume --apply
```

`manage.py inspect` now explains observed blockers using retained state even when
the runner is stopped; add `--json` for structured details. It is read-only and
does not certify readiness. `pause --plan` previews without applying. Initial setup still requires owner
manual import/publication; routine resume publishes the reviewed current saved
versions for the workflow subset recorded by pause. See [operations](docs/operations.md) for API-key setup and failure handling.

- [Fresh setup — start here](docs/compose-setup.md)
- [Repository policy and adoption reference](docs/real-repository-setup.md)
- [Architecture and task lifecycle](docs/architecture.md)
- [Understand the task flow and simplification progress](docs/simplification-plan.md)
- [Combined runner validation and adoption](docs/adopt-combined-runner.md)
- [Deployment, upgrades and recovery](docs/operations.md)
- [Daily health checklist](docs/daily-check.md)
- [Review and manual QA rework](docs/review.md)
- [Permissions and credentials](docs/permissions.md)
- [Source, setup and local validation](factory/README.md)
- [Current MVP and historical task evidence](evidence/index.md)
- [Assignment brief](project-brief.md)

## Which documentation to use

Use [architecture](docs/architecture.md) to understand the current task path,
[operations](docs/operations.md) for running/recovering it, and
[the simplification plan](docs/simplification-plan.md) for proposed changes and
checks. [The test guide](factory/tests/README.md) defines supported product test
discovery; passing tests still require owner acceptance review.

`evidence/` contains dated observations, including failed attempts and older
deployments. Historical `specs/` explain earlier decisions and are not the active
backlog. The [parked report draft](docs/report.html) and its
[PDF](output/pdf/software-factory-report.pdf) are reference material from
2026-12-08; they are not current design authority or a claim of report readiness.
