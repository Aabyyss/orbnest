"""
AI Assistant Conversational & Voice Command Interface
Integrates conversational chat, multilingual voice recognition & synthesis,
direct task/expense/habit action execution, and suggestion chips.
"""

from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from ui.components import render_header
from services.ai_service import (
    send_chat_message,
    get_chat_history,
    clear_chat_history,
    parse_action_proposal,
    execute_action_proposal,
    add_user_goal,
    get_user_goals,
    complete_user_goal,
)
from services.voice_service import (
    SUPPORTED_VOICE_LANGUAGES,
    transcribe_audio,
    synthesize_speech,
    detect_language,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_assistant_view() -> None:
    """Renders the conversational AI assistant & voice command center."""
    # 1. Compact Voice & Multilingual Info Studio Card (Without bulky separate audio input)
    with st.container():
        st.markdown(
            """
            <div class="cmd-card" style="padding: 16px 22px; margin-bottom: 14px; border-left: 4px solid #a482ff;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <div style="font-size: 1.05rem; font-weight: 850; color: #1c1712;">
                        🎙️ AI Nova · Multilingual Voice &amp; Action Studio
                    </div>
                    <div>
                        <span class="badge badge-low" style="background: #f3eeff; color: #7c63c9; border: 1.5px solid #ded3f8; font-weight: 800;">
                            Urdu • سرائیکی • 한국어 • English
                        </span>
                    </div>
                </div>
                <div style="font-size: 0.86rem; color: #645548; font-weight: 500;">
                    Click a preset chip below, type in the text box, or tap the <b>🎙️ microphone button right next to Enter</b> to dictate your command!
                    <br><code style="color: #6d54a8; background: #f6f1ff; border: 1px solid #ded3f8;">"Add task review contract tomorrow"</code> &bull; <code style="color: #6d54a8; background: #f6f1ff; border: 1px solid #ded3f8;">"Add expense 25 for lunch"</code> &bull; <code style="color: #6d54a8; background: #f6f1ff; border: 1px solid #ded3f8;">"Complete task review contract"</code> &bull; <code style="color: #6d54a8; background: #f6f1ff; border: 1px solid #ded3f8;">"Check in habit meditation"</code>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Voice Settings row (Compact)
        set_col1, set_col2 = st.columns([0.65, 0.35])
        with set_col1:
            enable_voice_speech = st.checkbox(
                "🔊 Read assistant answers aloud (Text-to-Speech)",
                value=True,
                help="When enabled, Nova will speak its responses in the matched language.",
                key="chk_assistant_tts",
            )
        with set_col2:
            show_whisper = st.toggle("🎙️ Offline Whisper Recorder", value=False, key="toggle_whisper_strip", help="Show an extra audio file recorder above the typing box.")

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

    # Top Control Bar (Clear conversation & Goal Memory)
    ctrl_c1, ctrl_c2 = st.columns([0.75, 0.25])
    with ctrl_c2:
        if st.button("🧹 Clear Chat History", use_container_width=True, key="btn_clear_chat"):
            clear_chat_history()
            st.rerun()

    # Nova Strategic Goal Memory Expander
    with st.expander("🪐 Nova's Long-Term Goal Memory & Proactive Directives", expanded=False):
        st.markdown(
            """
            <div style="font-size: 0.88rem; color: #5c4b69; margin-bottom: 8px;">
                Nova remembers your strategic goals across all modules and proactively steers your focus towards them during conversations and daily briefings.
            </div>
            """,
            unsafe_allow_html=True,
        )
        active_goals = get_user_goals("Active")
        if active_goals:
            for g in active_goals:
                gc1, gc2 = st.columns([0.82, 0.18])
                with gc1:
                    target_info = f" · Target: {g['target_date']}" if g.get("target_date") else ""
                    st.markdown(f"🎯 **{g['title']}** <span style='color: #8b5cf6; font-size: 0.82rem;'>[{g['category']}{target_info}]</span>", unsafe_allow_html=True)
                with gc2:
                    if st.button("Mark Achieved", key=f"btn_goal_done_{g['id']}", use_container_width=True):
                        complete_user_goal(g["id"])
                        st.toast("Goal completed! Nova celebrates with you! 🎉", icon="🌟")
                        st.rerun()
        else:
            st.caption("No long-term goals registered yet. Add one below for Nova to track!")

        st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
        with st.form("form_add_user_goal", clear_on_submit=True):
            gf1, gf2, gf3 = st.columns([0.5, 0.3, 0.2])
            with gf1:
                new_goal_title = st.text_input("New Strategic Goal", placeholder="e.g. Master Organic Chemistry or Save Rs. 50,000")
            with gf2:
                new_goal_cat = st.selectbox("Category", ["Study & Academics", "Career & Projects", "Finances", "Health & Wellness", "General"])
            with gf3:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                submit_goal = st.form_submit_button("🌱 Save to Nova", use_container_width=True)
                if submit_goal and new_goal_title.strip():
                    add_user_goal(new_goal_title.strip(), category=new_goal_cat)
                    st.toast("Goal remembered by Nova!", icon="🧠")
                    st.rerun()

    st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px solid #eae3d7;'>", unsafe_allow_html=True)

    # Cute Cartoon Companion on the AI Text Space
    st.markdown(
        """
        <div class="ai-cartoon-banner">
            <div class="ai-cartoon-character">
                <svg viewBox="0 0 160 160" width="105" height="105" class="nova-cartoon-svg">
                    <defs>
                        <radialGradient id="novaHeadGlow" cx="50%" cy="40%" r="60%">
                            <stop offset="0%" stop-color="#ffffff"/>
                            <stop offset="65%" stop-color="#f5e8ff"/>
                            <stop offset="100%" stop-color="#c4b5fd"/>
                        </radialGradient>
                    </defs>
                    <!-- Floating Little Antenna -->
                    <path d="M 80 34 L 80 18" stroke="#f472b6" stroke-width="3.5" stroke-linecap="round"/>
                    <circle cx="80" cy="14" r="6.5" fill="#fde047" stroke="#ffffff" stroke-width="2"/>
                    <!-- Cute Cosmic Ears -->
                    <ellipse cx="44" cy="48" rx="14" ry="28" fill="#fdf2f8" stroke="#fbcfe8" stroke-width="3" transform="rotate(-24 44 48)"/>
                    <ellipse cx="44" cy="48" rx="7" ry="18" fill="#f472b6" opacity="0.65" transform="rotate(-24 44 48)"/>
                    <ellipse cx="116" cy="48" rx="14" ry="28" fill="#fdf2f8" stroke="#fbcfe8" stroke-width="3" transform="rotate(24 116 48)"/>
                    <ellipse cx="116" cy="48" rx="7" ry="18" fill="#f472b6" opacity="0.65" transform="rotate(24 116 48)"/>
                    <!-- Body -->
                    <ellipse cx="80" cy="120" rx="36" ry="28" fill="url(#novaHeadGlow)" stroke="#e9d5ff" stroke-width="2.5"/>
                    <ellipse cx="80" cy="124" rx="20" ry="14" fill="#ffffff"/>
                    <!-- Head -->
                    <circle cx="80" cy="80" r="38" fill="url(#novaHeadGlow)" stroke="#e9d5ff" stroke-width="3"/>
                    <!-- Cute Blushing Cheeks -->
                    <circle cx="58" cy="92" r="7" fill="#f472b6" opacity="0.55"/>
                    <circle cx="102" cy="92" r="7" fill="#f472b6" opacity="0.55"/>
                    <!-- Sparkling Kawaii Eyes -->
                    <ellipse cx="64" cy="78" rx="5" ry="7" fill="#2d2418"/>
                    <circle cx="62" cy="75" r="2.2" fill="#ffffff"/>
                    <circle cx="66" cy="81" r="1.2" fill="#ffffff"/>
                    <ellipse cx="96" cy="78" rx="5" ry="7" fill="#2d2418"/>
                    <circle cx="94" cy="75" r="2.2" fill="#ffffff"/>
                    <circle cx="98" cy="81" r="1.2" fill="#ffffff"/>
                    <!-- Smiling Mouth -->
                    <path d="M 74 88 Q 80 94 86 88" stroke="#2d2418" stroke-width="2.2" fill="none" stroke-linecap="round"/>
                    <!-- Cute Waving Paws -->
                    <ellipse cx="40" cy="110" rx="9" ry="7" fill="#ffffff" stroke="#e9d5ff" stroke-width="2" transform="rotate(-20 40 110)"/>
                    <ellipse cx="120" cy="102" rx="9" ry="7" fill="#ffffff" stroke="#e9d5ff" stroke-width="2" transform="rotate(35 120 102)"/>
                </svg>
            </div>
            <div class="ai-cartoon-bubble">
                <div style="font-size: 0.76rem; font-weight: 850; text-transform: uppercase; letter-spacing: 0.08em; color: #8063b5; margin-bottom: 3px;">
                    🪐 Nova · Your Orbnest AI Companion
                </div>
                <div style="font-size: 0.94rem; color: #1c1712; font-weight: 750; line-height: 1.45;">
                    "Hi, Commander! I can manage all your tasks, habits, and finances. What shall we do right now?"
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Optional inline Whisper recorder right above the chat input
    if show_whisper:
        with st.container():
            st.markdown(
                """
                <div style="background: rgba(255, 255, 255, 0.95); border: 1.5px solid #c4b5fd; border-radius: 18px; padding: 12px 18px; margin-bottom: 8px; box-shadow: 0 8px 24px -10px rgba(120, 80, 190, 0.25);">
                    <div style="font-weight: 800; font-size: 0.90rem; color: #5b3e9e; margin-bottom: 6px;">
                        🎙️ Speak your prompt (Neural Whisper Transcription):
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            whisper_audio = st.audio_input("Record your voice command...", key="inline_whisper_mic")
            if whisper_audio is not None:
                a_bytes = whisper_audio.read()
                if a_bytes and len(a_bytes) > 200:
                    with st.spinner("🎧 Transcribing with Whisper..."):
                        t_res = transcribe_audio(a_bytes, target_lang="auto")
                        if t_res["success"]:
                            st.session_state["pending_prompt"] = t_res["text"]
                            st.toast(f"Transcribed: {t_res['text']}", icon="🎙️")
                            st.rerun()

    # 4. Chat Typing Box with Integrated Microphone Button right next to Enter
    chat_text_input = st.chat_input("Ask Nova or give commands in English, Urdu, Saraiki, Korean... (🎙️ Mic is near Enter)")
    effective_prompt = st.session_state.pop("pending_prompt", None) or chat_text_input

    # Inject the interactive Microphone button directly into the chat input bar right beside the Enter/Send button
    components.html(
        """
        <script>
        (function() {
            function injectMicButton() {
                try {
                    const parentDoc = window.parent.document;
                    const chatBox = parentDoc.querySelector('div[data-testid="stChatInput"]');
                    if (!chatBox) return;

                    const sendBtn = chatBox.querySelector('button[data-testid="stChatInputSubmitButton"]') ||
                                    chatBox.querySelector('button[aria-label="Send message"]') ||
                                    chatBox.querySelector('button');
                    if (!sendBtn) return;

                    if (parentDoc.getElementById('nova-chat-mic-button')) return;

                    const mic = parentDoc.createElement('button');
                    mic.id = 'nova-chat-mic-button';
                    mic.type = 'button';
                    mic.title = 'Speak using Microphone (Web Speech)';
                    mic.innerHTML = '🎙️';
                    mic.style.cssText = `
                        background: linear-gradient(135deg, rgba(201, 184, 255, 0.35), rgba(239, 158, 200, 0.35));
                        border: 1.5px solid rgba(164, 130, 255, 0.45);
                        border-radius: 999px;
                        cursor: pointer;
                        font-size: 1.18rem;
                        padding: 7px 11px;
                        margin-right: 6px;
                        display: inline-flex;
                        align-items: center;
                        justify-content: center;
                        transition: all 0.2s cubic-bezier(0.2, 0, 0, 1);
                        outline: none;
                        z-index: 10;
                    `;

                    mic.onmouseover = () => {
                        mic.style.transform = 'scale(1.12)';
                        mic.style.borderColor = '#a482ff';
                    };
                    mic.onmouseout = () => {
                        if (!isRecording) {
                            mic.style.transform = 'scale(1)';
                            mic.style.borderColor = 'rgba(164, 130, 255, 0.45)';
                        }
                    };

                    let isRecording = false;
                    let recognition = null;
                    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition ||
                                              window.parent.SpeechRecognition || window.parent.webkitSpeechRecognition;

                    if (SpeechRecognition) {
                        recognition = new SpeechRecognition();
                        recognition.continuous = false;
                        recognition.interimResults = true;
                        recognition.lang = 'en-US';

                        recognition.onstart = () => {
                            isRecording = true;
                            mic.innerHTML = '🔴';
                            mic.style.background = 'rgba(239, 68, 68, 0.25)';
                            mic.style.borderColor = '#ef4444';
                            mic.style.boxShadow = '0 0 14px rgba(239, 68, 68, 0.55)';
                            mic.title = 'Listening to your voice... Speak now!';
                        };

                        recognition.onresult = (e) => {
                            let text = '';
                            for (let i = e.resultIndex; i < e.results.length; i++) {
                                text += e.results[i][0].transcript;
                            }
                            const textarea = chatBox.querySelector('textarea');
                            if (textarea && text) {
                                const nativeSetter = Object.getOwnPropertyDescriptor(window.parent.HTMLTextAreaElement.prototype, 'value') ||
                                                     Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value');
                                if (nativeSetter && nativeSetter.set) {
                                    nativeSetter.set.call(textarea, text);
                                } else {
                                    textarea.value = text;
                                }
                                textarea.dispatchEvent(new Event('input', { bubbles: true }));
                            }
                        };

                        recognition.onend = () => {
                            isRecording = false;
                            mic.innerHTML = '🎙️';
                            mic.style.background = 'linear-gradient(135deg, rgba(201, 184, 255, 0.35), rgba(239, 158, 200, 0.35))';
                            mic.style.borderColor = 'rgba(164, 130, 255, 0.45)';
                            mic.style.boxShadow = 'none';
                            mic.title = 'Speak using Microphone (Web Speech)';
                        };

                        recognition.onerror = (err) => {
                            console.warn("Speech error:", err);
                            isRecording = false;
                            mic.innerHTML = '🎙️';
                            mic.style.background = 'linear-gradient(135deg, rgba(201, 184, 255, 0.35), rgba(239, 158, 200, 0.35))';
                            mic.style.borderColor = 'rgba(164, 130, 255, 0.45)';
                            mic.style.boxShadow = 'none';
                        };
                    }

                    mic.onclick = (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        if (!recognition) {
                            alert("Web Speech microphone is supported in Google Chrome, Microsoft Edge, and Safari. Please use a supported browser or enable browser microphone permissions.");
                            return;
                        }
                        if (isRecording) {
                            recognition.stop();
                        } else {
                            try {
                                recognition.start();
                            } catch(err) {
                                console.warn("Recognition start error:", err);
                            }
                        }
                    };

                    sendBtn.parentNode.insertBefore(mic, sendBtn);
                } catch(e) {
                    console.warn("injectMicButton error:", e);
                }
            }

            injectMicButton();
            setInterval(injectMicButton, 500);
        })();
        </script>
        """,
        height=0,
        width=0,
    )

    # 4. Check for Action Proposals & Render Interactive Confirmation Card
    if effective_prompt:
        proposal = parse_action_proposal(effective_prompt)
        if proposal:
            st.session_state["pending_action_proposal"] = proposal
            st.session_state["pending_action_prompt"] = effective_prompt
            st.rerun()
        else:
            send_chat_message(
                effective_prompt,
                session_id="default",
                generate_speech=enable_voice_speech,
            )

    # Render Active Confirmation Card if pending
    pending_prop = st.session_state.get("pending_action_proposal")
    if pending_prop:
        st.markdown(
            f"""
            <div class="cmd-card" style="border: 2px solid #a482ff; background: linear-gradient(135deg, rgba(248, 243, 255, 0.95), rgba(254, 240, 248, 0.95)); border-radius: 16px; padding: 18px 22px; margin: 12px 0; box-shadow: 0 10px 30px -10px rgba(120, 80, 200, 0.35);">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                    <div style="font-size: 1.12rem; font-weight: 850; color: #432b7b;">
                        🛡️ Nova Confirmation Request
                    </div>
                    <span class="badge" style="background: #e9d5ff; color: #6b21a8; font-weight: 800; font-size: 0.78rem; padding: 4px 10px; border-radius: 999px;">
                        Awaiting Confirmation
                    </span>
                </div>
                <div style="font-size: 1.04rem; font-weight: 800; color: #1c1712; margin-bottom: 6px;">
                    {pending_prop.get('title', 'Action Proposed')}
                </div>
                <div style="font-size: 0.92rem; color: #584b40; margin-bottom: 12px; line-height: 1.5;">
                    {pending_prop.get('summary', '')}
                </div>
                <div style="font-size: 0.82rem; color: #7e6f8a; font-style: italic;">
                    Nova will not modify your database until you confirm below.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_btn1, c_btn2, c_btn_sp = st.columns([0.28, 0.22, 0.5])
        with c_btn1:
            if st.button("✅ Confirm & Execute", type="primary", use_container_width=True, key="btn_confirm_prop_exec"):
                exec_msg = execute_action_proposal(pending_prop)
                user_p = st.session_state.get("pending_action_prompt", "Proposed action")
                
                # Check for proactive habit nudge
                from services.habit_service import get_habit_metrics
                hm = get_habit_metrics()
                nudge = ""
                if hm["total_active"] > 0 and hm["completed_today"] == 0:
                    nudge = "\n\n💡 *Proactive Nudge: You haven't checked in your daily habits yet today!*"
                
                # Persist exchange to chat_messages
                from database.connection import db_session
                from datetime import datetime
                with db_session() as conn:
                    cursor = conn.cursor()
                    now_iso = datetime.now().isoformat()
                    cursor.execute("INSERT INTO chat_messages (session_id, role, content, context_sources, created_at) VALUES (?, 'user', ?, '', ?)", ("default", user_p, now_iso))
                    cursor.execute("INSERT INTO chat_messages (session_id, role, content, context_sources, created_at) VALUES (?, 'assistant', ?, 'action_confirmed', ?)", ("default", exec_msg + nudge, now_iso))
                
                st.session_state["pending_action_proposal"] = None
                st.session_state["pending_action_prompt"] = None
                st.toast("Action successfully applied!", icon="✅")
                st.rerun()

        with c_btn2:
            if st.button("❌ Cancel", use_container_width=True, key="btn_cancel_prop_exec"):
                st.session_state["pending_action_proposal"] = None
                st.session_state["pending_action_prompt"] = None
                st.toast("Action cancelled.", icon="ℹ️")
                st.rerun()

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
