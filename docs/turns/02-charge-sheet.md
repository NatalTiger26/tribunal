# Turn 02: charge sheet format, loader and validation

Date: 2026-12-28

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

Plan agent, Claude Sonnet 5.5: create case/trb-js-001.json, tribunal/charge.py and tests/test_charge.py. No new dependencies.

It asked three questions: what "subject of the act" maps to, whether to keep the Note to the judges, and whether open questions and evidence rules may be empty lists. I approved without answering them, so the agent used the defaults it had stated in the plan. I reviewed them afterwards and accepted all three:

- subject_of_act is the Deceased row (Daenerys Targaryen).
- note_to_judges is kept as an optional field, so no case text is lost. Turn 04 must put it into every judge prompt.
- open_questions and evidence_rules must be present but may be empty lists. Only facts needs at least one entry.

## 6. Execution

Agent's end-of-turn report, summarised:

- Files: case/trb-js-001.json (F1 to F8, Q1 to Q6, E1 to E5, allowed verdicts JUSTIFIED and NOT JUSTIFIED), tribunal/charge.py (load_charge_sheet, validate_charge_sheet, ChargeSheetError), tests/test_charge.py (45 tests). No dependencies added. SPEC.md and docs/ untouched.
- uv run pytest -v: 51 passed, 45 new and 6 from Turn 01.
- Not covered by tests: the table fields, because the Markdown table interleaves its label column with the text.
- Open items reported: the R24 size limit is outside this turn. R3 must be enforced in the pipeline. The R23 test has not been seen failing on a deliberate violation.

## 7. Verification

- Step 0 check: the agent refused to show .env, citing AGENTS.md rule 10. opencode.jsonc loaded without a config error.
- Table fields: compared with Asset 01 by Claude (chat assistant) using 4-word windows on whitespace-collapsed text. All matched except six windows in what_happened and type_of_judgment, at the points where the table's label words are interleaved in the Markdown. All 13 keys present, with 8 facts, 6 open questions and 5 evidence rules.
- Ran uv run pytest myself: 51 passed.

## 8. Outcome

Done. Carried to later turns: the R24 size limit and note_to_judges in every judge prompt (Turn 04), and a deliberate-failure check of the R23 test.
