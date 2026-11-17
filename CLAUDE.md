# CLAUDE.md — CervelloBench

You are implementing CervelloBench, the replay benchmark for Cervello's agent pipeline (Classifier → Planner → Fixer → Reviewer). Read README.md, docs/PLAN.md, docs/hooks.md and docs/metrics.md before changing code.

## Ground rules

- This repo talks to Cervello only through `CervelloClient` (cervello_bench/client.py). Never import from or copy code out of the main Cervello repo.
- Never target production. `HttpCervelloClient` refuses URLs containing "prod"; keep that check.
- Metric definitions come from ADR-007 via docs/metrics.md. If you need to change a definition, stop and write the question in an issue instead.
- Keep `FakeCervelloClient` working and deterministic; all tests must pass offline with no secrets.
- Keep the core package stdlib-only. `httpx` is allowed only inside `HttpCervelloClient` (optional `http` extra).
- The JSON results schema (`report.to_json`) is a public contract for the leaderboard. Any change bumps `SCHEMA_VERSION` and updates the README.

## Workflow

- Work milestone by milestone from docs/PLAN.md. One small PR per checkbox where possible, and tick the box in the same PR.
- Every PR: `ruff check .` and `pytest -q` green; new behavior has a test.
- Before M2 work that needs real hooks, check whether docs/hooks.md still says "proposed". If it does, build against the fake client and leave a clear `TODO(hooks)`.

## Commands

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
cervello-bench run --suite cases/ --client fake --out results/
```

## Current state (as of branch creation)

- Done: case schema + loader, trajectory summarizer (per-role stats, hottest step), suite scoring, auto-merge gate check, sequential runner with budget stop, markdown/JSON report, CLI, fake client, CI workflow.
- Stubbed: `HttpCervelloClient` (waits on hooks 1–2), replay mode (hook 3), PR comment posting (M3), review-action capture (M3).
- Cases in `cases/` are placeholders (`repo: PLACEHOLDER/...`). Replace with real golden cases in M2.
