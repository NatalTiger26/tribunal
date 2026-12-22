"""Model clients for the Tribunal.

Every model call goes through the :class:`Client` interface (R25). The real
client calls OpenRouter's OpenAI-compatible API (R26); the fake serves canned
responses for tests (R27). Only this module talks to the network.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol, TypedDict

from openai import OpenAI


class Message(TypedDict):
    """One chat message: a role and its content."""

    role: str
    content: str


@dataclass(frozen=True)
class Usage:
    """Token usage of one model call. Cost is None when unknown."""

    prompt_tokens: int
    completion_tokens: int
    cost: float | None = None


@dataclass(frozen=True)
class CompletionResult:
    """The text a model returns, plus usage."""

    text: str
    usage: Usage


class Client(Protocol):
    """One interface for every model call (R25)."""

    def complete(self, messages: list[Message]) -> CompletionResult:
        """Send messages; return the reply text and its usage."""
        ...


def _usage_from_response(response: object) -> Usage:
    """Parse usage out of an OpenAI-style response, cost if present."""
    usage = getattr(response, "usage", None)
    if usage is None:
        return Usage(prompt_tokens=0, completion_tokens=0)
    if isinstance(usage, dict):
        data = usage
    elif hasattr(usage, "model_dump"):
        data = usage.model_dump(exclude_none=True)
    else:
        data = usage.__dict__
    prompt_tokens = int(data.get("prompt_tokens") or 0)
    completion_tokens = int(data.get("completion_tokens") or 0)
    raw_cost = data.get("total_cost") or data.get("cost")
    cost = float(raw_cost) if raw_cost is not None else None
    return Usage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cost=cost,
    )


class OpenRouterClient:
    """Real client for OpenRouter's OpenAI-compatible API (R26).

    Reads the API key from the environment variable OPENROUTER_API_KEY and
    fails with a clear error before any request if it is missing.
    """

    BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(self, model: str, temperature: float) -> None:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY is not set. Set it in the environment "
                "(or Streamlit secrets) before creating an OpenRouterClient."
            )
        self.model = model
        self.temperature = temperature
        self._client = OpenAI(base_url=self.BASE_URL, api_key=api_key)

    def complete(self, messages: list[Message]) -> CompletionResult:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
        )
        text = response.choices[0].message.content or ""
        return CompletionResult(text=text, usage=_usage_from_response(response))


class FakeClient:
    """Test double: returns canned responses in order, records every call (R27).

    Raises a clear error when the canned responses run out, so a test that
    expects more calls than responses fails fast instead of silently reusing.
    """

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[list[Message]] = []

    def complete(self, messages: list[Message]) -> CompletionResult:
        if not self._responses:
            raise RuntimeError("FakeClient has no more canned responses.")
        text = self._responses.pop(0)
        self.calls.append(list(messages))
        return CompletionResult(
            text=text,
            usage=Usage(prompt_tokens=0, completion_tokens=0),
        )
