"""
Dashboard View
Executive overview displaying real-time productivity, financial health,
habit progress, interactive module showcases, and proactive smart notifications.
Optimized for the aesthetic SaaS Light Theme.
"""

from datetime import date
from pathlib import Path
import streamlit as st
from ui.components import render_hero_banner, render_metric_card, render_alert_banner, get_priority_badge_html
from services.task_service import get_task_metrics, get_all_tasks, mark_task_status
from services.expense_service import get_financial_summary
from services.habit_service import get_habit_metrics, get_habits, toggle_habit_log, get_weekly_matrix
from services.notification_service import get_active_notifications, generate_daily_briefing
from services.analytics_service import build_productivity_gauge

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_dashboard_view() -> None:
    """Renders the visually engaging executive command dashboard."""
    # 1. Top Hero Banner
    render_hero_banner(
        title="Personal Command Center",
        subtitle="Unify productivity, financial health, habits, and multilingual voice intelligence in one hub.",
        badge="Live & Operational",
    )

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
    except Exception:
        pass  # Silently skip if notification service has issues

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # 3. Top Executive KPI Metric Cards
    task_metrics = get_task_metrics()
    fin_summary = get_financial_summary()
    habit_metrics = get_habit_metrics()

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
            value=f"${net_val:,.2f}",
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

    # 4. Interactive Command Modules (Light theme card styling with crisp dark headings)
    st.markdown("### 🚀 Command Workspaces & Intelligence Modules")
    st.caption("Quickly navigate to specialized operations centers across your productivity ecosystem.")

    feat_cols_1 = st.columns(3)

    # Card 1: Task Intelligence
    with feat_cols_1[0]:
        img_tasks = BASE_DIR / "assets" / "card_tasks.png"
        if img_tasks.exists():
            st.image(str(img_tasks), use_container_width=True)
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-low">Priorities & Deadlines</span>
                <div class="module-card-title">📋 Task Velocity Manager</div>
                <div class="module-card-desc">
                    Track commitments with automated countdowns, priority sorting, and overdue detection.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Task Board →", key="btn_goto_tasks", use_container_width=True):
            st.session_state["nav_override"] = "📋 Task Management"
            st.rerun()

    # Card 2: Financial Intelligence
    with feat_cols_1[1]:
        img_fin = BASE_DIR / "assets" / "card_finance.png"
        if img_fin.exists():
            st.image(str(img_fin), use_container_width=True)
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

    # Card 3: Habit Tracking
    with feat_cols_1[2]:
        img_habits = BASE_DIR / "assets" / "card_habits.png"
        if img_habits.exists():
            st.image(str(img_habits), use_container_width=True)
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

    feat_cols_2 = st.columns(3)

    # Card 4: Document Intelligence
    with feat_cols_2[0]:
        img_docs = BASE_DIR / "assets" / "card_docs.png"
        if img_docs.exists():
            st.image(str(img_docs), use_container_width=True)
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-low">PyMuPDF & RAG</span>
                <div class="module-card-title">📄 Document Intelligence</div>
                <div class="module-card-desc">
                    Ingest PDFs and TXTs to extract key takeaways and perform semantic Q&A.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Document Hub →", key="btn_goto_docs", use_container_width=True):
            st.session_state["nav_override"] = "📄 Document Intelligence"
            st.rerun()

    # Card 5: AI Chief of Staff & Voice Intelligence
    with feat_cols_2[1]:
        img_ast = BASE_DIR / "assets" / "card_assistant.png"
        if img_ast.exists():
            st.image(str(img_ast), use_container_width=True)
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-urgent">Executive LLM Memory</span>
                <div class="module-card-title">🤖 AI Chief of Staff</div>
                <div class="module-card-desc">
                    Conversational agent with direct real-time visibility into your tasks, finances, and habits.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Chat with Assistant →", key="btn_goto_assistant", use_container_width=True):
            st.session_state["nav_override"] = "🤖 AI Assistant & Voice"
            st.rerun()

    # Card 6: Multilingual Voice Console
    with feat_cols_2[2]:
        img_voice = BASE_DIR / "assets" / "card_voice.png"
        if img_voice.exists():
            st.image(str(img_voice), use_container_width=True)
        st.markdown(
            """
            <div class="module-card">
                <span class="badge badge-completed">Urdu • Saraiki • EN • KO</span>
                <div class="module-card-title">🎙️ Voice & Action Console</div>
                <div class="module-card-desc">
                    Speak in Urdu, Saraiki, Korean, or English with live action execution and voice feedback.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Voice Console →", key="btn_goto_voice", use_container_width=True):
            st.session_state["nav_override"] = "🤖 AI Assistant & Voice"
            st.rerun()

    st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

    # 5. Execution Health Gauge & Operational Velocity (Extej & Abron Studio Inspired)
    gauge_col, pulse_col = st.columns([1, 1])
    with gauge_col:
        st.markdown("### ⚡ Execution & Health Gauge")
        st.plotly_chart(build_productivity_gauge(task_metrics["completion_rate"]), use_container_width=True)

    with pulse_col:
        st.markdown("### 📊 Operational Velocity")
        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 22px 24px; min-height: 240px; display: flex; flex-direction: column; justify-content: space-between; border-left: 5px solid #e67a1e !important;">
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
                        <div style="font-size: 0.76rem; color: #e67a1e; font-weight: 750; margin-top: 2px;">{habit_metrics['top_habit'][:16]}</div>
                    </div>
                </div>
                <div style="font-size: 0.84rem; color: #4a3e33; line-height: 1.45; background: #fffdfa; border: 1px dashed #d8cec0; border-radius: 10px; padding: 8px 12px;">
                    💡 <b>Executive Pulse:</b> You have <b>{task_metrics['active']} active commitments</b> ({task_metrics['overdue']} overdue) with a <b>{fin_summary['savings_rate']}% monthly savings rate</b>.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 6. Urgent Task Watchlist & Today's Habit Matrix
    bot_col1, bot_col2 = st.columns([1.2, 1.0])

    with bot_col1:
        st.markdown("### ⏳ High Priority & Overdue Deliverables")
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
                        <div style="font-size: 0.82rem; font-weight: 700; color: {'#8c1d1d' if t['is_overdue'] else '#726556'};">
                            {overdue_mark}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with bot_col2:
        st.markdown("### 🎯 Today's Habit Check-in")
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
