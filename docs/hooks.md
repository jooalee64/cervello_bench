# Main-repo hooks (proposed)

These are the only changes the bench needs in the main Cervello repo. Adam owns them. Shapes below are a proposal; adjust to the real code and update `client.py` to match.

## Hook 1 · Run one case

`POST /bench/run` (staging only, auth via `CERVELLO_BENCH_TOKEN`)

```json
{
  "case_id": "py-flask-0007",
  "repo": "owner/name",
  "base_sha": "abc123",
  "bug_report": "Title and body text",
  "replay": "off | record | replay"
}
```

Response: `{ "run_id": "...", "status": "queued" }`. Poll `GET /bench/run/{run_id}` until `status` is `done` or `failed`; the done payload includes `pr_url` (nullable).

## Hook 2 · Export a trajectory

`GET /bench/trajectory/{run_id}` returns ordered events:

```json
{
  "run_id": "...",
  "events": [
    {"step": 1, "role": "classifier", "type": "llm_call", "model": "...",
     "input_tokens": 1200, "output_tokens": 300, "cost_usd": 0.004,
     "started_at": "2026-11-20T10:00:00Z", "ended_at": "2026-11-20T10:00:02Z"},
    {"step": 2, "role": "planner", "type": "tool_call", "tool": "read_file", "...": "..."}
  ],
  "outcome": {"pr_opened": true, "merged": false, "revision_rounds": 1}
}
```

If the trajectory table already has a different shape, export it as-is and adapt `trajectory.py`; don't reshape the table for the bench.

## Hook 3 · Replay switch

`CERVELLO_REPLAY=record|replay` (or the `replay` field in hook 1). In `record`, every model call stores `(hash(prompt, model, params) -> response)`. In `replay`, calls are served from that store and fail loudly on a cache miss. This makes the 20-case suite cheap and deterministic in CI.

## PR trigger

A workflow in the main repo, on PRs touching agent or prompt paths, sends `repository_dispatch` (`event_type: bench-run`, payload: PR number, head SHA) to this repo. The bench posts its result back as a PR comment.
