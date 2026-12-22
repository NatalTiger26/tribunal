# Turn 01b: README with install and run instructions

Date: 2026-12-22

## 1. Intent

The checkpoint reviewer warned twice that the README does not say how to install or run the project. A new reader should be able to install the project, run its tests and see its current state from the README alone.

## 2. Specification

SPEC.md section 11 (README for the grader). Supports DoD6.

## 3. Context

- Reader: the course grader and any developer who clones the repo.
- The Streamlit app does not exist yet. The README must not pretend it does.
- Only README.md may change.

## 4. Prompt

Rewrite README.md. Requirements:

1. Keep the opening description paragraph. Then use these headings, in this order: Requirements, Installation, Configuration, Running the tests, Running the app, Project structure, How this project is built, Status.
2. Put every command in a fenced code block marked bash, one command per line. No indented code blocks.
3. Requirements: Python 3.12, uv and git. Give the official uv install command for macOS and Linux and a link to the uv documentation.
4. Installation: clone https://github.com/NatalTiger26/tribunal.git, cd into the folder, run uv sync.
5. Configuration: live model calls read the OpenRouter key from the environment variable OPENROUTER_API_KEY. Show how to export it. Say that tests do not need it, that it must never be committed, and that .env and .streamlit/secrets.toml are git-ignored.
6. Running the tests: uv run pytest. Run it yourself and state the number of tests that pass.
7. Running the app: say plainly that the Streamlit app is not built yet. Give the planned command uv run streamlit run app.py and label it as planned. Do not invent features, flags or commands that do not exist.
8. Project structure: a short tree of what exists now. Every file or folder named must exist.
9. How this project is built: one short paragraph naming OpenCode, SPEC.md, AGENTS.md, opencode.jsonc, docs/AUDIT.md and docs/turns/.
10. Status: today's date and what is done so far.
11. Style: short plain sentences. No semicolons, no em dashes, no emojis, no badges. Under 90 lines.

Verification you must do: run uv sync and uv run pytest from the repo root and report the output. Do not run git clone or the uv install script. Check that every path in Project structure exists.

Only edit README.md. Do not commit.

First give me a plan, and list any assumption you cannot verify. Wait for my approval.

## 5. Plan

Plan: rewrite README.md only, keep the title and opening paragraph, add the eight headings in order, fenced bash blocks for every command, a tree of existing paths only, app marked as planned. Assumptions it flagged: the uv install command and docs URL come from outside the repo, and the repo URL comes from the prompt. Accepted as is.

Model: plan and build both ran on DeepSeek V4.1 Flash 1214 Free (OpenCode free tier). The paid model, DeepSeek V4 Flash Latest via OpenRouter, failed at the start of the build because the key lacked credit, and the build was re-run on the free model.

## 6. Execution

Agent's end-of-turn report, summarised: README.md rewritten, no other file changed, no commit. uv sync clean. uv run pytest 6 passed before and after the edit. README is 89 lines. The eight headings are in the required order. Five bash blocks and one tree block, no indented command blocks. No semicolons, em dashes, images or badges. Every path in Project structure exists. Not run, as instructed: git clone, the uv install script, the uv docs link.

## 7. Verification

Ran myself: git diff --stat shows only README.md. grep of headings shows the required order. uv run pytest, 6 passed. Read the README in full as a new reader. The app section states the app is not built yet.

## 8. Outcome

Done. Answers the reviewer's README warning as far as is honest before the app exists. Next: add OpenRouter credit, then Turn 02.
