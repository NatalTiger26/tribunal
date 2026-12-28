"""Run one trial: four advocates, then three judges, one call at a time (R5 to R11, R15 to R17, R29).

Every call starts from fresh messages built by roles.py. A judge prompt holds
the four validated advocate arguments and nothing from any other judge, retries
included (R9). A failed participant is recorded as failed, with its raw text
unchanged and no parsed output (R16, R17). The version is read in only two
places: where the models are chosen and where the protocol records it (R33).
"""

import copy
import time
from collections.abc import Callable
from typing import Literal

from openai import RateLimitError

from tribunal.charge import ADVOCATE_SLOTS, JUDGE_IDS, validate_charge_sheet
from tribunal.llm import Client, Message, OpenRouterClient, Usage
from tribunal.protocol import (
    AttemptRecord,
    ParticipantRecord,
    Protocol,
    git_commit,
    new_run_id,
    prompt_file_hashes,
    utc_timestamp,
)
from tribunal.roles import (
    ADVOCATE_ORDER,
    RolesError,
    build_advocate_messages,
    build_judge_messages,
    build_retry_messages,
    resolve_roles,
)
from tribunal.settings import PARTICIPANT_IDS, Settings, role_of
from tribunal.validate import validate_advocate_output, validate_judge_output

Event = Literal["running", "waiting", "done", "failed"]
ClientFor = Callable[[str], Client]
OnEvent = Callable[[str, Event], None]
Sleep = Callable[[float], None]

MAX_VALIDATION_ATTEMPTS = 2
MAX_RATE_LIMIT_RETRIES = 2


class _Budget:
    """Cost and tokens spent so far, and whether the ceiling has been reached (R29)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.cost = 0.0
        self.tokens = 0
        self.cost_complete = True

    def add(self, usage: Usage | None) -> None:
        if usage is None:
            self.cost_complete = False
            return
        self.tokens += usage.prompt_tokens + usage.completion_tokens
        if usage.cost is None:
            self.cost_complete = False
        else:
            self.cost += usage.cost

    def stop_reason(self) -> str | None:
        limit = self._settings.max_run_cost_usd
        if self.cost >= limit:
            return f"The run reached its cost ceiling of ${limit:.2f} (spent ${self.cost:.4f}), so it was stopped."
        if not self.cost_complete and self.tokens >= self._settings.max_run_tokens:
            return (
                f"The cost of some calls is unknown, and the run reached its ceiling of "
                f"{self._settings.max_run_tokens:,} tokens (used {self.tokens:,}), so it was stopped."
            )
        return None


def make_client_for(settings: Settings, version: int) -> ClientFor:
    """A client_for for run_trial: one OpenRouterClient per participant (R21, R34).

    Each client is built from the same settings the protocol records - the model
    of that participant, its temperature, and the run's timeout and max_tokens -
    so the recorded model and temperature are the ones used. json_mode and
    reasoning_effort travel from settings too, so the two versions differ only
    in models (R33, R35).
    """

    models = settings.models_for(version)

    def client_for(participant_id: str) -> Client:
        return OpenRouterClient(
            model=models[participant_id],
            temperature=settings.temperature_for(participant_id),
            timeout=settings.timeout_seconds,
            max_tokens=settings.max_tokens,
            json_mode=settings.json_mode,
            reasoning_effort=settings.reasoning_effort,
        )

    return client_for


def _new_participant(participant_id: str, model: str) -> ParticipantRecord:
    return ParticipantRecord(
        participant_id=participant_id,
        role=role_of(participant_id),
        side=ADVOCATE_SLOTS.get(participant_id),
        name=None,
        model=model,
    )


def _describe(err: BaseException) -> str:
    detail = str(err).strip()
    return f"{type(err).__name__}: {detail}" if detail else type(err).__name__


def _is_rate_limit(err: BaseException) -> bool:
    """True for openai.RateLimitError or any error whose status code is 429 (R36)."""
    if isinstance(err, RateLimitError):
        return True
    if getattr(err, "status_code", None) == 429:
        return True
    response = getattr(err, "response", None)
    return getattr(response, "status_code", None) == 429


def _run_participant(
    record: ParticipantRecord,
    messages: list[Message],
    validator: Callable[[str, dict], tuple[dict | None, list[str]]],
    sheet: dict,
    client_for: ClientFor,
    budget: _Budget,
    on_event: OnEvent | None,
    waits: tuple[float, float],
    sleep: Sleep,
) -> str | None:
    """Run one participant to "done", "failed" or "not_run". Returns the budget stop reason, if any (R15, R16, R36)."""

    def emit(state: Event) -> None:
        if on_event is not None:
            on_event(record.participant_id, state)

    current = messages
    client: Client | None = None
    attempt_number = 1
    for validation_round in range(1, MAX_VALIDATION_ATTEMPTS + 1):
        problems: list[str] = []
        for rate_try in range(MAX_RATE_LIMIT_RETRIES + 1):
            stop = budget.stop_reason()
            if stop is not None:
                if not record.attempts:
                    record.status = "not_run"
                    record.failure_reason = f"Not run. {stop}"
                else:
                    record.status = "failed"
                    record.failure_reason = f"The retry was not made. {stop}"
                    emit("failed")
                return stop
            if client is None:
                emit("running")
                try:
                    client = client_for(record.participant_id)
                except Exception as err:
                    record.status = "failed"
                    record.failure_reason = f"No client could be created for this participant. {_describe(err)}"
                    emit("failed")
                    return None
            assert client is not None
            started = time.perf_counter()
            try:
                result = client.complete(current)
            except Exception as err:
                latency = time.perf_counter() - started
                record.attempts.append(
                    AttemptRecord(
                        attempt_number,
                        copy.deepcopy(current),
                        None,
                        [],
                        latency,
                        None,
                        valid=False,
                        error=_describe(err),
                    )
                )
                attempt_number += 1
                budget.add(None)
                if _is_rate_limit(err) and rate_try < MAX_RATE_LIMIT_RETRIES:
                    stop = budget.stop_reason()
                    if stop is not None:
                        record.status = "failed"
                        record.failure_reason = f"The retry was not made. {stop}"
                        emit("failed")
                        return stop
                    emit("waiting")
                    sleep(waits[rate_try])
                    continue
                record.status = "failed"
                if _is_rate_limit(err):
                    record.failure_reason = (
                        f"The model call failed after {MAX_RATE_LIMIT_RETRIES + 1} rate-limited tries. "
                        f"{_describe(err)}"
                    )
                else:
                    record.failure_reason = f"The model call failed. {_describe(err)}"
                emit("failed")
                return None
            latency = time.perf_counter() - started
            budget.add(result.usage)
            parsed, problems = validator(result.text, sheet)
            problems = list(problems)
            if not result.text.strip() and result.finish_reason == "length":
                problems.insert(
                    0,
                    'The model ran out of tokens before answering (finish_reason "length").',
                )
            record.attempts.append(
                AttemptRecord(
                    attempt_number,
                    copy.deepcopy(current),
                    result.text,
                    problems,
                    latency,
                    result.usage,
                    valid=not problems,
                    finish_reason=result.finish_reason,
                )
            )
            attempt_number += 1
            if not problems:
                record.status = "done"
                record.parsed_output = parsed
                emit("done")
                return None
            break
        if validation_round < MAX_VALIDATION_ATTEMPTS:
            current = build_retry_messages(messages, problems)
    record.status = "failed"
    record.failure_reason = "The output failed validation after the retry. " + " ".join(problems)
    emit("failed")
    return None


def _skip(record: ParticipantRecord, reason: str) -> None:
    record.status = "not_run"
    record.failure_reason = reason


def run_trial(
    sheet: dict,
    version: int,
    client_for: ClientFor,
    settings: Settings,
    on_event: OnEvent | None = None,
    sleep: Sleep = time.sleep,
) -> Protocol:
    """Run one whole trial and return its protocol. A refused or failed run is still a protocol."""
    problems = list(settings.check_version(version))
    try:
        models = settings.models_for(version)
    except ValueError:
        models = {}
    sheet_problems = validate_charge_sheet(sheet)
    roles = None
    if not sheet_problems:
        try:
            roles = resolve_roles(sheet)
        except RolesError as err:
            sheet_problems = [str(err)]
    problems += sheet_problems

    protocol = Protocol(
        run_id=new_run_id(),
        version=version,
        timestamp_utc=utc_timestamp(),
        git_commit=git_commit(),
        prompt_file_hashes=prompt_file_hashes(),
        temperatures={role: settings.temperatures[role] for role in ("advocate", "judge")},
        argument_order=list(ADVOCATE_ORDER),
        charge_sheet=copy.deepcopy(sheet) if isinstance(sheet, dict) else {},
        participants=[_new_participant(pid, models.get(pid, "")) for pid in PARTICIPANT_IDS],
    )
    if roles is not None:
        for slot in ADVOCATE_ORDER:
            protocol.participant(slot).name = roles.advocates[slot]["name"]
    if problems:
        protocol.failure_reason = "The trial was not started, and no model was called. " + " ".join(problems)
        return protocol

    budget = _Budget(settings)
    stopped: str | None = None

    def finish() -> Protocol:
        protocol.total_cost = budget.cost
        protocol.cost_complete = budget.cost_complete
        return protocol

    arguments: dict[str, dict] = {}
    for position, slot in enumerate(ADVOCATE_ORDER):
        record = protocol.participant(slot)
        stopped = _run_participant(
            record,
            build_advocate_messages(sheet, slot),
            validate_advocate_output,
            sheet,
            client_for,
            budget,
            on_event,
            settings.rate_limit_waits,
            sleep,
        )
        if record.status != "done":
            reason = stopped or record.failure_reason
            protocol.failure_reason = f"{slot} did not finish, so no judge ruled. {reason}"
            for later in PARTICIPANT_IDS[position + 1 :]:
                _skip(protocol.participant(later), f"Not run because {slot} did not finish.")
            return finish()
        assert record.parsed_output is not None
        arguments[slot] = record.parsed_output

    for position, judge_id in enumerate(JUDGE_IDS):
        record = protocol.participant(judge_id)
        stopped = _run_participant(
            record,
            build_judge_messages(sheet, judge_id, arguments),
            validate_judge_output,
            sheet,
            client_for,
            budget,
            on_event,
            settings.rate_limit_waits,
            sleep,
        )
        if stopped is not None:
            protocol.failure_reason = f"The run stopped before every judge ruled. {stopped}"
            for later in JUDGE_IDS[position + 1 :]:
                _skip(protocol.participant(later), f"Not run. {stopped}")
            return finish()

    failed = [j for j in JUDGE_IDS if protocol.participant(j).status == "failed"]
    if failed:
        protocol.status = "partial"
        protocol.failure_reason = "Judge(s) failed: " + ", ".join(failed) + ". Their reasons are on each judge's record."
    else:
        protocol.status = "completed"
    return finish()
