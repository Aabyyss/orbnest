"""
Account Gate
Sign-in and account creation screen shown before any workspace loads.

Each account owns a private SQLite database, so two people (or the same person
on a laptop and a phone) never see each other's data.

Mode switching uses two explicit buttons and a session key rather than
`st.tabs`: Streamlit remembers the selected tab by position, and the tab order
used to change between first-run and later visits, which made "Sign in" and
"Create account" swap places.
"""

import streamlit as st

from database.auth import (
    adopt_legacy_data,
    count_users,
    create_session,
    create_user,
    list_users,
    user_db_path,
    verify_user_throttled,
)
from database.connection import set_active_db
from ui.branding import logo_img_tag

SIGN_IN = "Sign in"
SIGN_UP = "Create account"


def _enter(username: str, display_name: str) -> None:
    """Stores the session, pins the user's database and re-renders the app."""
    st.session_state["auth_user"] = username
    st.session_state["auth_name"] = display_name or username
    st.query_params["s"] = create_session(username)
    set_active_db(user_db_path(username))
    st.rerun()


def _render_mode_switch(mode: str, first_run: bool) -> str:
    """
    Two fixed pills. Each button writes the mode it stands for, so switching
    never depends on position or on anything Streamlit remembers by index.
    """
    order = (SIGN_UP, SIGN_IN) if first_run else (SIGN_IN, SIGN_UP)
    for column, label in zip(st.columns(2), order):
        with column:
            if st.button(
                label,
                key=f"auth_mode_{'signup' if label == SIGN_UP else 'signin'}",
                use_container_width=True,
                type="primary" if mode == label else "secondary",
            ):
                st.session_state["auth_mode"] = label
                st.rerun()
    return mode


def render_auth_gate() -> None:
    """Centered glass card with sign-in and sign-up."""
    first_run = count_users() == 0

    # Default mode follows the situation, but never overrides a deliberate choice
    default_mode = SIGN_UP if first_run else SIGN_IN
    if st.session_state.get("auth_mode") not in (SIGN_IN, SIGN_UP):
        st.session_state["auth_mode"] = default_mode

    with st.container(key="auth_gate"):
        _left, middle, _right = st.columns([1, 1.2, 1])
        with middle:
            st.markdown(
                f"""
                <div class="auth-hero">
                    <div class="auth-orb">{logo_img_tag(88, 28, '0 26px 48px -20px rgba(180, 150, 230, 0.65)')}</div>
                    <div class="auth-title">Orbnest</div>
                    <div class="auth-sub">your cozy space to stay on track</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if first_run:
                st.markdown(
                    "<div class='auth-note'>✨ First account on this device — your existing data moves into it automatically.</div>",
                    unsafe_allow_html=True,
                )

            mode = _render_mode_switch(st.session_state["auth_mode"], first_run)

            if mode == SIGN_IN:
                with st.form("signin_form"):
                    username = st.text_input("Username", key="signin_user", placeholder="you@home")
                    password = st.text_input("Password", type="password", key="signin_pass")
                    submitted = st.form_submit_button("Sign in →", type="primary", use_container_width=True)
                if submitted:
                    try:
                        account = verify_user_throttled(username, password)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        if account is None:
                            st.error("Username or password is incorrect.")
                        else:
                            _enter(account["username"], account["display_name"])
            else:
                with st.form("signup_form"):
                    new_user = st.text_input("Choose a username", key="signup_user")
                    new_name = st.text_input("Display name (optional)", key="signup_name")
                    new_pass = st.text_input("Password", type="password", key="signup_pass")
                    confirm = st.text_input("Confirm password", type="password", key="signup_pass2")
                    created = st.form_submit_button("Create account →", type="primary", use_container_width=True)
                if created:
                    try:
                        if new_pass != confirm:
                            raise ValueError("Passwords do not match.")
                        account = create_user(new_user, new_pass, new_name)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        if first_run:
                            adopt_legacy_data(account["username"])
                        _enter(account["username"], account["display_name"])

            existing = list_users()
            if existing:
                st.caption("Accounts on this device: " + ", ".join(u["username"] for u in existing))

            st.caption(
                "Each account has its own private database — tasks, expenses, habits and study history never mix."
            )
