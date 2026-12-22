"""R27, N2: the fake client returns canned responses in order and records calls."""

import pytest

from tribunal.llm import FakeClient, Message


def test_fake_returns_canned_responses_in_order() -> None:
    client = FakeClient(["first reply", "second reply"])
    assert (
        client.complete([{"role": "user", "content": "a"}]).text
        == "first reply"
    )
    assert (
        client.complete([{"role": "user", "content": "b"}]).text
        == "second reply"
    )


def test_fake_records_every_message_list_in_order() -> None:
    client = FakeClient(["ok", "ok"])
    first: list[Message] = [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "hello"},
    ]
    second: list[Message] = [{"role": "user", "content": "again"}]
    client.complete(first)
    client.complete(second)
    assert client.calls == [first, second]


def test_fake_raises_when_canned_responses_exhausted() -> None:
    client = FakeClient(["only"])
    client.complete([{"role": "user", "content": "x"}])
    with pytest.raises(RuntimeError, match="no more canned responses"):
        client.complete([{"role": "user", "content": "y"}])
