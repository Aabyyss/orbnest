"""
Habit Tracking & Streak View
Displays streak analytics, 7-day interactive completion matrices,
and routine adherence metrics.
"""

from datetime import date
from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card
from services.habit_service import (
    create_habit,
    delete_habit,
    toggle_habit_log,
    get_weekly_matrix,
    get_habit_metrics,
)
from config.settings import HABIT_FREQUENCIES

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_habits_view() -> None:
    """Renders the habit tracking interface."""
    render_header(
        title="🎯 Habit Tracker & Streak Analytics",
        subtitle="Build unshakeable daily disciplines and monitor progressive streaks",
        badge="Discipline Engine",
    )

    # 1. Habit KPI Cards
    metrics = get_habit_metrics()
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_metric_card("Active Habits", str(metrics["total_active"]), color="sky")
    with c2:
        render_metric_card(
            "Today's Completion",
            f"{metrics['today_completion_rate']}%",
            subtext=f"{metrics['completed_today']} of {metrics['total_active']} done",
            color="emerald" if metrics["today_completion_rate"] == 100 else "amber",
        )
    with c3:
        render_metric_card(
            "Top Current Streak",
            f"🔥 {metrics['longest_current_streak']} Days",
            subtext=f"Leader: {metrics['top_habit']}",
            color="violet",
        )
    with c4:
        render_metric_card("Evaluation Window", "7-Day Matrix", subtext="Daily Rolling Check-in", color="sky")

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 2. Add New Habit Expander Form
    with st.expander("➕ Define New Routine / Habit", expanded=False):
        with st.form("create_habit_form", clear_on_submit=True):
            f_col1, f_col2, f_col3 = st.columns([2, 1, 1])
            with f_col1:
                h_name = st.text_input("Habit Name *", placeholder="e.g. Read 20 pages, 30 min morning run, Hydration 3L")
            with f_col2:
                h_freq = st.selectbox("Frequency", HABIT_FREQUENCIES, index=0)
            with f_col3:
                h_target = st.number_input("Daily Target Count", min_value=1, value=1, step=1)

            h_desc = st.text_area("Why is this routine important? (Optional)", placeholder="Intentions, cues, and rewards...")
            submit_habit = st.form_submit_button("🌱 Establish Habit", use_container_width=True)

            if submit_habit:
                if not h_name.strip():
                    st.toast("Habit name cannot be empty.", icon="⚠️")
                else:
                    try:
                        create_habit(name=h_name, description=h_desc, frequency=h_freq, target_count=h_target)
                        st.toast(f"Habit '{h_name}' established successfully!", icon="🌱")
                        st.rerun()
                    except Exception as exc:
                        st.toast(f"Could not establish habit: {exc}", icon="⚠️")

    # 3. 7-Day Performance Matrix with Interactive Check-in
    st.markdown("### 📅 7-Day Interactive Matrix")
    matrix = get_weekly_matrix()

    if not matrix["habits"]:
        st.info("No active habits found. Add your first routine above to begin tracking!")
        return

    dates = matrix["dates"]
    day_names = matrix["day_names"]

    # Table Header
    header_cols = st.columns([0.28] + [0.07] * 7 + [0.12, 0.08])
    with header_cols[0]:
        st.markdown("**Habit / Routine**")
    for i in range(7):
        with header_cols[i + 1]:
            is_today = (i == 6)
            today_tag = " <span style='color: #e67a1e;'>●</span>" if is_today else ""
            st.markdown(
                f"<div style='text-align: center; font-size: 0.82rem;'><b>{day_names[i]}</b>{today_tag}<br><span style='color: #726556; font-weight: 600;'>{dates[i][5:]}</span></div>",
                unsafe_allow_html=True,
            )
    with header_cols[8]:
        st.markdown("<div style='text-align: center;'><b>Streak</b></div>", unsafe_allow_html=True)
    with header_cols[9]:
        st.markdown("<div style='text-align: center;'><b>Manage</b></div>", unsafe_allow_html=True)

    st.markdown("<hr style='margin: 6px 0; border-color: #eae3d7;'>", unsafe_allow_html=True)

    # Habit Matrix Rows
    for habit in matrix["habits"]:
        with st.container():
            row_cols = st.columns([0.28] + [0.07] * 7 + [0.12, 0.08])
            
            with row_cols[0]:
                st.markdown(f"**{habit['name']}**")
                st.caption(f"Consistency: {habit['week_completion_rate']}%")

            # Check-in buttons for the 7 days
            for day_idx in range(7):
                d_str = dates[day_idx]
                is_done = habit["history"][day_idx]
                btn_symbol = "✅" if is_done else "⚪"
                with row_cols[day_idx + 1]:
                    if st.button(
                        btn_symbol,
                        key=f"h_btn_{habit['id']}_{d_str}",
                        help=f"Toggle {habit['name']} on {d_str}",
                        use_container_width=True,
                    ):
                        toggle_habit_log(habit["id"], d_str)
                        st.rerun()

            with row_cols[8]:
                st.markdown(
                    f"<div style='text-align: center; padding-top: 6px;'><span class='badge' style='background: #fdf2e9; color: #e67a1e; font-weight: 800; border: 1px solid #fed7aa; padding: 4px 8px; border-radius: 999px;'>🔥 {habit['current_streak']}d</span></div>",
                    unsafe_allow_html=True,
                )

            with row_cols[9]:
                if st.button("🗑️", key=f"del_h_{habit['id']}", help="Delete habit", use_container_width=True):
                    delete_habit(habit["id"])
                    st.rerun()

            st.markdown("<hr style='margin: 4px 0; border-color: #f1ece4;'>", unsafe_allow_html=True)
