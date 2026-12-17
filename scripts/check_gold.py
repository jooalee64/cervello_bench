"""Check that each case fails at pinned_sha and passes with the gold patch."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cervello_bench.goldcheck import check_suite


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", default="benchmarks/cases")
    p.add_argument("--gold", default="benchmarks/gold")
    p.add_argument("--mode", choices=["auto", "local", "docker"], default="auto")
    p.add_argument("--work", default=".cache/goldcheck")
    p.add_argument("--out", default="results/gold_check.json")
    p.add_argument("--no-pull", action="store_true")
    p.add_argument("--prune", action="store_true", help="remove each Docker image after checking")
    p.add_argument("--limit", type=int, default=0, help="check only the first N cases")
    a = p.parse_args(argv)

    results = check_suite(
        a.cases,
        a.gold,
        mode=a.mode,
        work_root=a.work,
        pull=not a.no_pull,
        prune=a.prune,
        limit=a.limit,
    )
    payload = {
        "cases": len(results),
        "ok": sum(1 for r in results if r.ok),
        "results": [r.to_dict() for r in results],
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n")
    for r in results:
        mark = "ok" if r.ok else r.status
        print(f"{r.case_id}: {mark}")
    print(f"{payload['ok']}/{payload['cases']} passed gold check")
    return 0 if payload["ok"] == payload["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
