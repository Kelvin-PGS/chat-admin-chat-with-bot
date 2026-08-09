"""
Shared Helpers / Utility Functions
"""

import re
import time
from datetime import datetime


def sanitize_phone_number(phone: str) -> str:
    """
    Normalize a phone number to E.164 format (digits only, no leading +).

    Examples:
        '+6281234567890' → '6281234567890'
        '081234567890'   → '6281234567890'  (Indonesian local format)
    """
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('0'):
        digits = '62' + digits[1:]
    return digits


def format_timestamp(unix_ts: float) -> str:
    """Convert a Unix timestamp to a human-readable string."""
    return datetime.fromtimestamp(unix_ts).strftime('%d %b %Y %H:%M:%S')


def truncate_text(text: str, max_len: int = 4096) -> str:
    """
    WhatsApp message limit is 4096 characters.
    Truncate with a notice if exceeded.
    """
    if len(text) <= max_len:
        return text
    return text[:max_len - 50] + '\n\n... _(pesan terpotong karena terlalu panjang)_'


def is_command(text: str) -> bool:
    """Check if the message is a bot command (starts with '/')."""
    return text.strip().startswith('/')


def elapsed_since(start_time: float) -> str:
    """Return a human-readable elapsed time string."""
    seconds = int(time.time() - start_time)
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60}s"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    return f"{hours}h {minutes}m"
