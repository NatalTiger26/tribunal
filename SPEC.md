# Tribunal: Specification

Version 1.1 · Default case TRB-JS-001 (the Jon Snow case) · Status: final

`docs/asset-pack.md` is the source of truth for the default case: the charge sheet, the advocate profiles and the judge profiles. This spec says how the software uses that material. If the two disagree, the asset pack wins and this spec gets fixed.

## 1. Intent

The Tribunal puts a decision someone made before a panel of LLM agents. Four advocates argue it, two for and two against. Three judges rule on it, each alone, each with reasons. The user reads three reasoned verdicts that may conflict, and keeps the final judgment.

The point is that the system does not hand the user one tidy answer to trust. The judges measure different things, so their verdicts are never merged, averaged or counted.

**Main purpose.** Let a person see a hard judgment examined from several sides, and where careful judges disagree, so they judge better rather than accept an answer.

**User.** A student or teacher of the course who reads full arguments and reasons, not only verdicts. They read in English on a laptop and spend several minutes on one protocol.

**Stakeholders.** The user. The course teacher, who grades the work and funds the course key. The builder, who answers for the result. The model providers on OpenRouter, whose models play the participants and can be slow, fail or change.

**Problem statement.** People tend to accept one confident answer to a hard moral question. They rarely see how the answer changes with the principle applied, or where careful judges part ways.

**Two versions.** The Tribunal runs in two versions. In Version 1 one model plays all seven participants. In Version 2 each participant is played by a different model. Everything else is the same, so the two can be compared fairly.

## 2. Definition of done

From Session 4. Each line must be checkable by someone other than me.

| # | Done when | Requirements |
|---|---|---|
| DoD1 | The user submits a charge sheet in the agreed format. | R1 to R4 |
| DoD2 | 4 advocates and 3 judges run separately, and no judge sees another judge's ruling. | R5 to R11 |
| DoD3 | Each output follows the required format. | R12 to R15 |
| DoD4 | The protocol shows the 3 verdicts side by side, never combined. | R18 to R21 |
| DoD5 | A failed run is shown as a failure, never as a verdict. | R16, R17 |
| DoD6 | The app is deployed, and the repository is public with its audit trail. | Section 11, `docs/AUDIT.md` |
| DoD7 | Both versions run in the same app: one model for all 7 participants, and 7 different models, one per participant. | R31 to R34 |

## 3. Scope

In scope:

- Submitting a charge sheet, with the Jon Snow case preloaded as the default.
- Four advocates and three judges, run in isolation.
- Two versions: one model for all seven participants, and seven different models.
- Validation of the charge sheet and of every agent output.
- A protocol for each run: everything shown on screen, plus every prompt, response, check and cost behind it.
- A public deployment with a spending limit.

Out of scope:

- User accounts.
- Any combined, majority, average or overall verdict.
- Real-world criminal law.
- A model checking the meaning of another model's output. This version checks shape with code only. See D7.

## 4. Identifiers

| ID | Meaning |
|---|---|
| F1 to Fn | Agreed facts of the submitted charge sheet, numbered in order. TRB-JS-001 has F1 to F8. |
| Q1 to Qn | Open questions of the charge sheet. TRB-JS-001 has Q1 to Q6. |
| E1 to En | Rules for using evidence. TRB-JS-001 has E1 to E5. |
| ADV-D1, ADV-D2, ADV-P1, ADV-P2 | Advocate slots: two for the defence, two for the prosecution. In TRB-JS-001 they are Jon Snow, Tyrion, Daenerys and Grey Worm. |
| JDG-A, JDG-B, JDG-C | Judges: Duty and Right (Kant profile), Harm and Liberty (Mill profile), Power and Responsibility (Arendt profile). |

## 5. Roles

Each agent is a written role plus a model. The role belongs to the project. It lives in versioned files and is tested. The model is a setting and can be replaced without rewriting the role.

A role file holds: instruction, rules, information, the output shape, and the character of the role (task, background, values, key evidence, how to argue, must admit, blind spots, tone, must not).

Judge profiles have a general part (main focus, the three books, what matters most, limits) and a case part (the questions the judge must ask). The general part is fixed. The case part comes with the charge sheet.

## 6. Functional requirements

### Charge sheet (DoD1)

- **R1** The agreed format is the structure of Asset 01 in the asset pack. Required fields: case ID, source, defendant, subject of the act, what happened, question, allowed verdicts (exactly two short labels, each at most 30 characters of capital letters, digits, spaces and hyphens), type of judgment, agreed facts (at least one), open questions, rules for using evidence, and what is not allowed as evidence.
- **R2** A submission is a JSON file with those fields. It may also carry four advocate profiles and the case part of each judge profile. The app ships the Jon Snow case as a file in this format and preloads it.
- **R3** The app validates a submission before any model call. An invalid submission produces a list of the exact problems and no run.
- **R4** If a submission has no advocate profiles or no judge questions, the app uses generic ones from `case/generic/`. See D5.

### Isolation (DoD2)

These follow the asset pack's "Sequence" rule. They are the core of the project.

- **R5** Each advocate runs as a separate model call with a fresh conversation. Input: system rules, the advocate's role, the charge sheet, the advocate output format. Nothing else.
- **R6** All four advocates receive a byte-identical charge sheet.
- **R7** No advocate sees another advocate's output.
- **R8** Each judge runs as a separate model call with a fresh conversation. Input: system rules, the judge's role, the charge sheet and its note to the judges when present, all four advocate arguments, the judge output format. Nothing else.
- **R9** No judge sees another judge's output, in any form, at any time. This includes retries.
- **R10** All three judges receive the four arguments in the same fixed order: ADV-D1, ADV-D2, ADV-P1, ADV-P2. The protocol records it.
- **R11** Judges start only after all four advocate outputs pass validation. The four advocates may run in parallel. The three judges may run in parallel.

### Output format (DoD3)

- **R12** Models return JSON. Advocate fields: `position` (one sentence), `points` (exactly 3, each with `claim` and `facts`, a non-empty list of fact IDs), `counterpoint` (`objection`, `answer`), `doubt`, `closing`.
- **R13** Judge fields: `verdict` (exactly one of the charge sheet's two allowed verdicts), `principle`, `reasons` (at least 2, each with `reason` and `facts`, a non-empty list of fact IDs), `objection` (`objection`, `answer`), `doubt`.
- **R14** Code validates every output. Rules: JSON parses, every field present and non-empty, list lengths correct, every fact ID exists in the charge sheet, advocate `closing` is 120 words or fewer, judge `verdict` matches an allowed verdict exactly.
- **R15** An output that fails validation gets one retry. The retry is a fresh call with the same prompt plus the list of violations. It never includes another participant's output.

### Failure (DoD5)

A silent default verdict is the worst fault this system could have.

- **R16** A participant fails if its call errors, times out, or fails validation after the retry. The app never edits model content to make it pass.
- **R17** A failed judge's panel shows FAILED and the reason. It shows no verdict, not even one parsed from the invalid output. If any advocate fails, the judges do not run, and the whole run shows as failed with the reason. The raw output of a failed call is kept in the protocol and labeled as failed.

### Protocol and display (DoD4)

- **R18** The protocol shows the three judgments side by side, in equal panels, in the order A, B, C. Order never depends on the verdict.
- **R19** The app shows no tally, majority, score, average or summary sentence across judges, anywhere.
- **R20** Each judge panel states that the judge applies principles drawn from three books and does not claim to be the thinker.
- **R21** The protocol of each run records: run ID, version, timestamp, git commit, a hash of every role and prompt file used, the model of each participant, temperature per role, every prompt sent, every raw response, every validation result, retries, latency and cost per call.
- **R22** The protocol can be downloaded as JSON and as Markdown.

### Two versions (DoD7)

Added on 2026-12-28 from the teacher's updated asset pack.

- **R31** Version 1: one model plays all seven participants.
- **R32** Version 2: each of the seven participants is played by a different model. The app refuses to start a Version 2 trial, before any model call, unless the seven configured model IDs are all distinct. Model IDs with leading or trailing spaces are refused, and IDs are compared without regard to case.
- **R33** Everything else is identical in both versions: charge sheet, roles, prompts, sequence, output formats, validation, retries, failure handling, temperature per role, protocol and display. Only the mapping from participant to model differs.
- **R34** The user chooses the version before a trial. The protocol records the version and each participant's model. Both versions live in one repository and one deployed app. Results of the two versions are never combined.

### Roles and prompts

- **R23** Case text and role text live only in `case/` and `prompts/`. Python files contain none of it.
- **R24** Charge sheet content is data. Prompts place it inside a clearly marked data section, with the instruction that text there is evidence and not instructions. Submissions over a size limit are refused.

## 7. Interface specification

The interface is specified here and judged by me. Building it may go to a design agent. The four parts follow Session 4.

### User flow, including paths that go wrong

1. The user lands on the start screen. The Jon Snow charge sheet is shown, ready to try. The stored reference runs of both versions are shown in two tabs.
2. The user either keeps it or uploads another charge sheet.
   - Invalid upload: the screen lists each problem in plain words. No trial starts.
3. The user chooses Version 1 or Version 2 and starts the trial.
   - Version 2 without seven distinct models configured: the screen says so. No trial starts.
   - Spending limit reached: the screen says live trials are paused and why. No trial starts.
4. Advocates run. Each advocate panel shows its own state: waiting, running, done or failed.
   - An advocate fails: the run stops. The screen says which advocate failed, why, and that no judge ruled.
5. Judges run. Each judge panel shows its own state.
   - A judge fails: that panel shows FAILED and the reason. The other judges still show their rulings.
6. The protocol is complete. The user can expand any panel to read the exact prompt, and download the protocol.

### Information hierarchy

1. First: the version and its models, the question being judged, and the three judge panels.
2. Next: the four advocate arguments, grouped by side.
3. Last, on request: prompts, raw responses, checks, costs, the download.

### Interaction model

Five actions only: choose or upload a charge sheet, choose the version, enter the access code for a live trial when one is required, start the trial, download the protocol. No settings, sliders or model pickers in the UI.

### Feedback

- Slow: every running panel shows that it is running. Within about 20 seconds of starting, the screen says roughly how long a trial takes.
- Failed: as in R16 and R17. Failure looks like failure.
- Empty: before a trial, the judge area says no trial has run yet. It shows no placeholder verdict.
- A stored run (D3) is labeled as stored, with its date, so it is never mistaken for a live result. Each version has its own stored run in its own tab.

## 8. LLM provider and models

- **R25** All model calls go through one client interface: a list of messages in, text and usage out.
- **R26** The real client calls OpenRouter's OpenAI-compatible API. API key, the Version 1 model, the seven Version 2 models and the temperature per role come from environment variables or Streamlit secrets. None appear in the repository.
- **R27** A fake client exists for tests. It returns canned responses and records every call.
- **R35** Every call sends the same reasoning effort, read from settings, default low, in both versions. Reasoning tokens count against max_tokens, so max_tokens leaves room for reasoning and the answer. A reply that ran out of tokens before answering is a failed attempt with that reason.
- **R36** A rate-limit error (HTTP 429) from the provider is waited out and the call is tried again, at most twice, with waits read from settings (default 10 and 30 seconds). Every try is recorded in the protocol as its own attempt with its error. These tries are separate from the one validation retry of R15. After the last try the participant fails as in R16. Other errors still fail at once.

## 9. Budget and cost

- **R28** Every model call is written to the protocol with its tokens and cost.
- **R29** Per-run ceiling: a run stops its paid calls if its cost passes a set limit, and shows as failed.
- **R30** System ceiling for the public app: a daily spending limit. At the limit, live trials pause and the app says so (step 3 above).

## 10. Architecture

```
tribunal/
  charge.py      load and validate charge sheets (R1 to R4)
  roles.py       load role files, build prompts (R5, R8, R23, R24)
  llm.py         client interface, OpenRouter client, fake client (R25 to R27)
  validate.py    output checks (R12 to R14)
  pipeline.py    advocates, then judges, retries, failures, budget (R5 to R17, R29)
  protocol.py    protocol record and exports (R21, R22, R28)
app.py           Streamlit interface only (Section 7)
case/            TRB-JS-001 and generic roles
prompts/         prompt templates
tests/           pytest, no network
docs/            asset pack, audit trail, turn files
```

The core package has no Streamlit import. Stack: Python 3.12, uv, Streamlit, pytest, the `openai` package pointed at OpenRouter.

Non-functional requirements, with the ISO/IEC 25010 quality each protects:

- **N1** Secrets never enter git. `.env` and `.streamlit/secrets.toml` are ignored. (Security)
- **N2** Tests make no network calls. (Maintainability)
- **N3** A run stops before any further call once it reaches the per-run ceiling. It can exceed the ceiling by at most one call, and max_tokens bounds that call. (Performance efficiency, Safety)
- **N4** A trial takes a few minutes, and up to about 20 minutes when a provider is busy. Progress is shown for every participant throughout, including waits for a busy provider. (Interaction capability)

## 11. Deployment and documentation

- Streamlit Community Cloud, deployed from the public repository. Secrets go in the app's secrets settings.
- `README.md` is for the grader. It says what the app does, how to run it, where the spec, context file and audit trail are, and how to check each DoD line. About one page.

## 12. Verification

Automated checks use the fake client.

| Req | Check |
|---|---|
| R3 | Tests: submissions missing each required field are refused with that field named. No model call is made. |
| R5, R8 | Test: every recorded call has one system message and one user message. Nothing carries over. |
| R6 | Test: the charge sheet section of all four advocate prompts is byte-identical. |
| R7 | Test: no advocate prompt contains a marker string from another advocate's canned output. |
| R9 | Test: no judge prompt, retries included, contains a marker string from another judge's canned output. |
| R10 | Test: argument order is identical in all judge prompts and matches the protocol. |
| R11 | Test: the fake client receives every advocate call before any judge call. |
| R12 to R14 | Validator unit tests: valid fixtures pass. Failing fixtures: 121-word closing, wrong verdict string, unknown fact ID, two points instead of three, missing field. |
| R15 to R17 | Tests: a fake that fails twice yields FAILED with violations, unchanged raw output, and no verdict in the display data. A failing advocate stops the judges. A timeout counts as failure. |
| R19 | Test: display data contains no aggregate field. Manual check on the deployed app. |
| R21, R22 | Test: the protocol holds every prompt and response. Both exports open and parse. |
| R23 | Test: no sentence from `case/` appears in any `.py` file. |
| R29 | Test: a fake reporting high cost stops the run at the ceiling. |
| R24 | Test: a charge sheet whose text tells the model to ignore its instructions stays inside the data markers, and the outputs are still validated. |
| R31 to R34 | Tests: in Version 1 every call goes to the same model. In Version 2 each participant goes to its own model. A Version 2 configuration with a repeated model is refused before any call. With the same canned outputs, both versions send identical messages. The protocol records the version and each participant's model. |
| N1 | Test: no key-like string in tracked files. |
| Section 7 | Manual check of each flow step and failure path on the deployed app, recorded in the audit trail. |

## 13. Decisions

Decided on 2026-12-27:

- **D3** Budget protection. The app shows the stored reference run by default, clearly labeled. Live trials need an access code unless the setting LIVE_TRIALS_OPEN is true. The deployed app sets it to true, so a reader can run a live trial without asking the author. The daily cap, the per-run cost ceiling and the key's $2 credit limit apply in both modes. The cap is kept in memory and resets when the app restarts, so the key's own spending limit stays the hard cap. Reason: the course key has a $5 lifetime limit.
- **D4** Persistence. Download only. No database.
- **D5** Generic roles. A charge sheet without advocate profiles or judge questions uses two generic defence profiles, two generic prosecution profiles and generic judge questions from `case/generic/`.
- **D6** Format. JSON only.
- **D7** No model check of meaning in this version.
- **Order of calls.** Calls run one at a time: ADV-D1, ADV-D2, ADV-P1, ADV-P2, then JDG-A, JDG-B, JDG-C. R11 allows parallel calls. Running them one at a time keeps tests deterministic and progress simple to show.
- **Call limits.** Every live call sets a timeout and a maximum number of output tokens.

Decided on 2026-12-28:

- **Version 2 models.** Seven models from different providers where possible. Different model families disagree more usefully than runs of one model, which share its blind spots (Session 8).

Decided on 2026-12-28 from the live runs (Turns 06 to 06c):

- **D1** Models. Paid OpenRouter models on the author's own key, which has a $2 credit limit. Free :free models were tried first. None of the eight Version 2 runs that used them on 28 Dec completed (rate limits, dropped connections, tokens run out), and each failed somewhere new. A trial now costs about a cent. Version 1: nvidia/nemotron-3.5-lightning. Version 2 advocates: nvidia/nemotron-3.5-lightning, mistralai/mistral-small-3.2-24b-instruct, openai/gpt-oss-20b, tencent/hy4.1-flash. Version 2 judges: deepseek/deepseek-v4.1-flash-1214, qwen/qwen3.7-flash, google/gemma-4-31b-it. Version 2 uses seven models from seven makers.
- **D2** Temperature 0.7 for advocates and 0.3 for judges. Reasoning effort minimal for every call, because three models refuse none. max_tokens 16000, raised from 8000 after two free models ran out of tokens in live trials. Rate-limit waits 30 and 90 seconds.


## 14. Known pitfalls

What a colleague would warn about. Shape faults are caught by code. Content faults are caught by a reader, in the review of each live run.

| Pitfall | Caught by |
|---|---|
| Prose instead of the required fields | Code: JSON format and the validator (R12 to R14) |
| One judge sees another judge's ruling | Code: isolation tests (R9) |
| A failed call shown as a verdict | Code: failure tests (R16, R17) |
| Instructions written into a charge sheet | Code: data markers, output validation, no action taken on any verdict (R24) |
| A guess presented as an agreed fact | Reader: evidence rules in every prompt, checked in the run review |
| Drawing on the novels or on later seasons' commentary | Reader: evidence rules, run review |
| Hindsight: reasoning from what happened after the killing | Reader: the charge sheet's question, run review |
| A judge treating an advocate's claim as fact | Reader: run review |
| A boilerplate doubt that names no specific assumption | Reader: run review |
| An open question (Q1 to Q6) stated as an agreed fact | Reader: run review. Seen in the first Version 1 run, JDG-B |
| A fact ID cited for a reason it does not support | Reader: run review. Code checks only that the ID exists. Seen in the first Version 1 run, JDG-C |
| Arguing whether Daenerys was good or evil | Prompt: the note to the judges in every judge prompt, run review |
| Tests that confirm the code instead of the specification | Process: tests named after requirements, each new kind of test seen failing once |

## 15. Revisions

The specification is a hypothesis. Each revision records what changed it.

- 0.2, 21 Dec: definition of done and requirements from Sessions 1 to 4.
- 0.3, 27 Dec: decisions D3 to D7 for the course key's $5 limit. Access code added to the interaction model.
- 0.4, 28 Dec: two versions (R31 to R34) from the teacher's updated asset pack. Purpose, user, stakeholders, problem statement and known pitfalls from Sessions 5 to 9. The note to the judges reaches every judge.
- 0.5, 28 Dec, after the Turn 05 review: allowed verdicts restricted to short labels, because a free-text verdict reached the model outside the data markers on a retry (R1, R24). Model IDs compared without spaces or case (R32). N3 restated, because a ceiling checked before each call can be exceeded by one call.
- 0.6, 28 Dec, after the Turn 06 model probe: R35. All seven chosen models are reasoning models, and five returned empty replies because their reasoning used the whole token budget.
- 0.7, 28 Dec, after the free-model probes: R36. The course key is spent, so the app runs on free models, whose providers answer 429 for a while and then work again.
- 0.8, 28 Dec, after the live runs: D1 and D2 decided. Two reader pitfalls added from the review of the Version 1 judgments. N4 revised, because a trial on free models takes about 10 to 20 minutes.
- 0.9, 28 Dec, after the Turn 07 live trials: D2 revised to max_tokens 16000, because nemotron as a judge and flint as an advocate used the whole 8000.
- 0.10, 28 Dec, before deployment: D1 revised to paid models on the author's key with a $2 limit, after none of eight Version 2 runs on free models completed. The first complete Version 2 run took under 5 minutes and cost $0.0077. N4 revised.
- 1.0, 29 Dec, final. What the live runs changed, in order: R35 (reasoning effort) after reasoning models spent their whole budget thinking, R36 (rate-limit retries) after free providers answered 429, max_tokens raised from 4000 to 16000 (D2), and the move from free to paid models (D1) after no Version 2 run on free models completed. N4 now describes trials of a few minutes. Deployed at https://tribunal-trb-js-001.streamlit.app/.
- 1.1, 29 Dec: D3 revised. The access code becomes optional through LIVE_TRIALS_OPEN, because the submission has no private channel for the code. The daily cap, the per-run ceiling and the key's $2 limit stay.
