"""Suite-level metrics. Definitions mirror docs/metrics.md (ADR-007 is the source of truth)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .trajectory import TrajectorySummary

GATE_RESOLVE_MIN = 0.70
GATE_REVISION_MAX = 0.25
GATE_WEEKS = 4

#data class
@dataclass
class SuiteScore:
    cases: int
    merged: int
    resolve_rate: float
    revision_rate: float
    total_cost_usd: float
    cost_per_merged_pr: float | None  # None when nothing merged
    mean_wall_clock_s: float

    def to_dict(self) -> dict:
        return asdict(self)


def score(runs: list[TrajectorySummary]) -> SuiteScore:
    n = len(runs)
    merged = [r for r in runs if r.merged]
    revised = [r for r in merged if r.revision_rounds > 0]
    total_cost = sum(r.total_cost_usd for r in runs)  # failed runs count toward cost
    return SuiteScore(
        cases=n,
        merged=len(merged),
        resolve_rate=len(merged) / n if n else 0.0,
        revision_rate=len(revised) / len(merged) if merged else 0.0,
        total_cost_usd=round(total_cost, 6),
        cost_per_merged_pr=round(total_cost / len(merged), 6) if merged else None,
        mean_wall_clock_s=sum(r.wall_clock_s for r in runs) / n if n else 0.0,
    )


def gate_passes(weekly: list[SuiteScore]) -> bool:
    """Earned-trust auto-merge gate: last GATE_WEEKS consecutive weeks all meet both thresholds."""
    if len(weekly) < GATE_WEEKS:
        return False
    return all(
        w.resolve_rate >= GATE_RESOLVE_MIN and w.revision_rate <= GATE_REVISION_MAX
        for w in weekly[-GATE_WEEKS:]
    )
