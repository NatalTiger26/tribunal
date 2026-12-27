# Turn 05: trial pipeline and protocol

Date:

## 1. Intent

Run a whole trial end to end against the fake client, with isolation, retries, failure handling and a spending ceiling, and record everything in a protocol. This is the core of the project. After this turn every DoD2 and DoD5 rule is proven by a test.

## 2. Specification

R5 to R11, R15 to R17, R21, R22, R28, R29. Serves DoD2, DoD3, DoD4 and DoD5.

## 3. Context

- `tribunal/llm.py` has `Client.complete(messages) -> CompletionResult(text, usage)`, `OpenRouterClient(model, temperature)` and `FakeClient(responses)`.
- `tribunal/roles.py` builds the messages. `tribunal/validate.py` checks outputs. `tribunal/charge.py` loads sheets.
- Calls run one at a time in the order of SPEC section 13. This keeps FakeClient's canned responses in a known order.
- A retry keeps the two-message shape: the violations are appended to the user message.
- Settings loading from the environment comes in Turn 06. This turn only needs a settings dataclass with defaults.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 6, 9, 10, 12 and 13.

Turn 05: the trial pipeline and the protocol. Requirements: R5 to R11, R15 to R17, R21, R22, R28, R29.

1. tribunal/settings.py: a Settings dataclass with model and temperature per role ("advocate", "judge"), timeout_seconds, max_tokens, max_run_cost_usd, max_run_tokens. Defaults only. Loading from the environment comes in a later turn.
2. tribunal/llm.py:
   - OpenRouterClient takes optional timeout and max_tokens and passes them to the API call.
   - FakeClient takes an optional list of Usage values, one per response, so tests can report cost. It can also be told to raise on a given call. Existing tests must still pass.
3. tribunal/pipeline.py: run_trial(sheet, client_for, settings, on_event=None) returns a Protocol.
   - client_for(role) returns the client for "advocate" or "judge".
   - Calls run one at a time: ADV-D1, ADV-D2, ADV-P1, ADV-P2, then JDG-A, JDG-B, JDG-C.
   - Every call uses fresh messages from tribunal/roles.py. Nothing carries over.
   - Each output is checked with tribunal/validate.py. On failure, one retry: the same two messages with the list of violations appended to the user message. A retry never contains another participant's output (R15).
   - A participant fails on an exception, a timeout, or a second validation failure. Its raw text is kept unchanged and its parsed output is None (R16, R17).
   - If any advocate fails, no judge runs and the run fails with the reason. If a judge fails, the other judges still run.
   - Budget (R29): before each call, if the run has reached settings.max_run_cost_usd, or settings.max_run_tokens when cost is unknown, stop and fail the run with the reason.
   - on_event(participant_id, state) is called with "running", "done" or "failed".
4. tribunal/protocol.py: the record of R21. Run ID, UTC timestamp, git commit (env var GIT_COMMIT, else git rev-parse --short HEAD, else "unknown"), SHA-256 of every file from roles.list_prompt_files(), model and temperature per role, argument order, and per participant: role, side, status, failure reason, parsed output, and every attempt with messages, raw text, problems, latency and usage. Plus run status, failure reason and total cost.
   - to_json() and to_markdown(), both complete. from_json() loads a stored run (R22).
5. Tests, with no network and FakeClient, matching SPEC section 12:
   - R5, R8: every recorded call has one system and one user message,
   - R7, R9: a unique marker string in each canned output. No advocate prompt contains another advocate's marker. No judge prompt, retries included, contains another judge's marker,
   - R10: argument order is identical in all judge prompts and in the protocol,
   - R11: all advocate calls come before any judge call,
   - R15 to R17: an advocate that fails twice stops the judges and fails the run. A judge that fails twice is "failed" with its violations, its raw text unchanged and parsed output None, while the other judges succeed. A client that raises counts as failure,
   - R21, R22: the protocol holds every prompt and response. to_json and from_json round-trip. to_markdown names every participant,
   - R29: a fake that reports high cost stops the run at the ceiling.

Do not touch SPEC.md or docs/. Make no live model call.

First give me a plan: files, the requirement each serves, and every assumption you cannot verify. Wait for my approval.
```

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

By hand:
- Find the R9 test. Check that it builds a judge retry and still finds no other judge's marker.
- Find the failed-judge test. Check that it asserts parsed output is None, not just a status string.
- Open `tribunal/pipeline.py` and confirm the judges are skipped when an advocate fails.

## 8. Outcome
