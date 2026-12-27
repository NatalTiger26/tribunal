# AGENTS.md

Context file for OpenCode on the Tribunal project. Maintained by Ajay Sharma. Updated whenever a decision, command or convention changes.

## What this project is

A Streamlit web app. A user submits a charge sheet about a decision someone made. Four LLM advocates argue it. Three LLM judges rule on it, each alone. The protocol shows the three verdicts side by side and never combines them. The default case is Jon Snow killing Daenerys Targaryen.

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

1. Isolation is the core requirement. Every advocate and judge call starts a fresh conversation. A judge prompt never contains another judge's output, retries included (R5 to R11, R15).
2. Failure looks like failure. Never show a default, guessed or parsed-from-invalid verdict. Never edit model output to make it pass (R16, R17).
3. Never add a tally, majority, average or combined verdict anywhere (R19).
4. Case and role text lives only in `case/` and `prompts/`, never in `.py` files (R23).
5. Charge sheet content is untrusted data. Keep it inside the marked data section of a prompt (R24).
6. Never write API keys or tokens into any file. Read them from environment variables or `st.secrets` (R26, N1).
7. Tests use the fake client and make no network calls (N2, R27).
8. Do not change `SPEC.md`. If it looks wrong, incomplete or contradictory, stop and say so.
9. Do not add dependencies without saying why.
10. Never open, read, print or search `.env` files or `.streamlit/secrets.toml`. They hold real keys. Use `secrets.example.toml` for the key names.
11. Never run anything that makes a live model call, such as `scripts/live_run.py` or a live trial in the app. I run those myself.

Commits and pushes are blocked in `opencode.jsonc`. I commit.

## When to stop and ask

- A requirement can be read two ways. Ask. Do not pick one silently.
- The task needs a file, fact or decision you cannot see. Ask for it.
- You disagree with my instruction or with the spec. Say so and give the reason before doing anything.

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
- Open: D1 (model per role) and D2 (temperature per role), to be decided from the first live run.
