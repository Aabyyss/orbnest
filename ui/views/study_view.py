"""
Study Time Tracker & Digital Focus Partner View
Features a big luxury clock with the companion living inside it, Pomodoro &
deep work timers, cute study companions (Rabbit, Fox, Koala, AI Robot),
subject analytics, a companion bond board, and a persistent session ledger.
"""

import random
from datetime import date, datetime, timedelta

import streamlit as st

from ui.components import render_header, render_metric_card
from ui.study_clock import render_clock_stage
from services.study_service import (
    log_study_session,
    get_study_sessions,
    delete_study_session,
    get_study_metrics,
    set_daily_goal_minutes,
    set_study_target,
    delete_study_target,
    get_pace_summary,
    get_pace_streak,
    get_goal_pace_gap,
    get_saved_partner,
    save_partner,
    get_saved_partner_name,
    save_partner_name,
    get_chime_enabled,
    set_chime_enabled,
    get_custom_presets,
    save_custom_preset,
    delete_custom_preset,
    get_bond,
    get_hourly_focus,
    get_best_focus_hour,
    get_neglected_subjects,
    attach_document,
    get_session_document_map,
    get_document_review_prompt,
    export_sessions_csv,
    get_partner_profile,
    PARTNER_PROFILES,
    normalize_partner_name,
    get_companion_mood,
    get_unlocked_outfits,
    get_active_outfit,
    set_active_outfit,
    AMBIENT_TRACKS,
)
from services.document_service import get_all_documents
from services.task_service import get_open_tasks_for_focus
from config.settings import STUDY_PARTNERS, STUDY_BREAK_SESSION_TYPES, DEFAULT_STUDY_SUBJECTS


# --------------------------------------------------------------------------- #
# Partner illustrations
# --------------------------------------------------------------------------- #

def get_partner_svg(partner_name: str) -> str:
    """Returns a standalone, crisp, scalable SVG illustration for the chosen digital partner."""
    key = normalize_partner_name(partner_name)

    if key == "Rabbit":
        return """
        <svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" width="160" height="160" class="partner-svg">
          <ellipse cx="75" cy="55" rx="14" ry="42" fill="#ffffff" stroke="#fbcfe8" stroke-width="3" transform="rotate(-12 75 55)"/>
          <ellipse cx="75" cy="55" rx="7" ry="30" fill="#f472b6" opacity="0.6" transform="rotate(-12 75 55)"/>
          <ellipse cx="125" cy="55" rx="14" ry="42" fill="#ffffff" stroke="#fbcfe8" stroke-width="3" transform="rotate(12 125 55)"/>
          <ellipse cx="125" cy="55" rx="7" ry="30" fill="#f472b6" opacity="0.6" transform="rotate(12 125 55)"/>
          <ellipse cx="100" cy="155" rx="42" ry="32" fill="#ffffff" stroke="#fce7f3" stroke-width="3"/>
          <ellipse cx="100" cy="158" rx="26" ry="20" fill="#fff5f7"/>
          <circle cx="100" cy="110" r="44" fill="#ffffff" stroke="#fbcfe8" stroke-width="3"/>
          <circle cx="76" cy="122" r="9" fill="#fbcfe8" opacity="0.7"/>
          <circle cx="124" cy="122" r="9" fill="#fbcfe8" opacity="0.7"/>
          <ellipse cx="82" cy="108" rx="4.5" ry="6.5" fill="#1c1712"/>
          <circle cx="80.5" cy="106" r="2" fill="#ffffff"/>
          <ellipse cx="118" cy="108" rx="4.5" ry="6.5" fill="#1c1712"/>
          <circle cx="116.5" cy="106" r="2" fill="#ffffff"/>
          <polygon points="100,116 96,120 104,120" fill="#f472b6"/>
          <path d="M 96 122 Q 100 125 104 122" stroke="#1c1712" stroke-width="1.8" fill="none" stroke-linecap="round"/>
          <rect x="85" y="145" width="30" height="20" rx="3" fill="#e67a1e" stroke="#c96510" stroke-width="1.5"/>
          <line x1="100" y1="145" x2="100" y2="165" stroke="#ffffff" stroke-width="1.5"/>
          <path d="M 78 152 Q 86 148 90 155" stroke="#ffffff" stroke-width="6" stroke-linecap="round"/>
          <path d="M 122 152 Q 114 148 110 155" stroke="#ffffff" stroke-width="6" stroke-linecap="round"/>
        </svg>
        """

    if key == "Fox":
        return """
        <svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" width="160" height="160" class="partner-svg">
          <path d="M 130 140 C 175 140 185 105 160 90 C 145 80 135 110 120 125 Z" fill="#e67a1e"/>
          <path d="M 160 90 C 168 95 165 102 150 105 Z" fill="#ffffff"/>
          <ellipse cx="100" cy="155" rx="38" ry="30" fill="#e67a1e"/>
          <ellipse cx="100" cy="158" rx="22" ry="20" fill="#ffffff"/>
          <polygon points="62,105 60,42 95,85" fill="#e67a1e"/>
          <polygon points="65,95 65,52 88,85" fill="#1c1712"/>
          <polygon points="68,90 68,58 84,82" fill="#fed7aa"/>
          <polygon points="138,105 140,42 105,85" fill="#e67a1e"/>
          <polygon points="135,95 135,52 112,85" fill="#1c1712"/>
          <polygon points="132,90 132,58 116,82" fill="#fed7aa"/>
          <path d="M 58 105 C 58 75 142 75 142 105 C 142 135 100 148 100 148 C 100 148 58 135 58 105 Z" fill="#e67a1e"/>
          <path d="M 58 108 C 72 108 85 125 100 148 C 65 142 58 122 58 108 Z" fill="#ffffff"/>
          <path d="M 142 108 C 128 108 115 125 100 148 C 135 142 142 122 142 108 Z" fill="#ffffff"/>
          <circle cx="82" cy="108" r="12" fill="none" stroke="#1c1712" stroke-width="2.5"/>
          <circle cx="118" cy="108" r="12" fill="none" stroke="#1c1712" stroke-width="2.5"/>
          <line x1="94" y1="108" x2="106" y2="108" stroke="#1c1712" stroke-width="2.5"/>
          <circle cx="82" cy="108" r="4.5" fill="#1c1712"/>
          <circle cx="80.5" cy="106.5" r="1.5" fill="#ffffff"/>
          <circle cx="118" cy="108" r="4.5" fill="#1c1712"/>
          <circle cx="116.5" cy="106.5" r="1.5" fill="#ffffff"/>
          <ellipse cx="100" cy="144" rx="4.5" ry="3.5" fill="#1c1712"/>
        </svg>
        """

    if key == "Koala":
        return """
        <svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" width="160" height="160" class="partner-svg">
          <circle cx="58" cy="80" r="28" fill="#94a3b8"/>
          <circle cx="58" cy="80" r="18" fill="#f1f5f9"/>
          <circle cx="142" cy="80" r="28" fill="#94a3b8"/>
          <circle cx="142" cy="80" r="18" fill="#f1f5f9"/>
          <ellipse cx="100" cy="155" rx="38" ry="30" fill="#94a3b8"/>
          <ellipse cx="100" cy="156" rx="24" ry="20" fill="#f1f5f9"/>
          <circle cx="100" cy="112" r="42" fill="#94a3b8"/>
          <path d="M 76 108 Q 83 103 90 108" stroke="#1c1712" stroke-width="2.5" fill="none" stroke-linecap="round"/>
          <path d="M 110 108 Q 117 103 124 108" stroke="#1c1712" stroke-width="2.5" fill="none" stroke-linecap="round"/>
          <circle cx="72" cy="120" r="7" fill="#fed7aa" opacity="0.6"/>
          <circle cx="128" cy="120" r="7" fill="#fed7aa" opacity="0.6"/>
          <path d="M 92 110 C 92 102 108 102 108 110 C 108 126 92 126 92 110 Z" fill="#1c1712"/>
          <ellipse cx="98" cy="112" rx="2" ry="4" fill="#64748b" opacity="0.5"/>
          <path d="M 120 155 Q 135 140 148 142" stroke="#15803d" stroke-width="2.5" fill="none"/>
          <ellipse cx="138" cy="138" rx="8" ry="4" fill="#22c55e" transform="rotate(-30 138 138)"/>
          <ellipse cx="148" cy="142" rx="7" ry="3.5" fill="#16a34a" transform="rotate(10 148 142)"/>
        </svg>
        """

    # AI Robot
    return """
    <svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg" width="160" height="160" class="partner-svg">
      <line x1="100" y1="58" x2="100" y2="40" stroke="#e67a1e" stroke-width="3" stroke-linecap="round"/>
      <circle cx="100" cy="38" r="6" fill="#e67a1e"/>
      <circle cx="100" cy="38" r="9" stroke="#fed7aa" stroke-width="1.5" fill="none" opacity="0.8"/>
      <rect x="48" y="94" width="8" height="24" rx="4" fill="#e67a1e"/>
      <rect x="144" y="94" width="8" height="24" rx="4" fill="#e67a1e"/>
      <rect x="68" y="142" width="64" height="38" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2.5"/>
      <circle cx="100" cy="158" r="8" fill="#e67a1e" opacity="0.9"/>
      <circle cx="100" cy="158" r="4" fill="#ffffff"/>
      <rect x="54" y="64" width="92" height="74" rx="20" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2.5"/>
      <rect x="64" y="74" width="72" height="46" rx="12" fill="#1c1712"/>
      <path d="M 74 94 Q 82 86 90 94" stroke="#e67a1e" stroke-width="3.5" fill="none" stroke-linecap="round"/>
      <path d="M 110 94 Q 118 86 126 94" stroke="#e67a1e" stroke-width="3.5" fill="none" stroke-linecap="round"/>
      <polygon points="100,68 97,73 100,73 99,76 103,71 100,71" fill="#e67a1e"/>
    </svg>
    """


# --------------------------------------------------------------------------- #
# The big clock (companion lives inside it)
# --------------------------------------------------------------------------- #

# --------------------------------------------------------------------------- #
# Small themed visual helpers
# --------------------------------------------------------------------------- #

def _render_week_trend(trends: dict[str, int]) -> None:
    """Renders a cream-themed CSS bar chart of the last 7 days of focus time."""
    max_minutes = max(trends.values()) if trends else 0
    today_iso = date.today().isoformat()
    bars = []

    for d_str, minutes in trends.items():
        pct = int((minutes / max_minutes) * 100) if max_minutes else 0
        height = max(6, pct)
        is_today = d_str == today_iso
        label = datetime.strptime(d_str, "%Y-%m-%d").strftime("%a")
        bar_bg = "linear-gradient(180deg, #b79bf2, #8f6fd6)" if is_today else "linear-gradient(180deg, #ddd0f8, #c3b0ef)"
        bars.append(
            '<div style="flex: 1; text-align: center;">'
            f'<div style="font-size: 0.66rem; font-weight: 800; color: #8a7a67; margin-bottom: 4px;">{minutes}m</div>'
            '<div style="height: 96px; display: flex; align-items: flex-end;">'
            f'<div style="width: 100%; height: {height}%; background: {bar_bg}; border-radius: 8px 8px 3px 3px; box-shadow: 0 2px 6px rgba(230,122,30,0.18);"></div>'
            "</div>"
            f'<div style="font-size: 0.72rem; font-weight: {"850" if is_today else "700"}; color: {"#c96510" if is_today else "#4a3e33"}; margin-top: 7px;">{label}</div>'
            "</div>"
        )

    st.markdown(
        f'<div class="cmd-card" style="padding: 18px 20px 14px 20px;">'
        f'<div style="display: flex; align-items: flex-end; gap: 9px; height: 138px;">'
        f'{"".join(bars)}'
        f'</div></div>',
        unsafe_allow_html=True,
    )


def _render_partner_bond_board(partner_breakdown: dict[str, int], total_minutes: int) -> None:
    """Renders how much focused time each companion has shared with the user."""
    if not partner_breakdown:
        st.caption("No companion history yet. Finish a session to start building your bond.")
        return

    for species, minutes in partner_breakdown.items():
        profile = get_partner_profile(species)
        share = minutes / max(1, total_minutes)
        st.markdown(
            f"""
            <div style="display: flex; align-items: center; gap: 12px; padding: 10px 14px; margin-bottom: 8px; background: #ffffff; border: 1.5px solid #eae3d7; border-left: 4px solid {profile['accent']}; border-radius: 12px;">
                <div style="font-size: 1.3rem;">{profile['emoji']}</div>
                <div style="flex: 1;">
                    <div style="display: flex; justify-content: space-between; font-size: 0.84rem; font-weight: 800; color: #1c1712;">
                        <span>{profile['name']}</span>
                        <span style="color: {profile['accent']};">{minutes} min</span>
                    </div>
                    <div style="height: 6px; background: #f1ece4; border-radius: 99px; margin-top: 6px; overflow: hidden;">
                        <div style="width: {int(share * 100)}%; height: 100%; background: {profile['accent']}; border-radius: 99px;"></div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _format_minutes(total_minutes: int) -> str:
    """Formats a minute count as '2h 15m' / '45m'."""
    minutes = max(0, int(total_minutes))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours}h {mins}m"
    if hours:
        return f"{hours}h"
    return f"{mins}m"


def _render_deadline_pace(subject_choices: list[str]) -> None:
    """Deadline targets: are you on pace, and what must you average per day?"""
    summary = get_pace_summary()
    today = date.today()

    if summary["subject_count"]:
        headline = (
            "on pace"
            if summary["on_pace"]
            else f"{_format_minutes(summary['behind_minutes'])} behind"
        )
        accent = "#2e7d5b" if summary["on_pace"] else "#c96548"
        nearest = summary["subjects"][0]
        nearest_iso = summary["nearest_target_date"]
        nearest_label = datetime.strptime(nearest_iso, "%Y-%m-%d").strftime("%b %d")
        days_left = summary["nearest_days_left"]
        deadline_text = (
            f"{nearest_label} · {days_left} day(s) left"
            if days_left >= 0
            else f"deadline passed ({nearest_label})"
        )

        forecast_bits = []
        if nearest.get("forecast_finish"):
            finish_label = datetime.strptime(nearest["forecast_finish"], "%Y-%m-%d").strftime("%b %d")
            late_days = nearest.get("days_late") or 0
            forecast_bits.append(
                f"At your recent rate you'd finish {finish_label} · "
                + (f"{late_days} day(s) late" if late_days > 0 else "on time")
            )
        else:
            forecast_bits.append("No focus logged in the last 14 days, so there is no rate to project yet")

        pace_streak = get_pace_streak()
        if pace_streak["streak"]:
            forecast_bits.append(f"🔥 {pace_streak['streak']} day(s) on pace")

        st.markdown(
            f'<div class="cmd-card" style="padding: 18px 22px; border-left: 4px solid {accent} !important; margin-bottom: 8px;">'
            '<div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px;">'
            f'<div><div style="font-weight: 800; color: #1c1712;">⏳ Deadline Pace · {summary["subject_count"]} subject(s)</div>'
            f'<div style="font-size: 0.8rem; color: #726556; margin-top: 3px;">Nearest target {deadline_text} · '
            f'{_format_minutes(summary["total_studied_minutes"])} of {_format_minutes(summary["total_estimated_minutes"])} logged</div>'
            f'<div style="font-size: 0.8rem; color: #4a3e33; margin-top: 4px;">{" · ".join(forecast_bits)}</div></div>'
            f'<div style="text-align: right;"><div style="font-size: 1.3rem; font-weight: 850; color: #1c1712;">'
            f'{_format_minutes(summary["required_per_day"])}/day</div>'
            f'<div style="font-size: 0.78rem; font-weight: 750; color: {accent};">{headline}</div></div>'
            '</div></div>',
            unsafe_allow_html=True,
        )

        # Your flat goal and your deadlines can disagree — reconcile them here
        gap = get_goal_pace_gap()
        if gap["has_targets"] and gap["gap_minutes"] > 0:
            gap_col, gap_btn = st.columns([2.7, 1.3])
            with gap_col:
                st.caption(
                    f"Your daily goal is {_format_minutes(gap['goal_minutes'])}/day, but your deadlines need "
                    f"{_format_minutes(gap['required_per_day'])}/day — a {_format_minutes(gap['gap_minutes'])} gap."
                )
            with gap_btn:
                if st.button(
                    f"Set goal to {_format_minutes(gap['suggested_goal'])}/day",
                    key="pace_goal_sync",
                    use_container_width=True,
                ):
                    set_daily_goal_minutes(gap["suggested_goal"])
                    st.toast("Daily goal aligned with your deadlines.", icon="🎯")
                    st.rerun()

    with st.expander("🎯 Subject Deadlines & Pace", expanded=bool(summary["subject_count"])):
        st.caption(
            "Give a subject a finish date and the total hours it still needs. "
            "The tracker compares your logged focus time with the pace required to finish on time."
        )

        target_subject_col, target_date_col, target_hours_col, target_btn_col = st.columns([1.5, 1.0, 0.9, 0.9])
        with target_subject_col:
            target_subject = st.selectbox("Target subject", subject_choices, key="target_subject")
        with target_date_col:
            target_date = st.date_input("Finish by", value=today + timedelta(days=30), key="target_date")
        with target_hours_col:
            target_hours = st.number_input(
                "Hours needed", min_value=0.5, max_value=500.0, value=10.0, step=0.5, key="target_hours"
            )
        with target_btn_col:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("💾 Save Target", key="target_save_btn", use_container_width=True):
                try:
                    saved = set_study_target(target_subject, target_date.isoformat(), float(target_hours))
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.toast(
                        f"{saved['subject']}: {_format_minutes(saved['estimated_minutes'])} by {saved['target_date']}.",
                        icon="🎯",
                    )
                    st.rerun()

        targets = summary["subjects"]
        if not targets:
            st.caption("No deadlines yet — add one above and the pace maths starts immediately.")

        for target in targets:
            row_left, row_right = st.columns([3.2, 0.8])
            with row_left:
                days_label = (
                    f"{target['days_left']} days left"
                    if target["days_left"] >= 0
                    else f"{-target['days_left']} days overdue"
                )
                st.markdown(f"**{target['subject']}** — due {target['target_date']} · {days_label}")
                st.progress(target["progress"])
                if target["overdue"]:
                    status = f"⏰ overdue · {_format_minutes(target['remaining_minutes'])} still needed"
                elif target["on_pace"]:
                    status = "✅ on pace"
                else:
                    status = f"⚠️ {_format_minutes(target['behind_minutes'])} behind pace"
                st.caption(
                    f"{_format_minutes(target['studied_minutes'])} of {_format_minutes(target['estimated_minutes'])} logged · "
                    f"needs {_format_minutes(target['required_per_day'])}/day over {target['days_to_work']} day(s) · {status}"
                )

                # Achievability + finish projection at your recent rate
                feasibility_ui = {
                    "achievable": ("✅", "#2e7d5b", "Achievable"),
                    "stretch": ("🟡", "#a8761a", "Stretch"),
                    "unlikely": ("🔴", "#c96548", "Unlikely"),
                    "missed": ("⏰", "#c96548", "Missed"),
                    "done": ("🏁", "#2e7d5b", "Complete"),
                }
                icon, chip_color, chip_label = feasibility_ui.get(
                    target["feasibility"], ("•", "#726556", "Unknown")
                )
                if target.get("forecast_finish"):
                    finish_label = datetime.strptime(target["forecast_finish"], "%Y-%m-%d").strftime("%b %d")
                    late_days = target.get("days_late") or 0
                    projection = (
                        f"Projected finish <b>{finish_label}</b> · "
                        + (f"<b>{late_days} day(s) late</b>" if late_days > 0 else "on time")
                    )
                else:
                    projection = "No recent sessions on this subject — add one to project a finish date"
                st.markdown(
                    f'<div style="font-size: 0.78rem; color: #4a3e33; margin: 2px 0 4px 0;">'
                    f'<span style="color: {chip_color}; font-weight: 800;">{icon} {chip_label}</span> · '
                    f'{target["feasibility_note"]}<br>{projection}</div>',
                    unsafe_allow_html=True,
                )
            with row_right:
                if st.button("🗑️", key=f"target_del_{target['subject']}", help="Remove this deadline"):
                    delete_study_target(target["subject"])
                    st.rerun()


# --------------------------------------------------------------------------- #
# Main view
# --------------------------------------------------------------------------- #

def render_study_view() -> None:
    """Renders the comprehensive Study Time Tracker & Digital Partner view."""
    # 1. Partner Selection Session State (persisted across restarts)
    if "selected_study_partner" not in st.session_state:
        st.session_state["selected_study_partner"] = get_saved_partner()
    if "partner_quote_index" not in st.session_state:
        st.session_state["partner_quote_index"] = 0
    if "companion_custom_name" not in st.session_state:
        st.session_state["companion_custom_name"] = get_saved_partner_name()

    current_partner = st.session_state["selected_study_partner"]
    partner_profile = get_partner_profile(current_partner, custom_name=st.session_state["companion_custom_name"])
    partner_species = partner_profile["species"]

    # 2. Executive KPI Cards
    metrics = get_study_metrics()
    goal_minutes = metrics["daily_goal_minutes"]
    today_progress_pct = int(round(metrics["goal_progress"] * 100))

    # Recently studied subjects float to the top of every subject picker
    recent_sessions = get_study_sessions(limit=60)
    recent_subjects = list(dict.fromkeys(s["subject"] for s in recent_sessions))
    today_iso = date.today().isoformat()
    focus_rounds = len(
        [
            s
            for s in recent_sessions
            if s["date"] == today_iso and s["session_type"] not in STUDY_BREAK_SESSION_TYPES
        ]
    )
    subject_choices = list(dict.fromkeys(recent_subjects + DEFAULT_STUDY_SUBJECTS))
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card(
            "Today's Focus",
            f"{metrics['today_minutes']} min",
            subtext=(
                f"Goal reached · {goal_minutes} min"
                if metrics["today_goal_met"]
                else f"{today_progress_pct}% of {goal_minutes} min goal"
            ),
            color="amber",
        )
    with c2:
        render_metric_card(
            "Total Focus Time",
            f"{metrics['total_hours']} hrs",
            subtext=f"{metrics['total_sessions']} total sessions",
            color="sky",
        )
    with c3:
        render_metric_card(
            "Goal Streak",
            f"🔥 {metrics['current_streak']} Days",
            subtext=f"{goal_minutes} min/day target",
            color="emerald",
        )
    with c4:
        render_metric_card(
            "Top Subject",
            metrics["top_subject"][:16],
            subtext="Most Studied Area",
            color="violet",
        )

    # 2b. Daily goal editor (streak is measured against this target)
    with st.expander(f"🎯 Daily Focus Goal — {goal_minutes} min/day", expanded=False):
        st.caption(
            "Your streak counts consecutive days that reach this target. "
            "Break sessions are saved for completeness but never count as focus time. "
            "Changes apply from today on — past days keep the goal they were studied under."
        )
        goal_input_col, goal_btn_col = st.columns([2.2, 1.0])
        with goal_input_col:
            goal_input = st.number_input(
                "Target focus minutes per day",
                min_value=5,
                max_value=600,
                value=int(goal_minutes),
                step=5,
                key="study_daily_goal_input",
            )
        with goal_btn_col:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("💾 Save Goal", key="study_goal_save_btn", use_container_width=True):
                saved_goal = set_daily_goal_minutes(int(goal_input))
                st.toast(f"Daily focus goal set to {saved_goal} minutes.", icon="🎯")
                st.rerun()

        st.progress(metrics["goal_progress"])
        if metrics["today_goal_met"]:
            st.caption(f"✅ Today: {metrics['today_minutes']} min — goal reached ({goal_minutes} min target).")
        else:
            st.caption(
                f"Today: {metrics['today_minutes']} / {goal_minutes} min — "
                f"{metrics['minutes_to_goal']} min to go."
            )

    # 2c. Session preferences: completion chime + custom clock presets
    with st.expander("🎛️ Session Preferences", expanded=False):
        chime_value = st.toggle(
            "Chime when a timer finishes",
            value=get_chime_enabled(),
            key="study_chime_toggle",
            help="Turn off for silent focus in libraries or shared rooms.",
        )
        if chime_value != get_chime_enabled():
            set_chime_enabled(chime_value)
            st.rerun()

        st.caption("Save your own timer presets — they appear in the clock's preset bar.")
        preset_label_col, preset_min_col, preset_btn_col = st.columns([1.4, 0.8, 1.0])
        with preset_label_col:
            preset_label = st.text_input(
                "Preset name", placeholder="e.g. Thesis Sprint", key="preset_label_input"
            )
        with preset_min_col:
            preset_minutes = st.number_input(
                "Preset minutes", min_value=5, max_value=240, value=40, step=5, key="preset_min_input"
            )
        with preset_btn_col:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("➕ Save Preset", key="preset_save_btn", use_container_width=True):
                save_custom_preset(preset_label, int(preset_minutes))
                st.toast("Preset saved to your clock.", icon="⭐")
                st.rerun()

        saved_presets = get_custom_presets()
        if saved_presets:
            for preset in saved_presets:
                preset_row, preset_del = st.columns([3.4, 0.6])
                with preset_row:
                    st.caption(f"⭐ {preset['label']} — {preset['minutes']} min")
                with preset_del:
                    if st.button("🗑️", key=f"preset_del_{preset['label']}"):
                        delete_custom_preset(preset["label"])
                        st.rerun()
        else:
            st.caption("No custom presets yet.")

    # 2c. Subject deadlines: pace and the per-day average needed to finish in time
    _render_deadline_pace(subject_choices)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 3. Main Stage: Big Clock (with companion) + Partner Studio
    clock_col, partner_col = st.columns([1.7, 1.0])

    with clock_col:
        st.markdown("### 🕰️ The Executive Study Clock")

        # Ambient Focus Soundscapes Player
        with st.container():
            st.markdown(
                """
                <div style="background: linear-gradient(135deg, rgba(255, 255, 255, 0.95), rgba(246, 241, 255, 0.95)); border: 1.5px solid #ded3f8; border-radius: 14px; padding: 10px 16px; margin-bottom: 12px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
                    <div style="font-weight: 850; font-size: 0.88rem; color: #432b7b;">
                        🎧 Ambient Focus Soundscapes
                    </div>
                    <div style="font-size: 0.80rem; color: #726556;">
                        Immersive lo-fi, rain, forest &amp; white noise streams
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            amb_col1, amb_col2 = st.columns([0.55, 0.45])
            with amb_col1:
                ambient_labels = ["🔇 Mute / Silence"] + [f"{t['icon']} {t['name']}" for t in AMBIENT_TRACKS]
                chosen_amb = st.selectbox("Select Soundscape", options=ambient_labels, key="sel_ambient_audio", label_visibility="collapsed")
            with amb_col2:
                if chosen_amb != "🔇 Mute / Silence":
                    t_match = next((t for t in AMBIENT_TRACKS if f"{t['icon']} {t['name']}" == chosen_amb), None)
                    if t_match:
                        st.markdown(
                            f"""
                            <audio controls loop autoplay style="height: 38px; width: 100%;">
                                <source src="{t_match['url']}" type="audio/mpeg">
                            </audio>
                            """,
                            unsafe_allow_html=True,
                        )

        render_clock_stage(
            subject_choices=subject_choices,
            partner_profile=partner_profile,
            avatar_svg=get_partner_svg(partner_profile["species"]),
            partner_species=partner_species,
            rounds=focus_rounds,
        )

    with partner_col:
        st.markdown("### 🐾 Choose Your Digital Partner")

        # Custom naming for digital companion (default: "Nova")
        companion_name_input = st.text_input(
            "🏷️ Companion Name (Default: Nova)",
            value=st.session_state.get("companion_custom_name", "Nova"),
            placeholder="Nova",
            help="Name your digital companion whatever you like! Default is Nova.",
            key="input_companion_custom_name",
        )
        if companion_name_input.strip() and companion_name_input.strip() != st.session_state.get("companion_custom_name", "Nova"):
            clean_name = companion_name_input.strip()
            save_partner_name(clean_name)
            st.session_state["companion_custom_name"] = clean_name
            st.rerun()

        bond = get_bond(partner_species)

        # Partner selector cards (2 x 2)
        partner_cols = st.columns(2)
        for idx, option in enumerate(STUDY_PARTNERS):
            species = normalize_partner_name(option)
            option_profile = PARTNER_PROFILES[species]
            is_selected = (species == partner_species)
            with partner_cols[idx % 2]:
                if st.button(
                    f"{option_profile['emoji']} {species}",
                    key=f"study_partner_btn_{species}",
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                ):
                    st.session_state["selected_study_partner"] = option
                    st.session_state["partner_quote_index"] = 0
                    save_partner(species)
                    st.rerun()

        quotes = partner_profile["quotes"]
        quote = quotes[st.session_state["partner_quote_index"] % len(quotes)]
        today_together = metrics["partner_today"].get(partner_species, 0)

        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 18px 20px; margin-top: 10px; border-left: 5px solid {partner_profile['accent']} !important;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 10px;">
                    <div>
                        <div style="font-size: 1.05rem; font-weight: 850; color: #1c1712;">{partner_profile['name']}</div>
                        <div style="font-size: 0.76rem; font-weight: 700; color: #726556; margin-top: 2px;">{partner_profile['badge']}</div>
                    </div>
                    <span class="badge" style="background: #fdf1f8; color: {partner_profile['accent']}; border: 1.5px solid #f3c4dc; font-weight: 800;">● Active</span>
                </div>
                <div style="font-size: 0.83rem; color: #4a3e33; line-height: 1.5; margin-top: 10px;">
                    {partner_profile['bio']}
                </div>
                <div style="background: #f7f4ee; border: 1.5px solid #eae3d7; border-radius: 14px; padding: 12px 14px; margin-top: 14px;">
                    <div style="font-size: 0.68rem; font-weight: 850; text-transform: uppercase; color: {partner_profile['accent']}; letter-spacing: 0.07em; margin-bottom: 4px;">
                        💬 {partner_profile['emoji']} {partner_profile['name'].split(' the ')[0]} says
                    </div>
                    <div style="font-size: 0.86rem; color: #1c1712; font-weight: 650; line-height: 1.45;">
                        "{quote}"
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; margin-top: 14px; padding-top: 12px; border-top: 1px dashed #e0d6c7; font-size: 0.78rem;">
                    <span style="color: #726556; font-weight: 700;">Together today</span>
                    <span style="color: #1c1712; font-weight: 850;">{today_together} min</span>
                </div>
                <div style="margin-top: 10px; padding-top: 10px; border-top: 1px dashed #e0d6c7;">
                    <div style="display: flex; justify-content: space-between; font-size: 0.78rem;">
                        <span style="color: #726556; font-weight: 700;">Bond Level {bond['level']}</span>
                        <span style="color: {partner_profile['accent']}; font-weight: 850;">{bond['minutes']} min together</span>
                    </div>
                    <div style="height: 7px; background: #f1ece4; border-radius: 99px; margin-top: 6px; overflow: hidden;">
                        <div style="width: {int(bond['progress'] * 100)}%; height: 100%; background: {partner_profile['accent']}; border-radius: 99px;"></div>
                    </div>
                    <div style="font-size: 0.72rem; color: #8a7a67; font-weight: 650; margin-top: 5px;">
                        {bond['minutes_to_next']} min of focus together to reach Level {bond['level'] + 1}
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            f"💬 Ask {partner_profile['name'].split(' the ')[0]} for a pep talk",
            key="study_pep_talk_btn",
            use_container_width=True,
        ):
            st.session_state["partner_quote_index"] = random.randrange(len(quotes))
            st.rerun()

        # Companion Reactive Emotional Mood
        mood_info = get_companion_mood(partner_profile["name"])
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, rgba(255, 255, 255, 0.95), rgba(248, 240, 255, 0.95)); border: 1.5px solid #ded3f8; border-radius: 14px; padding: 12px 14px; margin-top: 10px;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                    <span style="font-size: 0.76rem; font-weight: 850; text-transform: uppercase; color: #7c63c9; letter-spacing: 0.05em;">Companion Mood</span>
                    <span class="badge" style="background: #f3eeff; color: #6d54a8; font-weight: 800; font-size: 0.74rem;">{mood_info['emoji']} {mood_info['mood']}</span>
                </div>
                <div style="font-size: 0.84rem; color: #43382f; font-style: italic; line-height: 1.45;">
                    "{mood_info['quote']}"
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Unlockable Outfits & Accessories Progression
        outfits = get_unlocked_outfits()
        active_outfit_key = get_active_outfit()
        st.markdown(
            """
            <div style="margin-top: 14px; margin-bottom: 4px; font-size: 0.82rem; font-weight: 850; color: #3b2d4f;">
                👗 Outfits &amp; Streak Unlocks
            </div>
            """,
            unsafe_allow_html=True,
        )
        outfit_labels = {
            o["id"]: f"{o['icon']} {o['name']} ({'✨ Unlocked' if o['unlocked'] else '🔒 ' + (o.get('desc') or 'locked')})"
            for o in outfits
        }
        cur_idx = next((i for i, o in enumerate(outfits) if o["id"] == active_outfit_key), 0)
        selected_outfit_id = st.selectbox(
            "Companion Outfit",
            options=list(outfit_labels.keys()),
            index=cur_idx,
            format_func=lambda k: outfit_labels[k],
            key="sel_companion_outfit",
            label_visibility="collapsed",
        )
        if selected_outfit_id != active_outfit_key:
            match_o = next((o for o in outfits if o["id"] == selected_outfit_id), None)
            if match_o and match_o["unlocked"]:
                set_active_outfit(selected_outfit_id)
                st.toast(f"Outfit changed to {match_o['name']}!", icon="✨")
                st.rerun()
            else:
                desc = (match_o.get('desc') or '') if match_o else ''
                st.warning(f"Locked! Reach milestones ({desc}) to equip.")

    # 4. Quick session logger
    st.markdown(
        """
        <div class="cmd-card" style="padding: 16px 20px; margin-top: 6px; border-left: 4px solid #e67a1e !important;">
            <div style="font-weight: 800; font-size: 0.96rem; color: #1c1712; margin-bottom: 6px;">
                📝 Log Completed Study Session
            </div>
            <div style="font-size: 0.82rem; color: #726556;">
                Lock your completed focus minutes into your permanent SQLite ledger.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    available_docs = get_all_documents()
    doc_options: dict[str, int | None] = {"— No document —": None}
    for doc in available_docs:
        doc_options[f"📄 {doc['filename']}"] = doc["id"]

    with st.form("quick_log_session_form", clear_on_submit=False):
        l_col1, l_col2, l_col3 = st.columns([1.2, 0.8, 1.0])
        with l_col1:
            log_subj = st.selectbox("Subject / Domain", subject_choices, index=0)
        with l_col2:
            log_mins = st.number_input("Minutes Studied", min_value=1, max_value=360, value=25, step=5)
        with l_col3:
            log_type = st.selectbox("Session Type", ["Pomodoro", "Deep Work", "Custom Timer", "Stopwatch"])

        custom_subj = st.text_input(
            "Custom Subject (Optional, overrides the dropdown)",
            placeholder="e.g. Organic Chemistry, IELTS Speaking, Rust Ownership...",
        )
        log_doc_label = "— No document —"
        if available_docs:
            log_doc_label = st.selectbox(
                "Studied from a document (optional)",
                list(doc_options.keys()),
                index=0,
                key="log_doc_select",
            )
        log_notes = st.text_input(
            "Session Notes / Accomplishments (Optional)",
            placeholder="e.g. Read chapters 4-5, solved 3 LeetCode problems...",
        )
        # Optional link to a task, so the task board can show real focus time.
        focus_task_options: dict[str, int | None] = {"— No task —": None}
        try:
            for t in get_open_tasks_for_focus():
                focus_task_options[f"📋 {t['title']}"] = t["id"]
        except Exception:
            pass
        log_task_label = "— No task —"
        if len(focus_task_options) > 1:
            log_task_label = st.selectbox(
                "Focused on a task? (optional)",
                list(focus_task_options.keys()),
                index=0,
                key="log_task_select",
            )
        btn_save_session = st.form_submit_button("💾 Save Session to Ledger", use_container_width=True)

        if btn_save_session:
            try:
                final_subject = custom_subj.strip() or log_subj
                session_id = log_study_session(
                    subject=final_subject,
                    duration_minutes=log_mins,
                    session_type=log_type,
                    partner_type=partner_species,
                    notes=log_notes,
                    task_id=focus_task_options.get(log_task_label),
                )
                attached_doc = doc_options.get(log_doc_label)
                if attached_doc:
                    attach_document(session_id, attached_doc)
                st.toast(f"Logged {log_mins}m of {final_subject} with {partner_profile['name']}!", icon="🎉")
                st.rerun()
            except Exception as exc:
                st.toast(f"Could not save session: {exc}", icon="⚠️")

    st.markdown("<hr style='margin: 20px 0; border: none; border-top: 1px solid #eae3d7;'>", unsafe_allow_html=True)

    # 5. Ledger, analytics & companion bonds
    all_sessions = get_study_sessions(limit=300)
    tab_ledger, tab_analytics = st.tabs(["📚 Study Session Ledger", "📊 Focus Analytics & Companion Bonds"])

    with tab_ledger:
        subject_options = ["All Subjects"] + list(metrics["subject_breakdown"].keys())
        f_col, _ = st.columns([1, 2])
        with f_col:
            ledger_filter = st.selectbox("Filter by Subject", subject_options, index=0)

        sessions = get_study_sessions(limit=30, subject=ledger_filter)
        session_docs = get_session_document_map(limit=200)
        if not sessions:
            st.info("No study sessions logged yet. Complete a Pomodoro block or log a session above to start your ledger!")
        else:
            st.caption("Break sessions are recorded for completeness but excluded from focus minutes and streaks.")
            for s in sessions:
                p_prof = get_partner_profile(s["partner_type"])
                source_doc = session_docs.get(s["id"])
                doc_html = (
                    '<div style="font-size: 0.78rem; color: #2b7da8; font-weight: 700; margin-top: 3px;">'
                    f'📄 {source_doc}</div>'
                    if source_doc
                    else ""
                )
                is_break = s["session_type"] in STUDY_BREAK_SESSION_TYPES
                badge_class = "badge-medium" if is_break else "badge-low"
                partner_note = "" if is_break else f"with {p_prof['emoji']} {p_prof['name']}"
                if is_break:
                    amount_html = (
                        '<div style="font-weight: 800; font-size: 0.95rem; color: #8a7a67;">'
                        f'☕ {s["duration_minutes"]} min rest</div>'
                    )
                else:
                    amount_html = (
                        '<div style="font-weight: 850; font-size: 1.05rem; color: #e67a1e;">'
                        f'⏱️ {s["duration_minutes"]} min</div>'
                    )
                st.markdown(
                    f"""
                    <div class="cmd-card" style="padding: 14px 18px; margin-bottom: 10px; border-left: 4px solid {p_prof['accent']} !important;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="font-weight: 800; font-size: 1.0rem; color: #1c1712;">{s['subject']}</span>
                                <span style="margin-left: 8px;" class="badge {badge_class}">{s['session_type']}</span>
                                <span style="margin-left: 6px; font-size: 0.84rem; color: #726556; font-weight: 600;">{partner_note}</span>
                            </div>
                            {amount_html}
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 6px; font-size: 0.82rem; color: #726556;">
                            <div>
                                <i>{s['notes'] or 'No specific notes'}</i>{doc_html}
                            </div>
                            <div style="font-weight: 600;">
                                📅 {s['date']}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        if all_sessions:
            st.download_button(
                "⬇️ Export Study Ledger (CSV)",
                data=export_sessions_csv(),
                file_name=f"study_ledger_{date.today().isoformat()}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            with st.expander("🗂️ Manage Session Ledger", expanded=False):
                st.caption("Remove an entry if you logged a session by mistake.")
                choice_labels = {
                    f"{s['date']} · {s['subject']} · {s['duration_minutes']} min (#{s['id']})": s["id"]
                    for s in all_sessions
                }
                picked = st.selectbox("Select session to delete", list(choice_labels.keys()))
                if st.button("🗑️ Delete Selected Session", use_container_width=True):
                    if delete_study_session(choice_labels[picked]):
                        st.toast("Session removed from the ledger.", icon="🗑️")
                        st.rerun()

    with tab_analytics:
        a_col1, a_col2 = st.columns([1, 1])

        with a_col1:
            st.markdown("**Subject Time Distribution**")
            sb = metrics["subject_breakdown"]
            if not sb:
                st.caption("No subject data available yet.")
            else:
                for subj_name, mins in sb.items():
                    pct = int((mins / max(1, metrics["total_minutes"])) * 100)
                    st.markdown(f"**{subj_name}**: {mins} min ({pct}%)")
                    st.progress(min(1.0, mins / max(1, metrics["total_minutes"])))

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.markdown("**Companion Bonds**")
            _render_partner_bond_board(metrics["partner_breakdown"], metrics["total_minutes"])

        with a_col2:
            st.markdown("**Last 7 Days Focus**")
            _render_week_trend(metrics["last_7_days"])

            best_day = max(metrics["last_7_days"].values()) if metrics["last_7_days"] else 0
            week_total = sum(metrics["last_7_days"].values())
            week_goal_days = sum(1 for v in metrics["last_7_days"].values() if v >= goal_minutes)
            st.markdown(
                f"""
                <div class="cmd-card" style="padding: 16px 18px; border-left: 4px solid #2e7d5b !important;">
                    <div style="font-size: 0.70rem; font-weight: 850; text-transform: uppercase; letter-spacing: 0.07em; color: #726556;">Weekly Snapshot</div>
                    <div style="font-size: 0.88rem; color: #1c1712; font-weight: 650; margin-top: 8px; line-height: 1.5;">
                        Best day this week: <b>{best_day} minutes</b> &bull; Weekly total: <b>{week_total} minutes</b><br>
                        Daily goal: <b>{goal_minutes} min</b> &bull; Days met: <b>{week_goal_days} / 7</b><br>
                        Streak: <b>{metrics['current_streak']} day(s)</b> at goal with <b>{partner_profile['emoji']} {partner_profile['name']}</b>.
                    </div>
                    <div style="font-size: 0.78rem; color: #8a7a67; font-weight: 650; margin-top: 8px;">
                        ☕ Rest logged: {metrics['break_minutes']} min all-time ({metrics['total_breaks']} break(s)) — never counted as focus.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("### 🕰️ Your Focus Rhythm")
        hourly = get_hourly_focus()
        best_hour = get_best_focus_hour()
        if not hourly:
            st.caption("No focus sessions yet — your rhythm appears after your first block.")
        else:
            buckets = {
                "🌅 Morning · 05–11": 0,
                "☀️ Afternoon · 12–16": 0,
                "🌆 Evening · 17–21": 0,
                "🌙 Night · 22–04": 0,
            }
            for hr, mins in hourly.items():
                if 5 <= hr <= 11:
                    buckets["🌅 Morning · 05–11"] += mins
                elif 12 <= hr <= 16:
                    buckets["☀️ Afternoon · 12–16"] += mins
                elif 17 <= hr <= 21:
                    buckets["🌆 Evening · 17–21"] += mins
                else:
                    buckets["🌙 Night · 22–04"] += mins

            peak = max(buckets.values()) or 1
            rhythm_col, peak_col = st.columns([1.15, 1.0])
            with rhythm_col:
                for label, mins in buckets.items():
                    pct = int((mins / peak) * 100)
                    st.markdown(
                        f"<div style='display: flex; justify-content: space-between; font-size: 0.82rem; font-weight: 750; margin-bottom: 4px;'>"
                        f"<span>{label}</span><span style='color: #726556;'>{mins} min</span></div>"
                        f"<div style='height: 8px; background: #f1ece4; border-radius: 99px; margin-bottom: 12px; overflow: hidden;'>"
                        f"<div style='width: {pct}%; height: 100%; background: linear-gradient(90deg, #f08c28, #e67a1e); border-radius: 99px;'></div></div>",
                        unsafe_allow_html=True,
                    )
            with peak_col:
                if best_hour:
                    st.markdown(
                        f"""
                        <div class="cmd-card" style="padding: 16px 18px; border-left: 4px solid #e67a1e !important;">
                            <div style="font-size: 0.70rem; font-weight: 850; text-transform: uppercase; letter-spacing: 0.07em; color: #726556;">Goldilocks Window</div>
                            <div style="font-size: 1.35rem; font-weight: 850; color: #1c1712; margin-top: 4px;">{best_hour['label']}</div>
                            <div style="font-size: 0.82rem; color: #4a3e33; font-weight: 650; margin-top: 4px;">
                                {best_hour['minutes']} focused minutes land in this hour — your sharpest stretch.
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

        st.markdown("### 🧭 Review & Balance")
        nudge_col, review_col = st.columns([1.0, 1.1])
        with nudge_col:
            st.markdown("**Subjects drifting away**")
            neglected = get_neglected_subjects()
            if not neglected:
                st.caption("Every subject has been touched recently. Nicely balanced.")
            else:
                for item in neglected[:3]:
                    st.markdown(
                        f"<div style='padding: 10px 14px; margin-bottom: 8px; background: #ffffff; border: 1.5px solid #eae3d7; border-left: 4px solid #c04848; border-radius: 12px;'>"
                        f"<div style='font-weight: 800; font-size: 0.86rem; color: #1c1712;'>{item['subject']}</div>"
                        f"<div style='font-size: 0.76rem; color: #726556; font-weight: 650; margin-top: 2px;'>"
                        f"Last studied {item['days_ago']} days ago &bull; {item['total_minutes']} min total</div></div>",
                        unsafe_allow_html=True,
                    )

        with review_col:
            st.markdown(f"**{partner_profile['name'].split(' the ')[0]}'s weekly review**")
            if metrics["total_sessions"] == 0:
                st.caption("Your companion is waiting for the first session. Start a tracked block above!")
            else:
                review = (
                    f"You logged <b>{week_total} focus minutes</b> across the last 7 days, hitting your "
                    f"{goal_minutes}-minute goal on <b>{week_goal_days} day(s)</b>."
                )
                if best_hour:
                    review += f" Your sharpest hour was <b>{best_hour['label']}</b>."
                if neglected:
                    review += (
                        f" {neglected[0]['subject']} hasn't been touched in {neglected[0]['days_ago']} days."
                    )
                if metrics["break_minutes"]:
                    review += f" You also logged {metrics['break_minutes']} minutes of rest."
                st.markdown(
                    f"<div class='cmd-card' style='padding: 16px 18px; border-left: 4px solid {partner_profile['accent']} !important;'>"
                    f"<div style='font-size: 0.88rem; color: #1c1712; font-weight: 650; line-height: 1.55;'>{review}</div>"
                    f"<div style='font-size: 0.76rem; color: #8a7a67; font-weight: 700; margin-top: 8px;'>"
                    f"— {partner_profile['emoji']} {partner_profile['name']}</div></div>",
                    unsafe_allow_html=True,
                )

        if available_docs:
            st.markdown("### 📄 Recall from your documents")
            doc_pick = st.selectbox(
                "Choose a document",
                [doc["filename"] for doc in available_docs],
                key="recall_doc_pick",
            )
            picked_doc = next((d for d in available_docs if d["filename"] == doc_pick), None)
            if picked_doc and st.button("🎲 Give me a recall prompt", key="recall_prompt_btn"):
                prompt = get_document_review_prompt(int(picked_doc["id"]))
                if prompt:
                    st.session_state["study_recall_prompt"] = prompt
            active_prompt = st.session_state.get("study_recall_prompt")
            if active_prompt:
                st.markdown(f"**{active_prompt['question']}**")
                with st.expander("Reveal the source excerpt", expanded=False):
                    st.write(active_prompt["excerpt"] or "No text extracted from this document.")
