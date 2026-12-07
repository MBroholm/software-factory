# Software Factory

Software Factory turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect runner results,
and track review and closure. A private single-slot runner supervises Codex.
The owner approves scope and decides what merges.

The clean-install design uses `docker compose up -d --build` with persistent
settings volumes. Follow [the setup guide](docs/compose-setup.md) for one-time host
prerequisites and owner n8n setup; existing deployments are not migrated.

The combined runner is deployed, qualified and resumed. The owner published all
four workflows, and subsequent scheduled polls succeeded. The previous separate-executor deployment completed issue #29 through verified
PR #30, owner merge and Done tracking. Coding uses GPT-6.1-Sol low via ChatGPT
sign-in; refinement uses Gemini. Automatic retention and runtime policy discovery
are adopted. All tasks run factory regression and available product tests;
missing product tests are explicit. This demonstrates the coding cycle, not
unsupervised reliability. See [current commands and limits](factory/README.md),
[the session handoff](evidence/session-handoff.md) and [historical evidence](evidence/index.md).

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
