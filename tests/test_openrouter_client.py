"""R26, N2: the real client fails clearly without a request when the key is missing."""

import pytest

from tribunal import llm
from tribunal.llm import OpenRouterClient


def test_missing_key_raises_clear_error_without_any_request(monkeypatch) -> None:
    # Deterministic: pass even if the developer has the key exported.
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    # If OpenRouterClient ever built an openai client first, this fires and
    # the test fails, proving no request can be made on this path.
    def fail_if_constructed(*args, **kwargs):
        raise AssertionError("openai client constructed despite missing key")

    monkeypatch.setattr(llm.OpenAI, "__init__", fail_if_constructed)

    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        OpenRouterClient(model="some/model", temperature=0.5)


class _Recorder:
    def __init__(self, finish_reason: str | None = None) -> None:
        self.finish_reason = finish_reason
        self.kwargs: dict = {}

    def __call__(self, **kwargs):
        from types import SimpleNamespace

        self.kwargs = kwargs
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="ok"),
                    finish_reason=self.finish_reason,
                )
            ],
            usage=None,
        )


def _client_with_recorder(
    monkeypatch, finish_reason: str | None = None, **options
) -> tuple[OpenRouterClient, _Recorder]:
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy-value-for-tests")
    client = OpenRouterClient(model="some/model", temperature=0.5, **options)
    recorder = _Recorder(finish_reason)
    monkeypatch.setattr(client._client.chat.completions, "create", recorder)
    return client, recorder


def test_call_limits_timeout_and_max_tokens_are_passed_to_the_api(monkeypatch) -> None:
    client, recorder = _client_with_recorder(monkeypatch, timeout=12.5, max_tokens=321)
    assert client.complete([{"role": "user", "content": "hi"}]).text == "ok"
    assert recorder.kwargs["timeout"] == 12.5
    assert recorder.kwargs["max_tokens"] == 321
    assert recorder.kwargs["model"] == "some/model"
    assert recorder.kwargs["temperature"] == 0.5


def test_call_limits_are_left_out_of_the_request_when_not_set(monkeypatch) -> None:
    client, recorder = _client_with_recorder(monkeypatch)
    result = client.complete([{"role": "user", "content": "hi"}])
    assert "timeout" not in recorder.kwargs
    assert "max_tokens" not in recorder.kwargs


def test_r15_r28_the_sdk_never_retries_on_its_own(monkeypatch) -> None:
    client, _ = _client_with_recorder(monkeypatch)
    assert client._client.max_retries == 0


# ---- R35: reasoning effort and finish_reason --------------------------------


def test_r35_reasoning_effort_is_sent_with_the_request_through_extra_body(monkeypatch) -> None:
    client, recorder = _client_with_recorder(monkeypatch, reasoning_effort="low")
    client.complete([{"role": "user", "content": "hi"}])
    assert recorder.kwargs["extra_body"] == {"reasoning": {"effort": "low"}}


def test_r35_reasoning_effort_is_left_out_when_not_set(monkeypatch) -> None:
    client, recorder = _client_with_recorder(monkeypatch)
    assert client.complete([{"role": "user", "content": "hi"}]).finish_reason is None
    assert "extra_body" not in recorder.kwargs


def test_r35_the_completion_result_carries_the_finish_reason(monkeypatch) -> None:
    client, recorder = _client_with_recorder(monkeypatch, finish_reason="length")
    result = client.complete([{"role": "user", "content": "hi"}])
    assert result.finish_reason == "length"
    assert recorder.kwargs["model"] == "some/model"
