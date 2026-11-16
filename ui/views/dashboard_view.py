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
from services.expense_service import get_financial_summary, get_monthly_trends
from services.habit_service import get_habit_metrics, get_habits, toggle_habit_log
from services.notification_service import get_active_notifications, generate_daily_briefing
from services.analytics_service import build_income_vs_expense_chart, build_productivity_gauge
from database.connection import db_session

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

    # 5. Live Operations Center: Trends, Tasks & Habits
    left_col, right_col = st.columns([1.4, 1.0])

    with left_col:
        st.markdown("### 📊 Cash Flow Trends (Last 6 Months)")
        trends = get_monthly_trends(months_back=6)
        st.plotly_chart(build_income_vs_expense_chart(trends), use_container_width=True)

    with right_col:
        st.markdown("### ⚡ Execution & Health Gauge")
        st.plotly_chart(build_productivity_gauge(task_metrics["completion_rate"]), use_container_width=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 6. Urgent Task Watchlist & Today's Habit Matrix
    bot_col1, bot_col2 = st.columns([1.2, 1.0])

    with bot_col1:
        st.markdown("### ⏳ High Priority & Overdue Deliverables")
        urgent_tasks = get_all_tasks(priority="Urgent") + get_all_tasks(priority="High")
        active_urgent = [t for t in urgent_tasks if t["status"] != "Completed"][:5]

        if not active_urgent:
            st.markdown(
                """
                <div class="cmd-card" style="text-align: center; padding: 24px;">
                    <div style="font-size: 1.5rem; margin-bottom: 6px;">🎉</div>
                    <div style="font-weight: 700; color: #0f172a;">Zero Urgent Fire Drills!</div>
                    <div style="color: #64748b; font-size: 0.85rem;">All critical deliverables are completed or on track.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for t in active_urgent:
                overdue_mark = "⚠️ OVERDUE" if t["is_overdue"] else f"Due: {t['due_date']}"
                badge_p = get_priority_badge_html(t["priority"])
                st.markdown(
                    f"""
                    <div class="task-row {'task-overdue' if t['is_overdue'] else ''}" style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <span style="font-weight: 700; color: #0f172a; font-size: 0.95rem;">{t['title']}</span>
                            <span style="margin-left: 8px;">{badge_p}</span>
                        </div>
                        <div style="font-size: 0.8rem; font-weight: 600; color: {'#e11d48' if t['is_overdue'] else '#64748b'};">
                            {overdue_mark}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with bot_col2:
        st.markdown("### 🎯 Today's Habit Check-in")
        habits = get_habits(active_only=True)
        if not habits:
            st.info("No active habits created yet. Set up daily habits in the Habit Tracker!")
        else:
            today_iso = date.today().isoformat()
            for h in habits[:5]:
                h_col_a, h_col_b = st.columns([0.75, 0.25])
                with h_col_a:
                    st.markdown(f"**{h['name']}**")
                    st.caption(f"Target: {h['target_count']}x &bull; Streak: {h['streak']} days")
                with h_col_b:
                    is_done = (h["today_count"] >= h["target_count"])
                    btn_label = "✅ Done" if is_done else "⭕ Log"
                    if st.button(btn_label, key=f"dash_habit_{h['id']}", use_container_width=True):
                        toggle_habit_log(h["id"], today_iso, target_count=h["target_count"])
                        st.rerun()
