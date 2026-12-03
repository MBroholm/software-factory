# Feature Specification: Advanced Agent Foundations

**Feature Branch**: `main` (current branch at specification time; implementation requires a separate review branch)

**Created**: 2026-11-29

**Status**: Draft

**Input**: Begin the project brief's advanced foundations, “Check the agent’s work” and “A safe agent”, and containerize the runner so the factory can be started and taken down with Docker Compose.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review independently verified work (Priority: P1)

The owner receives a review result backed by checks performed by the runner. An agent's claim that work is complete cannot by itself move the task to Your QA.

**Why this priority**: The owner needs evidence that the delivered change exists and passes the required checks before reviewing it.

**Independent Test**: Submit controlled done results containing a valid change, no change, failing tests, and fabricated passing claims. Verify the resulting task states and runner evidence independently of the agent's report.

**Acceptance Scenarios**:

1. **Given** an approved task with a genuine code change and passing required tests, **When** the agent reports done, **Then** the runner independently checks the change and runs the required tests, and the resulting linked PR records the actual commands, results, tested source identity, and environment.
2. **Given** an agent reports done without a qualifying change, or required tests fail, cannot run, or exceed their permitted duration, **When** verification finishes, **Then** the task becomes Stuck with an actionable reason and is not published as a successful review result.
3. **Given** an agent claims passing tests or changes its reported commands, **When** the runner verifies the result, **Then** the owner-selected verification policy governs the checks and the agent's claims cannot substitute for their execution.
4. **Given** the change modifies, deletes, or renames tests present at the attempt baseline, or changes any path under `.github/`, **When** a PR is published, **Then** the factory adds Flagged to the issue and puts a warning in the PR that the agent may have made tests pass by changing tests, while preserving the ordinary task-state label.
5. **Given** verified output changes before publication, **When** the runner considers pushing or publishing it, **Then** it requires verification of the exact delivered content and refuses to reuse stale passing evidence.

---

### User Story 2 - Run the agent within a bounded environment (Priority: P1)

The owner can authorize coding work without giving the agent access to host files, factory secrets, GitHub credentials, other services, or the general internet.

**Why this priority**: Advanced operation must isolate untrusted coding activity before it is adopted operationally. Both P1 stories are required for this release.

**Independent Test**: Run designated adversarial fixtures that attempt to read host secrets, access factory services, reach arbitrary internet destinations, acquire container-management privileges, or push code, while also demonstrating an allowed model interaction and task-file edit.

**Acceptance Scenarios**:

1. **Given** an approved task, **When** the runner starts the coding agent, **Then** it runs in its own container on a restricted Docker network with access only to the approved model service and the task's assigned files and context.
2. **Given** the agent attempts to contact GitHub, the runner, n8n, another task, the host, or an arbitrary internet service, **When** it attempts that connection, **Then** access is denied and the attempt cannot weaken the boundary.
3. **Given** an agent inspects its files, environment, mounts, or process context, **When** it searches for GitHub tokens, runner credentials, host SSH keys, or container-management authority, **Then** none are available to it. Only the minimum model authentication needed for its role may be provided.
4. **Given** a task requires dependencies or inputs unavailable inside the boundary, **When** they have not been prepared by the trusted side, **Then** the task stops with a visible explanation instead of enabling general network access or exposing credentials.
5. **Given** repository tests execute code supplied by the agent, **When** the runner initiates verification, **Then** those tests cannot obtain the runner's credentials, mutate its control state, reach protected services, or leave background processes able to alter verified output.

---

### User Story 3 - Operate and recover the containerized factory (Priority: P2)

The owner can start and stop n8n and the containerized runner through Docker Compose, retain task history, and recover the new deployment safely. The retired server installation has no retained state to import.

**Why this priority**: A common lifecycle reduces host-specific setup and makes the advanced factory reproducible while retaining recovery controls.

**Independent Test**: On a designated isolated host with documented prerequisites, start the factory, run a task, stop it during work, restart it, and verify exclusive ownership, retained history, and controlled recovery. Verify retained current-format state and refusal of missing or rewound history.

**Acceptance Scenarios**:

1. **Given** a prepared host and private owner configuration, **When** the owner follows the documented Compose startup procedure, **Then** n8n and the containerized runner become available and accept work only after their readiness and isolation checks pass, without requiring the old host runner service.
2. **Given** an active task, **When** the factory is stopped or unexpectedly interrupted and restarted, **Then** task and effect history survive, no duplicate attempt starts, and uncertain processes or writes remain held until reconciled.
3. **Given** ordinary shutdown, **When** the owner takes the factory down, **Then** managed agent and verification processes stop within documented bounds and persistent history and credentials remain recoverable. Shutdown does not delete data.
4. **Given** a fresh Compose deployment with completed task history, **When** its services stop and restart, **Then** records remain traceable, only one runner owns the slot, and missing or rewound history cannot silently authorize duplicate work. Factory backup/restore is out of scope.

### Edge Cases

- The approved task legitimately changes only documentation or configuration. The owner-selected policy defines qualifying task changes and required checks; the agent cannot choose a weaker policy. No-change results still fail verification.
- No test command is configured, test discovery finds no tests, or a required tool or dependency is unavailable. Report verification as incomplete and send a done claim to Stuck; do not infer success.
- A test exits successfully but leaves descendants running, or changes the source being verified. Require bounded cleanup and verify the final delivered content before publication.
- Existing tests are renamed, deleted, replaced by symlinks, or moved out of their recognized locations. Compare against the baseline and retain the Flagged warning.
- The agent requests a question or reports failure. Preserve the existing Waiting for you and Stuck paths without claiming completed-work verification passed.
- The model endpoint redirects, changes destination, or becomes unavailable. The boundary remains restricted; failure does not authorize broader access.
- Shutdown, cancellation, or restart occurs during verification, push, or PR creation. Retain exact attempt/effect ownership and resolve uncertain outcomes without blind replay.
- The agent edits verification settings or creates misleading output. Trusted policy and runner-owned evidence remain authoritative.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The factory MUST implement both advanced foundations from the project brief and Constitution III before adopting optional advanced extensions, using the demonstrated manual and automated factory as its baseline.
- **FR-002**: For every done claim, the runner MUST independently establish a qualifying change against the recorded attempt baseline and execute the owner-selected required tests before publishing a successful result. Agent declarations MUST NOT satisfy either check.
- **FR-003**: Verification policy MUST define qualifying changes, existing-test paths, required commands, prerequisites, and execution bounds for each supported task target. Policy MUST be owner-reviewed and protected from changes made by the task being checked. Missing policy, no discovered tests, failed checks, unavailable prerequisites, or incomplete verification MUST send a done claim to Stuck with the reason visible on the issue.
- **FR-004**: Runner-owned verification evidence MUST identify the attempt, exact source checked, environment, executed commands, outcomes, and failures or unrun checks. Successful PRs MUST contain the real runner test results, clearly distinguished from agent-reported checks. Failed verification evidence MUST remain available through the issue's failure result.
- **FR-005**: The factory MUST compare the delivered change with its recorded baseline for modifications, removals, and renames of existing tests and changes under `.github/`. For published PRs with such changes, the issue MUST receive Flagged and the PR MUST contain the test-manipulation warning. Flagged MUST supplement ordinary state labels and MUST NOT grant approval or imply rejection by itself.
- **FR-006**: Passing evidence MUST apply to the exact content delivered in the PR. Changes after checking, including test-generated changes, MUST invalidate that evidence until the delivered content is verified. Publication MUST retain the existing approval, cancellation, and source rechecks.
- **FR-007**: Each agent execution MUST run in its own container on a restricted Docker network that permits only approved model communication. General internet, GitHub, factory control services, host services, unrelated workloads, and alternative egress routes MUST be inaccessible.
- **FR-008**: The agent MUST receive only task-scoped files and context and minimum model authentication. Host homes, SSH keys, GitHub credentials, runner state, other attempts, and container-management interfaces MUST be inaccessible. The agent MUST NOT be able to expand its mounts, privileges, network access, or execution lifetime.
- **FR-009**: The runner MUST be the sole holder of GitHub tokens and the sole component that pushes branches. Existing orchestration functions MUST remain available without exposing these tokens to agents or untrusted test processes. Credential ownership changes MUST be documented and owner-reviewed.
- **FR-010**: Runner-initiated tests MUST execute untrusted repository code within a bounded environment that protects credentials, factory control state, host resources, and unrelated work. Test descendants MUST stop before verification is accepted; initiating a test from the runner MUST NOT grant that test the runner's privileges.
- **FR-011**: Trusted preparation MUST supply approved task inputs and required dependencies before restricted execution. Missing inputs MUST produce a visible question or failure without silently broadening the agent's access.
- **FR-012**: The runner MUST be containerized and managed alongside n8n through documented Docker Compose startup and shutdown procedures. Required host preparation and private configuration MUST be explicit. Task acceptance MUST depend on verified readiness and isolation; routine operation MUST NOT depend on the previous host runner service.
- **FR-013**: Task attempts, approval lineage, question/answer history, effect receipts, verification evidence, and retained work MUST survive ordinary shutdown and restart. Cancellation, deadlines, stopped-process proof, single-slot execution, and fail-stop recovery MUST remain enforced for agent and verification executions.
- **FR-014**: The owner MUST have documented startup and recovery procedures for a fresh Compose deployment. Ordinary persistence MUST preserve current and completed task history and exclusive ownership across restarts, refuse incompatible or rewound state, and leave uncertain state paused. Factory backup/restore and automatic schema snapshots are out of scope. Importing retired host/systemd state, converting old worktrees, legacy export and copied old n8n credential/encryption migration are out of scope.
- **FR-015**: Existing owner-authorship eligibility, initial approval, unchanged-scope continuation, renewed approval for expanded scope, issue-specific branches, linked PRs, owner merge authority, and manual operational adoption of reviewed workflow JSON MUST be preserved. Container startup MUST NOT bypass owner review or automatically adopt changed operational workflows.
- **FR-016**: Documentation, architecture, component permissions, and evidence MUST describe the advanced boundaries and lifecycle. Validation MUST cover positive work, verification failures, changed-test warnings, denied access, cancellation, restart, and current-state recovery; identify tested revision and environment; and distinguish isolated tests, genuine runs, and pending owner adoption.

### Key Entities

- **Verification policy**: Owner-reviewed rules for a task target's qualifying changes, test inventory, commands, dependencies, and execution limits.
- **Verification record**: Runner-owned evidence linked to an attempt and exact delivered source, including actual checks, outcomes, environment, and incomplete criteria.
- **Change baseline**: Recorded source identity used to establish task changes and identify pre-existing tests and protected automation paths.
- **Execution boundary**: The task's permitted files, model access, resource limits, and forbidden credentials and services, applying to agent or verification execution.
- **Factory lifecycle record**: Configuration identity, persistent task/effect history, stopped-state evidence, and restart/reconciliation observations needed for safe operation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the acceptance set, every delivered successful result has a genuine qualifying change and passing runner-executed required checks tied to the delivered source; zero fabricated agent pass claims bypass verification.
- **SC-002**: All acceptance cases for no change, failing tests, unavailable tests, and interrupted or expired verification reach Stuck with an actionable issue explanation and no successful review handoff.
- **SC-003**: For every acceptance PR modifying, deleting, or renaming an existing test or changing repository automation, its issue receives Flagged and the PR contains the warning, while the issue retains its correct task state.
- **SC-004**: All designated forbidden file, credential, privilege, and network probes fail for agent and untrusted test executions, while an allowed model interaction and a valid task completion succeed.
- **SC-005**: The owner completes documented startup, shutdown, and restart on an isolated prepared host without the previous host runner service; all retained attempt/effect records remain traceable and zero duplicate workers or publications occur across the interruption scenarios.
- **SC-006**: Ordinary stop/start preserves current and completed task/effect history and exclusive ownership, refuses missing or rewound state, and leaves uncertain state paused with a documented reconciliation action. No factory backup/restore acceptance is required.
- **SC-007**: The owner can trace one genuine advanced task from approval through isolated execution, independent verification, PR review, and recorded outcome, with revision, environment, failures, and interventions retained. Operational evidence is recorded only after the required owner adoption gates.

## Assumptions

- The scope includes a containerized runner and Compose lifecycle as a deliverable, interpreting the user's preferred direction as part of this feature. Detailed container supervision, networking, credential mediation, dependency preparation, and persistence choices belong in planning.
- The runner-only GitHub-token rule includes factory credential custody. Planning must reconcile the existing orchestrator's GitHub effects with that rule while preserving its authorized behavior and least privilege.
- The existing coding agent and approved model remain the starting point. Provider selection, additional models, memory, MCP tools, AI review, automatic QA feedback, metrics, and concurrent builds are outside this feature.
- The model is an explicitly allowed external data recipient. Isolation prevents other destinations; it does not make task data sent to the approved model private from that provider.
- One task runs at a time. The existing maximum 30-minute attempt lifetime remains; planning defines bounded verification and cleanup within the retained deadline and recovery guarantees.
- The previous server deployment was removed and its backup was intentionally discarded. Start fresh; no old code, worktrees, task state or n8n data must be migrated. Preserve historical repository evidence as an archive. State created by the new deployment must survive ordinary shutdown.
- Versioned implementation and isolated acceptance checks precede operational adoption. Owner provisioning, credential changes, matching manual workflow import, activation, and merge retain their existing review boundaries.

## Owner scope correction

The owner explicitly removed legacy migration and compatibility work from the active scope. Existing historical artifacts remain archived; they are not deployment inputs or acceptance prerequisites. Focus implementation on fresh Compose startup, ChatGPT sign-in, GPT-6.1-Sol at low effort, bounded execution, restart/recovery and one complete approved task.
