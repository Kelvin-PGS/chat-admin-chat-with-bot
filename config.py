"""
Configuration Management
Loads environment variables for all services.
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ─── Flask ──────────────────────────────────────────────
    SECRET_KEY          = os.getenv('SECRET_KEY', 'change-me-in-production')
    DEBUG               = os.getenv('DEBUG', 'False').lower() == 'true'
    TESTING             = False

    # ─── WhatsApp / Meta Cloud API ─────────────────────────
    WHATSAPP_API_URL    = os.getenv('WHATSAPP_API_URL', 'https://graph.facebook.com/v19.0')
    WHATSAPP_TOKEN      = os.getenv('WHATSAPP_TOKEN', '')          # Permanent access token
    WHATSAPP_PHONE_ID   = os.getenv('WHATSAPP_PHONE_ID', '')       # Phone number ID
    WHATSAPP_VERIFY_TOKEN = os.getenv('WHATSAPP_VERIFY_TOKEN', 'my_verify_token')

    # ─── Google Gemini API ──────────────────────────────────
    GEMINI_API_KEY      = os.getenv('GEMINI_API_KEY', '')
    GEMINI_MODEL        = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')
    GEMINI_MAX_TOKENS   = int(os.getenv('GEMINI_MAX_TOKENS', '2048'))
    GEMINI_TEMPERATURE  = float(os.getenv('GEMINI_TEMPERATURE', '0.7'))

    # ─── Admin Panel ────────────────────────────────────────
    ADMIN_USERNAME      = os.getenv('ADMIN_USERNAME', 'admin')
    ADMIN_PASSWORD      = os.getenv('ADMIN_PASSWORD', 'admin123')

    # ─── Conversation ───────────────────────────────────────
    MAX_HISTORY_LENGTH  = int(os.getenv('MAX_HISTORY_LENGTH', '20'))
    SESSION_TIMEOUT_MIN = int(os.getenv('SESSION_TIMEOUT_MIN', '30'))

    # ─── System Prompt ──────────────────────────────────────
    SYSTEM_PROMPT = os.getenv('SYSTEM_PROMPT', (
        "Kamu adalah asisten WhatsApp yang ramah dan profesional. "
        "Jawab pertanyaan dengan singkat, jelas, dan menggunakan Bahasa Indonesia. "
        "Jika ada pertanyaan teknis yang tidak kamu ketahui, sampaikan dengan sopan."
    ))


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False


config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': Config,
}
