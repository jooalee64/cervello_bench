"""Print a stage-level failure report for one session or a directory of sessions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cervello_bench.stages import analyze_dir, analyze_path, reports_to_json, reports_to_markdown


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", help="session JSON file or directory of session JSON files")
    p.add_argument("--out", help="optional directory or JSON path for the report")
    p.add_argument("--markdown", action="store_true", help="print markdown instead of JSON")
    a = p.parse_args(argv)

    target = Path(a.path)
    reports = analyze_dir(target) if target.is_dir() else [analyze_path(target)]
    payload = reports_to_json(reports)
    markdown = reports_to_markdown(reports)
    text = markdown if a.markdown else json.dumps(payload, indent=2) + "\n"

    if a.out:
        out = Path(a.out)
        if out.suffix.lower() == ".json":
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(payload, indent=2) + "\n")
        else:
            out.mkdir(parents=True, exist_ok=True)
            (out / "results.json").write_text(json.dumps(payload, indent=2) + "\n")
            (out / "report.md").write_text(markdown)
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
