# Turn 08: deployment

Date: 2026-12-28

## 1. Intent

Put the app on Streamlit Community Cloud from the public repository, with the course key in its secrets, and check every flow on the live address.

## 2. Specification

SPEC sections 10 and 11. Serves DoD6.

## 3. Context

- Streamlit Community Cloud picks the first dependency file it finds, in this order: uv.lock, Pipfile, environment.yml, requirements.txt, pyproject.toml. Its documentation says to use only one. This repository already has uv.lock, so the cloud installs with uv from the lock file and a requirements.txt would be ignored or cause confusion (checked against docs.streamlit.io, 28 Dec 2026).
- The cloud runs `app.py` from the repository root.
- Secrets are pasted into the app's settings, never committed.
- Python version is chosen in the deploy screen's advanced settings.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 10 and 11.

Turn 08: prepare for Streamlit Community Cloud. Requirement: DoD6.

Streamlit Community Cloud uses the first dependency file it finds, in the order uv.lock, Pipfile, environment.yml, requirements.txt, pyproject.toml, and its documentation says to keep only one. This repository has uv.lock, so the cloud installs with uv from it.

1. Confirm uv.lock is current with pyproject.toml (uv lock --check) and that it pins streamlit and openai. Do not add requirements.txt.
2. Confirm app.py imports the tribunal package when run from the repository root without installing it, and that nothing in app.py or tribunal/ depends on a path that exists only on my machine.
3. Confirm the app reads settings through tribunal/settings.py, with st.secrets as the fallback, so Streamlit Cloud secrets work. Confirm the app still starts and shows the stored runs when no secrets are set, with live trials disabled and the reason shown.
4. Add tests: pyproject.toml lists streamlit and openai as dependencies, requires-python allows 3.12, and the repository root has uv.lock and none of Pipfile, environment.yml or requirements.txt.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. Commit and push the result first. The cloud deploys from GitHub.
2. Go to share.streamlit.io and sign in with GitHub as NatalTiger26.
3. Create app. Repository `NatalTiger26/tribunal`, branch `main`, main file `app.py`.
4. Advanced settings: Python 3.12, because uv.lock requires 3.12. In Secrets, paste the same lines as my local `.streamlit/secrets.toml`.
5. Deploy and wait for the build. If it fails, copy the build log into section 7 and bring it to the next prompt.
6. On the live address, repeat the six checks from Turn 07. Run one live trial.
7. Note the cost of the live trial. The course key has no credit left, so only free models work, and every trial should cost $0.
8. Put the live address in section 8.

## 5. Plan

Plan agent, DeepSeek V4.1 Flash 1214 Free: no production changes unless a check fails. Confirm uv.lock is current and pins streamlit and openai, confirm imports and that no path depends on this machine, confirm the st.secrets fallback and that the app starts with no secrets, and add tests/test_deploy.py. Seven assumptions, all about the cloud itself. Approved as written, with the instruction to stop and report before changing production code if a check failed. None did.

## 6. Execution

Agent's end-of-turn report, summarised:

- Added tests/test_deploy.py with four tests: pyproject lists streamlit and openai, requires-python allows 3.12, the root has uv.lock and no Pipfile, environment.yml or requirements.txt, and the app starts with no secrets, shows both stored runs and keeps live trials disabled with the reason.
- uv lock --check passed. No machine-specific paths in app.py or tribunal/. A copy of only app.py, tribunal/, case/, prompts/ and runs/reference/ in a temporary folder started and showed both stored runs.
- Four deliberate breaks, each run alone and each caught. Removing openai from pyproject.toml made uv rewrite uv.lock, which the agent restored with git checkout.
- uv run pytest: 336 passed. No production file changed.

## 7. Verification

```
uv run pytest -v
```

Deployment log notes. Live checks 1 to 6 on the deployed app. Cost of the live trial.

Checked again on a clean environment: uv run pytest 336 passed.

Models before deployment (D1 revised, SPEC 0.10). None of the eight Version 2 runs that used free models on 28 Dec completed, and each failed somewhere new: rate-limited judges, ADV-D2 out of tokens, dropped connections on ADV-D1 and ADV-D2. The last three are below, and all are in runs/failed/ or the Turn 06c and 07 notes. Moving one model at a time to a paid model did not stop it, because the next free model failed instead. I made my own OpenRouter key with a $2 credit limit and moved all eight model slots to cheap paid models. OpenCode never uses this key.

| Run | Models | Result | Time | Cost |
|---|---|---|---|---|
| 2026-12-28-1945-v2 | free | partial, all three judges 429 | about 17 min | $0 |
| 2026-12-28-2054-v2 | free judges paid | failed, ADV-D2 (flint) connection error | 4 min | $0 |
| 2026-12-28-2107-v2 | ADV-D2 paid | failed, ADV-D1 (nemotron free) connection error | 5 min | $0 |
| 2026-12-28-2119-v2 | all paid | completed, 7 of 7 | under 5 min | $0.0077 |
| 2026-12-28-2152-v1 | all paid | completed, 7 of 7 | about 1.5 min | $0.0069 |

The failed runs are in runs/failed/. Probe (check_models.py) before the runs: all seven paid models answered, total $0.0002. Key usage after both runs: $0.013 of $2.

Review of the judgments with the five questions (Claude's review, for me to confirm).

Version 2, 2119 run: JDG-A (DeepSeek) NOT JUSTIFIED, passes all five, and answers its own Grey Worm question. JDG-B (Qwen) JUSTIFIED. Reason 3 cites F6 for a claim F6 does not support, and its answer says waiting "would have guaranteed more deaths", stating Q1 and Q2 as fact. JDG-C (Gemma) JUSTIFIED. Facts cited correctly, F5 included, but it calls further massacres "a foreseeable certainty", a prediction not labelled as one (E2), and its doubt only implies what would change the verdict.

Version 1, 2152 run on the paid model: NOT JUSTIFIED from all three judges. JDG-B's answer says Jon "could have withdrawn his support or publicly opposed her", treating Q2 as settled in the other direction.

What the runs show: JDG-A said NOT JUSTIFIED in every run. JDG-B said JUSTIFIED in three runs and NOT JUSTIFIED in this one, on the same model with temperature 0.3, so its verdict varies from run to run. One run per version cannot separate the effect of the model from that run-to-run variation, so the difference between Version 1 and Version 2 is shown, not explained. JDG-B treating an open question as settled appeared on two models, in both directions, which points to the role rather than the model.

Deployment, 28 Dec 2026. Streamlit Community Cloud, repository NatalTiger26/tribunal, branch main, app.py, Python 3.12, secrets pasted from my local secrets file. The build installed from uv.lock without errors. At my request Claude ran the checks in the Claude desktop browser pane. I typed the access code myself.

| Check on the live app | Result |
|---|---|
| Both tabs | Pass. Version 1: stored run from 16:22 UTC, completed, $0.0069, nemotron-3.5-lightning. Version 2: stored run from 15:49 UTC, completed, $0.0077, seven different models, verdicts NOT JUSTIFIED, JUSTIFIED, JUSTIFIED |
| Judge layout | Pass. Three equal columns, A, B, C. None of majority, tally, overall, combined, average or summary on the page |
| Downloads | Pass. JSON (parses: version 1, 7 participants, completed) and Markdown, both with the right type and file name |
| Bad upload | Pass. 12 problems listed, start disabled |
| Wrong code | Pass. A wrong value containing "é" keeps start disabled with the wrong-code message and no error, so the Turn 07 fix holds on the cloud |
| Live trial | Pass. Version 2, completed, 7 of 7, about 4 minutes, $0.0060. Verdicts NOT JUSTIFIED, JUSTIFIED, JUSTIFIED. Panels moved from not started to running to done |

Found on the live app: the screen still says "A trial on free models takes about 10 to 20 minutes." That is no longer true. Fixed in Turn 09.

## 8. Outcome

Live address: https://tribunal-trb-js-001.streamlit.app/

The app is deployed and every flow works on the live address. The cloud installed from uv.lock as planned. Moving to paid models on a key with a $2 limit turned trials from 10 to 30 minutes with frequent failures into complete runs of a few minutes for under a cent each. Total key usage by the end of the turn: under $0.02.
