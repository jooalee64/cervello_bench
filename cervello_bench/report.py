"""Markdown report and JSON results (leaderboard-ready)."""

from __future__ import annotations

import json
from dataclasses import asdict

from .runner import SuiteResult

SCHEMA_VERSION = 1


def to_json(result: SuiteResult) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "score": result.score.to_dict(),
        "runs": [asdict(r) for r in result.runs],
    }


def to_markdown(result: SuiteResult) -> str:
    s = result.score
    cpm = f"${s.cost_per_merged_pr:.4f}" if s.cost_per_merged_pr is not None else "n/a"
    lines = [
        "## CervelloBench",
        "",
        (
            f"**{s.merged}/{s.cases} merged** · resolve {s.resolve_rate:.0%} · "
            f"revision {s.revision_rate:.0%} · cost per merged PR {cpm}"
        ),
        "",
        "| Run | Merged | Revisions | Cost (USD) | Wall-clock (s) | Hottest step |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in result.runs:
        lines.append(
            f"| {r.run_id} | {'yes' if r.merged else 'no'} | {r.revision_rounds} | "
            f"{r.total_cost_usd:.4f} | {r.wall_clock_s:.0f} | {r.hottest_step} |"
        )
    return "\n".join(lines) + "\n"


def dump(result: SuiteResult, path: str) -> None:
    with open(path, "w") as f:
        json.dump(to_json(result), f, indent=2)
