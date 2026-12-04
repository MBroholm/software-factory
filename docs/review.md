# Review and result tracking

## Current Compose MVP review

For current `docker-v1` / result-v3 tasks, compare the exact PR head with the
runner's independently verified and pushed candidate. Keep agent-reported checks
separate from runner verification; review the diff, changed tests/automation,
Flagged warnings and unchecked criteria before merging. The owner retains merge
authority. After merge, Track must verify the exact associated merged PR before
Done. This terminal tracking can run while task admission is paused under the
restricted current-package/ownership/empty-slot gate.

The complete real-repository cycle passed on issue #23 / PR #24, including
Gemini refinement, explicit owner approval, coding, verification, merge and Done.
See [recorded evidence](../evidence/advanced-foundations.md) and
[owner setup](real-repository-setup.md). The owner can delete a merged task branch
after confirming merge; tracking relies on the exact PR/SHA and durable receipts.
