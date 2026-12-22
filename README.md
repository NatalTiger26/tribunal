# Tribunal

Agentic Software Engineering course project, Plaksha University, December 2026.

A web app that puts a decision before a panel of LLM agents. Four advocates argue it. Three judges rule on it, each alone, each with reasons. The three verdicts are shown side by side and never combined. The default case is TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?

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

## Configuration

Live model calls read the OpenRouter key from the environment variable `OPENROUTER_API_KEY`. Export it in your shell:

```bash
export OPENROUTER_API_KEY=your_openrouter_api_key
```

The tests do not need this key. Never commit the key. `.env` and `.streamlit/secrets.toml` are git-ignored.

## Running the tests

Run the test suite from the repository root:

```bash
uv run pytest
```

All 6 tests pass. The tests make no network calls and need no API key.

## Running the app

The Streamlit app is not built yet. The planned command is:

```bash
uv run streamlit run app.py
```

## Project structure

```text
.
├── AGENTS.md
├── README.md
├── SPEC.md
├── opencode.jsonc
├── pyproject.toml
├── uv.lock
├── .gitignore
├── docs/
│   ├── asset-pack.md
│   ├── AUDIT.md
│   └── turns/
├── tribunal/
│   ├── __init__.py
│   └── llm.py
└── tests/
    ├── test_fake_client.py
    ├── test_no_secrets.py
    └── test_openrouter_client.py
```

## How this project is built

This project is built by directing the coding agent OpenCode. `SPEC.md` is the specification. `AGENTS.md` is the agent context file. `opencode.jsonc` holds agent permissions. `docs/AUDIT.md` and `docs/turns/` record the audit trail.

## Status

22 December 2026. The specification, context file, audit trail and Turn 01 project scaffold are done. The model client interface, OpenRouter client, fake client and 6 tests exist. The Streamlit app is not built or deployed yet.
