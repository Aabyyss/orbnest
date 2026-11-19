"""
AI Assistant & Conversational Intelligence Engine
Integrates multiple free and commercial LLM engines with live context synthesis
across Tasks, Expenses, Habits, and Documents, plus a robust offline multilingual
action & query engine supporting English, Urdu, Saraiki, and Korean with voice synthesis.

Supported Providers:
1. Built-in Offline Intelligence (100% Free, unlimited, zero setup, no key)
2. Groq (Free Tier, ultra-fast Llama-3.3 70B & 8B, high rate limits)
3. OpenRouter (Free open-source LLMs)
4. Ollama (100% Free local private offline LLMs via localhost:11434)
5. OpenAI (Paid API keys: GPT-4o, GPT-4o-mini)
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import os
import re
from openai import OpenAI
from database.connection import db_session
from config.settings import (
    AI_PROVIDER,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
)
from services.task_service import (
    get_all_tasks,
    get_overdue_tasks,
    get_task_metrics,
    create_task,
    mark_task_status,
    delete_task,
)
from services.expense_service import (
    get_financial_summary,
    get_spending_by_category,
    get_transactions,
    add_transaction,
    suggest_category_from_description,
)
from services.habit_service import (
    get_habits,
    get_habit_metrics,
    get_habit_streak,
    create_habit,
    log_habit_progress,
    toggle_habit_log,
)
from services.document_service import search_document_chunks
from services.voice_service import detect_language, synthesize_speech
from services.ai_response import AIResponse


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
    fin_summary = get_financial_summary()
    top_categories = get_spending_by_category()[:4]
    cat_summary = (
        ", ".join([f"{c['category']}: ${c['amount']:,.2f} ({c['percentage']}%)" for c in top_categories])
        if top_categories else "No expenses recorded this month"
    )

    # 3. Habit Context
    habit_metrics = get_habit_metrics()

    # 4. Study & Focus Context
    try:
        from services.study_service import get_study_metrics
        study_m = get_study_metrics()
        study_summary = (
            f"{study_m['today_minutes']} min focused today ({study_m['today_sessions']} sessions), "
            f"daily goal {study_m['daily_goal_minutes']} min "
            f"({'met' if study_m['today_goal_met'] else 'not met yet'}), "
            f"Total {study_m['total_hours']} hours, Goal streak: {study_m['current_streak']} days, "
            f"Top Subject: {study_m['top_subject']} (break sessions never count)"
        )
    except Exception:
        study_summary = "Study tracker operational"

    # 5. User Strategic Goals Memory
    user_goals_summary = "None specified"
    try:
        with db_session() as conn:
            c = conn.cursor()
            c.execute("SELECT title, target_date, category FROM user_goals WHERE status = 'Active' LIMIT 5")
            g_rows = c.fetchall()
            if g_rows:
                user_goals_summary = ", ".join([f"'{r['title']}' ({r['category']})" for r in g_rows])
    except Exception:
        pass

    # 6. Semantic Document Knowledge Retrieval
    doc_chunks = search_document_chunks(user_query, top_k=3)
    doc_context = ""
    if doc_chunks:
        doc_context = "\nRELEVANT DOCUMENT EXCERPTS (from user uploaded files):\n" + "\n---\n".join(
            [f"[{c['filename']}]: {c['chunk_text']}" for c in doc_chunks]
        )

    context_prompt = f"""
You are the AI Executive Chief of Staff for the Personal Command Center.
Current Real-World Time: {now_time} on {today_str}.

LIVE COMMAND CENTER OPERATIONAL STATUS:
- Tasks Overview: {task_metrics['active']} active commitments ({task_metrics['completed']} completed, completion rate {task_metrics['completion_rate']}%)
- Overdue Tasks ({task_metrics['overdue']}): {overdue_summary}
- Upcoming Pending Tasks: {pending_summary}
- Financial Overview (Current Month):
  * Total Income: ${fin_summary['monthly_income']:,.2f}
  * Total Expenses: ${fin_summary['monthly_expense']:,.2f}
  * Net Cash Flow: ${fin_summary['monthly_net']:,.2f}
  * Savings Rate: {fin_summary['savings_rate']}%
  * Top Spending Breakdown: {cat_summary}
- Habit Consistency:
  * Check-ins Today: {habit_metrics['completed_today']} / {habit_metrics['total_active']} active habits ({habit_metrics['today_completion_rate']}%)
  * Longest Current Streak: {habit_metrics['longest_current_streak']} days ({habit_metrics['top_habit']})
- User Long-Term Goals Memory: {user_goals_summary}
- Study Time & Focus Partner:
  * {study_summary}
{doc_context}

INSTRUCTIONS FOR BEHAVIOR:
- You support multilingual executive inquiries in English, Urdu (اردو), Saraiki (سرائیکی), and Korean (한국어).
- If the user addresses you in Urdu, answer in polite, clear Urdu.
- If the user addresses you in Saraiki, answer warmly in pure Saraiki (سرائیکی).
- If the user addresses you in Korean, answer in courteous polite Korean (존댓말).
- Otherwise, answer in articulate, crisp executive English.
- If the user asks to execute an action (e.g. create task, add expense), inform them what was done or guide them concisely.
- Keep responses clean, well-structured with markdown highlights, and actionable.
"""
    return context_prompt.strip()


def _execute_voice_or_text_action(query: str, lang: str) -> Optional[str]:
    """
    Parses conversational and voice commands to automatically perform state changes
    (creating tasks, recording expenses, completing habits) in the database.
    Supports English, Urdu, Saraiki, and Korean commands!
    """
    q_lower = query.lower().strip()
    today = date.today()
    tomorrow = today + timedelta(days=1)

    # 1. ACTION: Create Task
    task_match = None
    m_en = re.search(r"(?:add|create|new|schedule)(?:\s+(?:an?|urgent|high|low|medium|important|new|priority))*\s+task(?:\s+to|\s+for|\s*:)?\s+(.+)", q_lower)
    if m_en:
        task_match = m_en.group(1).strip()

    m_ur = re.search(r"(?:نیا|نواں)?\s*(?:کام|ٹاسک|کم)\s*(?:لکھو|بناؤ|ایڈ کرو|شامل کرو|پاؤ)(?:\s*:)?\s*(.+)", query)
    if m_ur:
        task_match = m_ur.group(1).strip()

    m_ko = re.search(r"(.+?)(?:\s+할일|\s+작업|\s+태스크)(?:\s+추가|\s+등록|\s+만들어)", query)
    if m_ko:
        task_match = m_ko.group(1).strip()

    if task_match:
        prio = "Medium"
        if any(w in task_match.lower() or w in query for w in ["urgent", "ضروری", "ارجنٹ", "اہم", "긴급"]):
            prio = "Urgent"
        elif any(w in task_match.lower() or w in query for w in ["high", "اہم", "ضروری", "높음"]):
            prio = "High"

        due_d = tomorrow.strftime("%Y-%m-%d") if any(w in task_match.lower() or w in query for w in ["tomorrow", "کل", "سبھا", "کلھ", "내일"]) else today.strftime("%Y-%m-%d")

        clean_title = re.sub(r"\b(tomorrow|urgent|high|priority|today|by tomorrow)\b", "", task_match, flags=re.IGNORECASE).strip()
        if not clean_title:
            clean_title = task_match

        task_id = create_task(title=clean_title.capitalize(), priority=prio, due_date=due_d, description="Created via AI Executive Voice & Chat Command")
        
        if lang == "ur":
            return f"✅ **ٹاسک بن گیا!** میں نے آپ کا نیا ٹاسک **'{clean_title}'** (ترجیح: `{prio}`, آخری تاریخ: `{due_d}`) شامل کر دیا ہے۔"
        elif lang == "skr":
            return f"✅ **کم شامل تھی ڳیا!** تہاݙا نواں کم **'{clean_title}'** (ضرورت: `{prio}`, تاریخ: `{due_d}`) کمانڈ سینٹر وچ درج کر ݙتا ہے۔"
        elif lang == "ko":
            return f"✅ **새 작업 등록 완료!** **'{clean_title}'** (우선순위: `{prio}`, 마감일: `{due_d}`) 작업이 성공적으로 추가되었습니다."
        else:
            return f"✅ **Task Created Successfully!**\n- **Title**: {clean_title}\n- **Priority**: `{prio}`\n- **Due Date**: `{due_d}`\n*(Task ID: #{task_id})*"

    # 2. ACTION: Add Expense (Handles "I spent 1500 on lunch", "Add expense 45 for groceries", etc.)
    m_exp_en = re.search(r"(?:i\s+)?(?:spent|paid|bought|add\s+expense|record\s+expense|expense\s+of)\s*(?:rs\.?|pkr|\$)?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:for|on|in)?\s*(.*)", q_lower)
    if m_exp_en:
        amount = float(m_exp_en.group(1))
        desc = (m_exp_en.group(2) or "Miscellaneous Expense").strip()
        cat = suggest_category_from_description(desc, default_category="Food & Dining" if any(w in desc for w in ["lunch", "dinner", "coffee", "breakfast", "burger", "food", "tea"]) else "Other")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Nova logged: {desc.capitalize() or 'Expense'}")
        if lang == "ur":
            return f"💸 **خرچہ درج ہو گیا!** Rs. {amount:,.0f} کی رقم **{cat}** ({desc}) کے کھاتے میں درج کر دی گئی ہے۔"
        elif lang == "skr":
            return f"💸 **خرچہ لکھ گھدا ہے!** Rs. {amount:,.0f} دا خرچہ **{cat}** وچ شامل تھی ڳیا ہے۔"
        elif lang == "ko":
            return f"💸 **지출 기록 완료!** **{cat}** 항목으로 Rs. {amount:,.0f} 지출이 등록되었습니다."
        else:
            return f"💸 **Expense Recorded!**\n- **Amount**: Rs. {amount:,.0f}\n- **Category**: `{cat}`\n- **Notes**: {desc.capitalize() or 'Expense'}\n*(Logged directly to Financial Intelligence)*"

    m_exp_ur = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:روپے|ڈالر|\$)?\s*(?:کا|دا)?\s*خرچ[اہ]\s*(?:لکھو|درج کرو|پاؤ)?\s*(.*)", query)
    if m_exp_ur:
        amount = float(m_exp_ur.group(1))
        desc = (m_exp_ur.group(2) or "عام خرچہ").strip()
        cat = suggest_category_from_description(desc, default_category="Food & Dining" if any(w in desc for w in ["کھانا", "روٹی", "چائے", "کھاݨا"]) else "Other")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Voice/Chat: {desc}")
        if lang == "skr":
            return f"💸 **خرچہ لکھ گھدا ہے!** Rs. {amount:,.0f} دا خرچہ **{cat}** وچ درج تھی ڳیا ہے۔"
        else:
            return f"💸 **خرچہ درج ہو گیا!** Rs. {amount:,.0f} کی رقم **{cat}** کے کھاتے میں کامیابی سے درج کر دی گئی ہے۔"

    m_exp_ko = re.search(r"(.+?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:달러|\$|원)?\s*지출", query)
    if m_exp_ko:
        desc = m_exp_ko.group(1).strip()
        amount = float(m_exp_ko.group(2))
        cat = suggest_category_from_description(desc, default_category="Food & Dining")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Voice/Chat: {desc}")
        return f"💸 **지출 기록 완료!** **{cat}** 항목 ({desc})에 Rs. {amount:,.0f} 지출이 등록되었습니다."

    # Cross-Module Interconnection: "Study chemistry for 2 hours" -> creates task AND sets focus target!
    m_study_task = re.search(r"(?:study|focus\s+on|learn)\s+([a-zA-Z0-9\s]+?)\s+for\s+([0-9]+)\s*(hours?|hrs?|h|minutes?|mins?|m)", q_lower)
    if m_study_task:
        subject = m_study_task.group(1).strip().title()
        val = int(m_study_task.group(2))
        unit = m_study_task.group(3).lower()
        duration_minutes = (val * 60) if "h" in unit else val
        today_iso = today.strftime("%Y-%m-%d")

        # 1. Create matching task
        task_id = create_task(
            title=f"Study {subject}",
            priority="High",
            due_date=today_iso,
            description=f"Focus target: {val} {unit} with Nova",
        )

        # 2. Set study target
        try:
            from services.study_service import set_study_target, get_saved_partner_name
            set_study_target(subject=subject, target_date=today_iso, estimated_minutes=duration_minutes)
            partner = get_saved_partner_name()
        except Exception:
            partner = "Nova"

        return (
            f"🎯 **Cross-Module Focus Activated!**\n"
            f"- **Task Created**: `Study {subject}` (Priority: High · Due: Today)\n"
            f"- **Focus Target**: {duration_minutes} minutes logged for `{subject}` with **{partner}** 🐾\n"
            f"*(Finishing this study session will automatically complete the task and count toward your habit streak!)*"
        )

    # 3. ACTION: Complete Task
    m_done = re.search(r"(?:complete|finish|mark\s+(?:as\s+)?done|done\s+with|resolve|mark\s+task\s+done)(?:\s+task)?\s+(.+)", q_lower)
    if m_done:
        target = m_done.group(1).strip()
        all_tasks = get_all_tasks()
        matching = [t for t in all_tasks if target in t["title"].lower() or (target.isdigit() and t["id"] == int(target))]
        if matching:
            t = matching[0]
            mark_task_status(t["id"], "Completed")
            return f"🎉 **Task Completed!** Marked **'{t['title']}'** as completed. Great job staying on track in Orbnest!"

    # 4. ACTION: Delete Task
    m_del = re.search(r"(?:delete|remove|cancel|drop)(?:\s+task)?\s+(.+)", q_lower)
    if m_del:
        target = m_del.group(1).strip()
        all_tasks = get_all_tasks()
        matching = [t for t in all_tasks if target in t["title"].lower() or (target.isdigit() and t["id"] == int(target))]
        if matching:
            t = matching[0]
            delete_task(t["id"])
            return f"🗑️ **Task Removed!** Deleted **'{t['title']}'** from your task list."

    # 5. ACTION: Add Income
    m_inc = re.search(r"(?:add\s+income|received|earned|got\s+paid|record\s+income)\s+\$?([0-9]+(?:\.[0-9]+)?)(?:\s+(?:from|for|as)\s+(.+))?", q_lower)
    if m_inc:
        amount = float(m_inc.group(1))
        desc = (m_inc.group(2) or "Income Deposit").strip()
        cat = "Salary" if "salary" in desc.lower() else ("Freelance" if "freelance" in desc.lower() else "Other")
        add_transaction(trans_type="Income", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Logged via AI: {desc}")
        return f"💵 **Income Recorded!**\n- **Amount**: +${amount:,.2f}\n- **Category**: `{cat}`\n- **Notes**: {desc}"

    # 6. ACTION: Habit Check-In / Logging
    m_habit = re.search(r"(?:check\s*in|log\s+habit|did\s+my|completed\s+habit|done\s+with\s+habit)\s+(.+)", q_lower)
    if m_habit:
        h_target = m_habit.group(1).strip()
        habits = get_habits()
        matching = [h for h in habits if h_target in h["name"].lower() or (h_target.isdigit() and h["id"] == int(h_target))]
        if matching:
            h = matching[0]
            toggle_habit_log(h["id"], today.strftime("%Y-%m-%d"))
            streak = get_habit_streak(h["id"])
            return f"🎯 **Habit Check-In Complete!** Logged **'{h['name']}'** for today!\n🔥 **Current Streak**: {streak} consecutive day(s)."

    # 7. ACTION: Create Habit
    m_new_h = re.search(r"(?:create\s+habit|new\s+habit|add\s+habit|establish\s+habit)\s+(.+)", q_lower)
    if m_new_h:
        h_name = m_new_h.group(1).strip().capitalize()
        h_id = create_habit(name=h_name, description="Created via Orbnest AI", frequency="Daily")
        return f"🌱 **New Routine Created!**\n- **Habit**: {h_name}\n- **Frequency**: Daily\n*(Habit ID: #{h_id})*"

    # 8. ACTION: Log Study Session
    m_study = re.search(r"(?:log\s+study|studied|focus\s+session|recorded\s+study)\s+([0-9]+)\s*(?:m|min|minutes)?(?:\s+(?:on|for|in)\s+(.+))?", q_lower)
    if m_study:
        mins = int(m_study.group(1))
        subj = (m_study.group(2) or "General Focus").strip().title()
        try:
            from services.study_service import log_study_session, get_saved_partner_name
            partner_name = get_saved_partner_name()
            log_study_session(subject=subj, duration_minutes=mins)
            return f"⏱️ **Focus Session Logged!**\n- **Duration**: {mins} minutes\n- **Subject**: `{subj}`\n- **Partner**: {partner_name} 🐾"
        except Exception:
            pass

    return None


def _rule_based_fallback_response(query: str, lang: str = "en") -> str:
    """
    Intelligent local fallback engine when running offline without external LLM keys.
    Provides complete answers across English, Urdu, Saraiki, and Korean.
    """
    q = query.lower()
    task_metrics = get_task_metrics()
    fin = get_financial_summary()
    habit_metrics = get_habit_metrics()

    # 1. SARAIKI (سرائیکی)
    if lang == "skr":
        if any(k in q for k in ["کم", "task", "باقی", "کیڑھے", "کام", "todo"]):
            tasks = get_all_tasks(status="Pending")
            if not tasks:
                return "✅ **سارے کم نبڑ ڳئے ہن!** ایں ویلے تہاݙا کوئی کم باقی کائنی۔"
            items = "\n".join([f"- **{t['title']}** (ضرورت: `{t['priority']}`, آخری تاریخ: `{t['due_date'] or 'کائنی'}`)" for t in tasks[:5]])
            return f"📋 **تہاݙے ذمہ ایں ویلے کل {len(tasks)} کم باقی ہن:**\n\n{items}\n\n*تے {task_metrics['overdue']} کماں دی تاریخ لنگھ ڳئی ہے۔ ہمت نال نبڑاؤ!*"
        elif any(k in q for k in ["خرچ", "روپے", "پیسے", "finance", "spend", "expense", "بچت", "کمائی"]):
            categories = get_spending_by_category()[:3]
            cat_str = "\n".join([f"- **{c['category']}**: ${c['amount']:,.2f} ({c['percentage']}%)" for c in categories])
            return (
                f"💰 **ایں مہینے دا مالیاتی خلاصہ:**\n"
                f"- **کل کمائی**: ${fin['monthly_income']:,.2f}\n"
                f"- **کل خرچہ**: ${fin['monthly_expense']:,.2f}\n"
                f"- **بچت**: ${fin['monthly_net']:,.2f} ({fin['savings_rate']}%)\n\n"
                f"**وݙے خرچے:**\n{cat_str if cat_str else 'ایں مہینے کوئی خرچہ درج کائنی۔'}"
            )
        elif any(k in q for k in ["عادت", "habit", "روٹین", "اسٹریک"]):
            return (
                f"🎯 **عادات دی کارکردگی:**\n"
                f"- تساں اڄ {habit_metrics['total_active']} وچوں **{habit_metrics['completed_today']}** عادات پوریاں کر گھدن ({habit_metrics['today_completion_rate']}%)\n"
                f"- تہاݙی سب توں وݙی اسٹریک **{habit_metrics['longest_current_streak']} ݙینھاں** دی ہے ({habit_metrics['top_habit']})!"
            )
        elif any(k in q for k in ["سلام", "کیویں", "کون ہو", "مدد"]):
            return "👋 **سلام وݙے سئیں!** میں تہاݙا ذاتی صوتی و تحریری کمانڈ سینٹر معاون ہاں۔ تساں میݙے نال سرائیکی، اردو یا انگریزی وچ کماں، خرچے یا عادات بارے پچھ سڳدے ہو!"
        return f"🌾 **سرائیکی کمانڈ سینٹر حاضر ہے:** میں تہاݙے کماں ({task_metrics['pending']} باقی)، خرچے (${fin['monthly_expense']:,.0f}) تے عادات دی نگرانی کریندا پیاں۔"

    # 2. URDU (اردو)
    elif lang == "ur":
        if any(k in q for k in ["کام", "ٹاسک", "task", "رہ گئے", "todo", "باقی"]):
            tasks = get_all_tasks(status="Pending")
            if not tasks:
                return "✅ **بہت خوب!** آپ کے تمام کام مکمل ہو چکے ہیں، کوئی کام التوا میں نہیں ہے۔"
            items = "\n".join([f"- **{t['title']}** (ترجیح: `{t['priority']}`, تاریخ: `{t['due_date'] or 'کوئی نہیں'}`)" for t in tasks[:5]])
            return f"📋 **آپ کے اس وقت {len(tasks)} کام باقی ہیں:**\n\n{items}\n\n*جن میں سے {task_metrics['overdue']} کاموں کی آخری تاریخ گزر چکی ہے۔*"
        elif any(k in q for k in ["خرچ", "پیسے", "بجٹ", "finance", "expense", "آمدن", "بچت"]):
            categories = get_spending_by_category()[:3]
            cat_str = "\n".join([f"- **{c['category']}**: ${c['amount']:,.2f} ({c['percentage']}%)" for c in categories])
            return (
                f"💰 **اس مہینے کی مالیاتی رپورٹ:**\n"
                f"- **کل آمدن**: ${fin['monthly_income']:,.2f}\n"
                f"- **کل اخراجات**: ${fin['monthly_expense']:,.2f}\n"
                f"- **خالص بچت**: ${fin['monthly_net']:,.2f}\n"
                f"- **بچت کی شرح**: {fin['savings_rate']}%\n\n"
                f"**نمایاں اخراجات:**\n{cat_str if cat_str else 'اس مہینے کوئی اخراجات درج نہیں ہیں۔'}"
            )
        elif any(k in q for k in ["عادت", "habit", "روٹین"]):
            return (
                f"🎯 **عادات کی پیش رفت:**\n"
                f"- آج مکمل شدہ: {habit_metrics['completed_today']} از {habit_metrics['total_active']} ({habit_metrics['today_completion_rate']}%)\n"
                f"- بہترین تسلسل: {habit_metrics['longest_current_streak']} دن ({habit_metrics['top_habit']})"
            )
        elif any(k in q for k in ["سلام", "کیسے ہو", "کون ہو", "مدد"]):
            return "👋 **السلام علیکم!** میں آپ کا ایگزیکٹو اے آئی اسسٹنٹ ہوں۔ میں آپ کے ٹاسکس، اخراجات، عادات اور دستاویزات میں رہنمائی کے لیے تیار ہوں۔"
        return f"🇵🇰 **اردو کمانڈ سینٹر:** آپ کے {task_metrics['pending']} کام زیر التوا ہیں اور اس مہینے کا کل خرچ ${fin['monthly_expense']:,.2f} ہے۔"

    # 3. KOREAN (한국어)
    elif lang == "ko":
        if any(k in q for k in ["업무", "할일", "작업", "task", "마감"]):
            tasks = get_all_tasks(status="Pending")
            if not tasks:
                return "✅ **모든 작업 완료!** 현재 대기 중인 할 일이 없습니다."
            items = "\n".join([f"- **{t['title']}** (우선순위: `{t['priority']}`, 마감일: `{t['due_date'] or '없음'}`)" for t in tasks[:5]])
            return f"📋 **현재 대기 중인 업무는 {len(tasks)}개입니다:**\n\n{items}\n\n*(마감 기한 초과: {task_metrics['overdue']}개)*"
        elif any(k in q for k in ["지출", "소비", "돈", "예산", "비용", "expense", "수입"]):
            return (
                f"💰 **이번 달 재정 현황 요약:**\n"
                f"- **총 수입**: ${fin['monthly_income']:,.2f}\n"
                f"- **총 지출**: ${fin['monthly_expense']:,.2f}\n"
                f"- **순 잔액**: ${fin['monthly_net']:,.2f} (저축률 {fin['savings_rate']}%)"
            )
        elif any(k in q for k in ["습관", "루틴", "habit", "스트릭"]):
            return (
                f"🎯 **습관 달성 현황:**\n"
                f"- 오늘 완료: {habit_metrics['total_active']}개 중 {habit_metrics['completed_today']}개 달성\n"
                f"- 최장 연속 기록: {habit_metrics['longest_current_streak']}일 ({habit_metrics['top_habit']})"
            )
        return "안녕하세요! AI 커맨드 센터 지능형 비서입니다. 업무, 지출, 습관 관련 질문을 도와드리겠습니다."

    # 4. ENGLISH
    else:
        if any(k in q for k in ["overdue", "late", "missed"]):
            overdues = get_overdue_tasks()
            if not overdues:
                return "🎉 **Great news!** You have **0 overdue tasks**. All your active commitments are on track."
            items = "\n".join([f"- **{t['title']}** (Priority: `{t['priority']}`, Due: `{t['due_date']}`)" for t in overdues])
            return f"⚠️ **You have {len(overdues)} overdue task(s):**\n\n{items}\n\n*Tip: Tackle the highest priority items first to regain momentum.*"

        elif any(k in q for k in ["spend", "expense", "income", "money", "budget", "finance", "save"]):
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
            return (
                f"🎯 **Habit Tracking Overview:**\n"
                f"- **Active Habits**: {habit_metrics['total_active']}\n"
                f"- **Completed Today**: {habit_metrics['completed_today']} ({habit_metrics['today_completion_rate']}%)\n"
                f"- **Top Current Streak**: {habit_metrics['longest_current_streak']} days ({habit_metrics['top_habit']})\n\n"
                f"*Check the Habits tab to toggle remaining check-ins for today!*"
            )

        elif any(k in q for k in ["study", "focus", "partner", "pomodoro", "clock"]):
            from services.study_service import get_study_metrics
            sm = get_study_metrics()
            return (
                f"⏱️ **Study & Focus Partner Overview:**\n"
                f"- **Focused Today**: {sm['today_minutes']} minutes ({sm['today_sessions']} sessions)\n"
                f"- **Daily Goal**: {sm['today_minutes']} / {sm['daily_goal_minutes']} minutes "
                f"({'reached 🎯' if sm['today_goal_met'] else str(sm['minutes_to_goal']) + ' min to go'})\n"
                f"- **All-Time Focus**: {sm['total_hours']} hours across {sm['total_sessions']} sessions\n"
                f"- **Goal Streak**: {sm['current_streak']} consecutive day(s) meeting the target\n"
                f"- **Rest Today**: {sm['today_break_minutes']} minutes (breaks never count as focus)\n"
                f"- **Leading Subject**: {sm['top_subject']}\n\n"
                f"*Visit the **⏱️ Study & Focus Partner** workspace to activate your Big Clock with Bella 🐰, Rusty 🦊, Koko 🐨, or Nova 🤖!*"
            )

        elif any(k in q for k in ["summary", "brief", "today", "overview", "hello", "hi", "hey", "nova", "orbnest", "morning", "evening", "status"]):
            from services.notification_service import generate_daily_briefing
            return f"👋 **Hello! Welcome to Orbnest — your cozy space to stay on track.**\n\nI am Nova, your personal AI companion. Here is your current briefing:\n\n{generate_daily_briefing()}\n\n*Tell me any task, expense, habit, or study session to manage!*"

        else:
            chunks = search_document_chunks(query, top_k=2)
            if chunks:
                text = "\n\n".join([f"**From `{c['filename']}`:**\n> {c['chunk_text']}" for c in chunks])
                return f"📄 **Relevant Document Information Found:**\n\n{text}"

            return (
                "🪐 **Orbnest AI Companion:** I'm right here with you! As your cozy assistant, I can directly manage your whole space:\n\n"
                "- 📋 **Tasks**: *'Add task prepare presentation tomorrow'*, *'Complete task slides'*, *'Delete task ...'*\n"
                "- 💰 **Finances**: *'Add expense 25 for lunch'*, *'Add income 1500 freelance'*, *'Show my spending'*\n"
                "- 🎯 **Habits**: *'Check in habit meditation'*, *'Create habit 30 min reading'*, *'What is my streak?'*\n"
                "- ⏱️ **Study**: *'Log study 45 minutes for AI'*, *'How much did I study today?'*\n"
                "- 🌐 **Languages**: Speaks English, Urdu (اردو), Saraiki (سرائیکی), and Korean (한국어)\n\n"
                "How can I help you stay on track today?"
            )


def _call_external_llm(cleaned_input: str, session_id: str) -> Optional[str]:
    """
    Routes the query to the chosen AI provider (OpenAI, Groq, OpenRouter, or Ollama).
    Returns the generated response text or None if fallback should take over.
    """
    provider = os.getenv("AI_PROVIDER", AI_PROVIDER).strip()
    system_prompt = _build_system_context(cleaned_input)
    recent_history = get_chat_history(session_id=session_id, limit=6)
    messages = [{"role": "system", "content": system_prompt}]

    for msg in reversed(recent_history):
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": cleaned_input})

    # 1. Groq (Free Tier with High Rate Limits)
    if "groq" in provider.lower():
        api_key = os.getenv("GROQ_API_KEY", GROQ_API_KEY).strip()
        if not api_key:
            return None
        client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
        model = os.getenv("GROQ_MODEL", GROQ_MODEL).strip()
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=700,
        )
        return completion.choices[0].message.content

    # 2. OpenRouter (Free models)
    elif "openrouter" in provider.lower():
        api_key = os.getenv("OPENROUTER_API_KEY", OPENROUTER_API_KEY).strip()
        if not api_key:
            return None
        client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")
        model = os.getenv("OPENROUTER_MODEL", OPENROUTER_MODEL).strip()
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=700,
        )
        return completion.choices[0].message.content

    # 3. Ollama (100% Free Local Offline LLM)
    elif "ollama" in provider.lower():
        base_url = os.getenv("OLLAMA_BASE_URL", OLLAMA_BASE_URL).strip()
        client = OpenAI(api_key="ollama", base_url=base_url)
        model = os.getenv("OLLAMA_MODEL", OLLAMA_MODEL).strip()
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=700,
        )
        return completion.choices[0].message.content

    # 4. OpenAI (Paid API Key)
    elif "openai" in provider.lower():
        api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()
        if not api_key or api_key == "your_openai_api_key_here":
            return None
        client = OpenAI(api_key=api_key)
        model = os.getenv("OPENAI_MODEL", OPENAI_MODEL).strip()
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=700,
        )
        return completion.choices[0].message.content

    return None


def send_chat_message(
    user_message: str,
    session_id: str = "default",
    generate_speech: bool = False,
) -> Dict[str, Any]:
    """
    Handles user chat message, parses live actions (add task, record expense),
    injects live context, queries the selected AI engine (or fallback),
    synthesizes speech if requested, and records the exchange in the database.
    """
    cleaned_input = user_message.strip()
    if not cleaned_input:
        return AIResponse(text="Please enter a message or command.", language="en", audio_bytes=None)

    detected_lang = detect_language(cleaned_input)

    # 1. First check if user executed an action command (Create Task, Add Expense, etc.)
    action_result = _execute_voice_or_text_action(cleaned_input, detected_lang)
    response_text = ""

    if action_result:
        response_text = action_result
    else:
        # 2. Query configured external LLM engine (OpenAI, Groq, OpenRouter, or Ollama)
        try:
            llm_text = _call_external_llm(cleaned_input, session_id=session_id)
            if llm_text:
                response_text = llm_text
            else:
                response_text = _rule_based_fallback_response(cleaned_input, detected_lang)
        except Exception as exc:
            # If external connection fails, gracefully fall back to local intelligence
            fallback_ans = _rule_based_fallback_response(cleaned_input, detected_lang)
            provider_name = os.getenv("AI_PROVIDER", AI_PROVIDER)
            response_text = f"{fallback_ans}\n\n*(Notice: {provider_name} request failed [{str(exc)[:90]}]. Used built-in local intelligence.)*"

    # 3. Persist conversation in database
    now_iso = datetime.now().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES (?, 'user', ?, ?, ?)
            """,
            (session_id, cleaned_input, f"lang_{detected_lang}", now_iso),
        )
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES (?, 'assistant', ?, ?, ?)
            """,
            (session_id, response_text, f"lang_{detected_lang}", now_iso),
        )

    # 4. Synthesize speech if requested
    audio_bytes = None
    if generate_speech:
        audio_bytes, _ = synthesize_speech(response_text, language_code=detected_lang)

    return AIResponse(
        text=response_text,
        language=detected_lang,
        audio_bytes=audio_bytes,
    )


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


# --------------------------------------------------------------------------- #
# AI Daily Briefing & Confirmation Proposal Engine
# --------------------------------------------------------------------------- #

def generate_ai_daily_briefing(user_name: str = "Friend") -> Dict[str, Any]:
    """
    Synthesizes an intelligent executive briefing for the dashboard:
    today's deliverables, streaks at risk, and spending pulse.
    """
    from datetime import date
    from services.task_service import get_task_metrics, get_all_tasks
    from services.expense_service import get_financial_summary
    from services.habit_service import get_habit_metrics, get_weekly_matrix
    from services.study_service import get_study_metrics

    today_iso = date.today().isoformat()
    tasks = get_all_tasks(status="Pending")
    urgent_tasks = [t for t in tasks if t["priority"] in ("Urgent", "High")]
    fin = get_financial_summary()
    habits_matrix = get_weekly_matrix()
    habits = habits_matrix.get("habits", [])
    study = get_study_metrics()

    # Find streaks at risk (habits with current_streak >= 1 but not checked in today)
    streaks_at_risk = []
    for h in habits:
        is_done_today = h["history"][-1] if h.get("history") else False
        if not is_done_today and h.get("current_streak", 0) > 0:
            streaks_at_risk.append(f"{h['name']} ({h['current_streak']}d streak)")

    # Construct briefing highlights
    briefing_bullets = []
    
    # 1. Tasks highlight
    if urgent_tasks:
        top_t = urgent_tasks[0]
        briefing_bullets.append(f"📋 **Top Deliverable:** `{top_t['title']}` is due soon ({top_t['priority']} priority). You have {len(tasks)} pending commitment(s).")
    elif tasks:
        briefing_bullets.append(f"📋 **Task Pace:** {len(tasks)} pending task(s) active. You're free of high-urgency bottlenecks!")
    else:
        briefing_bullets.append("🎉 **Deliverables Clear:** Zero pending tasks! Your agenda is open for proactive focus.")

    # 2. Habit streak alert
    if streaks_at_risk:
        briefing_bullets.append(f"🔥 **Streak at Risk:** Don't break momentum on **{streaks_at_risk[0]}**! Check it in before midnight.")
    elif habits:
        briefing_bullets.append(f"🎯 **Habit Consistency:** All active habits are on track or ready for check-in today.")
    else:
        briefing_bullets.append("🌱 **Routine Building:** No habits tracked yet. Start your first daily routine in Habit & Streaks.")

    # 3. Financial & Focus pulse
    savings_text = f"{fin['savings_rate']}% savings rate" if fin["monthly_income"] > 0 else "tracking cash flow"
    briefing_bullets.append(f"💰 **Financial Pulse:** Rs. {fin['monthly_expense']:,.0f} spent this month ({savings_text}). Focus logged: **{study['today_minutes']} min** today.")

    return {
        "greeting": f"Good day, {user_name}!",
        "tagline": "Here is your Orbnest operational pulse for today:",
        "bullets": briefing_bullets,
        "has_at_risk": len(streaks_at_risk) > 0,
        "urgent_count": len(urgent_tasks),
    }


def parse_action_proposal(query: str) -> Optional[Dict[str, Any]]:
    """
    Inspects user intent and returns a confirmation proposal card
    BEFORE modifying any database records.
    """
    import re
    from datetime import date, timedelta
    from services.expense_service import suggest_category_from_description

    q_lower = query.lower().strip()
    today = date.today()

    # 1. Propose Expense
    m_exp = re.search(r"(?:i\s+)?(?:spent|paid|bought|add\s+expense|record\s+expense|expense\s+of)\s*(?:rs\.?|pkr|\$)?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:for|on|in)?\s*(.*)", q_lower)
    if m_exp:
        amt = float(m_exp.group(1))
        desc = (m_exp.group(2) or "Expense").strip()
        cat = suggest_category_from_description(desc, default_category="Food & Dining" if any(w in desc for w in ["lunch", "dinner", "coffee", "food", "tea", "burger"]) else "Other")
        return {
            "action": "create_expense",
            "title": f"💸 Log Expense: Rs. {amt:,.0f} on {desc.capitalize() or 'Expense'}",
            "summary": f"**Category:** `{cat}` · **Amount:** Rs. {amt:,.0f} · **Date:** Today",
            "data": {
                "type": "Expense",
                "category": cat,
                "amount": amt,
                "date": today.isoformat(),
                "description": desc.capitalize() or "Expense",
            },
        }

    # 2. Propose Study & Task Combo
    m_st = re.search(r"(?:study|focus\s+on|learn)\s+([a-zA-Z0-9\s]+?)\s+for\s+([0-9]+)\s*(hours?|hrs?|h|minutes?|mins?|m)", q_lower)
    if m_st:
        subject = m_st.group(1).strip().title()
        val = int(m_st.group(2))
        unit = m_st.group(3).lower()
        duration_minutes = (val * 60) if "h" in unit else val
        return {
            "action": "study_and_task",
            "title": f"🎯 Study {subject} ({duration_minutes} min) & Create Task",
            "summary": f"Creates a High-Priority Task **'Study {subject}'** and initializes a {duration_minutes}-minute focus target with your companion.",
            "data": {
                "subject": subject,
                "duration_minutes": duration_minutes,
                "due_date": today.isoformat(),
            },
        }

    # 3. Propose Task Creation
    m_task = re.search(r"(?:create\s+task|add\s+task|new\s+task|remind\s+me\s+to|schedule\s+task)\s+(.+)", q_lower)
    if m_task:
        raw_title = m_task.group(1).strip()
        prio = "High" if any(w in raw_title for w in ["urgent", "high", "important"]) else "Medium"
        due_d = (today + timedelta(days=1)).isoformat() if "tomorrow" in raw_title else today.isoformat()
        clean = re.sub(r"\b(tomorrow|urgent|high|priority|today)\b", "", raw_title, flags=re.IGNORECASE).strip().capitalize()
        return {
            "action": "create_task",
            "title": f"📋 Create Task: {clean}",
            "summary": f"**Priority:** `{prio}` · **Due Date:** {due_d}",
            "data": {
                "title": clean,
                "priority": prio,
                "due_date": due_d,
            },
        }

    # 4. Propose Habit Check-in
    m_hab = re.search(r"(?:check\s*in|complete|tick|mark)\s+habit\s+(.+)", q_lower)
    if m_hab:
        h_name = m_hab.group(1).strip()
        return {
            "action": "checkin_habit",
            "title": f"🎯 Check In Habit: {h_name.capitalize()}",
            "summary": f"Records your daily check-in for **{h_name.capitalize()}** and advances your streak!",
            "data": {
                "name": h_name,
            },
        }

    return None


def execute_action_proposal(proposal: Dict[str, Any]) -> str:
    """Executes a verified confirmation proposal."""
    act = proposal["action"]
    data = proposal["data"]

    if act == "create_expense":
        from services.expense_service import add_transaction
        add_transaction(
            trans_type=data["type"],
            category=data["category"],
            amount=data["amount"],
            date_str=data["date"],
            description=data["description"],
        )
        return f"✅ **Confirmed & Logged!** Recorded Rs. {data['amount']:,.0f} under `{data['category']}`."

    elif act == "study_and_task":
        from services.task_service import create_task
        from services.study_service import set_study_target, get_saved_partner_name
        create_task(
            title=f"Study {data['subject']}",
            priority="High",
            due_date=data["due_date"],
            description=f"Target: {data['duration_minutes']} min focus session",
        )
        set_study_target(subject=data["subject"], target_date=data["due_date"], estimated_minutes=data["duration_minutes"])
        partner = get_saved_partner_name()
        return f"✅ **Confirmed!** Scheduled `{data['subject']}` for {data['duration_minutes']} minutes with {partner} and created your task!"

    elif act == "create_task":
        from services.task_service import create_task
        t_id = create_task(title=data["title"], priority=data["priority"], due_date=data["due_date"])
        return f"✅ **Confirmed!** Task **'{data['title']}'** added to your task board (ID: #{t_id})."

    elif act == "checkin_habit":
        from services.habit_service import get_all_habits, toggle_habit_checkin
        habits = get_all_habits()
        for h in habits:
            if data["name"].lower() in h["name"].lower():
                toggle_habit_checkin(h["id"])
                return f"✅ **Confirmed!** Checked in **'{h['name']}'** for today. Keep up the streak! 🎯"
        return f"⚠️ Action completed, but could not find an active habit matching '{data['name']}'."

    return "Action executed successfully."


# ---------------------------------------------------------------------------
# Strategic Goal Memory
# ---------------------------------------------------------------------------

def add_user_goal(title: str, target_date: Optional[str] = None, category: str = "General") -> int:
    """Stores a long-term user goal in Nova's memory."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO user_goals (title, target_date, category, status, created_at)
            VALUES (?, ?, ?, 'Active', ?)
            """,
            (title.strip(), target_date, category.strip(), datetime.now().isoformat()),
        )
        return c.lastrowid


def get_user_goals(status: str = "Active") -> List[Dict[str, Any]]:
    """Retrieves long-term user goals from Nova's memory."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            "SELECT id, title, target_date, category, status, created_at FROM user_goals WHERE status = ? ORDER BY id DESC",
            (status,),
        )
        return [dict(r) for r in c.fetchall()]


def complete_user_goal(goal_id: int) -> bool:
    """Marks a user goal as completed."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute("UPDATE user_goals SET status = 'Completed' WHERE id = ?", (goal_id,))
        return c.rowcount > 0

