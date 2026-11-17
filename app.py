"""
AI-Powered Personal Command Center
Main application entry point orchestrating sidebar navigation, custom styling,
database lifecycle, and multi-view routing.
"""

import os
import base64
from pathlib import Path
import streamlit as st

# Initialize sidebar state in session (persisted across reruns)
if "sidebar_state" not in st.session_state:
    st.session_state["sidebar_state"] = "expanded"

# Helper to safely load logo as Base64 URI (prevents broken image in UI)
_logo_file = Path(__file__).resolve().parent / "assets" / "logo.png"
_logo_b64 = ""
if _logo_file.exists():
    try:
        _logo_b64 = base64.b64encode(_logo_file.read_bytes()).decode()
    except Exception:
        pass

_logo_img_tag = (
    f'<img src="data:image/png;base64,{_logo_b64}" style="width: 44px; height: 44px; border-radius: 12px; object-fit: cover; box-shadow: 0 2px 8px rgba(45,36,24,0.12);" />'
    if _logo_b64
    else '<div style="width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #b8860b, #7a5f35); display: flex; align-items: center; justify-content: center; font-size: 1.4rem; color: #fff;">⚡</div>'
)

# Configure wide-layout SaaS dashboard with persisted sidebar state
st.set_page_config(
    page_title="AI Personal Command Center",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state=st.session_state["sidebar_state"],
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

# 3. Navigation Configuration
NAV_OPTIONS = [
    "⚡ Executive Dashboard",
    "📋 Task Management",
    "💰 Financial Intelligence",
    "🎯 Habit & Streaks",
    "📄 Document Intelligence",
    "🤖 AI Assistant & Voice",
]

# Ensure active navigation state exists
if "selected_view" not in st.session_state:
    st.session_state["selected_view"] = NAV_OPTIONS[0]

# Check if a card or button requested a view jump
if "nav_override" in st.session_state and st.session_state["nav_override"]:
    target = st.session_state.pop("nav_override")
    if target in ["🤖 AI Assistant", "🎙️ Voice Agent"]:
        target = "🤖 AI Assistant & Voice"
    if target in NAV_OPTIONS:
        st.session_state["selected_view"] = target

current_selection = st.session_state["selected_view"]
current_index = NAV_OPTIONS.index(current_selection) if current_selection in NAV_OPTIONS else 0

# 4. Top Quick Navigation Bar (Easy 1-click access without needing sidebar)
top_col_tabs, top_col_side = st.columns([0.88, 0.12])
# Sidebar toggle button in the right column
with top_col_side:
    if st.button("🔀 Toggle Sidebar", use_container_width=True):
        # Flip persisted sidebar state and rerun
        st.session_state["sidebar_state"] = (
            "collapsed" if st.session_state.get("sidebar_state", "expanded") == "expanded" else "expanded"
        )
        st.rerun()
with top_col_tabs:
    # Render clean quick-switch buttons for effortless navigation
    btn_cols = st.columns(len(NAV_OPTIONS))
    for i, opt in enumerate(NAV_OPTIONS):
        with btn_cols[i]:
            short_label = opt.split(" ", 1)[0] + " " + opt.split(" ", 1)[1].split()[0]
            is_active = (opt == current_selection)
            btn_type = "primary" if is_active else "secondary"
            if st.button(short_label, key=f"top_nav_{i}", use_container_width=True, type=btn_type):
                st.session_state["selected_view"] = opt
                st.rerun()

st.markdown("<hr style='margin: 8px 0 16px 0; border: none; border-top: 1px solid #e2e8f0;'>", unsafe_allow_html=True)

# 5. Sidebar Navigation & Global Controls
with st.sidebar:
    # Sidebar Header Card (Cream Aesthetic with sharp high-res logo)
    st.markdown(
        f"""
        <div class="sidebar-header-card">
            <div style="flex-shrink: 0;">
                {_logo_img_tag}
            </div>
            <div>
                <div style='font-size: 1.15rem; font-weight: 800; color: #2d2418; letter-spacing: -0.02em;'>
                    Command Center
                </div>
                <div style='font-size: 0.72rem; color: #b8860b; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;'>
                    EXECUTIVE AI SUITE
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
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
        <div style='margin-top: 24px; padding: 14px; background: #fffdf8; border: 1.5px solid #e8e0d4; border-radius: 14px; font-size: 0.78rem; color: #7a6f63; text-align: center; box-shadow: 0 1px 4px rgba(45,36,24,0.03);'>
            <div style="font-weight: 800; color: #2d2418; font-size: 0.85rem;">Command Center v1.0.0</div>
            <div style="margin-top: 2px;">Cream Aesthetic &bull; Local SQLite &bull; Python 3.14</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 6. View Routing
active_view = st.session_state["selected_view"]

if active_view == "⚡ Executive Dashboard":
    render_dashboard_view()
elif active_view == "📋 Task Management":
    render_tasks_view()
elif active_view == "💰 Financial Intelligence":
    render_expenses_view()
elif active_view == "🎯 Habit & Streaks":
    render_habits_view()
elif active_view == "📄 Document Intelligence":
    render_documents_view()
elif active_view == "🤖 AI Assistant & Voice":
    render_assistant_view()
