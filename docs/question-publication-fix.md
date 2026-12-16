# Question publication authorization correction

Deployed under explicit owner authorization on 2026-12-16 as source `925b1a1`.
Pause/drain, rebuild, qualification, resume, installed-source readback and fresh
polls passed; see `evidence/question-publication-adoption-2026-12-16.json`.
No workflow graph import was needed. The correction addresses
issue #49's blocked Building → Waiting for you transition, not the separate
Gemini 503 exhaustion or missing verification-log problems.

## Problem and corrected behavior

After the agent stops with a question, Collect posts its exact question comment.
The next broker request adds Waiting for you. The Python GitHub verifier treated
any question posted after the approved refinement as evidence that initial
approval was being reused for a continuation, including this same task's own
question. That rejected the label transition before GitHub dispatch.

For this transition only, the trusted broker now supplies the exact question
body rendered from its current terminal ledger result. The verifier accepts that
one unedited owner-authored question while still requiring Building lineage,
the immutable attempt marker, original owner approval, unchanged issue/refinement
source and discussion. The normal Node planner, pending effect journal and final
question/state/stop-proof readback remain required.

No caller-controlled HTTP parameter grants this exception. New admission and
ordinary worker checks supply no expected published question. A foreign, edited,
duplicate or mismatched question still refuses publication, as do missing attempt
markers, changed source or approval. A question remains a question: it cannot
approve an answer, start replacement work or release the slot by itself.

## One task through the code

Collect's existing workflow posts the question and journals its Waiting intent.
`factory/runner/factory_runner/broker_policy.py` recognizes only a terminal
question's Waiting state operation and derives `question_body(a)` from durable
runner facts. `github.py` uses that exact body to distinguish finishing publication
from inferred initial approval. After normal broker dispatch, Collect confirms
the question and sole Waiting label and releases through the ordinary all-job
stopped-proof predicate. The owner's later answer still uses the existing scoped
answer/refinement paths.

No service, store, schema, API field or workflow graph is added or changed.

## Validation and adoption

All 297 runner tests and 25 focused tests passed. See
`evidence/question-publication-fix.json`. The old code first failed the real
broker question/Waiting journey after correcting the fixture's chronology. The
fixture had dated its posted question before its approved refinement, which hid
the production condition. Corrected fixtures now put publication after refinement.

Tests exercise actual SQLite and trusted Node planning against a fake GitHub
world, including Waiting publication, release, owner-answer claim and derived
approval. Negative cases preserve the initial-admission and source/lineage gates.
This is isolated regression evidence; it does not claim another genuine task or
a live question handoff on the corrected package.

Adopt while idle using normal maintenance pause/drain, rebuild, qualification and
resume preview/apply. No workflow import is required. Existing failed requests or
old holds are not rewritten or retried by this code change. #49's historical
manual recovery and subsequent owner merge remain recorded separately.


Owner-authorized idle adoption completed on 2026-12-16 with the same four workflow
versions restored and installed Python source matching the reviewed fix. Native
evidence reuse was validated for the unchanged execution package; this did not
collect new model observations. No genuine live question was injected to test the
handoff during adoption. The 297 isolated runner tests remain the behavior evidence
until a natural issue-driven question exercises the deployed correction.
