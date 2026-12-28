# Turn 10: open live trials on the deployed app

Date: 2026-12-29

## 1. Intent

Let the grader run a live trial without an access code. The submission page has no private place for the code, and a code written in the public repository would protect nothing.

## 2. Specification

D3 (revised in SPEC 1.1), R30, SPEC section 7. Serves DoD6 and DoD7.

## 3. Context

- view.access_code_problems blocks a live trial when no code is configured or the entered code is wrong.
- Settings are read from the environment, then st.secrets, then .streamlit/secrets.toml, then defaults (R26).
- What stays in force: the daily cap (DAILY_LIVE_RUNS, in memory, resets on restart), the per-run ceiling (MAX_RUN_COST_USD 0.10) and the key's $2 credit limit on OpenRouter. A trial costs about a cent.

## 4. Prompt

```
Read AGENTS.md and docs/LESSONS.md, then SPEC.md sections 7, 9 and 13.

Turn 10: open live trials. Requirements: D3 as revised in SPEC 1.1, R30, SPEC section 7.

1. tribunal/settings.py: add the setting LIVE_TRIALS_OPEN, a boolean that defaults to false, read in the same order as the other settings. Add it to secrets.example.toml with a one-line comment.
2. tribunal/view.py: when live_trials_open is true, no access code is needed, whatever was entered. When it is false, the behaviour stays exactly as now.
3. app.py: when live trials are open, do not show the access code box, and show "Live trials are open. Each trial costs the author about a cent, so please run only what you need." The daily cap, the version check and the charge sheet check still apply in both modes.
4. README.md: "Using the app" says live trials on the deployed app need no code and a daily cap applies. "Run locally" says ACCESS_CODE is needed unless LIVE_TRIALS_OPEN is true.
5. Tests: open mode can start with no code entered, open mode still stops at the daily cap and on a bad Version 2 setup, the setting parses true and false and defaults to false, and the access code box is absent in open mode. The existing closed-mode tests must pass unchanged.

Do not touch SPEC.md or docs/. Do not write the access code or any key. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. Add LIVE_TRIALS_OPEN = true to my local .streamlit/secrets.toml.
2. Commit and push the result.
3. In the Streamlit Cloud app settings, add LIVE_TRIALS_OPEN = true to Secrets and save. The app restarts.
4. On the live address: no access code box, the open-trials line shown, one live trial completes.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

## 8. Outcome
