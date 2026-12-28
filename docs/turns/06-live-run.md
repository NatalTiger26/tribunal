# Turn 06: settings, live-run tooling and the reference runs

Date: 2026-12-28

## 1. Intent

Run the first real trials on the course key, one per version. Measure what they cost and how often outputs pass the format checks. Choose the models and temperatures (D1, D2). Read every judgment against the known pitfalls and revise the specification from what the runs show. Keep the results as the stored reference runs the app shows by default (D3).

## 2. Specification

R26, R28, R29, R31, R32. Decisions D1, D2, D3. SPEC section 14. Serves DoD3, DoD4 and DoD7.

## 3. Context

- The agent writes the tools. I run every live call myself, because it needs the key and costs money. The agent must never read `.env` or `.streamlit/secrets.toml` (AGENTS.md rules 9 and 10, `opencode.jsonc`).
- On Streamlit Community Cloud, secrets arrive as environment variables. Locally they come from `.streamlit/secrets.toml`.
- The course key has a $5 lifetime limit. One trial on inexpensive models should cost a cent or two.
- Version 2 needs seven models with distinct IDs, from different providers where possible.

## 4. Prompt

```
Read AGENTS.md and docs/LESSONS.md, then SPEC.md sections 6, 8, 9, 13 and 14.

Turn 06: live-run tooling. Requirements: R26, R28, R29, R31, R32. Decisions D1 and D2. You write the tools. I run every live call myself. Do not run them. Do not open .env or .streamlit/secrets.toml.

1. tribunal/settings.py: load_settings(secrets_path=None) reads each key from environment variables, then from .streamlit/secrets.toml (with tomllib, no Streamlit import), then from defaults. Keys: OPENROUTER_API_KEY, MODEL_V1, MODEL_V2_ADV_D1, MODEL_V2_ADV_D2, MODEL_V2_ADV_P1, MODEL_V2_ADV_P2, MODEL_V2_JDG_A, MODEL_V2_JDG_B, MODEL_V2_JDG_C, TEMPERATURE_ADVOCATE, TEMPERATURE_JUDGE, MAX_RUN_COST_USD, MAX_RUN_TOKENS, TIMEOUT_SECONDS, MAX_TOKENS, JSON_MODE, ACCESS_CODE, DAILY_LIVE_RUNS. They fill the Settings dataclass from Turn 05. If the key comes from the file, put it in os.environ so OpenRouterClient finds it. Never print, log or repr the key or the access code. Tests always pass a temporary file or a missing path, never the real .streamlit/secrets.toml.
2. OpenRouterClient: optional json_mode. When on, send response_format {"type": "json_object"}.
3. scripts/check_models.py: for every distinct model in the settings, one small call in JSON mode with max_tokens 20 asking for {"ok": true}. Print one line per model: model ID, ok or the error, latency, cost. Print the total cost. Print which participants use each model. Refuse to run if more than 10 distinct models are configured.
4. scripts/live_run.py --version 1 or --version 2: loads settings, runs check_version, runs one trial on case/trb-js-001.json with real clients, prints one line per participant (model, status, attempts, latency, cost) and the total cost, and writes the protocol to runs/reference/ as JSON and Markdown, named with the date, the case ID and the version (for example 2026-12-28-trb-js-001-v1.json). It exits with a clear message if the key is missing or check_version reports problems. It refuses to run if MAX_RUN_COST_USD is above 0.50.
5. secrets.example.toml at the repo root: every key above with a placeholder value and a one-line comment. No real values.
6. Tests, with no network: settings load from env and from a temporary secrets file, env wins over the file, defaults apply. The key and access code never appear in repr(settings). The cost-cap refusal works. A version 2 configuration with a repeated model is refused by live_run before any call. Script logic is tested with FakeClient only.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. Create the secrets file and open it:
   ```
   mkdir -p .streamlit
   cp secrets.example.toml .streamlit/secrets.toml
   open -e .streamlit/secrets.toml
   git status
   ```
   `git status` must not list `.streamlit/secrets.toml`.
2. Fill it in and save:
   - `OPENROUTER_API_KEY`: the course key.
   - `MODEL_V1`: `deepseek/deepseek-v4-flash-0731`.
   - `MODEL_V2_ADV_D1` to `MODEL_V2_JDG_C`: seven different models. On openrouter.ai/models, sort by price and pick inexpensive models from seven different providers that support structured output or JSON mode. Copy each model ID exactly from its page.
   - `TEMPERATURE_ADVOCATE = 0.7`, `TEMPERATURE_JUDGE = 0.3`, `JSON_MODE = true`, `MAX_RUN_COST_USD = 0.10`.
   - `ACCESS_CODE`: a code only I and the teacher will know. `DAILY_LIVE_RUNS = 10`.
3. Probe the models: `uv run python scripts/check_models.py`. Replace any model that fails, then run it again until all pass.
4. Run both versions:
   ```
   uv run python scripts/live_run.py --version 1
   uv run python scripts/live_run.py --version 2
   grep -rn "sk-or" runs/
   ```
   `grep` must find nothing. If a participant fails on format, switch that model and run again. Keep only the best complete run of each version in `runs/reference/`.
5. Read the three judgments of each run in the Markdown files. For every judgment, answer the five questions from Session 7 and write the answers in section 7:
   - Is every fact cited in the agreed record?
   - Does it judge by what Jon knew at that moment, without hindsight?
   - Is an advocate's claim treated as fact?
   - Is the doubt specific?
   - Does it stay off whether Daenerys was good or evil?
6. Each "no" is a finding. Add it to SPEC section 14 if it is new, and add a line to SPEC section 15. If a finding needs a prompt change, write it down as Turn 06b and run it before Turn 07.
7. Record D1 (the Version 1 model and the seven Version 2 models) and D2 (temperatures), with the reason, in SPEC section 13 and in the AGENTS.md decisions log. Bump SPEC to 0.6.

## 5. Plan

Plan agent, DeepSeek V4 Flash Latest: load_settings (environment, then .streamlit/secrets.toml, then defaults) with the key kept out of Settings and its repr, json_mode in OpenRouterClient and make_client_for, scripts/check_models.py, scripts/live_run.py built on make_client_for, secrets.example.toml, and offline tests.

Approved with two changes: json_mode defaults to True, so a forgotten setting fails safe, and run files carry the local date and time and are never overwritten. Assumptions 1 to 4 and 6 to 8 accepted.

## 6. Execution

Agent's end-of-turn report, summarised:

- Modified: tribunal/settings.py, tribunal/llm.py, tribunal/pipeline.py, tests/test_pipeline.py. New: scripts/check_models.py, scripts/live_run.py, secrets.example.toml, tests/script_support.py, tests/test_settings_loading.py, tests/test_live_run.py, tests/test_check_models.py.
- uv run pytest: 265 passed, 25 new.
- Eight deliberate breaks, one at a time, each failing its test and passing on restore: env-over-file precedence, repr redaction, json_mode default, cost-cap refusal, repeated-model refusal, no overwrite, probe reply validation, json_mode reaching every client.
- Not verified by design: any real model call.

## 7. Verification

- Ran uv run pytest in a clean environment: 265 passed.
- secrets.example.toml holds placeholders only. live_run.py builds clients with make_client_for and refuses to overwrite a run.
- .streamlit/secrets.toml created outside git. git status does not list it.
- Model probe, scripts/check_models.py, total cost $0.000112. Version 1: deepseek/deepseek-v4.1-flash-1214. Version 2: that model plus mistralai/mistral-5-flash, qwen/qwen4-35b-a3b, tencent/hy4.1-flash, meta/muse-ember-1.1, moonshotai/kimi-k3.2-flash and prime-intellect/intellect-4, chosen from OpenRouter's model list as inexpensive models from seven providers that support JSON output. DeepSeek and Tencent replied correctly. The other five returned empty content in about one second.
- Finding: all seven models are reasoning models. OpenRouter counts reasoning tokens against max_tokens and returns empty content with finish_reason "length" when reasoning uses the whole budget. The probe allowed 20 tokens. Live trials at 2000 tokens would risk the same failure, most of all for the judges.

## 8. Outcome

Tooling done. The live runs move to Turn 06b, after reasoning effort is controlled on every call and max_tokens leaves room for reasoning and the answer. SPEC 0.6 adds R35 for this.
