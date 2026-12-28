#!/usr/bin/env python3
"""Probe every configured model once, in JSON mode, and report cost (Turn 06, R26, D1).

Live calls, one per model. I (the course owner) run it:

    uv run python scripts/check_models.py

The builder never runs it. Replace any model that fails and run it again until
all pass (manual steps of Turn 06). Every probe sends the settings' reasoning
effort and allows 300 tokens, so a reasoning model has room to think and answer
(R35). An empty reply prints its finish_reason, so a token problem is told apart
from a format problem.
"""

import json
import os
import sys
import time
from collections import defaultdict

from tribunal.llm import CompletionResult, OpenRouterClient, Usage
from tribunal.settings import PARTICIPANT_IDS, load_settings

MAX_DISTINCT_MODELS = 10
PROBE_USER = 'Return exactly the JSON object {"ok": true} and nothing else.'


def distinct_models(settings) -> list[str]:
    """Every configured model, once each, in a stable order (D1). Empty strings are skipped."""
    models: list[str] = []
    candidates = [settings.version_1_model] + [settings.version_2_models.get(pid, "") for pid in PARTICIPANT_IDS]
    for model in candidates:
        if model and model not in models:
            models.append(model)
    return models


def users_of(settings) -> dict[str, list[str]]:
    """Which participants each model plays, for the report (V1 is marked as all seven)."""
    labels: dict[str, list[str]] = defaultdict(list)
    if settings.version_1_model:
        labels[settings.version_1_model].append("Version 1: all seven participants")
    for participant in PARTICIPANT_IDS:
        model = settings.version_2_models.get(participant, "")
        if model:
            labels[model].append(participant)
    return dict(labels)


def refusal_reason(settings) -> str | None:
    """Why check_models.py must stop before any call. None means it may run."""
    models = distinct_models(settings)
    if not models:
        return "No model is configured. Set MODEL_V1 and the MODEL_V2_* settings first."
    if len(models) > MAX_DISTINCT_MODELS:
        return (
            f"{len(models)} distinct models are configured, more than the allowed "
            f"{MAX_DISTINCT_MODELS}. Refusing to probe them with one call each."
        )
    if not os.environ.get("OPENROUTER_API_KEY", "").strip():
        return "OPENROUTER_API_KEY is not set. check_models.py needs it for every probe call."
    return None


def probe_text_ok(text: str) -> str | None:
    """An error message when the reply is not exactly {"ok": true}; None when it is."""
    try:
        data = json.loads(text.strip())
    except json.JSONDecodeError as err:
        return f"the reply is not JSON ({err})."
    if data != {"ok": True}:
        return f"the reply is {data!r}, not {{\"ok\": true}}."
    return None


def probe_issue(text: str, finish_reason: str | None) -> str | None:
    """An error message when the probe reply is unusable; None when it is ok (R35).

    An empty reply names its finish_reason, so a model that reasoned away its
    whole budget is told apart from a format problem.
    """
    if not text.strip():
        if finish_reason == "length":
            return 'the reply is empty and the model ran out of tokens (finish_reason "length").'
        return f"the reply is empty; its finish_reason was {finish_reason!r}."
    return probe_text_ok(text)


def main() -> int:
    settings = load_settings()
    reason = refusal_reason(settings)
    if reason is not None:
        print(f"check_models.py refuses to run: {reason}", file=sys.stderr)
        return 1

    total_cost = 0.0
    costs_known = True
    failures = 0
    for model in distinct_models(settings):
        started = time.perf_counter()
        try:
            client = OpenRouterClient(
                model=model,
                temperature=0.0,
                timeout=settings.timeout_seconds,
                max_tokens=300,
                json_mode=True,
                reasoning_effort=settings.reasoning_effort,
            )
            result = client.complete([{"role": "user", "content": PROBE_USER}])
            latency = time.perf_counter() - started
            issue = probe_issue(result.text, result.finish_reason)
            if issue is None:
                status = "ok"
            else:
                status = f"error: {issue}"
                failures += 1
            cost = result.usage.cost
            if cost is None:
                costs_known = False
                cost_text = "cost unknown"
            else:
                total_cost += cost
                cost_text = f"${cost:.6f}"
        except Exception as err:  # a probe failure must not stop the others
            latency = time.perf_counter() - started
            cost_text = "cost unknown"
            costs_known = False
            status = f"error: {type(err).__name__}: {err}"
            failures += 1
        print(f"{model}: {status}; latency {latency:.2f}s; cost {cost_text}")

    print()
    print("Participants per model:")
    for model, users in users_of(settings).items():
        print(f"  {model}: {', '.join(users)}")

    total = f"Total cost: ${total_cost:.6f}"
    if not costs_known:
        total += " (some calls reported no cost)"
    print(total)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
