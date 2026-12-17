import json
from pathlib import Path

from cervello_bench.cases import load_suite
from cervello_bench.swebench import to_bench_case

ROOT = Path(__file__).parent.parent
CASES = ROOT / "benchmarks" / "cases"
GOLD = ROOT / "benchmarks" / "gold"
IDS = ROOT / "benchmarks" / "subset_ids.txt"
REQUIRED = {
    "id",
    "stage",
    "repo_url",
    "base_branch",
    "ticket_title",
    "ticket_body",
    "truth_files",
    "hidden_test_cmd",
    "pinned_sha",
}


def test_fifty_verified_cases_are_present():
    ids = [line.strip() for line in IDS.read_text().splitlines() if line.strip()]
    assert len(ids) == 50
    assert len(set(ids)) == 50
    case_files = sorted(p.stem for p in CASES.glob("*.json"))
    gold_files = sorted(p.stem for p in GOLD.glob("*.json"))
    assert case_files == sorted(ids)
    assert gold_files == sorted(ids)


def test_ticket_cases_have_required_fields_and_no_gold_leak():
    for path in sorted(CASES.glob("*.json")):
        case = json.loads(path.read_text())
        missing = REQUIRED - case.keys()
        assert not missing, f"{path.name} missing {sorted(missing)}"
        assert case["pinned_sha"]
        assert case["hidden_test_cmd"]
        assert case["truth_files"]
        assert "patch" not in case
        assert "test_patch" not in case
        gold = json.loads((GOLD / path.name).read_text())
        assert gold["id"] == case["id"]
        assert gold["pinned_sha"] == case["pinned_sha"]
        assert gold["patch"]
        assert gold["image"]


def test_converted_cases_load_as_bench_suite(tmp_path):
    for path in sorted(CASES.glob("*.json")):
        ticket = json.loads(path.read_text())
        (tmp_path / path.name).write_text(json.dumps(to_bench_case(ticket)))
    loaded = load_suite(tmp_path)
    assert len(loaded) == 50
    assert all(c.language == "python" for c in loaded)
    assert all(c.base_sha for c in loaded)
