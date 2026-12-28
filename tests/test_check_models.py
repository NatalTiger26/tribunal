"""R26, D1: check_models.py pure logic. The live probing is never run in tests."""

import pytest

from pipeline_support import make_settings
from script_support import load_script
from tribunal.llm import CompletionResult, Usage
from tribunal.settings import PARTICIPANT_IDS


@pytest.fixture
def check_models():
    return load_script("check_models")


def test_r26_every_configured_model_is_probed_once(check_models) -> None:
    settings = make_settings()
    models = check_models.distinct_models(settings)
    assert models[0] == "vendor/solo"
    assert len(models) == 1 + 7
    assert len(models) == len(set(models))


def test_r26_empty_models_are_skipped(check_models) -> None:
    settings = make_settings(version_1_model="")
    models = check_models.distinct_models(settings)
    assert "vendor/solo" not in models
    assert len(models) == 7


def test_r26_more_than_10_distinct_models_is_refused(check_models) -> None:
    # The Settings shape holds at most eight distinct models, so the guard is
    # exercised with a stub list of twelve.
    settings = make_settings()
    check_models.distinct_models = lambda s: [f"vendor/model-{n}" for n in range(1, 13)]
    reason = check_models.refusal_reason(settings)
    assert reason is not None
    assert "10" in reason


def test_r26_probe_reply_is_accepted_only_as_the_ok_json(check_models) -> None:
    assert check_models.probe_text_ok('{"ok": true}') is None
    assert check_models.probe_text_ok(' { "ok" : true } ') is None
    assert check_models.probe_text_ok('{"ok": false}') is not None
    assert check_models.probe_text_ok('{"ok": true, "extra": 1}') is not None
    assert check_models.probe_text_ok("not json at all") is not None


def test_r26_participants_per_model(check_models) -> None:
    settings = make_settings()
    users = check_models.users_of(settings)
    assert users["vendor/solo"] == ["Version 1: all seven participants"]
    for number, participant in enumerate(PARTICIPANT_IDS, start=1):
        assert users[f"vendor/model-{number}"] == [participant]


def test_r26_check_models_refuses_without_a_key(monkeypatch, check_models) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    reason = check_models.refusal_reason(make_settings())
    assert reason is not None
    assert "OPENROUTER_API_KEY" in reason


def test_r26_check_models_refuses_with_no_model_configured(monkeypatch, check_models) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    settings = make_settings(version_1_model="", version_2_models={})
    assert check_models.refusal_reason(settings) is not None


# ---- R35: reasoning effort on the probe -------------------------------------


def test_r35_probe_issue_names_running_out_of_tokens_for_an_empty_reply(check_models) -> None:
    ok = '{"ok": true}'
    assert check_models.probe_issue(ok, None) is None
    assert check_models.probe_issue("", "length") == (
        'the reply is empty and the model ran out of tokens (finish_reason "length").'
    )
    assert check_models.probe_issue("", "stop") == "the reply is empty; its finish_reason was 'stop'."
    assert check_models.probe_issue("not json at all", None) is not None


def test_r35_probe_calls_use_max_tokens_300_and_the_settings_reasoning_effort(
    check_models, monkeypatch, capsys
) -> None:
    created: list[dict] = []

    class RecordingClient:
        def __init__(self, **kwargs):
            created.append(kwargs)

        def complete(self, messages):
            return CompletionResult(text='{"ok": true}', usage=Usage(0, 0))

    monkeypatch.setattr(check_models, "OpenRouterClient", RecordingClient)
    monkeypatch.setattr(check_models, "load_settings", lambda: make_settings(reasoning_effort="medium"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    assert check_models.main() == 0
    assert len(created) == 8
    assert all(client["max_tokens"] == 300 for client in created)
    assert all(client["reasoning_effort"] == "medium" for client in created)


def test_r35_an_empty_probe_reply_prints_its_finish_reason(check_models, monkeypatch, capsys) -> None:
    class EmptyClient:
        def complete(self, messages):
            return CompletionResult(text="", usage=Usage(0, 0), finish_reason="length")

    monkeypatch.setattr(check_models, "OpenRouterClient", lambda **kwargs: EmptyClient())
    monkeypatch.setattr(check_models, "load_settings", lambda: make_settings())
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    assert check_models.main() == 1
    out = capsys.readouterr().out
    assert "ran out of tokens" in out
    assert "length" in out
