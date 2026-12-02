"""
Smart Notification & Proactive Alert Engine
Scans tasks, financial thresholds, and habit compliance to produce
real-time executive alerts and daily productivity briefings.
"""

from datetime import date, datetime, timedelta
from typing import List, Dict, Any
from config.settings import STUDY_GOAL_NUDGE_HOUR
from services.task_service import get_overdue_tasks, get_upcoming_tasks, get_task_metrics
from services.expense_service import format_currency, get_financial_summary
from services.habit_service import get_habits, get_habit_metrics
from database.connection import db_session


def get_active_notifications() -> List[Dict[str, Any]]:
    """
    Evaluates current system state and generates prioritized notifications.
    
    Notification Categories:
        - 'danger': Urgent, Overdue items, Deficit spending
        - 'warning': Approaching deadlines (today/tomorrow)
        - 'info': Habit reminders for today
        - 'success': Milestone achievements
    """
    notifications: List[Dict[str, Any]] = []
    today_str = date.today().isoformat()
    tomorrow_str = (date.today() + timedelta(days=1)).isoformat()

    # 1. Overdue Tasks (Danger)
    overdue_tasks = get_overdue_tasks()
    if overdue_tasks:
        count = len(overdue_tasks)
        titles = ", ".join([f"'{t['title']}'" for t in overdue_tasks[:2]])
        extra = f" and {count - 2} more" if count > 2 else ""
        notifications.append({
            "level": "danger",
            "icon": "⚠️",
            "title": f"{count} Overdue Task{'s' if count > 1 else ''}",
            "message": f"Immediate action required on {titles}{extra}.",
            "category": "Tasks",
            "view": "Tasks",
        })

    # 2. Tasks Due Today / Tomorrow (Warning)
    upcoming_tasks = get_upcoming_tasks(days_ahead=1)
    due_today = [t for t in upcoming_tasks if t["due_date"] == today_str]
    due_tomorrow = [t for t in upcoming_tasks if t["due_date"] == tomorrow_str]

    if due_today:
        notifications.append({
            "level": "warning",
            "icon": "⏰",
            "title": f"{len(due_today)} Task{'s' if len(due_today) > 1 else ''} Due Today",
            "message": f"Scheduled for completion today: {', '.join([t['title'] for t in due_today[:2]])}.",
            "category": "Tasks",
            "view": "Tasks",
        })

    if due_tomorrow:
        notifications.append({
            "level": "info",
            "icon": "📅",
            "title": f"{len(due_tomorrow)} Task{'s' if len(due_tomorrow) > 1 else ''} Due Tomorrow",
            "message": f"Heads up for tomorrow: {', '.join([t['title'] for t in due_tomorrow[:2]])}.",
            "category": "Tasks",
            "view": "Tasks",
        })

    # 3. Habit Reminders (Info)
    active_habits = get_habits(active_only=True)
    if active_habits:
        with db_session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT habit_id FROM habit_logs WHERE date = ? AND completed_count > 0",
                (today_str,),
            )
            completed_habit_ids = {r["habit_id"] for r in cursor.fetchall()}

        pending_habits = [h for h in active_habits if h["id"] not in completed_habit_ids]
        if pending_habits:
            notifications.append({
                "level": "info",
                "icon": "🎯",
                "title": f"{len(pending_habits)} Habit{'s' if len(pending_habits) > 1 else ''} Pending Today",
                "message": f"Keep your streak alive! Pending: {', '.join([h['name'] for h in pending_habits[:3]])}.",
                "category": "Habits",
                "view": "Habits",
            })
        else:
            notifications.append({
                "level": "success",
                "icon": "🌟",
                "title": "All Daily Habits Completed!",
                "message": "Outstanding discipline! You have completed 100% of your habits for today.",
                "category": "Habits",
                "view": "Habits",
            })

    # 3b. Daily focus goal nudge (Info)
    try:
        from services.study_service import get_study_metrics

        study = get_study_metrics()
        if (
            datetime.now().hour >= STUDY_GOAL_NUDGE_HOUR
            and not study["today_goal_met"]
            and study["total_sessions"] > 0
        ):
            notifications.append({
                "level": "info",
                "icon": "🎯",
                "title": "Daily Focus Goal Not Met",
                "message": (
                    f"{study['today_minutes']} of {study['daily_goal_minutes']} focused minutes — "
                    f"{study['minutes_to_goal']} min left to keep your goal streak alive."
                ),
                "category": "Study",
                "view": "Study",
            })
    except Exception:
        pass

    # 3c. Deadline pace alert — surfaces without opening the Study page
    try:
        from services.study_service import get_study_targets, format_minutes_short

        for target in get_study_targets():
            if target["remaining_minutes"] <= 0 or target["on_pace"]:
                continue
            days_left = target["days_left"]
            if days_left > 7:
                continue
            if days_left < 0:
                level, icon = "danger", "⏰"
                title = f"{target['subject']} deadline has passed"
                message = (
                    f"{format_minutes_short(target['remaining_minutes'])} still needed — "
                    f"{target['feasibility_note']}."
                )
            else:
                level, icon = "warning", "⏳"
                title = f"{target['subject']} due in {days_left} day(s)"
                message = (
                    f"{target['feasibility_note']} · "
                    f"{format_minutes_short(target['remaining_minutes'])} still needed."
                )
            notifications.append({
                "level": level,
                "icon": icon,
                "title": title,
                "message": message,
                "category": "Study",
                "view": "Study",
            })
    except Exception:
        pass

    # 4. Financial Spending Alert (Danger/Warning)
    fin_summary = get_financial_summary()
    if fin_summary["monthly_income"] > 0 and fin_summary["monthly_net"] < 0:
        deficit = abs(fin_summary["monthly_net"])
        notifications.append({
            "level": "danger",
            "icon": "💸",
            "title": "Monthly Spending Deficit",
            "message": f"Expenses exceed income by {format_currency(deficit)} for this month.",
            "category": "Expenses",
            "view": "Expenses",
        })

    # 4b. Category budgets — the same thresholds the Finance page draws
    try:
        from services.expense_service import get_budget_status

        for row in get_budget_status():
            if row["budget"] <= 0:
                continue
            if row["is_exceeded"]:
                notifications.append({
                    "level": "danger",
                    "icon": "🚨",
                    "title": f"{row['category']} budget exceeded",
                    "message": (
                        f"{format_currency(row['spent'])} of {format_currency(row['budget'])} spent "
                        f"({row['percentage']}%) — {format_currency(abs(row['remaining']))} over the limit."
                    ),
                    "category": "Expenses",
                    "view": "Expenses",
                })
            elif row["is_warning"]:
                notifications.append({
                    "level": "warning",
                    "icon": "⚠️",
                    "title": f"{row['category']} budget almost used",
                    "message": (
                        f"{row['percentage']}% of {format_currency(row['budget'])} used · "
                        f"{format_currency(row['remaining'])} left this month."
                    ),
                    "category": "Expenses",
                    "view": "Expenses",
                })
    except Exception:
        pass

    # 4c. Recurring commitments falling due today
    try:
        from services.recurring_service import due_today

        rules = due_today()
        if rules:
            task_rules = [r["title"] for r in rules if r["kind"] == "task"]
            expense_rules = [r["title"] for r in rules if r["kind"] == "expense"]
            parts = []
            if task_rules:
                parts.append("task: " + ", ".join(task_rules[:3]))
            if expense_rules:
                parts.append("payment: " + ", ".join(expense_rules[:3]))
            notifications.append({
                "level": "info",
                "icon": "🔁",
                "title": f"{len(rules)} Recurring Item{'s' if len(rules) > 1 else ''} Today",
                "message": " · ".join(parts) + ".",
                "category": "Today",
                "view": "Today",
            })
    except Exception:
        pass

    # 4d. Hydration — the same reminder the Today page shows and toasts
    try:
        from services.hydration_service import notification as hydration_notification

        hydration_note = hydration_notification()
        if hydration_note:
            notifications.append(hydration_note)
    except Exception:
        pass

    return notifications


def generate_daily_briefing() -> str:
    """
    Synthesizes a cohesive executive summary paragraph of the user's current day.
    """
    today_formatted = date.today().strftime("%A, %B %d, %Y")
    task_metrics = get_task_metrics()
    habit_metrics = get_habit_metrics()
    fin_summary = get_financial_summary()

    pace_line = None
    try:
        from services.study_service import get_study_metrics, get_pace_briefing

        study = get_study_metrics()
        study_line = (
            f"- **Study Focus**: **{study['today_minutes']} of {study['daily_goal_minutes']} min** today "
            f"({'goal reached' if study['today_goal_met'] else 'goal pending'}), "
            f"goal streak **{study['current_streak']} day(s)**."
        )

        pace = get_pace_briefing()
        if pace.get("has_targets"):
            due_label = date.fromisoformat(pace["target_date"]).strftime("%b %d")
            forecast_bit = f" {pace['forecast_text']}" if pace.get("forecast_text") else ""
            pace_line = (
                f"- **Deadline Pace**: **{pace['subject']}** due {due_label} ({pace['timing']}) — "
                f"**{pace['required_per_day_text']}/day** needed, {pace['status']}.{forecast_bit}"
            )
    except Exception:
        study_line = "- **Study Focus**: tracker unavailable."

    lines = [
        f"**Executive Briefing for {today_formatted}**",
        "",
        f"- **Productivity**: You have **{task_metrics['active']} active tasks** ({task_metrics['due_today']} due today, {task_metrics['overdue']} overdue). Current completion rate is **{task_metrics['completion_rate']}%**.",
        f"- **Habits & Discipline**: **{habit_metrics['completed_today']} of {habit_metrics['total_active']}** habits completed today ({habit_metrics['today_completion_rate']}%). Top active streak is **{habit_metrics['longest_current_streak']} days** ({habit_metrics['top_habit']}).",
        f"- **Financial Snapshot**: Current month income is **{format_currency(fin_summary['monthly_income'])}** vs expenses of **{format_currency(fin_summary['monthly_expense'])}** (Net: **{format_currency(fin_summary['monthly_net'])}**, Savings Rate: **{fin_summary['savings_rate']}%**).",
        study_line,
    ]
    if pace_line:
        lines.append(pace_line)

    return "\n".join(lines)
