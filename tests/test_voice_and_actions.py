"""
Unit tests for AI Voice and Command Action Execution
Verifies parsing of natural language and voice commands for tasks, expenses,
and multilingual queries in Urdu, Saraiki, Korean, and English.
"""

import unittest
from datetime import date, timedelta
from services.ai_service import send_chat_message
from services.task_service import get_all_tasks
from services.expense_service import get_transactions


class TestVoiceAndActionCommands(unittest.TestCase):
    def test_create_task_via_english_command(self):
        cmd = "create a task finalize quarterly report tomorrow"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertIn("Task Created Successfully", resp.text)
        tasks = get_all_tasks(search="quarterly report")
        self.assertTrue(len(tasks) > 0)
        self.assertEqual(tasks[0]["priority"], "Medium")

    def test_create_task_urgent_via_english_command(self):
        cmd = "add an urgent task submit tax forms"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertIn("Task Created Successfully", resp.text)
        tasks = get_all_tasks(search="tax forms")
        self.assertTrue(len(tasks) > 0)
        self.assertEqual(tasks[0]["priority"], "Urgent")

    def test_add_expense_via_command(self):
        cmd = "add expense 45 for groceries"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertIn("Expense Recorded", resp.text)
        self.assertTrue("45" in resp.text)

    def test_urdu_query_understanding(self):
        cmd = "میرے کون سے کام رہ گئے ہیں"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertEqual(resp.language, "ur")
        self.assertIn("کام", resp.text)

    def test_saraiki_query_understanding(self):
        cmd = "میݙے کیڑھے کم باقی ہن"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertEqual(resp.language, "skr")
        self.assertIn("کم", resp.text)

    def test_korean_query_understanding(self):
        cmd = "오늘 마감인 업무가 무엇인가요"
        resp = send_chat_message(cmd, session_id="test_actions")
        self.assertEqual(resp.language, "ko")
        self.assertIn("업무", resp.text)


if __name__ == "__main__":
    unittest.main()
