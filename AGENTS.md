# AGENTS.md

Context file for OpenCode on the Tribunal project. Maintained by Ajay Sharma. Updated whenever a decision, command or convention changes.

## What this project is

A Streamlit web app. A user submits a charge sheet about a decision someone made. Four LLM advocates argue it. Three LLM judges rule on it, each alone. The protocol shows the three verdicts side by side and never combines them. The default case is Jon Snow killing Daenerys Targaryen. It runs in two versions: Version 1 uses one model for all seven participants, Version 2 uses seven different models.

- `SPEC.md` is the specification. Every change must trace to a requirement ID (R1, N2, ...).
- `docs/asset-pack.md` is the source of truth for the default case text and roles. Never paraphrase it into code.
- `docs/AUDIT.md` and `docs/turns/` are the audit trail. I maintain them. Do not edit them.

## Commands

```
uv sync                      # install
uv run pytest                # all tests, no network
uv run streamlit run app.py  # run locally
```

## Layout

```
tribunal/   core package, no Streamlit import
app.py      Streamlit interface only
case/       charge sheets and role files
prompts/    prompt templates
tests/      pytest suite
docs/       asset pack, audit trail
```

## Hard rules

Each rule carries its reason, so it can be applied to cases it does not name.

1. Every advocate and judge call starts a fresh conversation, and a judge prompt never contains another judge's output, retries included. Independent rulings are the point of the Tribunal (R5 to R11, R15).
2. Failure looks like failure. Never show a default, guessed or parsed-from-invalid verdict, and never edit model output to make it pass. A silent default verdict is the worst fault this system could have (R16, R17).
3. Never add a tally, majority, average or combined verdict anywhere, across judges or across versions. A merged answer is exactly what the main purpose rules out (R19, R34).
4. Version 1 and Version 2 differ only in which model plays each participant. Never let the version change prompts, order, validation or display, because the comparison is only fair if everything else is equal (R33).
5. Case and role text lives only in `case/` and `prompts/`, never in `.py` files. One source of truth keeps the prompts checkable against the asset pack (R23).
6. Charge sheet content is untrusted data. Keep it inside the marked data section of a prompt, because a user can write instructions into a charge sheet (R24).
7. Every model call goes through `tribunal/llm.py`, because it is the only place that records cost and failures (R25, R28).
8. Never write API keys or tokens into any file. Read them from environment variables or `st.secrets`. A key committed once stays in the public history forever (R26, N1).
9. Never open, read, print or search `.env` files or `.streamlit/secrets.toml`. They hold the real key. Use `secrets.example.toml` for the key names.
10. Never run anything that makes a live model call, such as `scripts/live_run.py`, `scripts/check_models.py` or a live trial in the app. Live calls spend the course budget, so I run them myself.
11. Tests use the fake client and make no network calls, so they are free, fast and repeatable (N2, R27).
12. Write tests from the specification, not from the code, and name them after the requirement. A test copied from the code only proves that the code agrees with itself.
13. Do not change `SPEC.md`. If it looks wrong, incomplete or contradictory, stop and say so. The specification is my decision.
14. Do not add dependencies without saying why. Every package is code I must trust.

Commits and pushes are blocked in `opencode.jsonc`. I commit.

## When to stop and ask

- A requirement can be read two ways. Ask. Do not pick one silently.
- The task needs a file, fact or decision you cannot see. Ask for it.
- You disagree with my instruction or with the spec. Say so and give the reason before doing anything.

## Lessons

Read `docs/LESSONS.md` before planning. It holds corrections from earlier turns.

## Plans

When I ask for a plan, list the files you will touch, the requirement IDs each step serves, and every assumption you cannot verify from the repository.

## Conventions

- Python 3.12, type hints on public functions, small modules.
- Every new behavior gets a test in the same turn. Name tests after the requirement, for example `test_r9_judges_never_see_each_other`.
- Only `llm.py` talks to the network.

## End of turn report

1. Requirement IDs addressed.
2. Files changed.
3. The exact commands run to verify, and their results.
4. What you could not verify, and any spec gap you found.

## Current state

- Turn 00: spec, context file, asset pack and audit trail committed. No code yet.
- Turn 01: uv project, tribunal/llm.py with client interface, OpenRouterClient and FakeClient, 6 tests passing.
- Turn 01b: README with install, configuration, test and run sections.
- Turn 02: case/trb-js-001.json and tribunal/charge.py with validation. note_to_judges kept as an optional field.
- Turn 03: tribunal/validate.py with one fixture per failure rule. Fenced JSON is rejected by design.
- Turn 04: role files in case/ and prompts/, tribunal/roles.py builds every prompt, scripts/pre-commit runs the tests and a key scan.
- Turn 05: tribunal/settings.py, pipeline.py and protocol.py. Both versions, retries, failure handling, budget ceiling. Review findings open for Turn 05b.
- Turn 05b: review findings fixed. Verdict labels restricted, model IDs compared without spaces or case, make_client_for builds every client from settings, explicit valid flag per attempt.
- Turn 06: load_settings, scripts/check_models.py and scripts/live_run.py. The model probe showed reasoning models returning empty replies, fixed in Turn 06b.
- Turn 06b: reasoning effort on every call, max_tokens 4000, finish_reason recorded. The course key is spent, so the app uses free models.
- Turn 06c: rate-limit errors waited out and retried (R36). Version 1 reference run stored. Failed runs kept in runs/failed/.
- Turn 07: Streamlit interface in app.py over a pure tribunal/view.py. Both versions' stored runs, live trial behind the access code, daily cap, costs, downloads. Version 2 reference run is partial.
- Turn 08: deployment checks and tests. Models moved to paid (D1 revised). Complete reference runs for both versions. Live at https://tribunal-trb-js-001.streamlit.app/.
- Turn 09: final README and trial time text. SPEC 1.0. Project complete.
- Turn 10: LIVE_TRIALS_OPEN makes the access code optional (D3 revised, SPEC 1.1). The deployed app has live trials open.

## Decisions log

Each entry says what was decided and why, on the day it was decided.

- 2026-12-21: Python, uv and Streamlit. Python is the language I work in. Streamlit keeps the interface in Python and deploys free from a public repo.
- 2026-12-21: OpenRouter as the model provider. Named in Session 4, OpenAI-compatible, and lets each role use a different model.
- 2026-12-21: Agent outputs as JSON. Shape can then be checked by code, not by reading.
- 2026-12-21: Judges see the arguments in a fixed order. Every judge gets the same input, and the order is recorded.
- 2026-12-27: D3. Stored reference run by default, live trials behind an access code, plus a daily cap. The course key has a $5 lifetime limit, so strangers must not be able to spend it.
- 2026-12-27: D4. Download only, no database. Streamlit Community Cloud does not keep files, and no DoD line needs storage.
- 2026-12-27: D5. Generic roles in `case/generic/` for charge sheets that bring none. DoD1 lets users submit other cases.
- 2026-12-27: D6. JSON only. One format is easier to validate and to explain.
- 2026-12-27: D7. No model check of meaning. Shape is checked by code. Meaning stays the reader's job in this version.
- 2026-12-27: Calls run one at a time, not in parallel. Tests stay deterministic and the progress display stays simple. A trial still finishes in a few minutes.
- 2026-12-28: Two versions, from the teacher's updated asset pack. Version 1 uses one model for all seven participants. Version 2 uses seven different models, from different providers where possible. Everything else stays identical, so the versions can be compared fairly.
- 2026-12-28: A one-line CLAUDE.md imports this file, so tools that read CLAUDE.md get the same rules (Session 6).
- 2026-12-28: OpenCode runs on DeepSeek V4 Flash Latest from Turn 05b on. The key used for OpenCode was nearly spent, and the project spends no new money.
- 2026-12-28: The course key is spent and no other paid key is available. The app uses OpenRouter :free models, and OpenCode uses OpenCode's own free models, so the two do not share one daily allowance.
- 2026-12-28: D1. Version 1 uses nvidia/nemotron-3.5-lightning:free. Version 2 uses nemotron-3.5-lightning, recursive/flint-v1.1, nemotron-3-nano-omni-30b-a3b-reasoning and nemotron-3.5-super-vl for the advocates, and prime-intellect/intellect-4, z-ai/glm-5.3 and particle-ai/particle-1 for the judges, all :free. The most reliable models play the advocates, because an advocate failure stops the run.
- 2026-12-28: D2. Temperature 0.7 for advocates and 0.3 for judges. Reasoning effort minimal, because three models refuse none. max_tokens 8000. Rate-limit waits 30 and 90 seconds.
- 2026-12-28: D2 revised. max_tokens 16000, because free models ran out of 8000 in two live trials (Turn 07).
- 2026-12-28: D1 revised. Paid models on the author's own key ($2 credit limit), because none of eight Version 2 runs on free models completed. Version 1: nvidia/nemotron-3.5-lightning. Version 2: nemotron-3.5-lightning, mistral-small-3.2-24b-instruct, gpt-oss-20b and hy4.1-flash for the advocates, deepseek-v4.1-flash-1214, qwen3.7-flash and gemma-4-31b-it for the judges. OpenCode never uses this key.
- 2026-12-29: D3 revised. LIVE_TRIALS_OPEN makes the access code optional. The deployed app sets it to true, because the submission has no private channel for the code. The daily cap, the per-run ceiling and the key's $2 limit stay.
- Open: none of D1 to D7.
