"""Run a suite of cases and collect summaries. Sequential for now; parallelize in M2."""

from __future__ import annotations

from dataclasses import dataclass

from .cases import Case
from .client import CervelloClient
from .scoring import SuiteScore, score
from .trajectory import TrajectorySummary, summarize


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class SuiteResult:
    runs: list[TrajectorySummary]
    score: SuiteScore


def run_suite(
    cases: list[Case],
    client: CervelloClient,
    replay: str = "off",
    max_cost_usd: float | None = None,
) -> SuiteResult:
    runs: list[TrajectorySummary] = []
    spent = 0.0
    for case in cases:
        if max_cost_usd is not None and spent >= max_cost_usd:
            raise BudgetExceeded(f"spent ${spent:.4f} of ${max_cost_usd:.2f} before {case.case_id}")
        run_id = client.run_case(case, replay=replay)
        summary = summarize(client.trajectory(run_id))
        spent += summary.total_cost_usd
        runs.append(summary)
    return SuiteResult(runs=runs, score=score(runs))
