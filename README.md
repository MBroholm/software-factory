# Software Factory

A prototype that turns owner-authored GitHub issues into reviewed pull requests.
Four n8n workflows refine tasks, reserve approved work, collect results and track
review outcomes. A single-slot runner supervises Codex, independently tests its
candidate and pushes only the verified commit. The owner approves tasks and merges.

The implemented scope is **Basic B plus both advanced foundations**: independent
verification and an isolated coding agent. Owner-approved QA feedback can continue
on the same branch and PR. Neo4j memory, MCP tools and AI review are not implemented.
The product built by the factory is **Letter Table**, a browser word game with
two-player mode, easy/medium/hard computer opponents, local statistics and
unofficial ratings for completed human-versus-human games.

## Read and review

Start with [the current guide index](docs/README.md); dated observations are kept
in evidence rather than mixed into operating instructions.

- [Submitted English report — Markdown source](docs/report.md)
- [Architecture, diagram and one task through the source](docs/architecture.md)
- [Specification template](factory/templates/task.md), [refinement prompt](factory/prompts/refinement.md) and [real output example](docs/refinement-example.md)
- [Real task evidence and failures](evidence/index.md)
- [Assignment brief](project-brief.md)
- [Submission status and retained limitations](docs/submission-checklist.md)

## Run and maintain

- [Installation and prerequisites](docs/installation.md)
- [Operations and recovery](docs/operations.md), [health checklist](docs/health-checklist.md) and [owner review](docs/review.md)
- [Permissions and credentials](docs/permissions.md)
- [Workflow reading guide](docs/workflow-guide.md) and [instance mapping](docs/workflow-mapping.md)
- [Factory source and checks](factory/README.md)
- [Letter Table: play, features and tests](product/README.md)

The clean-install path uses root `compose.yml` with three long-running services:
n8n, a combined runner and a model gateway. Agent and offline verifier containers
run per task; initialization and image preparation are short-lived setup jobs.
Read the prerequisites before starting; this is not a portable one-command install
on an arbitrary host. Existing settings and history must be preserved on updates.

Coding is configured as GPT-6.1-Sol with low reasoning effort through ChatGPT
sign-in. Refinement uses Gemini 3.5 Flash-Lite, with bounded Gemini 3.1 Flash-Lite
fallback. See [refinement design](docs/refinement-design.md) for behavior and limits.

## Evidence

The [evidence index](evidence/index.md) links real tasks to their issues, pull
requests and recorded verification results. It preserves successful runs,
failures, retries and owner intervention. The [report](docs/report.md#4-evaluation)
evaluates six selected tasks from eighteen completed game tasks. The index also
links supporting validation, maintenance and recovery records.

Use [maintenance history](evidence/maintenance/README.md) for dated deployment,
validation and recovery accounts, and [the handoff](evidence/session-handoff.md)
for the latest recorded observations. Current instructions belong in
[the documentation guides](docs/README.md); historical records are not a live
health dashboard or instructions to repeat an old recovery.
