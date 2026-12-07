<!-- Sync Impact Report
Version: 3.0.0 → 3.1.0 (added simplicity and optional planning guidance).
Modified principles: III. Incremental Automation (interactive simplification permitted).
Added sections: VI. Explainable Scope and Simple Design.
Modified sections: Assignment Requirements; Planning and Review Gates; Governance.
Removed sections: none.
Deferred work: align factory/AGENTS.md; trace one real task; prepare and implement
runner/executor consolidation with isolated validation before operational adoption.
No unresolved placeholders. Historical specs and evidence remain preserved.
Remove this temporary report before committing the amendment.
-->

# Software Factory Constitution

## Core Principles

### I. Human Approval and Review

The project owner is the individual undertaking this project (the user directing this
repository). This role is independent of issue authorship or assignment; an issue author or
assignee does not thereby become the project owner.

For every task executed through the factory, initial approval of the refined task MUST require
an explicit action by the project owner before its build begins. Automation MAY resume
previously approved work after the project owner's response to a question only when that
response does not expand the approved scope. A scope change MUST receive renewed explicit
approval from the project owner before work on the changed scope begins. A response MUST NOT be
treated as initial approval. The AI MUST NOT grant approval independently.

Every factory build MUST use an issue-specific branch and return its changes in a linked pull
request. The project owner MUST review the result and decide what merges into `main`; the AI
MUST NOT merge independently. Changes to the factory's n8n workflows MUST be versioned as
JSON. The coding agent MAY automatically import, update, and execute workflow JSON in a
designated isolated development/test n8n instance using test data and scoped test credentials.
External writes MUST target designated test resources. Such testing MUST NOT replace or
activate operational workflows or process ordinary factory tasks.

Before operational adoption, the project owner MUST review the versioned workflow JSON in its
pull request and manually import the reviewed revision into operational n8n. The imported
revision MUST match the reviewed artifact. Subsequent changes MUST receive renewed owner
review and manual operational import. This step MAY occur before merge for final acceptance
testing or after merge. Manual operational import does not require manual execution of every
test. These testing and adoption boundaries apply during bootstrapping and factory operation.

### II. Clear Specifications and Traceable Decisions

One repository MUST hold the factory and a separate folder for the software it builds. Every
task executed through the factory MUST be an issue whose labels record its state; comments MUST
preserve questions and answers, and the linked pull request MUST record the result. Refined
tasks MUST use a fixed template containing a goal, constraints, and checkable acceptance
criteria. The coding agent MUST ask before proceeding when an unresolved decision would change
the result. Answers given during implementation MUST be summarized on the issue when
they resolve such a decision, so the repository retains the reasoning.

### III. Incremental Automation

Repository setup, bootstrapping, explanation and simplification MAY use interactive development
with the coding agent, including after the factory loop exists. The owner MAY refactor the factory
directly without routing that maintenance through the factory. Such work MUST NOT be counted as
a genuine factory run. Tasks executed through the factory MUST follow its approval and review process. Isolated
testing and operational adoption MUST follow the distinct boundaries in Principle I.

The factory MUST accept and build only tasks authored by the project owner, one at
a time. Approval or assignment MUST NOT substitute for authorship checks.
Questions, failures and timeouts MUST be visible on the issue with enough context
for the owner to answer, retry or stop the task. There is one maintained factory
architecture, not selectable historical generations or host execution modes.

The following foundations MUST be established before optional extensions:

- The runner MUST independently verify that code changed and that tests pass when it runs them.
  Failed verification MUST send the task to `Stuck`. The pull request MUST record actual test
  results. Changes to existing tests or `.github/` MUST cause the factory to add `Flagged` and
  a warning that the agent may have made tests pass by changing them.
- The agent MUST run in its own container on a restricted Docker network where it can reach
  only the model. The runner MUST be the sole holder of the GitHub token and the sole
  component that pushes branches.

Neo4j memory, MCP tools, AI review and metrics are optional extensions. Their
implementation details belong in feature specifications and plans. Retired
execution paths and compatibility campaigns are not deployment prerequisites.

### IV. Bounded Permissions and Public Work

The repository MUST be public. Each component MUST receive only the permissions needed for its
role. Credentials and machine-local secrets MUST stay out of Git, workflow exports, issue
comments, and pull request logs. Project documentation MUST state each component's permissions,
what the agent may do autonomously, and what requires project owner action. Changes that expand
access or autonomy MUST update that documentation and receive project owner review.

### V. Evidence from Real Runs

Each pull request MUST summarize the change and report the checks actually run and their
outcomes, including any acceptance criteria left unchecked. Unrun checks MUST NOT be reported as
passing. Run evidence MUST preserve failures, retries, and human intervention without exposing
secrets. Test evidence MUST identify the tested revision and environment. The final evaluation
MUST link at least five real task runs to their issues and pull requests and explain where the
factory worked, stopped, or needed help.

### VI. Explainable Scope and Simple Design

The maintained target MUST be a simplified advanced factory covering Basic B and both advanced
foundations in Principle III. Optional extensions MUST remain deferred until that target works
and the owner can explain its task flow, component responsibilities and failure handling.

Each service, persistent store and custom protocol MUST have a documented purpose tied to the
brief or an observed failure. Trusted runner and executor responsibilities MAY be combined in
one runner. No separate executor API, distributed ledger, deployment qualification protocol or
model gateway is required merely because an earlier plan introduced one. A gateway MAY remain
where it provides the agent's model-only access without exposing provider credentials.

Simplification MUST preserve human approval, one task at a time, issue-specific branches,
question handling, the 30-minute limit, independent verification, review warnings and isolated
agent execution. Repository tests MUST run outside credential-bearing trusted processes, in a
separate container without credentials or external network access. The runner MUST publish the
candidate it actually verified. The agent MUST NOT receive GitHub credentials or Docker control.

Recovery MAY require owner inspection and an explicit retry instead of automatic reconciliation.
An uncertain or interrupted run MUST block new admission until its processes are confirmed
stopped; restarting a service MUST NOT silently replay a push, approval or publication.

SpecKit commands and generated planning artifacts are optional development aids. New work MAY
use a short checklist of changes, checks and human adoption steps. Historical specifications and
plans remain design records; their extra mechanisms MUST NOT override this constitution or force
reimplementation of deliberately removed complexity. Current documentation MUST distinguish the
implemented architecture from a proposed simplification.

## Assignment Requirements

`project-brief.md` version 2, dated 2026-11-25, is the source for assignment requirements.
Chess is an example case, not a required product. This individual project MUST
deliver a working factory with n8n workflows and a runner, an architecture diagram, the
specification template, the refinement AI prompt, and evidence of at least five real tasks. The
report MUST be at most five pages and cover architecture; agent and model choice with
capabilities, cost, and limits; template and prompt design with an output example;
implementation; evaluation; permissions and safety; and reflection and future work. Submission
MUST include the report and public repository link through WISEflow.

Exact label transitions, runner API, provider and model choice, and deployment details belong in
current architecture documentation or a short implementation plan; SpecKit is not required. Deferring these details MUST NOT waive requirements in the brief.

## Planning and Review Gates

Every change plan, including a short checklist, MUST identify acceptance checks, permission
needs and required human actions. Checks MUST address the changed behavior and material risks;
unchanged evidence MAY be reused. A simplification MUST identify which responsibilities are
retained, combined or removed before deleting their implementation. Plans MUST establish independent verification and isolated execution
before optional extensions. Plans involving
workflow tests MUST identify the isolated test environment, test resources, and credential
scope; operational adoption MUST retain owner review and manual import of the matching revision.
Every pull request review MUST check branch isolation, acceptance evidence, secret exclusion,
and any workflow JSON
or permission changes. For tasks executed through the factory, review MUST additionally verify
explicit task approval and issue linkage. Unchecked criteria or failed checks MUST be visible to
the project owner before the merge decision.

## Governance

Patch clarification rationale (2026-11-22, v1.1.1): Review gates now distinguish universal
pull request checks from explicit task approval and issue linkage required for factory tasks,
aligning the gates with the existing interactive bootstrap exception. No other rules change.

Amendment rationale (2026-11-22): The project owner denotes the person retaining approval and
review authority, while task eligibility depends separately on that person's issue
authorship. Interactive setup and bootstrapping are explicitly permitted because the factory
loop must be built before it can execute tasks. Initial approval and resumption are distinct: a
question response can continue authorized work, but cannot authorize new or expanded scope.

Amendment rationale (2026-11-26, v2.0.0): The owner adopts the isolated-testing versus
operational-adoption distinction as accepted project policy based on the owner's interpretation
of brief version 2. The former blanket manual-import MUST restriction, including bootstrapping,
is relaxed for isolated testing. This is an incompatible governance redefinition and therefore
a MAJOR bump, even though manual operational import and human review remain mandatory. This historical amendment introduced independent verification and isolated
execution requirements; those now apply to the single maintained factory.

The approval/resumption interpretation in Principle I is accepted project policy: only the
owner grants initial approval; automation may resume previously approved work after the owner's
answer when scope is unchanged; expanded scope requires renewed explicit owner approval.
Neither this policy nor the isolated-testing exception requires instructor confirmation.

Completed tasks MUST NOT be reset, and existing evidence MUST NOT be invalidated merely because
the brief changed. Review MUST assess evidence against its recorded revision, environment, and
applicable stage; additional checks MUST address actual gaps or changed artifacts rather than
blanket repetition.

This constitution governs project planning and review. Amendments MUST be proposed in a pull
request with a rationale and an account of affected plans or practices; the project owner MUST
approve them. Versions MUST use semantic versioning: major for incompatible principle changes or
removals, minor for added or materially expanded rules, and patch for clarifications. Every
amendment MUST update the version and amendment date. Planning and pull request review MUST
verify compliance with the current constitution.

Amendment rationale (2026-12-03, v3.0.0): The owner explicitly requested one factory
codebase and removal of retired phases/modes. Remove staged rollout obligations
and compatibility requirements while preserving approval, isolation, verification,
current history and manual operational adoption. This removes obsolete governance
requirements and therefore uses a major version increment. It does not authorize
operational publishing or deployment of the changed package.

Amendment rationale (2026-12-07, v3.1.0): The owner selected a simplified advanced
implementation retaining both advanced foundations. Add explainability and proportional design
rules, make SpecKit optional, and explicitly permit interactive maintenance. Existing human
review, operational adoption and safety requirements remain. Runner/executor consolidation is
permitted, not claimed implemented. This adds guidance and uses a minor version increment.

**Version**: 3.1.0 | **Ratified**: 2026-11-20 | **Last Amended**: 2026-12-07
