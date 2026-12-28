"""R31, R32, R33: which model plays each participant. No network."""

import pytest

from pipeline_support import make_settings
from tribunal.settings import PARTICIPANT_IDS, Settings

SEVEN = ["ADV-D1", "ADV-D2", "ADV-P1", "ADV-P2", "JDG-A", "JDG-B", "JDG-C"]


def test_the_seven_participants_are_in_call_order() -> None:
    assert list(PARTICIPANT_IDS) == SEVEN


def test_r31_version_1_maps_every_participant_to_the_one_model() -> None:
    models = make_settings().models_for(1)
    assert list(models) == SEVEN
    assert set(models.values()) == {"vendor/solo"}


def test_r32_version_2_maps_every_participant_to_its_own_model() -> None:
    settings = make_settings()
    models = settings.models_for(2)
    assert models == dict(settings.version_2_models)
    assert len(set(models.values())) == 7


def test_r32_a_valid_version_2_setting_has_no_problems_and_so_has_version_1() -> None:
    assert make_settings().check_version(1) == []
    assert make_settings().check_version(2) == []


def test_r32_a_repeated_model_is_reported_with_the_participants_that_share_it() -> None:
    models = dict(make_settings().version_2_models)
    models["JDG-C"] = models["ADV-D1"]
    problems = make_settings(version_2_models=models).check_version(2)
    assert len(problems) == 1
    assert models["ADV-D1"] in problems[0] and "ADV-D1" in problems[0] and "JDG-C" in problems[0]


def test_r32_a_participant_without_a_model_is_reported() -> None:
    models = dict(make_settings().version_2_models)
    del models["JDG-B"]
    models["ADV-P1"] = "  "
    problems = make_settings(version_2_models=models).check_version(2)
    assert any("JDG-B" in p and "no model" in p for p in problems)
    assert any("ADV-P1" in p and "no model" in p for p in problems)


def test_r32_a_model_for_an_unknown_participant_is_reported() -> None:
    models = {**make_settings().version_2_models, "JDG-D": "vendor/extra"}
    assert any("JDG-D" in p for p in make_settings(version_2_models=models).check_version(2))


def test_r31_version_1_without_a_model_is_reported() -> None:
    assert any("no model" in p for p in make_settings(version_1_model="").check_version(1))


@pytest.mark.parametrize("version", [0, 3, "1", None, True])
def test_r34_an_unknown_version_is_reported_and_has_no_mapping(version) -> None:
    settings = make_settings()
    assert settings.check_version(version)
    with pytest.raises(ValueError):
        settings.models_for(version)


def test_defaults_name_no_model_so_a_trial_cannot_start_before_it_is_configured() -> None:
    settings = Settings()
    assert settings.check_version(1)
    assert len(settings.check_version(2)) == 7


def test_r29_defaults_for_limits_and_temperatures() -> None:
    settings = Settings()
    assert settings.max_run_cost_usd == 0.10
    assert settings.max_run_tokens == 150_000
    assert settings.timeout_seconds == 90
    assert settings.max_tokens == 2000
    assert settings.temperature_for("ADV-P2") == settings.temperatures["advocate"] == 0.7
    assert settings.temperature_for("JDG-A") == settings.temperatures["judge"] == 0.3
