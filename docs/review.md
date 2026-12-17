# Review and result tracking

## Review a candidate

For current `docker-v1` / result-v3 tasks, compare the exact PR head with the
runner's independently verified and pushed candidate. Keep agent-reported checks
separate from runner verification; review the diff, changed tests/automation,
Flagged warnings and unchecked criteria before merging. The owner retains merge
authority. After merge, Track must verify the exact associated merged PR before
Done. This terminal tracking can run while task admission is paused under the
restricted current-package/ownership/empty-slot gate. Regular owner `pause`
also unpublishes/drains Track, so scheduled tracking stops during that maintenance
pause; the lower-level admission gate alone is a different mechanism.

For a QA revision, compare the latest issue result comment with the PR head;
the PR description retains the original attempt. Review captured feedback and
the new verification before accepting the revision. Follow [QA feedback](qa-feedback.md).

[Dated task records](../evidence/index.md) retain actual verification environments,
failed attempts, owner acceptance and limitations. Judge each run against its
recorded test coverage; current discovery does not retroactively reverify old work.

For the current game, compare the named Node results with the scoring and turn
criteria and perform the relevant browser checks in [the product guide](../product/README.md).
Automated logic checks do not establish browser usability or complete Scrabble
rules. The owner can delete a merged task branch after confirming merge;
tracking relies on the exact PR/SHA and durable receipts.
