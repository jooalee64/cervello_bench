"""cervello-bench CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .cases import load_suite
from .client import FakeCervelloClient, HttpCervelloClient
from .report import dump, to_markdown
from .runner import SuiteResult, run_suite
from .scoring import SuiteScore, gate_passes
from .trajectory import TrajectorySummary


def _client(kind: str):
    if kind == "fake":
        return FakeCervelloClient()
    return HttpCervelloClient(os.environ["CERVELLO_BENCH_URL"], os.environ["CERVELLO_BENCH_TOKEN"])


def _load_result(path: str) -> SuiteResult:
    d = json.loads(Path(path).read_text())
    runs = [TrajectorySummary(**{k: v for k, v in r.items() if k != "roles"}) for r in d["runs"]]
    return SuiteResult(runs=runs, score=SuiteScore(**d["score"]))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="cervello-bench")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run a suite")
    r.add_argument("--suite", default="cases/")
    r.add_argument("--client", choices=["fake", "http"], default="fake")
    r.add_argument("--replay", choices=["off", "record", "replay"], default="off")
    r.add_argument("--max-cost-usd", type=float, default=None)
    r.add_argument("--out", default="results/")

    rep = sub.add_parser("report", help="print markdown for a results file")
    rep.add_argument("results")

    g = sub.add_parser("gate", help="check the auto-merge gate over weekly results files")
    g.add_argument("weekly", nargs="+", help="results files, oldest first")

    a = p.parse_args(argv)

    if a.cmd == "run":
        result = run_suite(load_suite(a.suite), _client(a.client), a.replay, a.max_cost_usd)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        dump(result, str(out / "latest.json"))
        print(to_markdown(result))
        return 0
    if a.cmd == "report":
        print(to_markdown(_load_result(a.results)))
        return 0
    if a.cmd == "gate":
        weekly = [_load_result(w).score for w in a.weekly]
        ok = gate_passes(weekly)
        print("gate: PASS" if ok else "gate: FAIL")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
