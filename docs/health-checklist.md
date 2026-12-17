# Health checklist

Use the dedicated rootless `factory-isolated` Docker context. The current
repository is `MBroholm/software-factory`; n8n is at <http://localhost:5678>.
A separate test deployment exists only when explicitly provisioned: never assume
that an old editor URL, fixture directory or credential still identifies one.

1. Run `python3 factory/scripts/manage.py status` and
   `python3 factory/scripts/manage.py inspect`. An occupied slot must match its
   issue/attempt. Inspect explains recorded holds, write/guard/receipt problems
   and next actions, even with a stopped runner. `inspect --json` gives structured
   details; unreadable sources stay unknown. Neither container health nor this
   diagnostic report proves admission readiness.
2. Check recent Refine/Reserve/Collect/Track executions and the global control
   row. That row belongs only to Refine; use runner attempt/effect receipts for
   other workflow failures. Shared-guard instructions describe retired graphs. For errors or a retained guard, use [observed-state recovery](operations.md#held-workflows-or-uncertain-submissions).
   Four confirmed Gemini generation 503s now post a notice and return the issue
   to Ideas after checked completion; a later scheduled poll can retry. Repeated
   notices indicate a continuing provider outage. Other failures may retain the
   guard. Do not replay an uncertain write or reset `busy` automatically. See
   [the fallback limits](gemini-fallback.md).
3. Review Ready for approval, Waiting for you, Stuck, Building and Your QA issues.
   Approve scope/retries explicitly, inspect PR diffs and runner verification,
   and decide merges. Track marks a verified merged result Done; the label does
   not itself close the GitHub issue or remove an unrelated Flagged warning.
4. Verification runs all offline factory regression checks and supported product
   tests: Python `product/tests/test*.py` and named Node `.test.js`, `.test.cjs`,
   `.test.mjs` files under `product/`. Browser QA and arbitrary package scripts
   are not automatically discovered.
   There is no per-task acceptance-image or baseline rebuild. Missing product
   tests are reported; changed existing tests/automation remain flagged for QA.
   Reserve reads the current runner policy and pins it into the new attempt.
5. Routine GitHub reads are cached for five minutes, at most 256 entries / 8 MiB;
   they do not grow the durable ledger. n8n prunes finished execution history
   asynchronously to 72 hours / 500 records. Inspect active/queued executions
   separately; pruning never proves old work stopped.
   Quota workspaces normally return after validated output acknowledgement.
   Released task containers are cleaned automatically; bundles/logs expire after
   seven days. `python3 factory/scripts/manage.py cleanup` is a read-only summary.
   See [retention](operations.md#automatic-job-cleanup) for exclusions and optional
   early manual expiry. Do not use global Docker prune.
6. After a runtime package or host boot change, qualify and resume deliberately
   with an empty unheld slot, free guard and unpublished workflows. Qualification
   includes a real model request. Do not repeat valid unchanged qualification just
   because time has passed. Runtime-only updates do not need workflow reimport.
7. Pause with `manage.py pause`; stop with `manage.py stop`; restart with
   `docker --context factory-isolated compose up -d`. A restarted runner starts
   paused. `manage.py resume` previews; `manage.py resume --apply` resumes and
   publishes current saved, owner-reviewed versions for the previously active subset. Follow [operations](operations.md).
   Keep volumes and credentials; host provisioning is a one-time setup step.

Use [Installation](installation.md) for a fresh installation and
[operations](operations.md) for the complete maintenance command sequence.
