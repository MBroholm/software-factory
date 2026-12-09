# Software Factory

Software Factory turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect runner results,
and track review and closure. A private single-slot runner supervises Codex.
The owner approves scope and decides what merges.

The clean-install design uses `docker compose up -d --build` with persistent
settings volumes. Follow [the setup guide](docs/compose-setup.md) for one-time host
prerequisites and owner n8n setup; existing deployments are not migrated.

The current source uses three long-running services: n8n, a combined runner and
model gateway. Agent and independent verifier containers run per task; setup
containers exit after preparation. Coding uses GPT-6.1-Sol low via ChatGPT sign-in;
refinement uses Gemini. The runner holds GitHub credentials and Docker authority;
the coding agent receives task files and model-only access.

**Workflow update, deployed and polling — 2026-12-09:** Refine retains its existing guard
row; Reserve, Collect and Track now coordinate through runner records without
Data Table nodes. Owner publishing and fresh scheduled polls passed for all four. The runner is
healthy and idle; only Refine accessed the table in those traces. See
[the package and manual steps](docs/operations.md#runner-coordination-update--2026-12-09).

**Current work:** keep the documentation aligned with the code and continue
simplifying the factory. Consolidation, shared snapshots, guarded reboot recovery
and Node product-test discovery are implemented. State, recovery and startup
complexity still need review. Report writing is paused; optional advanced features
will be considered when the core is easier to explain and operate.

**Last recorded deployment check, 2026-12-08:** all four workflows published,
recent scheduled polls successful, runner unpaused with an empty unheld slot.
Issues #36/PR #37 and #38/PR #39 reached owner merge and Done after supervised
recovery. Their then-current verifier did not independently discover the game's
Node tests. The corrected verifier was separately checked and adopted; no newer
ordinary task is claimed here. See [the dated handoff](evidence/session-handoff.md).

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
