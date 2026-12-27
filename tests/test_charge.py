"""R1 to R3, R23: charge sheet loading and validation. No network."""

import copy
import json
import re
from pathlib import Path

import pytest

from tribunal.charge import (
    REQUIRED_LIST_FIELDS,
    REQUIRED_TEXT_FIELDS,
    ChargeSheetError,
    load_charge_sheet,
    validate_charge_sheet,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SHEET_PATH = REPO_ROOT / "case" / "trb-js-001.json"
ASSET_PACK = REPO_ROOT / "docs" / "asset-pack.md"

REQUIRED_FIELDS = (*REQUIRED_TEXT_FIELDS, "allowed_verdicts", *REQUIRED_LIST_FIELDS)


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@pytest.fixture
def sheet() -> dict:
    return copy.deepcopy(load_charge_sheet(SHEET_PATH))


def test_r2_shipped_jon_snow_file_is_valid() -> None:
    assert validate_charge_sheet(load_charge_sheet(SHEET_PATH)) == []


def test_r1_shipped_file_has_expected_ids_and_verdicts(sheet: dict) -> None:
    assert [f["id"] for f in sheet["facts"]] == [f"F{i}" for i in range(1, 9)]
    assert [q["id"] for q in sheet["open_questions"]] == [f"Q{i}" for i in range(1, 7)]
    assert [e["id"] for e in sheet["evidence_rules"]] == [f"E{i}" for i in range(1, 6)]
    assert sheet["allowed_verdicts"] == ["JUSTIFIED", "NOT JUSTIFIED"]


@pytest.mark.parametrize("field", ["facts", "open_questions", "evidence_rules"])
def test_r1_every_list_entry_appears_in_the_asset_pack(field: str, sheet: dict) -> None:
    pack = collapse(ASSET_PACK.read_text(encoding="utf-8"))
    for entry in sheet[field]:
        assert collapse(entry["text"]) in pack, f"{entry['id']} is not in docs/asset-pack.md"


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_r3_missing_required_field_is_named(field: str, sheet: dict) -> None:
    del sheet[field]
    problems = validate_charge_sheet(sheet)
    assert len(problems) == 1
    assert f"'{field}'" in problems[0]


@pytest.mark.parametrize("field", REQUIRED_TEXT_FIELDS)
def test_r3_empty_text_field_is_named(field: str, sheet: dict) -> None:
    sheet[field] = "   "
    problems = validate_charge_sheet(sheet)
    assert len(problems) == 1
    assert f"'{field}'" in problems[0]


def test_r1_three_allowed_verdicts_are_refused(sheet: dict) -> None:
    sheet["allowed_verdicts"] = [*sheet["allowed_verdicts"], "UNDECIDED"]
    problems = validate_charge_sheet(sheet)
    assert any("allowed_verdicts" in p and "exactly two" in p for p in problems)


@pytest.mark.parametrize("verdicts", [[], ["ONLY"], ["SAME", "SAME"], ["OK", ""], "OK or NO"])
def test_r1_other_bad_verdict_lists_are_refused(verdicts: object, sheet: dict) -> None:
    sheet["allowed_verdicts"] = verdicts
    assert any("allowed_verdicts" in p for p in validate_charge_sheet(sheet))


def test_r1_zero_facts_is_refused(sheet: dict) -> None:
    sheet["facts"] = []
    problems = validate_charge_sheet(sheet)
    assert any("'facts'" in p and "at least one" in p for p in problems)


def test_r1_duplicate_ids_are_refused(sheet: dict) -> None:
    sheet["facts"][1]["id"] = "F1"
    problems = validate_charge_sheet(sheet)
    assert any("'F1'" in p and "more than once" in p for p in problems)


def test_r1_ids_out_of_order_are_refused(sheet: dict) -> None:
    sheet["open_questions"][0], sheet["open_questions"][1] = (
        sheet["open_questions"][1],
        sheet["open_questions"][0],
    )
    problems = validate_charge_sheet(sheet)
    assert any("'open_questions'" in p and "in order" in p for p in problems)


def test_r1_a_gap_in_ids_is_refused(sheet: dict) -> None:
    del sheet["evidence_rules"][1]
    assert any("'evidence_rules'" in p for p in validate_charge_sheet(sheet))


def test_r1_entry_without_text_is_refused(sheet: dict) -> None:
    sheet["facts"][2]["text"] = ""
    assert any("'facts'" in p and "no 'text'" in p for p in validate_charge_sheet(sheet))


def test_r2_advocates_and_judge_questions_are_optional(sheet: dict) -> None:
    assert "advocates" not in sheet and "judge_questions" not in sheet
    assert validate_charge_sheet(sheet) == []
    sheet["advocates"] = []
    sheet["judge_questions"] = {}
    assert validate_charge_sheet(sheet) == []


def test_r2_advocates_of_the_wrong_type_are_refused(sheet: dict) -> None:
    sheet["advocates"] = "none"
    assert any("'advocates'" in p for p in validate_charge_sheet(sheet))


def test_r3_each_problem_is_reported_separately(sheet: dict) -> None:
    del sheet["defendant"]
    del sheet["source"]
    sheet["facts"] = []
    assert len(validate_charge_sheet(sheet)) == 3


def test_r3_non_object_sheet_is_refused() -> None:
    assert validate_charge_sheet(["not", "an", "object"]) != []


def test_r2_loads_from_a_json_string(sheet: dict) -> None:
    assert load_charge_sheet(json.dumps(sheet)) == sheet


def test_r3_invalid_json_gives_a_readable_error() -> None:
    with pytest.raises(ChargeSheetError) as err:
        load_charge_sheet('{"case_id": ')
    assert "not valid JSON" in str(err.value)


def test_r3_missing_file_gives_a_readable_error(tmp_path: Path) -> None:
    with pytest.raises(ChargeSheetError) as err:
        load_charge_sheet(tmp_path / "nope.json")
    assert "does not exist" in str(err.value)


def test_r3_json_that_is_not_an_object_gives_a_readable_error(tmp_path: Path) -> None:
    path = tmp_path / "list.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ChargeSheetError) as err:
        load_charge_sheet(path)
    assert "JSON object" in str(err.value)


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    return []


def test_r23_no_case_sentence_appears_in_any_python_file(sheet: dict) -> None:
    sentences = []
    for text in _strings(sheet):
        for part in re.split(r"(?<=[.?!])\s+", collapse(text)):
            if len(part.split()) >= 4:
                sentences.append(part)
    assert len(sentences) > 30, "the sentence splitter found too few sentences to be a useful check"

    py_files = [
        p
        for p in REPO_ROOT.rglob("*.py")
        if not {".venv", "__pycache__", ".git"} & set(p.relative_to(REPO_ROOT).parts)
    ]
    assert py_files, "no .py files found"
    violations = []
    for path in py_files:
        text = collapse(path.read_text(encoding="utf-8"))
        violations += [f"{path.name}: {s!r}" for s in sentences if s in text]
    assert not violations, "case text found in Python files:\n" + "\n".join(violations)
