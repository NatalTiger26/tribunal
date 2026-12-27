# Turn 06: settings, live-run tooling and the reference run

Date:

## 1. Intent

Run the first real trial on the course key, measure what it costs and how often outputs pass the format checks, choose the model and temperature (D1, D2), and keep the result as the stored reference run the app shows by default (D3).

## 2. Specification

R26, R28, R29. Decisions D1, D2, D3. Serves DoD3 and DoD4.

## 3. Context

- The agent writes the tools. I run the live call myself, because it needs the key and costs money. The agent must never read `.env` or `.streamlit/secrets.toml` (AGENTS.md rule 10, `opencode.jsonc`).
- On Streamlit Community Cloud, secrets arrive as environment variables. Locally they come from `.streamlit/secrets.toml`.
- The course key has a $5 lifetime limit. One trial should cost a few cents at most.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 8, 9 and 13.

Turn 06: live-run tooling. Requirements: R26, R28, R29. Decisions D1 and D2. You write the tools. I run the live call myself. Do not run it. Do not open .env or .streamlit/secrets.toml.

1. tribunal/settings.py: load_settings() reads each key from environment variables, then from .streamlit/secrets.toml (with tomllib, no Streamlit import), then from defaults. Keys: OPENROUTER_API_KEY, MODEL_ADVOCATE, MODEL_JUDGE, TEMPERATURE_ADVOCATE, TEMPERATURE_JUDGE, MAX_RUN_COST_USD, MAX_RUN_TOKENS, TIMEOUT_SECONDS, MAX_TOKENS, JSON_MODE, ACCESS_CODE, DAILY_LIVE_RUNS. If the key comes from the file, put it in os.environ so OpenRouterClient finds it. Never print, log or repr the key or the access code.
2. OpenRouterClient: optional json_mode. When on, send response_format {"type": "json_object"}.
3. scripts/live_run.py: loads settings, runs one trial on case/trb-js-001.json with real clients, prints one line per participant (status, attempts, latency, cost) and the total cost, and writes the protocol to runs/reference/ as JSON and Markdown, named with the date and the case ID. It exits with a clear message if the key is missing. It refuses to run if MAX_RUN_COST_USD is above 0.50.
4. secrets.example.toml at the repo root: every key above with a placeholder value and a one-line comment. No real values.
5. load_settings takes an optional secrets_path. Tests must always pass a temporary file or a missing path, never the real .streamlit/secrets.toml.
6. Tests, with no network: settings load from env and from a temporary secrets file, env wins over the file, defaults apply. The key and access code never appear in repr(settings). The cost-cap refusal works. Script logic is tested with FakeClient only.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. `cp secrets.example.toml .streamlit/secrets.toml`, then fill in `.streamlit/secrets.toml`:
   - `OPENROUTER_API_KEY`: the course key.
   - `MODEL_ADVOCATE` and `MODEL_JUDGE`: the exact model slug from openrouter.ai/models. Start with the same inexpensive model for both.
   - `TEMPERATURE_ADVOCATE = 0.7`, `TEMPERATURE_JUDGE = 0.3`, `JSON_MODE = true`, `MAX_RUN_COST_USD = 0.10`.
   - `ACCESS_CODE`: a code only I and the teacher will know. `DAILY_LIVE_RUNS = 10`.
2. `git status`. `.streamlit/secrets.toml` must not appear.
3. Run the trial: `uv run python scripts/live_run.py`
4. Read the printed lines. All 7 should be done. Note the total cost.
5. If any participant failed on format, switch `JSON_MODE` on if it was off, or try another model, and run again. Note each attempt in section 7.
6. Read the three judgments in the Markdown file in `runs/reference/`. Check each verdict is exactly one of the two allowed strings and each reason cites fact IDs.
7. Keep only the best complete run in `runs/reference/`. Delete failed attempts or move them out of the repo folder.
8. `grep -rn "sk-or" runs/` must return nothing.
9. Record D1 and D2 (model and temperature, with the reason) in the AGENTS.md decisions log and in SPEC section 13. Bump SPEC to 0.4.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

Live run results: model, JSON mode, statuses, attempts, total cost, any reruns and why.

## 8. Outcome
