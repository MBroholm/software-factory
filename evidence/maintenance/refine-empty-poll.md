# Refine: finish an empty poll without a guard update

The local source now checks validated discovery before acquisition. An empty
queue ends as acknowledged read-only no-work. Candidate work retains conditional
acquisition, persisted ownership checks, source rechecks and normal guarded release.
The graph was imported and verified on 2026-12-15. A fresh empty poll visited
neither acquisition nor release. See `docs/adoption-2026-12-15.md`.

## The two no-work paths

| Situation | What Refine does |
| --- | --- |
| Existing held row at entry | Preserve it and report the existing hold; do not discover or release anything. |
| Invalid/missing control row or failed/incomplete discovery | Stop. Do not treat unknown data as an empty queue. |
| Valid discovery contains no eligible candidate | `Have candidates` takes its false branch to `Empty discovery complete`. No acquisition, release, issue write or model call occurs. |
| Candidates exist but issue-specific inspection finds no new revision/answer | Acquire normally, inspect under the guard, then use the existing acknowledged no-work/release path. |
| Another execution acquires after our initial read, while our discovery is empty | Leave its row untouched. The empty poll neither needs nor claims ownership. |
| Another execution wins while our discovery contains candidates | The existing conditional acquisition/readback still refuses changed or foreign ownership. |

The new terminal result contains `status: read_only`, `outcome: no_work`,
`acknowledged: true`, and `guard_acquired: false`. It does not report released or
claim that the row is still idle: another execution may have acquired it since
our initial read. There is no outgoing connection to the owned release path.

The guard row's execution/time fields identify its last writer, not the latest
empty poll. After adoption, an old timestamp with busy=false is not evidence that
scheduled polling has stopped. Inspect n8n executions for polling activity.

## Why this is simpler

An ordinary empty queue previously acquired and released the guard despite
having no issue-specific work. The workflow now skips those two table updates
and the acquisition/release readbacks. It adds one explicitly named terminal
node, so Refine grows from 106 to 107 executable nodes while the frequent empty
path performs fewer operations. Node count alone would miss this reduction.

The existing candidate gate is moved before acquisition. Nonempty discovered
candidates are restored only after confirmed ownership, then enter the existing
loop directly. All pre-existing executable node fields and other connections are
unchanged. No service, store, lock, automatic reset or new operating mode is added.

## Checks and adoption

`evidence/workflow-remaining-paths.json` records generated-graph scenarios,
structural comparison, all regression groups and pinned-n8n VM checks. Empty
queues, ignored issue types, malformed rows, existing holds and competing
acquisition are covered. Discovery failures, source changes, unknown writes,
held failures and unchanged-candidate release remain covered by existing scenarios.

The source-validation checks were synthetic. The later 2026-12-15 adoption also
verified a live scheduled empty poll; no competing execution or failure was
deliberately injected operationally. The import preserved the existing workflow
ID and Refine control row. Future imports must preserve those bindings.
