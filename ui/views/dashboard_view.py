"""
Dashboard View
Executive overview displaying real-time productivity, financial health,
habit progress, interactive module showcases, and proactive smart notifications.
Optimized for the aesthetic SaaS Light Theme.
"""

import html
from datetime import date, datetime
from pathlib import Path
import re

import streamlit as st
from ui.components import render_hero_banner, render_metric_card, render_alert_banner, get_priority_badge_html
from services.task_service import get_task_metrics, get_all_tasks, mark_task_status
from services.expense_service import format_currency, get_financial_summary
from services.habit_service import get_habit_metrics, get_habits, toggle_habit_log, get_weekly_matrix
from ui.cache import cached_financial_summary, cached_habit_metrics, cached_task_metrics
from services.notification_service import get_active_notifications, generate_daily_briefing
from services.analytics_service import build_productivity_gauge

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def _briefing_line(text: str) -> str:
    """Turns briefing markdown into the HTML the card renders (it is not markdown-aware)."""
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)


def render_dashboard_view() -> None:
    """Renders the visually engaging executive command dashboard."""
    import datetime as _dt
    now = _dt.datetime.now()
    hour = now.hour
    if 5 <= hour < 12:
        greeting = "Good morning"
    elif 12 <= hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"
    username = st.session_state.get("auth_name") or st.session_state.get("auth_user") or "Friend"
    now_str = now.strftime("%A, %B %d, %Y &bull; %I:%M %p")

    st.markdown(
        f"""
        <div class="orbnest-3d-hero">
            <div class="orbnest-3d-scene">
                <div class="orbnest-orbit-ring">
                    <div class="orbnest-orbit-dot"></div>
                </div>
                <div class="orbnest-orb-core"></div>
                <div class="orbnest-nest-crescent"></div>
            </div>
            <div class="orbnest-hero-text">
                <div class="orbnest-hero-badge"><span class="pulse-dot"></span> {greeting}, {username}</div>
                <div class="orbnest-hero-title">Orbnest</div>
                <div class="orbnest-hero-tagline">your cozy space to stay on track</div>
            </div>
            <div class="orbnest-hero-time-card">
                <div class="orbnest-time-label">Operational Pulse</div>
                <div class="orbnest-time-value">{now_str}</div>
                <div class="orbnest-status-pill">✨ 3D Space Active</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. AI-Written Daily Executive Briefing (Connected across all modules)
    try:
        from services.ai_service import generate_ai_daily_briefing
        briefing = generate_ai_daily_briefing(user_name=username)
        bullet_items = "".join(
            f"<div style='margin-bottom: 6px;'>• {_briefing_line(b)}</div>"
            for b in briefing["bullets"]
        )
        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 16px 22px; margin-bottom: 16px; border-left: 5px solid #a482ff;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <div style="font-size: 1.08rem; font-weight: 850; color: #1c1712;">
                        🤖 AI Nova · Daily Executive Briefing
                    </div>
                    <div>
                        <span class="badge" style="background: #f3eeff; color: #7c63c9; border: 1.5px solid #ded3f8; font-weight: 800;">
                            ✨ Cross-Module Intelligence
                        </span>
                    </div>
                </div>
                <div style="font-size: 0.90rem; color: #4a3e33; line-height: 1.55;">
                    {bullet_items}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    except Exception as _briefing_exc:
        from services.diagnostics import log_exception

        log_exception("dashboard briefing", _briefing_exc)

    # 2. Proactive Smart Notifications
    try:
        notifications = get_active_notifications()
        if notifications:
            with st.container():
                for notif in notifications[:3]:
                    render_alert_banner(
                        level=notif["level"],
                        icon=notif["icon"],
                        title=notif["title"],
                        message=notif["message"],
                    )
    except Exception as _notify_exc:
        from services.diagnostics import log_exception

        log_exception("dashboard notifications", _notify_exc)

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # 3. Top Executive KPI Metric Cards (cached until the database changes)
    task_metrics = cached_task_metrics()
    fin_summary = cached_financial_summary()
    habit_metrics = cached_habit_metrics()

    # Friendly Empty State & Onboarding Helper (If brand new database with 0 items)
    is_empty_state = (task_metrics["total"] == 0 and fin_summary["all_time_expense"] == 0 and habit_metrics["total_active"] == 0)
    if is_empty_state:
        with st.container():
            st.markdown(
                """
                <div class="cmd-card" style="padding: 20px 24px; margin-bottom: 20px; border-left: 5px solid #2e7d5b; background: linear-gradient(135deg, rgba(255, 255, 255, 0.95), rgba(240, 253, 244, 0.9)) !important;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <div style="font-size: 1.25rem; font-weight: 850; color: #1c1712;">
                            🌱 Welcome to Orbnest! Quick 3-Step Setup
                        </div>
                        <span class="badge badge-completed">New Space</span>
                    </div>
                    <div style="font-size: 0.92rem; color: #4a3e33; margin-bottom: 12px; line-height: 1.5;">
                        Your command center is clean and ready. You can start capturing your commitments, routines, and goals, or load demo data with one click to explore all live interactive charts:
                    </div>
                    <div style="display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 14px;">
                        <div style="background: rgba(255,255,255,0.85); border: 1px solid #bbf7d0; border-radius: 12px; padding: 8px 14px; font-size: 0.86rem; font-weight: 750; color: #166534;">
                            1. ⏱️ <b>Set Focus Goal</b> with Nova
                        </div>
                        <div style="background: rgba(255,255,255,0.85); border: 1px solid #bbf7d0; border-radius: 12px; padding: 8px 14px; font-size: 0.86rem; font-weight: 750; color: #166534;">
                            2. 🎯 <b>Add 1 Daily Habit</b>
                        </div>
                        <div style="background: rgba(255,255,255,0.85); border: 1px solid #bbf7d0; border-radius: 12px; padding: 8px 14px; font-size: 0.86rem; font-weight: 750; color: #166534;">
                            3. 📋 <b>Add Priority Tasks</b>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            ob_c1, ob_c2 = st.columns([0.42, 0.58])
            with ob_c1:
                if st.button("🌱 Load Demo Data (1-Click Preview)", key="dash_load_demo_data_btn", use_container_width=True, type="primary"):
                    from datetime import date, timedelta
                    from services.task_service import create_task, mark_task_status
                    from services.expense_service import add_transaction
                    from services.habit_service import create_habit, log_habit_progress
                    from services.study_service import log_study_session

                    t = date.today()
                    t_str = t.isoformat()
                    y_str = (t - timedelta(days=1)).isoformat()
                    d2_str = (t - timedelta(days=2)).isoformat()
                    tmrw = (t + timedelta(days=1)).isoformat()

                    # Tasks
                    create_task("Finish chemistry presentation", "Urgent", tmrw, "Chapter 4 kinetics")
                    create_task("Review quarterly roadmap & deliverables", "High", tmrw, "Executive sync")
                    t3 = create_task("Deploy Orbnest v1.2 updates", "Urgent", y_str, "Cross-module intelligence")
                    mark_task_status(t3, "Completed")

                    # Expenses
                    add_transaction("Income", "Salary", 185000.0, t_str, "Monthly Direct Deposit")
                    add_transaction("Expense", "Housing", 55000.0, t_str, "Monthly Rent")
                    add_transaction("Expense", "Food & Dining", 1500.0, t_str, "Lunch at cafe")
                    add_transaction("Expense", "Transportation", 3200.0, y_str, "Uber rides")
                    add_transaction("Expense", "Utilities", 8500.0, d2_str, "Fiber internet")

                    # Habits
                    h1 = create_habit("Morning Meditation (15m)", "Daily mindfulness", "Daily", 1)
                    h2 = create_habit("Deep Work Session (2h)", "Uninterrupted focus", "Daily", 1)
                    h3 = create_habit("Hydration 2L", "Health routine", "Daily", 1)
                    for d in [t - timedelta(days=i) for i in range(4)]:
                        log_habit_progress(h1, d.isoformat(), 1)
                        log_habit_progress(h2, d.isoformat(), 1)
                    log_habit_progress(h3, t_str, 1)

                    # Focus session
                    log_study_session("Chemistry", 45, session_type="Pomodoro")

                    st.toast("Demo data generated successfully!", icon="🎉")
                    st.rerun()

    pace = {"has_targets": False}
    try:
        from services.study_service import get_study_metrics, get_pace_briefing

        study_metrics = get_study_metrics()
        pace = get_pace_briefing()
    except Exception:
        study_metrics = {"today_minutes": 0, "daily_goal_minutes": 60, "today_goal_met": False}

    # Deadline pace rides along in the pulse, so it is visible without the Study page
    if pace.get("has_targets"):
        due_label = date.fromisoformat(pace["target_date"]).strftime("%b %d")
        forecast_bit = f" {pace['forecast_text']}" if pace.get("forecast_text") else ""
        pace_fragment = (
            f"<br>⏳ <b>Deadline:</b> <b>{pace['subject']}</b> due {due_label} ({pace['timing']}) — "
            f"need <b>{pace['required_per_day_text']}/day</b>, {pace['status']}.{forecast_bit}"
        )
    else:
        pace_fragment = ""

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        render_metric_card(
            label="Active Tasks",
            value=str(task_metrics["active"]),
            subtext=f"{task_metrics['completed']} completed ({task_metrics['completion_rate']}%)",
            color="sky",
        )

    with c2:
        overdue_cnt = task_metrics["overdue"]
        render_metric_card(
            label="Overdue Deliverables",
            value=str(overdue_cnt),
            subtext="Immediate action needed" if overdue_cnt > 0 else "All commitments on schedule",
            color="rose" if overdue_cnt > 0 else "emerald",
        )

    with c3:
        net_val = fin_summary["monthly_net"]
        render_metric_card(
            label="Monthly Net Cash Flow",
            value=format_currency(net_val),
            subtext=f"Savings Rate: {fin_summary['savings_rate']}%",
            color="emerald" if net_val >= 0 else "rose",
        )

    with c4:
        render_metric_card(
            label="Habit Consistency",
            value=f"{habit_metrics['completed_today']} / {habit_metrics['total_active']}",
            subtext=f"Streak: {habit_metrics['longest_current_streak']}d ({habit_metrics['top_habit']})",
            color="violet",
        )

    st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

    # 4. Interactive Command Workspaces (Clean glass cards without images)
    st.markdown(
        """
        <div style="font-size: 1.15rem; font-weight: 850; color: #1c1712; margin: 8px 0 2px 0;">
            🚀 Command Workspaces &amp; Intelligence Modules
        </div>
        <div style="font-size: 0.86rem; color: #645548; margin-bottom: 12px;">
            Quickly navigate to specialized operations centers across your cozy Orbnest space.
        </div>
        """,
        unsafe_allow_html=True,
    )

    feat_cols_1 = st.columns(3)

    # Card 1: AI Nova
    with feat_cols_1[0]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge" style="background: #f3eeff; color: #7c63c9; border: 1.5px solid #ded3f8; font-weight: 800;">Cozy Companion & Voice</span>
                <div class="module-card-title">🤖 AI Nova</div>
                <div class="module-card-desc">
                    Your personal assistant managing tasks, finances, habits, and voice commands with multilingual replies.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Chat with AI Nova →", key="btn_goto_assistant", use_container_width=True):
            st.session_state["nav_override"] = "🤖 AI Nova"
            st.rerun()

    # Card 2: iPad Notes
    with feat_cols_1[1]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge" style="background: #fefce8; color: #a16207; border: 1.5px solid #fef08a; font-weight: 800;">Apple Notes Style</span>
                <div class="module-card-title">📝 iPad Notes</div>
                <div class="module-card-desc">
                    Jot down thoughts, checklists, meeting takeaways, and ideas with folders, pinning, and rich markdown.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open iPad Notes →", key="btn_goto_notes", use_container_width=True):
            st.session_state["nav_override"] = "📝 iPad Notes"
            st.rerun()

    # Card 3: Study Tracker & Digital Partner
    with feat_cols_1[2]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge" style="background: #fdf2f8; color: #be185d; border: 1.5px solid #fbcfe8; font-weight: 800;">Big Clock & Companions</span>
                <div class="module-card-title">⏱️ Study & Focus Partner</div>
                <div class="module-card-desc">
                    Pomodoro & deep work sessions with a luxury clock, custom daily goals, and animated companion Nova.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Study Studio →", key="btn_goto_study", use_container_width=True):
            st.session_state["nav_override"] = "⏱️ Study & Focus Partner"
            st.rerun()

    feat_cols_2 = st.columns(3)

    # Card 4: Task Intelligence
    with feat_cols_2[0]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-low">Priorities & Deadlines</span>
                <div class="module-card-title">📋 Task Velocity Manager</div>
                <div class="module-card-desc">
                    Track commitments with automated countdowns, priority sorting, and one-click completion.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Task Board →", key="btn_goto_tasks", use_container_width=True):
            st.session_state["nav_override"] = "📋 Task Management"
            st.rerun()

    # Card 5: Financial Intelligence
    with feat_cols_2[1]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-completed">Cash Flow & Savings</span>
                <div class="module-card-title">💰 Financial Intelligence</div>
                <div class="module-card-desc">
                    Monitor income and expenses with smart keyword auto-categorization and breakdown charts.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Finance Tracker →", key="btn_goto_finance", use_container_width=True):
            st.session_state["nav_override"] = "💰 Financial Intelligence"
            st.rerun()

    # Card 6: Habit Tracking
    with feat_cols_2[2]:
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-medium">Streaks & Discipline</span>
                <div class="module-card-title">🎯 Habit & Streak Engine</div>
                <div class="module-card-desc">
                    Build routines with an interactive 7-day matrix and consecutive streak analytics.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Habit Matrix →", key="btn_goto_habits", use_container_width=True):
            st.session_state["nav_override"] = "🎯 Habit & Streaks"
            st.rerun()

    st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

    # 5. Execution Health Gauge & Operational Velocity (Extej & Abron Studio Inspired)
    gauge_col, pulse_col = st.columns([1, 1])
    with gauge_col:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 8px;">
                ⚡ Execution &amp; Health Gauge
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.plotly_chart(build_productivity_gauge(task_metrics["completion_rate"]), use_container_width=True)

    with pulse_col:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 8px;">
                📊 Operational Velocity
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 22px 24px; min-height: 240px; display: flex; flex-direction: column; justify-content: space-between; border-left: 5px solid #a482ff !important;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: 0.80rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #726556;">Command Status</span>
                    <span class="badge badge-completed">● Live &amp; Synced</span>
                </div>
                <div style="display: flex; gap: 14px; margin: 12px 0;">
                    <div style="flex: 1; background: #f7f4ee; border: 1.5px solid #eae3d7; border-radius: 14px; padding: 12px 14px;">
                        <div style="font-size: 0.72rem; color: #726556; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em;">Tasks Velocity</div>
                        <div style="font-size: 1.45rem; font-weight: 850; color: #1c1712; margin-top: 2px;">{task_metrics['completed']} / {task_metrics['active'] + task_metrics['completed']}</div>
                        <div style="font-size: 0.76rem; color: #2e7d5b; font-weight: 750; margin-top: 2px;">{task_metrics['completion_rate']}% Completion</div>
                    </div>
                    <div style="flex: 1; background: #f7f4ee; border: 1.5px solid #eae3d7; border-radius: 14px; padding: 12px 14px;">
                        <div style="font-size: 0.72rem; color: #726556; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em;">Habit Leader</div>
                        <div style="font-size: 1.45rem; font-weight: 850; color: #1c1712; margin-top: 2px;">{habit_metrics['longest_current_streak']}d</div>
                        <div style="font-size: 0.76rem; color: #7c63c9; font-weight: 750; margin-top: 2px;">{habit_metrics['top_habit'][:16]}</div>
                    </div>
                </div>
                <div style="font-size: 0.84rem; color: #4a3e33; line-height: 1.45; background: #fffdfa; border: 1px dashed #d8cec0; border-radius: 10px; padding: 8px 12px;">
                    💡 <b>Executive Pulse:</b> You have <b>{task_metrics['active']} active commitments</b> ({task_metrics['overdue']} overdue) with a <b>{fin_summary['savings_rate']}% monthly savings rate</b>.<br>
                    🎯 <b>Focus:</b> <b>{study_metrics['today_minutes']} / {study_metrics['daily_goal_minutes']} min</b> today — {'goal reached' if study_metrics['today_goal_met'] else 'goal pending'}.{pace_fragment}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 5B. 7-Day Productivity Trend & Today's Timeline
    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    trend_col, timeline_col = st.columns([1.1, 0.9])

    with trend_col:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 8px;">
                📈 Weekly Velocity &amp; Focus Trend
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            from services.analytics_service import build_weekly_trend_chart
            st.plotly_chart(build_weekly_trend_chart(), use_container_width=True)
        except Exception:
            pass

    with timeline_col:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 8px;">
                ⏱️ Today's Action Timeline
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            from services.analytics_service import get_today_timeline
            t_events = get_today_timeline()
            if not t_events:
                st.markdown(
                    """
                    <div class="cmd-card" style="padding: 24px; text-align: center; border-radius: 20px;">
                        <div style="font-size: 1.8rem; margin-bottom: 6px;">☕</div>
                        <div style="font-weight: 800; color: #2d2418;">Timeline Clear Today</div>
                        <div style="font-size: 0.85rem; color: #726556; margin-top: 4px;">Log a focus session, complete a task, or check a habit to see it charted here!</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                for ev in t_events[:5]:
                    st.markdown(
                        f"""
                        <div class="cmd-card" style="padding: 12px 16px; margin-bottom: 8px; border-left: 4px solid {ev['color']} !important; display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="font-size: 0.82rem; font-weight: 800; color: #6d54a8;">{ev['time']}</span> · 
                                <span style="font-weight: 800; color: #1c1712; font-size: 0.92rem;">{ev['icon']} {ev['title']}</span>
                                <div style="font-size: 0.78rem; color: #726556; margin-top: 2px;">{ev['detail']}</div>
                            </div>
                            <span class="badge" style="background: rgba(164,130,255,0.12); color: #6d54a8; font-size: 0.70rem;">{ev['tag']}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        except Exception:
            pass

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # 6. Urgent Task Watchlist & Today's Habit Matrix
    bot_col1, bot_col2 = st.columns([1.2, 1.0])

    with bot_col1:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 12px; display: flex; align-items: center; gap: 8px;">
                <span>⏳</span><span>High Priority &amp; Overdue Deliverables</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            urgent_tasks = get_all_tasks(priority="Urgent") + get_all_tasks(priority="High")
            active_urgent = [t for t in urgent_tasks if t["status"] != "Completed"][:5]
        except Exception:
            active_urgent = []

        if not active_urgent:
            st.markdown(
                """
                <div class="cmd-card" style="text-align: center; padding: 24px;">
                    <div style="font-size: 1.5rem; margin-bottom: 6px;">🎉</div>
                    <div style="font-weight: 800; color: #1c1712;">Zero Urgent Fire Drills!</div>
                    <div style="color: #726556; font-size: 0.85rem;">All critical deliverables are completed or on track.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for t in active_urgent:
                overdue_mark = "⚠️ OVERDUE" if t["is_overdue"] else f"Due: {t['due_date']}"
                badge_p = get_priority_badge_html(t["priority"])
                border_c = "#c04848" if t["is_overdue"] else "#e67a1e"
                st.markdown(
                    f"""
                    <div class="cmd-card" style="padding: 14px 18px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; border-left: 5px solid {border_c} !important;">
                        <div>
                            <span style="font-weight: 800; color: #1c1712; font-size: 0.98rem;">{t['title']}</span>
                            <span style="margin-left: 8px;">{badge_p}</span>
                        </div>
                        <div style="font-size: 0.82rem; font-weight: 700; color: {'#8c1d1d' if t['is_overdue'] else '#726556'};">{overdue_mark}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with bot_col2:
        st.markdown(
            """
            <div style="font-size: 1.12rem; font-weight: 850; color: #1c1712; margin-bottom: 12px; display: flex; align-items: center; gap: 8px;">
                <span>🎯</span><span>Today's Habit Check-in</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            matrix = get_weekly_matrix()
            habits_data = matrix.get("habits", [])
        except Exception:
            habits_data = []

        if not habits_data:
            st.caption("No active habits created yet. Set up daily habits in the Habit Tracker!")
        else:
            today_iso = date.today().isoformat()
            for h in habits_data[:5]:
                is_done = h["history"][-1] if h.get("history") else False
                streak = h.get("current_streak", 0)
                h_name = h.get("name", "Habit")
                h_id = h.get("id")

                border_color = "#2e7d5b" if is_done else "#e67a1e"
                status_text = "Done Today" if is_done else "Pending"

                with st.container():
                    st.markdown(
                        f"""
                        <div class="cmd-card" style="border-left: 5px solid {border_color} !important; padding: 14px 18px; margin-bottom: 10px;">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <div style="font-weight: 800; color: #1c1712; font-size: 0.98rem;">{h_name}</div>
                                    <div style="font-size: 0.80rem; color: #726556; margin-top: 4px;">
                                        🔥 Streak: <b>{streak} days</b> &bull; Status: <b style="color: {'#14532d' if is_done else '#8c400d'};">{status_text}</b>
                                    </div>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    btn_label = f"↩️ Undo Check-in" if is_done else f"✅ Mark Done for Today"
                    btn_type = "secondary" if is_done else "primary"
                    if st.button(btn_label, key=f"dash_habit_{h_id}", use_container_width=True, type=btn_type):
                        toggle_habit_log(h_id, today_iso)
                        st.rerun()
