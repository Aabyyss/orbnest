"""
AI Assistant Conversational Interface
Direct multi-turn chat interface with live data context injection,
suggestion chips, and persistent conversational memory.
"""

from pathlib import Path
import streamlit as st
from ui.components import render_header
from services.ai_service import send_chat_message, get_chat_history, clear_chat_history

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_assistant_view() -> None:
    """Renders the conversational AI assistant chat interface."""
    render_header(
        title="🤖 AI Executive Chief of Staff",
        subtitle="Conversational assistant with direct visibility into your tasks, finances, habits, and documents",
        badge="Executive AI",
    )

    # 1. Top Quick Action Suggestion Chips
    st.markdown("**💡 Quick Action Prompts:**")
    q_cols = st.columns(4)
    quick_prompt = None

    with q_cols[0]:
        if st.button("⚠️ Check Overdue Tasks", use_container_width=True):
            quick_prompt = "What tasks are overdue, and what should I prioritize first?"
    with q_cols[1]:
        if st.button("💰 Monthly Financial Health", use_container_width=True):
            quick_prompt = "Give me a summary of my income, expenses, and savings rate this month."
    with q_cols[2]:
        if st.button("🎯 Today's Habit Progress", use_container_width=True):
            quick_prompt = "Which habits are still pending for today, and what are my current streaks?"
    with q_cols[3]:
        if st.button("📰 Daily Executive Briefing", use_container_width=True):
            quick_prompt = "Provide a comprehensive productivity briefing and recommendations for today."

    # Clear chat option in top right
    top_ctrl1, top_ctrl2 = st.columns([0.8, 0.2])
    with top_ctrl2:
        if st.button("🧹 Clear Conversation", use_container_width=True):
            clear_chat_history()
            st.rerun()

    st.markdown("<hr style='margin: 10px 0; border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)

    # 2. Render Existing Conversation History
    history = get_chat_history(session_id="default", limit=50)

    # If history is empty, show welcome greeting with card art
    if not history:
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(
                """
                👋 **Greetings, Commander! I am your AI Executive Chief of Staff.**
                
                I have live access to your command center database, including:
                - 📋 **Tasks & Deadlines** (priority levels, countdowns, overdue items)
                - 💰 **Finances & Budget** (income, spending categories, savings rate)
                - 🎯 **Habits & Discipline** (today's check-ins, active streaks)
                - 📄 **Uploaded Documents** (semantic Q&A, key takeaway summaries)
                
                Click any suggestion chip above or ask me anything below!
                """
            )

    for msg in history:
        role = msg["role"]
        if role == "assistant":
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(msg["content"])
        elif role == "user":
            with st.chat_message("user", avatar="👤"):
                st.markdown(msg["content"])

    # 3. Handle User Input (via chat input or quick prompt button)
    user_input = st.chat_input("Ask a question about your tasks, spending, habits, or documents...")
    effective_prompt = quick_prompt or user_input

    if effective_prompt:
        with st.chat_message("user", avatar="👤"):
            st.markdown(effective_prompt)

        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Analyzing live command center state..."):
                response = send_chat_message(effective_prompt, session_id="default")
                st.markdown(response)

        st.rerun()
