"""How the bench talks to Cervello. See docs/hooks.md for the proposed contract."""

from __future__ import annotations

import hashlib
from typing import Protocol

from .cases import Case


class CervelloClient(Protocol):
    def run_case(self, case: Case, replay: str = "off") -> str:
        """Start a run for `case`, block until done, return run_id."""

    def trajectory(self, run_id: str) -> dict:
        """Return the hook-2 trajectory export for a finished run."""


class HttpCervelloClient:
    """Client for hooks 1 and 2 on staging. TODO(M2): implement once hooks land."""

    def __init__(self, base_url: str, token: str, timeout_s: float = 1800):
        if "prod" in base_url:
            raise ValueError("CervelloBench must never target production")
        self.base_url, self.token, self.timeout_s = base_url.rstrip("/"), token, timeout_s

    def run_case(self, case: Case, replay: str = "off") -> str:
        raise NotImplementedError("POST /bench/run then poll GET /bench/run/{run_id}")

    def trajectory(self, run_id: str) -> dict:
        raise NotImplementedError("GET /bench/trajectory/{run_id}")


class FakeCervelloClient:
    """Deterministic offline client for tests and local development.

    Outcome is derived from a hash of case_id so the same suite always scores the same.
    """

    def __init__(self):
        self._runs: dict[str, Case] = {}

    def run_case(self, case: Case, replay: str = "off") -> str:
        run_id = f"fake-{case.case_id}"
        self._runs[run_id] = case
        return run_id

    def trajectory(self, run_id: str) -> dict:
        case = self._runs[run_id]
        h = int(hashlib.sha256(case.case_id.encode()).hexdigest(), 16)
        merged = h % 10 < 7
        events = []
        for i, role in enumerate(("classifier", "planner", "fixer", "reviewer"), start=1):
            events.append({
                "step": i, "role": role, "type": "llm_call", "model": "fake",
                "input_tokens": 1000 * i, "output_tokens": 200 * i,
                "cost_usd": round(0.002 * i * (1 + h % 3), 6),
                "started_at": f"2026-01-01T00:00:{i * 10:02d}Z",
                "ended_at": f"2026-01-01T00:00:{i * 10 + 5:02d}Z",
            })
        return {
            "run_id": run_id,
            "events": events,
            "outcome": {"pr_opened": True, "merged": merged, "revision_rounds": (h >> 4) % 2},
        }
