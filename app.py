"""
AI-Powered Personal Command Center
Main application entry point orchestrating sidebar navigation, custom styling,
database lifecycle, and multi-view routing.
"""

import html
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
    delete_all_sessions,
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
    render_today_view,
)

# Initialize App Theme
# (The old <head> block was removed: Streamlit renders markdown inside <body>,
# so those meta/manifest tags never reached the document head.)
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "☀️ Cozy Cream"

# 1. Inject Theme Stylesheets
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
if st.session_state["app_theme"] == "🌙 Midnight Velvet":
    st.markdown(DARK_GLASS_CSS, unsafe_allow_html=True)
else:
    st.markdown(GLASS_CSS, unsafe_allow_html=True)

# 2. Accounts: a persistent token keeps each device signed in across reloads.
# The token is stored in a cookie as well as the ?s= parameter, so opening the
# bare address (a bookmark, a phone home-screen icon) no longer signs you out.
SESSION_COOKIE = "orbnest_session"
SESSION_COOKIE_AGE = 7 * 24 * 60 * 60  # matches database.auth.SESSION_DAYS


def _read_session_cookie() -> str | None:
    try:
        token = st.context.cookies.get(SESSION_COOKIE)
    except Exception:
        return None
    # Some environments (tests, old Streamlit versions) expose a placeholder
    # instead of a real mapping; only a plain string is a usable token.
    return token if isinstance(token, str) and token else None


def _write_session_cookie(token: str) -> None:
    """Sets the session cookie from same-origin JavaScript (once per session)."""
    if not token or not token.replace("-", "").replace("_", "").isalnum():
        return
    if st.session_state.get("session_cookie_written"):
        return
    import streamlit.components.v1 as components

    components.html(
        f"<script>document.cookie='{SESSION_COOKIE}={token}; path=/; "
        f"max-age={SESSION_COOKIE_AGE}; SameSite=Lax';</script>",
        height=0,
    )
    st.session_state["session_cookie_written"] = True


def _clear_session_cookie() -> None:
    """Expires the cookie so a reload cannot silently sign the account back in."""
    import streamlit.components.v1 as components

    components.html(
        f"<script>document.cookie='{SESSION_COOKIE}=; path=/; max-age=0; SameSite=Lax';</script>",
        height=0,
    )


def _sign_out(everywhere: bool = False) -> None:
    """
    Revokes this device's session (or all of them) before showing the gate.

    The URL token is usually already cleared in favour of the cookie, so both
    are revoked — otherwise the saved cookie would sign the user straight back
    in on the next reload.
    """
    username = st.session_state.get("auth_user")
    if everywhere and username:
        delete_all_sessions(username)
    else:
        for candidate in (st.query_params.get("s"), _read_session_cookie()):
            if isinstance(candidate, str) and candidate:
                delete_session(candidate)
    _clear_session_cookie()
    st.session_state.pop("session_cookie_written", None)
    st.query_params.clear()
    for _key in ("auth_user", "auth_name", "selected_view", "nav_override"):
        st.session_state.pop(_key, None)
    st.rerun()


init_auth_db()
if not st.session_state.get("auth_user"):
    _query_token = st.query_params.get("s")
    _cookie_token = _read_session_cookie()
    _account = resolve_session(_query_token) or resolve_session(_cookie_token)
    if _account:
        st.session_state["auth_user"] = _account["username"]
        st.session_state["auth_name"] = _account["display_name"] or _account["username"]
    else:
        render_auth_gate()
        st.stop()

# Keep the cookie in step with the URL token. The URL token is only dropped once
# the cookie has been read back successfully, so a blocked-cookie browser keeps
# working exactly as before.
if st.session_state.get("auth_user"):
    _current_token = st.query_params.get("s")
    if _current_token:
        if _read_session_cookie() == _current_token:
            st.query_params.clear()
        else:
            _write_session_cookie(_current_token)

# 3. Point every service at this account's private database, then migrate it
set_active_db(user_db_path(st.session_state["auth_user"]))
init_db()

# Write any recurring commitment that came due since the last visit (once per
# session, and idempotent, so notifications and budgets see ordinary rows).
if not st.session_state.get("recurring_checked"):
    try:
        from services.recurring_service import materialise_due

        materialise_due()
    except Exception as _recurring_exc:
        from services.diagnostics import log_exception

        log_exception("recurring materialise", _recurring_exc)
    st.session_state["recurring_checked"] = True


def _hydration_reminder_tick() -> None:
    """
    Shows the hydration reminder once its interval has elapsed.

    Runs on every rerun and — wrapped in ``st.fragment`` below — once a minute
    while a tab is open, so the default two-hour cadence fires without the user
    clicking anything. ``pop_due_reminder`` advances the schedule, so one
    reminder is never shown twice.
    """
    try:
        from services.hydration_service import pop_due_reminder

        reminder = pop_due_reminder()
    except Exception as _hydration_exc:
        from services.diagnostics import log_exception

        log_exception("hydration reminder", _hydration_exc)
        return
    if reminder:
        st.toast(f"💧 {reminder['message']}", icon="💧")


if hasattr(st, "fragment"):
    _hydration_reminder_tick = st.fragment(run_every="60s")(_hydration_reminder_tick)

# 3. Navigation Configuration
NAV_OPTIONS = [
    "⚡ Executive Dashboard",
    "📅 Today",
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
    if "Today" in old_val or "Agenda" in old_val:
        st.session_state["selected_view"] = "📅 Today"
    elif "Nova" in old_val or "Assistant" in old_val:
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
    if target in ["Today", "📅 Today", "Today's Agenda"]:
        target = "📅 Today"
    elif target in ["🤖 AI Assistant", "🤖 AI Assistant & Voice", "🎙️ Voice Agent", "🎙️ Voice & Action Console", "🤖 AI Nova"]:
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

    # Global search across every module
    _search_query = st.text_input(
        "Search everything",
        placeholder="🔍 Search everything",
        label_visibility="collapsed",
        key="global_search_input",
    )
    if _search_query and _search_query.strip():
        from services.search_service import search_everything

        _hits = search_everything(_search_query)
        if not _hits:
            st.caption("No matches in this account.")
        for _index, _hit in enumerate(_hits[:6]):
            st.markdown(
                f"""
                <div class="search-hit">
                    <div class="search-module">{html.escape(_hit['module'])}</div>
                    <div class="search-title">{html.escape(_hit['title'])}</div>
                    <div class="search-snippet">{html.escape(_hit['snippet'][:90])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                f"Open {_hit['module']}",
                key=f"search_open_{_index}",
                use_container_width=True,
            ):
                st.session_state["selected_view"] = _hit["view"]
                st.rerun()
        if len(_hits) > 6:
            st.caption(f"+{len(_hits) - 6} more — refine the search to narrow it.")

    # Quick capture: one sentence becomes a task, expense, drink or focus block.
    with st.form("quick_capture_form", clear_on_submit=True):
        _capture_text = st.text_input(
            "Quick capture",
            placeholder="⚡ Quick capture: spent 1,400 on groceries",
            label_visibility="collapsed",
            key="quick_capture_input",
        )
        _capture_go = st.form_submit_button("⚡ Capture", use_container_width=True)
    if _capture_go and _capture_text.strip():
        from services.quick_capture import commit, parse

        try:
            _result = commit(parse(_capture_text))
        except ValueError as _capture_error:
            st.caption(f"⚠️ {_capture_error}")
        else:
            st.session_state["quick_capture_flash"] = _result["message"]
            st.rerun()
    st.caption("spent 1,400 on groceries · task pay rent fri !urgent · water 300 · focus 45 math")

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

        # Display currency — one setting used by the dashboard, briefing and finance page
        from services.expense_service import (
            get_currency_preference,
            set_currency_preference,
        )

        _current_currency = get_currency_preference()
        _currency_choice = st.radio(
            "Display currency",
            options=["PKR (Rs.)", "USD ($)"],
            index=0 if _current_currency == "PKR" else 1,
            horizontal=True,
            key="sidebar_currency_choice",
        )
        _new_currency = "PKR" if "PKR" in _currency_choice else "USD"
        if _new_currency != _current_currency:
            set_currency_preference(_new_currency)
            st.rerun()

        st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

        # Backups: download the whole account, or restore an earlier archive
        from services.backup_service import (
            backup_filename,
            build_backup_bytes,
            restore_backup_bytes,
        )

        st.caption("💾 Backup & restore — your account lives in a single SQLite file.")
        # The archive is only built on request: copying the database on every
        # rerun would make the sidebar sluggish as the data grows.
        if st.button("📦 Prepare backup", key="account_backup_prepare", use_container_width=True):
            try:
                st.session_state["backup_bytes"] = build_backup_bytes(st.session_state["auth_user"])
                st.session_state["backup_name"] = backup_filename(st.session_state["auth_user"])
            except Exception as _backup_exc:
                st.warning(f"Backup unavailable: {_backup_exc}")
        if st.session_state.get("backup_bytes"):
            st.download_button(
                "⬇️ Download account backup (.zip)",
                data=st.session_state["backup_bytes"],
                file_name=st.session_state.get("backup_name", "orbnest-backup.zip"),
                mime="application/zip",
                use_container_width=True,
                key="account_backup_download",
            )
            st.caption("Archive ready — click to save it somewhere safe.")

        with st.expander("♻️ Restore from a backup", expanded=False):
            _restore_file = st.file_uploader(
                "Backup archive (.zip)", type=["zip"], key="account_restore_upload"
            )
            _confirm_restore = st.checkbox(
                "I understand this replaces my current data",
                key="account_restore_confirm",
            )
            if _restore_file is not None and _confirm_restore:
                if st.button("Restore this backup", key="account_restore_apply", use_container_width=True):
                    try:
                        _info = restore_backup_bytes(
                            st.session_state["auth_user"], _restore_file.getvalue()
                        )
                    except Exception as _restore_exc:
                        st.error(f"Restore failed: {_restore_exc}")
                    else:
                        st.success(
                            "Restored. A safety copy of your previous data was kept as "
                            f"{_info.get('safety_copy') or 'a .pre-restore file'}."
                        )
                        st.session_state.pop("recurring_checked", None)
                        st.rerun()

        st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px dashed rgba(160, 130, 220, 0.3);'>", unsafe_allow_html=True)
        if st.button("🚪 Sign out of Orbnest", key="auth_logout", use_container_width=True):
            _sign_out()

        if st.button(
            "🔒 Sign out of every device",
            key="auth_logout_all",
            use_container_width=True,
            help="Revokes every saved sign-in token for this account, including this one.",
        ):
            _sign_out(everywhere=True)

    # Diagnostics: schema, database size, backups and the most recent errors
    with st.expander("🩺 System health & logs", expanded=False):
        from services.diagnostics import health_snapshot, recent_events

        try:
            _health = health_snapshot()
        except Exception as _health_exc:
            st.caption(f"Health check failed: {_health_exc}")
        else:
            st.caption(
                f"Schema v{_health['schema_version']} (latest v{_health['schema_latest']}) · "
                f"database {_health['db_size_kb']} KB"
            )
            if _health["counts"]:
                st.caption(
                    " · ".join(f"{name} {count}" for name, count in _health["counts"].items())
                )
            st.caption(f"Last backup: {_health['last_backup'] or 'never'}")
            st.caption(f"AI engine: {_health['provider']}")
            _errors = recent_events(8)
            if _errors:
                st.caption(f"Recent log lines ({_health['errors_today']} error(s) today)")
                st.code("\n".join(_errors), language="text")
            else:
                st.caption("No errors logged — everything that ran has been clean.")

    st.markdown(
        """
        <div style='margin-top: 24px; padding: 14px; background: rgba(255,255,255,0.6); border: 1px solid rgba(255,255,255,0.85); border-radius: 18px; font-size: 0.78rem; color: #7a6f63; text-align: center; box-shadow: 0 12px 26px -20px rgba(70,45,90,0.5);'>
            <div style="font-weight: 850; color: #2d2418; font-size: 0.88rem;">Orbnest v1.4.0</div>
            <div style="margin-top: 2px; color: #8063b5; font-weight: 650;">your cozy space to stay on track</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 5b. Quick-capture confirmation, shown once after the sidebar rerun.
_capture_flash = st.session_state.pop("quick_capture_flash", None)
if _capture_flash:
    st.toast(_capture_flash, icon="⚡")

# 6. Hydration reminder (on every run, and every minute while the tab is open)
_hydration_reminder_tick()

# 7. View Routing
active_view = st.session_state.get("selected_view", NAV_OPTIONS[0])

if active_view == "📅 Today":
    render_today_view()
elif active_view == "🤖 AI Nova":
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
