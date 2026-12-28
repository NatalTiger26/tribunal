"""R12 to R14, R16: advocate and judge output validation. No network."""

import copy
import json
from pathlib import Path

import pytest

from tribunal.charge import load_charge_sheet
from tribunal.validate import validate_advocate_output, validate_judge_output

REPO_ROOT = Path(__file__).resolve().parent.parent
SHEET_PATH = REPO_ROOT / "case" / "trb-js-001.json"
FIXTURES = REPO_ROOT / "tests" / "fixtures"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def sheet() -> dict:
    return copy.deepcopy(load_charge_sheet(SHEET_PATH))


def assert_fails(result: tuple[dict | None, list[str]], *fragments: str) -> None:
    parsed, problems = result
    assert parsed is None
    assert problems, "a failing output must report at least one problem"
    joined = " ".join(problems)
    for fragment in fragments:
        assert fragment in joined, f"expected {fragment!r} in {problems!r}"


def test_r14_valid_advocate_output_passes(sheet: dict) -> None:
    parsed, problems = validate_advocate_output(fixture("advocate_valid.json"), sheet)
    assert problems == []
    assert parsed == json.loads(fixture("advocate_valid.json"))


def test_r14_valid_judge_output_passes(sheet: dict) -> None:
    parsed, problems = validate_judge_output(fixture("judge_valid.json"), sheet)
    assert problems == []
    assert parsed == json.loads(fixture("judge_valid.json"))


@pytest.mark.parametrize(
    ("validator", "name"),
    [
        (validate_advocate_output, "advocate_invalid_json.txt"),
        (validate_judge_output, "judge_invalid_json.txt"),
    ],
)
def test_r14_invalid_json_fails(sheet: dict, validator, name: str) -> None:
    assert_fails(validator(fixture(name), sheet), "not valid JSON")


def test_r14_json_that_is_not_an_object_fails(sheet: dict) -> None:
    assert_fails(validate_advocate_output("[1, 2, 3]", sheet), "JSON object")
    assert_fails(validate_judge_output('"JUSTIFIED"', sheet), "JSON object")


def test_r14_markdown_fenced_json_fails_and_is_not_repaired(sheet: dict) -> None:
    fenced = "```json\n" + fixture("judge_valid.json") + "\n```"
    assert_fails(validate_judge_output(fenced, sheet), "not valid JSON")


def test_r12_advocate_missing_field_fails(sheet: dict) -> None:
    assert_fails(validate_advocate_output(fixture("advocate_missing_field.json"), sheet), "'doubt' is missing")


def test_r13_judge_missing_field_fails(sheet: dict) -> None:
    assert_fails(validate_judge_output(fixture("judge_missing_field.json"), sheet), "'principle' is missing")


def test_r14_empty_and_blank_fields_fail(sheet: dict) -> None:
    data = json.loads(fixture("advocate_valid.json"))
    data["position"] = ""
    data["doubt"] = "   "
    data["counterpoint"]["answer"] = ""
    data["points"][0]["claim"] = ""
    data["points"][1]["facts"] = []
    assert_fails(
        validate_advocate_output(json.dumps(data), sheet),
        "'position' must be a non-empty",
        "'doubt' must be a non-empty",
        "'counterpoint.answer' must be a non-empty",
        "'points[1].claim' must be a non-empty",
        "'points[2].facts' must be a non-empty list",
    )


def test_r14_wrong_types_fail(sheet: dict) -> None:
    data = json.loads(fixture("advocate_valid.json"))
    data["points"] = "three points"
    data["counterpoint"] = "none"
    assert_fails(
        validate_advocate_output(json.dumps(data), sheet),
        "'points' must be a list",
        "'counterpoint' must be an object",
    )
    data = json.loads(fixture("judge_valid.json"))
    data["verdict"] = True
    data["reasons"][0]["facts"] = [1]
    assert_fails(
        validate_judge_output(json.dumps(data), sheet),
        "'verdict' is true",
        "must be a fact ID written as text",
    )


def test_r12_two_points_instead_of_three_fails(sheet: dict) -> None:
    assert_fails(
        validate_advocate_output(fixture("advocate_two_points.json"), sheet),
        "'points' must hold exactly 3 items, but it holds 2",
    )


def test_r13_one_reason_fails(sheet: dict) -> None:
    assert_fails(
        validate_judge_output(fixture("judge_one_reason.json"), sheet),
        "'reasons' must hold at least 2 items, but it holds 1",
    )


def test_r13_more_than_two_reasons_pass(sheet: dict) -> None:
    data = json.loads(fixture("judge_valid.json"))
    data["reasons"].append({"reason": "Placeholder reason three.", "facts": ["F1"]})
    parsed, problems = validate_judge_output(json.dumps(data), sheet)
    assert problems == []
    assert parsed == data


def test_r14_unknown_fact_id_f9_fails_for_advocate(sheet: dict) -> None:
    assert_fails(
        validate_advocate_output(fixture("advocate_unknown_fact.json"), sheet),
        "'points[2].facts' names 'F9'",
    )


def test_r14_unknown_fact_id_f9_fails_for_judge(sheet: dict) -> None:
    assert_fails(
        validate_judge_output(fixture("judge_unknown_fact.json"), sheet),
        "'reasons[1].facts' names 'F9'",
    )


def test_r14_only_fact_ids_count_as_fact_ids(sheet: dict) -> None:
    data = json.loads(fixture("advocate_valid.json"))
    data["points"][0]["facts"] = ["Q1", "E1"]
    assert_fails(validate_advocate_output(json.dumps(data), sheet), "names 'Q1'", "names 'E1'")


def test_r14_fact_ids_come_from_the_charge_sheet(sheet: dict) -> None:
    sheet["facts"] = sheet["facts"][:2]
    assert_fails(
        validate_advocate_output(fixture("advocate_valid.json"), sheet),
        "names 'F3'",
        "names 'F5'",
    )


def test_r14_closing_of_121_words_fails(sheet: dict) -> None:
    assert_fails(
        validate_advocate_output(fixture("advocate_closing_121.json"), sheet),
        "'closing' has 121 words. The limit is 120",
    )


def test_r14_closing_of_120_words_passes(sheet: dict) -> None:
    parsed, problems = validate_advocate_output(fixture("advocate_closing_120.json"), sheet)
    assert problems == []
    assert parsed is not None


def test_r14_verdict_in_wrong_case_fails(sheet: dict) -> None:
    assert_fails(
        validate_judge_output(fixture("judge_verdict_wrong_case.json"), sheet),
        "'verdict' is \"Justified\"",
        "two allowed verdicts",
    )


def test_r14_verdict_not_in_allowed_list_fails(sheet: dict) -> None:
    assert_fails(
        validate_judge_output(fixture("judge_verdict_not_allowed.json"), sheet),
        "'verdict' is \"GUILTY\"",
        "two allowed verdicts",
    )


def test_r24_the_verdict_problem_never_quotes_the_sheets_allowed_verdicts(sheet: dict) -> None:
    _, problems = validate_judge_output(fixture("judge_verdict_not_allowed.json"), sheet)
    joined = " ".join(problems)
    for verdict in sheet["allowed_verdicts"]:
        assert verdict not in joined


def test_r14_both_allowed_verdicts_pass(sheet: dict) -> None:
    for verdict in sheet["allowed_verdicts"]:
        data = json.loads(fixture("judge_valid.json"))
        data["verdict"] = verdict
        parsed, problems = validate_judge_output(json.dumps(data), sheet)
        assert problems == []
        assert parsed is not None
        assert parsed["verdict"] == verdict


def test_r14_verdicts_come_from_the_charge_sheet_not_from_the_code(sheet: dict) -> None:
    sheet["allowed_verdicts"] = ["GUILTY", "NOT GUILTY"]
    assert_fails(
        validate_judge_output(fixture("judge_valid.json"), sheet),
        "'verdict' is \"JUSTIFIED\"",
        "two allowed verdicts",
    )
    data = json.loads(fixture("judge_valid.json"))
    data["verdict"] = "NOT GUILTY"
    parsed, problems = validate_judge_output(json.dumps(data), sheet)
    assert problems == []
    assert parsed is not None


def test_r14_extra_fields_are_ignored(sheet: dict) -> None:
    data = json.loads(fixture("judge_valid.json"))
    data["extra"] = "not in the format"
    parsed, problems = validate_judge_output(json.dumps(data), sheet)
    assert problems == []
    assert parsed == data


def test_r14_all_problems_are_reported_together(sheet: dict) -> None:
    data = json.loads(fixture("judge_valid.json"))
    data["verdict"] = "Justified"
    data["reasons"] = data["reasons"][:1]
    data["reasons"][0]["facts"] = ["F9"]
    del data["doubt"]
    _, problems = validate_judge_output(json.dumps(data), sheet)
    assert len(problems) == 4


def test_r16_validator_never_edits_output_or_charge_sheet(sheet: dict) -> None:
    before = copy.deepcopy(sheet)
    padded = fixture("judge_valid.json").replace('"JUSTIFIED"', '"JUSTIFIED "')
    assert_fails(validate_judge_output(padded, sheet), "'verdict' is \"JUSTIFIED \"")
    assert sheet == before

    data = json.loads(fixture("judge_valid.json"))
    data["principle"] = "  Padded principle with spaces.  "
    parsed, problems = validate_judge_output(json.dumps(data), sheet)
    assert problems == []
    assert parsed == data
    assert parsed["principle"] == "  Padded principle with spaces.  "


def test_r17_no_parsed_output_is_returned_when_any_problem_exists(sheet: dict) -> None:
    for name in ("judge_verdict_wrong_case.json", "judge_one_reason.json", "judge_unknown_fact.json"):
        parsed, problems = validate_judge_output(fixture(name), sheet)
        assert problems
        assert parsed is None
    for name in ("advocate_closing_121.json", "advocate_two_points.json", "advocate_unknown_fact.json"):
        parsed, problems = validate_advocate_output(fixture(name), sheet)
        assert problems
        assert parsed is None
