"""R21, R22, R28, R34: the protocol record and its exports. FakeClient only, no network."""

import hashlib
import json
import subprocess
from datetime import datetime

import pytest

from pipeline_support import (
    ADVOCATES,
    JUDGES,
    REPO_ROOT,
    advocate_output,
    judge_output,
    make_settings,
    run,
)
from tribunal import protocol as protocol_module
from tribunal.llm import Usage
from tribunal.protocol import Protocol, ProtocolError
from tribunal.roles import list_prompt_files
from tribunal.settings import PARTICIPANT_IDS


@pytest.fixture(autouse=True)
def fixed_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_COMMIT", "abc1234")


def retry_responses() -> list[str]:
    """Valid advocates, then JDG-A fine, JDG-B failing twice, JDG-C fine after one retry."""
    one_reason = judge_output("JDG-B", reasons=[{"reason": "Only one.", "facts": ["F1"]}])
    return [
        *[advocate_output(slot) for slot in ADVOCATES],
        judge_output("JDG-A"),
        one_reason,
        one_reason,
        judge_output("JDG-C", verdict="MAYBE"),
        judge_output("JDG-C"),
    ]


def partial_run():
    usages = [Usage(100, 50, cost=0.001 * n) for n in range(1, 10)]
    return run(responses=retry_responses(), usages=usages)


# ---- R21, R28 --------------------------------------------------------------


def test_r21_the_protocol_holds_every_prompt_and_every_raw_response() -> None:
    responses = retry_responses()
    protocol, recorder = partial_run()
    for who in PARTICIPANT_IDS:
        attempts = protocol.participant(who).attempts
        calls = recorder.calls_of(who)
        assert [a.messages for a in attempts] == [c.messages for c in calls]
        assert [a.number for a in attempts] == list(range(1, len(calls) + 1))
    held = [a.raw_text for record in protocol.participants for a in record.attempts]
    assert sorted(held) == sorted(responses)
    assert len(held) == len(recorder.calls) == 9


def test_r21_every_attempt_records_its_checks_latency_and_usage() -> None:
    protocol, _ = partial_run()
    for record in protocol.participants:
        for attempt in record.attempts:
            assert attempt.latency_seconds >= 0
            assert attempt.usage is not None
            assert isinstance(attempt.problems, list)
    assert protocol.participant("JDG-C").attempts[0].problems
    assert protocol.participant("JDG-C").attempts[1].problems == []
    assert protocol.participant("JDG-A").attempts[0].problems == []


def test_r28_every_call_is_written_with_its_tokens_and_cost_and_the_total_is_their_sum() -> None:
    protocol, _ = partial_run()
    attempts = [a for record in protocol.participants for a in record.attempts]
    assert len(attempts) == 9
    assert sorted(a.usage.cost for a in attempts) == pytest.approx([0.001 * n for n in range(1, 10)])
    assert all((a.usage.prompt_tokens, a.usage.completion_tokens) == (100, 50) for a in attempts)
    assert protocol.total_cost == pytest.approx(sum(0.001 * n for n in range(1, 10)))
    assert protocol.cost_complete is True


def test_r21_run_id_timestamp_commit_hashes_and_temperatures_are_recorded() -> None:
    settings = make_settings(temperatures={"advocate": 0.9, "judge": 0.1})
    protocol, _ = run(settings=settings)
    other, _ = run(settings=settings)
    assert protocol.run_id and protocol.run_id != other.run_id
    stamp = datetime.fromisoformat(protocol.timestamp_utc)
    assert stamp.utcoffset().total_seconds() == 0
    assert protocol.git_commit == "abc1234"
    assert protocol.temperatures == {"advocate": 0.9, "judge": 0.1}
    expected = {
        path.relative_to(REPO_ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in list_prompt_files()
    }
    assert protocol.prompt_file_hashes == expected
    assert "prompts/retry_rule.md" in expected and "prompts/judges/JDG-C.md" in expected


def test_r21_git_commit_comes_from_the_environment_then_git_then_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    assert protocol_module.git_commit() == "abc1234"
    monkeypatch.delenv("GIT_COMMIT")

    class Done:
        stdout = "9f8e7d6\n"

    monkeypatch.setattr(protocol_module.subprocess, "run", lambda *a, **k: Done())
    assert protocol_module.git_commit() == "9f8e7d6"

    def broken(*args, **kwargs):
        raise subprocess.CalledProcessError(128, "git")

    monkeypatch.setattr(protocol_module.subprocess, "run", broken)
    assert protocol_module.git_commit() == "unknown"


# ---- R34 -------------------------------------------------------------------


@pytest.mark.parametrize("version", [1, 2])
def test_r34_the_protocol_records_the_version_and_each_participants_model(version: int) -> None:
    settings = make_settings()
    protocol, _ = run(version=version, settings=settings)
    assert protocol.version == version
    assert [r.participant_id for r in protocol.participants] == list(PARTICIPANT_IDS)
    assert {r.participant_id: r.model for r in protocol.participants} == settings.models_for(version)


def test_r34_a_refused_run_still_records_the_version_and_the_models_it_would_have_used() -> None:
    models = dict(make_settings().version_2_models)
    models["JDG-C"] = models["ADV-D1"]
    protocol, _ = run(version=2, settings=make_settings(version_2_models=models))
    assert protocol.version == 2 and protocol.status == "failed"
    assert protocol.participant("JDG-C").model == models["ADV-D1"]


# ---- R22: JSON -------------------------------------------------------------


def test_r22_to_json_and_from_json_round_trip_a_completed_run() -> None:
    protocol, _ = run()
    text = protocol.to_json()
    assert json.loads(text)["version"] == 1
    assert Protocol.from_json(text) == protocol


def test_r22_a_partial_run_round_trips_with_its_failed_judge_unchanged() -> None:
    protocol, _ = partial_run()
    loaded = Protocol.from_json(protocol.to_json())
    assert loaded == protocol
    failed = loaded.participant("JDG-B")
    assert failed.status == "failed" and failed.parsed_output is None
    assert [a.raw_text for a in failed.attempts] == [a.raw_text for a in protocol.participant("JDG-B").attempts]


def test_r22_a_failed_and_a_refused_run_round_trip() -> None:
    failed, _ = run(raise_on={1: TimeoutError("slow")}, responses=[advocate_output("ADV-D1")])
    models = dict(make_settings().version_2_models)
    models["JDG-C"] = models["ADV-D1"]
    refused, _ = run(version=2, settings=make_settings(version_2_models=models))
    for protocol in (failed, refused):
        assert Protocol.from_json(protocol.to_json()) == protocol


def test_r22_a_stored_run_with_a_parsed_output_on_a_failed_participant_is_refused() -> None:
    protocol, _ = partial_run()
    data = json.loads(protocol.to_json())
    judge = next(p for p in data["participants"] if p["participant_id"] == "JDG-B")
    judge["parsed_output"] = json.loads(judge_output("JDG-B"))
    with pytest.raises(ProtocolError, match="JDG-B"):
        Protocol.from_json(json.dumps(data))


def test_r17_r22_each_attempt_in_the_json_carries_an_explicit_valid_flag() -> None:
    protocol, _ = partial_run()
    data = json.loads(protocol.to_json())
    flags = [
        attempt["valid"]
        for participant in data["participants"]
        for attempt in participant["attempts"]
    ]
    assert flags and all(isinstance(flag, bool) for flag in flags)
    jdg_b = next(p for p in data["participants"] if p["participant_id"] == "JDG-B")
    assert [a["valid"] for a in jdg_b["attempts"]] == [False, False]
    jdg_c = next(p for p in data["participants"] if p["participant_id"] == "JDG-C")
    assert [a["valid"] for a in jdg_c["attempts"]] == [False, True]


def test_r22_from_json_refuses_a_done_participant_that_has_no_parsed_output() -> None:
    protocol, _ = run()
    data = json.loads(protocol.to_json())
    advocate = next(p for p in data["participants"] if p["participant_id"] == "ADV-D1")
    advocate["parsed_output"] = None
    with pytest.raises(ProtocolError, match="ADV-D1"):
        Protocol.from_json(json.dumps(data))


def test_r22_from_json_refuses_a_done_judge_whose_verdict_is_not_allowed() -> None:
    protocol, _ = run()
    data = json.loads(protocol.to_json())
    judge = next(p for p in data["participants"] if p["participant_id"] == "JDG-A")
    judge["parsed_output"]["verdict"] = "MAYBE"
    with pytest.raises(ProtocolError, match="JDG-A"):
        Protocol.from_json(json.dumps(data))


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.pop("participants"),
        lambda d: d.update(schema_version=99),
        lambda d: d.update(status="great"),
        lambda d: d["participants"][0].update(status="maybe"),
        lambda d: d["participants"][0]["attempts"][0].pop("messages"),
    ],
)
def test_r22_a_stored_run_that_is_incomplete_or_unknown_is_refused(mutate) -> None:
    protocol, _ = run()
    data = json.loads(protocol.to_json())
    mutate(data)
    with pytest.raises(ProtocolError):
        Protocol.from_json(json.dumps(data))


@pytest.mark.parametrize("text", ["not json", "[1, 2]", "{}"])
def test_r22_text_that_is_not_a_protocol_is_refused(text: str) -> None:
    with pytest.raises(ProtocolError):
        Protocol.from_json(text)


# ---- R22: Markdown ---------------------------------------------------------


def test_r22_to_markdown_names_every_participant_the_version_and_the_models() -> None:
    settings = make_settings()
    protocol, _ = run(version=2, settings=settings)
    markdown = protocol.to_markdown()
    for who in PARTICIPANT_IDS:
        assert who in markdown
    assert "Version: 2" in markdown
    assert all(model in markdown for model in settings.version_2_models.values())
    assert protocol.run_id in markdown and "abc1234" in markdown
    assert all(path in markdown for path in protocol.prompt_file_hashes)


def test_r22_to_markdown_holds_every_prompt_and_raw_response_unchanged() -> None:
    protocol, recorder = partial_run()
    markdown = protocol.to_markdown()
    for call in recorder.calls:
        for message in call.messages:
            assert message["content"] in markdown
    for record in protocol.participants:
        for attempt in record.attempts:
            assert attempt.raw_text in markdown


def test_r17_to_markdown_labels_failed_output_and_shows_no_parsed_output_for_a_failed_judge() -> None:
    protocol, _ = partial_run()
    markdown = protocol.to_markdown()
    section = markdown.split("### JDG-B")[1].split("### JDG-C")[0]
    assert "FAILED" in section
    assert "Parsed output:" not in section
    assert "FAILED validation, kept unchanged" in section
    assert "Parsed output:" in markdown.split("### JDG-A")[1].split("### JDG-B")[0]


def test_r18_to_markdown_lists_the_judges_in_the_order_a_b_c() -> None:
    markdown = partial_run()[0].to_markdown()
    positions = [markdown.index(f"### {judge}") for judge in JUDGES]
    assert positions == sorted(positions)


def test_r22_to_markdown_marks_a_run_that_stopped_as_failed_with_its_reason() -> None:
    protocol, _ = run(raise_on={0: TimeoutError("took too long")})
    markdown = protocol.to_markdown()
    assert "Run status: FAILED" in markdown
    assert "took too long" in markdown
    assert "Raw response: none" in markdown
