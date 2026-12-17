# Submission cleanup — 17 December 2026

## Purpose and boundary

Owner-authorized interactive maintenance prepares the existing prototype and a
new Danish Markdown report for submission. It is not a genuine issue-driven
factory task and adds no run to the assignment tally. No service, live workflow,
scheduling, approval, merge, runtime volume or completed history was changed.
PDF generation is deferred at the owner's request.

Pre-cleanup source is [7662d27](https://github.com/MBroholm/software-factory/tree/7662d27df8bd2aeb7c5ebc14c87c8b129d9cd691).
Existing uncommitted additions to the simplification plan, evidence index and
handoff, plus the #55 completion JSON, were retained. The plan's full dated content
is preserved in [simplification history](maintenance/simplification-history-through-20261217.md);
the maintained path now holds a short submission checklist.

## Removed, retained and organized

- Removed 38 historical `specs/` documents and obsolete SpecKit development skills,
  scripts, templates, integration settings and generated pointer. Only the governing
  `.specify/memory/constitution.md` remains from that tooling directory. The
  constitution's historical references do not require reinstalling the tooling.
- Removed the superseded report HTML, Python renderer and old generated PDF. The
  new report is [docs/report.md](../docs/report.md); no replacement renderer or PDF
  was generated. The standalone architecture SVG was redrawn to show the current
  runner-mediated GitHub path and separate Gemini refinement route.
- Removed the two completed Fedora retirement plans from maintained documentation.
  They remain in Git at the pre-cleanup revision; this removal authorizes no new
  resource deletion. Earlier evidence still records retirement and its boundaries.
- Moved 14 dated maintenance/adoption/diagnostic documents and patch artifacts into
  [maintenance evidence](maintenance/README.md). Their observations and dates remain.
- Replaced the sprawling active simplification backlog with a bounded checklist
  and disclosed limits. Rewrote root navigation and the refinement design/example;
  updated agent instructions to the owner's submission priority.
- Preserved factory runtime modules, product source/tests, Compose definitions,
  workflow generators and exported JSON, dependency locks and operational tooling.
  The internal `executor` package is used by the runner, not a retired service.
  Evaluation helpers and native probes remain because they support retained methods
  and safety evidence; absence from the default regression is not proof of disuse.

The removed executable code was SpecKit development scaffolding and the old report
renderer. Searches of factory source, Compose and container inputs found no runtime
references to SpecKit/specification paths. The scaffolding referenced itself and
obsolete planning workflows; the renderer consumed only the removed old report.
No runtime code was declared unused on filename or static import count alone.
Public runtime APIs, stored formats and task workflow behavior are unchanged.

## Report basis

The report covers the brief's seven topics, links the exact prompt and template,
includes an authentic #55 refinement and evaluates seven distinct real tasks.
Issue/PR links, failed attempts, verified-candidate identities and dated test
results remain in the original evidence. No new browser acceptance or live
qualification is claimed. Student fields remain for the owner; reflection uses
owner-reported experience with excessive AI/SpecKit scope and documented recovery.

The [cost/usage note](submission-cost-and-usage-20261217.json) records the owner's
free Gemini key and 179 DKK/month ChatGPT Plus subscription for coding and local
development. A partial local session-counter inspection cannot establish unique
project tokens, billing or per-task cost; no raw conversations or credentials were
copied. Read-only GitHub API inspection confirmed the repository is public and
retrieved the authentic refinement comment (548 prompt / 76 output tokens).

## Validation

Tests use temporary
fixtures and fake transports; they do not activate workflows or contact a model.
The initial sandbox run could not bind temporary local sockets and reported six
failed groups, including timeouts. That is an environment-limited run, not passing
baseline evidence. The same full suite was rerun with socket-capable local execution.

The rerun passed **all 16 groups and 627 checks**, with no failures, errors or
skips. Python 3.12.14 and all 20 pinned dependencies matched the lock. The groups
include runner/executor/gateway suites, all product tests, offline Compose,
four generator consistency checks and workflow/publication/collector fixtures.
[Structured results](submission-validation-20261217.json) retain the environment,
base revision, unchanged-runtime manifest and report hashes. Native isolation
probes were not repeated because runtime/isolation code did not change.

Markdown link and heading checks cover maintained guides and retained evidence.
Historical broken links to previously retired guides were repaired to verified
Git revisions, rather than recreating obsolete files. The architecture SVG was
rendered to a temporary PNG and visually inspected. Whitespace, accidental-secret
patterns and deliverable coverage were also checked; no PDF was generated.


## Owner actions

Review the Markdown report and cleanup diff, fill name/student details and confirm
the personal reflection. The report is approximately 1,750 whitespace-delimited
words including table entries and links; final page count has not been measured.
Later render it and check the five-page limit. Local edits still need a reviewed
commit/push to become visible in the public repository. Submit the final report
and repository link through WISEflow. No operational adoption is needed for this pass.

## Subsequent sanity review — 17 December

The working tree subsequently includes separate owner-authorized #56 reboot
recovery work: `reconciler.py` and its recovery tests, plus dated recovery evidence.
The original 627-check result above describes the earlier cleanup tree, not this
new runtime revision. The report and root status now include the recorded #56
recovery and unpublished-workflow state. No recovery or publishing was performed
as part of the sanity review. See [the sanity-check record](submission-sanity-20261217.json)
for current-tree checks and the distinction between these changes.

Combined-tree sanity regression: **629 checks across all 16 groups passed**,
with no failures, errors or skips. This includes the two newer reconciler tests.
