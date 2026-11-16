"""
AI-Powered Personal Command Center
Main application entry point orchestrating sidebar navigation, custom styling,
database lifecycle, and multi-view routing.
"""

import os
import streamlit as st

# Configure wide-layout SaaS dashboard
st.set_page_config(
    page_title="AI Personal Command Center",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database.schema import init_db
from config.settings import OPENAI_API_KEY, OPENAI_MODEL, DB_PATH
from ui.styles import CUSTOM_CSS
from ui.views import (
    render_dashboard_view,
    render_tasks_view,
    render_expenses_view,
    render_habits_view,
    render_documents_view,
    render_assistant_view,
)

# 1. Initialize Database Schema
init_db()

# 2. Inject Custom SaaS Stylesheet
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# 3. Sidebar Navigation & Global Controls
with st.sidebar:
    # Modern Branded Header Card
    st.markdown(
        """
        <div class="sidebar-header-card">
            <div style="flex-shrink: 0;">
                <img src="app/static/assets/logo.png" onerror="this.style.display='none'" style="width: 44px; height: 44px; border-radius: 10px; object-fit: cover;" />
            </div>
            <div>
                <div style='font-size: 1.15rem; font-weight: 800; color: #0f172a; letter-spacing: -0.02em; line-height: 1.2;'>
                    Command Center
                </div>
                <div style='font-size: 0.72rem; color: #4f46e5; font-weight: 700; letter-spacing: 0.06em; margin-top: 2px;'>
                    AI EXECUTIVE SUITE
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar Quick Dismiss Hint / Info Bar
    dismiss_col1, dismiss_col2 = st.columns([0.75, 0.25])
    with dismiss_col1:
        st.caption("👈 Use arrow at top-left to collapse/expand")
    with dismiss_col2:
        if st.button("✕", help="Collapse or dismiss side panel instructions", key="sidebar_close_btn"):
            st.toast("Tip: Click the ‹ arrow at the very top-left corner of the window anytime to collapse the sidebar for full-screen view!", icon="💡")

    st.markdown("<div class='sidebar-section-title'>NAVIGATION WORKSPACES</div>", unsafe_allow_html=True)

    # Navigation Menu
    nav_options = [
        "⚡ Executive Dashboard",
        "📋 Task Management",
        "💰 Financial Intelligence",
        "🎯 Habit & Streaks",
        "📄 Document Intelligence",
        "🤖 AI Assistant & Voice",
    ]

    # Handle quick navigation override from dashboard cards
    override_view = st.session_state.get("nav_override")
    # Normalize legacy overrides
    if override_view in ["🤖 AI Assistant", "🎙️ Voice Agent"]:
        override_view = "🤖 AI Assistant & Voice"

    if override_view in nav_options:
        default_idx = nav_options.index(override_view)
        # Clean up override so radio controls future clicks
        st.session_state.pop("nav_override", None)
    else:
        default_idx = 0

    nav_selection = st.radio(
        "Navigation",
        options=nav_options,
        index=default_idx,
        label_visibility="collapsed",
        key="main_nav_radio",
    )

    st.markdown("<hr style='margin: 16px 0; border: none; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)

    st.markdown("<div class='sidebar-section-title'>INTELLIGENCE & SETTINGS</div>", unsafe_allow_html=True)

    # System & AI Configuration Drawer
    with st.expander("⚙️ AI Model & API Key", expanded=False):
        current_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()
        has_key = bool(current_key and current_key != "your_openai_api_key_here")

        if has_key:
            st.success("🟢 OpenAI API: Connected")
        else:
            st.info("🟡 Mode: Built-in Offline Intelligence")

        existing_display_val = current_key if has_key else ""
        new_api_key = st.text_input(
            "OpenAI API Key",
            value=existing_display_val,
            type="password",
            placeholder="sk-proj-...",
            help="Your key is stored securely in your local session.",
            key="sidebar_openai_key_input",
        )
        if new_api_key != existing_display_val:
            os.environ["OPENAI_API_KEY"] = new_api_key.strip()
            st.rerun()

        model_name = st.selectbox(
            "AI Model",
            options=["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
            index=0,
        )
        os.environ["OPENAI_MODEL"] = model_name

        st.caption(f"📁 Local Database: `{DB_PATH.name}`")

    # Onboarding Sample Data Generator
    with st.expander("🛠️ Sample Data Demo", expanded=False):
        st.caption("Generate demo tasks, expenses, and habits to immediately test analytics.")
        if st.button("🌱 Populate Sample Data", use_container_width=True):
            from datetime import date, timedelta
            from services.task_service import create_task, mark_task_status
            from services.expense_service import add_transaction
            from services.habit_service import create_habit, log_habit_progress

            today = date.today()
            t_str = today.isoformat()
            y_str = (today - timedelta(days=1)).isoformat()
            d2_str = (today - timedelta(days=2)).isoformat()
            tmrw_str = (today + timedelta(days=1)).isoformat()

            # Tasks
            t1 = create_task("Quarterly financial strategy review", "Urgent", tmrw_str, "Review budget vs actuals")
            t2 = create_task("Update cloud architecture diagrams", "High", tmrw_str, "Migrate to high-availability cluster")
            t3 = create_task("Submit annual insurance renewal", "Medium", y_str, "Past due policy check")
            t4 = create_task("Deploy production build 1.4", "Urgent", y_str, "CI/CD pipeline test")
            mark_task_status(t4, "Completed")

            # Expenses
            add_transaction("Income", "Salary", 7500.0, t_str, "Monthly Direct Deposit")
            add_transaction("Income", "Freelance", 1200.0, d2_str, "API Consulting Invoice #104")
            add_transaction("Expense", "Housing", 2100.0, t_str, "Monthly Rent")
            add_transaction("Expense", "Food & Dining", 320.0, t_str, "Whole Foods groceries")
            add_transaction("Expense", "Transportation", 85.0, y_str, "Uber rides and subway pass")
            add_transaction("Expense", "Utilities", 145.0, d2_str, "High-speed fiber internet")
            add_transaction("Expense", "Entertainment", 35.0, d2_str, "Streaming subscriptions")

            # Habits
            h1 = create_habit("Morning Meditation (15m)", "Daily mindfulness", "Daily", 1)
            h2 = create_habit("Deep Work Session (2h)", "Uninterrupted focus", "Daily", 1)
            h3 = create_habit("Exercise & Movement", "Strength & cardio routine", "Daily", 1)

            for d in [today - timedelta(days=i) for i in range(4)]:
                log_habit_progress(h1, d.isoformat(), 1)
                log_habit_progress(h2, d.isoformat(), 1)

            st.success("Sample data generated! Explore the dashboard and charts.")
            st.rerun()

    st.markdown(
        """
        <div style='margin-top: 24px; padding: 12px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; font-size: 0.75rem; color: #64748b; text-align: center;'>
            <div style="font-weight: 700; color: #334155;">Command Center v1.0.0</div>
            <div>Light Theme &bull; Local SQLite &bull; Python 3.14</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 4. View Routing
if nav_selection == "⚡ Executive Dashboard":
    render_dashboard_view()
elif nav_selection == "📋 Task Management":
    render_tasks_view()
elif nav_selection == "💰 Financial Intelligence":
    render_expenses_view()
elif nav_selection == "🎯 Habit & Streaks":
    render_habits_view()
elif nav_selection == "📄 Document Intelligence":
    render_documents_view()
elif nav_selection == "🤖 AI Assistant & Voice":
    render_assistant_view()
