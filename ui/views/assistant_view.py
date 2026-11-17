"""
AI Assistant Conversational & Voice Command Interface
Integrates conversational chat, multilingual voice recognition & synthesis,
direct task/expense/habit action execution, and suggestion chips.
"""

from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from ui.components import render_header
from services.ai_service import send_chat_message, get_chat_history, clear_chat_history
from services.voice_service import (
    SUPPORTED_VOICE_LANGUAGES,
    transcribe_audio,
    synthesize_speech,
    detect_language,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_assistant_view() -> None:
    """Renders the conversational AI assistant & voice command center."""
    render_header(
        title="🤖 AI Executive Chief of Staff & Voice Console",
        subtitle="Conversational assistant with direct visibility into tasks, finances, habits, and multilingual voice commands",
        badge="Executive AI",
    )

    # 1. Voice & Multilingual Command Console Card
    with st.container():
        st.markdown(
            """
            <div class="cmd-card" style="padding: 18px 22px; margin-bottom: 16px; border-left: 4px solid #e67a1e;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <div style="font-size: 1.05rem; font-weight: 800; color: #1c1712;">
                        🎙️ Multilingual Voice & Action Studio
                    </div>
                    <div>
                        <span class="badge badge-low" style="background: #fdf2e9; color: #e67a1e; border: 1px solid #fed7aa;">Urdu • سرائیکی • 한국어 • English</span>
                    </div>
                </div>
                <div style="font-size: 0.88rem; color: #726556; margin-bottom: 12px; font-weight: 500;">
                    Click a preset chip below, record with the microphone, or type natural commands like:
                    <br><code style="color: #e67a1e; background: #fff8f0; border: 1px solid #fed7aa;">"Add task review contract tomorrow"</code> &bull; <code style="color: #e67a1e; background: #fff8f0; border: 1px solid #fed7aa;">"Add expense 25 for lunch"</code> &bull; <code style="color: #e67a1e; background: #fff8f0; border: 1px solid #fed7aa;">"میرے کون سے کام رہ گئے ہیں"</code> &bull; <code style="color: #e67a1e; background: #fff8f0; border: 1px solid #fed7aa;">"میݙا خرچہ کتنا ہے"</code>.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        v_col1, v_col2 = st.columns([1, 1])

        # Left Column: Voice Recording
        with v_col1:
            st.markdown("**🎙️ Speak via Microphone:**")
            recorded_audio = st.audio_input("Record voice command...", key="assistant_voice_mic")
            if recorded_audio is not None:
                audio_bytes = recorded_audio.read()
                if audio_bytes and len(audio_bytes) > 200:
                    with st.spinner("🎧 Transcribing voice command with Whisper..."):
                        t_res = transcribe_audio(audio_bytes, target_lang="auto")
                        if t_res["success"]:
                            st.session_state["pending_prompt"] = t_res["text"]
                            st.success(f"🗣️ Transcribed: **{t_res['text']}**")
                        else:
                            st.info(f"Note: {t_res['error']}. (You can also speak or type in any language below!)")

        # Right Column: Voice Audio Playback Toggle & Spoken Feedback
        with v_col2:
            st.markdown("**🔊 Voice Feedback Settings:**")
            enable_voice_speech = st.checkbox(
                "Read assistant answers aloud (Text-to-Speech)",
                value=True,
                help="When enabled, the assistant provides audio narration for its responses.",
                key="chk_assistant_tts",
            )
            st.caption("Supports neural voices in English, Urdu (اردو), Saraiki (سرائیکی), and Korean (한국어).")

    # 2. Multilingual Quick Action Chips
    st.markdown("**💡 Quick Action & Multilingual Chips:**")
    q_col1, q_col2, q_col3, q_col4 = st.columns(4)

    with q_col1:
        st.caption("🇺🇸 **English Actions**")
        if st.button("⚠️ Check Overdue Tasks", use_container_width=True, key="qp_overdue"):
            st.session_state["pending_prompt"] = "What tasks are overdue, and what should I prioritize first?"
        if st.button("➕ Add Task (Demo)", use_container_width=True, key="qp_add_task_en"):
            st.session_state["pending_prompt"] = "Create a task prepare executive presentation tomorrow"

    with q_col2:
        st.caption("🇵🇰 **Urdu (اردو)**")
        if st.button("میرے کون سے کام رہ گئے ہیں؟", use_container_width=True, key="qp_ur_tasks"):
            st.session_state["pending_prompt"] = "میرے کون سے کام رہ گئے ہیں اور کونسے ضروری ہیں؟"
        if st.button("اس مہینے کا خرچہ کتنا ہے؟", use_container_width=True, key="qp_ur_exp"):
            st.session_state["pending_prompt"] = "اس مہینے میرے کل اخراجات اور بچت کتنی ہے؟"

    with q_col3:
        st.caption("🌾 **Saraiki (سرائیکی)**")
        if st.button("میݙے کیڑھے کم باقی ہن؟", use_container_width=True, key="qp_skr_tasks"):
            st.session_state["pending_prompt"] = "میݙے کیڑھے کم باقی ہن تے کیڑھے ضروری ہن؟"
        if st.button("ایں مہینے میݙا خرچہ کتنا تھئے؟", use_container_width=True, key="qp_skr_exp"):
            st.session_state["pending_prompt"] = "ایں مہینے میݙا کتنا خرچہ تھئے تے کیڑھی بچت ہے؟"

    with q_col4:
        st.caption("🇰🇷 **Korean (한국어)**")
        if st.button("오늘 마감인 업무가 무엇인가요?", use_container_width=True, key="qp_ko_tasks"):
            st.session_state["pending_prompt"] = "오늘 마감인 업무와 지연된 작업을 알려주세요."
        if st.button("이번 달 지출 요약해 줘", use_container_width=True, key="qp_ko_exp"):
            st.session_state["pending_prompt"] = "이번 달 총 수입과 지출 내역을 요약해 주세요."

    # Top Control Bar (Clear conversation)
    ctrl_c1, ctrl_c2 = st.columns([0.8, 0.2])
    with ctrl_c2:
        if st.button("🧹 Clear Chat History", use_container_width=True, key="btn_clear_chat"):
            clear_chat_history()
            st.rerun()

    st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px solid #eae3d7;'>", unsafe_allow_html=True)

    # 3. Retrieve Pending Prompt or Text Chat Input
    chat_text_input = st.chat_input("Enter a command, question, or task in English, Urdu, Saraiki, or Korean...")
    effective_prompt = st.session_state.pop("pending_prompt", None) or chat_text_input

    # 4. Process new message if one was submitted
    if effective_prompt:
        # Immediately execute and persist
        send_chat_message(
            effective_prompt,
            session_id="default",
            generate_speech=enable_voice_speech,
        )

    # 5. Render Full Conversation History
    history = get_chat_history(session_id="default", limit=50)

    if not history:
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(
                """
                👋 **Greetings! I am your AI Executive Chief of Staff & Voice Assistant.**
                
                I am equipped with direct real-time database control:
                - 📋 **Execute Tasks**: Say *"Add task review quarterly roadmap tomorrow"* or *"نیا کام لکھو..."*
                - 💸 **Log Expenses**: Say *"Add expense 45 for groceries"* or *"35 روپے کا خرچہ لکھو کھانے کا"*
                - 🌐 **Multilingual**: Fluent in **English**, **Urdu (اردو)**, **Saraiki (سرائیکی)**, and **Korean (한국어)**
                - 🎯 **Check Habits & Streaks**: Ask about your routines and daily milestones
                - 📄 **Document Intelligence**: Search and extract insights from your uploaded files
                
                Click any quick button above or type your command below!
                """
            )

    for i, msg in enumerate(history):
        role = msg["role"]
        lang_source = msg.get("context_sources", "")
        is_rtl = "lang_ur" in lang_source or "lang_skr" in lang_source

        if role == "assistant":
            with st.chat_message("assistant", avatar="🤖"):
                if is_rtl:
                    st.markdown(f"<div style='direction: rtl; text-align: right; font-size: 1.08rem; line-height: 1.8;'>{msg['content']}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(msg["content"])
        elif role == "user":
            with st.chat_message("user", avatar="👤"):
                if is_rtl:
                    st.markdown(f"<div style='direction: rtl; text-align: right; font-size: 1.05rem;'>{msg['content']}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(msg["content"])

    # If an audio response was generated for the latest turn, provide voice playback
    if history and history[-1]["role"] == "assistant" and enable_voice_speech:
        last_resp_text = history[-1]["content"]
        last_lang = detect_language(last_resp_text)
        clean_speech_text = last_resp_text.replace("'", "\\'").replace('"', '\\"').replace("\n", " ").replace("*", "").replace("#", "")
        web_speech_lang = {"ur": "ur-PK", "skr": "ur-PK", "ko": "ko-KR", "en": "en-US"}.get(last_lang, "en-US")
        
        components.html(
            f"""
            <script>
            if ('speechSynthesis' in window) {{
                window.speechSynthesis.cancel();
                const utterance = new SpeechSynthesisUtterance("{clean_speech_text[:350]}");
                utterance.lang = "{web_speech_lang}";
                utterance.rate = 1.0;
                window.speechSynthesis.speak(utterance);
            }}
            </script>
            """,
            height=0,
            width=0,
        )
