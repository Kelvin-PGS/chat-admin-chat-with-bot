"""
Unit Tests — Webhook Handler
"""

import json
import unittest
from unittest.mock import patch, MagicMock
from app import create_app
from config import Config


class TestConfig(Config):
    TESTING = True
    DEBUG = True
    WHATSAPP_TOKEN = ''          # Skip signature check in tests
    WHATSAPP_PHONE_ID = 'test_phone_id'
    GEMINI_API_KEY = 'fake-key'
    WHATSAPP_VERIFY_TOKEN = 'test_verify_token'


class WebhookTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    # ── GET Verification ──────────────────────────────────────────

    def test_webhook_verification_success(self):
        res = self.client.get('/webhook/', query_string={
            'hub.mode': 'subscribe',
            'hub.verify_token': 'test_verify_token',
            'hub.challenge': 'challenge_abc123',
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'challenge_abc123', res.data)

    def test_webhook_verification_wrong_token(self):
        res = self.client.get('/webhook/', query_string={
            'hub.mode': 'subscribe',
            'hub.verify_token': 'wrong_token',
            'hub.challenge': 'challenge_abc123',
        })
        self.assertEqual(res.status_code, 403)

    # ── POST Messages ─────────────────────────────────────────────

    def _make_payload(self, text: str, phone: str = '628123456789') -> dict:
        return {
            'entry': [{
                'changes': [{
                    'value': {
                        'contacts': [{'profile': {'name': 'Test User'}}],
                        'messages': [{
                            'from': phone,
                            'id': 'msg_001',
                            'type': 'text',
                            'text': {'body': text},
                            'timestamp': '1700000000',
                        }]
                    }
                }]
            }]
        }

    @patch('routes.webhook.whatsapp_service')
    @patch('routes.webhook.gemini_service')
    def test_help_command(self, mock_gemini, mock_wa):
        mock_wa.extract_message_data.return_value = {
            'phone_number': '628123456789',
            'message_id': 'msg_001',
            'message_type': 'text',
            'text': '/help',
            'contact_name': 'Test',
            'timestamp': '1700000000',
        }
        mock_wa.mark_as_read.return_value = None
        mock_wa.send_text.return_value = {'messages': [{'id': 'out_001'}]}

        res = self.client.post(
            '/webhook/',
            data=json.dumps(self._make_payload('/help')),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        mock_gemini.generate_reply.assert_not_called()
        mock_wa.send_text.assert_called_once()

    @patch('routes.webhook.whatsapp_service')
    @patch('routes.webhook.gemini_service')
    def test_regular_message(self, mock_gemini, mock_wa):
        mock_wa.extract_message_data.return_value = {
            'phone_number': '628123456789',
            'message_id': 'msg_002',
            'message_type': 'text',
            'text': 'Halo, apa kabar?',
            'contact_name': 'Test',
            'timestamp': '1700000000',
        }
        mock_wa.mark_as_read.return_value = None
        mock_gemini.generate_reply.return_value = 'Halo! Saya baik, terima kasih!'
        mock_wa.send_text.return_value = {'messages': [{'id': 'out_002'}]}

        res = self.client.post(
            '/webhook/',
            data=json.dumps(self._make_payload('Halo, apa kabar?')),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        mock_gemini.generate_reply.assert_called_once_with('628123456789', 'Halo, apa kabar?')
        mock_wa.send_text.assert_called_once_with('628123456789', 'Halo! Saya baik, terima kasih!')

    def test_empty_payload(self):
        res = self.client.post('/webhook/', data='', content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_health_check(self):
        res = self.client.get('/health')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'ok')


if __name__ == '__main__':
    unittest.main()
