"""Streamlit interface for the Tribunal (SPEC section 7, R17 to R22, R30, R32 to R34).

This file only draws. Screen data and decisions come from tribunal/view.py;
a live trial runs through tribunal/pipeline.py and every model call through
tribunal/llm.py. No live model call happens without an approved start click.
"""

import streamlit as st

from tribunal import view
from tribunal.charge import ChargeSheetError, load_charge_sheet, validate_charge_sheet
from tribunal.pipeline import make_client_for, run_trial
from tribunal.settings import PARTICIPANT_IDS, Settings, load_settings

DEFAULT_SHEET_PATH = view.REPO_ROOT / "case" / "trb-js-001.json"
LIVE_TRIAL_TIME_NOTE = "A trial usually takes a few minutes, and up to about 20 minutes when a provider is busy."
KEEP_PAGE_OPEN_NOTE = (
    "Keep this page open and do not change anything on it until the trial finishes. "
    "Changing an input stops the trial."
)
LIVE_TRIALS_OPEN_NOTE = (
    "Live trials are open. Each trial costs the author about a cent, "
    "so please run only what you need."
)


@st.cache_resource
def _live_run_store() -> dict:
    """In-memory live-run counter, shared across sessions; resets on restart and on a new UTC date (R30, D3)."""
    return {"date": "", "runs": 0}


def _load_app_settings() -> tuple[Settings, list[str]]:
    secrets_table: dict[str, object] = {}
    try:
        secrets_table = dict(st.secrets)
    except Exception:
        secrets_table = {}
    try:
        return load_settings(secrets_table=secrets_table), []
    except ValueError as err:
        return Settings(), [str(err)]


def _load_default_sheet() -> tuple[dict | None, list[str]]:
    try:
        sheet = load_charge_sheet(DEFAULT_SHEET_PATH)
    except ChargeSheetError as err:
        return None, [str(err)]
    problems = validate_charge_sheet(sheet)
    if problems:
        return None, problems
    return sheet, []


def _sheet_for_upload(uploaded) -> tuple[dict | None, list[str]]:
    if uploaded is None:
        return _load_default_sheet()
    try:
        text = uploaded.getvalue().decode("utf-8")
    except UnicodeDecodeError:
        return None, ["The uploaded file is not valid UTF-8 text."]
    return view.parse_charge_sheet_text(text)


def _render_attempts(panel: dict) -> None:
    attempts = panel.get("attempts") or []
    with st.expander("Prompt and raw text"):
        if not attempts:
            st.markdown("No call was made for this participant.")
            return
        for attempt in attempts:
            st.markdown(f"**Attempt {attempt['number']}**")
            usage = attempt.get("usage")
            if usage is None:
                st.markdown("**Cost:** not reported")
                st.markdown("**Tokens:** not reported")
            else:
                cost = "not reported" if usage.get("cost") is None else f"${usage['cost']:.6f}"
                st.markdown(f"**Cost:** {cost}")
                st.markdown(
                    f"**Tokens:** {usage['prompt_tokens']} prompt, {usage['completion_tokens']} completion"
                )
            st.markdown(f"**Latency:** {attempt['latency_seconds']:.3f} seconds")
            for message in attempt["prompts"]:
                st.markdown(f"Prompt ({message['role']}):")
                st.code(message["content"], language="text")
            if attempt["raw_text"] is not None:
                st.markdown(f"**{attempt['raw_label']}**")
                st.code(attempt["raw_text"], language="text")
            else:
                st.markdown("Raw response: none, the call produced no text.")
            if attempt["error"]:
                st.markdown(f"Call error: {attempt['error']}")
            if attempt["problems"]:
                st.markdown("Validation: FAILED")
                for problem in attempt["problems"]:
                    st.markdown(f"- {problem}")
            elif attempt["error"] is None:
                st.markdown("Validation: passed")


def _render_judge_panel(panel: dict) -> None:
    with st.container(border=True):
        st.markdown(f"#### {panel['panel_title']}")
        st.markdown(f"**Participant:** {panel['participant_id']}")
        st.markdown(f"**Model:** {panel['model'] or 'none configured'}")
        st.caption(panel["notice"])
        if panel["status"] == "done":
            st.markdown(f"**Verdict:** {panel.get('verdict')}")
            st.markdown(f"**Principle:** {panel.get('principle')}")
            st.markdown("**Reasons:**")
            for reason in panel.get("reasons") or []:
                facts = ", ".join(reason.get("facts") or [])
                st.markdown(f"- {reason.get('reason')} (facts: {facts})")
            objection = panel.get("objection") or {}
            st.markdown("**Objection:**")
            st.markdown(f"- Objection: {objection.get('objection')}")
            st.markdown(f"- Answer: {objection.get('answer')}")
            st.markdown(f"**Doubt:** {panel.get('doubt')}")
        elif panel["status"] == "failed":
            st.error("FAILED")
            st.markdown(f"**Reason:** {panel.get('reason') or 'No reason recorded.'}")
            st.markdown("No verdict is shown for this failed judge.")
        else:
            st.info("Not run")
            if panel.get("reason"):
                st.markdown(f"**Reason:** {panel['reason']}")
            st.markdown("No verdict is shown because this judge did not rule.")
        _render_attempts(panel)


def _render_advocate_panel(panel: dict) -> None:
    with st.container(border=True):
        title = panel["participant_id"] + (f" — {panel['name']}" if panel.get("name") else "")
        st.markdown(f"#### {title}")
        st.markdown(f"**Model:** {panel['model'] or 'none configured'}")
        if panel["status"] == "done":
            st.markdown(f"**Position:** {panel.get('position')}")
            st.markdown("**Points:**")
            for point in panel.get("points") or []:
                facts = ", ".join(point.get("facts") or [])
                st.markdown(f"- {point.get('claim')} (facts: {facts})")
            counterpoint = panel.get("counterpoint") or {}
            st.markdown("**Counterpoint:**")
            st.markdown(f"- Objection: {counterpoint.get('objection')}")
            st.markdown(f"- Answer: {counterpoint.get('answer')}")
            st.markdown(f"**Doubt:** {panel.get('doubt')}")
            st.markdown(f"**Closing:** {panel.get('closing')}")
        elif panel["status"] == "failed":
            st.error("FAILED")
            st.markdown(f"**Reason:** {panel.get('reason') or 'No reason recorded.'}")
            st.markdown("No argument is shown for this failed advocate.")
        else:
            st.info("Not run")
            if panel.get("reason"):
                st.markdown(f"**Reason:** {panel['reason']}")
        _render_attempts(panel)


def _render_protocol(protocol, context: str) -> None:
    screen = view.build_view(protocol)
    st.markdown(f"### {screen['version_label']}")
    st.markdown(f"**Run status: {screen['status']}**")
    incomplete_note = "" if screen["cost_complete"] else " (incomplete: at least one call reported no cost)"
    st.markdown(f"**Total cost:** ${screen['total_cost']:.6f}{incomplete_note}")
    if screen["failure_reason"]:
        if screen["status"] == "failed":
            st.error(screen["failure_reason"])
        else:
            st.warning(screen["failure_reason"])
    st.markdown(f"**Question:** {screen['question']}")
    st.markdown("#### Judges")
    judge_columns = st.columns(3)
    for panel, column in zip(screen["judges"], judge_columns):
        with column:
            _render_judge_panel(panel)
    st.markdown("#### Advocates")
    for group in screen["advocates"]:
        st.markdown(f"##### {group['title']}")
        advocate_columns = st.columns(2)
        for panel, column in zip(group["panels"], advocate_columns):
            with column:
                _render_advocate_panel(panel)
    st.markdown("#### Download")
    st.download_button(
        "Download protocol as JSON",
        data=protocol.to_json(),
        file_name=f"tribunal-{protocol.run_id}.json",
        mime="application/json",
        key=f"download-json-{context}-{protocol.run_id}",
    )
    st.download_button(
        "Download protocol as Markdown",
        data=protocol.to_markdown(),
        file_name=f"tribunal-{protocol.run_id}.md",
        mime="text/markdown",
        key=f"download-md-{context}-{protocol.run_id}",
    )


def _render_stored_tab(version: int, tab) -> None:
    with tab:
        stored = view.load_newest_stored_run(version)
        if stored is None:
            st.info(view.NO_TRIAL_TEXT)
            return
        st.markdown(f"**{view.stored_run_label(stored)}**")
        _render_protocol(stored, context=f"stored-v{version}")


def _render_progress(version: int, settings: Settings, sheet: dict):
    models = settings.models_for(version)
    states = {participant: "not started" for participant in PARTICIPANT_IDS}
    placeholders = {}

    def panel_line(participant: str) -> str:
        model = models.get(participant, "") or "none configured"
        return f"**{participant}** — model: `{model}`  \nState: **{states[participant]}**"

    def update(participant: str) -> None:
        placeholders[participant].markdown(panel_line(participant))

    def on_event(participant: str, state: str) -> None:
        states[participant] = state
        update(participant)

    st.markdown("#### Judges")
    judge_columns = st.columns(3)
    for panel_id, column in zip(("JDG-A", "JDG-B", "JDG-C"), judge_columns):
        with column:
            placeholders[panel_id] = st.empty()
            update(panel_id)
    st.markdown("#### Advocates")
    side_columns = st.columns(2)
    sides = (("Defence", ("ADV-D1", "ADV-D2")), ("Prosecution", ("ADV-P1", "ADV-P2")))
    for (title, slots), column in zip(sides, side_columns):
        with column:
            st.markdown(f"##### {title}")
            for slot in slots:
                placeholders[slot] = st.empty()
                update(slot)
    client_for = make_client_for(settings, version)
    protocol = run_trial(sheet, version, client_for, settings, on_event=on_event)
    st.session_state["live_protocol"] = protocol


def main() -> None:
    st.set_page_config(page_title="Tribunal", layout="wide")
    st.title("Tribunal")

    settings, setting_problems = _load_app_settings()
    store = _live_run_store()
    today = view.current_utc_date()
    runs_used = view.runs_used_on(store, today)

    live_protocol = st.session_state.get("live_protocol")
    if live_protocol is not None:
        st.header("Live result")
        st.markdown(f"**{view.live_result_label(live_protocol)}**")
        _render_protocol(live_protocol, context="live")

    st.header("Stored reference runs")
    tabs = st.tabs([label for _, label in view.VERSION_OPTIONS])
    for (version, _label), tab in zip(view.VERSION_OPTIONS, tabs):
        _render_stored_tab(version, tab)

    st.header("Charge sheet")
    uploaded = st.file_uploader("Upload a charge sheet (JSON)", type=["json"])
    sheet, sheet_problems = _sheet_for_upload(uploaded)
    if sheet is not None:
        st.markdown(f"**Question:** {sheet['question']}")
        with st.expander("Charge sheet", expanded=True):
            st.json(sheet)
    else:
        st.error("The charge sheet is not valid. No trial can start.")
        for problem in sheet_problems:
            st.markdown(f"- {problem}")

    st.header("Live trial")
    st.info(LIVE_TRIAL_TIME_NOTE)
    chosen_label = st.radio(
        "Choose the version for a live trial",
        options=[label for _, label in view.VERSION_OPTIONS],
        key="version_choice",
    )
    version = next(v for v, label in view.VERSION_OPTIONS if label == chosen_label)
    if settings.live_trials_open:
        st.info(LIVE_TRIALS_OPEN_NOTE)
        entered_code = ""
    else:
        entered_code = st.text_input("Access code", type="password", key="access_code_entry")

    problems = list(setting_problems)
    if sheet is None:
        problems.append("The charge sheet is not valid, so no trial can start.")
    problems += view.live_trial_problems(settings, version, entered_code, runs_used, today)
    for problem in problems:
        st.markdown(f"- {problem}")
    can_start = not problems
    start_clicked = st.button("Start live trial", disabled=not can_start, key="start_live_trial")

    if start_clicked and sheet is not None:
        blockers = list(setting_problems)
        blockers += view.live_trial_problems(settings, version, entered_code, runs_used, today)
        if blockers:
            st.error("The live trial was not started. " + " ".join(blockers))
        else:
            view.record_live_run(store, today)
            note_column, keep_column = st.columns(2)
            with note_column:
                st.info(LIVE_TRIAL_TIME_NOTE)
            with keep_column:
                st.warning(KEEP_PAGE_OPEN_NOTE)
            _render_progress(version, settings, sheet)
            st.rerun()


main()
