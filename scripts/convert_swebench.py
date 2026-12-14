"""Download SWE-bench Verified and write ticket cases plus gold sidecars."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cervello_bench.swebench import (
    DEFAULT_N,
    DEFAULT_SEED,
    dump_jsonl,
    fetch_verified,
    load_jsonl,
    pick_subset,
    write_cases,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", help="JSONL dump of Verified rows; downloads if omitted")
    p.add_argument("--download", action="store_true", help="fetch Verified from Hugging Face")
    p.add_argument("--dump", default="data/swebench_verified.jsonl")
    p.add_argument("--n", type=int, default=DEFAULT_N)
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--out", default="benchmarks")
    p.add_argument("--ids", help="optional frozen id list, one instance_id per line")
    a = p.parse_args(argv)

    if a.input:
        rows = load_jsonl(a.input)
    elif a.download or not Path(a.dump).exists():
        rows = fetch_verified()
        dump_jsonl(rows, a.dump)
    else:
        rows = load_jsonl(a.dump)

    if a.ids:
        ids = [line.strip() for line in Path(a.ids).read_text().splitlines() if line.strip()]
        chosen = [row for row in rows if row["instance_id"] in set(ids)]
        written = write_cases(chosen, a.out, ids=ids)
    else:
        chosen = pick_subset(rows, n=a.n, seed=a.seed)
        ids = [row["instance_id"] for row in chosen]
        written = write_cases(chosen, a.out, ids=ids)
    print(f"wrote {len(written)} cases to {a.out}/cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
