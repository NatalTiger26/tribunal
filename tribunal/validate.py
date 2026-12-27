"""Check advocate and judge output against the required shape (R12 to R14).

The validator only reports problems. It never trims, converts, repairs or
rewrites model output (R16). When there is any problem, the parsed output is
not returned, so no verdict can be read from invalid output (R17).

The charge sheet is expected to have passed validate_charge_sheet already (R3).
Only its fact IDs and allowed verdicts are read here.
"""

import json

MAX_CLOSING_WORDS = 120
POINT_COUNT = 3
MIN_REASONS = 2


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse(raw: str) -> tuple[dict | None, list[str]]:
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as err:
        detail = (
            f"{err.msg} at line {err.lineno}, column {err.colno}"
            if isinstance(err, json.JSONDecodeError)
            else "the output is not text"
        )
        return None, [f"The output is not valid JSON: {detail}."]
    if not isinstance(data, dict):
        return None, ["The output must be a JSON object holding the required fields."]
    return data, []


def _check_text(obj: dict, field: str, path: str, problems: list[str]) -> None:
    if field not in obj:
        problems.append(f"The field '{path}' is missing.")
    elif not _is_text(obj[field]):
        problems.append(f"The field '{path}' must be a non-empty piece of text.")


def _check_pair(obj: dict, field: str, problems: list[str]) -> None:
    if field not in obj:
        problems.append(f"The field '{field}' is missing.")
        return
    pair = obj[field]
    if not isinstance(pair, dict):
        problems.append(f"The field '{field}' must be an object with 'objection' and 'answer'.")
        return
    for sub in ("objection", "answer"):
        _check_text(pair, sub, f"{field}.{sub}", problems)


def _check_fact_ids(item: dict, path: str, fact_ids: set[str], problems: list[str]) -> None:
    if "facts" not in item:
        problems.append(f"The field '{path}.facts' is missing.")
        return
    facts = item["facts"]
    if not isinstance(facts, list) or not facts:
        problems.append(f"The field '{path}.facts' must be a non-empty list of fact IDs.")
        return
    for position, fact_id in enumerate(facts, start=1):
        if not isinstance(fact_id, str):
            problems.append(f"Entry {position} of '{path}.facts' must be a fact ID written as text.")
        elif fact_id not in fact_ids:
            problems.append(f"'{path}.facts' names '{fact_id}', which is not a fact ID in the charge sheet.")


def _check_items(
    data: dict,
    field: str,
    text_key: str,
    fact_ids: set[str],
    problems: list[str],
    *,
    exactly: int | None = None,
    at_least: int | None = None,
) -> None:
    if field not in data:
        problems.append(f"The field '{field}' is missing.")
        return
    items = data[field]
    if not isinstance(items, list):
        problems.append(f"The field '{field}' must be a list.")
        return
    if exactly is not None and len(items) != exactly:
        problems.append(f"The field '{field}' must hold exactly {exactly} items, but it holds {len(items)}.")
    if at_least is not None and len(items) < at_least:
        problems.append(f"The field '{field}' must hold at least {at_least} items, but it holds {len(items)}.")
    for position, item in enumerate(items, start=1):
        path = f"{field}[{position}]"
        if not isinstance(item, dict):
            problems.append(f"Entry {position} of '{field}' must be an object with '{text_key}' and 'facts'.")
            continue
        _check_text(item, text_key, f"{path}.{text_key}", problems)
        _check_fact_ids(item, path, fact_ids, problems)


def _fact_ids(sheet: dict) -> set[str]:
    return {fact["id"] for fact in sheet["facts"]}


def validate_advocate_output(raw: str, sheet: dict) -> tuple[dict | None, list[str]]:
    """Check one advocate answer (R12, R14).

    Returns (parsed, problems). problems is empty only when the output is valid.
    parsed is None whenever there is any problem.
    """
    data, problems = _parse(raw)
    if data is None:
        return None, problems
    fact_ids = _fact_ids(sheet)
    _check_text(data, "position", "position", problems)
    _check_items(data, "points", "claim", fact_ids, problems, exactly=POINT_COUNT)
    _check_pair(data, "counterpoint", problems)
    _check_text(data, "doubt", "doubt", problems)
    _check_text(data, "closing", "closing", problems)
    closing = data.get("closing")
    if _is_text(closing):
        words = len(closing.split())
        if words > MAX_CLOSING_WORDS:
            problems.append(f"The field 'closing' has {words} words. The limit is {MAX_CLOSING_WORDS}.")
    return (None if problems else data), problems


def validate_judge_output(raw: str, sheet: dict) -> tuple[dict | None, list[str]]:
    """Check one judge answer (R13, R14).

    The verdict must equal one of the charge sheet's allowed verdicts exactly.
    Returns (parsed, problems). parsed is None whenever there is any problem.
    """
    data, problems = _parse(raw)
    if data is None:
        return None, problems
    fact_ids = _fact_ids(sheet)
    allowed = sheet["allowed_verdicts"]
    if "verdict" not in data:
        problems.append("The field 'verdict' is missing.")
    elif not isinstance(data["verdict"], str) or data["verdict"] not in allowed:
        shown = " or ".join(f"'{v}'" for v in allowed)
        problems.append(
            f"The field 'verdict' is {json.dumps(data['verdict'])}. It must be exactly {shown}, "
            "with the same letters and spacing."
        )
    _check_text(data, "principle", "principle", problems)
    _check_items(data, "reasons", "reason", fact_ids, problems, at_least=MIN_REASONS)
    _check_pair(data, "objection", problems)
    _check_text(data, "doubt", "doubt", problems)
    return (None if problems else data), problems
