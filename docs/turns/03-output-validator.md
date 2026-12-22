# Turn 03: advocate and judge output validator

Date: 2026-12-22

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

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

Read by hand: the validator never edits its input. Count the words in the 121-word fixture myself.

## 8. Outcome
