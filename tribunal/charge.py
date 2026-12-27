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


class ChargeSheetError(ValueError):
    """The charge sheet could not be read at all. The message is for the user."""


def load_charge_sheet(source: str | Path) -> dict:
    """Load a charge sheet from a path or from a JSON string.

    A str that starts with "{" is read as JSON text. Any other str, and any
    Path, is read as a file path. Does not validate the content.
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
    for field in ("advocates", "judge_questions"):
        if field in sheet and not isinstance(sheet[field], (list, dict)):
            problems.append(f"The optional field '{field}' must be a list or an object if it is given.")
    if "note_to_judges" in sheet and not _is_text(sheet["note_to_judges"]):
        problems.append("The optional field 'note_to_judges' must be non-empty text if it is given.")
    return problems
