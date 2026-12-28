"""R26: settings come from the environment, then the secrets file, then defaults. No network.

Every test passes load_settings an explicit path - a temporary file or a
missing path - never the real .streamlit/secrets.toml, so the real key is never
read and no test depends on the machine's environment.
"""

import os
from pathlib import Path

import pytest

from tribunal.settings import PARTICIPANT_IDS, SECRETS_KEYS, Settings, load_settings

REPO_ROOT = Path(__file__).resolve().parent.parent


def write_secrets(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "secrets.toml"
    path.write_text(text, encoding="utf-8")
    return path


def clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in SECRETS_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_r26_settings_load_from_the_environment(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("MODEL_V1", "env/solo")
    monkeypatch.setenv("MODEL_V2_JDG_A", "env/judge-a")
    monkeypatch.setenv("TEMPERATURE_ADVOCATE", "0.4")
    monkeypatch.setenv("MAX_RUN_COST_USD", "0.22")
    monkeypatch.setenv("JSON_MODE", "false")
    monkeypatch.setenv("ACCESS_CODE", "env-code")
    monkeypatch.setenv("DAILY_LIVE_RUNS", "3")
    loaded = load_settings(tmp_path / "missing.toml")
    assert loaded.version_1_model == "env/solo"
    assert loaded.version_2_models["JDG-A"] == "env/judge-a"
    assert loaded.temperatures["advocate"] == 0.4
    assert loaded.max_run_cost_usd == 0.22
    assert loaded.json_mode is False
    assert loaded.access_code == "env-code"
    assert loaded.daily_live_runs == 3


def test_r26_settings_load_from_a_secrets_file(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(
        tmp_path,
        "\n".join(
            [
                'MODEL_V1 = "file/solo"',
                'MODEL_V2_ADV_D1 = "file/d1"',
                "TEMPERATURE_JUDGE = 0.1",
                "JSON_MODE = false",
                'ACCESS_CODE = "file-code"',
                "DAILY_LIVE_RUNS = 4",
            ]
        ),
    )
    loaded = load_settings(path)
    assert loaded.version_1_model == "file/solo"
    assert loaded.version_2_models["ADV-D1"] == "file/d1"
    assert loaded.temperatures["judge"] == 0.1
    assert loaded.json_mode is False
    assert loaded.access_code == "file-code"
    assert loaded.daily_live_runs == 4


def test_r26_environment_wins_over_the_secrets_file(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("MODEL_V1", "env/solo")
    path = write_secrets(tmp_path, 'MODEL_V1 = "file/solo"\n')
    assert load_settings(path).version_1_model == "env/solo"


def test_r26_settings_load_from_st_secrets_when_missing_from_the_environment(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, 'MODEL_V1 = "file/solo"\nACCESS_CODE = "file-code"\n')
    loaded = load_settings(
        path,
        secrets_table={
            "MODEL_V1": "cloud/solo",
            "MODEL_V2_ADV_D1": "cloud/d1",
            "ACCESS_CODE": "cloud-code",
        },
    )
    assert loaded.version_1_model == "cloud/solo"
    assert loaded.version_2_models["ADV-D1"] == "cloud/d1"
    assert loaded.access_code == "cloud-code"


def test_r26_environment_wins_over_st_secrets(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("MODEL_V1", "env/solo")
    loaded = load_settings(
        tmp_path / "missing.toml",
        secrets_table={"MODEL_V1": "cloud/solo", "ACCESS_CODE": "cloud-code"},
    )
    assert loaded.version_1_model == "env/solo"
    assert loaded.access_code == "cloud-code"


def test_r26_a_key_from_st_secrets_reaches_os_environ(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    load_settings(tmp_path / "missing.toml", secrets_table={"OPENROUTER_API_KEY": "cloud-key-value"})
    assert os.environ["OPENROUTER_API_KEY"] == "cloud-key-value"


def test_r26_defaults_apply_when_nothing_is_set(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    loaded = load_settings(tmp_path / "missing.toml")
    assert loaded.version_1_model == ""
    assert set(loaded.version_2_models) == set(PARTICIPANT_IDS)
    assert all(model == "" for model in loaded.version_2_models.values())
    assert loaded.temperatures == {"advocate": 0.7, "judge": 0.3}
    assert loaded.timeout_seconds == 90.0
    assert loaded.max_tokens == 4000
    assert loaded.max_run_cost_usd == 0.10
    assert loaded.max_run_tokens == 150_000
    assert loaded.json_mode is True
    assert loaded.reasoning_effort == "low"
    assert loaded.access_code == ""
    assert loaded.daily_live_runs == 10


def test_r26_json_mode_defaults_to_true_so_a_forgotten_setting_fails_safe(monkeypatch, tmp_path) -> None:
    # Turn 03 rejects fenced output and JSON mode prevents it, so the default
    # must keep JSON mode on when neither the environment nor the file sets it.
    clear_env(monkeypatch)
    assert load_settings(tmp_path / "missing.toml").json_mode is True


def test_r26_a_key_from_the_file_reaches_os_environ(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, 'OPENROUTER_API_KEY = "file-key-value"\n')
    load_settings(path)
    assert os.environ["OPENROUTER_API_KEY"] == "file-key-value"


def test_r26_the_key_and_access_code_never_appear_in_repr(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "KEYMARKER-CONFIDENTIAL")
    path = write_secrets(tmp_path, 'ACCESS_CODE = "ACCESS-CODE-MARKER-CONFIDENTIAL"\n')
    text = repr(load_settings(path))
    assert "KEYMARKER-CONFIDENTIAL" not in text
    assert "ACCESS-CODE-MARKER-CONFIDENTIAL" not in text


def test_r26_repr_of_settings_redacts_the_access_code() -> None:
    text = repr(Settings(access_code="TOP-SECRET-ACCESS"))
    assert "TOP-SECRET-ACCESS" not in text


def test_r26_a_bad_setting_value_raises_and_names_the_key(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("MAX_RUN_TOKENS", "many")
    with pytest.raises(ValueError, match="MAX_RUN_TOKENS"):
        load_settings(tmp_path / "missing.toml")


def test_r26_model_ids_keep_their_spaces_so_check_version_can_refuse_them(monkeypatch, tmp_path) -> None:
    # Loading must not silently fix a model ID: R32 says spaces are refused.
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, 'MODEL_V1 = " vendor/solo "\n')
    loaded = load_settings(path)
    problems = loaded.check_version(1)
    assert problems
    assert any("space" in problem for problem in problems)


def test_r26_secrets_example_lists_every_key_without_a_real_value() -> None:
    text = (REPO_ROOT / "secrets.example.toml").read_text(encoding="utf-8")
    for key in SECRETS_KEYS:
        assert f"{key} =" in text, f"secrets.example.toml is missing the key {key}"
    assert "sk-" not in text, "secrets.example.toml must not contain anything key-like (N1)"


# ---- R35: reasoning effort --------------------------------------------------


def test_r35_reasoning_effort_loads_from_the_environment(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("REASONING_EFFORT", "high")
    assert load_settings(tmp_path / "missing.toml").reasoning_effort == "high"


def test_r35_reasoning_effort_loads_from_the_secrets_file(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, 'REASONING_EFFORT = "medium"\n')
    assert load_settings(path).reasoning_effort == "medium"


def test_r35_an_unknown_reasoning_effort_is_a_plain_error(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("REASONING_EFFORT", "urgent")
    with pytest.raises(ValueError, match="REASONING_EFFORT"):
        load_settings(tmp_path / "missing.toml")


def test_r35_secrets_example_sets_max_tokens_to_16000_and_reasoning_effort_low() -> None:
    text = (REPO_ROOT / "secrets.example.toml").read_text(encoding="utf-8")
    assert "MAX_TOKENS = 16000" in text
    assert "REASONING_EFFORT = \"low\"" in text


# ---- R36: rate-limit waits ---------------------------------------------------


def test_r36_rate_limit_waits_default_to_ten_and_thirty_seconds(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    assert load_settings(tmp_path / "missing.toml").rate_limit_waits == (10.0, 30.0)


def test_r36_rate_limit_waits_load_from_the_environment(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("RATE_LIMIT_WAITS", "2.5, 7")
    assert load_settings(tmp_path / "missing.toml").rate_limit_waits == (2.5, 7.0)


def test_r36_rate_limit_waits_load_from_a_secrets_file(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, 'RATE_LIMIT_WAITS = "1, 20"\n')
    assert load_settings(path).rate_limit_waits == (1.0, 20.0)


@pytest.mark.parametrize("value", ["10", "10,30,60", "10,soon", "-1,30", "nan,30", "inf,30", "10,"])
def test_r36_a_bad_rate_limit_waits_value_is_a_plain_error(monkeypatch, tmp_path, value) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("RATE_LIMIT_WAITS", value)
    with pytest.raises(ValueError, match="RATE_LIMIT_WAITS"):
        load_settings(tmp_path / "missing.toml")


def test_r36_secrets_example_sets_rate_limit_waits() -> None:
    text = (REPO_ROOT / "secrets.example.toml").read_text(encoding="utf-8")
    assert 'RATE_LIMIT_WAITS = "10,30"' in text


# ---- D3: open live trials ----------------------------------------------------


def test_d3_live_trials_open_defaults_to_false(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    assert load_settings(tmp_path / "missing.toml").live_trials_open is False


@pytest.mark.parametrize(("text", "expected"), [("true", True), ("false", False)])
def test_d3_live_trials_open_parses_true_and_false(monkeypatch, tmp_path, text, expected) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, f"LIVE_TRIALS_OPEN = {text}\n")
    assert load_settings(path).live_trials_open is expected


def test_d3_live_trials_open_follows_setting_precedence(monkeypatch, tmp_path) -> None:
    clear_env(monkeypatch)
    path = write_secrets(tmp_path, "LIVE_TRIALS_OPEN = false\n")
    loaded = load_settings(path, secrets_table={"LIVE_TRIALS_OPEN": "true"})
    assert loaded.live_trials_open is True
    monkeypatch.setenv("LIVE_TRIALS_OPEN", "false")
    loaded = load_settings(path, secrets_table={"LIVE_TRIALS_OPEN": "true"})
    assert loaded.live_trials_open is False


def test_d3_secrets_example_sets_live_trials_open_false() -> None:
    text = (REPO_ROOT / "secrets.example.toml").read_text(encoding="utf-8")
    assert "LIVE_TRIALS_OPEN = false" in text
