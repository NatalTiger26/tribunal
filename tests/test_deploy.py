"""DoD6, SPEC sections 10 and 11: deployment shape and no-secrets startup. No network."""

import re
import tomllib
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tribunal import settings as settings_module
from tribunal.settings import SECRETS_KEYS

REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_pyproject() -> dict:
    with (REPO_ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)["project"]


def _all_text(at: AppTest) -> str:
    parts: list[str] = []
    for kind in (
        "title",
        "header",
        "subheader",
        "markdown",
        "caption",
        "error",
        "warning",
        "info",
        "success",
        "text",
        "code",
    ):
        try:
            elements = at.get(kind)
        except Exception:
            continue
        for element in elements:
            value = getattr(element, "value", None)
            if value is not None:
                parts.append(str(value))
    return "\n".join(parts)


def _start_button(at: AppTest):
    for button in at.button:
        if button.key == "start_live_trial":
            return button
    raise AssertionError("start button not found")


def _version_allows(specifier: str, version: tuple[int, int]) -> bool:
    """Evaluate simple Python version specifiers (for example >=3.12,<3.13) against a version."""
    for clause in specifier.split(","):
        clause = clause.strip()
        match = re.fullmatch(r"(>=|<=|==|!=|>|<)\s*(\d+)\.(\d+)", clause)
        if match is None:
            raise AssertionError(f"Unsupported requires-python clause: {clause!r}")
        operator, major, minor = match.groups()
        target = (int(major), int(minor))
        if operator == ">=" and not version >= target:
            return False
        if operator == "<=" and not version <= target:
            return False
        if operator == "==" and not version == target:
            return False
        if operator == "!=" and not version != target:
            return False
        if operator == ">" and not version > target:
            return False
        if operator == "<" and not version < target:
            return False
    return True


def test_dod6_pyproject_lists_streamlit_and_openai_as_dependencies() -> None:
    dependencies = _read_pyproject().get("dependencies", [])
    names = set()
    for requirement in dependencies:
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", requirement)
        if match is not None:
            names.add(match.group(1).lower().replace("_", "-"))
    assert "streamlit" in names
    assert "openai" in names


def test_dod6_pyproject_requires_python_allows_3_12() -> None:
    specifier = _read_pyproject().get("requires-python", "")
    assert isinstance(specifier, str) and specifier.strip()
    assert _version_allows(specifier, (3, 12))


def test_dod6_repository_root_has_uv_lock_and_no_other_dependency_file() -> None:
    assert (REPO_ROOT / "uv.lock").is_file()
    for name in ("Pipfile", "environment.yml", "requirements.txt"):
        assert not (REPO_ROOT / name).exists(), (
            f"{name} must not exist: Streamlit Community Cloud installs from uv.lock, "
            "and its documentation says to keep only one dependency file."
        )


@pytest.fixture
def no_secret_environment(monkeypatch: pytest.MonkeyPatch, tmp_path):
    for key in SECRETS_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(
        settings_module,
        "DEFAULT_SECRETS_PATH",
        tmp_path / "missing-secrets.toml",
    )
    calls: list[tuple[object, ...]] = []

    def forbidden_run_trial(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("run_trial must not be called without secrets")

    monkeypatch.setattr("tribunal.pipeline.run_trial", forbidden_run_trial)
    st.cache_resource.clear()
    yield calls
    st.cache_resource.clear()


def test_dod6_app_starts_with_no_secrets_shows_stored_runs_and_disables_live_trials(
    no_secret_environment,
) -> None:
    calls = no_secret_environment
    at = AppTest.from_file(str(REPO_ROOT / "app.py"), default_timeout=30)
    # A non-empty table with no setting names keeps the test off the machine's
    # local .streamlit/secrets.toml; load_settings ignores unknown names.
    at.secrets = {"NO_SECRET_TEST_MARKER": "unused"}
    at.run()

    assert not at.exception
    assert calls == []
    assert [tab.label for tab in at.tabs] == ["Version 1: one model", "Version 2: seven models"]
    text = _all_text(at)
    assert "Stored run from" in text
    assert "Not a live result." in text
    assert "Live trials are unavailable because no access code is configured." in text
    assert _start_button(at).disabled is True
