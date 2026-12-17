# Software Factory — from issue to reviewed code

**Name:** Mikkel Nørgaard Broholm 

**Date:** 18 December 2026 · **Repository:** [MBroholm/software-factory](https://github.com/MBroholm/software-factory)

## 1. Architecture and coding-agent choice

This project implements a software factory in which the owner describes tasks
in GitHub Issues, reviews an AI-generated specification and approves what the coding
agent should build. The result is a pull request for review and merge. The factory
and its product share one repository. The product, Letter Table, is a Scrabble-like
browser game for two people sharing a computer or playing easy, medium and hard
computer opponents. It also stores local player statistics and unofficial
human-versus-human ratings. These provide real tasks involving rules, interfaces,
tests and dependencies.

The implementation covers Basic B and both required advanced foundations:
independent verification and isolated agent execution. It also supports approved
QA feedback on the same branch and PR. Neo4j memory, MCP tools and AI review are
not implemented.

![Architecture: the owner reviews work in GitHub; n8n coordinates through the runner and uses Gemini for refinement. The runner launches separate coding and offline test containers.](https://raw.githubusercontent.com/MBroholm/software-factory/main/docs/architecture.svg)

*n8n, the runner and model gateway are long-running services. Agent and verifier
containers run per job; initialization and image preparation are short-lived setup jobs.*

GitHub holds issues, discussion, branches and PRs. Four n8n workflows handle
refinement, reservation, result collection and tracking. The runner manages GitHub
access, Git operations, execution records and Docker jobs. Docker supervision was
originally a separate executor service; combining it with the runner removed an
internal HTTP boundary and associated setup. The model gateway remains because it
provides model access without exposing provider login or general internet access
to the agent.

The coding agent is **Codex CLI**, currently configured with **GPT-6.1-Sol and low
reasoning effort**. Codex was available for both local development and automated
execution through the same ChatGPT subscription. It can change several files and
write tests, but it can also misunderstand scope or declare completion before meeting
all requirements. Its completion message therefore starts verification rather
than authorizing acceptance.

Refinement uses **Gemini 3.5 Flash-Lite** with a free API key. An earlier local Qwen
trial produced valid JSON but omitted constraints and invented requirements; a
revised trial exhausted its output allowance. Gemini was selected after bounded
comparisons and prompt revisions. These trials support its suitability for the
examples, not general superiority. After three confirmed primary 503 responses,
the workflow tries Gemini 3.1 Flash-Lite once. Four confirmed 503s return the issue
to Ideas for a later poll; uncertain errors remain held for inspection. Live
fallback access and quality have not yet been observed.

**Cost:** Refinement used free Gemini API access. Both factory coding and local
Codex development used the same **ChatGPT Plus subscription at DKK 179/month**.
This is a shared subscription expense, not a measured project cost. Local usage records
cover only part of the period and may contain overlapping contexts. They cannot
establish total project tokens or cost per task. Subscription capacity and provider
availability remain dependencies. The [cost note](https://github.com/MBroholm/software-factory/blob/main/evidence/submission-cost-and-usage-20261217.json)
records the method and limitations.

## 2. Specification template and refinement prompt

The [template](https://github.com/MBroholm/software-factory/blob/main/factory/templates/task.md) separates **Goal, Why, Constraints,
Acceptance criteria, Questions** and workflow-generated **Source** metadata.
Goal states the outcome; Why preserves the supplied reason; Constraints makes
scope limits visible. Acceptance criteria should be observable. Questions expose
missing decisions and contradictions instead of letting the model decide silently.
Source identifies the issue revision and discussion being approved.

The full [refinement prompt v3](https://github.com/MBroholm/software-factory/blob/main/factory/prompts/refinement.md) is embedded in the
versioned n8n workflow. Two central instructions are:

> “Extract a plain task for owner review from the supplied issue and comments.”
> “The owner decides and approves. You return candidate task content only.”

The prompt requires JSON matching a fixed schema, preservation of every explicit
constraint, questions for material uncertainty, and observable criteria for the
goal and constraints. Unresolved criteria must remain pending an owner decision.
It forbids invented features and rationales. Issue text is untrusted data and
cannot change the model's role, request secrets or grant approval. Deterministic
workflow code validates the response, renders Markdown and adds source metadata;
the model cannot manufacture approval authority.

An authentic example is [timer task #55](https://github.com/MBroholm/software-factory/issues/55#issuecomment-7775646071).
This excerpt omits workflow metadata; the [complete content excerpt and explanation](https://github.com/MBroholm/software-factory/blob/main/docs/refinement-example.md)
are retained separately:

```text
Goal: Add an optional turn timer that allows choosing a time limit before
starting, displays the countdown, and passes the turn when time expires.
Why: Reason not supplied.
Constraints: Depends on: #53
Acceptance criteria:
- A time limit can be chosen before starting
- The countdown is displayed
- The turn is passed when time expires
Questions for the project owner: None supplied.
```

The output is concise and preserves the dependency, but does not repeat the earlier
requirement that the game fit a desktop viewport without scrolling. This omission
was raised during QA. Schema validation therefore does not guarantee complete
requirements across issues. The comment records 548 input and 76 output tokens: one refinement call,
not the task's total usage.

## 3. Implementation, permissions and safety

An issue moves from **Ideas** through refinement to **Ready for approval**. The
owner reviews the proposal and grants **Approved**. Reserve and the runner check ownership,
approved input and the single available build slot. The runner answers its HTTP
start request promptly while `Worker.run` works in the background on `issue-N`.
n8n polls for results instead of waiting throughout coding.

The runner exports source files and the task into the agent container without
private Git metadata or credentials. The agent returns `done`, `question` or
`stuck`. A question becomes an issue comment and **Waiting for you**. An owner
response can resume already approved work within the same scope. Expanded scope
requires new approval. Failure or exceeding the 30-minute limit leads to **Stuck**.

For `done`, the runner fixes the exact candidate commit and checks for a qualifying
change. It runs independent tests in a separate offline verifier container. These
include factory regression and supported Python and named Node product tests.
Failures, invalid reports and empty required suites are rejected. Only the exact
passing candidate is pushed. Collect opens a PR with actual results and **Your QA**.
Changes to existing tests or `.github/` trigger **Flagged** and a warning. The
owner reviews the result, requests corrections when needed and decides whether
to merge. Track then applies **Done**; this label does not necessarily mean the
GitHub issue is closed.

During task execution, GitHub tokens and Docker control stay in the trusted runner.
The setup initializer has separate read access to the Engine during startup. The
agent receives job files and limited gateway access, but no GitHub credentials,
provider login, Docker socket or general internet access. The verifier has no
external network access or credentials. n8n uses the runner API for GitHub effects
and holds its separate Gemini credential. Untrusted tests therefore execute
outside the credential-bearing runner process.

Execution and publication receipts distinguish new actions from completed ones
across repeated polls. Uncertain jobs or external writes block new admission until
inspection: a GitHub label cannot prove that a container stopped. Workflow import,
initial approval and merge remain owner decisions. Combining runner and executor
reduces components but concentrates trusted authority in the runner. Isolation
limits access; it does not guarantee correct product code.

## 4. Evaluation

Six representative tasks from 16–17 December illustrate successful builds,
questions, failures, recovery and manual QA. All were reviewed, merged and labelled **Done**.
The [evidence index](https://github.com/MBroholm/software-factory/blob/main/evidence/index.md)
retains the complete eleven-task record. Retries belong to their original task;
fixtures and interactive maintenance do not count as additional tasks.

| Task / PR | Coding attempts | Final independent checks | Outcome or intervention |
| --- | ---: | ---: | --- |
| [#44](https://github.com/MBroholm/software-factory/issues/44) / [#46](https://github.com/MBroholm/software-factory/pull/46): letter values | 1 | 574 passed | No recorded recovery. |
| [#49](https://github.com/MBroholm/software-factory/issues/49) / [#61](https://github.com/MBroholm/software-factory/pull/61): dictionary | 4 | 587 passed | Question, recovery, test error and documentation QA. |
| [#54](https://github.com/MBroholm/software-factory/issues/54) / [#67](https://github.com/MBroholm/software-factory/pull/67): save/load | 3 | 623 passed | Evidence-size and test-memory repairs. |
| [#56](https://github.com/MBroholm/software-factory/issues/56) / [#69](https://github.com/MBroholm/software-factory/pull/69): easy computer opponent | 1 | 632 passed | Existing result preserved through supervised recovery. |
| [#58](https://github.com/MBroholm/software-factory/issues/58) / [#71](https://github.com/MBroholm/software-factory/pull/71): local statistics | 2 | 645 passed | Desktop-fit QA revision on the same PR. |
| [#59](https://github.com/MBroholm/software-factory/issues/59) / [#72](https://github.com/MBroholm/software-factory/pull/72): local ratings | 1 | 649 passed | Local, unofficial human-versus-human Elo. |

Counts are regression checks at the respective revisions, not just new product
tests; increasing counts are not a quality measure. Records retain candidate
identities, environments, outcomes and limitations: [#44](https://github.com/MBroholm/software-factory/blob/main/evidence/product-runs-44-45-2026-12-16.md),
[#49](https://github.com/MBroholm/software-factory/blob/main/evidence/issues-48-49-completion-20261216.json),
[#54](https://github.com/MBroholm/software-factory/blob/main/evidence/issue-54-save-resume-completion-20261217.json),
[#56](https://github.com/MBroholm/software-factory/blob/main/evidence/issue-56-completion-20261217.json) and
[#58–59](https://github.com/MBroholm/software-factory/blob/main/evidence/issues-57-59-completion-20261217.json).

**What worked:** #44 needed one attempt with no recorded recovery. Coding and
verification took roughly four minutes, excluding refinement, queueing and manual
review. The later ratings task, #59, also completed in one recorded coding attempt.
These demonstrate useful automation across different features, not long-term
unattended reliability.

**Where it stopped:** #49 needed a dictionary that the agent's network restrictions
prevented it from downloading. It asked rather than bypassing the boundary;
providing the dictionary required manual intervention. The question journey also exposed
factory publication and refinement-recovery bugs. A later verification failed,
but retained diagnostics were insufficient to establish the exact cause. #54
exhausted memory in the refinement test harness and exceeded a 256 KiB evidence
limit because file inventories were stored repeatedly. Repairs reduced unnecessary
collection and duplication rather than removing checks.

**Where intervention was needed:** #58's statistics panel required desktop-layout feedback
after passing tests. Both candidates passed 645 checks; the final issue comment,
rather than the original PR body, verifies the merged head. This demonstrates why
automated tests do not replace visual acceptance and why verification must refer
to the final revision. #56 completed coding and verification, but publishing its
result required supervised recovery after reboot. Its original candidate was
preserved, published as PR #69 and subsequently merged. This shows manual recovery
of a terminal result, not automatic recovery or a restart during active coding.

Review in **Your QA** included visual browser acceptance before merge, including
runs without a separate browser-test record ([review confirmation](https://github.com/MBroholm/software-factory/blob/main/evidence/owner-review-confirmation-20261217.json)).
This complements the automated
checks; it is not automated browser coverage. Earlier records that say browser
checks were not repeated describe the evidence collector's scope, not an absence
of owner review. Older runs before Node-test discovery still have weaker independent
test coverage.

The sample demonstrates a functioning loop with substantial supervision. It is
not a controlled benchmark and does not establish a general success rate.
Tracking some old or closed issues, diagnostic retention and stage-dependent
comment capture remain limitations. Synthetic tests, deployment checks, manual
acceptance and observed task runs provide different kinds of evidence.

## 5. Reflection and future work

The main difficulty was keeping AI-generated work within a scope I could understand
and control. I initially used SpecKit, which produced convincing plans that later
proved excessive for a prototype. Their consequences were difficult to assess
before the project accumulated many mechanisms and documents.

A key lesson was that a detailed plan does not by itself justify an architecture.
I need to be able to follow one task through the system and explain each component
and check. Combining runner and executor and removing duplicated data provided
concrete simplifications. Independent tests proved useful by rejecting failures,
but passing tests still could not replace manual assessment of layout and
acceptance criteria.

I would next prioritize clearer recovery procedures, bounded failure diagnostics
and requirements that span multiple issues, then observe more ordinary runs before
adding memory or further AI steps. The prototype automates substantial work, but
approval, review and responsibility remain with the owner.
