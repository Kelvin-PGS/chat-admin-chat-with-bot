"""
Webhook Handler — Meta WhatsApp Cloud API
Handles both the GET verification challenge and POST incoming messages.
"""

import hashlib
import hmac
import logging
from flask import Blueprint, request, jsonify, current_app
from services.gemini_service import gemini_service
from services.whatsapp_service import whatsapp_service

logger = logging.getLogger(__name__)

webhook_bp = Blueprint('webhook', __name__)

# ── Commands that users can send ───────────────────────────────────────────────
COMMAND_RESET  = '/reset'
COMMAND_HELP   = '/help'
COMMAND_STATUS = '/status'

HELP_TEXT = (
    "🤖 *WhatsApp AI Assistant*\n\n"
    "Perintah yang tersedia:\n"
    "• /help — Tampilkan bantuan ini\n"
    "• /reset — Hapus riwayat percakapan\n"
    "• /status — Cek status bot\n\n"
    "Kirim pesan apa saja untuk mulai mengobrol dengan AI! 💬"
)

STATUS_TEXT = (
    "✅ *Bot Status: Online*\n"
    "Powered by Google Gemini AI\n"
    "Ketik /help untuk melihat perintah tersedia."
)


# ── GET — Webhook Verification ─────────────────────────────────────────────────

@webhook_bp.route('/', methods=['GET'])
def verify():
    """
    Meta sends a GET request to verify the webhook URL.
    We must echo back the hub.challenge if hub.verify_token matches.
    """
    mode      = request.args.get('hub.mode')
    token     = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')

    expected_token = current_app.config['WHATSAPP_VERIFY_TOKEN']

    if mode == 'subscribe' and token == expected_token:
        logger.info("Webhook verified successfully.")
        return challenge, 200

    logger.warning("Webhook verification failed. Received token: %s", token)
    return jsonify({'error': 'Verification failed'}), 403


# ── POST — Incoming Messages ───────────────────────────────────────────────────

@webhook_bp.route('/', methods=['POST'])
def receive_message():
    """
    Handle incoming WhatsApp messages from Meta.
    Each request is verified via X-Hub-Signature-256 before processing.
    """
    # ── 1. Signature verification ──────────────────────────────────
    if not _verify_signature(request):
        logger.warning("Invalid webhook signature — request rejected.")
        return jsonify({'error': 'Invalid signature'}), 403

    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({'error': 'Empty payload'}), 400

    logger.debug("Incoming webhook: %s", payload)

    # ── 2. Extract message data ────────────────────────────────────
    message_data = whatsapp_service.extract_message_data(payload)
    if message_data is None:
        # Could be a status update (delivered/read) — acknowledge silently
        return jsonify({'status': 'ok'}), 200

    phone_number  = message_data['phone_number']
    message_id    = message_data['message_id']
    message_text  = message_data['text'].strip()
    contact_name  = message_data['contact_name']

    logger.info("Message from %s (%s): %s", contact_name, phone_number, message_text[:80])

    # ── 3. Mark as read ────────────────────────────────────────────
    whatsapp_service.mark_as_read(message_id)

    # ── 4. Handle bot commands ─────────────────────────────────────
    if message_text.lower() == COMMAND_HELP:
        whatsapp_service.send_text(phone_number, HELP_TEXT)
        return jsonify({'status': 'ok'}), 200

    if message_text.lower() == COMMAND_STATUS:
        whatsapp_service.send_text(phone_number, STATUS_TEXT)
        return jsonify({'status': 'ok'}), 200

    if message_text.lower() == COMMAND_RESET:
        gemini_service.reset_session(phone_number)
        whatsapp_service.send_text(
            phone_number,
            "🔄 Riwayat percakapan berhasil dihapus. Silakan mulai percakapan baru!"
        )
        return jsonify({'status': 'ok'}), 200

    # ── 5. Generate AI reply ───────────────────────────────────────
    reply = gemini_service.generate_reply(phone_number, message_text)
    whatsapp_service.send_text(phone_number, reply)

    return jsonify({'status': 'ok'}), 200


# ── Signature Verification ─────────────────────────────────────────────────────

def _verify_signature(req) -> bool:
    """
    Verify the X-Hub-Signature-256 header sent by Meta.
    Returns True if the signature matches, False otherwise.
    If WHATSAPP_TOKEN is not configured, skip verification (dev mode).
    """
    app_secret = current_app.config.get('WHATSAPP_TOKEN', '')
    if not app_secret:
        logger.warning("WHATSAPP_TOKEN not set — skipping signature verification (dev mode).")
        return True

    signature_header = req.headers.get('X-Hub-Signature-256', '')
    if not signature_header.startswith('sha256='):
        return False

    received_sig = signature_header[len('sha256='):]
    expected_sig = hmac.new(
        app_secret.encode('utf-8'),
        req.data,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(received_sig, expected_sig)
