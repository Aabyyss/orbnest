"""
Multilingual Voice Agent View
Interactive voice console supporting speech recording, transcription,
intent processing, and voice synthesis in Urdu, Saraiki, English, and Korean.
"""

from pathlib import Path
import streamlit as st
from ui.components import render_header, render_metric_card
from services.voice_service import (
    SUPPORTED_VOICE_LANGUAGES,
    detect_language,
    transcribe_audio,
    generate_voice_agent_reply,
    synthesize_speech,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def render_voice_view() -> None:
    """Renders the multilingual voice agent interface."""
    render_header(
        title="🎙️ Multilingual Voice Studio",
        subtitle="Speak and listen in Urdu (اردو), Saraiki (سرائیکی), English, and Korean (한국어)",
        badge="Neural Speech Engine",
    )

    # 1. Top Language Metrics & Capabilities
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_metric_card("Urdu (اردو)", "Active", subtext="Nastaliq & Roman Urdu", color="emerald")
    with m2:
        render_metric_card("Saraiki (سرائیکی)", "Active", subtext="Regional Lexicon & Audio", color="amber")
    with m3:
        render_metric_card("Korean (한국어)", "Active", subtext="Hangul & 존댓말", color="sky")
    with m4:
        render_metric_card("English", "Active", subtext="Executive English", color="violet")

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # 2. Language Mode Selector
    lang_keys = list(SUPPORTED_VOICE_LANGUAGES.keys())
    lang_labels = [
        f"{SUPPORTED_VOICE_LANGUAGES[k]['flag']} {SUPPORTED_VOICE_LANGUAGES[k]['name']} ({SUPPORTED_VOICE_LANGUAGES[k]['native']})"
        for k in lang_keys
    ]

    selected_lang_idx = st.selectbox(
        "Select Target Language Mode",
        options=range(len(lang_keys)),
        format_func=lambda idx: lang_labels[idx],
        index=0,
        help="Select a specific language or leave on Auto-Detect to let the AI automatically identify your speech.",
    )
    current_lang_code = lang_keys[selected_lang_idx]

    # 3. Quick Spoken Prompts Carousel
    st.markdown("### 💡 Quick Spoken Inquiry Chips")
    q_col1, q_col2, q_col3, q_col4 = st.columns(4)
    preset_query = None

    with q_col1:
        st.caption("🇵🇰 **Urdu (اردو)**")
        if st.button("میرے کون سے کام رہ گئے ہیں؟", use_container_width=True, key="vq_ur_tasks"):
            preset_query = "میرے کون سے کام رہ گئے ہیں اور کونسے ضروری ہیں؟"
        if st.button("اس مہینے کا خرچہ کتنا ہے؟", use_container_width=True, key="vq_ur_exp"):
            preset_query = "اس مہینے میرے کل اخراجات اور بچت کتنی ہے؟"

    with q_col2:
        st.caption("🌾 **Saraiki (سرائیکی)**")
        if st.button("میݙے کیڑھے کم باقی ہن؟", use_container_width=True, key="vq_skr_tasks"):
            preset_query = "میݙے کیڑھے کم باقی ہن تے کیڑھے ضروری ہن؟"
        if st.button("ایں مہینے میݙا خرچہ کتنا تھئے؟", use_container_width=True, key="vq_skr_exp"):
            preset_query = "ایں مہینے میݙا کتنا خرچہ تھئے تے کیڑھی بچت ہے؟"

    with q_col3:
        st.caption("🇰🇷 **Korean (한국어)**")
        if st.button("오늘 마감인 업무가 무엇인가요?", use_container_width=True, key="vq_ko_tasks"):
            preset_query = "오늘 마감인 업무와 지연된 작업을 알려주세요."
        if st.button("이번 달 지출 요약해 줘", use_container_width=True, key="vq_ko_exp"):
            preset_query = "이번 달 총 수입과 지출 내역을 요약해 주세요."

    with q_col4:
        st.caption("🇺🇸 **English**")
        if st.button("What are my overdue tasks?", use_container_width=True, key="vq_en_tasks"):
            preset_query = "What tasks are overdue and what should I prioritize?"
        if st.button("Monthly Financial Summary", use_container_width=True, key="vq_en_exp"):
            preset_query = "Give me a summary of my income, expenses, and savings."

    st.markdown("<hr style='margin: 14px 0; border-color: rgba(255,255,255,0.08);'>", unsafe_allow_html=True)

    # 4. Audio Input Section (Live Microphone or Direct Text Inquiry)
    st.markdown("### 🎙️ Voice Input Studio")
    audio_col, text_col = st.columns([1, 1])

    captured_audio_query = None

    with audio_col:
        st.markdown("**Speak into Microphone:**")
        recorded_audio = st.audio_input("Record voice query...", key="voice_recorder")
        if recorded_audio is not None:
            audio_bytes = recorded_audio.read()
            if audio_bytes and len(audio_bytes) > 200:
                with st.spinner("🎧 Transcribing audio with Whisper..."):
                    transcription_result = transcribe_audio(
                        audio_bytes,
                        target_lang=current_lang_code,
                    )
                    if transcription_result["success"]:
                        captured_audio_query = transcription_result["text"]
                        st.success(f"**Transcribed ({transcription_result['language'].upper()}):** {captured_audio_query}")
                    else:
                        st.warning(transcription_result["error"])

    with text_col:
        st.markdown("**Or Type Query to Synthesize:**")
        typed_query = st.text_input(
            "Query in Urdu, Saraiki, Korean, or English",
            placeholder="e.g. Kivein o, meda kam kar dyo / 이번 달 지출 / میرے کام بتاؤ",
            key="voice_text_input",
        )
        submit_text = st.button("🔊 Process & Speak", use_container_width=True)

    # Determine effective query
    effective_query = preset_query or (typed_query if submit_text else None) or captured_audio_query

    # 5. Process & Speak Interaction
    if effective_query:
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        st.markdown("### 🗣️ Spoken Voice Output")

        with st.spinner("Analyzing command center metrics & generating voice response..."):
            reply_data = generate_voice_agent_reply(effective_query, target_lang=current_lang_code)
            reply_text = reply_data["text"]
            resp_lang = reply_data["language"]
            engine_name = reply_data["engine"]

            audio_bytes, mime_type = synthesize_speech(reply_text, language_code=resp_lang)

            st.session_state["last_voice_query"] = effective_query
            st.session_state["last_voice_reply"] = reply_text
            st.session_state["last_voice_lang"] = resp_lang
            st.session_state["last_voice_engine"] = engine_name
            st.session_state["last_voice_audio"] = audio_bytes

    # Render last response if available
    if "last_voice_reply" in st.session_state and st.session_state["last_voice_reply"]:
        resp_lang = st.session_state["last_voice_lang"]
        resp_text = st.session_state["last_voice_reply"]
        resp_audio = st.session_state.get("last_voice_audio")
        engine_name = st.session_state.get("last_voice_engine", "Multi-lingual")
        last_q = st.session_state.get("last_voice_query", "")

        lang_meta = SUPPORTED_VOICE_LANGUAGES.get(resp_lang, SUPPORTED_VOICE_LANGUAGES["en"])
        lang_badge = f"<span class='badge badge-low'>{lang_meta['flag']} {lang_meta['name']}</span>"

        direction_style = "direction: rtl; text-align: right; font-size: 1.15rem; line-height: 1.8;" if resp_lang in ["ur", "skr"] else "font-size: 1.05rem;"
        # Inline the reply so an empty or multi-paragraph answer cannot leave a
        # whitespace-only line, which would end the HTML block and print raw markup.
        resp_html = "<br>".join(str(resp_text or "").replace("\r\n", "\n").split("\n")).strip()

        st.markdown(
            f"""
            <div class="cmd-card" style='border-left: 4px solid #38bdf8;'>
                <div style='margin-bottom: 8px;'>
                    <strong>Query:</strong> <em>"{last_q}"</em>
                    <span style='float: right;'>{lang_badge}</span>
                </div>
                <div style='background: rgba(0,0,0,0.3); border-radius: 10px; padding: 16px 20px; margin-top: 8px; {direction_style}'>{resp_html}</div>
                <div style='font-size: 0.78rem; color: #64748b; margin-top: 8px;'>
                    Engine: {engine_name} &bull; Language: {lang_meta['native']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if resp_audio:
            st.markdown("**🔊 Audio Player:**")
            st.audio(resp_audio, format="audio/mp3", autoplay=True)
