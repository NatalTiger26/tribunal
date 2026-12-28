"""R22, R26, R28, R29, R32: live_run.py logic, with FakeClient only, no network.

The script's own network is never touched: load_settings and make_client_for are
monkeypatched, and every participant call goes through FakeClient.
"""

from datetime import datetime
from pathlib import Path

import pytest

from pipeline_support import good_responses, make_settings
from script_support import load_script
from tribunal.llm import FakeClient
from tribunal.protocol import Protocol

WHEN = datetime(2026, 12, 28, 14, 15)


@pytest.fixture
def live_run():
    return load_script("live_run")


def _forbidden_factory(bursts: list[int]):
    def forbidden(settings, version):
        bursts.append(version)
        raise AssertionError("a client was built despite a refusal")

    return forbidden


def test_r22_run_stem_names_the_file_with_date_time_case_and_version(live_run) -> None:
    assert live_run.run_stem(WHEN, "TRB-JS-001", 1) == "2026-12-28-1415-trb-js-001-v1"


def test_r29_live_run_refuses_a_cost_cap_above_50_cents_before_any_call(
    live_run, monkeypatch, tmp_path, capsys
) -> None:
    bursts: list[int] = []
    monkeypatch.setattr(live_run, "load_settings", lambda: make_settings(max_run_cost_usd=0.60))
    monkeypatch.setattr(live_run, "make_client_for", _forbidden_factory(bursts))
    assert live_run.main(["--version", "1"], output_dir=tmp_path, when=WHEN) == 1
    assert bursts == []
    assert list(tmp_path.iterdir()) == []
    assert "0.50" in capsys.readouterr().err


def test_r32_live_run_refuses_a_repeated_model_before_any_call(
    live_run, monkeypatch, tmp_path, capsys
) -> None:
    models = dict(make_settings().version_2_models)
    models["JDG-C"] = models["ADV-D1"]
    bursts: list[int] = []
    monkeypatch.setattr(live_run, "load_settings", lambda: make_settings(version_2_models=models))
    monkeypatch.setattr(live_run, "make_client_for", _forbidden_factory(bursts))
    assert live_run.main(["--version", "2"], output_dir=tmp_path, when=WHEN) == 1
    assert bursts == []
    assert list(tmp_path.iterdir()) == []
    assert "more than one participant" in capsys.readouterr().err


def test_r26_live_run_refuses_when_the_key_is_missing(live_run, monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(live_run, "load_settings", lambda: make_settings())
    assert live_run.main(["--version", "1"], output_dir=tmp_path, when=WHEN) == 1
    assert list(tmp_path.iterdir()) == []
    assert "OPENROUTER_API_KEY" in capsys.readouterr().err


def test_r22_live_run_writes_json_and_markdown_with_a_timestamped_name(
    live_run, monkeypatch, tmp_path, capsys
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    settings = make_settings()
    fake = FakeClient(good_responses())
    monkeypatch.setattr(live_run, "load_settings", lambda: settings)
    monkeypatch.setattr(live_run, "make_client_for", lambda settings_, version: lambda participant: fake)
    assert live_run.main(["--version", "1"], output_dir=tmp_path, when=WHEN) == 0

    json_path = tmp_path / "2026-12-28-1415-trb-js-001-v1.json"
    md_path = tmp_path / "2026-12-28-1415-trb-js-001-v1.md"
    assert json_path.exists() and md_path.exists()
    assert json_path.read_text(encoding="utf-8").lstrip().startswith("{")
    assert md_path.read_text(encoding="utf-8").lstrip().startswith("# Tribunal protocol")

    protocol = Protocol.from_json(json_path.read_text(encoding="utf-8"))
    assert protocol.status == "completed"
    assert protocol.version == 1

    out, _ = capsys.readouterr()
    for participant in ("ADV-D1", "ADV-D2", "ADV-P1", "ADV-P2", "JDG-A", "JDG-B", "JDG-C"):
        assert any(line.startswith(participant + ":") for line in out.splitlines())
    assert "Total cost" in out


def test_r22_live_run_refuses_to_overwrite_an_existing_run(
    live_run, monkeypatch, tmp_path, capsys
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    existing = tmp_path / "2026-12-28-1415-trb-js-001-v1.json"
    existing.write_text("old", encoding="utf-8")
    bursts: list[int] = []
    monkeypatch.setattr(live_run, "load_settings", lambda: make_settings())
    monkeypatch.setattr(live_run, "make_client_for", _forbidden_factory(bursts))
    assert live_run.main(["--version", "1"], output_dir=tmp_path, when=WHEN) == 1
    assert bursts == []
    assert existing.read_text(encoding="utf-8") == "old"
    assert "Refusing to overwrite" in capsys.readouterr().err


def _stub_protocol() -> Protocol:
    return Protocol(
        run_id="r",
        version=1,
        timestamp_utc="t",
        git_commit="g",
        prompt_file_hashes={},
        temperatures={},
        argument_order=[],
        charge_sheet={"case_id": "TRB-JS-001"},
        participants=[],
    )


def test_r22_write_protocol_refuses_to_overwrite(live_run, tmp_path) -> None:
    reference = tmp_path / "reference"
    reference.mkdir()
    kept = reference / "2026-12-28-1415-trb-js-001-v1.json"
    kept.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        live_run.write_protocol(_stub_protocol(), reference, WHEN, "TRB-JS-001", 1)
    assert kept.read_text(encoding="utf-8") == "keep"
    assert not (reference / "2026-12-28-1415-trb-js-001-v1.md").exists()
