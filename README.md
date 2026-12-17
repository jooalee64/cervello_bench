# CervelloBench

CervelloBench replays a fixed set of real bug reports through Cervello and scores each run. A run passes or fails on resolve rate, revision rate, cost per merged PR and wall-clock time, with a breakdown by agent role (Classifier, Planner, Fixer, Reviewer).

Owner: Jooa (Evelyn) Lee · Sponsor: Adam

## Why it exists

- Every change to prompts, models or agent roles needs a number before it ships.
- The earned-trust auto-merge gate (70% resolve, ≤25% revision, four consecutive weeks) needs trustworthy measurement.
- The public leaderboard (ADR-008) needs a reproducible results file.

## Access model

The bench treats Cervello as a black box plus three small hooks. Jooa has write access here and read-only access to the main repo.

```
cervello-bench (this repo, Jooa writes)      cervello (main repo, Adam writes)
  cases/  ─────────── run case ──────────────▶  POST /bench/run          (hook 1)
  runner  ◀────────── trajectory ────────────   GET  /bench/trajectory   (hook 2)
  replay  ─────────── cache mode ────────────▶  CERVELLO_REPLAY env flag (hook 3)
  report  ◀────────── PR trigger ────────────   workflow dispatch on agent-code PRs
```

The hook contracts are in [docs/hooks.md](docs/hooks.md). They are **proposed** until Adam lands them in the main repo. Until then, the runner uses `FakeCervelloClient` so everything here can be built and tested offline.

## Plan

| Phase | Days | Ships | Gate |
| --- | --- | --- | --- |
| Ramp | 1–30 | Case schema, trajectory parser (per-role report), cost-per-merged-PR calc | Parser and cost calc merged and tested |
| Build | 31–60 | Replay runner on a 20-case golden set, auto-merge gate monitor | 20-case replay runs in CI |
| Own | 61–90 | PR trigger from main repo, review-action capture, leaderboard results file | Every agent-code PR gets a bench result |

Milestone task lists live in [docs/PLAN.md](docs/PLAN.md).

## Layout

```
cervello_bench/
  cases.py        case schema + loader
  client.py       CervelloClient protocol, HTTP client (stub), FakeCervelloClient
  trajectory.py   parse a trajectory into per-role cost / tokens / latency
  scoring.py      resolve, revision, cost-per-merged-PR, gate check
  runner.py       run a suite of cases, collect results
  report.py       markdown + JSON (leaderboard) output
  stages.py       stage status + first failure from session audit events
  cli.py          `cervello-bench run|report|gate`
cases/            golden set, one JSON file per case
benchmarks/       SWE-bench Verified ticket cases + gold sidecars
scripts/          convert_swebench.py, check_gold.py, stage_report.py
docs/             plan, hook contracts, metric definitions
tests/            pytest, runs offline
```

## Quickstart

```bash
pip install -e ".[dev]"
pytest
cervello-bench run --suite cases/ --client fake --out results/
cervello-bench report results/latest.json
python scripts/convert_swebench.py --download --n 50 --out benchmarks
python scripts/check_gold.py --cases benchmarks/cases --gold benchmarks/gold --mode docker --prune
python scripts/stage_report.py tests/fixtures/sessions --out reports/task3_stage_failure
```

## Rules

- Never point the bench at production. Staging or local only.
- Stay under the agreed API spend cap; `--max-cost-usd` is enforced by the runner.
- Metric definitions follow ADR-007. If the code and the ADR disagree, open an issue and ask; don't pick silently.
