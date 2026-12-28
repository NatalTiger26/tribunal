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

Plan agent, DeepSeek V4 Flash Latest: reasoning_effort in settings (default "low", allowed values checked), default max_tokens 4000, reasoning {"effort": ...} sent through extra_body, finish_reason on CompletionResult and FakeClient, make_client_for passing the effort to every client, an empty reply with finish_reason "length" reported as running out of tokens, and the probe at 300 tokens with the settings' effort.

Approved with one change: finish_reason is also recorded in every AttemptRecord and in both exports, so a stored run shows why an attempt failed. Assumptions 1, 2 and 4 to 6 accepted.

## 6. Execution

Agent's end-of-turn report, summarised:

- Modified: tribunal/settings.py, llm.py, pipeline.py, protocol.py, scripts/check_models.py, secrets.example.toml, and seven test files. 18 new tests.
- uv run pytest: 283 passed.
- During break 6, OpenRouter refused the request: the key OpenCode used had spent its whole $5 limit, which does not reset. The session continued on OpenCode's own free model, DeepSeek V4.1 Flash 1214 Free. It restored break 6, ran breaks 7 to 13 one at a time, then re-applied break 6 to see it fail, since that failure had not been observed before the interruption.
- Not verified by design: the real request path for extra_body and reasoning.

## 7. Verification

- Ran uv run pytest in a clean environment: 283 passed. No break markers left. OpenRouterClient sends reasoning through extra_body. Settings default max_tokens is 4000 and reasoning_effort "low".
- Checked the key in .streamlit/secrets.toml through OpenRouter's /api/v1/key: limit 5, usage 5.004, remaining 0. The course key was the key OpenCode used, so the build turns spent it. No other paid key is available.
- OpenRouter skips budget checks when every candidate endpoint is free, so the app moves to :free models, which are limited by request count instead of credit.
- Probe 1 on free models: nvidia/nemotron-3.5-lightning, recursive/flint-v1.1 and prime-intellect/intellect-4 passed. z-ai/glm-5.3, google/gemma-4-26b-a4b-it and particle-ai/particle-1 returned 429 "Provider returned error". nvidia/nemotron-3-ultra-550b-a55b returned 404 and was dropped.
- Probe 2 with a new lineup: nemotron-3.5-lightning, flint-v1.1, nemotron-3-nano-omni-30b-a3b-reasoning and nemotron-3.5-super-vl passed. intellect-4, gemma-4-26b-a4b-it and glm-5.3 returned 429. intellect-4 had passed ten minutes earlier.
- Finding: free providers answer 429 for a while and then work again. A trial that fails every 429 at once would often stop on a busy provider.

## 8. Outcome

Reasoning control done. The live runs move to Turn 06c, after rate-limit errors are waited out and retried in a recorded way. SPEC 0.7 adds R36 for this.
