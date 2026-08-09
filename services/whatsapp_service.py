"""
WhatsApp Cloud API Service
Handles sending messages, media, and templates via Meta's Graph API.
"""

import logging
import requests
from typing import Optional
from flask import current_app

logger = logging.getLogger(__name__)


class WhatsAppService:
    """
    Wrapper around Meta WhatsApp Business Cloud API.

    Supports:
    - Text messages
    - Template messages
    - Image / document messages
    - Message status marking (read receipts)
    """

    @property
    def _base_url(self) -> str:
        phone_id = current_app.config['WHATSAPP_PHONE_ID']
        api_url  = current_app.config['WHATSAPP_API_URL']
        return f"{api_url}/{phone_id}/messages"

    @property
    def _headers(self) -> dict:
        token = current_app.config['WHATSAPP_TOKEN']
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
        }

    # ── Helpers ──────────────────────────────────────────────────────

    def _post(self, payload: dict) -> Optional[dict]:
        """Execute a POST request to the WhatsApp API."""
        try:
            response = requests.post(
                self._base_url,
                headers=self._headers,
                json=payload,
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
            logger.debug("WhatsApp API response: %s", data)
            return data
        except requests.exceptions.HTTPError as e:
            logger.error("HTTP error sending WhatsApp message: %s — %s", e, e.response.text)
        except requests.exceptions.ConnectionError:
            logger.error("Connection error reaching WhatsApp API.")
        except requests.exceptions.Timeout:
            logger.error("Timeout while reaching WhatsApp API.")
        except Exception as e:
            logger.exception("Unexpected error: %s", e)
        return None

    # ── Public Methods ───────────────────────────────────────────────

    def send_text(self, to: str, message: str, preview_url: bool = False) -> Optional[dict]:
        """
        Send a plain-text message.

        Args:
            to: Recipient phone number in E.164 format (e.g. 628123456789).
            message: Message body text.
            preview_url: Whether to show link previews.
        """
        payload = {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': to,
            'type': 'text',
            'text': {
                'preview_url': preview_url,
                'body': message,
            },
        }
        logger.info("Sending text to %s", to)
        return self._post(payload)

    def send_template(self, to: str, template_name: str,
                       language_code: str = 'id',
                       components: Optional[list] = None) -> Optional[dict]:
        """
        Send a pre-approved WhatsApp template message.

        Args:
            to: Recipient phone number.
            template_name: Template name as registered in Meta Business Suite.
            language_code: BCP-47 language code (default: 'id' for Indonesian).
            components: Optional list of template components (header, body, buttons).
        """
        payload = {
            'messaging_product': 'whatsapp',
            'to': to,
            'type': 'template',
            'template': {
                'name': template_name,
                'language': {'code': language_code},
            },
        }
        if components:
            payload['template']['components'] = components

        logger.info("Sending template '%s' to %s", template_name, to)
        return self._post(payload)

    def send_image(self, to: str, image_url: str,
                   caption: str = '') -> Optional[dict]:
        """Send an image message with optional caption."""
        payload = {
            'messaging_product': 'whatsapp',
            'to': to,
            'type': 'image',
            'image': {
                'link': image_url,
                'caption': caption,
            },
        }
        logger.info("Sending image to %s", to)
        return self._post(payload)

    def send_document(self, to: str, document_url: str,
                      filename: str = 'document.pdf',
                      caption: str = '') -> Optional[dict]:
        """Send a document/file message."""
        payload = {
            'messaging_product': 'whatsapp',
            'to': to,
            'type': 'document',
            'document': {
                'link': document_url,
                'caption': caption,
                'filename': filename,
            },
        }
        logger.info("Sending document '%s' to %s", filename, to)
        return self._post(payload)

    def mark_as_read(self, message_id: str) -> Optional[dict]:
        """Mark a received message as read (sends read receipt)."""
        payload = {
            'messaging_product': 'whatsapp',
            'status': 'read',
            'message_id': message_id,
        }
        return self._post(payload)

    def send_reaction(self, to: str, message_id: str, emoji: str) -> Optional[dict]:
        """React to a message with an emoji."""
        payload = {
            'messaging_product': 'whatsapp',
            'recipient_type': 'individual',
            'to': to,
            'type': 'reaction',
            'reaction': {
                'message_id': message_id,
                'emoji': emoji,
            },
        }
        return self._post(payload)

    @staticmethod
    def extract_message_data(payload: dict) -> Optional[dict]:
        """
        Parse an incoming webhook payload and extract message data.

        Returns:
            dict with keys: phone_number, message_id, message_type, text
            or None if not a valid message event.
        """
        try:
            entry    = payload['entry'][0]
            change   = entry['changes'][0]
            value    = change['value']

            if 'messages' not in value:
                return None  # Status update, not an inbound message

            message = value['messages'][0]
            contact = value['contacts'][0]

            msg_type = message.get('type', 'unknown')
            text_body = ''

            if msg_type == 'text':
                text_body = message['text']['body']
            elif msg_type == 'image':
                text_body = message.get('image', {}).get('caption', '[Gambar dikirim]')
            elif msg_type == 'audio':
                text_body = '[Audio dikirim]'
            elif msg_type == 'video':
                text_body = '[Video dikirim]'
            elif msg_type == 'document':
                text_body = f"[Dokumen: {message.get('document', {}).get('filename', 'file')}]"
            elif msg_type == 'location':
                loc = message.get('location', {})
                text_body = f"[Lokasi: {loc.get('latitude')}, {loc.get('longitude')}]"
            elif msg_type == 'sticker':
                text_body = '[Stiker dikirim]'
            else:
                text_body = f'[Tipe pesan: {msg_type}]'

            return {
                'phone_number': message['from'],
                'message_id':   message['id'],
                'message_type': msg_type,
                'text':         text_body,
                'contact_name': contact.get('profile', {}).get('name', 'Pengguna'),
                'timestamp':    message.get('timestamp'),
            }

        except (KeyError, IndexError, TypeError) as e:
            logger.warning("Could not extract message data: %s", e)
            return None


# Singleton instance
whatsapp_service = WhatsAppService()
