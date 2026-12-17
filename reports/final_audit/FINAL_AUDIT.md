# Final completion audit — CervelloBench Tasks 1–4

**Audit date:** 2026-12-15  
**Repository:** `/Users/jooalee/Desktop/carvello_bench/cervello-bench`  
**Scope:** Independent audit of existing artifacts. Source code and datasets were not modified. No replacement cases were generated. No commits or pushes were made. Later roadmap work was not started.

Statuses used: `completed`, `partially_completed`, `blocked`, `pending`.  
`completed` is used only when every required acceptance criterion is supported by evidence.

## 1. Executive summary

Tasks 1–4 are **not all complete**.

| Task | Status |
| --- | --- |
| Task 1 — SWE-bench Verified conversion | `partially_completed` |
| Task 2 — Evaluation noise | `blocked` |
| Task 3 — Stage-level failure analysis | `completed` |
| Task 4 — Python review cases | `completed` |

Task 1 has 50 converted Verified cases, unique IDs, and `pinned_sha` values that match the public SWE-bench Verified `base_commit` rows. Mocked HTTP and scripted checker tests pass. The checker was **not** run on the 50 real cases. `results/gold_check.json` and `reports/task1_swebench/` are absent, so fail-at-pin and pass-with-gold are not demonstrated for the delivered set.

Task 2 has no five valid Gemini Free evaluation runs. `reports/task2_eval_noise/runs.jsonl` is empty (0 bytes). Statistics are `not_computed` with `null` metrics. A later access diagnostic confirmed a Free-tier `gemini-3.5-flash-lite` request, but an API key check is not a completed evaluation. The five-repeat run is still waiting for approval, and the production `dev` suite is still missing.

Task 3 is complete for the assigned mock/fixture scope. The analyzer, 16 fixtures, JSON/Markdown reports, and tests exist. Current audit reruns: `ruff check .` passed; `pytest -q tests/test_stages.py` 22 passed; `pytest -q` 50 passed. Production Cervello audit events were not available and are documented as such.

Task 4 has 20 real post-cutoff Python review cases in `eval_case.v1`. `cervello eval validate` returned 20 ok, 0 failed. All 20 commit URLs returned HTTP 200. All 20 introducing dates are after 2026-03-31. Human review is `pending_human_review`. `hooman_approved` is false for every case. `verify/` is absent; cases follow the existing Cervello `case.toml` + `pre/` + `change/` format.

**Ready for Hooman review:** Task 3 (mock-scope results) and Task 4 (20 pending cases). Task 1 conversion artifacts can be reviewed, but gold-check evidence is incomplete. Task 2 is not ready for review as a completed noise baseline.

## 2. Task-by-task status

### Task 1 — SWE-bench Verified conversion

**Status:** `partially_completed`

Conversion, schema, uniqueness, source traceability, and mocked tests are in place. Real gold verification of the 50 cases is missing.

### Task 2 — Evaluation noise

**Status:** `blocked`

Five valid runs do not exist. Access was later confirmed, but the evaluation itself was not executed. Remaining blockers: approval to run, missing production `dev` suite, missing `cervello-eval --repeats`, and missing matching/precision-recall rules.

### Task 3 — Stage-level failure analysis

**Status:** `completed`

Completed for mock sessions and documented-shaped fixtures, which is the assigned development scope. Production validation is explicitly not claimed.

### Task 4 — Python review cases

**Status:** `completed`

Mining, conversion, and validation of 20 cases are evidenced. Hooman approval is pending and is recorded as pending. This task is ready for Hooman review.

## 3. Acceptance criteria and pass/fail

### Task 1

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Exactly 50 intended SWE-bench Verified cases | PASS | `benchmarks/subset_ids.txt` has 50 unique IDs. `benchmarks/cases/` has 50 JSON files. HuggingFace `princeton-nlp/SWE-bench_Verified` test split returned all 50 IDs. |
| 2 | Converted into the repository ticket schema | PASS | Sample `benchmarks/cases/django__django-11066.json` has `id`, `stage`, `repo_url`, `base_branch`, `ticket_title`, `ticket_body`, `truth_files`, `hidden_test_cmd`, `pinned_sha`. All 50 files have those required fields. `tests/test_swebench_cases.py::test_converted_cases_load_as_bench_suite` passed. |
| 3 | Case IDs unique | PASS | 50 case files, 50 unique IDs, 50 unique subset IDs. |
| 4 | `pinned_sha` present and correct | PASS | 50/50 are 40-char lowercase hex. All 50 match Verified `base_commit`. Gold sidecars use the same SHA. |
| 5 | Hidden test fails at pinned base revision | FAIL | Checker code exists (`cervello_bench/goldcheck.py`, `scripts/check_gold.py`). Scripted unit tests cover fail-then-pass. No real 50-case run output exists. `results/gold_check.json` missing. `.cache/goldcheck` missing. |
| 6 | Hidden test passes with gold patch | FAIL | Same missing real-run evidence. Scripted tests are not a substitute for the 50 Verified cases. |
| 7 | Mocked HTTP tests implemented and passing | PASS | `tests/test_swebench.py::test_fetch_verified_uses_http_and_can_be_mocked`. Current run: `.venv/bin/pytest -q tests/test_swebench.py tests/test_swebench_cases.py` → 17 passed. |
| 8 | Source references and patches traceable | PASS | Ticket bodies keep upstream description text. Gold sidecars store `patch`, `test_patch`, `fail_to_pass`, `image`. Audit fetch found 0 patch/test_patch mismatches against Verified rows. |
| 9 | No duplicate, invalid, or incomplete cases | PASS for conversion artifacts | 0 missing required fields, 0 gold-patch leaks into tickets, 50 complete gold sidecars. Duplicate tree `cervello_bench/benchmarks/swebench_verified/` is byte-identical to `benchmarks/`. Real gold validity of the 50 cases remains unverified. |

### Task 2

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Intended dev split used | FAIL | `reports/task2_eval_noise/results.json` records `verify_dir_present: false` and `suite_with_split_dev_present: false`. Only local `split=dev` case is `/Users/jooalee/cervello-cli/examples/payments-idempotency`. No evaluation used that case. |
| 2 | Requested Gemini Free model/provider used | FAIL for the evaluation | Diagnostic used provider `gemini` and model `gemini-3.5-flash-lite`. Five-repeat evaluation was not run, so the evaluation itself did not use the model. |
| 3 | Five independent repetitions completed | FAIL | `access_diagnostic.json`: `five_repeat_evaluation_executed: false`. `results.json`: `n_runs` is not present as a completed count; `evaluation_executed: false`. `statistics.json`: `n_runs: 0`. |
| 4 | All raw run records preserved | FAIL | `reports/task2_eval_noise/runs.jsonl` exists and is empty (0 bytes). Empty is not a set of five records. |
| 5 | Same cases and configuration across runs | FAIL | No runs exist to compare. |
| 6 | Score variability and run-to-run differences calculated | FAIL | `statistics.json` status `not_computed`. `precision.mean`, `sample_std`, `min`, `max`, `range` are `null`. Null is not treated as zero. |
| 7 | Cost, latency, and other available metrics reported | FAIL | No eval JSON outputs exist. Diagnostic `generateContent` recorded prompt_tokens 7 and candidates_tokens 1 for a pong probe only. That is not an evaluation metric set. |
| 8 | API failures, missing data, or incomplete runs documented | PASS | `report.md`, `results.json`, `test_results.txt`, `access_diagnostic.md`, and `access_diagnostic.json` document the missing key, missing suite, missing CLI flags, later access success, and that the five-repeat run was not executed. |
| 9 | No alternative or paid models used instead | PASS | `substituted_provider: false`, `paid_model_used: false`. No substitute eval was run. |

Five valid runs do not exist. Task 2 is `blocked`.

### Task 3

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Analyzer uses the approved Phase 2 design | PASS | `cervello_bench/stages.py` maps sessions to triage → plan → execute → review, with statuses `ok/failed/skipped/not_reached/unknown` and verdicts `success/failed/incomplete/insufficient_evidence`. |
| 2 | Uses verified event fields, not an invented production schema | PASS | Adapters: `mock`, `hook2`, `review_report`, `review_events`, `server_session`. Mock-only failure fields are ignored unless `mock: true`. `docs/hooks.md` still says proposed. |
| 3 | Triage, Plan, Execute, and Review represented | PASS | `reports/task3_stage_failure/report.md` table has all four stages for 16 sessions. |
| 4 | First failed stage identified correctly | PASS | Phase 4 scenarios B–E and G in `verification.json`. Fixture report: `mock-fail-triage` → triage, `mock-fail-plan` → plan, `mock-fail-execute` → execute, `mock-fail-review` → review. |
| 5 | Retries, duplicates, missing events, skipped stages, ambiguous histories | PASS | Tests and scenarios F–I. `mock-retry-recovered` success; `mock-retry-failed` execute; identical duplicates collapsed; conflicting duplicates `insufficient_evidence`; skipped plan; empty/missing events `insufficient_evidence`. |
| 6 | Mock sessions and automated tests available | PASS | 16 files in `tests/fixtures/sessions/`. 22 tests in `tests/test_stages.py`. |
| 7 | Tests actually executed and passed | PASS | Current audit: `.venv/bin/pytest -q tests/test_stages.py` → 22 passed. `.venv/bin/pytest -q` → 50 passed. `.venv/bin/ruff check .` → All checks passed. |
| 8 | Production and mock results clearly distinguished | PASS | `results.json` `production_audit_events_available: false`. `report.md` and `summary.md` state mock/fixture-only. |
| 9 | JSON and Markdown reports generated | PASS | `reports/task3_stage_failure/results.json` and `report.md` exist. 16 sessions reported. |

### Task 4

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | 20 actual candidate cases | PASS | 20 directories under `reports/task4_python_review/cases/`. 20 provenance records. |
| 2 | Based on real public Python code changes | PASS | Repos: django 10, pandas 3, pydantic 2, sqlalchemy 2, numpy 1, click 1, pytest 1. All 20 include `.py` files. `source = "historical"`. |
| 3 | Target model and knowledge cutoff documented | PASS | `results.json`: `gemini-3.5-flash-lite`, cutoff `after 2026-03-31`. Same fields on every provenance record. |
| 4 | Cases newer than confirmed cutoff | PASS | All 20 `commit_date` values are after 2026-03-31. Earliest selected date: `2026-04-01T13:51:37-04:00` (`django-formset-sliced-ordering-001`). |
| 5 | PRs, commits, dates, and source URLs verifiable | PASS with coverage note | All 20 `source_url` commit pages returned HTTP 200 in this audit. Dates parse and are post-cutoff. PR URLs are present on 8/20 cases. The other 12 (10 Django + 2 SQLAlchemy) are documented by commit URLs, plus one SQLAlchemy issue. Django evidence is commit-based. |
| 6 | Actionable expected finding | PASS | 21 truth items. No empty descriptions. Click has 2 findings. Example: `django-geojson-recursion-001` truth on `django/contrib/gis/gdal/geojson.py` lines 44–45. |
| 7 | Answer keys supported by source evidence | PASS | `answer_keys.md` has 20 case sections. Each provenance record has `evidence` and `why_valid`. |
| 8 | Reverted commits and follow-up fixes represented where available | PASS | All 20 provenance records have `follow_up`. Reverts/follow-ups are cited for NumPy, Click, Pydantic, pandas, and Django regression commits. `rejected.md` lists unused candidates. |
| 9 | Follow existing verify/ schema | PASS with environment note | `verify/` is absent in this repo and in `/Users/jooalee/cervello-cli`. Cases use existing `eval_case.v1`: `case.toml` + `pre/` + `change/`. Current `cervello eval validate reports/task4_python_review/cases` → 20 ok, 0 failed. All 20 splits are `heldout`. |
| 10 | Duplicate and invalid cases removed | PASS | 20 unique IDs, SHAs, and source URLs. Rejected/uncertain candidates are listed in `rejected.md`. |
| 11 | Hooman approval status accurately represented | PASS | `hooman_approved: false` on all 20 provenance records. Status `pending_human_review`. Checklist has unchecked boxes. No case is marked approved. |

## 4. Actual implementation artifacts

### Task 1

- `cervello_bench/swebench.py`
- `cervello_bench/goldcheck.py`
- `scripts/convert_swebench.py`
- `scripts/check_gold.py`
- `benchmarks/subset_ids.txt`
- `benchmarks/cases/` — 50 ticket JSON files
- `benchmarks/gold/` — 50 gold sidecars
- `cervello_bench/benchmarks/swebench_verified/` — identical copy
- `tests/test_swebench.py` — 14 tests
- `tests/test_swebench_cases.py` — 3 tests
- Missing: `reports/task1_swebench/`, `results/gold_check.json`, `.cache/goldcheck`

### Task 2

- `reports/task2_eval_noise/report.md`
- `reports/task2_eval_noise/results.json`
- `reports/task2_eval_noise/statistics.json`
- `reports/task2_eval_noise/runs.jsonl` (empty)
- `reports/task2_eval_noise/test_results.txt`
- `reports/task2_eval_noise/access_diagnostic.md`
- `reports/task2_eval_noise/access_diagnostic.json`

### Task 3

- `cervello_bench/stages.py`
- `scripts/stage_report.py`
- `tests/test_stages.py`
- `tests/fixtures/sessions/*.json` — 16 fixtures
- `reports/task3_stage_failure/report.md`
- `reports/task3_stage_failure/results.json`
- `reports/task3_stage_failure/test_results.txt`
- `reports/task3_stage_failure/verification.md`
- `reports/task3_stage_failure/verification.json`
- `reports/task3_stage_failure/summary.md`
- Leftover earlier output: `reports/task3_stage_report/`

### Task 4

- `reports/task4_python_review/cases/` — 20 case directories
- `reports/task4_python_review/provenance.json`
- `reports/task4_python_review/answer_keys.md`
- `reports/task4_python_review/rejected.md`
- `reports/task4_python_review/hooman_checklist.md`
- `reports/task4_python_review/report.md`
- `reports/task4_python_review/results.json`
- `reports/task4_python_review/validation.json`

## 5. Test commands and outputs

Commands run during this audit:

```text
$ .venv/bin/ruff check .
All checks passed!

$ .venv/bin/pytest -q tests/test_swebench.py tests/test_swebench_cases.py
17 passed in 0.09s

$ .venv/bin/pytest -q tests/test_stages.py
22 passed in 0.02s

$ .venv/bin/pytest -q
50 passed in 0.09s

$ cervello eval validate reports/task4_python_review/cases
20 ok, 0 failed
```

Not run during this audit, and not present as prior output:

```text
python scripts/check_gold.py --cases benchmarks/cases --gold benchmarks/gold --out results/gold_check.json
```

`results/gold_check.json` does not exist. Task 2 five-repeat eval was not run.

Task 2 stored unit-test note (`reports/task2_eval_noise/test_results.txt`) records an older 28-test suite and states those tests are not a noise measurement. Current full suite is 50 passed.

Task 3 stored `test_results.txt` records 22 stage tests and 50 full-suite tests, matching this audit rerun.

## 6. Quantitative results

### Task 1

| Measure | Count |
| --- | --- |
| Subset IDs | 50 |
| Ticket cases | 50 |
| Gold sidecars | 50 |
| Unique IDs | 50 |
| Unique 40-char `pinned_sha` | 50 |
| Verified rows matched | 50/50 |
| `pinned_sha` mismatches vs Verified `base_commit` | 0 |
| Patch / test_patch mismatches | 0 |
| Missing required ticket fields | 0 |
| Gold patch leaked into ticket JSON | 0 |
| Real gold-check cases executed | missing (`results/gold_check.json` absent) |
| Swebench tests | 17 passed |

### Task 2

| Measure | Value |
| --- | --- |
| Evaluation executed | false |
| Raw runs in `runs.jsonl` | 0 records; file size 0 bytes |
| `statistics.json` `n_runs` | 0 |
| Precision mean / std / min / max / range | `null` (not computed) |
| Recall mean / std / min / max / range | `null` (not computed) |
| Gemini Free access diagnostic | generate HTTP 200, model `gemini-3.5-flash-lite`, preview `pong` |
| Five-repeat evaluation | not executed |
| Paid or substitute model used | false |

### Task 3

| Measure | Value |
| --- | --- |
| Fixture files | 16 |
| Sessions reported | 16 |
| Sessions excluded | 0 |
| Verdicts | success 6, failed 6, insufficient_evidence 4 |
| Stage tests | 22 passed |
| Full suite | 50 passed |
| Production audit events | unavailable |

### Task 4

| Measure | Value |
| --- | --- |
| Case directories | 20 |
| Provenance records | 20 |
| Unique IDs / SHAs / URLs | 20 / 20 / 20 |
| Truth items | 21 |
| Validate | 20 ok, 0 failed |
| Commit URLs HTTP 200 | 20/20 |
| Dates after 2026-03-31 | 20/20 |
| Cases with a PR URL in evidence | 8/20 |
| Cases with follow-up notes | 20/20 |
| Hooman-approved | 0 |
| `pending_human_review` | 20 |

Repo mix: django 10, pandas 3, pydantic 2, sqlalchemy 2, numpy 1, click 1, pytest 1.

## 7. Missing evidence and blockers

### Task 1

- No real gold-check output for the 50 cases.
- `reports/task1_swebench/` was never created.
- Docker gold images were not shown as pulled and executed for the delivered set.
- Scripted checker tests prove checker logic on fixtures, not that each Verified hidden test fails at pin and passes with gold.

### Task 2

- Five Gemini Free eval runs do not exist.
- Production `dev` split / `verify/` suite is missing.
- `cervello-eval` is not installed. Installed CLI is `cervello 0.2.0` with `eval validate` and `eval run --case`. No `--repeats`.
- Matching rules / `verify/eval/README.md` were not found, so precision and recall cannot be computed from finding counts.
- Hooman baseline runs were not found.
- `results.json` is stale relative to the later access diagnostic: it still says `GEMINI_API_KEY` unset. The later diagnostic confirms access, then stops before the five-repeat run.
- Approval to run the five repeats was not given.
- Shell `GEMINI_API_KEY` is not persisted in the repo. Current terminal history shows an earlier invalid short key; that is not evidence of a completed eval.

### Task 3

- No production Cervello audit-event export.
- Hook 2 remains proposed in `docs/hooks.md`.
- Analyzer reports do not emit percentage fields; verification computed percentages separately.
- Successful retry history is a note, not a full attempt list.
- Cervello MCP review was unavailable during Task 3 verification.

### Task 4

- Hooman has not approved any case.
- `verify/` directory is absent; format used is `eval_case.v1`.
- `pre/` is a partial parent checkout of changed files, not a full upstream tree.
- 12/20 cases have no GitHub PR URL; they are commit-documented.
- Django is 10/20 of the set.
- `pre/` for a newly added file can be absent; `django-geojson-recursion-001` has `change/django/contrib/gis/gdal/geojson.py` and no matching `pre/` file because the file is new in the introducing commit.

## 8. Production versus mock validation

| Area | Production | Mock / offline |
| --- | --- | --- |
| Task 1 conversion | Public SWE-bench Verified rows fetched and matched | Converter and HTTP fetch tested with mocks |
| Task 1 gold check | Not executed on real Verified images/repos | Scripted local/docker checker tests passed |
| Task 2 eval | Not executed | Access diagnostic only; no mock-provider substitution |
| Task 3 analyzer | No production audit events | 16 fixtures; mock, hook2-shaped, review, and server-session shapes |
| Task 4 cases | Real public GitHub commits | Schema validated locally with `cervello eval validate` |
| Cervello pipeline hooks | `docs/hooks.md` still proposed | `FakeCervelloClient` remains the offline path |

## 9. Hooman approval status

- Task 1: no Hooman approval artifact found.
- Task 2: Hooman baseline runs not found. Five-repeat run still waiting for approval after the access diagnostic.
- Task 3: no Hooman approval artifact. Mock-scope completion is an engineering status, not human sign-off.
- Task 4: **not approved**. `reports/task4_python_review/results.json` has `"hooman_approved": false` and `"human_review": "pending_human_review"`. All 20 provenance records match that. `hooman_checklist.md` is unchecked.

No case or task is marked Hooman-approved.

## 10. Recommended next actions

1. Task 1: run `python scripts/check_gold.py` on the 50 cases and keep `results/gold_check.json`. Write `reports/task1_swebench/` from that output. Do not mark Task 1 complete until fail-at-pin and pass-with-gold are recorded per case.
2. Task 2: Hooman must decide whether the five repeats may use `payments-idempotency-001` or must wait for the production `dev` suite. If approved, run five `cervello eval run --provider gemini --model gemini-3.5-flash-lite --json` repeats, save raw JSONL, then compute variability. Do not treat the pong diagnostic as the baseline.
3. Task 3: optional production validation after a real audit-event export or landed Hook 2 schema. Mock-scope work can go to Hooman now.
4. Task 4: Hooman reviews the 20 cases with `hooman_checklist.md`. Approve or reject each case. Do not flip `hooman_approved` without that review.
5. Do not start SWE-bench-Live, mix-and-match harnesses, or local-model experiments until these gaps are closed or explicitly deferred.

## Final table

| Task | Status | Deliverables | Validation | Blockers | Next Action |
| --- | --- | --- | --- | --- | --- |
| 1 SWE-bench Verified conversion | partially_completed | 50 ticket cases, 50 gold sidecars, converter, checker, mocked tests | Schema/SHA/source match and 17 unit tests passed. Real gold check missing. | No `results/gold_check.json`; no `reports/task1_swebench/` | Run the 50-case gold checker and record fail-then-pass results |
| 2 Evaluation noise | blocked | Diagnostic and blocked-run reports only; empty `runs.jsonl` | Access diagnostic succeeded. Five eval runs do not exist. Metrics are `null`. | No five valid runs; missing production `dev` suite; no `--repeats`; waiting for approval | Hooman decides suite and authorizes five Gemini Free repeats |
| 3 Stage-level failure analysis | completed | Analyzer, 16 fixtures, JSON/Markdown reports, 22 tests | ruff passed; 22 stage tests and 50 suite tests passed; scenarios A–I recorded | Production audit events unavailable | Hooman review of mock-scope results; production validation later |
| 4 Python review cases | completed | 20 `eval_case.v1` cases, provenance, answer keys, checklist | validate 20/20; URLs 200; dates after cutoff; 0 approved | Hooman review pending; `verify/` absent; 12 cases lack PR URLs | Hooman reviews and approves or rejects each case |

## Closing answers

**Are Tasks 1–4 complete?**  
No. Task 3 and Task 4 are complete for their assigned engineering scope. Task 1 is partially complete. Task 2 is blocked.

**Which tasks are ready for Hooman review?**  
Task 3 mock/fixture results and Task 4’s 20 pending review cases. Task 1 conversion files can be inspected, but gold-check evidence is incomplete. Task 2 has no completed noise baseline to review.

**Which tasks still require implementation or validation?**  
Task 1 still needs real gold-check validation of the 50 cases. Task 2 still needs the five Gemini Free evaluation runs, raw records, and variability analysis. Task 3 needs production validation only if Hooman requires it beyond mock sessions. Task 4 needs human review, not more mining, unless Hooman rejects cases.

**What exact decisions or resources are needed from Hooman?**

1. Approve or reject each of the 20 Task 4 cases.
2. Decide whether Task 2 may run five repeats on `payments-idempotency-001`, or must wait for the production `dev` / `verify/` suite and matching rules.
3. Authorize the Task 2 five-repeat Gemini Free run after that suite decision. Provide or confirm a working Free-tier key in the environment at run time. Do not substitute another model.
4. Provide `cervello-eval` or confirm that five repeated `cervello eval run --case` invocations are the accepted method.
5. Provide any existing baseline runs if they should be reused.
6. Provide production audit-event samples or the landed Hook 2 schema if Task 3 must be validated on real Cervello sessions.
7. Confirm whether Task 1 gold-check must use Docker SWE-bench images for all 50 cases before the conversion task can be closed.
8. Confirm the knowledge-cutoff policy if January 2025 domain exceptions on the Gemini model card should exclude any Task 4 case dated after 2026-03-31.
