# Turn 03: advocate and judge output validator

Date: 2026-12-28

## 1. Intent

Let code, not reading, decide whether each agent's output has the required shape. This is the gate that keeps a malformed answer from being shown as a result.

## 2. Specification

R12, R13, R14. Serves DoD3, and DoD5 through the failure path in a later turn.

## 3. Context

- `SPEC.md` section 6 (output format).
- The judge verdict must match one of the charge sheet's two allowed verdicts exactly, so the validator takes the charge sheet as input. It must not hard-code "JUSTIFIED".
- Fact IDs in outputs must exist in the charge sheet.
- The validator only reports problems. It never fixes or rewrites output (R16).

## 4. Prompt

```
Read AGENTS.md, then SPEC.md section 6, requirements R12 to R14 and R16.

Turn 03. Requirements: R12, R13, R14.

1. Create tribunal/validate.py with two functions, one for advocate output and one for judge output. Each takes the raw model text and the loaded charge sheet, and returns the parsed output (or nothing) plus a list of problems in plain words.
2. Rules from R14: the text parses as JSON, every field is present and non-empty, advocate points are exactly 3, judge reasons are at least 2, every fact ID exists in the charge sheet, the advocate closing is 120 words or fewer, the judge verdict equals one of the charge sheet's allowed verdicts exactly.
3. The validator never changes the content. No trimming, no case changes, no repair.
4. Put test fixtures in tests/fixtures/. Tests, with no network:
   - one valid advocate output and one valid judge output pass,
   - each of these fails with a problem that names the cause: invalid JSON, a missing field, 2 points instead of 3, 1 reason, unknown fact ID F9, a closing of 121 words, verdict "Justified" in the wrong case, a verdict not in the allowed list.

Do not touch SPEC.md or docs/.

First give me a plan: files, the requirement each serves, and every assumption you cannot verify. Wait for my approval before writing anything.
```

## 5. Plan

Plan agent, Claude Sonnet 5.5: tribunal/validate.py with validate_advocate_output and validate_judge_output, each returning (parsed or None, problems). tests/test_validate.py with tests named after requirements. One fixture file per failing case, plus a 120-word boundary case. Standard library only.

Its three questions were answered before approval:

1. Fenced JSON stays strict. Live runs use JSON mode, and stripping a fence would be a repair (R16). If fences cause failures in the live runs, the spec will be revised then.
2. Extra fields are ignored. The spec has no rule against them.
3. One fixture file per failing case, so the word counts can be checked by eye.

Its assumptions 1 to 9 were accepted. Model confirmed as Claude Sonnet 5.5 in the status line.

## 6. Execution

Agent's end-of-turn report, summarised:

- Files: tribunal/validate.py, tests/test_validate.py (27 tests), tests/fixtures/ (14 files). SPEC.md, docs/ and case/ untouched. No dependencies added.
- uv run pytest -v: 78 passed.
- Deliberate-break check: six mutations of validate.py, each restored from a backup. Closing limit 121: 2 failed. Case-insensitive verdict: 3 failed. Parsed output returned despite problems: 16 failed. One reason allowed: 3 failed. Two points allowed: 4 failed. Fact-ID check skipped: 6 failed. One run first reused a stale bytecode cache and was redone with caching off.
- Spec gaps reported: "one sentence" for position is checked only as non-empty. Fenced JSON fails by design. Word count is len(text.split()). The validator assumes the charge sheet already passed validation, so the pipeline must validate the sheet first (R3).

## 7. Verification

- Ran uv run pytest in a clean environment: 78 passed.
- Closing fixtures counted: advocate_closing_120.json has 120 words, advocate_closing_121.json has 121.
- Read tribunal/validate.py: no verdict string or fact ID is hard-coded. strip() is used only to test for emptiness, never to change a value. Any problem returns None as the parsed output.
- git status before the commit: only tribunal/validate.py, tests/test_validate.py and tests/fixtures/ were new.

## 8. Outcome

Done. Carried to Turn 05: the pipeline must validate the charge sheet before calling the output validator. Carried to Turn 06: watch for fenced JSON and multi-sentence positions in the live runs.
