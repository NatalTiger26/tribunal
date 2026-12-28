#!/usr/bin/env python3
"""Run one live trial and store its protocol (Turn 06: R22, R26, R28, R29, R31, R32, D3).

Live calls. I (the course owner) run it; the builder never does:

    uv run python scripts/live_run.py --version 1
    uv run python scripts/live_run.py --version 2

Clients are built by make_client_for from tribunal/pipeline.py, exactly like the
app builds them (R21, R34). The protocol lands in runs/reference/ named with the
local date and time, the case ID and the version (for example
2026-12-28-1415-trb-js-001-v1.json). A stored run is never overwritten.
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from tribunal.charge import load_charge_sheet
from tribunal.pipeline import make_client_for, run_trial
from tribunal.settings import load_settings

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE_DIR = REPO_ROOT / "runs" / "reference"
DEFAULT_CASE = REPO_ROOT / "case" / "trb-js-001.json"
MAX_ALLOWED_RUN_COST_USD = 0.50


def refusal_reasons(settings, version: int) -> list[str]:
    """Problems that stop the run before any call or any output (R29, R32)."""
    reasons: list[str] = []
    if settings.max_run_cost_usd > MAX_ALLOWED_RUN_COST_USD:
        reasons.append(
            f"MAX_RUN_COST_USD is ${settings.max_run_cost_usd:.2f}, above the "
            f"${MAX_ALLOWED_RUN_COST_USD:.2f} this script allows. Lower it before running live."
        )
    if not os.environ.get("OPENROUTER_API_KEY", "").strip():
        reasons.append(
            "OPENROUTER_API_KEY is not set. Put the real key in .streamlit/secrets.toml "
            "or the environment before running live."
        )
    reasons.extend(settings.check_version(version))
    return reasons


def run_stem(when: datetime, case_id: str, version: int) -> str:
    """The file stem of a stored run, e.g. 2026-12-28-1415-trb-js-001-v1."""
    return f"{when:%Y-%m-%d-%H%M}-{case_id.strip().lower()}-v{version}"


def output_paths(reference_dir: Path, when: datetime, case_id: str, version: int) -> tuple[Path, Path]:
    """The JSON and Markdown paths of a stored run."""
    stem = run_stem(when, case_id, version)
    return reference_dir / f"{stem}.json", reference_dir / f"{stem}.md"


def write_protocol(
    protocol, reference_dir: Path, when: datetime, case_id: str, version: int
) -> tuple[Path, Path]:
    """Write the JSON and Markdown exports. Refuses to overwrite an existing run (Turn 06)."""
    reference_dir.mkdir(parents=True, exist_ok=True)
    json_path, md_path = output_paths(reference_dir, when, case_id, version)
    if json_path.exists() or md_path.exists():
        raise FileExistsError(
            f"A run for {when:%Y-%m-%d-%H%M} of case {case_id} version {version} already exists "
            f"({json_path.name}). Refusing to overwrite a stored run."
        )
    json_path.write_text(protocol.to_json(), encoding="utf-8")
    md_path.write_text(protocol.to_markdown(), encoding="utf-8")
    return json_path, md_path


def participant_lines(protocol) -> list[str]:
    """One line per participant: model, status, attempts, latency, cost (R28)."""
    lines: list[str] = []
    for record in protocol.participants:
        attempts = len(record.attempts)
        latency = sum(attempt.latency_seconds for attempt in record.attempts)
        costs = [
            attempt.usage.cost
            for attempt in record.attempts
            if attempt.usage is not None and attempt.usage.cost is not None
        ]
        cost = f"${sum(costs):.6f}" if costs else "unknown"
        lines.append(
            f"{record.participant_id}: model={record.model or 'none'} status={record.status} "
            f"attempts={attempts} latency={latency:.3f}s cost={cost}"
        )
    return lines


def total_line(protocol) -> str:
    line = f"Total cost: ${protocol.total_cost:.6f}"
    if not protocol.cost_complete:
        line += " (some calls reported no cost)"
    return line


def _progress(participant_id: str, state: str) -> None:
    print(f"  {participant_id}: {state}", flush=True)


def main(
    argv: list[str] | None = None,
    output_dir: str | Path | None = None,
    when: datetime | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Run one live trial of the Tribunal (Turn 06).")
    parser.add_argument(
        "--version",
        type=int,
        choices=(1, 2),
        required=True,
        help="1: one model for all seven participants. 2: seven different models (R31, R32).",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    reasons = refusal_reasons(settings, args.version)
    if reasons:
        for reason in reasons:
            print(reason, file=sys.stderr)
        print("live_run.py refuses to start, and no model was called.", file=sys.stderr)
        return 1

    sheet = load_charge_sheet(DEFAULT_CASE)
    case_id = sheet.get("case_id", "unknown-case")
    when = when or datetime.now()
    reference_dir = Path(output_dir) if output_dir is not None else REFERENCE_DIR
    json_path, md_path = output_paths(reference_dir, when, case_id, args.version)
    if json_path.exists() or md_path.exists():
        print(
            f"A run for {when:%Y-%m-%d-%H%M} of case {case_id} version {args.version} already exists "
            f"({json_path.name}). Refusing to overwrite a stored run.",
            file=sys.stderr,
        )
        return 1

    client_for = make_client_for(settings, args.version)
    print(f"Running version {args.version} on case {case_id} ...")
    protocol = run_trial(sheet, args.version, client_for, settings, on_event=_progress)

    write_protocol(protocol, reference_dir, when, case_id, args.version)
    print()
    for line in participant_lines(protocol):
        print(line)
    print(total_line(protocol))
    print(f"Run status: {protocol.status}")
    print(f"Saved: {json_path}")
    print(f"Saved: {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
