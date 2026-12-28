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

## 8. Outcome

Live address:
