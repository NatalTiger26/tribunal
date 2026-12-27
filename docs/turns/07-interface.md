# Turn 07: Streamlit interface

Date:

## 1. Intent

Give the user the screen from SPEC section 7: the stored run by default, a protected live trial, per-participant progress, three equal judge panels, failures that look like failures, and the protocol download.

## 2. Specification

R17 to R22, R30, SPEC section 7, decision D3. Serves DoD1, DoD4 and DoD5.

## 3. Context

- `run_trial(sheet, client_for, settings, on_event)` returns a Protocol. `Protocol.from_json` loads a stored run.
- `load_settings()` gives `ACCESS_CODE` and `DAILY_LIVE_RUNS`.
- The stored reference run is in `runs/reference/`.
- The screen logic goes in a pure, testable `view.py`. `app.py` only draws.
- On Streamlit Community Cloud, secrets are environment variables and also `st.secrets`.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 6, 7, 9 and 13.

Turn 07: the Streamlit interface. Requirements: R17 to R22, R30, SPEC section 7, decision D3.

1. Add streamlit as a dependency with uv. Say why.
2. tribunal/view.py, pure functions, no Streamlit import:
   - build_view(protocol) returns what the screen shows: the question, the three judge panels in the order A, B, C, the four advocate panels grouped by side, and the prompt and raw text of each participant.
   - A failed participant has status "failed", its reason, and no verdict field at all (R17).
   - No tally, count, majority, score, average or summary across judges anywhere (R19).
   - Each judge panel carries the line that the judge applies principles drawn from three books and does not claim to be the thinker (R20).
3. app.py, a thin layer over view.py and pipeline.py, following SPEC section 7:
   - Start: the question and the charge sheet. The newest run in runs/reference/ is shown by default, labeled "Stored run from <date>. Not a live result."
   - Charge sheet: keep the default case or upload a JSON file. An invalid upload lists every problem in plain words and starts nothing.
   - Live trial: needs the access code. Without the right code the start button is disabled and the screen says why. A daily cap of DAILY_LIVE_RUNS live trials, counted in a st.cache_resource store, pauses live trials with a message (R30). If a setting is missing from the environment, also look in st.secrets.
   - While running: every participant panel shows waiting, running, done or failed, updated from on_event. At the start the screen says a trial takes a few minutes.
   - Results: three equal columns for the judges, A, B, C. Advocates below, grouped by side. Prompts and raw text in expanders. Download buttons for the protocol as JSON and as Markdown (R22).
   - With no stored run and no trial yet, the judge area says no trial has run yet. No placeholder verdict.
4. Tests, with no network:
   - view tests for R17, R18, R19 and R20 using protocols built with FakeClient, including one with a failed judge,
   - an app smoke test with streamlit.testing.v1.AppTest: the app starts, shows the stored-run label, shows three judge panels, and shows no text such as "majority", "tally" or "overall verdict". Use a fixture protocol if runs/reference/ is empty,
   - the start button is disabled without the access code.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

Run `uv run streamlit run app.py` and check each path of SPEC section 7:

1. The stored run shows with its label and date.
2. Upload a bad file: `echo '{}' > /tmp/bad.json` and upload it. Every problem is listed. No trial starts.
3. A wrong access code keeps the start button disabled, with a reason.
4. The right code starts one live trial. Each panel moves through running and done. Note the cost.
5. The judges show in three equal columns, A, B, C. No count or summary anywhere.
6. Both downloads open.

Record each check in section 7.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

Manual checks 1 to 6, with what I saw.

## 8. Outcome
