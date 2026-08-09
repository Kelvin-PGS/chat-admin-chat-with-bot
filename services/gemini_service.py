"""
Google Gemini AI Service
Handles all interactions with the Gemini API including
conversation history management and response generation.
"""

import logging
import time
from typing import Optional
from flask import current_app
import google.generativeai as genai

logger = logging.getLogger(__name__)


class ConversationSession:
    """Stores conversation history for a single WhatsApp user."""

    def __init__(self, phone_number: str, max_history: int = 20, timeout_min: int = 30):
        self.phone_number = phone_number
        self.max_history = max_history
        self.timeout_seconds = timeout_min * 60
        self.history: list[dict] = []
        self.last_active: float = time.time()

    def is_expired(self) -> bool:
        return (time.time() - self.last_active) > self.timeout_seconds

    def add_message(self, role: str, content: str):
        """Append a message and trim history if needed."""
        self.history.append({'role': role, 'parts': [content]})
        self.last_active = time.time()
        # Keep history within limit (pairs of user+model)
        if len(self.history) > self.max_history * 2:
            self.history = self.history[-(self.max_history * 2):]

    def get_history(self) -> list[dict]:
        return self.history.copy()

    def clear(self):
        self.history = []
        self.last_active = time.time()


class GeminiService:
    """
    Service layer for Google Gemini API.

    Features:
    - Per-user conversation history
    - Automatic session expiry
    - Configurable system prompt
    - Graceful error handling
    """

    def __init__(self):
        self._sessions: dict[str, ConversationSession] = {}
        self._model: Optional[genai.GenerativeModel] = None

    def _init_model(self) -> genai.GenerativeModel:
        """Lazy-initialize the Gemini model using Flask app config."""
        if self._model is None:
            api_key = current_app.config['GEMINI_API_KEY']
            if not api_key:
                raise ValueError("GEMINI_API_KEY is not set in configuration.")

            genai.configure(api_key=api_key)

            generation_config = genai.types.GenerationConfig(
                max_output_tokens=current_app.config['GEMINI_MAX_TOKENS'],
                temperature=current_app.config['GEMINI_TEMPERATURE'],
            )

            system_prompt = current_app.config.get('SYSTEM_PROMPT', '')

            self._model = genai.GenerativeModel(
                model_name=current_app.config['GEMINI_MODEL'],
                generation_config=generation_config,
                system_instruction=system_prompt if system_prompt else None,
            )
            logger.info("Gemini model '%s' initialized.", current_app.config['GEMINI_MODEL'])

        return self._model

    def _get_session(self, phone_number: str) -> ConversationSession:
        """Retrieve or create a conversation session for a user."""
        session = self._sessions.get(phone_number)
        if session is None or session.is_expired():
            if session and session.is_expired():
                logger.info("Session expired for %s — starting fresh.", phone_number)
            session = ConversationSession(
                phone_number=phone_number,
                max_history=current_app.config['MAX_HISTORY_LENGTH'],
                timeout_min=current_app.config['SESSION_TIMEOUT_MIN'],
            )
            self._sessions[phone_number] = session
        return session

    def generate_reply(self, phone_number: str, user_message: str) -> str:
        """
        Generate an AI reply for a given user message.

        Args:
            phone_number: WhatsApp sender ID (used as session key).
            user_message: The incoming message text.

        Returns:
            The AI-generated reply string, or an error message.
        """
        try:
            model = self._init_model()
            session = self._get_session(phone_number)

            # Build chat with existing history
            chat = model.start_chat(history=session.get_history())

            # Send message and get response
            response = chat.send_message(user_message)
            reply_text = response.text.strip()

            # Persist conversation turns
            session.add_message('user', user_message)
            session.add_message('model', reply_text)

            logger.info("Reply generated for %s (%d chars).", phone_number, len(reply_text))
            return reply_text

        except ValueError as e:
            logger.error("Configuration error: %s", e)
            return "⚠️ Maaf, terjadi kesalahan konfigurasi. Silakan hubungi administrator."
        except Exception as e:
            logger.exception("Unexpected error generating reply for %s: %s", phone_number, e)
            return "⚠️ Maaf, terjadi kesalahan saat memproses pesan Anda. Silakan coba lagi."

    def reset_session(self, phone_number: str) -> bool:
        """Manually clear a user's conversation history."""
        if phone_number in self._sessions:
            self._sessions[phone_number].clear()
            logger.info("Session reset for %s.", phone_number)
            return True
        return False

    def get_active_sessions(self) -> list[dict]:
        """Return metadata of all active (non-expired) sessions."""
        self._cleanup_expired()
        return [
            {
                'phone_number': pn,
                'message_count': len(s.history),
                'last_active': s.last_active,
            }
            for pn, s in self._sessions.items()
        ]

    def _cleanup_expired(self):
        """Remove expired sessions from memory."""
        expired = [pn for pn, s in self._sessions.items() if s.is_expired()]
        for pn in expired:
            del self._sessions[pn]
        if expired:
            logger.info("Cleaned up %d expired session(s).", len(expired))


# Singleton instance
gemini_service = GeminiService()
