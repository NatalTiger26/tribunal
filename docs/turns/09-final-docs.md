# Turn 09: final README

Date: 2026-12-28

## 1. Intent

Let the grader find, run and check everything from the README alone: the live address, how to use the app, how to run it locally, and where each DoD line is implemented and proven.

## 2. Specification

SPEC section 11, N4. Serves DoD6.

## 3. Context

- Live address: https://tribunal-trb-js-001.streamlit.app/ (Turn 08).
- Models are paid OpenRouter models on the author's own key with a $2 credit limit (D1 revised, SPEC 0.10). A trial takes a few minutes and costs under a cent.
- The screen still says "A trial on free models takes about 10 to 20 minutes." (app.py, LIVE_TRIAL_TIME_NOTE). SPEC N4 now says a few minutes, up to about 20 when a provider is busy.
- The access code is never written in the repository. The README says to ask the author.
- My own close-out edits to SPEC.md, AGENTS.md and AUDIT.md happen after this turn, by hand.

## 4. Prompt

```
Read AGENTS.md, README.md, SPEC.md sections 2, 6, 11, 13 and 14, and docs/AUDIT.md.

Turn 09: final README and one screen text. Requirements: SPEC section 11, DoD6, N4.

1. app.py: change LIVE_TRIAL_TIME_NOTE to "A trial usually takes a few minutes, and up to about 20 minutes when a provider is busy." Update any test that checks the old text. Change nothing else in app.py.
2. README.md: put the live app address https://tribunal-trb-js-001.streamlit.app/ near the top.
3. README.md: add "Using the app": the two versions (one model for all seven participants, or seven different models) and how to choose one, the stored reference run of each version shown by default, that live trials need an access code available from the author, and how to upload a charge sheet, with case/trb-js-001.json as the example of the format. Say that a trial takes a few minutes and that each run shows its own cost.
4. README.md: "Models and cost": the models of each version from SPEC D1, that they are paid OpenRouter models on a key with a hard credit limit, and that free models were tried first and failed (point to docs/turns/08-deploy.md). Add one sentence that a judge's verdict can differ between runs on the same model, so one run per version shows the difference between the versions without explaining it.
5. README.md: replace "Configuration" and "Running the app" for local use: copy secrets.example.toml to .streamlit/secrets.toml, fill in the key and the access code, then uv run streamlit run app.py. Every command in a fenced bash block.
6. README.md: add "Checking the definition of done": a table with each DoD line from SPEC section 2, where it is implemented, and the test or manual check that proves it. Name real test files and real turn files.
7. README.md: add "How it was built": built by directing OpenCode, one turn file per turn in docs/turns/, the log in docs/AUDIT.md, the context file AGENTS.md, and the lessons in docs/LESSONS.md.
8. README.md: update "Running the tests", "Project structure" and "Status" to the final state. Run uv run pytest and state the real count.
9. Keep the style: short plain sentences, no semicolons, no em dashes, no emojis, no badges.

Do not touch any other file. Do not write the access code or any key anywhere. Make no live model call.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual close-out after the agent finishes (I do these)

1. SPEC.md: version 1.0, status final. Section 13 lists D1 to D7 as decided. Section 15 has a line for 1.0 that names what the live runs changed.
2. AGENTS.md: "Current state" lists every turn. The decisions log is complete.
3. docs/AUDIT.md: one row per turn, with every prompt and result commit hash.
4. `uv run pytest -v`, all pass.
5. `grep -rn "sk-or" --exclude-dir=.venv .` finds only the prefix in the no-secrets test. `git status` shows no secrets file.
6. Open the live app once more after the push, and check the new time text.
7. Email the access code to Prof. Gorsky privately, so he can run a live trial.
8. On the course page, fill in both the repository link and the live address, then "Save and run the check".

## 5. Plan

Plan agent, DeepSeek V4.1 Flash 1214 Free: change only LIVE_TRIAL_TIME_NOTE in app.py, update its test first and watch it fail, then rewrite README.md with the sections the prompt lists. Four assumptions: the live address serves the final push, the test count stays 336, "about one page" in SPEC section 11 means concise rather than a strict limit, and every cited path must be checked. Approved with one addition: a note that Streamlit Community Cloud puts an unused app to sleep and how to wake it.

## 6. Execution

Agent's end-of-turn report, summarised:

- Changed: app.py (LIVE_TRIAL_TIME_NOTE only), tests/test_app.py (the assertion for the new text), README.md.
- The updated test failed against the old text, then passed after the change.
- All 19 linked paths and all 11 named tests in the README exist. No semicolons, em dashes or emoji. The old "10 to 20 minutes" text remains only in the SPEC revision log.
- uv run pytest: 336 passed.

## 7. Verification

```
uv run pytest -v
```

Checked again on a clean environment: 336 passed. The README's links, test names, model names and live address were read against the repository and SPEC D1. The diff of app.py is the one line.

Live app after the push: see the close-out below.

## 8. Outcome

The README lets a reader find the live app, use both versions, run it locally, and trace each DoD line to its code and its proof. The screen now gives the real trial time. SPEC is at 1.0, final.

Close-out, 29 Dec 2026: SPEC 1.0 with a revision line naming what the live runs changed. AGENTS.md current state lists every turn and the decisions log is complete. docs/AUDIT.md has one row per turn.
