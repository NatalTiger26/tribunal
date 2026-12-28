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

Plan agent, DeepSeek V4.1 Flash 1214 Free: add LIVE_TRIALS_OPEN to settings (default false, same precedence as the other settings), return no access-code problem when it is true, hide the access code box and show the open-trials notice in app.py, update README.md and secrets.example.toml, and add tests for open mode while leaving the closed-mode tests unchanged. Four assumptions, all about secrets and the cloud. Approved as written.

## 6. Execution

The Build ran on DeepSeek V4.1 Flash 1214 Free until OpenCode's free daily messages ran out, part way through the deliberate breaks. It left one break in place: app.py had "if False:" instead of "if sheet is None:", so two charge-sheet tests failed. I switched the same session to the paid DeepSeek V4.1 Flash 1214 on OpenRouter, the same model, to finish the turn, with a prompt that named the leftover break.

- Changed: tribunal/settings.py, tribunal/view.py, app.py, secrets.example.toml, README.md, tests/test_settings_loading.py, tests/test_view.py, tests/test_app.py.
- Deliberate breaks before the interruption, each alone and each caught: default flipped to true, loaded value hard-coded, example set to true, open-mode return removed, app open check replaced, daily-cap check removed, Version 2 check removed.
- After the interruption: the charge-sheet break was confirmed failing, then restored. README semicolons removed and the test counts updated.
- uv run pytest: 349 passed. No "if False" left in app.py.

## 7. Verification

```
uv run pytest -v
```

Checked again on a clean environment: 349 passed. No break markers. secrets.example.toml keeps LIVE_TRIALS_OPEN = false, so a fresh copy is closed by default.

Live app after the push and after adding LIVE_TRIALS_OPEN = true to the cloud's Secrets, 29 Dec 2026, checked by Claude in the Claude desktop browser pane at my request:

- First load: AttributeError at "if settings.live_trials_open". The cloud ran the new app.py with the old tribunal/settings.py still loaded in memory. Rebooting the app from share.streamlit.io fixed it.
- After the reboot: no error, no access code box, the open-trials notice shown, start enabled.
- One live Version 1 trial: completed, under 2 minutes, $0.0088. Verdicts NOT JUSTIFIED, JUSTIFIED, NOT JUSTIFIED.

## 8. Outcome

Live trials can be opened by a setting instead of a code that would have to be shared outside the repository. The deployed app sets LIVE_TRIALS_OPEN = true. The daily cap, the per-run ceiling and the key's $2 limit still bound the cost. Lesson: after a push that changes the tribunal package, reboot the cloud app, because it can keep old modules loaded. And a free model's daily quota can end a turn in the middle of a deliberate break, so check for a leftover break before trusting the result.
