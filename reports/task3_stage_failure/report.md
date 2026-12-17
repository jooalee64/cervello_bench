# Task 3 · Stage-level failure analyzer

Status: implemented and verified against mock and documented-shaped fixtures.

**Production Cervello audit events were not available.** Results below are mock-only or fixture-only.

## Method

`cervello_bench.stages.analyze_session` maps evidence onto triage → plan → execute → review and names the first unrecovered failed stage. Missing evidence is not treated as failure.

## Results

| Session | Source | Verdict | First failure | Triage | Plan | Execute | Review |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hook2-unlabeled-mock-fields | hook2 | insufficient_evidence | — | unknown | unknown | unknown | unknown |
| hook2-success | hook2 | success | — | ok | ok | ok | ok |
| hook2-unmerged | hook2 | success | — | ok | ok | ok | ok |
| mock-conflict | mock | insufficient_evidence | — | unknown | unknown | unknown | unknown |
| mock-duplicate | mock | success | — | ok | ok | ok | ok |
| mock-fail-execute | mock | failed | execute | ok | ok | failed | not_reached |
| mock-fail-plan | mock | failed | plan | ok | failed | not_reached | not_reached |
| mock-fail-review | mock | failed | review | ok | ok | ok | failed |
| mock-fail-triage | mock | failed | triage | failed | not_reached | not_reached | not_reached |
| mock-retry-failed | mock | failed | execute | ok | ok | failed | not_reached |
| mock-retry-recovered | mock | success | — | ok | ok | ok | ok |
| mock-skipped-plan | mock | success | — | ok | skipped | ok | ok |
| mock-success | mock | success | — | ok | ok | ok | ok |
| review-failed-1 | review_report | failed | review | unknown | unknown | unknown | failed |
| ses_3 | server_session | insufficient_evidence | — | unknown | unknown | unknown | unknown |
| ses_2 | server_session | insufficient_evidence | — | unknown | unknown | unknown | unknown |

Verified counts: 16 sessions; success 6 (37.5%); failed 6 (37.5%); insufficient_evidence 4 (25.0%).

## Known limitations

- No production audit log was analyzed.
- Hook 2 remains proposed.
- Mock-only failure fields require `mock: true`.
- See `verification.md` for Phase 4 evidence.
