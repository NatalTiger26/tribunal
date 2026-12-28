"""Settings of a trial and the participant-to-model mapping (R26, R29, R31 to R33).

Defaults only. Loading from the environment comes in a later turn. The version
decides one thing here: which model plays each participant. Nothing else in the
Tribunal reads the version (R33).
"""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field

from tribunal.charge import ADVOCATE_SLOTS, JUDGE_IDS

ADVOCATE_IDS = tuple(ADVOCATE_SLOTS)
PARTICIPANT_IDS = (*ADVOCATE_IDS, *JUDGE_IDS)
VERSIONS = (1, 2)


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
    """Everything a trial needs that is not the charge sheet. Model IDs are empty until configured (D1)."""

    version_1_model: str = ""
    version_2_models: Mapping[str, str] = field(default_factory=dict)
    temperatures: Mapping[str, float] = field(default_factory=_default_temperatures)
    timeout_seconds: float = 90.0
    max_tokens: int = 2000
    max_run_cost_usd: float = 0.10
    max_run_tokens: int = 150_000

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
