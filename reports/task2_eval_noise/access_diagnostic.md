# Task 2 · Gemini Free access diagnostic

Status: **ready_to_run**

Gemini Free access is confirmed for a minimal request. The five-repeat evaluation has **not** been run. Waiting for approval.

## Provider implementation

| Question | Finding |
| --- | --- |
| Gemini supported? | Yes |
| Provider name | `gemini` |
| Kind | `openai_compat` |
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Required env var | `GEMINI_API_KEY` |
| Default model | None. `--model` is required. |
| Model allowlist in Cervello | None. `cervello models --remote gemini` lists ids the key can use. |
| Free Tier support | Cervello has no free/paid switch. Free Tier depends on the Google AI Studio project behind the key. |

## Environment, without exposing secrets

- Shell `GEMINI_API_KEY`: unset before this diagnostic
- `launchctl` `GEMINI_API_KEY`: unset
- `~/.cervello/config.toml`: `default_provider = "anthropic"` only
- `cervello-eval`: not installed
- After the supplied key was loaded into the diagnostic process: `cervello models --check` reported Gemini reachable, `GEMINI_API_KEY` set, no model selected

The key was not written into this repository.

## CLI and dev split

Verified help:

```text
cervello eval validate <PATHS>...
cervello eval run --case <CASE> [--provider <PROVIDER>] [--model <MODEL>] [--strategy a|b|c|d] [--json]
```

`--repeats` is not a flag on the installed CLI.

Local dev case:

```text
cervello eval validate /Users/jooalee/cervello-cli/examples/payments-idempotency
ok  payments-idempotency-001 (dev, 1 truth)
```

No production `verify/` suite is present.

## Connection test

Intended free model: `gemini-3.5-flash-lite`

- `cervello models --remote gemini` succeeded and listed 70 ids, including `models/gemini-3.5-flash-lite`
- Minimal `generateContent` request: HTTP 200
- Prompt tokens: 7
- Output tokens: 1
- Response preview: `pong`
- No authentication, permission, model-availability, or quota error

This was not the full benchmark.

## Exact five-repeat command

Do not run this until approval is given. `GEMINI_API_KEY` must already be set in the shell. Do not paste the key into chat or logs.

```bash
for i in 1 2 3 4 5; do
  cervello eval run \
    --case /Users/jooalee/cervello-cli/examples/payments-idempotency \
    --provider gemini \
    --model gemini-3.5-flash-lite \
    --json
done
```

`--repeats` is omitted because the installed CLI does not support it. Five identical runs are five invocations of the verified command.

## Remaining caveats

- Hooman's baseline runs are still not on this machine.
- The only local `dev` case is the example fixture, not a production suite.
- The Google AI Studio billing page was not opened. The successful free-tier model call is the evidence used here. If that project has billing enabled, later eval tokens could be metered even on a free-priced model.

## How to configure the key later

In the shell that will run the eval:

```bash
export GEMINI_API_KEY=...   # paste the key in the terminal, not in chat
cervello models --check
cervello models --remote gemini
```

Do not commit the key. Do not put it in `~/.cervello/config.toml`. Cervello reads the environment variable only.
