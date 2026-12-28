# Turn 06c: rate-limit retries and the live runs

Date: 2026-12-28

## 1. Intent

Let a trial survive a busy free provider by waiting out 429 errors in a recorded way, then run the first real trials of both versions, review every judgment against the known pitfalls, decide D1 and D2, and keep the results as the stored reference runs (D3).

## 2. Specification

R16, R21, R29, R36, and D1, D2, D3. SPEC section 14. Serves DoD3, DoD4, DoD5 and DoD7.

## 3. Context

- The course key is spent. The app runs on OpenRouter :free models, which cost nothing but are limited by request count, about 20 a minute.
- In the probes, the same free model returned 429 "Provider returned error" in one run and passed in the next.
- A retry after a 429 is a new billed-free call. It must be visible in the protocol, like every other call.
- The interface (Turn 07) should be able to show that a participant is waiting for a busy provider.

## 4. Prompt

```
Read AGENTS.md and docs/LESSONS.md, then SPEC.md requirements R15, R16, R21, R29 and R36 (new), and section 7 of docs/turns/06b-reasoning-and-live-runs.md.

Turn 06c: retry rate-limit errors. Requirement: R36.

1. In tribunal/pipeline.py, when a call raises a rate-limit error (openai.RateLimitError, or any error whose status code is 429), wait and make the same call again, at most twice, with the waits from settings. Every try is recorded as its own attempt in the protocol, with its error. These tries do not use up the one validation retry of R15. After the last try, the participant fails as in R16. Check the budget (R29) before every try.
2. While waiting, call on_event(participant_id, "waiting"), so the interface can show that the provider is busy.
3. Settings: rate_limit_waits, loaded from RATE_LIMIT_WAITS as comma-separated seconds, default "10,30". A bad value is a plain error. Add it to secrets.example.toml with a one-line comment.
4. run_trial takes the sleep function as an optional parameter, defaulting to time.sleep, so tests never really wait.
5. Other errors (404, timeouts, other status codes) still fail at once, as before.
6. Tests with no network, each with one deliberate break, one at a time:
   - a 429 then a valid output: the participant is done, and the protocol holds the failed try and the good one,
   - three 429s: the participant fails, with three attempts recorded,
   - a 404 fails at once, with no wait,
   - the waits come from settings and reach the sleep function in order,
   - a 429 followed by an invalid output still gets its one validation retry,
   - "waiting" reaches on_event.

Do not touch SPEC.md or docs/. Make no live model call. Do not run check_models.py or live_run.py.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. Run both versions:
   uv run python scripts/live_run.py --version 1
   uv run python scripts/live_run.py --version 2
   grep -rn "sk-or" runs/ must find nothing. If a run fails on a busy provider, run it again. Keep only the best complete run of each version in runs/reference/.
2. Read the three judgments of each run. For every judgment answer the five questions: every fact cited from the agreed record, no hindsight, no advocate claim treated as fact, a specific doubt, nothing on whether Daenerys was good or evil.
3. Each "no" is a finding for SPEC section 14 and section 15.
4. Record D1 and D2 with the reason in SPEC section 13 and the AGENTS.md decisions log. Bump SPEC to 0.8.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

## 8. Outcome
