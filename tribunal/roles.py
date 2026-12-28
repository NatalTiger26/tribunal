"""Build the advocate and judge prompts from role files (R4, R5, R6, R8, R10, R24).

No case or role text lives here (R23). It is read from case/ and prompts/.
The builders take no version and no judge output: the prompts are the same in
both versions (R33), and a judge cannot be given another judge's ruling (R9).
"""

import json
from dataclasses import dataclass
from pathlib import Path

from tribunal.charge import (
    ADVOCATE_SLOTS,
    JUDGE_IDS,
    REQUIRED_LIST_FIELDS,
    REQUIRED_TEXT_FIELDS,
    validate_advocates,
    validate_judge_questions,
)
from tribunal.llm import Message

REPO_ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = REPO_ROOT / "prompts"
CASE_DIR = REPO_ROOT / "case"
GENERIC_DIR = CASE_DIR / "generic"

ADVOCATE_ORDER = tuple(ADVOCATE_SLOTS)
BEGIN_MARKER = "<<<BEGIN DATA: "
END_MARKER = "<<<END DATA: "
MARKER_CLOSE = ">>>"

CHARGE_SHEET_FIELDS = (*REQUIRED_TEXT_FIELDS, "allowed_verdicts", *REQUIRED_LIST_FIELDS)


class RolesError(ValueError):
    """The roles of a charge sheet are invalid or a build input is wrong. The message is for the user."""


@dataclass(frozen=True)
class Roles:
    """The four advocate profiles and the judge questions, with where each came from."""

    advocates: dict[str, dict]
    judge_questions: dict[str, list[str]]
    sources: dict[str, str]


def _read_prompt(*parts: str) -> str:
    return (PROMPTS_DIR.joinpath(*parts)).read_text(encoding="utf-8").strip()


def _read_generic(name: str) -> object:
    return json.loads((GENERIC_DIR / name).read_text(encoding="utf-8"))


def resolve_roles(sheet: dict) -> Roles:
    """Advocate profiles and judge questions for a sheet (R4).

    Each part comes from the sheet when the sheet has it, and from case/generic/
    when the sheet does not have it. A part that is present but invalid raises
    RolesError. It is never replaced by the generic one.
    """
    problems: list[str] = []
    sources: dict[str, str] = {}

    if "advocates" in sheet:
        problems += validate_advocates(sheet["advocates"])
        advocates, sources["advocates"] = sheet["advocates"], "sheet"
    else:
        advocates, sources["advocates"] = _read_generic("advocates.json"), "generic"
        problems += validate_advocates(advocates)

    if "judge_questions" in sheet:
        problems += validate_judge_questions(sheet["judge_questions"])
        questions, sources["judge_questions"] = sheet["judge_questions"], "sheet"
    else:
        questions, sources["judge_questions"] = _read_generic("judge_questions.json"), "generic"
        problems += validate_judge_questions(questions)

    if problems:
        raise RolesError("The roles are not valid: " + " ".join(problems))
    return Roles(advocates=advocates, judge_questions=questions, sources=sources)


def data_block(label: str, body: str) -> str:
    return f"{BEGIN_MARKER}{label}{MARKER_CLOSE}\n{body}\n{END_MARKER}{label}{MARKER_CLOSE}"


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2)


def render_charge_sheet(sheet: dict) -> str:
    """The charge sheet as one data block, the same way every time (R6).

    Only the charge sheet fields are rendered. Role fields and the note to the
    judges are not part of it.
    """
    return data_block("charge_sheet", _json({field: sheet[field] for field in CHARGE_SHEET_FIELDS}))


def build_advocate_messages(sheet: dict, slot_id: str) -> list[Message]:
    """Exactly two messages for one advocate (R5)."""
    if slot_id not in ADVOCATE_SLOTS:
        raise RolesError(f"'{slot_id}' is not an advocate slot.")
    profile = resolve_roles(sheet).advocates[slot_id]
    advocate_format = _read_prompt("advocate_format.md")
    system = "\n\n".join(
        [
            advocate_format,
            _read_prompt("system_rules.md"),
            _read_prompt("data_rule.md"),
            _read_prompt("advocate_profile.md").format(**profile),
            advocate_format,
        ]
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": render_charge_sheet(sheet)},
    ]


def argument_label(slot_id: str, profile: dict) -> str:
    return f"{slot_id} | {profile['name']} | {profile['side']}"


def build_judge_messages(sheet: dict, judge_id: str, arguments: dict[str, dict]) -> list[Message]:
    """Exactly two messages for one judge (R8).

    arguments maps each advocate slot ID to that advocate's parsed output. The
    four arguments are given in the fixed order ADV-D1, ADV-D2, ADV-P1, ADV-P2
    (R10), serialised with sorted keys and otherwise unchanged.
    """
    if judge_id not in JUDGE_IDS:
        raise RolesError(f"'{judge_id}' is not a judge.")
    if set(arguments) != set(ADVOCATE_ORDER):
        raise RolesError("A judge needs exactly the four arguments " + ", ".join(ADVOCATE_ORDER) + ".")
    for slot_id in ADVOCATE_ORDER:
        if not isinstance(arguments[slot_id], dict):
            raise RolesError(f"The argument of '{slot_id}' must be the parsed advocate output.")
    roles = resolve_roles(sheet)

    questions = "\n".join(f"{n}. {q}" for n, q in enumerate(roles.judge_questions[judge_id], start=1))
    judge_format = _read_prompt("judge_format.md")
    system_parts = [
        judge_format,
        _read_prompt("system_rules.md"),
        _read_prompt("data_rule.md"),
        _read_prompt("judges", f"{judge_id}.md"),
        _read_prompt("judge_questions.md") + "\n" + questions,
    ]
    if "note_to_judges" in sheet:
        system_parts += [_read_prompt("note_rule.md"), data_block("note_to_judges", _json(sheet["note_to_judges"]))]
    system_parts.append(judge_format)

    user_parts = [render_charge_sheet(sheet)]
    for slot_id in ADVOCATE_ORDER:
        label = argument_label(slot_id, roles.advocates[slot_id])
        user_parts.append(data_block(label, _json(arguments[slot_id])))
    return [
        {"role": "system", "content": "\n\n".join(system_parts)},
        {"role": "user", "content": "\n\n".join(user_parts)},
    ]


def build_retry_messages(messages: list[Message], problems: list[str]) -> list[Message]:
    """The same two messages with the violations appended to the user message (R15).

    The input is the participant's own first messages. Nothing from any other
    participant, and not the rejected output itself, is added (R7, R9).
    """
    if [m["role"] for m in messages] != ["system", "user"]:
        raise RolesError("A retry needs exactly one system message and one user message.")
    if not problems:
        raise RolesError("A retry needs at least one violation to report.")
    report = "\n".join(f"- {problem}" for problem in problems)
    user = messages[1]["content"] + "\n\n" + _read_prompt("retry_rule.md") + "\n" + report
    return [
        {"role": "system", "content": messages[0]["content"]},
        {"role": "user", "content": user},
    ]


def list_prompt_files() -> list[Path]:
    """Every file in prompts/ and case/ that the builders read, sorted, for hashing."""
    files = [
        path
        for directory in (PROMPTS_DIR, CASE_DIR)
        for path in directory.rglob("*")
        if path.is_file() and path.suffix in (".md", ".json")
    ]
    return sorted(files)
