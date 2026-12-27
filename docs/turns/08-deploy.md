# Turn 08: deployment

Date:

## 1. Intent

Put the app on Streamlit Community Cloud from the public repository, with the course key in its secrets, and check every flow on the live address.

## 2. Specification

SPEC sections 10 and 11. Serves DoD6.

## 3. Context

- Streamlit Community Cloud installs packages from `requirements.txt` and runs `app.py` from the repository root.
- Secrets are pasted into the app's settings, never committed.
- Python version is chosen in the deploy screen's advanced settings.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 10 and 11.

Turn 08: prepare for Streamlit Community Cloud. Requirement: DoD6.

1. Create requirements.txt from the lock file with uv export, without dev dependencies, hashes or the project itself. Check uv export --help for the exact flags in this uv version. Confirm it lists streamlit and openai.
2. Confirm app.py imports the tribunal package when run from the repository root without installing it.
3. Confirm the app reads settings through tribunal/settings.py, with st.secrets as the fallback, so Streamlit Cloud secrets work.
4. Add a test that fails if requirements.txt is missing streamlit or openai.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual steps after the agent finishes (I do these)

1. Commit and push the result first. The cloud deploys from GitHub.
2. Go to share.streamlit.io and sign in with GitHub as NatalTiger26.
3. Create app. Repository `NatalTiger26/tribunal`, branch `main`, main file `app.py`.
4. Advanced settings: Python 3.12. In Secrets, paste the same lines as my local `.streamlit/secrets.toml`.
5. Deploy and wait for the build. If it fails, copy the build log into section 7 and bring it to the next prompt.
6. On the live address, repeat the six checks from Turn 07. Run one live trial.
7. Check the course key's remaining balance with the curl command, and note it.
8. Put the live address in section 8.

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

Deployment log notes. Live checks 1 to 6 on the deployed app. Remaining key balance.

## 8. Outcome

Live address:
