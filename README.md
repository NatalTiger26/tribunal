# Tribunal

**Live app:** https://tribunal-trb-js-001.streamlit.app/

Agentic Software Engineering course project, Plaksha University, December 2026.

Tribunal puts a decision before a panel of LLM agents. Four advocates argue it. Three judges rule on it, each alone, each with reasons. The three verdicts are shown side by side and never combined. The default case is TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?

The specification is in [SPEC.md](SPEC.md). The default case and roles come from [docs/asset-pack.md](docs/asset-pack.md).

## Requirements

- Python 3.12
- uv
- git

Install uv on macOS or Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

See the uv documentation: https://docs.astral.sh/uv/

## Installation

Clone the repository, enter the folder and install dependencies:

```bash
git clone https://github.com/NatalTiger26/tribunal.git
cd tribunal
uv sync
```

## Using the app

The app runs two versions. Version 1 uses one model for all seven participants. Version 2 uses seven different models, one per participant. Choose the version with the radio button under **Live trial** before starting a trial.

Each version's stored reference run is shown by default in its own tab. A stored run is labeled with its date and is not a live result.

Live trials on the deployed app need no access code. Each trial costs the author about a cent. A daily cap applies. When it is reached, the app says live trials are paused and starts no trial.

The default charge sheet is preloaded. You can upload another charge sheet as a JSON file in the Charge sheet section. [case/trb-js-001.json](case/trb-js-001.json) is an example of the format. An invalid file lists each problem and starts no trial.

Streamlit Community Cloud puts an unused app to sleep. If the page shows a button to wake the app up, press it and wait about a minute.

A trial takes a few minutes. Each run shows its own cost.

## Models and cost

The models are from decision D1 in [SPEC.md](SPEC.md). Version 1 uses `nvidia/nemotron-3.5-lightning` for all seven participants.

Version 2 uses seven models:

- Advocates: `nvidia/nemotron-3.5-lightning`, `mistralai/mistral-small-3.2-24b-instruct`, `openai/gpt-oss-20b` and `tencent/hy4.1-flash`.
- Judges: `deepseek/deepseek-v4.1-flash-1214`, `qwen/qwen3.7-flash` and `google/gemma-4-31b-it`.

These are paid OpenRouter models on the author's own key. The key has a hard credit limit of $2. Free models were tried first and failed. The failures are recorded in [docs/turns/08-deploy.md](docs/turns/08-deploy.md).

A judge's verdict can differ between runs on the same model. One run per version therefore shows the difference between the versions without explaining it.

## Run locally

Copy the example secrets file, then fill in your OpenRouter API key and an access code:

```bash
mkdir -p .streamlit
cp secrets.example.toml .streamlit/secrets.toml
```

Open `.streamlit/secrets.toml` and replace the placeholder value for `OPENROUTER_API_KEY`. `ACCESS_CODE` is needed to start a live trial unless `LIVE_TRIALS_OPEN` is true. The example file leaves `LIVE_TRIALS_OPEN = false`. The file is git-ignored. Never commit a key or the access code.

Start the app from the repository root:

```bash
uv run streamlit run app.py
```

The tests do not need a key or secrets.

## Running the tests

Run the test suite from the repository root:

```bash
uv run pytest
```

All 349 tests pass. The tests use the fake client, make no network calls and need no API key.

## Checking the definition of done

Each line below is from section 2 of [SPEC.md](SPEC.md).

| DoD | Where it is implemented | How it is proved |
|---|---|---|
| DoD1: The user submits a charge sheet in the agreed format. | `tribunal/charge.py`, `app.py`, `case/trb-js-001.json` | [tests/test_charge.py](tests/test_charge.py), including validation and upload cases. `test_r3_invalid_default_charge_sheet_lists_problems_and_disables_start` in [tests/test_app.py](tests/test_app.py). Manual bad upload check in [docs/turns/08-deploy.md](docs/turns/08-deploy.md). |
| DoD2: 4 advocates and 3 judges run separately, and no judge sees another judge's ruling. | `tribunal/roles.py`, `tribunal/pipeline.py` | [tests/test_roles.py](tests/test_roles.py) and [tests/test_pipeline.py](tests/test_pipeline.py), including `test_r5_r8_every_recorded_call_has_one_system_and_one_user_message`, `test_r7_no_advocate_prompt_contains_another_advocates_marker`, `test_r9_no_judge_prompt_retries_included_contains_another_judges_marker` and `test_r11_every_advocate_call_comes_before_any_judge_call`. |
| DoD3: Each output follows the required format. | `tribunal/validate.py`, `prompts/advocate_format.md`, `prompts/judge_format.md` | [tests/test_validate.py](tests/test_validate.py), covering required fields, list lengths, fact IDs, the closing word limit and allowed verdicts. Prompt format tests in [tests/test_roles.py](tests/test_roles.py). |
| DoD4: The protocol shows the 3 verdicts side by side, never combined. | `tribunal/view.py`, `tribunal/protocol.py`, `app.py` | [tests/test_view.py](tests/test_view.py), including `test_r18_judges_are_in_order_a_b_c_and_advocates_are_grouped_by_side` and `test_r19_no_aggregate_wording_is_rendered_for_either_version`. [tests/test_protocol.py](tests/test_protocol.py). App smoke test in [tests/test_app.py](tests/test_app.py). Manual layout checks in [docs/turns/07-interface.md](docs/turns/07-interface.md) and [docs/turns/08-deploy.md](docs/turns/08-deploy.md). |
| DoD5: A failed run is shown as a failure, never as a verdict. | `tribunal/pipeline.py`, `tribunal/view.py`, `app.py` | [tests/test_pipeline.py](tests/test_pipeline.py), including `test_r15_r16_r17_a_judge_that_fails_twice_is_failed_while_the_other_judges_succeed` and `test_r15_r16_r17_an_advocate_that_fails_twice_stops_the_judges_and_fails_the_run`. [tests/test_view.py](tests/test_view.py), including `test_r17_a_failed_judge_has_no_verdict_field_and_its_raw_text_is_labeled_failed`. Partial run checks in [tests/test_app.py](tests/test_app.py) and [docs/turns/07-interface.md](docs/turns/07-interface.md). |
| DoD6: The app is deployed, and the repository is public with its audit trail. | `app.py`, `README.md`, [docs/AUDIT.md](docs/AUDIT.md), `docs/turns/`, `pyproject.toml`, `uv.lock` | [tests/test_deploy.py](tests/test_deploy.py), including `test_dod6_app_starts_with_no_secrets_shows_stored_runs_and_disables_live_trials`. Key scan in [tests/test_no_secrets.py](tests/test_no_secrets.py). Deployment and live checks in [docs/turns/08-deploy.md](docs/turns/08-deploy.md), with the audit trail in [docs/AUDIT.md](docs/AUDIT.md). |
| DoD7: Both versions run in the same app: one model for all 7 participants, and 7 different models, one per participant. | `tribunal/settings.py`, `tribunal/pipeline.py`, `tribunal/view.py`, `app.py` | [tests/test_settings.py](tests/test_settings.py), [tests/test_pipeline.py](tests/test_pipeline.py) and [tests/test_view.py](tests/test_view.py), including Version 1 and Version 2 mappings and a repeated Version 2 model refused before any call. Manual check of both versions in [docs/turns/08-deploy.md](docs/turns/08-deploy.md). |

## How it was built

The project was built by directing the coding agent OpenCode. There is one turn file per turn in [docs/turns/](docs/turns/). The log is [docs/AUDIT.md](docs/AUDIT.md). The context file is [AGENTS.md](AGENTS.md). The lessons are in [docs/LESSONS.md](docs/LESSONS.md).

## Project structure

```text
.
├── AGENTS.md
├── CLAUDE.md
├── README.md
├── SPEC.md
├── app.py
├── opencode.jsonc
├── pyproject.toml
├── secrets.example.toml
├── uv.lock
├── case/
│   ├── generic/
│   │   ├── advocates.json
│   │   └── judge_questions.json
│   └── trb-js-001.json
├── docs/
│   ├── asset-pack.md
│   ├── AUDIT.md
│   ├── LESSONS.md
│   └── turns/
├── prompts/
│   ├── advocate_format.md
│   ├── advocate_profile.md
│   ├── data_rule.md
│   ├── judge_format.md
│   ├── judge_questions.md
│   ├── note_rule.md
│   ├── retry_rule.md
│   ├── system_rules.md
│   └── judges/
├── runs/
│   ├── failed/
│   └── reference/
├── scripts/
│   ├── check_models.py
│   ├── live_run.py
│   └── pre-commit
├── tests/
└── tribunal/
    ├── __init__.py
    ├── charge.py
    ├── llm.py
    ├── pipeline.py
    ├── protocol.py
    ├── roles.py
    ├── settings.py
    ├── validate.py
    └── view.py
```

## Status

Final state, 29 December 2026. The app is deployed at https://tribunal-trb-js-001.streamlit.app/. Both versions run in the same app with a stored reference run for each version. The test suite has 349 tests, all passing with no network calls.
