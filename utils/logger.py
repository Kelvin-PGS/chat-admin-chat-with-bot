"""
Logger Utility
Configures application-wide logging with file and console handlers.
"""

import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logger(app):
    """
    Configure Flask app logger with rotating file handler + stream handler.

    Log files are stored in the /logs directory.
    Rotation: 5 MB per file, keep last 5 files.
    """
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    os.makedirs(log_dir, exist_ok=True)

    log_level = logging.DEBUG if app.config.get('DEBUG') else logging.INFO
    formatter  = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s — %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # ── Rotating file handler ──────────────────────────────
    file_handler = RotatingFileHandler(
        filename=os.path.join(log_dir, 'chatbot.log'),
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding='utf-8',
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    # ── Console (stream) handler ───────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    # Apply to root logger so all modules benefit
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Suppress noisy third-party loggers
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('google').setLevel(logging.WARNING)

    app.logger.info("Logger configured. Log directory: %s", log_dir)
