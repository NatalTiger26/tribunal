# Turn 06b: reasoning control and the live runs

Date: 2026-12-28

## 1. Intent

Make every call control its reasoning effort and leave room for the answer, then run the first real trials of both versions, review every judgment against the known pitfalls, choose the models and temperatures (D1, D2), and keep the results as the stored reference runs (D3).

## 2. Specification

R25, R26, R33, R35, and D1, D2, D3. SPEC section 14. Serves DoD3, DoD4 and DoD7.

## 3. Context

- All seven chosen models are reasoning models. OpenRouter counts reasoning tokens against max_tokens. When reasoning uses the whole budget, Chat Completions returns finish_reason "length" with empty content. The Turn 06 probe gave max_tokens 20, and five of seven models returned empty content.
- OpenRouter's request parameter is reasoning: {"effort": ...}, with effort one of none, minimal, low, medium, high. Some models reject "none", so the default is "low".
- The agent writes the code. I run every live call myself, on the course key.

## 4. Prompt

```
Read AGENTS.md and docs/LESSONS.md, then SPEC.md sections 8, 9 and 13 (R35 is new), and section 7 of docs/turns/06-live-run.md, which records the probe finding.

Turn 06b: reasoning control. Requirements: R25, R26, R33, R35.

1. Settings: add reasoning_effort, loaded from REASONING_EFFORT, default "low". Allowed values: none, minimal, low, medium, high. An unknown value is a plain error. Raise the default max_tokens to 4000. In secrets.example.toml, add REASONING_EFFORT with a one-line comment and set MAX_TOKENS to 4000.
2. OpenRouterClient: optional reasoning_effort. When set, send reasoning {"effort": <value>} with the request, through extra_body if the openai package needs it. CompletionResult carries the finish_reason.
3. make_client_for passes reasoning_effort from settings to every client, the same in both versions (R33).
4. Pipeline: when a reply has empty content and finish_reason "length", the attempt's problems say the model ran out of tokens before answering. It is still a failed attempt and still gets the one retry.
5. check_models.py: use max_tokens 300 and the settings' reasoning_effort. When a reply is empty, print its finish_reason, so a token problem is told apart from a format problem.
6. Tests with no network for each change, with one deliberate break each, one at a time.

Do not touch SPEC.md or docs/. Make no live model call. Do not run check_models.py or live_run.py.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. In .streamlit/secrets.toml, set MAX_TOKENS = 4000 and add REASONING_EFFORT = "low". git status must still not list the file.
2. Probe again: uv run python scripts/check_models.py. Replace any model that still fails.
3. Run both versions:
   uv run python scripts/live_run.py --version 1
   uv run python scripts/live_run.py --version 2
   grep -rn "sk-or" runs/ must find nothing. Keep only the best complete run of each version in runs/reference/.
4. Read the three judgments of each run. For every judgment answer the five questions: every fact cited from the agreed record, no hindsight, no advocate claim treated as fact, a specific doubt, nothing on whether Daenerys was good or evil.
5. Each "no" is a finding for SPEC section 14 and section 15.
6. Record D1 and D2 with the reason in SPEC section 13 and the AGENTS.md decisions log. Bump SPEC to 0.7.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

## 8. Outcome
