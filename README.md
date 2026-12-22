# Tribunal

Agentic Software Engineering course project, Plaksha University, December 2026.

A web app that puts a decision before a panel of LLM agents. Four advocates argue it. Three judges rule on it, each alone, each with reasons. The three verdicts are shown side by side and never combined. The default case is TRB-JS-001: was Jon Snow justified in killing Daenerys Targaryen?

Built by directing the coding agent OpenCode.

## How to install and run

You need Python 3.12 and uv (https://docs.astral.sh/uv/).

    git clone https://github.com/NatalTiger26/tribunal.git
    cd tribunal
    uv sync
    uv run pytest

The tests make no network calls and need no API key.

The web app is not built yet. Once it is, it starts with:

    uv run streamlit run app.py

Live model calls read an OpenRouter API key from the environment variable OPENROUTER_API_KEY. Set it in your shell with `export OPENROUTER_API_KEY=...`. Never commit it.

## Where things are

| What | Where |
|---|---|
| Specification | `SPEC.md` |
| Context file for the agent | `AGENTS.md` |
| Agent permissions | `opencode.jsonc` |
| Case material (source of truth) | `docs/asset-pack.md` |
| Audit trail | `docs/AUDIT.md` and `docs/turns/` |

## Status

Checkpoint, 22 December 2026. Specification, context file, and Turn 01: model client interface and tests. The app is not deployed yet.
