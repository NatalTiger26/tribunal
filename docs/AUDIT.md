# Audit trail

Each OpenCode run is one turn of the spiral: intent, specification, context, plan, execution, verification, audit trail. Each turn has a file in `docs/turns/` and a row in the table below. I commit before every agent run, so each run's changes form their own diff.

## Steps for each turn

1. Copy `docs/turns/TEMPLATE.md` to `docs/turns/NN-short-name.md`. Fill in intent, requirements, context and the prompt.
2. Commit: `Turn NN prompt: <what I am asking for and why> (<req IDs>)`.
3. Run the prompt with OpenCode's plan agent. Read the plan against the spec and my context list. If the plan is wrong because context was missing, add the context and ask again. Do not patch the plan by hand.
4. Switch to the build agent and let it execute the approved plan.
5. Read the diff. Run the verification commands myself. Paste the agent's end-of-turn report and my results into the turn file.
6. Commit: `Turn NN result: <what changed> because <why> (<req IDs>)`.
7. Add a row below. Update "Current state" in `AGENTS.md` if anything changed.

## Turns

| Turn | File | Requirements | Prompt commit | Result commit | Verified by | Outcome |
|---|---|---|---|---|---|---|
| 00 | (manual setup) | none | none | 8573e3c to db7830c | reading, permission check: git commit blocked by opencode.jsonc | Spec, context file, asset pack, audit trail added |
| 01 | turns/01-scaffold.md | R25, R26, R27, N1, N2 | 4ee5ac7 | this commit | uv run pytest (6 passed), grep for key literals, diff read | Scaffold, model client interface, OpenRouter and fake clients |
| 01b | turns/01b-readme.md | SPEC 11, DoD6 | f41deb7 | this commit | uv run pytest (6 passed), headings checked, README read | README with install, configuration, test and run sections. Ran on the free model after credit ran out |
| 02 | turns/02-charge-sheet.md | R1 to R3, R23 | 9961c86 | this commit | uv run pytest (51 passed), table fields compared with Asset 01, agent defaults reviewed and accepted | Charge sheet JSON, loader and validator |
| 03 | turns/03-output-validator.md | R12 to R14 | c57ea39 | this commit | uv run pytest (78 passed), six deliberate mutations each failing tests, fixture word counts checked, validate.py read | Output validator with fixtures |
| 04 | turns/04-roles-prompts.md | R4, R5, R6, R8, R10, R23, R24 | 82dc635 | this commit | uv run pytest (151 passed), 18 deliberate breaks, ADV-D1 and JDG-A prompts read, Jon Snow profile compared, generic roles read | Role files, generic roles, prompt builder, pre-commit hook |
| 05 | turns/05-pipeline-protocol.md | R5 to R11, R15 to R17, R21, R22, R24, R28, R29, R31 to R34 | fc283b3 | this commit | uv run pytest (225 passed), five deliberate breaks, fresh-eyes review in Plan mode (4 findings, fixed in 05b) | Pipeline for both versions, retries, failure handling, budget, protocol |
| 05b | turns/05b-review-fixes.md | R1, R17, R21, R22, R24, R32, R34 | a13bcc1 | this commit | uv run pytest (240 passed), six deliberate breaks, reviewer's attacks rerun against the fix | Review findings from Turn 05 fixed |
| 06 | turns/06-live-run.md | R26, R28, R29, R31, R32 | c0362e3 | this commit | uv run pytest (265 passed), eight deliberate breaks, model probe on the course key | Settings loader, check_models and live_run scripts. Probe found empty replies from reasoning models |
| 06b | turns/06b-reasoning-and-live-runs.md | R25, R26, R33, R35 | a44ae17 | this commit | uv run pytest (283 passed), 13 deliberate breaks, key usage checked, two probes on free models | Reasoning effort on every call. Course key found spent, app moved to free models |
| 06c | turns/06c-rate-limits-and-live-runs.md | R16, R21, R29, R36, D1, D2, D3 | c7431d7 | this commit | uv run pytest (301 passed), nine deliberate breaks, live runs on free models, review of the Version 1 judgments | Rate-limit retries. Version 1 reference run. Version 2 run to follow |
| 07 | turns/07-interface.md | R17 to R22, R30, R32 to R34, D3 | dda701a | this commit | uv run pytest (332 passed), nine deliberate breaks, seven manual checks, two live trials, fresh-eyes review with three findings fixed | Streamlit interface for both versions. MAX_TOKENS 16000 |
| 08 | turns/08-deploy.md | DoD6, D1 | 5cf692a | 8eab31b, c688e70, this commit | uv run pytest (336 passed), four deliberate breaks, checks and one live trial on the deployed app | Deployed to Streamlit Community Cloud. Paid models (D1 revised). Complete reference runs for both versions |
| 09 | turns/09-final-docs.md | SPEC 11, DoD6, N4 | 647eb02 | this commit | uv run pytest (336 passed), one deliberate break, README paths and test names checked | Final README, trial time text, SPEC 1.0 |
| 10 | turns/10-open-live-trials.md | D3, R30, R26, SPEC 7 | 2307743 | this commit | uv run pytest (349 passed), eight deliberate breaks, leftover break found and restored after the free quota ran out | Live trials open on the deployed app. Cap, per-run ceiling and key limit stay |
