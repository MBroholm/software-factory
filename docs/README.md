# Project documentation

These guides describe the current implementation and supported procedures. They
are not deployment logs or a live health dashboard.

| Need | Guide |
| --- | --- |
| Understand one task and component responsibilities | [Architecture](architecture.md) and [diagram](architecture.svg) |
| Install on the supported host | [Installation](installation.md) |
| Run, update, inspect or recover the factory | [Operations](operations.md) and [health checklist](health-checklist.md) |
| Understand credentials and owner control | [Permissions](permissions.md) and [repository policy](repository-policy.md) |
| Read or map the n8n workflows | [Workflow reading guide](workflow-guide.md) and [mapping](workflow-mapping.md) |
| Understand refinement and review a task proposal | [Refinement design](refinement-design.md), [output example](refinement-example.md) and [fallback](gemini-fallback.md) |
| Review results or request a revision | [Review](review.md) and [QA feedback](qa-feedback.md) |
| Understand persistent records and recovery boundaries | [State records](state-records.md) |
| Find the submitted report and remaining limitations | [Submission status](submission-checklist.md) and [English report](report.md) |

The report evaluates historical runs, and the refinement example illustrates an
actual output; their use of past events is intentional. Detailed deployment,
validation, failure and recovery accounts live in [evidence](../evidence/index.md)
and [maintenance history](../evidence/maintenance/README.md). Historical commands
in those records must not be treated as current procedures or reused authorization.
