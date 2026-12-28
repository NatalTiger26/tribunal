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
    """The text a model returns, plus usage and why it stopped."""

    text: str
    usage: Usage
    finish_reason: str | None = None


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

    timeout (seconds) and max_tokens are passed to every call when set. The SDK
    never retries on its own (max_retries=0), so every billed call is one the
    pipeline made and recorded (R15, R28, R29). json_mode sends
    response_format={"type": "json_object"}, so the API returns JSON, which the
    validator needs and which keeps fenced output out of the replies (R12 to R14).
    reasoning_effort sends reasoning {"effort": <value>} through extra_body,
    because the SDK does not name that field (R35). finish_reason travels on
    CompletionResult, so the pipeline can tell a token-limited stop from a
    format problem (R35).
    """

    BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(
        self,
        model: str,
        temperature: float,
        timeout: float | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
        reasoning_effort: str | None = None,
    ) -> None:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENROUTER_API_KEY is not set. Set it in the environment "
                "(or Streamlit secrets) before creating an OpenRouterClient."
            )
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.json_mode = json_mode
        self.reasoning_effort = reasoning_effort
        self._client = OpenAI(base_url=self.BASE_URL, api_key=api_key, max_retries=0)

    def complete(self, messages: list[Message]) -> CompletionResult:
        options: dict[str, object] = {}
        if self.timeout is not None:
            options["timeout"] = self.timeout
        if self.max_tokens is not None:
            options["max_tokens"] = self.max_tokens
        if self.json_mode:
            options["response_format"] = {"type": "json_object"}
        if self.reasoning_effort is not None:
            options["extra_body"] = {"reasoning": {"effort": self.reasoning_effort}}
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            **options,
        )
        text = response.choices[0].message.content or ""
        finish_reason = getattr(response.choices[0], "finish_reason", None)
        return CompletionResult(
            text=text,
            usage=_usage_from_response(response),
            finish_reason=finish_reason,
        )


class FakeClient:
    """Test double: returns canned responses in order, records every call (R27).

    Raises a clear error when the canned responses run out, so a test that
    expects more calls than responses fails fast instead of silently reusing.

    usages gives one Usage per response, so a test can report cost. raise_on
    maps a 0-based call number to the exception that call raises. Such a call is
    recorded, and it does not use up a canned response or its usage.
    finish_reasons gives one finish reason per response, so a test can report
    why a call stopped, "length" included (R35).
    """

    def __init__(
        self,
        responses: list[str],
        usages: list[Usage] | None = None,
        raise_on: dict[int, BaseException] | None = None,
        finish_reasons: list[str | None] | None = None,
    ) -> None:
        if usages is not None and len(usages) != len(responses):
            raise ValueError("FakeClient needs one Usage for each canned response.")
        if finish_reasons is not None and len(finish_reasons) != len(responses):
            raise ValueError("FakeClient needs one finish reason for each canned response.")
        self._responses = list(responses)
        self._usages = list(usages) if usages is not None else None
        self._finish_reasons = list(finish_reasons) if finish_reasons is not None else None
        self._raise_on = dict(raise_on or {})
        self.calls: list[list[Message]] = []

    def complete(self, messages: list[Message]) -> CompletionResult:
        number = len(self.calls)
        if number in self._raise_on:
            self.calls.append(list(messages))
            raise self._raise_on[number]
        if not self._responses:
            raise RuntimeError("FakeClient has no more canned responses.")
        text = self._responses.pop(0)
        usage = self._usages.pop(0) if self._usages is not None else Usage(prompt_tokens=0, completion_tokens=0)
        finish_reason = self._finish_reasons.pop(0) if self._finish_reasons is not None else None
        self.calls.append(list(messages))
        return CompletionResult(text=text, usage=usage, finish_reason=finish_reason)
