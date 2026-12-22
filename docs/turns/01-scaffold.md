# Turn 01: project scaffold and model client

Date: 2026-12-22

## 1. Intent

Give every later turn a place to put code and a way to verify it. After this turn the project installs, tests run, and model calls go through one interface with a fake for tests.

## 2. Specification

R25, R26, R27, N1, N2. Supports DoD2 and DoD3 indirectly, because the isolation and format tests in later turns depend on the fake client.

## 3. Context

- `AGENTS.md` and `SPEC.md` sections 8 and 10.
- Python 3.12, managed with uv. No bare pip.
- No Streamlit code yet. The interface comes in a later turn.
- The fake client must record every call, because later tests inspect the prompts it received.
- No real network call in any test.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 8 and 10.

Set up the project skeleton for turn 01. Requirements: R25, R26, R27, N1, N2.

1. Create a uv project for Python 3.12 with a package named tribunal and a tests folder. Dependencies: openai. Dev dependency: pytest.
2. In tribunal/llm.py:
   - a Message type (role and content),
   - a client interface with one method that takes a list of messages and returns the text and usage (prompt tokens, completion tokens, cost if known),
   - an OpenRouterClient that uses the openai package with base URL https://openrouter.ai/api/v1. It reads the API key from the environment variable OPENROUTER_API_KEY and takes the model name and temperature as arguments. It must fail with a clear error if the key is missing.
   - a FakeClient that returns canned responses in order and records every list of messages it receives.
3. Tests, with no network:
   - FakeClient returns responses in order and records calls,
   - OpenRouterClient raises a clear error when the key is missing, without making a request,
   - no tracked file contains a string that looks like an API key (N1).

Do not create app.py or any Streamlit code. Do not touch SPEC.md or docs/.

First give me a plan: files you will create, the requirement each serves, and every assumption you cannot verify from the repository. Wait for my approval before writing code.
```

## 5. Plan

## 6. Execution

## 7. Verification

Commands to run myself:

```
uv sync
uv run pytest -v
git status
```

Read by hand: `tribunal/llm.py` has no key in it, and the fake records the full message list.

## 8. Outcome
