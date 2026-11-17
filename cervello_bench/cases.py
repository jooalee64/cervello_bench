"""Benchmark case schema and loader. One JSON file per case under cases/."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Case:
    case_id: str
    repo: str
    base_sha: str
    bug_report: str
    language: str = ""
    labels: tuple[str, ...] = field(default_factory=tuple)
    # Files a correct fix is expected to touch; used as a weak sanity check, not a grader.
    expected_files: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, d: dict) -> Case:
        missing = {"case_id", "repo", "base_sha", "bug_report"} - d.keys()
        if missing:
            raise ValueError(f"case missing fields: {sorted(missing)}")
        return cls(
            case_id=d["case_id"],
            repo=d["repo"],
            base_sha=d["base_sha"],
            bug_report=d["bug_report"],
            language=d.get("language", ""),
            labels=tuple(d.get("labels", ())),
            expected_files=tuple(d.get("expected_files", ())),
        )


def load_suite(path: str | Path) -> list[Case]:
    """Load every *.json case in a directory, sorted by case_id. Rejects duplicate ids."""
    root = Path(path)
    cases = [Case.from_dict(json.loads(p.read_text())) for p in sorted(root.glob("*.json"))]
    ids = [c.case_id for c in cases]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate case ids: {sorted(dupes)}")
    return sorted(cases, key=lambda c: c.case_id)
