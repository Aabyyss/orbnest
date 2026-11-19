"""
Reusable UI Components
Functions that output styled HTML blocks for metrics, banners, and badges.
"""

from datetime import datetime
import streamlit as st


def get_greeting() -> str:
    """Returns a time-based personalized greeting."""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "Good morning"
    elif 12 <= hour < 18:
        return "Good afternoon"
    else:
        return "Good evening"


def render_hero_banner(
    title: str = "Command Center",
    subtitle: str = "Live operations, financial health, and AI intelligence",
    badge: str = "Systems Operational",
) -> None:
    """Renders the top executive glassmorphic hero banner with live status indicator."""
    greeting = get_greeting()
    user_name = st.session_state.get("auth_name") or st.session_state.get("auth_user") or "Friend"
    now_str = datetime.now().strftime("%A, %B %d, %Y &bull; %I:%M %p")
    badge_html = f"<span class='badge badge-low' style='margin-left: 12px; vertical-align: middle;'><span class='pulse-dot'></span>{badge}</span>" if badge else ""

    st.markdown(
        f"""
        <div class="hero-glass-card">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px;">
                <div>
                    <div style="font-size: 0.85rem; font-weight: 800; color: #8f6fd6; letter-spacing: 0.09em; text-transform: uppercase;">
                        {greeting}, {user_name}
                    </div>
                    <h1 style="color: #241d18; font-size: 2.05rem; font-weight: 850; margin: 4px 0 6px 0; letter-spacing: -0.02em;">
                        {title} {badge_html}
                    </h1>
                    <p style="color: #5c5045; font-size: 0.95rem; margin: 0; line-height: 1.5;">
                        {subtitle}
                    </p>
                </div>
                <div style="text-align: right; background: rgba(255,255,255,0.62); border: 1px solid rgba(140,110,180,0.18); border-radius: 18px; padding: 12px 18px; box-shadow: 0 10px 22px -18px rgba(90,60,130,0.6);">
                    <div style="font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.09em; color: #8a7c6d; font-weight: 750;">Local Time</div>
                    <div style="font-size: 0.94rem; font-weight: 650; color: #241d18; font-family: 'JetBrains Mono', monospace; margin-top: 3px;">
                        {now_str}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(title: str, subtitle: str, badge: str = "Live") -> None:
    """Renders standard top header banner for specific views."""
    badge_html = f"<span class='badge badge-low' style='margin-left: 10px; vertical-align: middle;'>{badge}</span>" if badge else ""
    st.markdown(
        f"""
        <div class="hero-glass-card" style="padding: 20px 26px; margin-bottom: 20px;">
            <h1 style="color: #241d18; font-size: 1.7rem; font-weight: 800; margin: 0; letter-spacing: -0.02em;">
                {title} {badge_html}
            </h1>
            <p style="color: #5c5045; font-size: 0.92rem; margin-top: 4px; margin-bottom: 0;">
                {subtitle}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    color: str = "sky",  # 'sky', 'emerald', 'rose', 'amber', 'violet'
) -> None:
    """Renders a styled glassmorphic metric card."""
    st.markdown(
        f"""
        <div class="metric-tile {color}">
            <div class="metric-label">{label}</div>
            <div class="metric-value{' tight' if len(str(value)) > 12 else ''}">{value}</div>
            <div class="metric-sub">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_alert_banner(level: str, icon: str, title: str, message: str) -> None:
    """
    Renders a notification alert banner.
    level: 'danger', 'warning', 'info', 'success'
    """
    st.markdown(
        f"""
        <div class="cmd-alert cmd-alert-{level}">
            <div style="font-size: 1.35rem;">{icon}</div>
            <div style="flex: 1;">
                <strong>{title}</strong> — {message}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_priority_badge_html(priority: str) -> str:
    """Returns HTML for priority badges."""
    p_lower = priority.lower()
    return f"<span class='badge badge-{p_lower}'>{priority}</span>"


def get_status_badge_html(status: str) -> str:
    """Returns HTML for status badges."""
    s_class = "completed" if status == "Completed" else ("high" if status == "In Progress" else "low")
    return f"<span class='badge badge-{s_class}'>{status}</span>"
