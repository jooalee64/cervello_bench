# Metric definitions

Source of truth is ADR-007 in the main repo. This file restates what the code implements; if they differ, ADR-007 wins and this file plus `scoring.py` get fixed.

| Metric | Definition (as implemented) |
| --- | --- |
| Resolve rate | merged PRs / cases run |
| Revision rate | merged PRs that needed ≥1 revision round / merged PRs |
| Cost per merged PR | total model + tool cost across **all** runs in the suite / merged PRs (failed runs count toward cost) |
| Wall-clock | first event start to last event end, per run |
| Auto-merge gate | resolve rate ≥ 70% and revision rate ≤ 25% in each of the last 4 consecutive weekly windows |

Open question for Adam: does ADR-007 count failed runs' cost in the numerator? The code assumes yes.
