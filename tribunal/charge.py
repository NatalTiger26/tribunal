"""Load and validate charge sheets (R1 to R3).

No case text lives here (R23). The Jon Snow case is in case/trb-js-001.json.
"""

import json
from collections import Counter
from pathlib import Path

REQUIRED_TEXT_FIELDS = (
    "case_id",
    "source",
    "defendant",
    "subject_of_act",
    "what_happened",
    "question",
    "type_of_judgment",
    "not_allowed_evidence",
)

# field name -> (ID prefix, whether at least one entry is required)
REQUIRED_LIST_FIELDS = {
    "facts": ("F", True),
    "open_questions": ("Q", False),
    "evidence_rules": ("E", False),
}

OPTIONAL_FIELDS = ("advocates", "judge_questions", "note_to_judges")

MAX_SUBMISSION_CHARS = 50_000
MAX_VERDICT_LENGTH = 30
VERDICT_ALLOWED_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- ")

ADVOCATE_SLOTS = {
    "ADV-D1": "defence",
    "ADV-D2": "defence",
    "ADV-P1": "prosecution",
    "ADV-P2": "prosecution",
}
ADVOCATE_TEXT_FIELDS = (
    "name",
    "subtitle",
    "task",
    "background",
    "values",
    "key_evidence",
    "how_to_argue",
    "must_admit",
    "blind_spots",
    "tone",
    "must_not",
)
JUDGE_IDS = ("JDG-A", "JDG-B", "JDG-C")


class ChargeSheetError(ValueError):
    """The charge sheet could not be read at all. The message is for the user."""


def load_charge_sheet(source: str | Path) -> dict:
    """Load a charge sheet from a path or from a JSON string.

    A str that starts with "{" is read as JSON text. Any other str, and any
    Path, is read as a file path. A submission over MAX_SUBMISSION_CHARS is
    refused before it is parsed (R24). Does not validate the content.
    """
    if isinstance(source, str) and source.lstrip().startswith("{"):
        text = source
        origin = "The submitted text"
    else:
        path = Path(source)
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise ChargeSheetError(f"The file '{path}' does not exist.") from None
        except (OSError, UnicodeDecodeError) as err:
            raise ChargeSheetError(f"The file '{path}' could not be read: {err}.") from None
        origin = f"The file '{path}'"
    if len(text) > MAX_SUBMISSION_CHARS:
        raise ChargeSheetError(
            f"{origin} is {len(text):,} characters long. "
            f"A charge sheet may hold at most {MAX_SUBMISSION_CHARS:,} characters."
        )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise ChargeSheetError(
            f"{origin} is not valid JSON: {err.msg} at line {err.lineno}, column {err.colno}."
        ) from None
    if not isinstance(data, dict):
        raise ChargeSheetError(f"{origin} must be a JSON object holding the charge sheet fields.")
    return data


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_text_field(sheet: dict, field: str) -> list[str]:
    if field not in sheet:
        return [f"The required field '{field}' is missing."]
    if not _is_text(sheet[field]):
        return [f"The field '{field}' must be a non-empty piece of text."]
    return []


def _check_verdicts(sheet: dict) -> list[str]:
    if "allowed_verdicts" not in sheet:
        return ["The required field 'allowed_verdicts' is missing."]
    verdicts = sheet["allowed_verdicts"]
    if not isinstance(verdicts, list):
        return ["The field 'allowed_verdicts' must be a list of exactly two strings."]
    if len(verdicts) != 2:
        return [
            f"The field 'allowed_verdicts' must hold exactly two verdicts, but it holds {len(verdicts)}."
        ]
    if not all(_is_text(v) for v in verdicts):
        return ["The field 'allowed_verdicts' must hold two non-empty strings."]
    problems: list[str] = []
    for position, verdict in enumerate(verdicts, start=1):
        if len(verdict) > MAX_VERDICT_LENGTH:
            problems.append(
                f"Verdict {position}, '{verdict}', is {len(verdict)} characters long. "
                f"A verdict must be at most {MAX_VERDICT_LENGTH} characters."
            )
        bad = sorted({char for char in verdict if char not in VERDICT_ALLOWED_CHARS})
        if bad:
            problems.append(
                f"Verdict {position}, '{verdict}', holds '{''.join(bad)}', which is not allowed. "
                "A verdict may hold only capital letters, digits, spaces and hyphens."
            )
    if problems:
        return problems
    if verdicts[0] == verdicts[1]:
        return ["The two verdicts in 'allowed_verdicts' must be different from each other."]
    return []


def _check_id_list(sheet: dict, field: str, prefix: str, needs_one: bool) -> list[str]:
    if field not in sheet:
        return [f"The required field '{field}' is missing."]
    items = sheet[field]
    if not isinstance(items, list):
        return [f"The field '{field}' must be a list."]
    problems: list[str] = []
    if needs_one and not items:
        problems.append(f"The field '{field}' must hold at least one entry.")
    ids: list[object] = []
    for position, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            problems.append(f"Entry {position} of '{field}' must be an object with 'id' and 'text'.")
            ids.append(None)
            continue
        if not isinstance(item.get("id"), str):
            problems.append(f"Entry {position} of '{field}' has no 'id'.")
        if not _is_text(item.get("text")):
            problems.append(f"Entry {position} of '{field}' has no 'text'.")
        ids.append(item.get("id"))
    duplicates = sorted(i for i, n in Counter(i for i in ids if isinstance(i, str)).items() if n > 1)
    for dup in duplicates:
        problems.append(f"The ID '{dup}' is used more than once in '{field}'.")
    if not duplicates:
        for position, found in enumerate(ids, start=1):
            expected = f"{prefix}{position}"
            if isinstance(found, str) and found != expected:
                problems.append(
                    f"The IDs in '{field}' must run {prefix}1, {prefix}2, ... in order. "
                    f"Entry {position} should be '{expected}' but is '{found}'."
                )
    return problems


def _check_role_text(obj: dict, field: str, path: str, single_line: bool = False) -> list[str]:
    if field not in obj:
        return [f"The field '{path}.{field}' is missing."]
    if not _is_text(obj[field]):
        return [f"The field '{path}.{field}' must be a non-empty piece of text."]
    if single_line and "\n" in obj[field]:
        return [f"The field '{path}.{field}' must be a single line of text."]
    return []


def validate_advocates(value: object) -> list[str]:
    """Problems with the four advocate profiles (R2, R4). Empty means valid."""
    slots = ", ".join(ADVOCATE_SLOTS)
    if not isinstance(value, dict):
        return [f"The field 'advocates' must be an object with exactly one profile for each of {slots}."]
    problems: list[str] = []
    for slot in value:
        if slot not in ADVOCATE_SLOTS:
            problems.append(f"The field 'advocates' has an entry '{slot}', which is not one of {slots}.")
    for slot, side in ADVOCATE_SLOTS.items():
        if slot not in value:
            problems.append(f"The field 'advocates' has no profile for '{slot}'.")
            continue
        profile = value[slot]
        path = f"advocates.{slot}"
        if not isinstance(profile, dict):
            problems.append(f"The field '{path}' must be an object holding the advocate profile.")
            continue
        for field in ADVOCATE_TEXT_FIELDS:
            problems += _check_role_text(profile, field, path, single_line=field in ("name", "subtitle"))
        if "side" not in profile:
            problems.append(f"The field '{path}.side' is missing.")
        elif profile["side"] != side:
            problems.append(f"The field '{path}.side' must be '{side}'.")
    return problems


def validate_judge_questions(value: object) -> list[str]:
    """Problems with the questions of the three judges (R2, R4). Empty means valid."""
    ids = ", ".join(JUDGE_IDS)
    if not isinstance(value, dict):
        return [f"The field 'judge_questions' must be an object with a list of questions for each of {ids}."]
    problems: list[str] = []
    for judge_id in value:
        if judge_id not in JUDGE_IDS:
            problems.append(f"The field 'judge_questions' has an entry '{judge_id}', which is not one of {ids}.")
    for judge_id in JUDGE_IDS:
        if judge_id not in value:
            problems.append(f"The field 'judge_questions' has no questions for '{judge_id}'.")
            continue
        questions = value[judge_id]
        path = f"judge_questions.{judge_id}"
        if not isinstance(questions, list) or not questions:
            problems.append(f"The field '{path}' must be a list with at least one question.")
            continue
        for position, question in enumerate(questions, start=1):
            if not _is_text(question):
                problems.append(f"Question {position} of '{path}' must be a non-empty piece of text.")
    return problems


def validate_charge_sheet(sheet: object) -> list[str]:
    """Return one plain-words problem per fault. An empty list means the sheet is valid."""
    if not isinstance(sheet, dict):
        return ["The charge sheet must be a JSON object holding the charge sheet fields."]
    problems: list[str] = []
    for field in REQUIRED_TEXT_FIELDS:
        problems += _check_text_field(sheet, field)
    problems += _check_verdicts(sheet)
    for field, (prefix, needs_one) in REQUIRED_LIST_FIELDS.items():
        problems += _check_id_list(sheet, field, prefix, needs_one)
    if "advocates" in sheet:
        problems += validate_advocates(sheet["advocates"])
    if "judge_questions" in sheet:
        problems += validate_judge_questions(sheet["judge_questions"])
    if "note_to_judges" in sheet and not _is_text(sheet["note_to_judges"]):
        problems.append("The optional field 'note_to_judges' must be non-empty text if it is given.")
    return problems
