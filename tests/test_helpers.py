"""
Unit Tests — Utility Helpers
"""

import unittest
from utils.helpers import (
    sanitize_phone_number,
    truncate_text,
    is_command,
    format_timestamp,
)


class HelpersTestCase(unittest.TestCase):

    def test_sanitize_international_format(self):
        self.assertEqual(sanitize_phone_number('+6281234567890'), '6281234567890')

    def test_sanitize_local_id_format(self):
        self.assertEqual(sanitize_phone_number('081234567890'), '6281234567890')

    def test_sanitize_already_clean(self):
        self.assertEqual(sanitize_phone_number('6281234567890'), '6281234567890')

    def test_truncate_short_text(self):
        text = 'Hello world'
        self.assertEqual(truncate_text(text, max_len=4096), text)

    def test_truncate_long_text(self):
        text = 'A' * 5000
        result = truncate_text(text, max_len=4096)
        self.assertLessEqual(len(result), 4096)
        self.assertIn('terpotong', result)

    def test_is_command_true(self):
        self.assertTrue(is_command('/help'))
        self.assertTrue(is_command('/reset'))

    def test_is_command_false(self):
        self.assertFalse(is_command('Hello'))
        self.assertFalse(is_command('send /help'))

    def test_format_timestamp_returns_string(self):
        result = format_timestamp(1700000000)
        self.assertIsInstance(result, str)
        self.assertTrue(len(result) > 0)


if __name__ == '__main__':
    unittest.main()
