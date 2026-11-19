"""
Habit Tracking & Streak View
Displays streak analytics, 7-day interactive completion matrices,
16-week GitHub-style contribution heatmap, streak freezes, and confetti celebrations.
"""

from datetime import date
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from ui.components import render_header, render_metric_card
from services.habit_service import (
    create_habit,
    delete_habit,
    toggle_habit_log,
    get_weekly_matrix,
    get_habit_metrics,
    get_annual_heatmap_data,
    use_streak_freeze,
    get_available_streak_freezes,
    check_all_habits_completed_today,
)
from config.settings import HABIT_FREQUENCIES

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_habits_view() -> None:
    """Renders the habit tracking interface."""
    # Check if all habits completed today for Confetti celebration!
    all_done_today = check_all_habits_completed_today()
    if all_done_today:
        st.markdown(
            """
            <div class="cmd-card" style="border: 2px solid #34d399; background: linear-gradient(135deg, rgba(236, 253, 245, 0.95), rgba(240, 253, 250, 0.95)); border-radius: 16px; padding: 14px 20px; margin-bottom: 14px; text-align: center;">
                <div style="font-size: 1.18rem; font-weight: 850; color: #065f46;">
                    🎉 Stellar Day! All Habits Completed Today!
                </div>
                <div style="font-size: 0.88rem; color: #047857; margin-top: 3px;">
                    Your consistency is paying off. Nova is super proud of your discipline! 🌟
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        components.html(
            """
            <script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.6.0/dist/confetti.browser.min.js"></script>
            <script>
            if (window.confetti) {
                confetti({
                    particleCount: 100,
                    spread: 80,
                    origin: { y: 0.5 }
                });
            }
            </script>
            """,
            height=0,
            width=0,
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
        render_metric_card("Protection", "Streak Freeze ❄️", subtext="2 Shields / Month", color="sky")

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 2. Prominent & Easy Quick Add Routine Bar
    with st.container():
        st.markdown(
            """
            <div class="cmd-card" style="padding: 16px 22px; margin-bottom: 14px; border-left: 5px solid #2e7d5b;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 1.15rem; font-weight: 850; color: #1c1712;">
                            🌱 Add Habit &amp; Routine
                        </div>
                        <div style="font-size: 0.88rem; color: #645548; margin-top: 2px;">
                            Establish daily consistency. Choose frequency and target count, then hit <b>Add Habit</b>.
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("quick_add_habit_form", clear_on_submit=True):
            f_col1, f_col2, f_col3, f_col4 = st.columns([3.2, 1.3, 1.1, 1.4])
            with f_col1:
                h_name = st.text_input(
                    "Habit Name",
                    placeholder="🌱 What habit are you building? (e.g. Read 20 pages, Morning Run, Hydration 2L)",
                    label_visibility="collapsed",
                )
            with f_col2:
                h_freq = st.selectbox(
                    "Frequency",
                    HABIT_FREQUENCIES,
                    index=0,
                    label_visibility="collapsed",
                    help="Habit schedule frequency",
                )
            with f_col3:
                h_target = st.number_input(
                    "Target / Day",
                    min_value=1,
                    value=1,
                    step=1,
                    label_visibility="collapsed",
                    help="Target daily completions",
                )
            with f_col4:
                submit_habit = st.form_submit_button(
                    "🌱 Add Habit",
                    use_container_width=True,
                    type="primary",
                )

            with st.expander("📝 Intention & Cue (Optional)", expanded=False):
                h_desc = st.text_area(
                    "Why is this routine important?",
                    placeholder="Cues, rewards, and intentions for this habit...",
                    label_visibility="collapsed",
                )

            if submit_habit:
                if not h_name.strip():
                    st.toast("Please enter a habit name.", icon="⚠️")
                else:
                    try:
                        create_habit(name=h_name.strip(), description=h_desc.strip(), frequency=h_freq, target_count=h_target)
                        st.toast(f"Routine '{h_name.strip()}' established successfully!", icon="🌱")
                        st.rerun()
                    except Exception as exc:
                        st.toast(f"Could not establish habit: {exc}", icon="⚠️")

    # 3. 7-Day Performance Matrix with Interactive Check-in & Streak Freeze
    st.markdown(
        """
        <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin: 18px 0 10px 0;">
            📅 7-Day Interactive Matrix &amp; Streak Shield
        </div>
        """,
        unsafe_allow_html=True,
    )
    matrix = get_weekly_matrix()

    if not matrix["habits"]:
        st.info("No active habits found. Add your first routine above to begin tracking!")
    else:
        dates = matrix["dates"]
        day_names = matrix["day_names"]

        # Table Header
        header_cols = st.columns([0.26] + [0.07] * 7 + [0.11, 0.08, 0.06])
        with header_cols[0]:
            st.markdown("**Habit / Routine**")
        for i in range(7):
            with header_cols[i + 1]:
                is_today = (i == 6)
                today_tag = " <span style='color: #8f6fd6;'>●</span>" if is_today else ""
                st.markdown(
                    f"<div style='text-align: center; font-size: 0.82rem;'><b>{day_names[i]}</b>{today_tag}<br><span style='color: #726556; font-weight: 600;'>{dates[i][5:]}</span></div>",
                    unsafe_allow_html=True,
                )
        with header_cols[8]:
            st.markdown("<div style='text-align: center;'><b>Streak</b></div>", unsafe_allow_html=True)
        with header_cols[9]:
            st.markdown("<div style='text-align: center;'><b>Freeze</b></div>", unsafe_allow_html=True)
        with header_cols[10]:
            st.markdown("<div style='text-align: center;'><b>Del</b></div>", unsafe_allow_html=True)

        st.markdown("<hr style='margin: 6px 0; border-color: #eae3d7;'>", unsafe_allow_html=True)

        # Habit Matrix Rows
        for habit in matrix["habits"]:
            freezes_left = get_available_streak_freezes(habit["id"])
            with st.container():
                row_cols = st.columns([0.26] + [0.07] * 7 + [0.11, 0.08, 0.06])
                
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
                        f"<div style='text-align: center; padding-top: 6px;'><span class='badge' style='background: #f3eeff; color: #7c63c9; font-weight: 800; border: 1px solid #ded3f8; padding: 4px 8px; border-radius: 999px;'>🔥 {habit['current_streak']}d</span></div>",
                        unsafe_allow_html=True,
                    )

                with row_cols[9]:
                    if freezes_left > 0:
                        if st.button("❄️ Freeze", key=f"freeze_btn_{habit['id']}", help=f"Protect streak ({freezes_left} shields left this month)", use_container_width=True):
                            ok = use_streak_freeze(habit["id"])
                            if ok:
                                st.toast(f"Streak freeze activated for {habit['name']}! ❄️", icon="🛡️")
                                st.rerun()
                            else:
                                st.warning("Streak freeze already used for today.")
                    else:
                        st.markdown("<div style='text-align: center; font-size: 0.75rem; color: #a19388; padding-top: 6px;'>0 left</div>", unsafe_allow_html=True)

                with row_cols[10]:
                    if st.button("🗑️", key=f"del_h_{habit['id']}", help="Delete habit", use_container_width=True):
                        delete_habit(habit["id"])
                        st.rerun()

                st.markdown("<hr style='margin: 4px 0; border-color: #f1ece4;'>", unsafe_allow_html=True)

    # 4. GitHub-Style 16-Week Contribution Heatmap
    st.markdown(
        """
        <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin: 26px 0 10px 0;">
            🟩 16-Week Habit Consistency Heatmap
        </div>
        """,
        unsafe_allow_html=True,
    )
    heatmap_days = get_annual_heatmap_data(weeks=16)
    
    # Render interactive HTML/CSS contribution grid
    color_palette = {
        0: "#ebedf0",
        1: "#9be9a8",
        2: "#40c463",
        3: "#30a14e",
        4: "#216e39",
    }
    
    total_checks_count = sum(d["count"] for d in heatmap_days)
    
    # Group by weeks
    weeks_dict = {}
    for item in heatmap_days:
        w_idx = item["week_index"]
        if w_idx not in weeks_dict:
            weeks_dict[w_idx] = []
        weeks_dict[w_idx].append(item)

    grid_cells_html = '<div style="display: flex; gap: 4px; overflow-x: auto; padding: 12px 14px; background: rgba(255, 255, 255, 0.95); border: 1.5px solid #eae3d7; border-radius: 14px;">'
    for w_idx in sorted(weeks_dict.keys()):
        grid_cells_html += '<div style="display: flex; flex-direction: column; gap: 4px;">'
        for d in weeks_dict[w_idx]:
            c_hex = color_palette.get(d["level"], "#ebedf0")
            d_date = d["date"]
            d_cnt = d["count"]
            grid_cells_html += f'<div title="{d_date}: {d_cnt} habit check-in(s)" style="width: 14px; height: 14px; background: {c_hex}; border-radius: 3px; cursor: pointer;"></div>'
        grid_cells_html += '</div>'
    grid_cells_html += '</div>'

    st.markdown(
        f"""
        <div class="cmd-card" style="padding: 16px 20px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 0.88rem; font-weight: 800; color: #2e7d5b;">{total_checks_count} Total Routine Completions across 16 Weeks</span>
                <div style="display: flex; align-items: center; gap: 4px; font-size: 0.74rem; color: #726556;">
                    <span>Less</span>
                    <span style="display: inline-block; width: 10px; height: 10px; background: #ebedf0; border-radius: 2px;"></span>
                    <span style="display: inline-block; width: 10px; height: 10px; background: #9be9a8; border-radius: 2px;"></span>
                    <span style="display: inline-block; width: 10px; height: 10px; background: #40c463; border-radius: 2px;"></span>
                    <span style="display: inline-block; width: 10px; height: 10px; background: #30a14e; border-radius: 2px;"></span>
                    <span style="display: inline-block; width: 10px; height: 10px; background: #216e39; border-radius: 2px;"></span>
                    <span>More</span>
                </div>
            </div>
            {grid_cells_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
