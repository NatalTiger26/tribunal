"""Pure screen logic for the Streamlit interface (SPEC section 7, R17 to R22, R30, R32 to R34).

This module never imports Streamlit and never calls a model. build_view turns
one Protocol into the data the screen shows. A failed participant has no
parsed output or verdict field at all (R17). Nothing here tallies, averages or
combines judges or versions (R19, R34).
"""

import hmac
import json
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

from tribunal.charge import ADVOCATE_SLOTS, JUDGE_IDS, MAX_SUBMISSION_CHARS, validate_charge_sheet
from tribunal.protocol import Protocol, ProtocolError
from tribunal.roles import ADVOCATE_ORDER
from tribunal.settings import REPO_ROOT, Settings

REFERENCE_DIR = REPO_ROOT / "runs" / "reference"

VERSION_LABELS = {
    1: "Version 1: one model",
    2: "Version 2: seven models",
}
VERSION_OPTIONS = ((1, VERSION_LABELS[1]), (2, VERSION_LABELS[2]))
ADVOCATE_SIDE_TITLES = (
    ("defence", "Defence"),
    ("prosecution", "Prosecution"),
)
JUDGE_PANEL_TITLES = {
    "JDG-A": "Judge A",
    "JDG-B": "Judge B",
    "JDG-C": "Judge C",
}
# R20: every judge panel carries this statement.
JUDGE_PANEL_NOTICE = (
    "This judge applies principles drawn from three books and does not claim to be the thinker."
)
NO_TRIAL_TEXT = "No trial has run yet."


def _attempt_view(attempt, participant_failed: bool) -> dict:
    raw_failed = participant_failed or (not attempt.valid) or bool(attempt.problems) or bool(attempt.error)
    if raw_failed:
        raw_label = "Raw response (FAILED, kept unchanged)"
    else:
        raw_label = "Raw response"
    usage = None
    if attempt.usage is not None:
        usage = {
            "prompt_tokens": attempt.usage.prompt_tokens,
            "completion_tokens": attempt.usage.completion_tokens,
            "cost": attempt.usage.cost,
        }
    return {
        "number": attempt.number,
        "prompts": [{"role": message["role"], "content": message["content"]} for message in attempt.messages],
        "raw_text": attempt.raw_text,
        "raw_label": raw_label,
        "failed": raw_failed,
        "valid": attempt.valid,
        "problems": list(attempt.problems),
        "error": attempt.error,
        "finish_reason": attempt.finish_reason,
        "latency_seconds": attempt.latency_seconds,
        "usage": usage,
    }


def _base_participant(record) -> dict:
    data = {
        "participant_id": record.participant_id,
        "role": record.role,
        "side": record.side,
        "name": record.name,
        "model": record.model,
        "status": record.status,
        "reason": record.failure_reason,
        "attempts": [_attempt_view(attempt, record.status == "failed") for attempt in record.attempts],
    }
    return data


def _judge_panel(protocol: Protocol, judge_id: str) -> dict:
    record = protocol.participant(judge_id)
    panel = _base_participant(record)
    panel["panel_title"] = JUDGE_PANEL_TITLES[judge_id]
    panel["notice"] = JUDGE_PANEL_NOTICE
    if record.status == "done" and record.parsed_output is not None:
        panel["output"] = dict(record.parsed_output)
        panel["verdict"] = record.parsed_output.get("verdict")
        panel["principle"] = record.parsed_output.get("principle")
        panel["reasons"] = list(record.parsed_output.get("reasons") or [])
        panel["objection"] = record.parsed_output.get("objection")
        panel["doubt"] = record.parsed_output.get("doubt")
    return panel


def _advocate_panel(protocol: Protocol, slot_id: str) -> dict:
    record = protocol.participant(slot_id)
    panel = _base_participant(record)
    if record.status == "done" and record.parsed_output is not None:
        panel["output"] = dict(record.parsed_output)
        panel["position"] = record.parsed_output.get("position")
        panel["points"] = list(record.parsed_output.get("points") or [])
        panel["counterpoint"] = record.parsed_output.get("counterpoint")
        panel["doubt"] = record.parsed_output.get("doubt")
        panel["closing"] = record.parsed_output.get("closing")
    return panel


def build_view(protocol: Protocol) -> dict:
    """Everything the screen shows for one Protocol. No cross-judge or cross-version totals (R19, R34)."""
    judges = [_judge_panel(protocol, judge_id) for judge_id in JUDGE_IDS]
    advocates = []
    for side, title in ADVOCATE_SIDE_TITLES:
        slots = [slot for slot in ADVOCATE_ORDER if ADVOCATE_SLOTS[slot] == side]
        advocates.append(
            {
                "side": side,
                "title": title,
                "panels": [_advocate_panel(protocol, slot) for slot in slots],
            }
        )
    return {
        "run_id": protocol.run_id,
        "version": protocol.version,
        "version_label": VERSION_LABELS.get(protocol.version, f"Version {protocol.version}"),
        "status": protocol.status,
        "failure_reason": protocol.failure_reason,
        "total_cost": protocol.total_cost,
        "cost_complete": protocol.cost_complete,
        "timestamp_utc": protocol.timestamp_utc,
        "question": protocol.charge_sheet.get("question", ""),
        "charge_sheet": dict(protocol.charge_sheet),
        "judges": judges,
        "advocates": advocates,
    }


def parse_charge_sheet_text(text: str) -> tuple[dict | None, list[str]]:
    """Parse and validate uploaded JSON text. Returns (sheet, problems); sheet is None when invalid (R1 to R3)."""
    if len(text) > MAX_SUBMISSION_CHARS:
        return None, [
            f"The uploaded text is {len(text):,} characters long. "
            f"A charge sheet may hold at most {MAX_SUBMISSION_CHARS:,} characters."
        ]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        return None, [
            f"The uploaded file is not valid JSON: {err.msg} at line {err.lineno}, column {err.colno}."
        ]
    if not isinstance(data, dict):
        return None, ["The uploaded file must be a JSON object holding the charge sheet fields."]
    problems = validate_charge_sheet(data)
    if problems:
        return None, problems
    return data, []


def format_utc_datetime(timestamp: str) -> str:
    """Format an ISO timestamp as 'YYYY-MM-DD HH:MM UTC' (for the stored-run label)."""
    try:
        moment = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return timestamp
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def stored_run_label(protocol: Protocol) -> str:
    return f"Stored run from {format_utc_datetime(protocol.timestamp_utc)}. Not a live result."


def live_result_label(protocol: Protocol) -> str:
    return f"Live result: {VERSION_LABELS.get(protocol.version, f'Version {protocol.version}')}"


def load_newest_stored_run(version: int, directory: str | Path | None = None) -> Protocol | None:
    """Newest stored reference run for one version, chosen by timestamp_utc."""
    folder = Path(directory) if directory is not None else REFERENCE_DIR
    candidates: list[tuple[str, str, Protocol]] = []
    if not folder.is_dir():
        return None
    for path in folder.glob(f"*-v{version}.json"):
        try:
            protocol = Protocol.from_json(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ProtocolError):
            continue
        if protocol.version != version:
            continue
        try:
            moment = datetime.fromisoformat(protocol.timestamp_utc.replace("Z", "+00:00"))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            key = moment.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S")
        except ValueError:
            key = protocol.timestamp_utc
        candidates.append((key, path.name, protocol))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def current_utc_date(now: datetime | None = None) -> str:
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d")


def runs_used_on(store: Mapping[str, object], utc_date: str) -> int:
    """Live trials already started on this UTC date in the in-memory store (R30, D3)."""
    if store.get("date") != utc_date:
        return 0
    value = store.get("runs", 0)
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def record_live_run(store: dict, utc_date: str) -> int:
    used = runs_used_on(store, utc_date)
    store["date"] = utc_date
    store["runs"] = used + 1
    return used + 1


def access_code_problems(settings: Settings, entered_code: str) -> list[str]:
    if settings.live_trials_open:
        return []
    if not settings.access_code.strip():
        return ["Live trials are unavailable because no access code is configured."]
    if not entered_code:
        return ["Enter the access code to enable the start button."]
    if not hmac.compare_digest(settings.access_code.encode("utf-8"), entered_code.encode("utf-8")):
        return ["The access code is not correct, so the start button stays disabled."]
    return []


def live_trial_problems(
    settings: Settings,
    version: int,
    entered_code: str,
    runs_used: int,
    utc_date: str,
) -> list[str]:
    """Every reason a live trial may not start, in plain words. Empty means it may start (R30, R32, D3)."""
    problems = list(settings.check_version(version))
    problems += access_code_problems(settings, entered_code)
    if runs_used >= settings.daily_live_runs:
        problems.append(
            f"Live trials are paused because the daily cap of {settings.daily_live_runs} "
            f"live trials was reached on {utc_date} UTC."
        )
    return problems
