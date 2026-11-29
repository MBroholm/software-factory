# Contract: Orchestration, credential custody and advanced results

## Runner-only GitHub custody

Retain separate repository-scoped credentials for Git transport (Contents write/Issues read) and orchestration (Issues write/Pull requests write/Contents read/Metadata read), but mount both only in the trusted runner. Never return credential values, authenticated upstream headers or credential helper paths. n8n keeps its private runner bearer and separate Gemini refinement credential, and has no saved GitHub token after cutover verification.

New broker interface: `POST /v2/github/operations`, authenticated with an orchestrator-only bearer. Owner recovery CLI is not accessible with that bearer. Request fields: `contract_version: 2`, stable `request_id`, typed `operation`, repository identity (must exactly match configuration), typed arguments, and effect context for writes. Maximum request size 256 KiB; duplicate/unknown keys fail. No raw method/URL/header forwarding, arbitrary GraphQL, arbitrary Git refs, or user-supplied credential selection.

| Operation group | Allowed arguments and response |
|---|---|
| Read issues/comments/events | Repository-scoped list/detail, configured state labels, bounded positive page/per-page, issue/comment IDs. Return sanitized GitHub-shaped data plus explicit bounded pagination metadata; no arbitrary next URL. |
| Read pulls/commits/base | Exact configured repository, `main` or validated issue branch, PR number/SHA; required source and merge association fields. No secret-bearing headers. |
| Post issue comment | Typed refinement/handoff/question/failure/result purpose and exact bounded body, issue identity, attempt/generation or guard-execution context. Preserve existing immutable marker rules. No edit/delete comment operation. |
| Add/remove labels | Typed managed-state transition with expected prior state/source and effect context; additive Flagged operation is separate. Never allow initial Approved grants. Unchanged-scope continuation approval requires the existing runner-validated consumed owner-answer authorization. No arbitrary labels/state replacement. |
| Create PR | Exact approved attempt, candidate SHA, passing verification, configured issue branch and `main` base, marker/body hash. No merge, close or arbitrary PR edit operation. |

Implementation must inventory every current GitHub HTTP node and runtime read, map it to this closed operation set and add contract fixtures for its pagination/error behavior. Missing operations are design/implementation errors, never justification for a general proxy. n8n builders need typed broker requests, not a domain string substitution. Git push remains runner-only and is not exposed as an orchestrator operation.

Broker validates repository/owner/source/approval and permitted purpose before an effect. Token ownership does not authorize the runner to approve tasks. Refine/Track remain capable of reading ordinary relevant issue data; task authorship is enforced when accepting builds. All writes retain existing strict prechecks and exact post-write readback.

## Durable effects

Persist canonical intent and stable request ID before dispatch. Duplicate identical requests return the original confirmed receipt, definitive failure or unknown state without issuing another write. Changed content is HTTP 409. Unknown write stays held until exact remote readback or owner reconciliation; no retry on timeout/5xx. A definitive denied write can use the existing reviewed recovery pattern. Broker transport failure does not let n8n fall back to its old GitHub credential.

Return a bounded envelope: request ID/hash, operation, receipt state, sanitized upstream status/data and pagination cursor. Authentication failures use 401, forbidden purpose/target 403, conflicting identity/effects 409, invalid payload 422, and unavailable readiness 503. Unknown write is explicit in the envelope, not represented as an empty successful response. Existing workflow HTTP response validation must be updated to interpret this envelope.

## Advanced attempt/result protocol

- Add `/v2/attempts/...` and reservation `contract_version: 2` for advanced mode, reusing established authorization/source/branch fields. Capability/readiness response declares execution backend and supported result versions. Mixed workflow/runner protocol versions cannot reserve work.
- Keep legacy `/v1` records readable for recovery/history. Advanced admission refuses v1 reservations; rollback requires the coherent legacy bundle and owner procedure, not an automatic backend fallback.
- Docker execution proof is a tagged identity object defined in the data model. Do not fabricate `unit_name` or `cgroup_empty` to satisfy old consumers. Update strict Python/JS validators, collector, question/retry logic, tracking and release gates together.
- Advanced success marker is `factory:result:v3`, binding existing task/approval/source/attempt/result/head/PR fields to immutable verification ID, policy hash and candidate content fingerprint. PR body and result summary distinguish runner checks from agent-reported checks. Stuck/question markers for advanced attempts carry matching versioned identity without claiming verification passed.
- Historical manual v1 and runner v2 results retain original interpretation. Tracking chooses validator by explicit version and recorded backend; an old v2 result cannot certify a new advanced attempt.
- Add `flagged` to the effect-kind allowlist and publication receipts. It is not a new exclusive task state. Flagged addition and warning confirmation precede successful release into Your QA.

## Portable workflows and mapping

Update generator sources and node/stage notes before rebuilding Refine/Reserve/Collect/Track. Portable exports stay inactive and credential-free. Mapping supplies role-specific private runner bearer references, broker/internal runner origin, model identifier and table IDs. GitHub header credential placeholders disappear from the advanced workflow package; Gemini remains separate.

Keep operational/test outputs separate under current stage-neutral directories. Update strict destination checks and manifest deltas for internal Compose service origins in advanced mode without weakening legacy target validation. Test broker and model destinations are isolated fakes; operational mapping cannot accept test targets and vice versa. Owner verifies all four reviewed artifacts and mappings as one version set before manual import; never activate a mixed package.
