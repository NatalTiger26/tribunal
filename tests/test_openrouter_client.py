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
