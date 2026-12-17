import json
from pathlib import Path

import pytest

from cervello_bench.cases import load_suite
from cervello_bench.goldcheck import CheckResult, CommandRunner, check_case, check_suite
from cervello_bench.swebench import (
    convert_row,
    fetch_verified,
    hidden_test_cmd,
    pick_subset,
    to_bench_case,
    truth_files,
    write_cases,
)

FIXTURE = Path(__file__).parent / "fixtures" / "verified_row.json"


def _row(**overrides):
    row = json.loads(FIXTURE.read_text())
    row.update(overrides)
    return row


class FakeResponse:
    def __init__(self, payload: dict):
        self._payload = json.dumps(payload).encode()

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_convert_maps_verified_row():
    ticket, gold = convert_row(_row())
    assert ticket["id"] == "pallets__flask-5014"
    assert ticket["stage"] == "dogfood"
    assert ticket["repo_url"] == "https://github.com/pallets/flask"
    assert ticket["pinned_sha"] == "7ee9ceb71e868944a46e1ff00b506772a53a4f1d"
    assert ticket["ticket_title"] == "Require a non-empty name for Blueprints"
    assert "Blueprints without a name" in ticket["ticket_body"]
    assert ticket["truth_files"] == ["src/flask/blueprints.py"]
    assert ticket["hidden_test_cmd"] == "pytest -rA tests/test_blueprints.py"
    assert gold["patch"].startswith("diff --git a/src/flask/blueprints.py")
    assert gold["fail_to_pass"] == ["tests/test_blueprints.py::test_empty_name_not_allowed"]
    assert "hints_text" not in ticket
    assert "patch" not in ticket


def test_convert_rejects_missing_base_commit():
    with pytest.raises(ValueError, match="missing fields"):
        convert_row(_row(base_commit=""))


def test_truth_files_come_from_gold_patch_not_tests():
    patch = (
        "diff --git a/src/flask/blueprints.py b/src/flask/blueprints.py\n"
        "diff --git a/tests/test_blueprints.py b/tests/test_blueprints.py\n"
    )
    assert truth_files(patch) == ["src/flask/blueprints.py"]


def test_hints_are_not_copied_into_ticket_body():
    ticket, _ = convert_row(_row())
    assert "src/flask/blueprints.py around the name check" not in ticket["ticket_body"]
    assert "src/flask/blueprints.py around the name check" not in ticket["ticket_title"]


def test_hidden_test_cmd_falls_back_to_fail_to_pass():
    row = _row(eval_script="")
    assert hidden_test_cmd(row).startswith("python -m pytest -q ")
    assert "test_empty_name_not_allowed" in hidden_test_cmd(row)


def test_fail_to_pass_json_string():
    row = _row(FAIL_TO_PASS=json.dumps(["tests/test_blueprints.py::test_empty_name_not_allowed"]))
    _, gold = convert_row(row)
    assert gold["fail_to_pass"] == ["tests/test_blueprints.py::test_empty_name_not_allowed"]


def test_fetch_verified_uses_http_and_can_be_mocked():
    calls = []

    def opener(url):
        calls.append(url)
        if "offset=0" in url:
            return FakeResponse({
                "num_rows_total": 2,
                "partial": False,
                "rows": [{"row": _row()}, {"row": _row(instance_id="pallets__flask-4045")}],
            })
        raise AssertionError(f"unexpected url {url}")

    rows = fetch_verified(opener=opener, page_size=100)
    assert [r["instance_id"] for r in rows] == ["pallets__flask-5014", "pallets__flask-4045"]
    assert calls and "datasets-server.huggingface.co/rows" in calls[0]
    assert "SWE-bench" in calls[0]


def test_pick_subset_is_deterministic_and_stratified():
    rows = []
    for repo, n in (("django/django", 8), ("sympy/sympy", 4), ("pallets/flask", 1)):
        for i in range(n):
            rows.append(_row(instance_id=f"{repo.split('/')[1]}-{i}", repo=repo))
    a = [r["instance_id"] for r in pick_subset(rows, n=5, seed=42)]
    b = [r["instance_id"] for r in pick_subset(rows, n=5, seed=42)]
    assert a == b
    assert len(a) == 5
    repos = {i.split("-")[0] for i in a}
    assert "flask" in repos or "django" in repos


def test_write_cases_and_load_suite_adapter(tmp_path):
    ticket, gold = convert_row(_row())
    write_cases([_row()], tmp_path, ids=[ticket["id"]])
    written = json.loads((tmp_path / "cases" / f"{ticket['id']}.json").read_text())
    sidecar = json.loads((tmp_path / "gold" / f"{ticket['id']}.json").read_text())
    assert written["pinned_sha"] == ticket["pinned_sha"]
    assert sidecar["patch"] == gold["patch"]
    bench_dir = tmp_path / "bench"
    bench_dir.mkdir()
    (bench_dir / f"{ticket['id']}.json").write_text(json.dumps(to_bench_case(written)))
    loaded = load_suite(bench_dir)
    assert loaded[0].case_id == ticket["id"]
    assert loaded[0].repo == "pallets/flask"
    assert loaded[0].base_sha == ticket["pinned_sha"]
    assert loaded[0].expected_files == ("src/flask/blueprints.py",)


class ScriptedRunner(CommandRunner):
    def __init__(self, exits):
        self.exits = list(exits)
        self.commands = []

    def run(self, args, *, cwd=None, timeout=600, shell=False):
        self.commands.append(args)
        code = 0
        stdout = ""
        stderr = ""
        if isinstance(args, str):
            code = self.exits.pop(0)
            stdout = "FAILED test" if code else "PASSED test"
        elif args[:2] in (["docker", "info"], ["docker", "pull"]):
            code = 0
        elif args[:2] == ["docker", "run"]:
            code = self.exits.pop(0)
            stdout = "FAILED test" if code else "PASSED test"
        elif args[:2] == ["git", "clone"]:
            Path(args[-1]).mkdir(parents=True, exist_ok=True)
            (Path(args[-1]) / ".git").mkdir(exist_ok=True)
        elif args[:2] == ["git", "checkout"]:
            code = 0
        result = type("R", (), {})()
        result.returncode = code
        result.stdout = stdout
        result.stderr = stderr
        return result


def test_checker_fails_then_passes_local(tmp_path):
    ticket, gold = convert_row(_row())
    runner = ScriptedRunner([1, 0])
    result = check_case(ticket, gold, mode="local", runner=runner, work_root=tmp_path)
    assert result == CheckResult(
        ticket["id"], True, "ok", before_exit=1, after_exit=0, mode="local"
    )


def test_checker_rejects_already_passing_pin(tmp_path):
    ticket, gold = convert_row(_row())
    runner = ScriptedRunner([0])
    result = check_case(ticket, gold, mode="local", runner=runner, work_root=tmp_path)
    assert result.ok is False
    assert result.status == "invalid_already_passing"


def test_checker_rejects_gold_that_still_fails(tmp_path):
    ticket, gold = convert_row(_row())
    runner = ScriptedRunner([1, 1])
    result = check_case(ticket, gold, mode="local", runner=runner, work_root=tmp_path)
    assert result.ok is False
    assert result.status == "gold_still_failing"


def test_checker_docker_fails_then_passes(tmp_path):
    ticket, gold = convert_row(_row())
    runner = ScriptedRunner([1, 0])
    result = check_case(ticket, gold, mode="docker", runner=runner, work_root=tmp_path, pull=True)
    assert result.ok is True
    assert result.mode == "docker"
    docker_runs = [c for c in runner.commands if isinstance(c, list) and c[:2] == ["docker", "run"]]
    assert len(docker_runs) == 2


def test_check_suite_reads_written_cases(tmp_path):
    write_cases([_row()], tmp_path, ids=["pallets__flask-5014"])
    runner = ScriptedRunner([1, 0])
    results = check_suite(
        tmp_path / "cases",
        tmp_path / "gold",
        mode="local",
        runner=runner,
        work_root=tmp_path / "work",
    )
    assert len(results) == 1
    assert results[0].ok is True
