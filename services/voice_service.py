"""
Multilingual Voice Agent Service
Provides Speech-to-Text (STT) transcription, intelligent intent parsing,
and Text-to-Speech (TTS) audio synthesis across Urdu, Saraiki, English, and Korean.
"""

import io
import os
import re
from datetime import datetime, date
from typing import Dict, Any, Optional, Tuple
from openai import OpenAI
from config.settings import OPENAI_API_KEY, OPENAI_MODEL
from services.task_service import get_all_tasks, get_overdue_tasks, get_task_metrics
from services.expense_service import get_financial_summary, get_spending_by_category
from services.habit_service import get_habit_metrics, get_habits, get_habit_streak
from database.connection import db_session

# Language metadata and display configurations
SUPPORTED_VOICE_LANGUAGES = {
    "auto": {"name": "Auto Detect", "native": "خودکار / 자동 / Auto", "flag": "🌐"},
    "ur": {"name": "Urdu", "native": "اردو", "flag": "🇵🇰", "gtts": "ur", "whisper": "ur"},
    "skr": {"name": "Saraiki", "native": "سرائیکی", "flag": "🌾", "gtts": "ur", "whisper": "ur"},
    "en": {"name": "English", "native": "English", "flag": "🇺🇸", "gtts": "en", "whisper": "en"},
    "ko": {"name": "Korean", "native": "한국어", "flag": "🇰🇷", "gtts": "ko", "whisper": "ko"},
}

SARAIKI_DISTINCTIVE_CHARS = re.compile(r"[\u067b\u0684\u0759\u06b3\u06bbٻڄݙڳݨ]")
SARAIKI_KEYWORDS = {
    "میݙا", "میڈا", "میݙے", "میڈے", "میݙی", "میڈی",
    "تہاݙا", "تہاڈا", "تہاݙے", "تہاڈے", "تہاݙی", "تہاڈی",
    "کیویں", "تھیا", "تھئے", "تھیندا", "تھیندے", "آہدا", "آہدے",
    "کیتھے", "کڈݨ", "ہن", "اساں", "تساں", "شالا", "سوہݨا", "سوہنا",
    "کم کار", "چنگا", "بھرا", "سئیں", "کجھ", "ݙسو", "ڈسو"
}

ROMAN_SARAIKI_KEYWORDS = {
    "kivein", "meda", "mede", "medi", "tuhada", "tuhade", "tuhadi",
    "kithan", "kiddan", "theeye", "thya", "han", "asaan", "tusaan", "dasso"
}

ROMAN_URDU_KEYWORDS = {
    "mera", "meri", "mere", "kya", "kaam", "karo", "hai", "hain", "shukriya", "batao", "kharch"
}


def detect_language(text: str) -> str:
    """
    Detects whether the input text is Korean, Saraiki, Urdu, or English.
    """
    if not text or not text.strip():
        return "en"

    # 1. Korean (Hangul Syllables and Jamo)
    if re.search(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]", text):
        return "ko"

    # 2. Perso-Arabic / Urdu / Saraiki script
    if re.search(r"[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff]", text):
        # Check for Saraiki-specific distinctive characters
        if SARAIKI_DISTINCTIVE_CHARS.search(text):
            return "skr"
        # Check for distinctive Saraiki words
        tokens = set(re.findall(r"\w+", text))
        if tokens.intersection(SARAIKI_KEYWORDS):
            return "skr"
        return "ur"

    # 3. Latin text - check for Roman Saraiki or Roman Urdu
    text_lower = text.lower()
    words = set(re.findall(r"\b[a-z]+\b", text_lower))
    
    if words.intersection(ROMAN_SARAIKI_KEYWORDS):
        return "skr"
    if words.intersection(ROMAN_URDU_KEYWORDS):
        return "ur"

    return "en"


def _clean_text_for_speech(text: str) -> str:
    """Strips markdown asterisks, hash tags, and URLs for smooth speech synthesis."""
    cleaned = re.sub(r"[\*#_`~>\[\]]", "", text)
    cleaned = re.sub(r"http\S+|www\S+", "", cleaned)
    cleaned = re.sub(r"\n{2,}", " ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def transcribe_audio(
    audio_bytes: bytes,
    filename: str = "recording.wav",
    target_lang: str = "auto",
) -> Dict[str, Any]:
    """
    Transcribes audio bytes into text using OpenAI Whisper.
    """
    if not audio_bytes or len(audio_bytes) < 100:
        return {"success": False, "error": "Audio recording is empty or too short.", "text": "", "language": "en"}

    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()
    if not api_key or api_key == "your_openai_api_key_here":
        return {
            "success": False,
            "error": "OpenAI API Key is required for live Whisper voice transcription. Please enter your API key in the sidebar settings.",
            "text": "",
            "language": "en",
        }

    try:
        client = OpenAI(api_key=api_key)
        audio_file = (filename, audio_bytes, "audio/wav")

        whisper_lang = None
        if target_lang in ["ur", "skr"]:
            whisper_lang = "ur"
        elif target_lang == "ko":
            whisper_lang = "ko"
        elif target_lang == "en":
            whisper_lang = "en"

        prompt_hint = (
            "Conversational multi-lingual audio in English, Urdu (اردو), "
            "Saraiki (سرائیکی: میݙا، تہاݙا، کیویں، کم کار), and Korean (한국어: 작업, 일정, 지출)."
        )

        kwargs: Dict[str, Any] = {
            "model": "whisper-1",
            "file": audio_file,
            "prompt": prompt_hint,
            "temperature": 0.2,
        }
        if whisper_lang:
            kwargs["language"] = whisper_lang

        transcription = client.audio.transcriptions.create(**kwargs)
        transcribed_text = transcription.text.strip()

        detected = detect_language(transcribed_text) if target_lang == "auto" else target_lang

        return {
            "success": True,
            "text": transcribed_text,
            "language": detected,
            "engine": "OpenAI Whisper",
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"Whisper transcription error: {str(exc)}",
            "text": "",
            "language": "en",
        }


def _build_multilingual_voice_system_prompt(language: str) -> str:
    """
    Builds a voice-optimized system prompt with real-time command center metrics.
    """
    today_str = date.today().strftime("%A, %B %d, %Y")
    task_metrics = get_task_metrics()
    overdue = get_overdue_tasks()
    fin = get_financial_summary()
    habit_metrics = get_habit_metrics()

    lang_instructions = {
        "ur": """
آپ پرسنل کمانڈ سینٹر کے صوتی معاون (Voice Agent) ہیں۔
زبان: آپ کو شستہ اور شائستہ اردو میں جواب دینا ہے۔
انداز: بات چیت کا انداز دوستانہ، مختصر اور بولنے کے لیے آسان ہو کیونکہ یہ آواز کے ذریعے سنایا جائے گا۔
علامات اور پیچیدہ مارک ڈاؤن سے گریز کریں۔
""",
        "skr": """
تساں پرسنل کمانڈ سینٹر دے سرائیکی صوتی اسسٹنٹ (Saraiki Voice Agent) ہو۔
زبان: تساں کوں لازمی خالص، مٹھی تے سلیس سرائیکی زبان وچ جواب ݙیوݨا ہے (سرائیکی یا اردو رسم الخط وچ)۔
مثال: "جی وݙے بھرا، تہاݙے ذمہ ایں ویلے کل 3 کم ہن..."، "ایں مہینے تہاݙا خرچہ..."
انداز: مٹھا، پرجوش تے بولݨ لائق مختصر ہووے۔
""",
        "ko": """
당신은 AI 퍼스널 커맨드 센터의 지능형 음성 비서(Voice Agent)입니다.
언어: 반드시 자연스럽고 정중한 한국어(존댓말/해요체)로 답변해야 합니다.
톤앤매너: 음성으로 직접 낭독되므로 복잡한 특수문자나 표 대신, 간결하고 명확한 문장으로 말하듯이 답변하세요.
""",
        "en": """
You are the Executive Voice Agent for the Personal Command Center.
Language: Respond in clear, articulate English.
Tone: Concise, conversational, and voice-friendly (avoid dense tables or heavy markdown formatting as this will be read aloud).
"""
    }

    selected_instr = lang_instructions.get(language, lang_instructions["en"])

    context = f"""
{selected_instr}

CURRENT SYSTEM METRICS ({today_str}):
- Tasks: Total {task_metrics['total']}, Completed {task_metrics['completed']}, Pending {task_metrics['pending']}, Overdue {task_metrics['overdue']}
- Overdue Task Titles: {', '.join([t['title'] for t in overdue[:3]]) if overdue else 'None'}
- Finances This Month: Income ${fin['monthly_income']:,.2f}, Expenses ${fin['monthly_expense']:,.2f}, Net ${fin['monthly_net']:,.2f}, Savings Rate {fin['savings_rate']}%
- Habits: Completed {habit_metrics['completed_today']} of {habit_metrics['total_active']} today. Top Streak: {habit_metrics['longest_current_streak']} days ({habit_metrics['top_habit']}).

INSTRUCTION: Answer the user's voice query accurately in the target language. Keep it under 3-4 sentences so it is pleasant to listen to.
"""
    return context.strip()


def _get_fallback_voice_response(query: str, lang: str) -> str:
    """
    Returns authentic pre-built voice responses in Urdu, Saraiki, Korean, or English
    when running without OpenAI API key.
    """
    task_metrics = get_task_metrics()
    fin = get_financial_summary()
    habit_metrics = get_habit_metrics()
    q = query.lower()

    # 1. SARAIKI (سرائیکی)
    if lang == "skr":
        if any(k in q for k in ["کم", "task", "باقی", "کیڑھے", "کام", "todo"]):
            return (
                f"جی سئیں، تہاݙے ذمہ ایں ویلے کل {task_metrics['pending']} کم باقی ہن، "
                f"تے {task_metrics['overdue']} کماں دی تاریخ لنگھ ڳئی ہے۔ ہمت نال نبڑاؤ!"
            )
        elif any(k in q for k in ["خرچ", "روپے", "پیسے", "finance", "spend", "expense", "بچت"]):
            return (
                f"ایں مہینے تہاݙی کل کمائی {fin['monthly_income']:,.0f} ڈالر تے خرچہ {fin['monthly_expense']:,.0f} ڈالر ہے۔ "
                f"تہاݙی کل بچت {fin['monthly_net']:,.0f} ڈالر تھئی ہے۔"
            )
        elif any(k in q for k in ["عادت", "habit", "روٹین"]):
            return (
                f"تساں اڄ {habit_metrics['total_active']} وچوں {habit_metrics['completed_today']} عادات پوریاں کر گھدن۔ "
                f"تہاݙی سب توں وݙی اسٹریک {habit_metrics['longest_current_streak']} ݙینھاں دی ہے!"
            )
        return "سلام سئیں! کیویں او؟ میں تہاݙا سرائیکی صوتی معاون ہاں۔ کماں، خرچے یا عادات بارے کجھ وی پچھ گھنو۔"

    # 2. URDU (اردو)
    elif lang == "ur":
        if any(k in q for k in ["کام", "ٹاسک", "task", "رہ گئے", "todo"]):
            return (
                f"آپ کے اس وقت کل {task_metrics['pending']} کام باقی ہیں، "
                f"جن میں سے {task_metrics['overdue']} کاموں کی آخری تاریخ گزر چکی ہے۔"
            )
        elif any(k in q for k in ["خرچ", "پیسے", "بجٹ", "finance", "expense", "آمدن"]):
            return (
                f"اس مہینے آپ کی آمدن {fin['monthly_income']:,.2f} ڈالر اور کل اخراجات {fin['monthly_expense']:,.2f} ڈالر ہیں۔ "
                f"آپ کا خالص منافع یا بچت {fin['monthly_net']:,.2f} ڈالر ہے۔"
            )
        elif any(k in q for k in ["عادت", "habit", "روٹین"]):
            return (
                f"آج آپ نے {habit_metrics['total_active']} میں سے {habit_metrics['completed_today']} عادات مکمل کی ہیں۔ "
                f"آپ کا بہترین تسلسل {habit_metrics['longest_current_streak']} دن کا ہے۔"
            )
        return "السلام علیکم! میں آپ کا صوتی معاون ہوں۔ میں آپ کے ٹاسکس، اخراجات اور عادات میں کیسے مدد کر سکتا ہوں؟"

    # 3. KOREAN (한국어)
    elif lang == "ko":
        if any(k in q for k in ["업무", "할일", "작업", "task", "마감"]):
            return (
                f"현재 대기 중인 업무는 {task_metrics['pending']}개이며, "
                f"마감 기한이 지난 긴급 업무는 {task_metrics['overdue']}개입니다. 집중해서 마무리해보세요!"
            )
        elif any(k in q for k in ["지출", "소비", "돈", "예산", "비용", "expense", "수입"]):
            return (
                f"이번 달 총 수입은 ${fin['monthly_income']:,.2f}이며, 총 지출은 ${fin['monthly_expense']:,.2f}입니다. "
                f"현재 순 잔액은 ${fin['monthly_net']:,.2f}입니다."
            )
        elif any(k in q for k in ["습관", "루틴", "habit", "스트릭"]):
            return (
                f"오늘 목표 습관 {habit_metrics['total_active']}개 중 {habit_metrics['completed_today']}개를 완료하셨습니다. "
                f"최장 연속 달성 기록은 {habit_metrics['longest_current_streak']}일입니다."
            )
        return "안녕하세요! AI 커맨드 센터 음성 비서입니다. 오늘 처리할 업무나 재정 상태에 대해 무엇을 알려드릴까요?"

    # 4. ENGLISH
    else:
        if any(k in q for k in ["task", "todo", "overdue", "pending"]):
            return (
                f"You currently have {task_metrics['pending']} pending tasks, with {task_metrics['overdue']} overdue. "
                f"Your completion rate is {task_metrics['completion_rate']}%."
            )
        elif any(k in q for k in ["spend", "expense", "income", "money", "budget"]):
            return (
                f"This month you earned ${fin['monthly_income']:,.2f} and spent ${fin['monthly_expense']:,.2f}, "
                f"leaving a net savings of ${fin['monthly_net']:,.2f}."
            )
        elif any(k in q for k in ["habit", "streak", "routine"]):
            return (
                f"You have completed {habit_metrics['completed_today']} of {habit_metrics['total_active']} habits today. "
                f"Your top streak is {habit_metrics['longest_current_streak']} days."
            )
        return "Hello! I am your AI Voice Assistant. How can I help with your tasks, expenses, or habits today?"


def generate_voice_agent_reply(query: str, target_lang: str = "auto") -> Dict[str, Any]:
    """
    Processes user query and generates appropriate voice-ready response.
    """
    detected_lang = detect_language(query) if target_lang == "auto" else target_lang
    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()

    reply_text = ""
    engine_used = "Offline Multi-lingual Engine"

    if api_key and api_key != "your_openai_api_key_here":
        try:
            client = OpenAI(api_key=api_key)
            system_prompt = _build_multilingual_voice_system_prompt(detected_lang)
            
            completion = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", OPENAI_MODEL),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
                max_tokens=350,
                temperature=0.6,
            )
            reply_text = completion.choices[0].message.content or ""
            engine_used = f"OpenAI {OPENAI_MODEL}"
        except Exception:
            reply_text = _get_fallback_voice_response(query, detected_lang)
    else:
        reply_text = _get_fallback_voice_response(query, detected_lang)

    # Persist in chat messages
    with db_session() as conn:
        cursor = conn.cursor()
        now_iso = datetime.now().isoformat()
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES ('voice_session', 'user', ?, ?, ?)
            """,
            (query, f"voice_{detected_lang}", now_iso),
        )
        cursor.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, context_sources, created_at)
            VALUES ('voice_session', 'assistant', ?, ?, ?)
            """,
            (reply_text, f"voice_{detected_lang}", now_iso),
        )

    return {
        "text": reply_text,
        "language": detected_lang,
        "engine": engine_used,
    }


def synthesize_speech(text: str, language_code: str = "auto") -> Tuple[Optional[bytes], str]:
    """
    Synthesizes speech audio from text using OpenAI TTS or gTTS.
    Returns (audio_bytes, mime_type).
    """
    if not text or not text.strip():
        return (None, "audio/mp3")

    cleaned_text = _clean_text_for_speech(text)
    lang = detect_language(cleaned_text) if language_code == "auto" else language_code

    api_key = os.getenv("OPENAI_API_KEY", OPENAI_API_KEY).strip()

    # 1. Try OpenAI TTS first if available
    if api_key and api_key != "your_openai_api_key_here":
        try:
            client = OpenAI(api_key=api_key)
            voice_choice = "alloy" if lang in ["ur", "skr", "en"] else "nova"
            tts_resp = client.audio.speech.create(
                model="tts-1",
                voice=voice_choice,
                input=cleaned_text[:1000],  # safety bounds
                response_format="mp3",
            )
            audio_bytes = tts_resp.read()
            if audio_bytes:
                return (audio_bytes, "audio/mp3")
        except Exception:
            pass  # Fallback to gTTS

    # 2. Try gTTS fallback
    try:
        from gtts import gTTS
        gtts_code = "ur" if lang in ["ur", "skr"] else ("ko" if lang == "ko" else "en")
        fp = io.BytesIO()
        tts = gTTS(text=cleaned_text[:500], lang=gtts_code, slow=False)
        tts.write_to_fp(fp)
        fp.seek(0)
        return (fp.getvalue(), "audio/mp3")
    except Exception:
        return (None, "audio/mp3")
