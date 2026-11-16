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

    # 4. Semantic Document Knowledge Retrieval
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

    # 2. ACTION: Add Expense
    m_exp_en = re.search(r"(?:add\s+expense|spent?|record\s+expense)\s+\$?([0-9]+(?:\.[0-9]+)?)(?:\s+(?:for|on)\s+(.+))?", q_lower)
    if m_exp_en:
        amount = float(m_exp_en.group(1))
        desc = (m_exp_en.group(2) or "Miscellaneous Expense").strip()
        cat = suggest_category_from_description(desc, default_category="Food & Dining" if "lunch" in desc or "dinner" in desc or "coffee" in desc else "Other")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Voice/Chat logged: {desc}")
        if lang == "ur":
            return f"💸 **خرچہ درج ہو گیا!** ${amount:,.2f} کی رقم **{cat}** کے کھاتے میں درج کر دی گئی ہے۔"
        elif lang == "skr":
            return f"💸 **خرچہ لکھ گھدا ہے!** ${amount:,.2f} دا خرچہ **{cat}** وچ شامل تھی ڳیا ہے۔"
        elif lang == "ko":
            return f"💸 **지출 기록 완료!** **{cat}** 항목으로 ${amount:,.2f} 지출이 등록되었습니다."
        else:
            return f"💸 **Expense Recorded!**\n- **Amount**: ${amount:,.2f}\n- **Category**: `{cat}`\n- **Notes**: {desc}"

    m_exp_ur = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(?:روپے|ڈالر|\$)?\s*(?:کا|دا)?\s*خرچ[اہ]\s*(?:لکھو|درج کرو|پاؤ)?\s*(.*)", query)
    if m_exp_ur:
        amount = float(m_exp_ur.group(1))
        desc = (m_exp_ur.group(2) or "عام خرچہ").strip()
        cat = suggest_category_from_description(desc, default_category="Food & Dining" if any(w in desc for w in ["کھانا", "روٹی", "چائے", "کھاݨا"]) else "Other")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Voice/Chat: {desc}")
        if lang == "skr":
            return f"💸 **خرچہ لکھ گھدا ہے!** ${amount:,.2f} دا خرچہ **{cat}** وچ درج تھی ڳیا ہے۔"
        else:
            return f"💸 **خرچہ درج ہو گیا!** ${amount:,.2f} کی رقم **{cat}** کے کھاتے میں کامیابی سے درج کر دی گئی ہے۔"

    m_exp_ko = re.search(r"(.+?)\s*([0-9]+(?:\.[0-9]+)?)\s*(?:달러|\$|원)?\s*지출", query)
    if m_exp_ko:
        desc = m_exp_ko.group(1).strip()
        amount = float(m_exp_ko.group(2))
        cat = suggest_category_from_description(desc, default_category="Food & Dining")
        add_transaction(trans_type="Expense", category=cat, amount=amount, date_str=today.strftime("%Y-%m-%d"), description=f"Voice/Chat: {desc}")
        return f"💸 **지출 기록 완료!** **{cat}** 항목 ({desc})에 ${amount:,.2f} 지출이 등록되었습니다."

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

        elif any(k in q for k in ["summary", "brief", "today", "overview", "hello", "hi", "status"]):
            from services.notification_service import generate_daily_briefing
            return f"👋 **Hello! Here is your current Command Center Briefing:**\n\n{generate_daily_briefing()}"

        else:
            chunks = search_document_chunks(query, top_k=2)
            if chunks:
                text = "\n\n".join([f"**From `{c['filename']}`:**\n> {c['chunk_text']}" for c in chunks])
                return f"📄 **Relevant Document Information Found:**\n\n{text}"

            return (
                "🤖 **Assistant Ready:** I can assist you with:\n"
                "- **Voice & Text Commands**: 'Add task finalize budget tomorrow', 'Add expense 35 for lunch'\n"
                "- **Multilingual**: Fluent in English, Urdu (اردو), Saraiki (سرائیکی), and Korean (한국어)\n"
                "- **Real-time Status**: 'What tasks are overdue?', 'How much did I spend this month?'\n"
                "- **Documents**: Semantic Q&A over your uploaded PDF and TXT files\n\n"
                "*Note: Running with offline intelligent command parsing. Switch provider to Groq (Free), OpenRouter (Free), or Ollama for full free-form conversational LLM reasoning.*"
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
