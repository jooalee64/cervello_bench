"""Stage-level failure analysis for one Cervello session.

The production agent audit-event contract is not available in this repo.
Adapters therefore accept only documented or proposed shapes:

- proposed hook-2 trajectories (`run_id`, `events` with `role`/`step`, `outcome`)
- CLI review reports (`review_id`, `state`, `transitions`, `error`)
- CLI review events (`review_id`, `state`, `at`, `note`)
- server session snapshots (`id`, `status`, optional `failure.step`)

Mock fixtures must set ``mock: true``. Fields such as event ``status``,
``error``, ``reason``, ``ok`` and ``exit_code`` are mock-only and are ignored
as production evidence.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SCHEMA_VERSION = 1
STAGES = ("triage", "plan", "execute", "review")
STAGE_STATUSES = ("ok", "failed", "skipped", "not_reached", "unknown")
VERDICTS = ("success", "failed", "incomplete", "insufficient_evidence")

ROLE_TO_STAGE = {
    "classifier": "triage",
    "planner": "plan",
    "fixer": "execute",
    "reviewer": "review",
}

# Mock fixtures may also use the assignment stage names.
MOCK_STAGE_ALIASES = {
    "triage": "triage",
    "plan": "plan",
    "execute": "execute",
    "review": "review",
    **ROLE_TO_STAGE,
}

SERVER_STATUS_TO_STAGE = {
    "planning": "plan",
    "executing": "execute",
}

SERVER_RUNNING = {"pending", "planning", "executing", "pr_drafted", "paused_for_approval"}
SERVER_FAILED = {"failed", "canceled"}

REVIEW_TERMINAL_FAIL = {"failed", "cancelled"}
REVIEW_OK = {"completed"}

MOCK_ONLY_EVENT_KEYS = {"status", "error", "reason", "ok", "exit_code", "stage", "attempt"}
MOCK_ONLY_SESSION_KEYS = {"audit_events"}
MOCK_ONLY_OUTCOME_KEYS = {"failed", "failed_stage", "first_failure_stage", "failure_reason"}

FAIL_STATUSES = {"failed", "error", "timeout", "cancelled", "canceled"}
FAIL_TYPES = {"error", "failed", "failure", "timeout"}


@dataclass(frozen=True)
class FirstFailure:
    stage: str
    step: int | None
    evidence: str
    reason: str

    def to_dict(self) -> dict:
        return {
            "stage": self.stage,
            "step": self.step,
            "evidence": self.evidence,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class StageReport:
    session_id: str
    source: str
    verdict: str
    stages: dict[str, str]
    first_failure: FirstFailure | None
    notes: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "source": self.source,
            "session_id": self.session_id,
            "verdict": self.verdict,
            "stages": {stage: self.stages[stage] for stage in STAGES},
            "first_failure": None if self.first_failure is None else self.first_failure.to_dict(),
            "notes": list(self.notes),
        }


def session_id_of(session: dict) -> str:
    for key in ("session_id", "run_id", "review_id", "id"):
        value = session.get(key)
        if value:
            return str(value)
    return "unknown"


def detect_source(session: dict) -> str:
    if session.get("mock") is True:
        return "mock"
    events = session.get("events")
    if isinstance(events, list) and events and _looks_like_review_event(events[0]):
        return "review_events"
    if "transitions" in session or (
        session.get("review_id") and "state" in session and "events" not in session
    ):
        return "review_report"
    if "events" in session or "run_id" in session:
        return "hook2"
    if "status" in session and ("id" in session or "session_id" in session):
        return "server_session"
    return "unknown"


def analyze_session(session: dict) -> StageReport:
    """Return stage statuses and the first failed stage for one session."""
    if not isinstance(session, dict):
        raise TypeError("session must be an object")
    source = detect_source(session)
    if source == "mock":
        return _analyze_mock(session)
    if source == "hook2":
        return _analyze_hook2(session)
    if source == "review_report":
        return _analyze_review_report(session)
    if source == "review_events":
        return _analyze_review_events(session)
    if source == "server_session":
        return _analyze_server_session(session)
    return _insufficient(
        session_id_of(session),
        "unknown",
        "session shape is not a documented hook-2, review, or server-session payload",
    )


def load_session(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def analyze_path(path: str | Path) -> StageReport:
    return analyze_session(load_session(path))


def analyze_dir(path: str | Path) -> list[StageReport]:
    root = Path(path)
    return [analyze_path(p) for p in sorted(root.glob("*.json"))]


def reports_to_json(reports: list[StageReport]) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "production_audit_events_available": False,
        "sessions": [r.to_dict() for r in reports],
    }


def reports_to_markdown(reports: list[StageReport]) -> str:
    lines = [
        "## Task 3 · Stage-level failure analyzer",
        "",
        (
            "Production Cervello audit events were not available. "
            "Results below come from documented-shaped fixtures and labeled mock sessions."
        ),
        "",
        "| Session | Source | Verdict | First failure | Triage | Plan | Execute | Review |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for report in reports:
        first = report.first_failure.stage if report.first_failure else "—"
        lines.append(
            f"| {report.session_id} | {report.source} | {report.verdict} | {first} | "
            f"{report.stages['triage']} | {report.stages['plan']} | "
            f"{report.stages['execute']} | {report.stages['review']} |"
        )
    lines.append("")
    return "\n".join(lines)


def _looks_like_review_event(event: object) -> bool:
    return isinstance(event, dict) and "state" in event and "role" not in event


def _insufficient(session_id: str, source: str, note: str, stages: dict[str, str] | None = None) -> StageReport:
    filled = {stage: "unknown" for stage in STAGES}
    if stages:
        filled.update(stages)
    return StageReport(
        session_id=session_id,
        source=source,
        verdict="insufficient_evidence",
        stages=filled,
        first_failure=None,
        notes=(note,),
    )


def _has_mock_only_markers(session: dict) -> bool:
    if any(key in session for key in MOCK_ONLY_SESSION_KEYS):
        return True
    outcome = session.get("outcome")
    if isinstance(outcome, dict) and any(key in outcome for key in MOCK_ONLY_OUTCOME_KEYS):
        return True
    events = session.get("events")
    if isinstance(events, list):
        for event in events:
            if isinstance(event, dict) and any(key in event for key in MOCK_ONLY_EVENT_KEYS):
                return True
    return False


def _events_list(session: dict) -> list[dict] | None:
    events = session.get("events")
    if events is None:
        return None
    if not isinstance(events, list):
        raise TypeError("session events must be a list")
    out = []
    for event in events:
        if not isinstance(event, dict):
            raise TypeError("each event must be an object")
        out.append(event)
    return out


def _order_events(events: list[dict]) -> tuple[list[dict] | None, str | None]:
    if not events:
        return [], None
    if all(isinstance(e.get("step"), int) for e in events):
        return sorted(events, key=lambda e: e["step"]), None
    stamps = [e.get("started_at") or e.get("at") for e in events]
    if all(isinstance(s, str) and s for s in stamps):
        return sorted(events, key=lambda e: str(e.get("started_at") or e.get("at"))), None
    if len(events) == 1:
        return list(events), None
    return None, "events have neither step nor timestamps, so order is ambiguous"


def _event_fingerprint(event: dict) -> str:
    return json.dumps(event, sort_keys=True, default=str)


def _collapse_duplicates(events: list[dict]) -> tuple[list[dict] | None, str | None]:
    by_step: dict[int, dict] = {}
    ordered: list[dict] = []
    seen_fp: set[str] = set()
    for event in events:
        step = event.get("step")
        fp = _event_fingerprint(event)
        if isinstance(step, int):
            previous = by_step.get(step)
            if previous is None:
                by_step[step] = event
                ordered.append(event)
                continue
            if _event_fingerprint(previous) == fp:
                continue
            return None, f"conflicting duplicate events share step {step}"
        if fp in seen_fp:
            continue
        seen_fp.add(fp)
        ordered.append(event)
    return ordered, None


def _stage_from_role(event: dict, aliases: dict[str, str], *, allow_stage_field: bool = False) -> str | None:
    raw = event.get("role")
    if raw is None and allow_stage_field:
        raw = event.get("stage")
    if raw is None:
        return None
    return aliases.get(str(raw).strip().lower())


def _fill_presence(seen: dict[str, bool], failed_at: str | None) -> dict[str, str]:
    statuses: dict[str, str] = {}
    later_ran = False
    failed_index = STAGES.index(failed_at) if failed_at else None
    for stage in reversed(STAGES):
        ran = seen[stage]
        if failed_index is not None and STAGES.index(stage) > failed_index and not ran:
            statuses[stage] = "not_reached"
        elif ran:
            statuses[stage] = "ok"
        elif later_ran:
            statuses[stage] = "skipped"
        else:
            statuses[stage] = "not_reached"
        later_ran = later_ran or ran
    return statuses


def _verdict_from_stages(stages: dict[str, str], first: FirstFailure | None) -> str:
    if first is not None:
        return "failed"
    values = [stages[s] for s in STAGES]
    if any(v == "unknown" for v in values):
        return "insufficient_evidence"
    if all(v == "ok" for v in values):
        return "success"
    if any(v == "not_reached" for v in values):
        return "incomplete"
    if any(v == "skipped" for v in values) and all(v in {"ok", "skipped"} for v in values):
        return "success"
    return "incomplete"


def _analyze_hook2(session: dict) -> StageReport:
    sid = session_id_of(session)
    notes = [
        (
            "Hook-2 events have no documented failure fields. "
            "Stage failure is not inferred from missing markers or from outcome.merged."
        ),
    ]
    if _has_mock_only_markers(session):
        return _insufficient(
            sid,
            "hook2",
            "mock-only fields appeared without mock: true; they are not treated as production evidence",
        )
    events = _events_list(session)
    if events is None:
        return _insufficient(sid, "hook2", "hook-2 payload is missing events")
    if not events:
        return _insufficient(sid, "hook2", "event history is empty")

    ordered, order_note = _order_events(events)
    if ordered is None:
        return _insufficient(sid, "hook2", order_note or "ambiguous event order")
    collapsed, dup_note = _collapse_duplicates(ordered)
    if collapsed is None:
        return _insufficient(sid, "hook2", dup_note or "conflicting duplicate events")

    seen = {stage: False for stage in STAGES}
    unknown_roles = []
    for event in collapsed:
        stage = _stage_from_role(event, ROLE_TO_STAGE)
        if stage is None:
            role = event.get("role")
            if role:
                unknown_roles.append(str(role))
            continue
        seen[stage] = True
    if unknown_roles:
        notes.append("ignored undocumented roles: " + ", ".join(sorted(set(unknown_roles))))

    stages = _fill_presence(seen, None)
    if not any(seen.values()):
        return _insufficient(sid, "hook2", "no documented classifier/planner/fixer/reviewer roles were present")
    return StageReport(
        session_id=sid,
        source="hook2",
        verdict=_verdict_from_stages(stages, None),
        stages=stages,
        first_failure=None,
        notes=tuple(notes),
    )


def _mock_failure(event: dict) -> tuple[str, str] | None:
    error = event.get("error")
    if isinstance(error, str) and error.strip():
        return "mock-only error", error.strip()
    if event.get("ok") is False:
        reason = event.get("reason") or event.get("note") or "event marked not ok"
        return "mock-only ok=false", str(reason)
    status = str(event.get("status") or "").strip().lower()
    if status in FAIL_STATUSES:
        reason = event.get("reason") or event.get("note") or f"status {status}"
        return "mock-only status", str(reason)
    etype = str(event.get("type") or "").strip().lower()
    if etype in FAIL_TYPES:
        reason = event.get("reason") or event.get("note") or f"type {etype}"
        return "mock-only type", str(reason)
    exit_code = event.get("exit_code")
    if isinstance(exit_code, int) and exit_code != 0:
        reason = event.get("reason") or event.get("error") or event.get("note") or f"exit_code {exit_code}"
        return "mock-only exit_code", str(reason)
    return None


def _analyze_mock(session: dict) -> StageReport:
    sid = session_id_of(session)
    notes = ["Fixture is labeled mock: true. Failure markers are mock-only, not production hook-2 fields."]
    events = _events_list(session)
    if events is None:
        return _insufficient(sid, "mock", "mock session is missing events")
    if not events:
        return _insufficient(sid, "mock", "event history is empty")

    ordered, order_note = _order_events(events)
    if ordered is None:
        return _insufficient(sid, "mock", order_note or "ambiguous event order")
    collapsed, dup_note = _collapse_duplicates(ordered)
    if collapsed is None:
        return _insufficient(sid, "mock", dup_note or "conflicting duplicate events")

    history: dict[str, list[tuple[bool, int | None, str, str]]] = {stage: [] for stage in STAGES}
    for event in collapsed:
        stage = _stage_from_role(event, MOCK_STAGE_ALIASES, allow_stage_field=True)
        if stage is None:
            continue
        failure = _mock_failure(event)
        step = event.get("step") if isinstance(event.get("step"), int) else None
        if failure:
            history[stage].append((True, step, failure[0], failure[1]))
        else:
            history[stage].append((False, step, "mock event", "ok"))

    seen = {stage: bool(history[stage]) for stage in STAGES}
    stages = _fill_presence(seen, None)
    first: FirstFailure | None = None
    for stage in STAGES:
        rows = history[stage]
        if not rows:
            continue
        failed_rows = [row for row in rows if row[0]]
        recovered = bool(failed_rows) and not rows[-1][0]
        if recovered:
            notes.append(f"{stage} failed and later recovered; retry is not the first unrecovered failure")
            stages[stage] = "ok"
            continue
        if rows[-1][0]:
            stages[stage] = "failed"
            if first is None:
                _failed, step, evidence, reason = rows[-1]
                first = FirstFailure(stage=stage, step=step, evidence=evidence, reason=reason)
        else:
            stages[stage] = "ok"

    if first is not None:
        failed_index = STAGES.index(first.stage)
        for stage in STAGES[failed_index + 1 :]:
            if not seen[stage]:
                stages[stage] = "not_reached"
        return StageReport(sid, "mock", "failed", stages, first, tuple(notes))

    if not any(seen.values()):
        return _insufficient(sid, "mock", "no mock events mapped to triage/plan/execute/review")
    return StageReport(sid, "mock", _verdict_from_stages(stages, None), stages, None, tuple(notes))


def _review_failure_reason(report: dict, transitions: list[dict]) -> str:
    error = report.get("error")
    if isinstance(error, str) and error.strip():
        return error.strip()
    for item in reversed(transitions):
        if str(item.get("state") or "").lower() in REVIEW_TERMINAL_FAIL:
            note = item.get("note")
            if isinstance(note, str) and note.strip():
                return note.strip()
    return "review state failed"


def _analyze_review_report(session: dict) -> StageReport:
    sid = session_id_of(session)
    notes = [
        (
            "CLI review reports describe the review engine only. "
            "Triage, plan and execute are unknown because those stages are not in this contract."
        ),
    ]
    transitions = session.get("transitions") or []
    if transitions and not isinstance(transitions, list):
        return _insufficient(sid, "review_report", "transitions must be a list")
    trans = [t for t in transitions if isinstance(t, dict)]
    state = str(session.get("state") or "").strip().lower()
    if not state and trans:
        state = str(trans[-1].get("state") or "").strip().lower()
    stages = {stage: "unknown" for stage in STAGES}
    if state in REVIEW_TERMINAL_FAIL or any(str(t.get("state") or "").lower() in REVIEW_TERMINAL_FAIL for t in trans):
        stages["review"] = "failed"
        reason = _review_failure_reason(session, trans)
        first = FirstFailure(stage="review", step=None, evidence="review state", reason=reason)
        return StageReport(sid, "review_report", "failed", stages, first, tuple(notes))
    if state in REVIEW_OK:
        stages["review"] = "ok"
        return StageReport(sid, "review_report", "incomplete", stages, None, tuple(notes))
    if state == "superseded":
        return _insufficient(sid, "review_report", "review was superseded; stage outcome is ambiguous", stages)
    if state:
        stages["review"] = "unknown"
        return StageReport(sid, "review_report", "incomplete", stages, None, tuple(notes + [f"review still in state {state}"]))
    return _insufficient(sid, "review_report", "review report has no state or transitions", stages)


def _analyze_review_events(session: dict) -> StageReport:
    events = session.get("events") or []
    report = {
        "review_id": session.get("review_id") or (events[0].get("review_id") if events else None),
        "state": events[-1].get("state") if events else None,
        "error": session.get("error"),
        "transitions": events,
    }
    result = _analyze_review_report(report)
    return StageReport(
        session_id=result.session_id,
        source="review_events",
        verdict=result.verdict,
        stages=result.stages,
        first_failure=result.first_failure,
        notes=result.notes,
    )


def _map_failure_step(step: object) -> str | None:
    if not isinstance(step, str) or not step.strip():
        return None
    raw = step.strip().lower()
    if raw in STAGES:
        return raw
    if raw in SERVER_STATUS_TO_STAGE:
        return SERVER_STATUS_TO_STAGE[raw]
    if raw in ROLE_TO_STAGE:
        return ROLE_TO_STAGE[raw]
    return None


def _analyze_server_session(session: dict) -> StageReport:
    sid = session_id_of(session)
    notes = [
        (
            "Server session snapshots have no documented audit-event list. "
            "Only CLI-observed status and failure.step fields are used."
        ),
    ]
    status = str(session.get("status") or "").strip().lower()
    failure = session.get("failure") if isinstance(session.get("failure"), dict) else {}
    step = failure.get("step", session.get("step"))
    stages = {stage: "unknown" for stage in STAGES}

    if status in SERVER_FAILED:
        mapped = _map_failure_step(step)
        if mapped is None:
            detail = f"failure.step {step!r} is not a documented triage/plan/execute/review stage" if step else (
                "session failed with no documented stage on failure.step"
            )
            return _insufficient(sid, "server_session", detail, stages)
        stages[mapped] = "failed"
        for later in STAGES[STAGES.index(mapped) + 1 :]:
            stages[later] = "not_reached"
        reason = (
            failure.get("error_code")
            or session.get("error_code")
            or session.get("error")
            or f"status {status}"
        )
        first = FirstFailure(stage=mapped, step=None, evidence="server failure.step", reason=str(reason))
        return StageReport(sid, "server_session", "failed", stages, first, tuple(notes))

    review = session.get("review") if isinstance(session.get("review"), dict) else {}
    if session.get("review_error_code"):
        stages["review"] = "failed"
        first = FirstFailure(
            stage="review",
            step=None,
            evidence="review_error_code",
            reason=str(session.get("review_error_code")),
        )
        return StageReport(sid, "server_session", "failed", stages, first, tuple(notes))

    if status in SERVER_RUNNING:
        current = SERVER_STATUS_TO_STAGE.get(status)
        if current:
            stages[current] = "unknown"
            for later in STAGES[STAGES.index(current) + 1 :]:
                stages[later] = "not_reached"
        return StageReport(sid, "server_session", "incomplete", stages, None, tuple(notes + [f"session still {status}"]))

    if status == "completed":
        if str(review.get("status") or "").lower() == "running":
            stages["review"] = "unknown"
            return StageReport(sid, "server_session", "incomplete", stages, None, tuple(notes + ["review still running"]))
        stages["review"] = "ok"
        return StageReport(
            sid,
            "server_session",
            "incomplete",
            stages,
            None,
            tuple(notes + ["completed snapshot does not prove triage/plan/execute outcomes"]),
        )

    if not status:
        return _insufficient(sid, "server_session", "server session has no status", stages)
    return _insufficient(sid, "server_session", f"undocumented session status {status!r}", stages)
