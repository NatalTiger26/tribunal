"""The protocol of one run: the record of R21 and its exports (R22, R28, R34).

The protocol holds no tally, count or combined verdict across judges (R19). A
participant that did not finish "done" has no parsed output, so no verdict can
be read from it (R17). Its raw text is kept, and is labeled as failed.
"""

import hashlib
import json
import os
import subprocess
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from tribunal.llm import Usage
from tribunal.roles import REPO_ROOT, list_prompt_files

SCHEMA_VERSION = 1
PARTICIPANT_STATUSES = ("done", "failed", "not_run")
RUN_STATUSES = ("completed", "partial", "failed")


class ProtocolError(ValueError):
    """A stored protocol could not be read or is not trustworthy. The message is for the user."""


@dataclass
class AttemptRecord:
    """One call of one participant: what was sent, what came back, what the checks said."""

    number: int
    messages: list[dict]
    raw_text: str | None
    problems: list[str]
    latency_seconds: float
    usage: Usage | None
    valid: bool
    error: str | None = None
    finish_reason: str | None = None


@dataclass
class ParticipantRecord:
    participant_id: str
    role: str
    side: str | None
    name: str | None
    model: str
    status: str = "not_run"
    failure_reason: str | None = None
    parsed_output: dict | None = None
    attempts: list[AttemptRecord] = field(default_factory=list)


@dataclass
class Protocol:
    run_id: str
    version: int
    timestamp_utc: str
    git_commit: str
    prompt_file_hashes: dict[str, str]
    temperatures: dict[str, float]
    argument_order: list[str]
    charge_sheet: dict
    participants: list[ParticipantRecord]
    status: str = "failed"
    failure_reason: str | None = None
    total_cost: float = 0.0
    cost_complete: bool = True
    schema_version: int = SCHEMA_VERSION

    def participant(self, participant_id: str) -> ParticipantRecord:
        for record in self.participants:
            if record.participant_id == participant_id:
                return record
        raise KeyError(participant_id)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "Protocol":
        """Load a stored run (R22). Anything unreadable or inconsistent raises ProtocolError."""
        try:
            data = json.loads(text)
        except (json.JSONDecodeError, TypeError) as err:
            raise ProtocolError(f"The stored run is not valid JSON: {err}.") from None
        if not isinstance(data, dict):
            raise ProtocolError("The stored run must be a JSON object.")
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ProtocolError(f"The stored run has schema version {data.get('schema_version')!r}, not {SCHEMA_VERSION}.")
        try:
            protocol = cls(
                run_id=data["run_id"],
                version=data["version"],
                timestamp_utc=data["timestamp_utc"],
                git_commit=data["git_commit"],
                prompt_file_hashes=dict(data["prompt_file_hashes"]),
                temperatures=dict(data["temperatures"]),
                argument_order=list(data["argument_order"]),
                charge_sheet=dict(data["charge_sheet"]),
                participants=[_participant_from_dict(p) for p in data["participants"]],
                status=data["status"],
                failure_reason=data["failure_reason"],
                total_cost=data["total_cost"],
                cost_complete=data["cost_complete"],
            )
        except (KeyError, TypeError, ValueError, AttributeError) as err:
            raise ProtocolError(f"The stored run is incomplete or malformed: {type(err).__name__} {err}.") from None
        protocol._check()
        return protocol

    def _check(self) -> None:
        if self.status not in RUN_STATUSES:
            raise ProtocolError(f"The stored run has the unknown status {self.status!r}.")
        for record in self.participants:
            if record.status not in PARTICIPANT_STATUSES:
                raise ProtocolError(f"{record.participant_id} has the unknown status {record.status!r}.")
            if record.status != "done" and record.parsed_output is not None:
                raise ProtocolError(
                    f"{record.participant_id} did not finish, but the stored run holds a parsed output for it."
                )
            if record.status == "done" and record.parsed_output is None:
                raise ProtocolError(
                    f"{record.participant_id} is recorded as done, but the stored run holds no parsed output for it."
                )
        allowed = self.charge_sheet.get("allowed_verdicts")
        if isinstance(allowed, list):
            for record in self.participants:
                if record.role == "judge" and record.status == "done":
                    verdict = (record.parsed_output or {}).get("verdict")
                    if verdict not in allowed:
                        raise ProtocolError(
                            f"{record.participant_id} is recorded as done with the verdict {verdict!r}, "
                            "which is not one of the charge sheet's allowed verdicts."
                        )

    def to_markdown(self) -> str:
        return _markdown(self)


def _participant_from_dict(data: dict) -> ParticipantRecord:
    attempts = []
    for raw in data["attempts"]:
        usage = raw["usage"]
        attempts.append(
            AttemptRecord(
                number=raw["number"],
                messages=[dict(m) for m in raw["messages"]],
                raw_text=raw["raw_text"],
                problems=list(raw["problems"]),
                latency_seconds=raw["latency_seconds"],
                usage=Usage(**usage) if usage is not None else None,
                valid=raw["valid"],
                error=raw["error"],
                finish_reason=raw.get("finish_reason"),
            )
        )
    return ParticipantRecord(
        participant_id=data["participant_id"],
        role=data["role"],
        side=data["side"],
        name=data["name"],
        model=data["model"],
        status=data["status"],
        failure_reason=data["failure_reason"],
        parsed_output=data["parsed_output"],
        attempts=attempts,
    )


def new_run_id() -> str:
    return uuid.uuid4().hex


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def git_commit() -> str:
    """GIT_COMMIT if set, else the short hash of HEAD, else "unknown"."""
    from_env = os.environ.get("GIT_COMMIT", "").strip()
    if from_env:
        return from_env
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
    except Exception:
        return "unknown"
    return result.stdout.strip() or "unknown"


def prompt_file_hashes() -> dict[str, str]:
    """SHA-256 of every role and prompt file, keyed by its path from the repository root (R21)."""
    return {
        path.relative_to(REPO_ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in list_prompt_files()
    }


# ---- Markdown export -------------------------------------------------------


def _fence(text: str) -> str:
    longest = max((len(run) for run in _backtick_runs(text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}text\n{text}\n{ticks}"


def _backtick_runs(text: str) -> list[str]:
    runs, current = [], ""
    for char in text:
        if char == "`":
            current += char
        elif current:
            runs.append(current)
            current = ""
    if current:
        runs.append(current)
    return runs


def _json_block(value: object) -> str:
    return _fence(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def _usage_line(usage: Usage | None) -> str:
    if usage is None:
        return "not reported"
    cost = "unknown" if usage.cost is None else f"${usage.cost:.6f}"
    return f"{usage.prompt_tokens} prompt tokens, {usage.completion_tokens} completion tokens, cost {cost}"


def _attempt_markdown(record: ParticipantRecord, attempt: AttemptRecord) -> list[str]:
    lines = [f"#### Attempt {attempt.number}", ""]
    lines.append(f"- Latency: {attempt.latency_seconds:.3f} seconds")
    lines.append(f"- Usage: {_usage_line(attempt.usage)}")
    if attempt.finish_reason is not None:
        lines.append(f"- Finish reason: {attempt.finish_reason!r}")
    if attempt.error is not None:
        lines.append(f"- Call error: {attempt.error}")
    if attempt.problems:
        lines.append("- Validation: FAILED")
        lines += [f"  - {problem}" for problem in attempt.problems]
    elif attempt.error is None:
        lines.append("- Validation: passed")
    lines.append("")
    for message in attempt.messages:
        lines += [f"Prompt, {message['role']} message:", "", _fence(message["content"]), ""]
    if attempt.raw_text is not None:
        label = "Raw response (FAILED validation, kept unchanged)" if attempt.problems else "Raw response"
        lines += [f"{label}:", "", _fence(attempt.raw_text), ""]
    else:
        lines += ["Raw response: none, the call produced no text.", ""]
    return lines


def _participant_markdown(record: ParticipantRecord) -> list[str]:
    title = record.participant_id + (f" | {record.name}" if record.name else "")
    lines = [f"### {title}", ""]
    lines.append(f"- Role: {record.role}")
    if record.side:
        lines.append(f"- Side: {record.side}")
    lines.append(f"- Model: {record.model or 'none configured'}")
    lines.append(f"- Status: {'FAILED' if record.status == 'failed' else record.status}")
    if record.failure_reason:
        lines.append(f"- Reason: {record.failure_reason}")
    lines.append("")
    if record.status == "done":
        lines += ["Parsed output:", "", _json_block(record.parsed_output), ""]
    elif record.status == "failed":
        lines += ["No verdict or argument is shown for a failed participant. Its raw output is below.", ""]
    for attempt in record.attempts:
        lines += _attempt_markdown(record, attempt)
    return lines


def _markdown(protocol: Protocol) -> str:
    lines = [f"# Tribunal protocol {protocol.run_id}", ""]
    lines += [
        f"- Version: {protocol.version}",
        f"- Run status: {protocol.status.upper()}",
    ]
    if protocol.failure_reason:
        lines.append(f"- Reason: {protocol.failure_reason}")
    cost_note = "" if protocol.cost_complete else " (incomplete: at least one call reported no cost)"
    lines += [
        f"- Timestamp (UTC): {protocol.timestamp_utc}",
        f"- Git commit: {protocol.git_commit}",
        f"- Total cost: ${protocol.total_cost:.6f}{cost_note}",
        f"- Case: {protocol.charge_sheet.get('case_id', 'unknown')}",
        f"- Argument order shown to every judge: {', '.join(protocol.argument_order)}",
        "",
        "## Models and temperatures",
        "",
        "| Participant | Role | Model | Temperature |",
        "|---|---|---|---|",
    ]
    for record in protocol.participants:
        temperature = protocol.temperatures.get(record.role)
        lines.append(f"| {record.participant_id} | {record.role} | {record.model or 'none configured'} | {temperature} |")
    lines += ["", "## Role and prompt files (SHA-256)", ""]
    lines += [f"- `{path}`: `{digest}`" for path, digest in sorted(protocol.prompt_file_hashes.items())]
    lines += ["", "## Charge sheet", "", _json_block(protocol.charge_sheet), "", "## Advocates", ""]
    for record in protocol.participants:
        if record.role == "advocate":
            lines += _participant_markdown(record)
    lines += ["## Judges", ""]
    for record in protocol.participants:
        if record.role == "judge":
            lines += _participant_markdown(record)
    return "\n".join(lines).rstrip() + "\n"
