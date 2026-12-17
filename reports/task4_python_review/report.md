# Task 4: Python code-review cases

**Status:** completed for mining, conversion, and validation.  
**Human review:** `pending_human_review`. No case is Hooman-approved.

Target model: `gemini-3.5-flash-lite`.  
Cutoff: introducing commit after **2026-03-31**.

`verify/` is not in this repo. Cases use the existing Cervello review format: `eval_case.v1` with `case.toml`, `pre/`, and `change/`.

## Dataset

20 validated historical cases are in `cases/`. Each case is the introducing change, not the later fix.

| Repo | Cases |
| --- | --- |
| django/django | 10 |
| pandas-dev/pandas | 3 |
| pydantic/pydantic | 2 |
| sqlalchemy/sqlalchemy | 2 |
| numpy/numpy | 1 |
| pallets/click | 1 |
| pytest-dev/pytest | 1 |

Django is half the set because those commits have explicit later “Regression in \<sha\>” evidence. The other half comes from six other public Python projects.

## Categories

Truth items: 21. Click has two findings.

| Category | Truth items |
| --- | --- |
| logic | 7 |
| api_contract | 7 |
| error_handling | 4 |
| integration | 2 |
| concurrency | 1 |

## Validation

- `cervello eval validate reports/task4_python_review/cases` → **20 ok, 0 failed**
- All 20 GitHub commit URLs returned HTTP 200
- All 20 introducing commits are after 2026-03-31
- All 20 cases include Python files
- Schema fields match `eval_case.v1`: `id`, `split`, `family`, `source`, `source_url`, `notes`, `truth`

## Files

- `cases/` — the 20 review cases
- `provenance.json` — repo, SHA, dates, files, evidence
- `answer_keys.md` — defect, location, why it is real, expected finding
- `rejected.md` — rejected and uncertain candidates
- `hooman_checklist.md` — human review checklist
- `validation.json` — validator and URL/cutoff results
- `results.json` — machine-readable summary

## Limits

- Cases are pending human review.
- `pre/` contains the changed files from the parent commit, not a full upstream checkout.
- Two Django follow-up fixes were later reverted on a stable branch. The introducing defects remain documented by those follow-up commits.
- Nothing was committed or pushed.
