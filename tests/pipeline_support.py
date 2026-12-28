"""Shared helpers for the pipeline, protocol and settings tests. FakeClient only, no network."""

import copy
import dataclasses
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

from tribunal.charge import load_charge_sheet
from tribunal.llm import FakeClient, Message
from tribunal.pipeline import run_trial
from tribunal.protocol import Protocol
from tribunal.roles import BEGIN_MARKER, END_MARKER
from tribunal.settings import PARTICIPANT_IDS, Settings

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "tests" / "fixtures"
ADVOCATES = ["ADV-D1", "ADV-D2", "ADV-P1", "ADV-P2"]
JUDGES = ["JDG-A", "JDG-B", "JDG-C"]
BLOCK = re.compile(re.escape(BEGIN_MARKER) + r"([^\n]*?)>>>\n.*?\n" + re.escape(END_MARKER) + r"\1>>>", re.DOTALL)


def marker(participant_id: str) -> str:
    return f"MARKER-{participant_id}-UNIQUE"


def load_sheet() -> dict:
    return copy.deepcopy(load_charge_sheet(REPO_ROOT / "case" / "trb-js-001.json"))


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _with(data: dict, overrides: dict) -> str:
    for key, value in overrides.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    return json.dumps(data)


def advocate_output(slot: str, **overrides: object) -> str:
    """A valid advocate output carrying the slot's marker. An override of None removes that field."""
    data = _fixture("advocate_valid.json")
    data["position"] = marker(slot)
    return _with(data, overrides)


def judge_output(judge_id: str, **overrides: object) -> str:
    """A valid judge output carrying the judge's marker. An override of None removes that field."""
    data = _fixture("judge_valid.json")
    data["principle"] = marker(judge_id)
    return _with(data, overrides)


def good_responses() -> list[str]:
    """Seven valid outputs, in call order."""
    return [advocate_output(slot) for slot in ADVOCATES] + [judge_output(judge) for judge in JUDGES]


def make_settings(**overrides: object) -> Settings:
    settings = Settings(
        version_1_model="vendor/solo",
        version_2_models={pid: f"vendor/model-{n}" for n, pid in enumerate(PARTICIPANT_IDS, start=1)},
    )
    return dataclasses.replace(settings, **overrides)


@dataclass
class Call:
    participant_id: str
    model: str
    messages: list[Message]

    @property
    def text(self) -> str:
        return "\n".join(message["content"] for message in self.messages)


class _Tagged:
    def __init__(self, recorder: "Recorder", participant_id: str, model: str) -> None:
        self._recorder = recorder
        self._participant_id = participant_id
        self._model = model

    def complete(self, messages: list[Message]):
        self._recorder.calls.append(Call(self._participant_id, self._model, copy.deepcopy(messages)))
        return self._recorder.fake.complete(messages)


class Recorder:
    """Hands out one tagged client per participant, all sharing one FakeClient, and logs every call."""

    def __init__(self, fake: FakeClient, models: dict[str, str]) -> None:
        self.fake = fake
        self.models = models
        self.calls: list[Call] = []
        self.requested: list[str] = []

    def client_for(self, participant_id: str) -> _Tagged:
        self.requested.append(participant_id)
        return _Tagged(self, participant_id, self.models[participant_id])

    def calls_of(self, participant_id: str) -> list[Call]:
        return [call for call in self.calls if call.participant_id == participant_id]


def run(
    version: int = 1,
    responses: list[str] | None = None,
    *,
    settings: Settings | None = None,
    sheet: dict | None = None,
    usages: list | None = None,
    raise_on: dict | None = None,
    finish_reasons: list | None = None,
    on_event=None,
    sleep=time.sleep,
) -> tuple[Protocol, Recorder]:
    settings = settings or make_settings()
    fake = FakeClient(
        good_responses() if responses is None else responses,
        usages=usages,
        raise_on=raise_on,
        finish_reasons=finish_reasons,
    )
    models = {pid: "" for pid in PARTICIPANT_IDS}
    if not settings.check_version(version):
        models = settings.models_for(version)
    recorder = Recorder(fake, models)
    protocol = run_trial(
        sheet if sheet is not None else load_sheet(),
        version,
        recorder.client_for,
        settings,
        on_event,
        sleep=sleep,
    )
    return protocol, recorder


def without_blocks(text: str) -> str:
    return BLOCK.sub("", text)
