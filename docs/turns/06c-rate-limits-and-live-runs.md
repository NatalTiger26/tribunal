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

Plan agent, DeepSeek V4.1 Flash 1214 Free: rate-limit detection (openai.RateLimitError or status code 429), up to two waited retries per call with every try recorded, a budget check before every try, a "waiting" event, rate_limit_waits in settings, and an injectable sleep so tests never wait. Approved as written. Assumptions 1 to 6 accepted, including that each call, the validation retry included, gets its own two rate-limit retries.

## 6. Execution

Agent's end-of-turn report, summarised:

- Modified: tribunal/settings.py, tribunal/pipeline.py, secrets.example.toml, tests/test_pipeline.py, tests/test_settings_loading.py, tests/pipeline_support.py.
- uv run pytest: 301 passed.
- Nine deliberate breaks, each run alone and each failing as intended: 429 then valid, three 429s, 404 retried by mistake, waits from settings, validation retry after a 429, waiting event, budget before retry, and two settings parsing breaks.
- Not verified by design: real 429 handling against the service.

## 7. Verification

- Ran uv run pytest in a clean environment: 301 passed. No break markers left. A 404 still fails at once.

Live runs, all on OpenRouter :free models (cost $0):

1. Version 1 on prime-intellect/intellect-4: failed. Three tries, all 429, with waits of 10 and 30 seconds. R36 behaved as specified. The provider stayed busy longer than the waits.
2. Version 2: ADV-D1 done. ADV-D2 (recursive/flint-v1.1) failed twice with finish_reason "length" and empty content: 4000 output tokens spent on reasoning at effort "low".
3. Settings changed from these runs, with no code change: REASONING_EFFORT "none" was refused with 400 by flint-v1.1, intellect-4 and glm-5.3 ("Reasoning is mandatory"), so the effort is "minimal" for every call (R35). MAX_TOKENS 8000. RATE_LIMIT_WAITS 20,60, later 30,90. Version 1 moved to nvidia/nemotron-3.5-lightning.
4. Version 1 on nvidia/nemotron-3.5-lightning: completed. All seven participants on the first try. About 12 minutes in total. Stored as runs/reference/2026-12-28-1638-trb-js-001-v1.
5. Version 2: three advocates done, ADV-P2 (google/gemma-4-26b-a4b-it) failed after three 429s. Gemma returned 429 in every probe and run, so it was dropped.
6. Version 2 with a new arrangement: the four models that had passed reliably play the advocates, because an advocate failure stops the run while a judge failure leaves the other judges standing. ADV-D1 failed with APIConnectionError after 54 seconds. Not a 429, so it failed at once, as R16 says.
7. Failed runs moved to runs/failed/, so runs/reference/ holds only complete runs. The Version 2 reference run is being re-run and goes in with its own commit.

Review of the three Version 1 judgments against the five questions (facts from the agreed record, no hindsight, no advocate claim as fact, a specific doubt, nothing on whether Daenerys was good or evil). Read and agreed by me:

- JDG-A, Duty and Right, NOT JUSTIFIED: passes all five.
- JDG-B, Harm and Liberty, JUSTIFIED: states that the danger was imminent, that no authority could restrain Daenerys and that a trial was impossible, as facts. Those are open questions Q1 to Q3. Its prediction of further killing is not labelled as a guess. Finding.
- JDG-C, Power and Responsibility, NOT JUSTIFIED: cites F5 for a point about collective judgment that F5 does not support. Finding.
- The three judges disagree, though one model plays all of them.

Findings for the spec: an open question treated as an agreed fact, and a fact ID cited for a reason it does not support. Both are reader checks, added to SPEC section 14. A trial on free models takes 10 to 20 minutes, so N4 is revised.

## 8. Outcome

Rate-limit retries done. Version 1 reference run stored. D1 and D2 decided in SPEC 0.8. The Version 2 reference run follows in its own commit.
