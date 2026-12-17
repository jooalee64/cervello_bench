import json
from pathlib import Path

import pytest

from cervello_bench.cases import Case, load_suite
from cervello_bench.cli import main
from cervello_bench.client import FakeCervelloClient, HttpCervelloClient
from cervello_bench.runner import BudgetExceeded, run_suite
from cervello_bench.scoring import SuiteScore, gate_passes, score
from cervello_bench.trajectory import summarize

CASES = Path(__file__).parent.parent / "cases"


def _traj(merged=True, revisions=0, costs=(0.01, 0.02)):
    return {
        "run_id": "r1",
        "events": [
            {"step": i, "role": role, "type": "llm_call", "cost_usd": c,
             "input_tokens": 100, "output_tokens": 10,
             "started_at": f"2026-01-01T00:00:0{i}Z", "ended_at": f"2026-01-01T00:00:0{i + 1}Z"}
            for i, (role, c) in enumerate(zip(("planner", "fixer"), costs), start=1)
        ],
        "outcome": {"pr_opened": True, "merged": merged, "revision_rounds": revisions},
    }


def test_load_suite():
    cases = load_suite(CASES)
    assert len(cases) >= 1
    assert [c.case_id for c in cases] == sorted(c.case_id for c in cases)


def test_case_missing_fields():
    with pytest.raises(ValueError):
        Case.from_dict({"case_id": "x"})


def test_summarize_per_role_and_hottest_step():
    s = summarize(_traj(costs=(0.01, 0.05)))
    assert s.roles["planner"].cost_usd == pytest.approx(0.01)
    assert s.roles["fixer"].llm_calls == 1
    assert s.total_cost_usd == pytest.approx(0.06)
    assert s.hottest_step == 2
    assert s.wall_clock_s == 2.0


def test_score_counts_failed_run_cost():
    runs = [summarize(_traj(merged=True)), summarize(_traj(merged=False))]
    sc = score(runs)
    assert sc.resolve_rate == 0.5
    assert sc.cost_per_merged_pr == pytest.approx(0.06)  # 0.03 + 0.03 over 1 merged


def test_score_no_merges():
    sc = score([summarize(_traj(merged=False))])
    assert sc.cost_per_merged_pr is None


def test_revision_rate():
    runs = [summarize(_traj(revisions=1)), summarize(_traj(revisions=0))]
    assert score(runs).revision_rate == 0.5


def _week(resolve, revision):
    return SuiteScore(10, 7, resolve, revision, 1.0, 0.1, 1.0)


def test_gate():
    good = [_week(0.75, 0.2)] * 4
    assert gate_passes(good)
    assert not gate_passes(good[:3])
    assert not gate_passes(good[:3] + [_week(0.69, 0.2)])
    assert not gate_passes([_week(0.75, 0.26)] + good[:3])
    assert gate_passes([_week(0.1, 0.9)] + good)  # only the last 4 weeks count


def test_fake_suite_is_deterministic():
    cases = load_suite(CASES)
    a = run_suite(cases, FakeCervelloClient()).score
    b = run_suite(cases, FakeCervelloClient()).score
    assert a == b


def test_budget_stop():
    cases = load_suite(CASES)
    with pytest.raises(BudgetExceeded):
        run_suite(cases, FakeCervelloClient(), max_cost_usd=0.0001)


def test_http_client_refuses_prod():
    with pytest.raises(ValueError):
        HttpCervelloClient("https://api.prod.cervellolab.xyz", "t")


def test_cli_run_and_report(tmp_path, capsys):
    assert main(["run", "--suite", str(CASES), "--out", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "latest.json").read_text())
    assert data["schema_version"] == 1
    assert main(["report", str(tmp_path / "latest.json")]) == 0
    assert "CervelloBench" in capsys.readouterr().out
