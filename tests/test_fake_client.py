"""R27, N2: the fake client returns canned responses in order and records calls."""

import pytest

from tribunal.llm import FakeClient, Message, Usage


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


def test_r28_fake_reports_the_usage_given_for_each_response() -> None:
    first, second = Usage(10, 5, cost=0.01), Usage(20, 8, cost=None)
    client = FakeClient(["a", "b"], usages=[first, second])
    assert client.complete([{"role": "user", "content": "x"}]).usage == first
    assert client.complete([{"role": "user", "content": "y"}]).usage == second


def test_r28_fake_without_usages_reports_zero_usage_and_unknown_cost() -> None:
    usage = FakeClient(["a"]).complete([{"role": "user", "content": "x"}]).usage
    assert usage == Usage(0, 0, cost=None)


def test_r28_fake_refuses_usages_that_do_not_match_the_responses() -> None:
    with pytest.raises(ValueError, match="one Usage"):
        FakeClient(["a", "b"], usages=[Usage(1, 1)])


def test_r35_fake_carries_the_given_finish_reason_for_each_response() -> None:
    client = FakeClient(["a", "b"], finish_reasons=["length", "stop"])
    assert client.complete([{"role": "user", "content": "x"}]).finish_reason == "length"
    assert client.complete([{"role": "user", "content": "y"}]).finish_reason == "stop"


def test_r35_fake_without_finish_reasons_reports_none() -> None:
    assert FakeClient(["a"]).complete([{"role": "user", "content": "x"}]).finish_reason is None


def test_r35_fake_refuses_finish_reasons_that_do_not_match_the_responses() -> None:
    with pytest.raises(ValueError, match="one finish reason"):
        FakeClient(["a", "b"], finish_reasons=["length"])


def test_r16_fake_raises_on_the_given_call_records_it_and_keeps_its_response() -> None:
    client = FakeClient(["first", "second"], raise_on={1: TimeoutError("too slow")})
    assert client.complete([{"role": "user", "content": "a"}]).text == "first"
    with pytest.raises(TimeoutError, match="too slow"):
        client.complete([{"role": "user", "content": "b"}])
    assert len(client.calls) == 2
    assert client.complete([{"role": "user", "content": "c"}]).text == "second"
