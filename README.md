# Software Factory

Software Factory turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect runner results,
and track review and closure. A private single-slot runner supervises Codex.
The owner approves scope and decides what merges.

The clean-install design uses `docker compose up -d --build` with persistent
settings volumes. Follow [the setup guide](docs/compose-setup.md) for one-time host
prerequisites and owner n8n setup; existing deployments are not migrated.

The Fedora Compose deployment completed a real product task in this repository:
Gemini refinement → owner approval → GPT-6.1-Sol low via ChatGPT sign-in →
independent verification → PR #24 → owner merge → Done. All 12 trusted acceptance
checks and 10 product tests passed. The separate isolated MVP remains available
for development. Start with [current commands and limits](factory/README.md).
One accepted task does not establish unsupervised reliability; remaining lifecycle
and hardening gaps are recorded in [the evidence](evidence/advanced-foundations.md).

- [Fresh setup — start here](docs/compose-setup.md)
- [Repository policy and adoption reference](docs/real-repository-setup.md)
- [Architecture and task lifecycle](docs/architecture.md)
- [Deployment, upgrades and recovery](docs/operations.md)
- [Daily health checklist](docs/daily-check.md)
- [Review and manual QA rework](docs/review.md)
- [Permissions and credentials](docs/permissions.md)
- [Source, setup and local validation](factory/README.md)
- [Current MVP and historical task evidence](evidence/index.md)
- [Assignment brief](project-brief.md)
