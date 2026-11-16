"""
Unit & Integration Tests for Multilingual Voice Service
Tests language detection, intent generation, and speech synthesis
across Urdu, Saraiki, English, and Korean.
"""

import sys
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.schema import init_db
from database.connection import db_session
from services.voice_service import (
    detect_language,
    generate_voice_agent_reply,
    synthesize_speech,
    transcribe_audio,
)
from services.task_service import create_task
from services.expense_service import add_transaction


class TestVoiceService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        with db_session() as conn:
            conn.execute("DELETE FROM chat_messages;")
            conn.execute("DELETE FROM expenses;")
            conn.execute("DELETE FROM tasks;")

    # 1. Language Detection Tests
    def test_language_detection(self):
        # Urdu
        self.assertEqual(detect_language("میرے کونسے کام رہ گئے ہیں؟"), "ur")
        self.assertEqual(detect_language("اس مہینے کا خرچہ کتنا ہے؟"), "ur")

        # Saraiki (distinctive characters or lexicon)
        self.assertEqual(detect_language("میݙے کیڑھے کم باقی ہن؟"), "skr")
        self.assertEqual(detect_language("کیویں او تہاݙا کیا حال ہے؟"), "skr")
        self.assertEqual(detect_language("kivein o meda kam dasso"), "skr")

        # Korean
        self.assertEqual(detect_language("오늘 마감인 업무가 무엇인가요?"), "ko")
        self.assertEqual(detect_language("이번 달 지출 내역 알려줘"), "ko")

        # English
        self.assertEqual(detect_language("What are my overdue tasks?"), "en")
        self.assertEqual(detect_language("How much did I spend this month?"), "en")

    # 2. Multilingual Voice Agent Replies
    def test_voice_agent_reply_generation(self):
        create_task("Complete Q4 Presentation", "Urgent", "2026-11-15")
        add_transaction("Expense", "Food & Dining", 50.0, "2026-11-14", "Dinner")

        # Saraiki Reply
        resp_skr = generate_voice_agent_reply("میݙے کیڑھے کم باقی ہن؟", target_lang="skr")
        self.assertEqual(resp_skr["language"], "skr")
        self.assertTrue(len(resp_skr["text"]) > 0)
        self.assertIn("کم", resp_skr["text"])

        # Urdu Reply
        resp_ur = generate_voice_agent_reply("میرے کام بتاؤ", target_lang="ur")
        self.assertEqual(resp_ur["language"], "ur")
        self.assertTrue(len(resp_ur["text"]) > 0)
        self.assertIn("کام", resp_ur["text"])

        # Korean Reply
        resp_ko = generate_voice_agent_reply("내 업무 알려줘", target_lang="ko")
        self.assertEqual(resp_ko["language"], "ko")
        self.assertTrue(len(resp_ko["text"]) > 0)
        self.assertIn("업무", resp_ko["text"])

        # English Reply
        resp_en = generate_voice_agent_reply("What are my tasks?", target_lang="en")
        self.assertEqual(resp_en["language"], "en")
        self.assertTrue(len(resp_en["text"]) > 0)
        self.assertIn("task", resp_en["text"].lower())

    # 3. Audio Transcription Edge Cases
    def test_transcribe_audio_validation(self):
        # Empty or tiny audio returns clean error without crashing
        res_empty = transcribe_audio(b"")
        self.assertFalse(res_empty["success"])
        self.assertIn("empty", res_empty["error"].lower())

    # 4. Speech Synthesis Graceful Execution
    def test_speech_synthesis_fallback(self):
        # Safe synthesis test: verify return type contract
        audio, mime = synthesize_speech("Hello test", language_code="en")
        self.assertEqual(mime, "audio/mp3")


if __name__ == "__main__":
    unittest.main()
