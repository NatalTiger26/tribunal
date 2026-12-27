# Turn 09: final README

Date:

## 1. Intent

Let the grader find, run and check everything from the README alone: the live address, how to use the app, how to run it locally, and where each DoD line is implemented and proven.

## 2. Specification

SPEC section 11. Serves DoD6.

## 3. Context

- Live address: from Turn 08, section 8.
- The access code is never written in the repository. The README says to ask the author.
- My own close-out edits to SPEC.md, AGENTS.md and AUDIT.md happen after this turn, by hand.

## 4. Prompt

Replace `<LIVE URL>` with the real address before committing this file.

```
Read AGENTS.md, README.md, SPEC.md sections 2, 11 and 13, and docs/AUDIT.md.

Turn 09: final README. Requirement: SPEC section 11, DoD6. Edit README.md only.

1. Put the live app address <LIVE URL> near the top.
2. Add "Using the app": the two versions (one model for all seven participants, or seven different models) and how to choose one, the stored reference run of each version, that live trials need an access code available from the author, and how to upload a charge sheet, with case/trb-js-001.json as the example of the format.
3. Update "Running the app" for local use: copy secrets.example.toml to .streamlit/secrets.toml, fill it in, then uv run streamlit run app.py. Every command in a fenced bash block.
4. Add "Checking the definition of done": a table with each DoD line from SPEC section 2, where it is implemented, and the test or manual check that proves it. Name real test files.
5. Update "Project structure" and "Status" to the final state. Run uv run pytest and state the real count.
6. Keep the style: short plain sentences, no semicolons, no em dashes, no emojis, no badges.

Do not touch any other file. Do not write the access code anywhere.

First give me a plan, with every assumption you cannot verify. Wait for my approval.
```

## Manual close-out after the agent finishes (I do these)

1. SPEC.md: version 1.0, status final. Section 13 lists D1 and D2 as decided. Section 15 has a line for 1.0 that names what the live runs changed.
2. AGENTS.md: "Current state" lists every turn. The decisions log is complete.
3. docs/AUDIT.md: one row per turn, with every prompt and result commit hash.
4. `uv run pytest -v`, all pass.
5. `grep -rn "sk-or" --exclude-dir=.venv .` finds only the prefix in the no-secrets test. `git status` shows no secrets file.
6. Open the live app once more.
7. On the course page, fill in both the repository link and the live address, then "Save and run the check".

## 5. Plan

## 6. Execution

## 7. Verification

## 8. Outcome
