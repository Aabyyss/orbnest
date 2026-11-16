"""
AI Assistant & Conversational Intelligence Engine
Integrates OpenAI API with live context synthesis across Tasks, Expenses,
Habits, and Documents, with a robust offline heuristic fallback engine.
"""

from datetime import datetime, date
from typing import List, Dict, Any, Optional
import os
from openai import OpenAI
from database.connection import db_session
from config.settings import OPENAI_API_KEY, OPENAI_MODEL
from services.task_service import get_all_tasks, get_overdue_tasks, get_task_metrics
from services.expense_service import get_financial_summary, get_spending_by_category, get_transactions
from services.habit_service import get_habits, get_habit_metrics, get_habit_streak
from services.document_service import search_document_chunks


def _build_system_context(user_query: str) -> str:
    """
    Synthesizes live application state into a rich system context prompt.
    """
    today_str = date.today().strftime("%A, %B %d, %Y")
    now_time = datetime.now().strftime("%I:%M %p")

    # 1. Live Task Context
    task_metrics = get_task_metrics()
    overdue = get_overdue_tasks()
    pending = [t for t in get_all_tasks(status="Pending")[:5]]
    
    overdue_summary = (
        ", ".join([f"'{t['title']}' (due {t['due_date']})" for t in overdue[:5]])
        if overdue else "None"
    )
    pending_summary = (
        ", ".join([f"'{t['title']}' [Priority: {t['priority']}, Due: {t['due_date']}]" for t in pending])
        if pending else "None"
    )

    # 2. Financial Context
    fin = get_financial_summary()
    top_categories = get_spending_by_category()[:3]
    top_cat_str = (
        ", ".join([f"{c['category']}: ${c['amount']:,.2f} ({c['percentage']}%)" for c in top_categories])
        if top_categories else "None"
    )

    # 3. Habit Context
    habit_metrics = get_habit_metrics()
    active_habits = get_habits(active_only=True)
    today_iso = date.today().isoformat()
    
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT habit_id FROM habit_logs WHERE date = ? AND completed_count > 0",
            (today_iso,),
        )
        completed_ids = {r["habit_id"] for r in cursor.fetchall()}

    habits_status = []
    for h in active_habits[:5]:
        done = "✓ Completed" if h["id"] in completed_ids else "✗ Pending"
        streak = get_habit_streak(h["id"])["current_streak"]
        habits_status.append(f"{h['name']} ({done}, Streak: {streak} days)")
    habits_str = "; ".join(habits_status) if habits_status else "No habits configured"

    # 4. Relevant Document Context (RAG chunk retrieval)
    doc_chunks = search_document_chunks(user_query, top_k=2)
    doc_context = ""
    if doc_chunks:
        doc_context = "\n\nRELEVANT DOCUMENT EXCERPTS:\n" + "\n---\n".join([
            f"[Source: {c['filename']}]: {c['chunk_text']}" for c in doc_chunks
        ])

    context_prompt = f"""
You are the AI Executive Chief of Staff for this Personal Command Center.
Current Date: {today_str} ({now_time})

CURRENT LIVE SYSTEM STATE:
1. TASKS:
   - Total: {task_metrics['total']}, Completed: {task_metrics['completed']}, Pending: {task_metrics['pending']}
   - Overdue Tasks ({task_metrics['overdue']}): {overdue_summary}
   - Priority Pending Tasks: {pending_summary}

2. FINANCES (This Month):
   - Monthly Income: ${fin['monthly_income']:,.2f}
   - Monthly Expenses: ${fin['monthly_expense']:,.2f}
   - Net Balance: ${fin['monthly_net']:,.2f} (Savings Rate: {fin['savings_rate']}%)
   - Top Spending Categories: {top_cat_str}

3. HABITS:
   - Total Active: {habit_metrics['total_active']} | Completed Today: {habit_metrics['completed_today']} ({habit_metrics['today_completion_rate']}%)
   - Status: {habits_str}
{doc_context}

INSTRUCTIONS:
- You have direct visibility into the user's live personal data above.
- Answer queries accurately and helpfully using the real metrics above.
- If asked for advice, offer actionable, concise, prioritized recommendations.
- Keep tone professional, encouraging, and executive-level.
- Format responses cleanly with markdown bullet points and bold highlights.
"""
    return context_prompt.strip()


def _rule_based_fallback_response(query: str) -> str:
    """
    Intelligent local fallback engine when OpenAI API key is unavailable or offline.
    """
    q = query.lower()

    if any(k in q for k in ["overdue", "late", "missed"]):
        overdues = get_overdue_tasks()
        if not overdues:
            return "🎉 **Great news!** You have **0 overdue tasks**. All your active commitments are on track."
        items = "\n".join([f"- **{t['title']}** (Priority: `{t['priority']}`, Due: `{t['due_date']}`)" for t in overdues])
        return f"⚠️ **You have {len(overdues)} overdue task(s):**\n\n{items}\n\n*Tip: Tackle the highest priority items first to regain momentum.*"

    elif any(k in q for k in ["spend", "expense", "income", "money", "budget", "finance", "save"]):
        fin = get_financial_summary()
        categories = get_spending_by_category()[:3]
        cat_str = "\n".join([f"- **{c['category']}**: ${c['amount']:,.2f} ({c['percentage']}%)" for c in categories])
        return (
            f"💰 **Financial Summary for This Month:**\n"
            f"- **Total Income**: ${fin['monthly_income']:,.2f}\n"
            f"- **Total Expenses**: ${fin['monthly_expense']:,.2f}\n"
            f"- **Net Balance**: ${fin['monthly_net']:,.2f}\n"
            f"- **Savings Rate**: {fin['savings_rate']}%\n\n"
            f"**Top Spending Categories:**\n{cat_str if cat_str else 'No recorded expenses this month.'}"
        )

    elif any(k in q for k in ["task", "todo", "to-do", "pending"]):
        tasks = get_all_tasks(status="Pending")
        if not tasks:
            return "✅ **All caught up!** You have no pending tasks on your plate."
        top_tasks = tasks[:5]
        task_list = "\n".join([f"- **{t['title']}** (Priority: `{t['priority']}`, Due: `{t['due_date'] or 'None'}`)" for t in top_tasks])
        more = f"\n*...and {len(tasks) - 5} more pending tasks.*" if len(tasks) > 5 else ""
        return f"📋 **You have {len(tasks)} pending task(s):**\n\n{task_list}{more}"

    elif any(k in q for k in ["habit", "streak", "routine"]):
        metrics = get_habit_metrics()
        return (
            f"🎯 **Habit Tracking Overview:**\n"
            f"- **Active Habits**: {metrics['total_active']}\n"
            f"- **Completed Today**: {metrics['completed_today']} ({metrics['today_completion_rate']}%)\n"
            f"- **Top Current Streak**: {metrics['longest_current_streak']} days ({metrics['top_habit']})\n\n"
            f"*Check the Habits tab to toggle remaining check-ins for today!*"
        )

    elif any(k in q for k in ["summary", "brief", "today", "overview", "hello", "hi", "status"]):
        from services.notification_service import generate_daily_briefing
        return f"👋 **Hello! Here is your current Command Center Briefing:**\n\n{generate_daily_briefing()}"

    else:
        # Check if user asked about documents
        chunks = search_document_chunks(query, top_k=2)
        if chunks:
            text = "\n\n".join([f"**From `{c['filename']}`:**\n> {c['chunk_text']}" for c in chunks])
            return f"📄 **Relevant Document Information Found:**\n\n{text}"

        return (
            "🤖 **Assistant Ready:** I can assist you with:\n"
            "- **Tasks**: 'What tasks are overdue?', 'What do I have to do today?'\n"
            "- **Finances**: 'How much have I spent this month?', 'Show my savings rate'\n"
            "- **Habits**: 'What is my current streak?', 'Show my habits'\n"
            "- **Documents**: Inquire about any uploaded PDF/TXT content\n\n"
            "*Note: Running in built-in offline intelligence mode. Add an `OPENAI_API_KEY` in settings to enable full conversational LLM reasoning.*"
        )


def send_chat_message(user_message: str, session_id: str = "default") -> str:
    """
    Handles user chat message, injects live context, queries OpenAI (or fallback),
    and records the exchange in the database.
    """
    cleaned_input = user_message.strip()
    if not cleaned_input:
        return "Please enter a message or question."

    # Persist user message
    now_iso = datetime.now().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES (?, 'user', ?, '', ?)
            """,
            (session_id, cleaned_input, now_iso),
        )

    # Check if OpenAI API key is active
    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()
    response_text = ""

    if api_key and api_key != "your_openai_api_key_here":
        try:
            client = OpenAI(api_key=api_key)
            system_prompt = _build_system_context(cleaned_input)

            # Retrieve recent conversation history
            recent_history = get_chat_history(session_id=session_id, limit=6)
            messages = [{"role": "system", "content": system_prompt}]

            for msg in reversed(recent_history[:-1]):  # exclude the just-added user message
                messages.append({"role": msg["role"], "content": msg["content"]})
            messages.append({"role": "user", "content": cleaned_input})

            completion = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", OPENAI_MODEL),
                messages=messages,
                temperature=0.7,
                max_tokens=800,
            )
            response_text = completion.choices[0].message.content or "No response generated."
        except Exception as exc:
            # Fall back cleanly if OpenAI fails (quota, network, or invalid key)
            fallback = _rule_based_fallback_response(cleaned_input)
            response_text = (
                f"{fallback}\n\n"
                f"*(Notice: OpenAI API error encountered: {str(exc)[:120]}. Displaying built-in system response.)*"
            )
    else:
        # Offline rule-based engine
        response_text = _rule_based_fallback_response(cleaned_input)

    # Persist assistant response
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES (?, 'assistant', ?, 'system_context', ?)
            """,
            (session_id, response_text, datetime.now().isoformat()),
        )

    return response_text


def get_chat_history(session_id: str = "default", limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves chronological chat messages for a session."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM chat_messages
            WHERE session_id = ?
            ORDER BY id ASC
            LIMIT ?
            """,
            (session_id, limit),
        )
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def clear_chat_history(session_id: str = "default") -> bool:
    """Wipes chat history for a session."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        return cursor.rowcount > 0
