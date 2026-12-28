"""SPEC section 7, R19, R30, R32: Streamlit smoke and guard tests. No network, no live call."""

import json

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from pipeline_support import (
    ADVOCATES,
    REPO_ROOT,
    advocate_output,
    judge_output,
    make_settings,
    run,
)
from tribunal import settings as settings_module
from tribunal import view
from tribunal.llm import Usage
from tribunal.protocol import Protocol
from tribunal.settings import PARTICIPANT_IDS, SECRETS_KEYS


def completed_protocol(version: int = 1) -> Protocol:
    protocol, _ = run(version=version, settings=make_settings(), sleep=lambda _: None)
    assert protocol.status == "completed"
    return protocol


def partial_protocol(version: int = 1) -> Protocol:
    one_reason = judge_output("JDG-A", reasons=[{"reason": "Only one.", "facts": ["F1"]}])
    responses = [
        *[advocate_output(slot) for slot in ADVOCATES],
        one_reason,
        one_reason,
        judge_output("JDG-B"),
        one_reason,
        one_reason,
    ]
    protocol, _ = run(version=version, responses=responses, sleep=lambda _: None)
    assert protocol.status == "partial"
    return protocol


def write_protocol(folder, protocol: Protocol, name: str) -> None:
    (folder / name).write_text(protocol.to_json(), encoding="utf-8")


def all_text(at: AppTest) -> str:
    parts: list[str] = []
    for kind in ("title", "header", "subheader", "markdown", "caption", "error", "warning", "info", "success", "text", "code"):
        try:
            elements = at.get(kind)
        except Exception:
            continue
        for element in elements:
            value = getattr(element, "value", None)
            if value is not None:
                parts.append(str(value))
    return "\n".join(parts)


def start_button(at: AppTest):
    for button in at.button:
        if button.key == "start_live_trial":
            return button
    raise AssertionError("start button not found")


@pytest.fixture(autouse=True)
def isolated_app(monkeypatch: pytest.MonkeyPatch, tmp_path):
    for key in SECRETS_KEYS:
        monkeypatch.delenv(key, raising=False)
    reference = tmp_path / "reference"
    reference.mkdir()
    monkeypatch.setattr(settings_module, "DEFAULT_SECRETS_PATH", tmp_path / "missing-secrets.toml")
    monkeypatch.setattr(view, "REFERENCE_DIR", reference)
    calls: list[object] = []

    def forbidden_run_trial(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("run_trial must not be called in this test")

    monkeypatch.setattr("tribunal.pipeline.run_trial", forbidden_run_trial)
    st.cache_resource.clear()
    yield reference, calls
    st.cache_resource.clear()


def make_app(secrets: dict) -> AppTest:
    at = AppTest.from_file(str(REPO_ROOT / "app.py"), default_timeout=30)
    at.secrets = secrets
    return at


# ---- smoke test -------------------------------------------------------------


def test_spec7_app_smoke_shows_tabs_stored_run_three_judges_and_no_aggregate_text(isolated_app) -> None:
    reference, calls = isolated_app
    protocol = completed_protocol(1)
    protocol.run_id = "fixture-v1"
    protocol.timestamp_utc = "2026-12-28T17:28:00+00:00"
    write_protocol(reference, protocol, "2026-12-28-1728-trb-js-001-v1.json")

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    assert calls == []
    assert [tab.label for tab in at.tabs] == ["Version 1: one model", "Version 2: seven models"]
    text = all_text(at)
    assert "Stored run from 2026-12-28 17:28 UTC. Not a live result." in text
    assert "No trial has run yet." in text
    assert "Run status: completed" in text
    judge_headings = [line for line in text.splitlines() if line in ("#### Judge A", "#### Judge B", "#### Judge C")]
    assert judge_headings == ["#### Judge A", "#### Judge B", "#### Judge C"]
    assert len(at.get("download_button")) >= 2
    lowered = text.lower()
    for phrase in ("majority", "tally", "overall verdict"):
        assert phrase not in lowered


# ---- access code gate -------------------------------------------------------


def test_start_button_is_disabled_without_the_access_code(isolated_app) -> None:
    _reference, calls = isolated_app
    secrets = {"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"}
    at = make_app(secrets)
    at.run()
    assert not at.exception
    assert start_button(at).disabled is True
    assert "Enter the access code to enable the start button." in all_text(at)
    assert calls == []

    at.text_input(key="access_code_entry").set_value("wrong-code").run()
    assert start_button(at).disabled is True
    assert "The access code is not correct" in all_text(at)
    assert calls == []

    at.text_input(key="access_code_entry").set_value("right-code").run()
    assert start_button(at).disabled is False
    assert calls == []


def test_start_button_stays_disabled_for_a_non_ascii_access_code(isolated_app) -> None:
    _reference, calls = isolated_app
    secrets = {"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"}
    at = make_app(secrets)
    at.run()
    at.text_input(key="access_code_entry").set_value("wroñg").run()
    assert not at.exception
    assert start_button(at).disabled is True
    assert "The access code is not correct" in all_text(at)
    assert calls == []


# ---- costs ------------------------------------------------------------------


def test_spec7_costs_are_shown_per_attempt_and_as_each_runs_own_total(isolated_app) -> None:
    reference, calls = isolated_app
    version_1, _ = run(
        version=1, settings=make_settings(), usages=[Usage(100, 50, cost=0.01)] * 7, sleep=lambda _: None
    )
    version_1.run_id = "fixture-costs-v1"
    version_1.timestamp_utc = "2026-12-28T17:28:00+00:00"
    write_protocol(reference, version_1, "2026-12-28-1728-trb-js-001-v1.json")
    version_2, _ = run(
        version=2,
        settings=make_settings(max_run_cost_usd=1.0),
        usages=[Usage(200, 75, cost=0.02)] * 7,
        sleep=lambda _: None,
    )
    version_2.run_id = "fixture-costs-v2"
    version_2.timestamp_utc = "2026-12-28T18:28:00+00:00"
    write_protocol(reference, version_2, "2026-12-28-1828-trb-js-001-v2.json")

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    assert calls == []
    text = all_text(at)
    assert text.count("**Cost:** $0.010000") == 7
    assert "**Cost:** $0.020000" in text
    assert "**Tokens:** 100 prompt, 50 completion" in text
    assert "**Latency:**" in text and "seconds" in text
    assert "**Total cost:** $0.070000" in text
    assert "**Total cost:** $0.140000" in text
    assert "$0.210000" not in text
    assert "not reported" not in text


def test_spec7_unknown_cost_shows_not_reported_and_marks_the_total_incomplete(isolated_app) -> None:
    reference, _calls = isolated_app
    protocol, _ = run(version=1, settings=make_settings(), usages=[Usage(100, 50)] * 7, sleep=lambda _: None)
    protocol.run_id = "fixture-incomplete-cost"
    protocol.timestamp_utc = "2026-12-28T17:28:00+00:00"
    write_protocol(reference, protocol, "2026-12-28-1728-trb-js-001-v1.json")

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    text = all_text(at)
    assert "**Cost:** not reported" in text
    assert "**Tokens:** 100 prompt, 50 completion" in text
    assert "**Total cost:** $0.000000 (incomplete: at least one call reported no cost)" in text


# ---- R3, SPEC section 7 step 2 ----------------------------------------------


def test_r3_invalid_default_charge_sheet_lists_problems_and_disables_start(
    isolated_app, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    _reference, calls = isolated_app
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "trb-js-001.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(view, "REPO_ROOT", tmp_path)

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()
    at.text_input(key="access_code_entry").set_value("right-code").run()

    assert not at.exception
    assert start_button(at).disabled is True
    text = all_text(at)
    assert "The required field 'case_id' is missing." in text
    assert "The charge sheet is not valid. No trial can start." in text
    assert calls == []


# ---- live progress ----------------------------------------------------------


def test_live_progress_shows_not_started_until_an_event_distinguishes_waiting(
    isolated_app, monkeypatch: pytest.MonkeyPatch
) -> None:
    _reference, _calls = isolated_app
    started: list[int] = []

    def fake_run_trial(sheet, version, client_for, settings, on_event=None, sleep=None):
        started.append(version)
        if on_event is not None:
            on_event("ADV-D1", "waiting")
        st.stop()

    monkeypatch.setattr("tribunal.pipeline.run_trial", fake_run_trial)
    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()
    at.text_input(key="access_code_entry").set_value("right-code").run()
    assert start_button(at).disabled is False
    start_button(at).click().run()

    assert not at.exception
    assert started == [1]
    text = all_text(at)
    assert "State: **not started**" in text
    assert "State: **waiting**" in text
    assert text.count("State: **not started**") == 6
    assert text.count("State: **waiting**") == 1
    assert (
        "A trial usually takes a few minutes, and up to about 20 minutes when a provider is busy."
        in text
    )
    assert (
        "Keep this page open and do not change anything on it until the trial finishes. "
        "Changing an input stops the trial."
    ) in text


# ---- R32 --------------------------------------------------------------------


def test_version_2_with_a_repeated_model_shows_the_problem_and_starts_nothing(isolated_app) -> None:
    _reference, calls = isolated_app
    models = {pid: f"vendor/model-{n}" for n, pid in enumerate(PARTICIPANT_IDS, start=1)}
    models["JDG-C"] = models["JDG-A"]
    secrets = {"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"}
    for pid, model in models.items():
        secrets["MODEL_V2_" + pid.replace("-", "_")] = model
    at = make_app(secrets)
    at.run()
    at.radio(key="version_choice").set_value("Version 2: seven models")
    at.text_input(key="access_code_entry").set_value("right-code").run()

    assert not at.exception
    text = all_text(at)
    assert "Version 2 uses the model" in text
    assert "more than one participant" in text
    assert start_button(at).disabled is True
    assert calls == []
    assert "live_protocol" not in at.session_state


# ---- R30 --------------------------------------------------------------------


def test_r30_at_the_daily_cap_live_trials_pause_with_a_message(isolated_app) -> None:
    _reference, calls = isolated_app
    secrets = {"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo", "DAILY_LIVE_RUNS": 0}
    at = make_app(secrets)
    at.run()
    assert not at.exception
    text = all_text(at)
    assert "Live trials are paused" in text
    assert "daily cap" in text
    assert start_button(at).disabled is True
    assert calls == []


# ---- partial protocol display (R17 status line) -----------------------------


def test_partial_run_shows_status_at_the_top_and_each_failed_judge_with_reason(isolated_app) -> None:
    reference, _calls = isolated_app
    protocol = partial_protocol(1)
    protocol.run_id = "fixture-partial"
    protocol.timestamp_utc = "2026-12-28T18:00:00+00:00"
    write_protocol(reference, protocol, "2026-12-28-1800-trb-js-001-v1.json")

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    text = all_text(at)
    assert "Run status: partial" in text
    assert text.count("FAILED") >= 2
    failed_reason = protocol.participant("JDG-A").failure_reason
    assert failed_reason and failed_reason in text
    assert text.count("**Verdict:**") == 1


# ---- live result section above tabs ----------------------------------------


def test_a_finished_live_trial_appears_in_its_own_section_above_the_tabs(isolated_app) -> None:
    reference, _calls = isolated_app
    stored = completed_protocol(1)
    stored.run_id = "fixture-v1"
    stored.timestamp_utc = "2026-12-28T17:28:00+00:00"
    write_protocol(reference, stored, "2026-12-28-1728-trb-js-001-v1.json")
    live = partial_protocol(2)
    live.run_id = "fixture-live-v2"

    at = make_app({"ACCESS_CODE": "right-code", "MODEL_V1": "vendor/solo"})
    at.session_state["live_protocol"] = live
    at.run()

    assert not at.exception
    text = all_text(at)
    assert "Live result" in text
    assert "Live result: Version 2: seven models" in text
    assert "Run status: partial" in text
    assert "Stored run from 2026-12-28 17:28 UTC. Not a live result." in text
    markdown_values = [element.value for element in at.markdown]
    live_index = next(i for i, value in enumerate(markdown_values) if "Live result: Version 2" in value)
    stored_index = next(i for i, value in enumerate(markdown_values) if "Stored run from" in value)
    assert live_index < stored_index


# ---- D3: open live trials ----------------------------------------------------


def test_d3_open_mode_shows_the_notice_and_hides_the_access_code_box(isolated_app) -> None:
    _reference, calls = isolated_app
    at = make_app({"LIVE_TRIALS_OPEN": "true", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    text = all_text(at)
    assert (
        "Live trials are open. Each trial costs the author about a cent, "
        "so please run only what you need."
    ) in text
    assert all(input_box.label != "Access code" for input_box in at.text_input)
    assert start_button(at).disabled is False
    assert calls == []


def test_d3_open_mode_can_start_with_no_code_entered(isolated_app, monkeypatch: pytest.MonkeyPatch) -> None:
    _reference, _calls = isolated_app
    started: list[int] = []

    def fake_run_trial(sheet, version, client_for, settings, on_event=None, sleep=None):
        started.append(version)
        st.stop()

    monkeypatch.setattr("tribunal.pipeline.run_trial", fake_run_trial)
    at = make_app({"LIVE_TRIALS_OPEN": "true", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    assert start_button(at).disabled is False
    start_button(at).click().run()
    assert not at.exception
    assert started == [1]


def test_d3_open_mode_still_stops_at_the_daily_cap(isolated_app) -> None:
    _reference, calls = isolated_app
    at = make_app(
        {
            "LIVE_TRIALS_OPEN": "true",
            "MODEL_V1": "vendor/solo",
            "DAILY_LIVE_RUNS": 0,
        }
    )
    at.run()

    assert not at.exception
    text = all_text(at)
    assert "Live trials are paused" in text
    assert "daily cap" in text
    assert start_button(at).disabled is True
    assert calls == []


def test_d3_open_mode_still_blocks_a_bad_version_2_setup(isolated_app) -> None:
    _reference, calls = isolated_app
    models = {pid: f"vendor/model-{n}" for n, pid in enumerate(PARTICIPANT_IDS, start=1)}
    models["JDG-C"] = models["JDG-A"]
    secrets = {"LIVE_TRIALS_OPEN": "true", "MODEL_V1": "vendor/solo"}
    for pid, model in models.items():
        secrets["MODEL_V2_" + pid.replace("-", "_")] = model
    at = make_app(secrets)
    at.run()
    at.radio(key="version_choice").set_value("Version 2: seven models").run()

    assert not at.exception
    text = all_text(at)
    assert "Version 2 uses the model" in text
    assert "more than one participant" in text
    assert start_button(at).disabled is True
    assert calls == []


def test_r3_open_mode_still_blocks_an_invalid_charge_sheet(
    isolated_app, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    _reference, calls = isolated_app
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "trb-js-001.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(view, "REPO_ROOT", tmp_path)

    at = make_app({"LIVE_TRIALS_OPEN": "true", "MODEL_V1": "vendor/solo"})
    at.run()

    assert not at.exception
    assert start_button(at).disabled is True
    text = all_text(at)
    assert "The required field 'case_id' is missing." in text
    assert "The charge sheet is not valid. No trial can start." in text
    assert calls == []
