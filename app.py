"""
AI-Powered Personal Command Center
Main application entry point orchestrating sidebar navigation, custom styling,
database lifecycle, and multi-view routing.
"""

import os

import streamlit as st

# Initialize sidebar state in session (persisted across reruns)
if "sidebar_state" not in st.session_state:
    st.session_state["sidebar_state"] = "expanded"

from ui.branding import logo_img_tag

# Logo: glass-gradient mark matching the pastel layout (assets/logo.png)
_logo_img_tag = logo_img_tag(46, 16)

# Configure wide-layout SaaS dashboard with persisted sidebar state
st.set_page_config(
    page_title="Orbnest — your cozy space to stay on track",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state=st.session_state["sidebar_state"],
)

from database.schema import init_db
from database.auth import (
    change_password,
    delete_session,
    init_auth_db,
    resolve_session,
    user_db_path,
)
from database.connection import active_db_path, set_active_db
from config.settings import OPENAI_API_KEY, OPENAI_MODEL
from ui.styles import CUSTOM_CSS
from ui.glass_theme import GLASS_CSS
from ui.dark_theme import DARK_GLASS_CSS
from ui.auth_view import render_auth_gate
from ui.views import (
    render_dashboard_view,
    render_tasks_view,
    render_expenses_view,
    render_habits_view,
    render_documents_view,
    render_assistant_view,
    render_study_view,
    render_notes_view,
)

# Initialize App Theme & PWA Head Tags
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "☀️ Cozy Cream"

st.markdown(
    """
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <meta name="theme-color" content="#231a38">
        <meta name="apple-mobile-web-app-capable" content="yes">
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
        <link rel="manifest" href="data:application/manifest+json;charset=utf-8,%7B%22name%22%3A%22Orbnest%22%2C%22short_name%22%3A%22Orbnest%22%2C%22start_url%22%3A%22%2F%22%2C%22display%22%3A%22standalone%22%2C%22theme_color%22%3A%22%23231a38%22%7D">
    </head>
    """,
    unsafe_allow_html=True,
)

# 1. Inject Theme Stylesheets
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
if st.session_state["app_theme"] == "🌙 Midnight Velvet":
    st.markdown(DARK_GLASS_CSS, unsafe_allow_html=True)
else:
    st.markdown(GLASS_CSS, unsafe_allow_html=True)

# 2. Accounts: a persistent token keeps each device signed in across reloads
init_auth_db()
if not st.session_state.get("auth_user"):
    _token = st.query_params.get("s")
    _account = resolve_session(_token)
    if _account:
        st.session_state["auth_user"] = _account["username"]
        st.session_state["auth_name"] = _account["display_name"] or _account["username"]
    else:
        render_auth_gate()
        st.stop()

# 3. Point every service at this account's private database, then migrate it
set_active_db(user_db_path(st.session_state["auth_user"]))
init_db()

# 3. Navigation Configuration
NAV_OPTIONS = [
    "⚡ Executive Dashboard",
    "🤖 AI Nova",
    "📝 iPad Notes",
    "⏱️ Study & Focus Partner",
    "📋 Task Management",
    "💰 Financial Intelligence",
    "🎯 Habit & Streaks",
    "📄 Document Intelligence",
]

# Ensure active navigation state exists and is valid
if "selected_view" not in st.session_state or st.session_state["selected_view"] not in NAV_OPTIONS:
    old_val = st.session_state.get("selected_view", "")
    if "Nova" in old_val or "Assistant" in old_val:
        st.session_state["selected_view"] = "🤖 AI Nova"
    elif "Notes" in old_val:
        st.session_state["selected_view"] = "📝 iPad Notes"
    elif "Study" in old_val or "Partner" in old_val:
        st.session_state["selected_view"] = "⏱️ Study & Focus Partner"
    elif "Task" in old_val:
        st.session_state["selected_view"] = "📋 Task Management"
    elif "Finan" in old_val or "Expense" in old_val:
        st.session_state["selected_view"] = "💰 Financial Intelligence"
    elif "Habit" in old_val:
        st.session_state["selected_view"] = "🎯 Habit & Streaks"
    elif "Doc" in old_val:
        st.session_state["selected_view"] = "📄 Document Intelligence"
    else:
        st.session_state["selected_view"] = NAV_OPTIONS[0]

# Check if a card or button requested a view jump
if "nav_override" in st.session_state and st.session_state["nav_override"]:
    target = st.session_state.pop("nav_override")
    if target in ["🤖 AI Assistant", "🤖 AI Assistant & Voice", "🎙️ Voice Agent", "🎙️ Voice & Action Console", "🤖 AI Nova"]:
        target = "🤖 AI Nova"
    elif target in ["📝 iPad Notes", "📝 Notes"]:
        target = "📝 iPad Notes"
    if target in NAV_OPTIONS:
        st.session_state["selected_view"] = target

current_selection = st.session_state["selected_view"]
current_index = NAV_OPTIONS.index(current_selection) if current_selection in NAV_OPTIONS else 0

# 5. Sidebar Navigation & Global Controls
with st.sidebar:
    # Sidebar Header Card (Orbnest Lavender & Gold Branding)
    st.markdown(
        f"""
        <div class="sidebar-header-card">
            <div style="flex-shrink: 0;">
                {_logo_img_tag}
            </div>
            <div>
                <div style='font-size: 1.25rem; font-weight: 850; color: #2d2418; letter-spacing: -0.02em;'>
                    Orbnest
                </div>
                <div style='font-size: 0.72rem; color: #8063b5; font-weight: 750; letter-spacing: 0.02em;'>
                    your cozy space to stay on track
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # Signed-in account chip (Clean full-width)
    st.markdown(
        f"<div class='account-chip' style='width: 100%; text-align: center; margin-bottom: 8px;'>👤 {st.session_state.get('auth_name', st.session_state['auth_user'])}</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='sidebar-section-title'>NAVIGATION WORKSPACES</div>", unsafe_allow_html=True)

    # Bigger, bolder, modern navigation items (like YouTube & Instagram)
    for opt in NAV_OPTIONS:
        is_active = (opt == current_selection)
        btn_type = "primary" if is_active else "secondary"
        if st.button(
            opt,
            key=f"side_nav_btn_{opt}",
            use_container_width=True,
            type=btn_type,
        ):
            st.session_state["selected_view"] = opt
            st.rerun()

    st.markdown("<hr style='margin: 16px 0; border: none; border-top: 1px solid #e8e0d4;'>", unsafe_allow_html=True)
    st.markdown("<div class='sidebar-section-title'>INTELLIGENCE & SETTINGS</div>", unsafe_allow_html=True)

    # Theme Switcher (Cozy Cream vs Midnight Velvet Dark Mode)
    theme_choice = st.radio(
        "Theme Palette",
        options=["☀️ Cozy Cream", "🌙 Midnight Velvet"],
        index=0 if st.session_state["app_theme"] == "☀️ Cozy Cream" else 1,
        horizontal=True,
        key="radio_app_theme_sidebar",
        label_visibility="collapsed",
    )
    if theme_choice != st.session_state["app_theme"]:
        st.session_state["app_theme"] = theme_choice
        st.rerun()

    # System & AI Configuration Drawer
    with st.expander("⚙️ AI Intelligence Engine", expanded=False):
        current_provider = os.getenv("AI_PROVIDER", "Built-in Offline Intelligence").strip()
        provider_options = [
            "🟢 Built-in Offline Intelligence (100% Free, Zero Setup)",
            "⚡ Groq Cloud (Free Ultra-Fast Llama-3.3 70B)",
            "🌐 OpenRouter (Free Open-Source LLMs)",
            "💻 Ollama Local (100% Free Local Offline LLM)",
            "🔑 OpenAI (Paid API Key: GPT-4o / GPT-4o-mini)",
        ]

        match_idx = 0
        for i, opt in enumerate(provider_options):
            if ("Groq" in opt and "groq" in current_provider.lower()) or \
               ("OpenRouter" in opt and "openrouter" in current_provider.lower()) or \
               ("Ollama" in opt and "ollama" in current_provider.lower()) or \
               ("OpenAI" in opt and "openai" in current_provider.lower()):
                match_idx = i
                break

        selected_prov_label = st.selectbox(
            "Select AI Engine",
            options=provider_options,
            index=match_idx,
            help="Choose how the AI Assistant answers. 'Built-in Offline' is always free with zero setup!",
        )

        # 1. Built-in Offline
        if "Built-in" in selected_prov_label:
            os.environ["AI_PROVIDER"] = "Built-in Offline Intelligence"
            st.success("🟢 100% Free & Private — No API key or payment needed.")
            st.caption("Answers all task, expense, habit, and document queries with direct database actions.")

        # 2. Groq (Free LLM)
        elif "Groq" in selected_prov_label:
            os.environ["AI_PROVIDER"] = "Groq"
            st.info("⚡ **Groq is 100% Free** with instant responses powered by LPU hardware!")
            st.caption("Get a free API key at [console.groq.com](https://console.groq.com/keys) (No credit card required).")
            existing_groq_key = os.getenv("GROQ_API_KEY", "").strip()
            new_groq_key = st.text_input(
                "Groq Free API Key",
                value=existing_groq_key,
                type="password",
                placeholder="gsk_...",
                key="sidebar_groq_key_input",
            )
            if new_groq_key != existing_groq_key:
                os.environ["GROQ_API_KEY"] = new_groq_key.strip()
                st.rerun()

            groq_model = st.selectbox(
                "Groq Model (Free)",
                options=["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
                index=0,
            )
            os.environ["GROQ_MODEL"] = groq_model

        # 3. OpenRouter (Free models)
        elif "OpenRouter" in selected_prov_label:
            os.environ["AI_PROVIDER"] = "OpenRouter"
            st.info("🌐 **OpenRouter Free Tier** offers free access to open-source models.")
            st.caption("Get a free key at [openrouter.ai/keys](https://openrouter.ai/keys).")
            existing_or_key = os.getenv("OPENROUTER_API_KEY", "").strip()
            new_or_key = st.text_input(
                "OpenRouter Free API Key",
                value=existing_or_key,
                type="password",
                placeholder="sk-or-v1-...",
                key="sidebar_openrouter_key_input",
            )
            if new_or_key != existing_or_key:
                os.environ["OPENROUTER_API_KEY"] = new_or_key.strip()
                st.rerun()

            or_model = st.selectbox(
                "OpenRouter Free Model",
                options=[
                    "meta-llama/llama-3.2-3b-instruct:free",
                    "google/gemini-2.0-flash-exp:free",
                    "mistralai/mistral-7b-instruct:free",
                ],
                index=0,
            )
            os.environ["OPENROUTER_MODEL"] = or_model

        # 4. Ollama Local
        elif "Ollama" in selected_prov_label:
            os.environ["AI_PROVIDER"] = "Ollama"
            st.info("💻 **Ollama runs 100% locally** on your PC. Completely free and offline.")
            ollama_url = st.text_input("Ollama Endpoint", value="http://localhost:11434/v1")
            ollama_mod = st.text_input("Model Name", value="llama3.2")
            os.environ["OLLAMA_BASE_URL"] = ollama_url
            os.environ["OLLAMA_MODEL"] = ollama_mod

        # 5. OpenAI
        elif "OpenAI" in selected_prov_label:
            os.environ["AI_PROVIDER"] = "OpenAI"
            current_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()
            existing_display_val = current_key if current_key and current_key != "your_openai_api_key_here" else ""
            new_api_key = st.text_input(
                "OpenAI API Key (Paid)",
                value=existing_display_val,
                type="password",
                placeholder="sk-proj-...",
                help="Requires funded OpenAI developer platform account.",
                key="sidebar_openai_key_input",
            )
            if new_api_key != existing_display_val:
                os.environ["OPENAI_API_KEY"] = new_api_key.strip()
                st.rerun()

            model_name = st.selectbox(
                "OpenAI Model",
                options=["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
                index=0,
            )
            os.environ["OPENAI_MODEL"] = model_name

        st.caption(f"📁 Your database: `{active_db_path().name}`")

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

    # Account security: change the password without touching the database
    with st.expander("🔐 Account & Security", expanded=False):
        st.caption(
            f"Signed in as **{st.session_state.get('auth_name', st.session_state['auth_user'])}** · "
            f"private database `{active_db_path().name}`"
        )
        # Account security: change password
        with st.form("change_password_form"):
            current_pw = st.text_input("Current password", type="password", key="pw_current")
            new_pw = st.text_input("New password", type="password", key="pw_new")
            confirm_pw = st.text_input("Confirm new password", type="password", key="pw_confirm")
            update_pw = st.form_submit_button("Update password", type="primary", use_container_width=True)
        if update_pw:
            try:
                if new_pw != confirm_pw:
                    raise ValueError("New passwords do not match.")
                change_password(st.session_state["auth_user"], current_pw, new_pw)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.success("Password updated — other signed-in devices stay signed in.")

        st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px dashed rgba(160, 130, 220, 0.3);'>", unsafe_allow_html=True)
        if st.button("🚪 Sign out of Orbnest", key="auth_logout", use_container_width=True):
            delete_session(st.query_params.get("s"))
            st.query_params.clear()
            for _key in ("auth_user", "auth_name", "selected_view", "nav_override"):
                st.session_state.pop(_key, None)
            st.rerun()

    st.markdown(
        """
        <div style='margin-top: 24px; padding: 14px; background: rgba(255,255,255,0.6); border: 1px solid rgba(255,255,255,0.85); border-radius: 18px; font-size: 0.78rem; color: #7a6f63; text-align: center; box-shadow: 0 12px 26px -20px rgba(70,45,90,0.5);'>
            <div style="font-weight: 850; color: #2d2418; font-size: 0.88rem;">Orbnest v1.1.0</div>
            <div style="margin-top: 2px; color: #8063b5; font-weight: 650;">your cozy space to stay on track</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 6. View Routing
active_view = st.session_state.get("selected_view", NAV_OPTIONS[0])

if active_view == "🤖 AI Nova":
    render_assistant_view()
elif active_view == "📝 iPad Notes":
    render_notes_view()
elif active_view == "⏱️ Study & Focus Partner":
    render_study_view()
elif active_view == "📋 Task Management":
    render_tasks_view()
elif active_view == "💰 Financial Intelligence":
    render_expenses_view()
elif active_view == "🎯 Habit & Streaks":
    render_habits_view()
elif active_view == "📄 Document Intelligence":
    render_documents_view()
else:
    # Default to Executive Dashboard with error boundary
    try:
        render_dashboard_view()
    except Exception as exc:
        st.error(f"Error loading Executive Dashboard: {exc}")
        import traceback
        st.code(traceback.format_exc())
