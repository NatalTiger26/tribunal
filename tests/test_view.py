"""R17 to R20, R30, R32 to R34: pure screen logic. FakeClient only, no network."""

import json
import re
from datetime import datetime, timezone

import pytest

from pipeline_support import (
    ADVOCATES,
    JUDGES,
    advocate_output,
    judge_output,
    load_sheet,
    make_settings,
    run,
)
from tribunal.llm import Usage
from tribunal.protocol import Protocol
from tribunal.settings import PARTICIPANT_IDS, Settings
from tribunal.view import (
    JUDGE_PANEL_NOTICE,
    NO_TRIAL_TEXT,
    build_view,
    current_utc_date,
    format_utc_datetime,
    live_result_label,
    live_trial_problems,
    load_newest_stored_run,
    parse_charge_sheet_text,
    record_live_run,
    runs_used_on,
    stored_run_label,
)


def completed(version: int = 1):
    protocol, recorder = run(version=version, settings=make_settings(), sleep=lambda _: None)
    assert protocol.status == "completed"
    return protocol, recorder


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
    protocol, _recorder = run(version=version, responses=responses, sleep=lambda _: None)
    assert protocol.status == "partial"
    assert protocol.participant("JDG-A").status == "failed"
    assert protocol.participant("JDG-B").status == "done"
    assert protocol.participant("JDG-C").status == "failed"
    return protocol


def all_panels(screen: dict) -> list[dict]:
    panels = list(screen["judges"])
    for group in screen["advocates"]:
        panels += list(group["panels"])
    return panels


def all_keys(value: object) -> list[str]:
    if isinstance(value, dict):
        keys = list(value)
        for item in value.values():
            keys += all_keys(item)
        return keys
    if isinstance(value, list):
        keys = []
        for item in value:
            keys += all_keys(item)
        return keys
    return []


# ---- R17 --------------------------------------------------------------------


def test_r17_a_failed_judge_has_no_verdict_field_and_its_raw_text_is_labeled_failed() -> None:
    protocol = partial_protocol()
    screen = build_view(protocol)
    failed = {panel["participant_id"]: panel for panel in screen["judges"] if panel["status"] == "failed"}
    assert set(failed) == {"JDG-A", "JDG-C"}
    raw_by_participant = {
        record.participant_id: [attempt.raw_text for attempt in record.attempts]
        for record in protocol.participants
    }
    for panel in failed.values():
        assert panel["status"] == "failed"
        assert panel["reason"]
        assert "verdict" not in panel
        assert "output" not in panel
        assert "principle" not in panel
        assert "reasons" not in panel
        assert panel["attempts"]
        for attempt in panel["attempts"]:
            assert attempt["failed"] is True
            assert attempt["raw_label"].startswith("Raw response (FAILED")
            assert attempt["raw_text"] in raw_by_participant[panel["participant_id"]]


def test_r17_a_failed_advocate_shows_failed_and_judges_have_no_verdict() -> None:
    protocol, _ = run(responses=["not json", "not json"], sleep=lambda _: None)
    assert protocol.participant("ADV-D1").status == "failed"
    screen = build_view(protocol)
    failed_advocate = screen["advocates"][0]["panels"][0]
    assert failed_advocate["participant_id"] == "ADV-D1"
    assert failed_advocate["status"] == "failed"
    assert failed_advocate["reason"]
    assert "verdict" not in failed_advocate
    assert "position" not in failed_advocate
    for panel in screen["judges"]:
        assert panel["status"] == "not_run"
        assert "verdict" not in panel
        assert panel.get("reason")


# ---- R18 --------------------------------------------------------------------


def test_r18_judges_are_in_order_a_b_c_and_advocates_are_grouped_by_side() -> None:
    protocol, _ = completed(1)
    protocol.participants = list(reversed(protocol.participants))
    screen = build_view(protocol)
    assert [panel["participant_id"] for panel in screen["judges"]] == ["JDG-A", "JDG-B", "JDG-C"]
    assert [panel["panel_title"] for panel in screen["judges"]] == ["Judge A", "Judge B", "Judge C"]
    assert [(group["side"], [p["participant_id"] for p in group["panels"]]) for group in screen["advocates"]] == [
        ("defence", ["ADV-D1", "ADV-D2"]),
        ("prosecution", ["ADV-P1", "ADV-P2"]),
    ]


# ---- R19, R34 ---------------------------------------------------------------


def test_r19_no_aggregate_field_or_wording_appears_in_the_screen_data() -> None:
    forbidden = re.compile(r"\b(tally|count|majority|score|average|summary|combined)\b", re.IGNORECASE)
    protocols = [completed(1)[0], completed(2)[0], partial_protocol()]
    for protocol in protocols:
        screen = build_view(protocol)
        for key in all_keys(screen):
            assert not forbidden.search(key), f"aggregate-looking key {key!r}"
        text = json.dumps(screen, ensure_ascii=False)
        assert "overall verdict" not in text.lower()
        assert "majority" not in text.lower()
        assert "tally" not in text.lower()


def test_r19_no_aggregate_wording_is_rendered_for_either_version() -> None:
    for version in (1, 2):
        screen = build_view(completed(version)[0])
        text = json.dumps(screen, ensure_ascii=False).lower()
        for phrase in ("majority", "tally", "overall verdict", "average verdict", "combined verdict"):
            assert phrase not in text


# ---- R20 --------------------------------------------------------------------


def test_r20_every_judge_panel_carries_the_three_books_notice_including_failed_judges() -> None:
    assert "three books" in JUDGE_PANEL_NOTICE
    assert "does not claim to be the thinker" in JUDGE_PANEL_NOTICE
    for protocol in (completed(1)[0], partial_protocol()):
        screen = build_view(protocol)
        assert len(screen["judges"]) == 3
        for panel in screen["judges"]:
            assert panel["notice"] == JUDGE_PANEL_NOTICE


# ---- partial status ---------------------------------------------------------


def test_partial_run_screen_shows_partial_status_and_each_failed_judge_with_reason() -> None:
    protocol = partial_protocol()
    screen = build_view(protocol)
    assert screen["status"] == "partial"
    failed = [panel for panel in screen["judges"] if panel["status"] == "failed"]
    assert [panel["participant_id"] for panel in failed] == ["JDG-A", "JDG-C"]
    for panel in failed:
        assert panel["reason"]
        assert "verdict" not in panel
    done = [panel for panel in screen["judges"] if panel["status"] == "done"]
    assert [panel["participant_id"] for panel in done] == ["JDG-B"]
    assert done[0]["verdict"]


# ---- R33, R34 ---------------------------------------------------------------


def test_r33_r34_both_versions_show_version_question_and_every_participants_model() -> None:
    sheet = load_sheet()
    settings = make_settings()
    for version in (1, 2):
        protocol, recorder = completed(version)
        screen = build_view(protocol)
        assert screen["version"] == version
        assert screen["version_label"] == (
            "Version 1: one model" if version == 1 else "Version 2: seven models"
        )
        assert screen["question"] == sheet["question"]
        panels = all_panels(screen)
        assert len(panels) == 7
        models = {panel["participant_id"]: panel["model"] for panel in panels}
        assert models == settings.models_for(version)
        assert set(models) == set(PARTICIPANT_IDS)
        for panel in panels:
            assert panel["status"] == "done"
            assert panel["attempts"]
            assert len(panel["attempts"][0]["prompts"]) == 2
            assert panel["attempts"][0]["raw_text"] is not None
        assert live_result_label(protocol) == f"Live result: {screen['version_label']}"
        assert len(recorder.calls) == 7


def test_r34_build_view_shows_only_the_one_version_in_its_protocol() -> None:
    screen_v1 = build_view(completed(1)[0])
    screen_v2 = build_view(completed(2)[0])
    assert screen_v1["version"] == 1
    assert screen_v2["version"] == 2
    assert "version 2" not in json.dumps(screen_v1).lower()
    assert "version 1" not in json.dumps(screen_v2).lower()


# ---- stored runs and labels -------------------------------------------------


def test_stored_run_label_shows_utc_date_and_time() -> None:
    protocol, _ = completed(1)
    protocol.timestamp_utc = "2026-12-28T17:28:00+00:00"
    assert stored_run_label(protocol) == "Stored run from 2026-12-28 17:28 UTC. Not a live result."
    assert format_utc_datetime("2026-12-28T18:28:00+01:00") == "2026-12-28 17:28 UTC"


def test_newest_stored_run_is_chosen_by_timestamp(tmp_path) -> None:
    older, _ = completed(1)
    older.run_id = "older"
    older.timestamp_utc = "2026-12-28T10:00:00+00:00"
    newer, _ = completed(1)
    newer.run_id = "newer"
    newer.timestamp_utc = "2026-12-28T17:28:00+00:00"
    (tmp_path / "z-2026-12-28-1000-v1.json").write_text(older.to_json(), encoding="utf-8")
    (tmp_path / "a-2026-12-28-1728-v1.json").write_text(newer.to_json(), encoding="utf-8")
    loaded = load_newest_stored_run(1, tmp_path)
    assert loaded is not None
    assert loaded.run_id == "newer"
    assert load_newest_stored_run(2, tmp_path) is None
    assert NO_TRIAL_TEXT == "No trial has run yet."


# ---- R30, R32, D3 screen rules ---------------------------------------------


def test_r32_version_2_with_a_repeated_model_lists_the_problem_and_blocks_start() -> None:
    models = {pid: f"vendor/model-{n}" for n, pid in enumerate(PARTICIPANT_IDS, start=1)}
    models["JDG-C"] = models["JDG-A"]
    settings = Settings(version_1_model="vendor/solo", version_2_models=models, access_code="right")
    problems = live_trial_problems(settings, 2, "right", 0, "2026-12-28")
    assert any("more than one participant" in p for p in problems)


def test_access_code_gate_blocks_without_the_right_code() -> None:
    settings = Settings(version_1_model="vendor/solo", access_code="right")
    assert any("Enter the access code" in p for p in live_trial_problems(settings, 1, "", 0, "2026-12-28"))
    assert any("not correct" in p for p in live_trial_problems(settings, 1, "wrong", 0, "2026-12-28"))
    assert live_trial_problems(settings, 1, "right", 0, "2026-12-28") == []
    unset = Settings(version_1_model="vendor/solo", access_code="")
    assert any("no access code" in p for p in live_trial_problems(unset, 1, "", 0, "2026-12-28"))


def test_access_code_gate_rejects_a_non_ascii_code_with_the_wrong_code_message() -> None:
    settings = Settings(version_1_model="vendor/solo", access_code="right")
    problems = live_trial_problems(settings, 1, "wroñg", 0, "2026-12-28")
    assert any("not correct" in p for p in problems)


def test_d3_open_live_trials_need_no_access_code_whatever_was_entered() -> None:
    settings = Settings(version_1_model="vendor/solo", access_code="right", live_trials_open=True)
    assert live_trial_problems(settings, 1, "", 0, "2026-12-29") == []
    assert live_trial_problems(settings, 1, "wrong", 0, "2026-12-29") == []
    assert live_trial_problems(settings, 1, "wroñg", 0, "2026-12-29") == []
    unset = Settings(version_1_model="vendor/solo", live_trials_open=True)
    assert live_trial_problems(unset, 1, "", 0, "2026-12-29") == []


def test_d3_open_live_trials_still_stop_at_the_daily_cap() -> None:
    settings = Settings(version_1_model="vendor/solo", live_trials_open=True, daily_live_runs=1)
    problems = live_trial_problems(settings, 1, "", 1, "2026-12-29")
    assert any("paused" in p and "daily cap" in p for p in problems)


def test_d3_open_live_trials_still_block_a_bad_version_2_setup() -> None:
    models = {pid: f"vendor/model-{n}" for n, pid in enumerate(PARTICIPANT_IDS, start=1)}
    models["JDG-C"] = models["JDG-A"]
    settings = Settings(version_1_model="vendor/solo", version_2_models=models, live_trials_open=True)
    problems = live_trial_problems(settings, 2, "", 0, "2026-12-29")
    assert any("more than one participant" in p for p in problems)


def test_spec7_build_view_carries_one_runs_cost_and_its_completeness() -> None:
    protocol, _ = run(usages=[Usage(100, 50, cost=0.01)] * 7, sleep=lambda _: None)
    screen = build_view(protocol)
    assert screen["total_cost"] == pytest.approx(0.07)
    assert screen["cost_complete"] is True

    incomplete, _ = run(usages=[Usage(100, 50)] * 7, sleep=lambda _: None)
    screen_incomplete = build_view(incomplete)
    assert screen_incomplete["total_cost"] == 0.0
    assert screen_incomplete["cost_complete"] is False


def test_r30_daily_cap_is_keyed_to_the_utc_date_and_pauses_live_trials() -> None:
    store: dict = {}
    assert current_utc_date(datetime(2026, 12, 28, 23, 59, tzinfo=timezone.utc)) == "2026-12-28"
    assert current_utc_date(datetime(2026, 12, 29, 0, 1, tzinfo=timezone.utc)) == "2026-12-29"
    assert runs_used_on(store, "2026-12-28") == 0
    assert record_live_run(store, "2026-12-28") == 1
    assert runs_used_on(store, "2026-12-28") == 1
    settings = Settings(version_1_model="vendor/solo", access_code="right", daily_live_runs=1)
    problems = live_trial_problems(settings, 1, "right", 1, "2026-12-28")
    assert any("paused" in p and "daily cap" in p for p in problems)
    assert runs_used_on(store, "2026-12-29") == 0
    assert live_trial_problems(settings, 1, "right", 0, "2026-12-29") == []
    assert record_live_run(store, "2026-12-29") == 1
    assert runs_used_on(store, "2026-12-29") == 1


def test_parse_charge_sheet_text_lists_every_problem_plainly() -> None:
    sheet, problems = parse_charge_sheet_text("{}")
    assert sheet is None
    assert any("case_id" in p for p in problems)
    assert any("what_happened" in p for p in problems)
    bad, bad_problems = parse_charge_sheet_text("not json")
    assert bad is None
    assert bad_problems and "not valid JSON" in bad_problems[0]
    sheet, problems = parse_charge_sheet_text(json.dumps(load_sheet()))
    assert problems == []
    assert sheet is not None
