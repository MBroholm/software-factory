# Software Factory

Software Factory turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect runner results,
and track review and closure. A private single-slot runner supervises Codex.
The owner approves scope and decides what merges.

The Fedora Compose coding MVP is validated on the isolated
`MBroholm/software-factory-test` repository: approved task → GPT-6.1-Sol low via
ChatGPT sign-in → independent verification → PR → owner merge → Done. Its task
specification step is currently manual. Start with the
[current MVP commands and limits](factory/README.md). Operational adoption and
the broader four-workflow acceptance remain separate from this tested MVP.

- [Configure a real repository](docs/real-repository-setup.md)
- [Architecture and task lifecycle](docs/architecture.md)
- [Deployment, upgrades and recovery](docs/operations.md)
- [Daily health checklist](docs/daily-check.md)
- [Review and manual QA rework](docs/review.md)
- [Permissions and credentials](docs/permissions.md)
- [Source, setup and local validation](factory/README.md)
- [Current MVP and historical task evidence](evidence/index.md)
- [Assignment brief](project-brief.md)
