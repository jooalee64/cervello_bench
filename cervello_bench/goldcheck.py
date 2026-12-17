"""Confirm each ticket case fails at pinned_sha and passes with the gold patch."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .swebench import patch_paths

TEST_TIMEOUT_S = 600
CLONE_TIMEOUT_S = 300


@dataclass
class CheckResult:
    case_id: str
    ok: bool
    status: str
    before_exit: int | None = None
    after_exit: int | None = None
    error: str = ""
    mode: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class CommandRunner:
    """Real git/docker/shell runner. Tests replace this with a fake."""

    def run(
        self,
        args: list[str] | str,
        *,
        cwd: str | Path | None = None,
        timeout: int = TEST_TIMEOUT_S,
        shell: bool = False,
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            args,
            cwd=cwd,
            timeout=timeout,
            shell=shell,
            text=True,
            capture_output=True,
            check=False,
        )


def load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _apply_patch(runner: CommandRunner, repo: Path, patch: str, label: str) -> None:
    if not patch.strip():
        return
    patch_file = repo / f".cervello-{label}.patch"
    _write(patch_file, patch if patch.endswith("\n") else patch + "\n")
    applied = runner.run(
        ["git", "apply", "--whitespace=nowarn", str(patch_file)],
        cwd=repo,
        timeout=60,
    )
    if applied.returncode != 0:
        applied = runner.run(
            ["git", "apply", "--3way", "--whitespace=nowarn", str(patch_file)],
            cwd=repo,
            timeout=60,
        )
    patch_file.unlink(missing_ok=True)
    if applied.returncode != 0:
        raise RuntimeError(
            f"failed to apply {label} patch: {(applied.stderr or applied.stdout).strip()}"
        )


def _looks_like_env_error(output: str) -> bool:
    needles = (
        "ModuleNotFoundError",
        "No module named",
        "command not found",
        "conda: command not found",
        "pytest: command not found",
        "Cannot find module",
    )
    return any(n in output for n in needles)


def _prepare_local(runner: CommandRunner, case: dict, dest: Path, cache_root: Path) -> None:
    repo_url = case["repo_url"]
    sha = case["pinned_sha"]
    cache = cache_root / case["id"].split("-")[0]
    if not (cache / ".git").exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cloned = runner.run(
            ["git", "clone", "--filter=blob:none", repo_url, str(cache)],
            timeout=CLONE_TIMEOUT_S,
        )
        if cloned.returncode != 0:
            raise RuntimeError(f"git clone failed: {(cloned.stderr or cloned.stdout).strip()}")
    fetched = runner.run(["git", "fetch", "--depth", "1", "origin", sha], cwd=cache, timeout=CLONE_TIMEOUT_S)
    if fetched.returncode != 0:
        fetched = runner.run(["git", "fetch", "origin", sha], cwd=cache, timeout=CLONE_TIMEOUT_S)
    if dest.exists():
        shutil.rmtree(dest)
    copied = runner.run(["git", "clone", "--local", str(cache), str(dest)], timeout=CLONE_TIMEOUT_S)
    if copied.returncode != 0:
        raise RuntimeError(f"local clone failed: {(copied.stderr or copied.stdout).strip()}")
    checked = runner.run(["git", "checkout", "--force", sha], cwd=dest, timeout=60)
    if checked.returncode != 0:
        raise RuntimeError(f"checkout {sha} failed: {(checked.stderr or checked.stdout).strip()}")


def _run_hidden(runner: CommandRunner, repo: Path, cmd: str) -> subprocess.CompletedProcess:
    return runner.run(cmd, cwd=repo, timeout=TEST_TIMEOUT_S, shell=True)


def check_local(
    case: dict,
    gold: dict,
    *,
    runner: CommandRunner | None = None,
    work_root: str | Path | None = None,
) -> CheckResult:
    runner = runner or CommandRunner()
    case_id = case["id"]
    work_root = Path(work_root or tempfile.mkdtemp(prefix="cervello-gold-"))
    cache_root = work_root / "cache"
    dest = work_root / "work" / case_id
    try:
        _prepare_local(runner, case, dest, cache_root)
        test_files = patch_paths(gold.get("test_patch") or "")
        if test_files:
            runner.run(["git", "checkout", case["pinned_sha"], "--", *test_files], cwd=dest, timeout=60)
        _apply_patch(runner, dest, gold.get("test_patch") or "", "test")
        before = _run_hidden(runner, dest, case["hidden_test_cmd"])
        before_out = (before.stdout or "") + (before.stderr or "")
        if before.returncode == 0:
            return CheckResult(case_id, False, "invalid_already_passing", before.returncode, None, mode="local")
        if _looks_like_env_error(before_out) and (
            "No module named" in before_out or "command not found" in before_out
        ):
            return CheckResult(
                case_id,
                False,
                "env_error",
                before.returncode,
                None,
                error=before_out[-2000:],
                mode="local",
            )
        _apply_patch(runner, dest, gold.get("patch") or "", "gold")
        after = _run_hidden(runner, dest, case["hidden_test_cmd"])
        after_out = (after.stdout or "") + (after.stderr or "")
        if after.returncode != 0:
            status = "env_error" if _looks_like_env_error(after_out) else "gold_still_failing"
            return CheckResult(
                case_id,
                False,
                status,
                before.returncode,
                after.returncode,
                error=after_out[-2000:],
                mode="local",
            )
        return CheckResult(case_id, True, "ok", before.returncode, after.returncode, mode="local")
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError) as exc:
        return CheckResult(case_id, False, "error", error=str(exc), mode="local")


def _docker_available(runner: CommandRunner) -> bool:
    try:
        probed = runner.run(["docker", "info"], timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False
    return probed.returncode == 0


def _docker_script(case: dict, gold: dict, *, with_gold: bool) -> str:
    test_files = patch_paths(gold.get("test_patch") or "")
    checkout = ""
    if test_files:
        quoted = " ".join(test_files)
        checkout = f"git checkout {case['pinned_sha']} -- {quoted}\n"
    gold_apply = "git apply --whitespace=nowarn /gold/fix.patch\n" if with_gold else ""
    test_apply = ""
    if (gold.get("test_patch") or "").strip():
        test_apply = "git apply --whitespace=nowarn /gold/test.patch\n"
    cmd = case["hidden_test_cmd"]
    return f"""#!/bin/bash
set -uxo pipefail
if [ -f /opt/miniconda3/bin/activate ]; then
  source /opt/miniconda3/bin/activate
  conda activate testbed || true
fi
cd /testbed
git config --global --add safe.directory /testbed
{checkout}{gold_apply}{test_apply}set +e
{cmd}
status=$?
exit $status
"""


def check_docker(
    case: dict,
    gold: dict,
    *,
    runner: CommandRunner | None = None,
    work_root: str | Path | None = None,
    pull: bool = True,
) -> CheckResult:
    runner = runner or CommandRunner()
    case_id = case["id"]
    image = gold.get("image") or ""
    if not image:
        return CheckResult(case_id, False, "error", error="gold sidecar has no image", mode="docker")
    work_root = Path(work_root or tempfile.mkdtemp(prefix="cervello-gold-"))
    gold_dir = work_root / "docker" / case_id
    gold_dir.mkdir(parents=True, exist_ok=True)
    _write(gold_dir / "test.patch", gold.get("test_patch") or "")
    _write(gold_dir / "fix.patch", gold.get("patch") or "")
    try:
        if pull:
            pulled = runner.run(
                ["docker", "pull", "--platform", "linux/amd64", image],
                timeout=1800,
            )
            if pulled.returncode != 0:
                return CheckResult(
                    case_id,
                    False,
                    "env_error",
                    error=(pulled.stderr or pulled.stdout)[-2000:],
                    mode="docker",
                )

        def run_phase(with_gold: bool) -> subprocess.CompletedProcess:
            script_path = gold_dir / ("after.sh" if with_gold else "before.sh")
            _write(script_path, _docker_script(case, gold, with_gold=with_gold))
            return runner.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--platform",
                    "linux/amd64",
                    "-v",
                    f"{gold_dir}:/gold:ro",
                    "-v",
                    f"{script_path}:/eval.sh:ro",
                    image,
                    "bash",
                    "/eval.sh",
                ],
                timeout=TEST_TIMEOUT_S,
            )

        before = run_phase(False)
        if before.returncode == 0:
            return CheckResult(
                case_id, False, "invalid_already_passing", before.returncode, None, mode="docker"
            )
        after = run_phase(True)
        after_out = (after.stdout or "") + (after.stderr or "")
        if after.returncode != 0:
            status = "env_error" if _looks_like_env_error(after_out) else "gold_still_failing"
            return CheckResult(
                case_id,
                False,
                status,
                before.returncode,
                after.returncode,
                error=after_out[-2000:],
                mode="docker",
            )
        return CheckResult(case_id, True, "ok", before.returncode, after.returncode, mode="docker")
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError) as exc:
        return CheckResult(case_id, False, "error", error=str(exc), mode="docker")


def check_case(
    case: dict,
    gold: dict,
    *,
    mode: str = "auto",
    runner: CommandRunner | None = None,
    work_root: str | Path | None = None,
    pull: bool = True,
) -> CheckResult:
    runner = runner or CommandRunner()
    if mode == "local":
        return check_local(case, gold, runner=runner, work_root=work_root)
    if mode == "docker":
        return check_docker(case, gold, runner=runner, work_root=work_root, pull=pull)
    if mode != "auto":
        raise ValueError(f"unknown mode: {mode}")
    if gold.get("image") and _docker_available(runner):
        return check_docker(case, gold, runner=runner, work_root=work_root, pull=pull)
    return check_local(case, gold, runner=runner, work_root=work_root)


def check_suite(
    cases_dir: str | Path,
    gold_dir: str | Path,
    *,
    mode: str = "auto",
    runner: CommandRunner | None = None,
    work_root: str | Path | None = None,
    pull: bool = True,
    prune: bool = False,
    limit: int = 0,
) -> list[CheckResult]:
    cases_dir = Path(cases_dir)
    gold_dir = Path(gold_dir)
    runner = runner or CommandRunner()
    results: list[CheckResult] = []
    paths = sorted(cases_dir.glob("*.json"))
    if limit:
        paths = paths[:limit]
    for case_path in paths:
        case = load_json(case_path)
        gold = load_json(gold_dir / f"{case['id']}.json")
        result = check_case(
            case, gold, mode=mode, runner=runner, work_root=work_root, pull=pull
        )
        results.append(result)
        if prune and gold.get("image") and result.mode == "docker":
            runner.run(["docker", "rmi", "-f", gold["image"]], timeout=120)
    return results
