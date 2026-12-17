"""Convert SWE-bench Verified rows into ticket cases. Stdlib only; no LLM calls."""

from __future__ import annotations

import json
import random
import re
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path

DATASET = "SWE-bench/SWE-bench_Verified"
ROWS_URL = (
    "https://datasets-server.huggingface.co/rows"
    "?dataset={dataset}&config=default&split=test&offset={offset}&length={length}"
)
PAGE_SIZE = 100
DEFAULT_N = 50
DEFAULT_SEED = 42
STAGE = "dogfood"

DIFF_GIT = re.compile(r"^diff --git a/(.+?) b/(.+)$", re.MULTILINE)
TEST_PATH = re.compile(
    r"(^|/)(tests?|testing)/|(^|/)test_[^/]+\.py$|_test\.py$|(^|/)conftest\.py$"
)
TEST_BLOCK = re.compile(
    r": '>>>>> Start Test Output'\n(?P<body>.*?)\n: '>>>>> End Test Output'",
    re.DOTALL,
)
REQUIRED_ROW_FIELDS = ("instance_id", "repo", "base_commit", "problem_statement", "patch")

Opener = Callable[..., object]


def _as_list(value) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str):
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(v) for v in parsed]
        raise ValueError(f"expected a JSON list, got {type(parsed).__name__}")
    raise ValueError(f"expected a list, got {type(value).__name__}")


def fetch_verified(
    *,
    opener: Opener | None = None,
    page_size: int = PAGE_SIZE,
    dataset: str = DATASET,
) -> list[dict]:
    """Download every Verified row from the Hugging Face datasets server."""
    opener = opener or urllib.request.urlopen
    encoded = urllib.parse.quote(dataset, safe="")
    rows: list[dict] = []
    offset = 0
    total: int | None = None
    while total is None or offset < total:
        url = ROWS_URL.format(dataset=encoded, offset=offset, length=page_size)
        with opener(url) as resp:
            payload = json.loads(resp.read().decode())
        page = payload.get("rows") or []
        if total is None:
            total = int(payload.get("num_rows_total") or 0)
        if not page:
            break
        for item in page:
            rows.append(item["row"] if isinstance(item, dict) and "row" in item else item)
        offset += len(page)
        if payload.get("partial") is False and offset >= (total or 0):
            break
    if total and len(rows) != total:
        raise RuntimeError(f"fetched {len(rows)} rows, expected {total}")
    return rows


def load_jsonl(path: str | Path) -> list[dict]:
    rows = []
    for line in Path(path).read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def dump_jsonl(rows: Iterable[dict], path: str | Path) -> None:
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def pick_subset(rows: list[dict], n: int = DEFAULT_N, seed: int = DEFAULT_SEED) -> list[dict]:
    """Repo-stratified sample with largest-remainder allocation and a fixed seed."""
    if n <= 0:
        raise ValueError("n must be positive")
    if n > len(rows):
        raise ValueError(f"asked for {n} cases, dataset has {len(rows)}")
    by_repo: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_repo[row["repo"]].append(row)
    for items in by_repo.values():
        items.sort(key=lambda r: r["instance_id"])

    total = len(rows)
    quotas: dict[str, int] = {}
    remainders: list[tuple[float, str]] = []
    allocated = 0
    for repo, items in by_repo.items():
        exact = n * len(items) / total
        quota = int(exact)
        quotas[repo] = quota
        allocated += quota
        remainders.append((exact - quota, repo))
    remainders.sort(key=lambda item: (-item[0], item[1]))
    i = 0
    while allocated < n:
        repo = remainders[i % len(remainders)][1]
        if quotas[repo] < len(by_repo[repo]):
            quotas[repo] += 1
            allocated += 1
        i += 1
        if i > n * len(remainders) + len(remainders):
            raise RuntimeError("could not allocate subset quotas")

    rng = random.Random(seed)
    picked: list[dict] = []
    for repo in sorted(by_repo):
        k = quotas[repo]
        if k:
            picked.extend(rng.sample(by_repo[repo], k))
    picked.sort(key=lambda r: r["instance_id"])
    if len(picked) != n:
        raise RuntimeError(f"picked {len(picked)} cases, expected {n}")
    return picked


def patch_paths(patch: str) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()
    for match in DIFF_GIT.finditer(patch or ""):
        path = match.group(2)
        if path not in seen:
            seen.add(path)
            paths.append(path)
    return paths


def truth_files(patch: str) -> list[str]:
    paths = patch_paths(patch)
    source = [p for p in paths if not TEST_PATH.search(p)]
    return source or paths


def split_problem(text: str) -> tuple[str, str]:
    lines = (text or "").strip().splitlines()
    if not lines:
        raise ValueError("problem_statement is empty")
    title = lines[0].lstrip("#").strip()
    body = "\n".join(lines[1:]).strip()
    return title, body or title


def extract_test_cmd(eval_script: str | None) -> str:
    if not eval_script:
        return ""
    match = TEST_BLOCK.search(eval_script)
    if not match:
        return ""
    lines = [ln.rstrip() for ln in match.group("body").splitlines() if ln.strip()]
    return "\n".join(lines)


def hidden_test_cmd(row: dict) -> str:
    extracted = extract_test_cmd(row.get("eval_script"))
    if extracted:
        return extracted
    tests = _as_list(row.get("FAIL_TO_PASS"))
    if not tests:
        raise ValueError(f"{row.get('instance_id')}: no hidden tests")
    return "python -m pytest -q " + " ".join(tests)


def convert_row(row: dict) -> tuple[dict, dict]:
    missing = [k for k in REQUIRED_ROW_FIELDS if not row.get(k)]
    if missing:
        raise ValueError(f"row missing fields: {missing}")
    title, body = split_problem(row["problem_statement"])
    ticket = {
        "id": row["instance_id"],
        "stage": STAGE,
        "repo_url": f"https://github.com/{row['repo']}",
        "base_branch": "main",
        "ticket_title": title,
        "ticket_body": body,
        "truth_files": truth_files(row["patch"]),
        "hidden_test_cmd": hidden_test_cmd(row),
        "pinned_sha": row["base_commit"],
    }
    gold = {
        "id": row["instance_id"],
        "repo": row["repo"],
        "pinned_sha": row["base_commit"],
        "patch": row["patch"],
        "test_patch": row.get("test_patch") or "",
        "fail_to_pass": _as_list(row.get("FAIL_TO_PASS")),
        "pass_to_pass": _as_list(row.get("PASS_TO_PASS")),
        "eval_script": row.get("eval_script") or "",
        "image": row.get("image") or "",
        "log_parser": row.get("log_parser") or "",
        "version": row.get("version") or "",
    }
    return ticket, gold


def to_bench_case(ticket: dict) -> dict:
    repo = ticket["repo_url"].removeprefix("https://github.com/")
    report = ticket["ticket_title"]
    if ticket.get("ticket_body") and ticket["ticket_body"] != ticket["ticket_title"]:
        report = f"{ticket['ticket_title']}\n\n{ticket['ticket_body']}"
    return {
        "case_id": ticket["id"],
        "repo": repo,
        "base_sha": ticket["pinned_sha"],
        "bug_report": report,
        "language": "python",
        "labels": ["swe-bench-verified"],
        "expected_files": list(ticket.get("truth_files") or []),
    }


def write_cases(
    rows: list[dict],
    out_dir: str | Path,
    *,
    ids: list[str] | None = None,
) -> list[str]:
    root = Path(out_dir)
    cases_dir = root / "cases"
    gold_dir = root / "gold"
    cases_dir.mkdir(parents=True, exist_ok=True)
    gold_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    wanted = set(ids) if ids is not None else None
    for row in rows:
        if wanted is not None and row.get("instance_id") not in wanted:
            continue
        ticket, gold = convert_row(row)
        case_id = ticket["id"]
        (cases_dir / f"{case_id}.json").write_text(json.dumps(ticket, indent=2) + "\n")
        (gold_dir / f"{case_id}.json").write_text(json.dumps(gold, indent=2) + "\n")
        written.append(case_id)
    if ids is not None:
        missing = [i for i in ids if i not in written]
        if missing:
            raise ValueError(f"ids not found in rows: {missing}")
        (root / "subset_ids.txt").write_text("\n".join(ids) + "\n")
    else:
        (root / "subset_ids.txt").write_text("\n".join(written) + "\n")
    return written


if __name__ == "__main__":
    print("Fetching SWE-bench Verified...")
    rows = fetch_verified()

    print(f"Downloaded {len(rows)} cases")

    print("Selecting 50 cases...")
    selected = pick_subset(
        rows,
        n=50,
        seed=42,
    )

    print("Writing CervelloBench cases...")
    written = write_cases(
        selected,
        "benchmarks/swebench_verified",
    )

    print(f"Done! Wrote {len(written)} cases.")
