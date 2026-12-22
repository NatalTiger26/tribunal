# Turn 02: charge sheet format, loader and validation

Date: 2026-12-22

## 1. Intent

Make the charge sheet a checked input, so that a bad submission is refused before any model call. Put the Jon Snow case into the agreed format as the default.

## 2. Specification

R1, R2, R3, R23. Serves DoD1.

## 3. Context

- `SPEC.md` sections 4 and 6 (charge sheet).
- `docs/asset-pack.md`, Asset 01. The case text must be copied exactly, not paraphrased. The Markdown wraps lines, so compare text with whitespace collapsed.
- Fact IDs are F1 to Fn in order. TRB-JS-001 has 8 facts (F1 to F8), 6 open questions, 5 evidence rules.
- Allowed verdicts for this case: "JUSTIFIED" and "NOT JUSTIFIED".
- Advocate profiles and judge questions are optional in a submission (R2, R4). Generic roles are a later turn. This turn only needs the fields to be optional.

## 4. Prompt

```
Read AGENTS.md, then SPEC.md sections 4 and 6 (the charge sheet requirements R1 to R4).

Turn 02. Requirements: R1, R2, R3, R23.

1. Create case/trb-js-001.json holding the charge sheet from docs/asset-pack.md, Asset 01, in the format R1 describes. Copy every sentence exactly. Facts get IDs F1 to F8, open questions Q1 to Q6, evidence rules E1 to E5.
2. Create tribunal/charge.py with:
   - a function that loads a charge sheet from a JSON file or string,
   - a validator that returns a list of problems in plain words, one per problem, and an empty list when the sheet is valid. It checks every required field in R1, that there are exactly two allowed verdicts, that there is at least one fact, and that IDs are unique and in order. Advocate profiles and judge questions are optional.
3. Tests, with no network:
   - the shipped Jon Snow file is valid,
   - every fact, open question and evidence rule in the JSON appears in docs/asset-pack.md, comparing with whitespace collapsed,
   - for each required field, removing it gives a problem that names that field,
   - three allowed verdicts, zero facts, or duplicate IDs are each refused,
   - no sentence from case/trb-js-001.json appears in any .py file (R23).

Do not touch SPEC.md or docs/.

First give me a plan: files, the requirement each serves, and every assumption you cannot verify. Wait for my approval before writing anything.
```

## 5. Plan

## 6. Execution

## 7. Verification

```
uv run pytest -v
```

Read by hand: open `case/trb-js-001.json` next to Asset 01 and check the 8 facts word by word. Check that the validator messages are readable by a user, not stack traces.

## 8. Outcome
