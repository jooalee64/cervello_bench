# CervelloBench plan

Each milestone is a set of small PRs into `main` of this repo. Open questions go in GitHub issues tagged `question`.

## M1 · Ramp (days 1–30)

- [ ] Run `pytest` green from a fresh clone; fix anything in this README that was wrong
- [ ] `cases.py`: finalize case schema with Adam (repo, base SHA, bug report text, expected files touched, labels)
- [ ] `trajectory.py`: parse a real trajectory export into per-role tokens, cost, latency, tool calls
- [ ] Flag the most expensive step per run (the "hot kernel" of each trajectory)
- [ ] `scoring.py`: cost per merged PR matching ADR-007; hand-check against 10 real runs
- [ ] `cervello-bench report` prints a per-run markdown breakdown

**Gate:** parser + cost calc merged, tested against real exported trajectories.

## M2 · Build (days 31–60)

- [ ] Collect 20 golden cases from real bug reports (mixed languages and repo sizes)
- [ ] `HttpCervelloClient` against hook 1 + hook 2 on staging
- [ ] Replay mode (hook 3): second run of a case costs ~0 and produces the same trajectory
- [ ] `runner.py`: parallel runs, per-case timeout, `--max-cost-usd` hard stop
- [ ] `cervello-bench gate`: rolling 4-week resolve and revision rates vs the 70% / 25% auto-merge gate
- [ ] GitHub Action: `workflow_dispatch` runs the suite and uploads results

**Gate:** 20-case replay runs in CI, results stable across two runs.

## M3 · Own (days 61–90)

- [ ] `repository_dispatch` from main repo on PRs touching prompts or agent code
- [ ] Post a diff vs `main` baseline as a PR comment (resolve, revision, cost, per-role deltas)
- [ ] Review-action capture: ingest approvals, change requests and edits on Cervello PRs into results
- [ ] `results/leaderboard.json` in a stable, documented schema
- [ ] Grow golden set beyond 20 with labels

**Gate:** every agent-code PR in the main repo carries a CervelloBench result.
