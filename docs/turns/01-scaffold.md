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

Plan from the plan agent: create pyproject.toml, tribunal/__init__.py, tribunal/llm.py (Message, client Protocol, OpenRouterClient, FakeClient) and three test files. No app.py, no network in tests. Missing key raises RuntimeError at construction, before any request.

Sent back two changes. The key pattern would not have matched sk-or-v1- keys and could have flagged its own test file, so it was widened and given a detection test. The Python pin moved from an unverified [tool.uv] key to requires-python plus .python-version.

Accepted the rest: Message as TypedDict, CompletionResult with usage and cost (None when absent), FakeClient fails fast when its canned responses run out.

Model: DeepSeek V4 Flash Latest via OpenRouter.

## 6. Execution

Agent's end-of-turn report, summarised:

- R25: Client protocol with one method complete(messages) returning text and Usage(prompt_tokens, completion_tokens, cost).
- R26: OpenRouterClient uses the openai package against https://openrouter.ai/api/v1, reads OPENROUTER_API_KEY from the environment, takes model and temperature, raises RuntimeError naming the variable before any client is built.
- R27: FakeClient returns canned responses in order, records every message list in self.calls, raises a clear error when responses run out.
- N1: tests/test_no_secrets.py scans every file that would enter git for sk- plus 20 or more [A-Za-z0-9_-] characters. Sample keys are built at runtime. A separate test proves a fake sk-or-v1- key is detected.
- N2: all six tests are network-free.
- Files created: pyproject.toml, .python-version, uv.lock, tribunal/__init__.py, tribunal/llm.py, tests/test_fake_client.py, tests/test_openrouter_client.py, tests/test_no_secrets.py. No existing files modified.
- Commands: uv sync (CPython 3.12.13, openai 3.74.1, pytest 9.2.0), uv run pytest -v (6 passed), git status.
- Could not verify: the OpenRouter cost field shape and the real HTTP path, because tests may not make live calls.
- Spec gaps reported: none.

## 7. Verification

Ran myself: uv run pytest -v, 6 passed, including test_pattern_detects_a_fake_openrouter_key.
grep for "sk-or" found only the prefix in a comment and an assertion message in tests/test_no_secrets.py, no full key. The .pyc match is in ignored __pycache__.
git status shows only the planned files.
Read by hand: tribunal/llm.py reads the key from the environment only and raises before building the client.
Agent self-correction: the first pytest run had 1 failure from a test bug (fake given 1 canned response, called twice). The agent fixed the test, not the code. 6/6 after.
Unverified: the OpenRouter cost field and the real HTTP path, by design (N2). To be checked in the first live-call turn.

## 8. Outcome

Done. Next: Turn 02, charge sheet format, loader and validation.
