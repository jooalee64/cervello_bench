import json
from pathlib import Path

import pytest

from cervello_bench.cases import load_suite
from cervello_bench.client import FakeCervelloClient
from cervello_bench.stages import (
    analyze_dir,
    analyze_path,
    analyze_session,
    reports_to_json,
    reports_to_markdown,
)

SESSIONS = Path(__file__).parent / "fixtures" / "sessions"
CASES = Path(__file__).parent.parent / "cases"


def test_hook2_success_marks_every_stage_ok():
    report = analyze_path(SESSIONS / "hook2_success.json")
    assert report.source == "hook2"
    assert report.session_id == "hook2-success"
    assert report.stages == {"triage": "ok", "plan": "ok", "execute": "ok", "review": "ok"}
    assert report.first_failure is None
    assert report.verdict == "success"


def test_hook2_unmerged_is_not_a_stage_failure():
    report = analyze_path(SESSIONS / "hook2_unmerged.json")
    assert report.first_failure is None
    assert report.verdict == "success"
    assert all(status == "ok" for status in report.stages.values())
    assert any("merged" in note for note in report.notes)


def test_mock_success():
    report = analyze_path(SESSIONS / "mock_success.json")
    assert report.source == "mock"
    assert report.verdict == "success"
    assert report.first_failure is None
    assert all(status == "ok" for status in report.stages.values())


def test_first_failure_triage_leaves_later_stages_not_reached():
    report = analyze_path(SESSIONS / "mock_fail_triage.json")
    assert report.stages["triage"] == "failed"
    assert report.stages["plan"] == "not_reached"
    assert report.stages["execute"] == "not_reached"
    assert report.stages["review"] == "not_reached"
    assert report.first_failure.stage == "triage"
    assert report.first_failure.step == 1
    assert "classify" in report.first_failure.reason
    assert report.verdict == "failed"


def test_first_failure_plan():
    report = analyze_path(SESSIONS / "mock_fail_plan.json")
    assert report.stages == {
        "triage": "ok",
        "plan": "failed",
        "execute": "not_reached",
        "review": "not_reached",
    }
    assert report.first_failure.stage == "plan"
    assert report.verdict == "failed"


def test_first_failure_execute_from_mock_exit_code():
    report = analyze_path(SESSIONS / "mock_fail_execute.json")
    assert report.stages["execute"] == "failed"
    assert report.stages["review"] == "not_reached"
    assert report.first_failure.reason == "hidden test still failing after patch"
    assert "mock-only" in report.first_failure.evidence


def test_first_failure_review():
    report = analyze_path(SESSIONS / "mock_fail_review.json")
    assert report.stages["review"] == "failed"
    assert report.first_failure.stage == "review"
    assert report.first_failure.reason == "review requested changes"


def test_retry_recovered_is_not_a_failure():
    report = analyze_path(SESSIONS / "mock_retry_recovered.json")
    assert report.stages["execute"] == "ok"
    assert report.first_failure is None
    assert report.verdict == "success"
    assert any("recovered" in note for note in report.notes)


def test_retry_failed_keeps_execute_as_first_failure():
    report = analyze_path(SESSIONS / "mock_retry_failed.json")
    assert report.first_failure.stage == "execute"
    assert report.stages["execute"] == "failed"
    assert report.stages["review"] == "not_reached"
    assert report.first_failure.reason == "tests failed on retry"


def test_duplicate_identical_events_are_collapsed():
    report = analyze_path(SESSIONS / "mock_duplicate.json")
    assert report.verdict == "success"
    assert report.first_failure is None
    assert report.stages["triage"] == "ok"


def test_conflicting_duplicate_step_is_insufficient():
    report = analyze_path(SESSIONS / "mock_conflict.json")
    assert report.verdict == "insufficient_evidence"
    assert report.first_failure is None


def test_missing_stage_is_skipped_when_later_stage_ran():
    report = analyze_path(SESSIONS / "mock_skipped_plan.json")
    assert report.stages["plan"] == "skipped"
    assert report.stages["execute"] == "ok"
    assert report.first_failure is None
    assert report.verdict == "success"


def test_empty_events_are_insufficient():
    report = analyze_session({"mock": True, "session_id": "empty", "events": []})
    assert report.verdict == "insufficient_evidence"
    assert report.first_failure is None


def test_missing_events_are_insufficient():
    report = analyze_session({"run_id": "x"})
    assert report.verdict == "insufficient_evidence"


def test_non_list_events_rejected():
    with pytest.raises(TypeError, match="must be a list"):
        analyze_session({"mock": True, "session_id": "x", "events": {}})


def test_review_report_failure_does_not_invent_earlier_stages():
    report = analyze_path(SESSIONS / "review_report_failed.json")
    assert report.source == "review_report"
    assert report.stages["review"] == "failed"
    assert report.stages["triage"] == "unknown"
    assert report.stages["plan"] == "unknown"
    assert report.stages["execute"] == "unknown"
    assert report.first_failure.stage == "review"
    assert report.verdict == "failed"


def test_server_session_push_step_is_insufficient():
    report = analyze_path(SESSIONS / "server_session_push_failed.json")
    assert report.verdict == "insufficient_evidence"
    assert report.first_failure is None
    assert all(status == "unknown" for status in report.stages.values())


def test_server_session_failed_without_step_is_insufficient():
    report = analyze_path(SESSIONS / "server_session_failed_no_step.json")
    assert report.verdict == "insufficient_evidence"
    assert report.first_failure is None


def test_unlabeled_mock_fields_are_not_production_failures():
    report = analyze_path(SESSIONS / "hook2_mock_fields_unlabeled.json")
    assert report.source == "hook2"
    assert report.verdict == "insufficient_evidence"
    assert report.first_failure is None


def test_fake_client_trajectory_is_analyzable():
    case = load_suite(CASES)[0]
    client = FakeCervelloClient()
    traj = client.trajectory(client.run_case(case))
    report = analyze_session(traj)
    assert report.source == "hook2"
    assert report.session_id == traj["run_id"]
    assert set(report.stages) == {"triage", "plan", "execute", "review"}
    assert all(status == "ok" for status in report.stages.values())
    assert report.first_failure is None


def test_analyze_dir_reads_all_fixtures():
    reports = analyze_dir(SESSIONS)
    ids = [r.session_id for r in reports]
    assert "mock-success" in ids
    assert "mock-fail-execute" in ids
    assert len(reports) == len(list(SESSIONS.glob("*.json")))


def test_stage_report_json_and_markdown_shape():
    reports = [analyze_path(SESSIONS / "mock_fail_plan.json")]
    payload = reports_to_json(reports)
    encoded = json.dumps(payload)
    loaded = json.loads(encoded)
    assert loaded["schema_version"] == 1
    assert loaded["production_audit_events_available"] is False
    assert loaded["sessions"][0]["first_failure"]["stage"] == "plan"
    assert list(loaded["sessions"][0]["stages"]) == ["triage", "plan", "execute", "review"]
    markdown = reports_to_markdown(reports)
    assert "mock-fail-plan" in markdown
    assert "plan" in markdown
