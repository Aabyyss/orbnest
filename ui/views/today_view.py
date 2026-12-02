"""
Today View
One page for the day itself: overdue and due-today tasks, habit check-ins,
focus progress, budget warnings and recurring commitments — plus an .ics
download so the same agenda can live in a phone or desktop calendar.
"""

from __future__ import annotations

from datetime import date

import streamlit as st

from config.settings import EXPENSE_CATEGORIES
from services.agenda_service import build_calendar_ics, build_today_agenda
from services.recurring_service import (
    FREQUENCIES,
    create_rule,
    delete_rule,
    due_today,
    list_rules,
    materialise_due,
    set_rule_active,
)
from ui.components import get_priority_badge_html, render_header, render_metric_card

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _render_task_rows(tasks: list[dict], empty_message: str, accent: str) -> None:
    if not tasks:
        st.caption(empty_message)
        return
    for task in tasks[:8]:
        badge = get_priority_badge_html(task["priority"])
        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 12px 16px; margin-bottom: 8px; border-left: 4px solid {accent} !important;">
                <div style="display: flex; justify-content: space-between; align-items: center; gap: 10px;">
                    <div>
                        <span style="font-weight: 800; color: #1c1712; font-size: 0.95rem;">{task['title']}</span>
                        <span style="margin-left: 6px;">{badge}</span>
                    </div>
                    <div style="font-size: 0.80rem; font-weight: 700; color: #726556;">📅 {task['due_date']}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_review_queue() -> None:
    """Spaced-repetition review of the flashcards generated from documents."""
    from services.review_service import GRADES, card_stats, due_cards, grade_card

    st.markdown("#### 📚 Study review")
    try:
        stats = card_stats()
    except Exception:
        st.caption("Flashcard scheduling is unavailable for this account.")
        return

    if stats["total"] == 0:
        st.caption("Generate flashcards from a document and they will queue up here for daily review.")
        return

    st.caption(
        f"{stats['due']} due · {stats['learned']} learned · {stats['reviewed_today']} reviewed today"
    )

    cards = due_cards(limit=5)
    if not cards:
        st.success("Review queue clear — the next cards come back tomorrow.", icon="✅")
        return

    for card in cards:
        st.markdown(
            f"""
            <div class="cmd-card" style="padding: 14px 18px; margin-bottom: 8px; border-left: 4px solid #a482ff !important;">
                <div style="font-size: 0.74rem; color: #8063b5; font-weight: 750; text-transform: uppercase;">
                    {card['filename'] or 'Flashcard'}
                </div>
                <div style="font-size: 1.02rem; font-weight: 800; color: #1c1712; margin-top: 2px;">
                    {card['front']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("Reveal answer", expanded=False):
            st.write(card["back"])
            grade_cols = st.columns(len(GRADES))
            for column, (label, quality) in zip(grade_cols, GRADES):
                with column:
                    if st.button(
                        label,
                        key=f"grade_{card['id']}_{quality}",
                        use_container_width=True,
                    ):
                        grade_card(card["id"], quality)
                        st.rerun()


def _render_forecast() -> None:
    """Scheduled outflow from recurring commitments, plus the month outlook."""
    from services.expense_service import format_currency
    from services.forecast_service import build_forecast

    st.markdown("#### 🔮 Cash-flow forecast")
    try:
        horizon = st.radio(
            "Forecast horizon",
            ["30 days", "60 days", "90 days"],
            horizontal=True,
            key="forecast_horizon",
            label_visibility="collapsed",
        )
        forecast = build_forecast(int(horizon.split()[0]))
    except Exception:
        st.caption("Forecast unavailable for this account.")
        return

    f1, f2, f3 = st.columns(3)
    with f1:
        render_metric_card(
            "Scheduled out",
            format_currency(forecast["scheduled_expense"]),
            subtext=f"Next {forecast['days']} days",
            color="rose" if forecast["scheduled_expense"] else "emerald",
        )
    with f2:
        projected = forecast["projected_month_net"]
        render_metric_card(
            "Projected month net",
            format_currency(projected),
            subtext="After scheduled bills",
            color="emerald" if projected >= 0 else "rose",
        )
    with f3:
        render_metric_card(
            "Recurring tasks",
            str(forecast["scheduled_tasks"]),
            subtext="Already scheduled",
            color="sky",
        )

    if forecast["events"]:
        st.caption("Next scheduled items")
        st.dataframe(
            [
                {
                    "Date": event["date"],
                    "Item": event["title"],
                    "Kind": "Expense" if event["kind"] == "expense" else "Task",
                    "Amount": format_currency(event["amount"]) if event["amount"] else "—",
                }
                for event in forecast["events"][:8]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("No recurring commitments fall in this window yet — add one below.")


def _render_weekly_review() -> None:
    """Seven-day summary with a portable Markdown export."""
    from services.expense_service import format_currency, get_currency_preference
    from services.review_service import build_weekly_review, weekly_review_markdown

    with st.expander("📝 Weekly review · last 7 days", expanded=False):
        try:
            review = build_weekly_review()
        except Exception:
            st.caption("Weekly review is unavailable for this account.")
            return

        r1, r2, r3, r4 = st.columns(4)
        with r1:
            render_metric_card("Done", str(review["tasks_done"]), subtext="Tasks completed", color="emerald")
        with r2:
            render_metric_card("Focus", f"{review['focus_minutes']}m", subtext="Deep work logged", color="violet")
        with r3:
            render_metric_card("Routines", f"{int(review['habit_rate'])}%", subtext="Habit coverage", color="sky")
        with r4:
            render_metric_card(
                "Net",
                format_currency(review["net"]),
                subtext="Income minus spending",
                color="emerald" if review["net"] >= 0 else "rose",
            )

        st.caption(
            f"{review['tasks_added']} task(s) added · {review['overdue_now']} still overdue · "
            f"{review['cards_reviewed']} flashcard(s) reviewed"
        )
        if review["top_categories"]:
            st.caption(
                "Top spending: "
                + ", ".join(
                    f"{row['category']} ({format_currency(row['total'])})"
                    for row in review["top_categories"]
                )
            )

        st.download_button(
            "⬇️ Download weekly review (.md)",
            data=weekly_review_markdown(review, get_currency_preference()),
            file_name=f"orbnest-weekly-{review['end']}.md",
            mime="text/markdown",
            use_container_width=True,
        )


def _render_monthly_report() -> None:
    """A printable month-in-review page, built from the same numbers as Today."""
    from services.expense_service import format_currency, get_currency_preference
    from services.review_service import build_monthly_review, monthly_report_html

    with st.expander("📊 Monthly report · printable", expanded=False):
        try:
            review = build_monthly_review()
        except Exception:
            st.caption("The monthly report is unavailable for this account.")
            return

        st.caption(f"{review['label']} · {review['start']} → {review['end']}")
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            render_metric_card("Done", str(review["tasks_done"]), subtext="Tasks completed", color="emerald")
        with m2:
            render_metric_card("Focus", f"{review['focus_minutes']}m", subtext="Deep work", color="violet")
        with m3:
            render_metric_card(
                "Net",
                format_currency(review["net"]),
                subtext=f"{int(review['savings_rate'])}% savings rate",
                color="emerald" if review["net"] >= 0 else "rose",
            )
        with m4:
            render_metric_card(
                "Water",
                f"{review['water_total_ml'] / 1000:.1f} L",
                subtext=f"{review['water_days_met']} day(s) at goal",
                color="sky",
            )

        st.download_button(
            "⬇️ Download month report (.html)",
            data=monthly_report_html(review, get_currency_preference()),
            file_name=f"orbnest-month-{review['month']}.html",
            mime="text/html",
            use_container_width=True,
        )
        st.caption("Open the downloaded page and print it if you want a PDF copy.")


def _render_patterns() -> None:
    """Cross-module observations: what a good day tends to look like."""
    from services.insights_service import patterns

    with st.expander("🔗 Patterns · what makes a good day", expanded=False):
        try:
            found = patterns()
        except Exception:
            st.caption("Patterns are unavailable for this account.")
            return
        if not found:
            st.caption(
                "Log focus time, habits, spending and water for a couple of weeks and "
                "the patterns hiding in your history will show up here."
            )
            return
        for item in found:
            st.markdown(f"**{item['icon']} {item['title']}**")
            st.caption(item["detail"])
        st.caption("Observations, not causes — read them as hints, not rules.")


def _render_desktop_reminders(state: dict) -> None:
    """Options for the tray agent that fires reminders with the browser closed."""
    from services import reminder_engine

    with st.expander("🖥️ Desktop reminders (tray agent)", expanded=False):
        st.caption(
            "Start `tray.bat` (or `python tools/tray_agent.py`) to receive hydration "
            "and task reminders as Windows toasts while Orbnest is closed. Add "
            "`--install-autostart` once to start it with Windows."
        )
        hour = st.selectbox(
            "Task digest time",
            list(range(24)),
            index=reminder_engine.get_digest_hour(),
            format_func=lambda value: f"{value:02d}:00",
            help="After this hour the agent sends one summary of overdue and due-today tasks.",
            key="tray_digest_hour_choice",
        )
        d1, d2 = st.columns(2)
        with d1:
            if st.button("💾 Save digest time", key="tray_digest_save", use_container_width=True):
                try:
                    reminder_engine.set_digest_hour(int(hour))
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.toast(f"Task digest set for {int(hour):02d}:00.", icon="🖥️")
                    st.rerun()
        with d2:
            if st.button("🔔 Send test toast", key="tray_test_toast", use_container_width=True):
                try:
                    from tools.tray_agent import send_toast

                    sent = send_toast(
                        "Orbnest desktop reminders",
                        f"Water: {state['total_ml']} of {state['goal_ml']} ml today.",
                    )
                except Exception as exc:
                    st.error(f"Could not show a toast: {exc}")
                else:
                    if sent:
                        st.toast("Test toast sent — check your notifications.", icon="🔔")
                    else:
                        st.warning("Windows did not accept the toast on this machine.")


def _render_hydration() -> None:
    """Water log, goal progress and every reminder option in one place."""
    from services import hydration_service as hydration

    st.markdown("#### 💧 Hydration")
    try:
        state = hydration.progress()
    except Exception:
        st.caption("Hydration tracking is unavailable for this account.")
        return

    settings = state["settings"]
    glass_ml = settings["glass_ml"]

    h1, h2, h3, h4 = st.columns(4)
    with h1:
        render_metric_card(
            "Water today",
            hydration.format_ml(state["total_ml"]),
            subtext=f"{state['percent']}% of goal",
            color="sky",
        )
    with h2:
        render_metric_card(
            "Daily goal",
            hydration.format_ml(state["goal_ml"]),
            subtext="Goal reached" if state["goal_met"] else f"{state['remaining_ml']} ml to go",
            color="emerald" if state["goal_met"] else "amber",
        )
    with h3:
        render_metric_card(
            "Streak",
            f"{state['streak']}d",
            subtext="Days at goal",
            color="violet" if state["streak"] else "sky",
        )
    with h4:
        if not settings["enabled"]:
            subtext = "Reminders paused"
        elif state["quiet_now"]:
            subtext = "Quiet hours"
        else:
            subtext = f"Every {settings['interval_minutes']} min"
        render_metric_card(
            "Next reminder",
            hydration.next_reminder_label(),
            subtext=subtext,
            color="emerald" if settings["enabled"] else "rose",
        )

    st.progress(min(state["percent"], 100) / 100)
    if state["entries"]:
        last = state["entries"][-1]
        st.caption(
            f"Last drink at {last['time']} ({last['amount_ml']} ml) · "
            f"{state['glasses']} glass(es) today · {state['remaining_ml']} ml remaining"
        )
    else:
        st.caption("Nothing logged yet today — the first glass starts the streak.")

    a1, a2, a3 = st.columns(3)
    with a1:
        if st.button(
            f"💧 Log {hydration.format_ml(glass_ml)}",
            key="hydration_log_glass",
            use_container_width=True,
            type="primary",
        ):
            updated = hydration.log_water()
            if updated["goal_met"]:
                st.toast("Daily hydration goal reached. Well done!", icon="💧")
            else:
                st.toast(f"Logged {glass_ml} ml — {updated['remaining_ml']} ml to go.", icon="💧")
            st.rerun()
    with a2:
        half_ml = max(glass_ml // 2, hydration.MIN_GLASS_ML)
        if st.button(
            f"🥛 Log {half_ml} ml",
            key="hydration_log_half",
            use_container_width=True,
        ):
            updated = hydration.log_water(half_ml)
            st.toast(f"Logged {half_ml} ml — {updated['remaining_ml']} ml to go.", icon="🥛")
            st.rerun()
    with a3:
        if st.button(
            "↩️ Undo last",
            key="hydration_undo",
            use_container_width=True,
            disabled=not state["entries"],
        ):
            if hydration.undo_last_log():
                st.toast("Last drink removed.", icon="↩️")
            st.rerun()

    b1, b2, b3, b4 = st.columns(4)
    with b1:
        snooze_minutes = st.selectbox(
            "Snooze for",
            hydration.SNOOZE_CHOICES,
            index=1,
            format_func=lambda minutes: f"Snooze {minutes} min",
            key="hydration_snooze_choice",
        )
    with b2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("😴 Snooze", key="hydration_snooze", use_container_width=True):
            hydration.snooze(int(snooze_minutes))
            st.toast(f"Next reminder pushed back {snooze_minutes} minutes.", icon="😴")
            st.rerun()
    with b3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("🌙 Skip today", key="hydration_skip_today", use_container_width=True):
            until = hydration.skip_today()
            st.toast(f"Reminders resume {until.strftime('%a %H:%M')}.", icon="🌙")
            st.rerun()
    with b4:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("🔔 Test reminder", key="hydration_test", use_container_width=True):
            st.toast(
                f"Time for water — {state['total_ml']} of {state['goal_ml']} ml today "
                f"({state['remaining_ml']} ml to go).",
                icon="💧",
            )

    if state["can_freeze"]:
        st.info(
            "Yesterday fell short of the goal. A grace day keeps the streak alive — "
            "you get one per week."
        )
        if st.button("🕊️ Use a grace day", key="hydration_freeze", use_container_width=False):
            if hydration.use_streak_freeze():
                st.toast("Grace day used — streak preserved.", icon="🕊️")
            st.rerun()

    with st.expander("⚙️ Reminder options", expanded=False):
        interval_presets = sorted(hydration.INTERVAL_CHOICES)
        current_interval = settings["interval_minutes"]
        interval_options = interval_presets + ["Custom"]
        interval_index = (
            interval_presets.index(current_interval)
            if current_interval in interval_presets
            else len(interval_options) - 1
        )
        glass_options = sorted(set(hydration.GLASS_CHOICES + [settings["glass_ml"]]))
        goal_options = sorted(set(hydration.GOAL_CHOICES + [settings["goal_ml"]]))

        with st.form("hydration_options_form"):
            enabled = st.toggle(
                "Remind me to drink water",
                value=settings["enabled"],
                key="hydration_enabled_toggle",
            )
            interval_choice = st.selectbox(
                "How often?",
                interval_options,
                index=interval_index,
                format_func=lambda value: hydration.INTERVAL_CHOICES.get(
                    value, f"Custom ({current_interval} min)"
                )
                if value != "Custom"
                else "Custom…",
                key="hydration_interval_choice",
            )
            custom_minutes = st.number_input(
                "Custom interval (minutes, used with Custom…)",
                min_value=hydration.MIN_INTERVAL_MINUTES,
                max_value=hydration.MAX_INTERVAL_MINUTES,
                value=int(current_interval),
                step=15,
                key="hydration_custom_minutes",
            )
            glass_choice = st.selectbox(
                "Glass size (ml)",
                glass_options,
                index=glass_options.index(settings["glass_ml"]),
                key="hydration_glass_choice",
            )
            goal_choice = st.selectbox(
                "Daily goal (ml)",
                goal_options,
                index=goal_options.index(settings["goal_ml"]),
                key="hydration_goal_choice",
            )
            quiet_enabled = st.toggle(
                "Quiet hours (no reminders overnight)",
                value=settings["quiet_hours"],
                key="hydration_quiet_toggle",
            )
            q1, q2 = st.columns(2)
            with q1:
                quiet_start = st.selectbox(
                    "Quiet from",
                    list(range(24)),
                    index=settings["quiet_start"],
                    format_func=lambda hour: f"{hour:02d}:00",
                    key="hydration_quiet_start_choice",
                )
            with q2:
                quiet_end = st.selectbox(
                    "Quiet until",
                    list(range(24)),
                    index=settings["quiet_end"],
                    format_func=lambda hour: f"{hour:02d}:00",
                    key="hydration_quiet_end_choice",
                )

            if st.form_submit_button("Save hydration options", type="primary", use_container_width=True):
                chosen_interval = (
                    int(custom_minutes) if interval_choice == "Custom" else int(interval_choice)
                )
                try:
                    hydration.update_settings(
                        enabled=enabled,
                        interval_minutes=chosen_interval,
                        goal_ml=int(goal_choice),
                        glass_ml=int(glass_choice),
                        quiet_hours=quiet_enabled,
                        quiet_start=int(quiet_start),
                        quiet_end=int(quiet_end),
                    )
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.toast("Hydration options saved.", icon="⚙️")
                    st.rerun()

        week = " · ".join(f"{row['label']} {hydration.format_ml(row['total_ml'])}" for row in state["history"])
        st.caption(f"Last 7 days · {week}")
        if st.button("🧹 Clear today's log", key="hydration_reset", use_container_width=True):
            removed = hydration.reset_day()
            st.toast(f"Cleared {removed} entr{'y' if removed == 1 else 'ies'} from today.", icon="🧹")
            st.rerun()

    _render_desktop_reminders(state)


def render_today_view() -> None:
    """Renders the Today agenda, recurring commitments and calendar export."""
    today = date.today()

    # Write any recurring occurrence that has come due since the last visit.
    try:
        created = materialise_due(today)
    except Exception:
        created = {}
    if created and (created.get("tasks") or created.get("expenses")):
        st.toast(
            f"Added {created.get('tasks', 0)} recurring task(s) and "
            f"{created.get('expenses', 0)} recurring expense(s).",
            icon="🔁",
        )

    agenda = build_today_agenda(today)
    counts = agenda["counts"]

    render_header(
        f"📅 Today · {today.strftime('%A, %d %B %Y')}",
        "Everything that needs you today, in one place.",
        badge="Agenda",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card("Due Today", str(counts["due_today"]), subtext="Scheduled for today", color="sky")
    with c2:
        render_metric_card(
            "Overdue",
            str(counts["overdue"]),
            subtext="Needs attention" if counts["overdue"] else "Nothing late",
            color="rose" if counts["overdue"] else "emerald",
        )
    with c3:
        habits = agenda["habits"]
        render_metric_card(
            "Habits",
            f"{len([h for h in habits if h['done']])} / {len(habits)}",
            subtext="Done today",
            color="violet",
        )
    with c4:
        study = agenda["study"]
        if study.get("available"):
            render_metric_card(
                "Focus",
                f"{study['today_minutes']} / {study['goal_minutes']}m",
                subtext="Goal reached" if study["goal_met"] else f"Streak {study['streak']}d",
                color="emerald" if study["goal_met"] else "sky",
            )
        else:
            render_metric_card("Focus", "—", subtext="Tracker unavailable", color="sky")

    if counts["budget_alerts"]:
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        for alert in agenda["budget_alerts"][:3]:
            level = "danger" if alert["is_exceeded"] else "warning"
            icon = "🚨" if alert["is_exceeded"] else "⚠️"
            label = "over budget" if alert["is_exceeded"] else "near the limit"
            st.markdown(
                f"<div class='cmd-alert cmd-alert-{level}'><div style='font-size:1.3rem;'>{icon}</div>"
                f"<div><strong>{alert['category']} {label}</strong> — "
                f"{alert['percentage']}% used this month.</div></div>",
                unsafe_allow_html=True,
            )

    _render_hydration()

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    left, right = st.columns([1.15, 1.0])

    with left:
        st.markdown("#### ⚠️ Overdue")
        _render_task_rows(agenda["overdue_tasks"], "Nothing overdue. Clean slate today.", "#c04848")

        st.markdown("#### 📌 Due Today")
        _render_task_rows(agenda["due_today_tasks"], "No tasks due today.", "#a482ff")

        st.markdown("#### 🔜 Tomorrow")
        _render_task_rows(agenda["due_tomorrow_tasks"], "Tomorrow is clear.", "#2b7da8")

    with right:
        st.markdown("#### 🎯 Habit check-in")
        if not agenda["habits"]:
            st.caption("No active habits yet.")
        for habit in agenda["habits"][:6]:
            label = ("✅ " if habit["done"] else "⬜ ") + habit["name"]
            st.markdown(
                f"<div class='cmd-card' style='padding: 10px 14px; margin-bottom: 6px;'>"
                f"<span style='font-weight: 750; color: #1c1712;'>{label}</span>"
                f"<span style='float: right; font-size: 0.78rem; color: #8063b5; font-weight: 700;'>🔥 {habit['streak']}d</span>"
                f"</div>",
                unsafe_allow_html=True,
            )

        st.markdown("#### 🔁 Recurring today")
        try:
            todays_rules = due_today(today)
        except Exception:
            todays_rules = []
        if todays_rules:
            for rule in todays_rules:
                icon = "📋" if rule["kind"] == "task" else "💸"
                st.caption(f"{icon} {rule['title']} · {rule['frequency']}")
        else:
            st.caption("No recurring commitments fall on today.")

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        st.download_button(
            "📆 Export agenda to calendar (.ics)",
            data=build_calendar_ics(today),
            file_name=f"orbnest-agenda-{today.isoformat()}.ics",
            mime="text/calendar",
            use_container_width=True,
            help="Tasks, study deadlines and recurring items — import into Google/Apple Calendar or Outlook.",
        )

    st.markdown("<hr style='margin: 20px 0; border: none; border-top: 1px solid #e8e0d4;'>", unsafe_allow_html=True)

    _render_review_queue()
    _render_forecast()
    _render_weekly_review()
    _render_monthly_report()
    _render_patterns()

    st.markdown("<hr style='margin: 20px 0; border: none; border-top: 1px solid #e8e0d4;'>", unsafe_allow_html=True)

    # ------------------------------------------------------------------ #
    # Recurring commitments manager
    # ------------------------------------------------------------------ #
    st.markdown("#### 🔁 Recurring Commitments")
    st.caption(
        "Rent, salary, weekly reviews: each rule writes a normal task or expense automatically "
        "when it comes due, so budgets and notifications keep working."
    )

    try:
        from services.expense_service import format_currency as _format_currency
        from services.recurring_detection import detect_recurring, track_as_rule

        detected = detect_recurring()
    except Exception:
        detected = []

    if detected:
        st.markdown("##### 🔎 Looks recurring")
        st.caption(
            "Repeated expenses with a steady cadence. Track one as a bill and it joins the "
            "forecast and reminders automatically."
        )
        for _index, _candidate in enumerate(detected[:4]):
            _row = st.columns([3.2, 1.3, 1.0])
            with _row[0]:
                st.markdown(
                    f"**{_candidate['title']}**  \n"
                    f"<small>{_candidate['frequency']} · {_candidate['occurrences']} times · "
                    f"last {_candidate['last_date']}</small>",
                    unsafe_allow_html=True,
                )
            with _row[1]:
                st.markdown(
                    f"**{_format_currency(_candidate['amount'])}**  \n"
                    f"<small>next ~{_candidate['next_due']}</small>",
                    unsafe_allow_html=True,
                )
            with _row[2]:
                if st.button(
                    "Track",
                    key=f"track_recurring_{_index}",
                    use_container_width=True,
                    help="Create a recurring expense from this pattern",
                ):
                    try:
                        track_as_rule(_candidate)
                    except ValueError as _exc:
                        st.error(str(_exc))
                    else:
                        st.toast(f"Tracking “{_candidate['title']}” from now on.", icon="🔁")
                        st.rerun()

    with st.expander("➕ Add a recurring item", expanded=False):
        kind_label = st.radio(
            "What repeats?",
            ["Task", "Expense"],
            horizontal=True,
            key="recurring_kind_choice",
        )
        with st.form("recurring_rule_form", clear_on_submit=True):
            rule_title = st.text_input("Name", placeholder="e.g. Rent, Weekly review, Gym membership")
            f1, f2 = st.columns(2)
            with f1:
                rule_freq = st.selectbox("Frequency", FREQUENCIES, index=2)
                rule_start = st.date_input("Starting from", value=today)
            with f2:
                rule_weekday = st.selectbox("Weekday (weekly only)", WEEKDAYS, index=0)
                rule_dom = st.number_input("Day of month (monthly only)", min_value=1, max_value=31, value=1)

            if kind_label == "Task":
                rule_priority = st.selectbox("Priority", ["Low", "Medium", "High", "Urgent"], index=1)
                rule_category = ""
                rule_amount = None
            else:
                rule_priority = "Medium"
                rule_category = st.selectbox("Category", EXPENSE_CATEGORIES, index=0)
                rule_amount = st.number_input("Amount", min_value=0.0, step=100.0, value=0.0)

            submitted = st.form_submit_button("Save recurring item", type="primary", use_container_width=True)

        if submitted:
            try:
                create_rule(
                    kind=kind_label.lower(),
                    title=rule_title,
                    frequency=rule_freq,
                    start_date=rule_start.isoformat(),
                    category=rule_category,
                    amount=rule_amount if kind_label == "Expense" else None,
                    priority=rule_priority,
                    weekday=WEEKDAYS.index(rule_weekday) if rule_freq == "Weekly" else None,
                    day_of_month=int(rule_dom) if rule_freq == "Monthly" else None,
                )
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.success("Recurring item saved.")
                st.rerun()

    try:
        rules = list_rules()
    except Exception:
        rules = []

    if not rules:
        st.caption("Nothing repeats yet.")
    else:
        for rule in rules:
            icon = "📋" if rule["kind"] == "task" else "💸"
            state = "Active" if rule["is_active"] else "Paused"
            detail = f"{rule['frequency']}"
            if rule["kind"] == "expense" and rule.get("amount"):
                detail += f" · {rule['amount']:,.0f}"
            st.markdown(
                f"""
                <div class="cmd-card" style="padding: 12px 16px; margin-bottom: 8px;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <span style="font-weight: 800; color: #1c1712;">{icon} {rule['title']}</span>
                            <div style="font-size: 0.78rem; color: #726556; margin-top: 2px;">
                                {detail} · next {rule['next_occurrence']} · {state}
                            </div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            with b1:
                toggle_label = "⏸️ Pause" if rule["is_active"] else "▶️ Resume"
                if st.button(toggle_label, key=f"rule_toggle_{rule['id']}", use_container_width=True):
                    set_rule_active(rule["id"], not rule["is_active"])
                    st.rerun()
            with b2:
                if st.button("🗑️ Delete", key=f"rule_delete_{rule['id']}", use_container_width=True):
                    delete_rule(rule["id"])
                    st.rerun()
