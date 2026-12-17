# Task 2 · Evaluation noise baseline

Status: **blocked**. No Gemini Free evaluation was run. No substitute model was used.

## Inspection

| Item | Finding |
| --- | --- |
| `cervello-eval` | Not installed. `which cervello-eval` found nothing. |
| Installed CLI | `cervello 0.2.0` at `~/.local/bin/cervello` |
| Eval commands | `cervello eval validate <PATHS>...` and `cervello eval run --case <CASE>` |
| `--repeats` / suite / `--split` | Not present on the installed CLI. Those flags were not invented. |
| Schema | `/Users/jooalee/cervello-cli/schema/eval_run_result.schema.json` describes one `EvalRunResult` from `cervello eval run --json`. |
| Evaluation README | No `verify/eval/README.md` in this bench repo or `cervello-cli`. |
| Dev split | Schema allows `dev`, `val`, `heldout`. The only local `split = "dev"` case is the example `payments-idempotency-001`. No production dev suite is present. |
| Existing `runs.jsonl` / reports | None found in this repo, Desktop, or Documents. |
| Hooman baseline | Not accessible from this machine. |
| Gemini Free | `GEMINI_API_KEY` unset. `cervello models --check` reports Gemini **UNREACHABLE**. |
| Matching / precision-recall code | Not present in the installed CLI. Finding counts were not treated as precision or recall. |

Verified help, not assumed:

```text
cervello eval run --case <CASE> [--provider <PROVIDER>] [--model <MODEL>] [--strategy a|b|c|d] [--json]
```

Gemini also requires `--model`. The free-tier model id cannot be listed until `GEMINI_API_KEY` is set and `cervello models --remote gemini` is run.

## Why the evaluation was not executed

The task allows a run only when the provider is configured, the dev split exists, the command is verified, and no duplicate run is underway. Those conditions failed:

1. Gemini Free is not configured.
2. The production dev split is missing.
3. The requested `cervello-eval ... --repeats 5` command is not installed.
4. Hooman's existing-model runs are not available to reuse.

`reports/task2_eval_noise/runs.jsonl` is empty because no run was started. Existing results were not overwritten.

## Statistics

Mean precision, mean recall, sample standard deviation, min, max, range, and run-to-run differences were **not computed**. There are zero scored runs. See `statistics.json`.

## Stability, variance, and five-run sufficiency

These questions cannot be answered from this experiment because the five Gemini Free repeats did not happen.

What can be said now:

- Stability: unknown.
- Most variable metric: unknown.
- Five runs: enough only as an initial noise check **after** the suite scorer and Gemini Free config exist. Five repeats cannot estimate a tight confidence interval, but they can show whether identical settings already move precision or recall by more than a later claimed improvement.
- Limitations already visible: no suite command, no matching implementation, no production dev cases, no Gemini key, no Hooman baseline, and the example case is a single synthetic `dev` fixture rather than the evaluation split.

## Exact next action

1. Get Hooman's `cervello-eval` binary or `verify/` suite, and any baseline `runs.jsonl` / `report.json` he already produced. Do not rerun those if they exist.
2. `export GEMINI_API_KEY=...` for the Gemini Free account.
3. `cervello models --check` and `cervello models --remote gemini`, then pick the free-tier `--model`.
4. Validate the real dev split with `cervello eval validate <dev-suite-path>`.
5. Run only the command that binary actually documents. If that is still `cervello eval run`, repeat it five times per dev case with the same provider, model, and strategy, keep every JSON line, then score with the repository matching rules.

Until those steps are done, later comparisons have no noise floor.
