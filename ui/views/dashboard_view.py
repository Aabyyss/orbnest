"""
Dashboard View
Executive overview displaying real-time productivity, financial health,
habit progress, interactive module showcases, and proactive smart notifications.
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
    # 1. Top Glassmorphic Hero Banner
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

    # 4. Interactive Feature Showcase (Visual Cards with Custom Art)
    st.markdown("### 🚀 Command Modules & Capabilities")
    st.caption("Explore the integrated intelligence engines powering your productivity ecosystem.")

    feat_cols_1 = st.columns(3)

    # Card 1: Task Intelligence
    with feat_cols_1[0]:
        img_tasks = BASE_DIR / "assets" / "card_tasks.png"
        if img_tasks.exists():
            st.image(str(img_tasks), use_container_width=True)
        st.markdown(
            """
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-low">Priorities & Deadlines</span>
                <h4 style="margin: 6px 0 4px 0; color: #f8fafc;">📋 Task Velocity Manager</h4>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">
                    Track commitments with automated countdowns, priority sorting, and overdue detection.
                </p>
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
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-completed">Cash Flow & Savings</span>
                <h4 style="margin: 6px 0 4px 0; color: #f8fafc;">💰 Financial Intelligence</h4>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">
                    Monitor income and expenses with smart keyword auto-categorization and breakdown charts.
                </p>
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
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-medium">Streaks & Discipline</span>
                <h4 style="margin: 6px 0 4px 0; color: #f8fafc;">🎯 Habit & Streak Engine</h4>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">
                    Build routines with an interactive 7-day matrix and consecutive streak analytics.
                </p>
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
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-low">PyMuPDF & RAG</span>
                <h4 style="margin: 6px 0 4px 0; color: #f8fafc;">📄 Document Intelligence</h4>
                <p style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px;">
                    Ingest PDFs and TXTs to extract key takeaways and perform semantic Q&A.
                </p>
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
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-urgent">Executive LLM Memory</span>
                <h4 style="margin: 6px 0 4px 0; color: #0f172a;">🤖 AI Chief of Staff</h4>
                <p style="color: #475569; font-size: 0.85rem; margin-bottom: 8px;">
                    Conversational agent with direct real-time visibility into your tasks, finances, and habits.
                </p>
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
            <div style="padding: 4px 6px 12px 6px;">
                <span class="badge badge-completed">Urdu • Saraiki • EN • KO</span>
                <h4 style="margin: 6px 0 4px 0; color: #0f172a;">🎙️ Voice & Action Console</h4>
                <p style="color: #475569; font-size: 0.85rem; margin-bottom: 8px;">
                    Speak in Urdu, Saraiki, Korean, or English with live action execution and voice feedback.
                </p>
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
        st.markdown("### 📊 Cash Flow & Financial Trends")
        trends = get_monthly_trends(num_months=6)
        trend_fig = build_income_vs_expense_chart(trends)
        st.plotly_chart(trend_fig, width="stretch")

        st.markdown("### 🎯 Priority Task Focus")
        pending_tasks = get_all_tasks(status="Pending", sort_by="priority DESC")
        if pending_tasks:
            for task in pending_tasks[:4]:
                t_cols = st.columns([0.65, 0.20, 0.15])
                with t_cols[0]:
                    badge = get_priority_badge_html(task["priority"])
                    overdue_tag = " <span style='color: #f87171; font-weight: 700;'>[OVERDUE]</span>" if task["is_overdue"] else ""
                    st.markdown(
                        f"""
                        <div style='padding-top: 6px;'>
                            <strong>{task['title']}</strong> {badge}{overdue_tag}
                            <div style='font-size: 0.8rem; color: #94a3b8;'>Due: {task['due_date']}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with t_cols[1]:
                    if st.button("✓ Done", key=f"dash_complete_{task['id']}"):
                        mark_task_status(task["id"], "Completed")
                        st.rerun()
                with t_cols[2]:
                    if task["description"]:
                        st.caption(task["description"][:30] + "...")
        else:
            st.info("🎉 All caught up! No urgent pending tasks.")

    with right_col:
        st.markdown("### ⏱️ Productivity Velocity")
        gauge_fig = build_productivity_gauge(task_metrics["completion_rate"])
        st.plotly_chart(gauge_fig, width="stretch")

        st.markdown("### ⚡ Today's Habits Checklist")
        active_habits = get_habits(active_only=True)
        today_iso = date.today().isoformat()

        if active_habits:
            with db_session() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT habit_id FROM habit_logs WHERE date = ? AND completed_count > 0",
                    (today_iso,),
                )
                done_ids = {r["habit_id"] for r in cursor.fetchall()}

            for h in active_habits[:5]:
                is_done = h["id"] in done_ids
                h_col1, h_col2 = st.columns([0.7, 0.3])
                with h_col1:
                    icon = "✅" if is_done else "⭕"
                    st.markdown(
                        f"<div style='padding-top: 8px;'>{icon} <strong>{h['name']}</strong></div>",
                        unsafe_allow_html=True,
                    )
                with h_col2:
                    btn_label = "Undo" if is_done else "Check"
                    if st.button(btn_label, key=f"dash_habit_{h['id']}"):
                        toggle_habit_log(h["id"], today_iso)
                        st.rerun()
        else:
            st.info("No habits defined yet. Head to the Habits tab to start building routines!")

    st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

    # 6. Daily Executive Briefing Accordion Box
    with st.expander("📰 Read Today's Full Executive Briefing", expanded=False):
        briefing_text = generate_daily_briefing()
        st.markdown(
            f"""
            <div style="background: rgba(15, 23, 42, 0.7); border: 1px solid rgba(56, 189, 248, 0.25); border-radius: 12px; padding: 18px 24px; line-height: 1.7;">
                {briefing_text}
            </div>
            """,
            unsafe_allow_html=True,
        )
