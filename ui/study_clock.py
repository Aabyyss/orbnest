"""
The tracked study clock: a Streamlit component that *is* the timer.

The session itself lives in SQLite (`study_settings.active_session`). The clock
never keeps its own authoritative countdown — it paints the session Python
gives it and posts user intents back as a component value. Python applies the
intent, so starting, finishing, extending, cancelling, auto-logging and
resuming after a refresh all flow through one place.
"""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from services.study_service import (
    clear_active_session,
    extend_tracked_session,
    finish_tracked_session,
    get_active_session,
    get_chime_enabled,
    get_custom_presets,
    start_tracked_session,
)

_COMPONENT_DIR = Path(__file__).resolve().parent.parent / "components" / "study_clock"
_clock_component = components.declare_component("study_clock", path=str(_COMPONENT_DIR))

# clock mode -> stored session type (the ledger's vocabulary)
CLOCK_SESSION_TYPES = {
    "pomodoro": "Pomodoro",
    "shortBreak": "Short Break",
    "longBreak": "Long Break",
    "deepWork": "Deep Work",
    "custom": "Custom Timer",
    "stopwatch": "Deep Work",
}

SESSION_TYPE_MODES = {
    "Pomodoro": "pomodoro",
    "Short Break": "shortBreak",
    "Long Break": "longBreak",
    "Deep Work": "deepWork",
    "Custom Timer": "custom",
}


def build_clock_config(partner_profile: dict, avatar_svg: str, initial_minutes: int = 25) -> dict:
    """Everything the clock needs that does not change while a session runs."""
    short_name = partner_profile["name"].split(" the ")[0]
    emoji = partner_profile["emoji"]
    return {
        "initial_minutes": int(initial_minutes),
        "chime": get_chime_enabled(),
        "custom_presets": get_custom_presets(),
        "partner": {
            "name": short_name,
            "emoji": emoji,
            "avatar_svg": avatar_svg,
            "accent": partner_profile["accent"],
            "quotes": partner_profile["quotes"],
            "break_quotes": partner_profile["break_quotes"],
            "done_quotes": [
                f"That was a brilliant block! {emoji} I am so proud of you.",
                "Session complete! Take a sip of water and log your minutes. 💧",
                "Beautiful focus. One more round whenever you are ready!",
            ],
        },
    }


def build_clock_snapshot(active: dict | None, subject: str, rounds: int = 0) -> dict:
    """The live session, shaped for the frontend (times come from the DB clock)."""
    if active is None:
        return {
            "status": "idle",
            "mode": "pomodoro",
            "planned_minutes": 0,
            "elapsed_seconds": 0,
            "remaining_seconds": 0,
            "started_at": None,
            "subject": subject,
            "session_type": None,
            "rounds": int(rounds or 0),
        }

    mode = "stopwatch" if active["planned_minutes"] == 0 else SESSION_TYPE_MODES.get(active["session_type"], "pomodoro")
    return {
        "status": "running",
        "mode": mode,
        "planned_minutes": active["planned_minutes"],
        "elapsed_seconds": active["elapsed_seconds"],
        "remaining_seconds": active["remaining_seconds"],
        "started_at": active["started_at"],
        "subject": active["subject"],
        "session_type": active["session_type"],
        "rounds": int(rounds or 0),
    }


def handle_clock_action(value, subject: str, partner_species: str) -> bool:
    """
    Applies one clock intent. Returns True when state changed (caller reruns).

    Streamlit replays the last component value on every following rerun, so each
    intent carries a unique id and is applied exactly once.
    """
    if not isinstance(value, dict):
        return False

    action_id = str(value.get("id") or "")
    if not action_id or st.session_state.get("study_clock_action_id") == action_id:
        return False
    st.session_state["study_clock_action_id"] = action_id

    action = value.get("action")

    if action == "start":
        mode = str(value.get("mode") or "pomodoro")
        minutes = int(value.get("minutes") or 0)
        planned = 0 if mode == "stopwatch" else max(1, min(240, minutes))
        start_tracked_session(subject, planned, CLOCK_SESSION_TYPES.get(mode, "Pomodoro"), partner_species)
        if planned:
            st.toast(f"Tracking {planned} min of {subject} — the clock logs it when it finishes.", icon="🎬")
        else:
            st.toast(f"Open session started for {subject} — finish it whenever you are done.", icon="⏳")
        return True

    if action == "finish":
        result = finish_tracked_session()
        if result:
            st.toast(f"Logged {result['minutes']} min of {result['subject']}. Beautiful work!", icon="✅")
        return True

    if action == "cancel":
        clear_active_session()
        st.toast("Session discarded — nothing was logged.", icon="🗑️")
        return True

    if action == "extend":
        extra = int(value.get("minutes") or 5)
        extended = extend_tracked_session(extra)
        if extended:
            st.toast(f"Added {extra} min — {extended['planned_minutes']} min planned.", icon="⏱️")
        return bool(extended)

    return False


def render_clock_stage(
    subject_choices: list[str],
    partner_profile: dict,
    avatar_svg: str,
    partner_species: str,
    rounds: int = 0,
) -> None:
    """
    Renders the clock stage. While a session runs the fragment ticks once a
    second, which both re-syncs the clock and auto-logs a finished session.
    """
    config = build_clock_config(partner_profile, avatar_svg)
    active_now = get_active_session()

    @st.fragment(run_every=1 if active_now else None)
    def _stage() -> None:
        active = get_active_session()

        if active and active["is_complete"]:
            result = finish_tracked_session(completed=True)
            if result:
                st.toast(f"Logged {result['minutes']} min of {result['subject']}. Beautiful work!", icon="✅")
            st.rerun(scope="app")
            return

        subject = st.selectbox(
            "🎯 Subject for this session",
            subject_choices,
            key="clock_subject",
            disabled=active is not None,
            help="The clock starts, finishes and logs this subject for you.",
        )
        snapshot = build_clock_snapshot(active, subject, rounds)
        value = _clock_component(snapshot=snapshot, config=config, key="study_clock", default=None)
        if handle_clock_action(value, subject, partner_species):
            st.rerun(scope="app")

    _stage()
