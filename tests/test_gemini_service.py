"""
Unit Tests — Gemini Service
"""

import time
import unittest
from unittest.mock import patch, MagicMock


class GeminiServiceTestCase(unittest.TestCase):

    def setUp(self):
        """Import lazily to avoid requiring real API keys at import time."""
        from services.gemini_service import ConversationSession
        self.ConversationSession = ConversationSession

    def test_session_not_expired_immediately(self):
        session = self.ConversationSession('628111', max_history=10, timeout_min=30)
        self.assertFalse(session.is_expired())

    def test_session_expires(self):
        session = self.ConversationSession('628222', max_history=10, timeout_min=1)
        session.last_active = time.time() - 3700  # Simulate 61+ minutes ago
        self.assertTrue(session.is_expired())

    def test_add_message_and_history(self):
        session = self.ConversationSession('628333', max_history=5, timeout_min=30)
        session.add_message('user', 'Hello')
        session.add_message('model', 'Hi there!')
        self.assertEqual(len(session.history), 2)
        self.assertEqual(session.history[0]['role'], 'user')
        self.assertEqual(session.history[1]['parts'][0], 'Hi there!')

    def test_history_trimming(self):
        session = self.ConversationSession('628444', max_history=3, timeout_min=30)
        for i in range(10):
            session.add_message('user', f'msg {i}')
            session.add_message('model', f'reply {i}')
        # Should keep max_history * 2 = 6 messages
        self.assertLessEqual(len(session.history), 6)

    def test_clear_session(self):
        session = self.ConversationSession('628555', max_history=10, timeout_min=30)
        session.add_message('user', 'test')
        session.clear()
        self.assertEqual(len(session.history), 0)


if __name__ == '__main__':
    unittest.main()
