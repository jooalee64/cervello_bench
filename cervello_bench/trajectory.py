"""Parse a Cervello trajectory export (hook 2) into per-role cost, tokens and latency.

The event shape follows docs/hooks.md. Adapt `_event_*` helpers once the real
export shape is known; keep the RoleStats/TrajectorySummary outputs stable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

ROLES = ("classifier", "planner", "fixer", "reviewer")


@dataclass
class RoleStats:
    llm_calls: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0


@dataclass
class TrajectorySummary:
    run_id: str
    roles: dict[str, RoleStats] = field(default_factory=dict)
    total_cost_usd: float = 0.0
    wall_clock_s: float = 0.0
    hottest_step: int | None = None  # step with the highest cost
    pr_opened: bool = False
    merged: bool = False
    revision_rounds: int = 0


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s) if s else None


def summarize(traj: dict) -> TrajectorySummary:
    events = sorted(traj.get("events", []), key=lambda e: e.get("step", 0))
    out = TrajectorySummary(run_id=traj["run_id"])
    starts, ends = [], []
    hottest_cost = -1.0

    for e in events:
        role = e.get("role", "unknown")
        st = out.roles.setdefault(role, RoleStats())
        etype = e.get("type")
        if etype == "llm_call":
            st.llm_calls += 1
        elif etype == "tool_call":
            st.tool_calls += 1
        st.input_tokens += int(e.get("input_tokens", 0))
        st.output_tokens += int(e.get("output_tokens", 0))
        cost = float(e.get("cost_usd", 0.0))
        st.cost_usd += cost
        a, b = _ts(e.get("started_at")), _ts(e.get("ended_at"))
        if a and b:
            st.seconds += (b - a).total_seconds()
            starts.append(a)
            ends.append(b)
        if cost > hottest_cost:
            hottest_cost, out.hottest_step = cost, e.get("step")

    out.total_cost_usd = sum(r.cost_usd for r in out.roles.values())
    if starts and ends:
        out.wall_clock_s = (max(ends) - min(starts)).total_seconds()

    oc = traj.get("outcome", {})
    out.pr_opened = bool(oc.get("pr_opened", False))
    out.merged = bool(oc.get("merged", False))
    out.revision_rounds = int(oc.get("revision_rounds", 0))
    return out
