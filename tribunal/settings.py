"""Settings of a trial and the participant-to-model mapping (R26, R29, R31 to R33).

Defaults, plus load_settings: every setting comes from the environment first,
then the secrets file, then a default. The API key is never kept on Settings;
when it comes from the file, load_settings puts it into os.environ, where
OpenRouterClient reads it (llm.py). The version decides one thing here: which
model plays each participant. Nothing else in the Tribunal reads the version
(R33).
"""

import math
import os
import tomllib
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from tribunal.charge import ADVOCATE_SLOTS, JUDGE_IDS

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SECRETS_PATH = REPO_ROOT / ".streamlit" / "secrets.toml"

ADVOCATE_IDS = tuple(ADVOCATE_SLOTS)
PARTICIPANT_IDS = (*ADVOCATE_IDS, *JUDGE_IDS)
VERSIONS = (1, 2)

# OpenRouter reasoning effort values (R35). "none" is rejected by some models,
# so the default is "low" and every call sends one of these.
REASONING_EFFORTS = ("none", "minimal", "low", "medium", "high")

SECRETS_KEYS = (
    "OPENROUTER_API_KEY",
    "MODEL_V1",
    "MODEL_V2_ADV_D1",
    "MODEL_V2_ADV_D2",
    "MODEL_V2_ADV_P1",
    "MODEL_V2_ADV_P2",
    "MODEL_V2_JDG_A",
    "MODEL_V2_JDG_B",
    "MODEL_V2_JDG_C",
    "TEMPERATURE_ADVOCATE",
    "TEMPERATURE_JUDGE",
    "MAX_RUN_COST_USD",
    "MAX_RUN_TOKENS",
    "TIMEOUT_SECONDS",
    "MAX_TOKENS",
    "JSON_MODE",
    "REASONING_EFFORT",
    "RATE_LIMIT_WAITS",
    "ACCESS_CODE",
    "LIVE_TRIALS_OPEN",
    "DAILY_LIVE_RUNS",
)


def role_of(participant_id: str) -> str:
    """Return 'advocate' or 'judge' for one of the seven participant IDs."""
    if participant_id in ADVOCATE_SLOTS:
        return "advocate"
    if participant_id in JUDGE_IDS:
        return "judge"
    raise ValueError(f"'{participant_id}' is not a participant ID.")


def _default_temperatures() -> dict[str, float]:
    return {"advocate": 0.7, "judge": 0.3}


@dataclass(frozen=True)
class Settings:
    """Everything a trial needs that is not the charge sheet.

    Model IDs are empty until configured (D1). repr never shows the API key or
    the access code: the key is never stored here, and the code is redacted.
    """

    version_1_model: str = ""
    version_2_models: Mapping[str, str] = field(default_factory=dict)
    temperatures: Mapping[str, float] = field(default_factory=_default_temperatures)
    timeout_seconds: float = 90.0
    max_tokens: int = 4000
    max_run_cost_usd: float = 0.10
    max_run_tokens: int = 150_000
    json_mode: bool = True
    reasoning_effort: str = "low"
    rate_limit_waits: tuple[float, float] = (10.0, 30.0)
    access_code: str = ""
    live_trials_open: bool = False
    daily_live_runs: int = 10

    def __repr__(self) -> str:
        public = {
            "version_1_model": self.version_1_model,
            "version_2_models": self.version_2_models,
            "temperatures": self.temperatures,
            "timeout_seconds": self.timeout_seconds,
            "max_tokens": self.max_tokens,
            "max_run_cost_usd": self.max_run_cost_usd,
            "max_run_tokens": self.max_run_tokens,
            "json_mode": self.json_mode,
            "reasoning_effort": self.reasoning_effort,
            "rate_limit_waits": self.rate_limit_waits,
            "live_trials_open": self.live_trials_open,
            "daily_live_runs": self.daily_live_runs,
        }
        body = ", ".join(f"{name}={value!r}" for name, value in public.items())
        code = "'***'" if self.access_code else "''"
        return f"Settings({body}, access_code={code})"

    def models_for(self, version: int) -> dict[str, str]:
        """The model of each of the seven participants. A participant without a model maps to an empty string."""
        if isinstance(version, bool) or version not in VERSIONS:
            raise ValueError(f"'{version}' is not a version. The versions are 1 and 2.")
        if version == 1:
            return {participant: self.version_1_model for participant in PARTICIPANT_IDS}
        return {participant: self.version_2_models.get(participant, "") for participant in PARTICIPANT_IDS}

    def temperature_for(self, participant_id: str) -> float:
        return self.temperatures[role_of(participant_id)]

    def check_version(self, version: int) -> list[str]:
        """Problems that forbid a trial in this version, in plain words. Empty means it may run (R32)."""
        if isinstance(version, bool) or version not in VERSIONS:
            return [f"'{version}' is not a version. The versions are 1 and 2."]
        if version == 1:
            model = self.version_1_model
            if not model.strip():
                return ["Version 1 has no model configured."]
            if model != model.strip():
                return [
                    f"Version 1 has the model '{model}', and it starts or ends with a space. "
                    "A model ID may not have leading or trailing spaces."
                ]
            return []
        problems: list[str] = []
        for unknown in sorted(set(self.version_2_models) - set(PARTICIPANT_IDS)):
            problems.append(f"Version 2 has a model for '{unknown}', which is not one of the seven participants.")
        users: dict[str, list[str]] = defaultdict(list)
        spellings: dict[str, list[str]] = defaultdict(list)
        for participant in PARTICIPANT_IDS:
            model = self.version_2_models.get(participant, "")
            if not isinstance(model, str) or not model.strip():
                problems.append(f"Version 2 has no model for {participant}.")
                continue
            if model != model.strip():
                problems.append(
                    f"Version 2 has the model '{model}' for {participant}, and it starts or ends with a space. "
                    "A model ID may not have leading or trailing spaces."
                )
            key = model.strip().casefold()
            users[key].append(participant)
            if model not in spellings[key]:
                spellings[key].append(model)
        for key, participants in users.items():
            if len(participants) <= 1:
                continue
            if len(spellings[key]) == 1:
                problems.append(
                    f"Version 2 uses the model '{spellings[key][0]}' for more than one participant "
                    f"({', '.join(participants)}). Each of the seven participants needs a different model."
                )
            else:
                names = " and ".join(f"'{m}'" for m in spellings[key])
                problems.append(
                    f"Version 2 uses the models {names} for more than one participant "
                    f"({', '.join(participants)}). Model IDs are compared without regard to case, "
                    "so each of the seven participants needs a different model."
                )
        return problems


# ---- Loading from the environment and the secrets file (R26) ---------------


def _model_v2_var(participant_id: str) -> str:
    """The setting name of a Version 2 model, e.g. ADV-D1 -> MODEL_V2_ADV_D1."""
    return "MODEL_V2_" + participant_id.replace("-", "_")


def _read_secrets(secrets_path: str | Path | None) -> dict:
    """The secrets table, or {} when the file is missing (R26, N1)."""
    path = Path(secrets_path) if secrets_path is not None else DEFAULT_SECRETS_PATH
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError:
        return {}
    except OSError as err:
        raise ValueError(f"The secrets file '{path}' could not be read: {err}.") from None
    except tomllib.TOMLDecodeError as err:
        raise ValueError(f"The secrets file '{path}' is not valid TOML: {err}.") from None


def _present(raw: object) -> bool:
    """False for None and for strings that are only whitespace."""
    if raw is None:
        return False
    return not (isinstance(raw, str) and not raw.strip())


def _parse_str(name: str, raw: object) -> str:
    if not isinstance(raw, str):
        raise ValueError(f"The setting '{name}' must be text, not {raw!r}.")
    return raw


def _parse_float(name: str, raw: object) -> float:
    try:
        return float(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError(f"The setting '{name}' must be a number, not {raw!r}.") from None


def _parse_int(name: str, raw: object) -> int:
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        raise ValueError(f"The setting '{name}' must be a whole number, not {raw!r}.") from None


def _parse_bool(name: str, raw: object) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no"}:
        return False
    raise ValueError(f"The setting '{name}' must be true or false, not {raw!r}.")


def _parse_reasoning_effort(name: str, raw: object) -> str:
    text = _parse_str(name, raw)
    if text not in REASONING_EFFORTS:
        raise ValueError(
            f"The setting '{name}' must be one of {', '.join(REASONING_EFFORTS)}, not {text!r}."
        )
    return text


def _parse_rate_limit_waits(name: str, raw: object) -> tuple[float, float]:
    text = _parse_str(name, raw)
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 2 or any(not part for part in parts):
        raise ValueError(
            f"The setting '{name}' must be two comma-separated numbers of seconds, not {text!r}."
        )
    values: list[float] = []
    for part in parts:
        try:
            seconds = float(part)
        except ValueError:
            raise ValueError(
                f"The setting '{name}' must be two comma-separated numbers of seconds, not {text!r}."
            ) from None
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError(
                f"The setting '{name}' must contain non-negative finite seconds, not {text!r}."
            )
        values.append(seconds)
    return values[0], values[1]


def load_settings(
    secrets_path: str | Path | None = None,
    secrets_table: Mapping[str, object] | None = None,
) -> Settings:
    """Every setting: environment first, then secrets_table, then the secrets file, defaults last (R26).

    secrets_path defaults to .streamlit/secrets.toml beside the repository
    root. A missing file contributes nothing. secrets_table lets the Streamlit
    app pass st.secrets on Community Cloud, where an environment variable's
    value may live only there. A value set in the environment to a non-empty
    string shadows both; a value in secrets_table shadows the file. When the API
    key comes from secrets_table or the file it is copied into os.environ,
    because OpenRouterClient reads it there. The key and the access code are
    never printed, logged or included in repr.
    """
    file_values = _read_secrets(secrets_path)
    app_values: Mapping[str, object] = secrets_table or {}
    env = os.environ

    def value(env_name: str, default: object) -> object:
        text = env.get(env_name, "")
        if text.strip():
            return text
        raw = app_values.get(env_name)
        if _present(raw):
            return raw
        raw = file_values.get(env_name)
        if _present(raw):
            return raw
        return default

    if not env.get("OPENROUTER_API_KEY", "").strip():
        key = app_values.get("OPENROUTER_API_KEY")
        if not _present(key):
            key = file_values.get("OPENROUTER_API_KEY")
        if _present(key):
            os.environ["OPENROUTER_API_KEY"] = _parse_str("OPENROUTER_API_KEY", key).strip()

    version_2_models = {
        participant: _parse_str(_model_v2_var(participant), value(_model_v2_var(participant), ""))
        for participant in PARTICIPANT_IDS
    }
    defaults = Settings()
    return Settings(
        version_1_model=_parse_str("MODEL_V1", value("MODEL_V1", "")),
        version_2_models=version_2_models,
        temperatures={
            "advocate": _parse_float("TEMPERATURE_ADVOCATE", value("TEMPERATURE_ADVOCATE", 0.7)),
            "judge": _parse_float("TEMPERATURE_JUDGE", value("TEMPERATURE_JUDGE", 0.3)),
        },
        timeout_seconds=_parse_float("TIMEOUT_SECONDS", value("TIMEOUT_SECONDS", defaults.timeout_seconds)),
        max_tokens=_parse_int("MAX_TOKENS", value("MAX_TOKENS", defaults.max_tokens)),
        max_run_cost_usd=_parse_float("MAX_RUN_COST_USD", value("MAX_RUN_COST_USD", defaults.max_run_cost_usd)),
        max_run_tokens=_parse_int("MAX_RUN_TOKENS", value("MAX_RUN_TOKENS", defaults.max_run_tokens)),
        json_mode=_parse_bool("JSON_MODE", value("JSON_MODE", defaults.json_mode)),
        reasoning_effort=_parse_reasoning_effort("REASONING_EFFORT", value("REASONING_EFFORT", defaults.reasoning_effort)),
        rate_limit_waits=_parse_rate_limit_waits("RATE_LIMIT_WAITS", value("RATE_LIMIT_WAITS", "10,30")),
        access_code=_parse_str("ACCESS_CODE", value("ACCESS_CODE", "")),
        live_trials_open=_parse_bool("LIVE_TRIALS_OPEN", value("LIVE_TRIALS_OPEN", defaults.live_trials_open)),
        daily_live_runs=_parse_int("DAILY_LIVE_RUNS", value("DAILY_LIVE_RUNS", defaults.daily_live_runs)),
    )
