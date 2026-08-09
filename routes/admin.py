"""
Admin Panel Routes
Provides a simple web-based admin dashboard for managing the chatbot.
Protected by HTTP Basic Auth.
"""

import logging
import time
from functools import wraps
from flask import (
    Blueprint, request, jsonify, render_template_string,
    current_app, Response
)
from services.gemini_service import gemini_service
from services.whatsapp_service import whatsapp_service

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__)


# ── Auth Decorator ─────────────────────────────────────────────────────────────

def require_auth(f):
    """Simple HTTP Basic Auth guard for admin endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        username = current_app.config['ADMIN_USERNAME']
        password = current_app.config['ADMIN_PASSWORD']
        if not auth or auth.username != username or auth.password != password:
            return Response(
                'Authentication required.',
                401,
                {'WWW-Authenticate': 'Basic realm="Admin Panel"'}
            )
        return f(*args, **kwargs)
    return decorated


# ── Admin Dashboard ────────────────────────────────────────────────────────────

ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>WhatsApp Chatbot Admin</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0f0f1a;
            color: #e2e8f0;
            min-height: 100vh;
        }
        header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            padding: 20px 32px;
            border-bottom: 1px solid #2d3748;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        header h1 { font-size: 1.4rem; font-weight: 700; color: #63b3ed; }
        header span { font-size: 0.8rem; color: #68d391; background: #1a4731; padding: 3px 10px; border-radius: 12px; }
        .container { max-width: 1100px; margin: 0 auto; padding: 32px 24px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; margin-bottom: 32px; }
        .card {
            background: #1a1a2e;
            border: 1px solid #2d3748;
            border-radius: 12px;
            padding: 24px;
            transition: border-color 0.2s;
        }
        .card:hover { border-color: #63b3ed; }
        .card h3 { font-size: 0.85rem; color: #718096; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px; }
        .card .value { font-size: 2rem; font-weight: 700; color: #63b3ed; }
        .section { background: #1a1a2e; border: 1px solid #2d3748; border-radius: 12px; padding: 24px; margin-bottom: 24px; }
        .section h2 { font-size: 1.1rem; font-weight: 600; margin-bottom: 20px; color: #e2e8f0; }
        .form-row { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 16px; }
        input, textarea, select {
            background: #0f0f1a;
            border: 1px solid #2d3748;
            color: #e2e8f0;
            padding: 10px 14px;
            border-radius: 8px;
            font-size: 0.9rem;
            outline: none;
            transition: border-color 0.2s;
        }
        input:focus, textarea:focus { border-color: #63b3ed; }
        input[name="to"] { flex: 1; min-width: 200px; }
        textarea { width: 100%; height: 100px; resize: vertical; }
        button {
            background: linear-gradient(135deg, #3182ce, #2b6cb0);
            color: white;
            border: none;
            padding: 10px 22px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.9rem;
            font-weight: 600;
            transition: opacity 0.2s, transform 0.1s;
        }
        button:hover { opacity: 0.85; transform: translateY(-1px); }
        button.danger { background: linear-gradient(135deg, #e53e3e, #c53030); }
        table { width: 100%; border-collapse: collapse; }
        th, td { text-align: left; padding: 12px 16px; border-bottom: 1px solid #2d3748; font-size: 0.88rem; }
        th { color: #718096; font-weight: 600; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.05em; }
        td { color: #e2e8f0; }
        .badge { display: inline-block; padding: 2px 10px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }
        .badge.active { background: #1a4731; color: #68d391; }
        #result { margin-top: 16px; padding: 12px 16px; border-radius: 8px; font-size: 0.85rem; display: none; }
        #result.success { background: #1a4731; color: #68d391; border: 1px solid #276749; }
        #result.error   { background: #3d1818; color: #fc8181; border: 1px solid #822727; }
    </style>
</head>
<body>
<header>
    <h1>🤖 WhatsApp Chatbot Admin</h1>
    <span>● Online</span>
</header>
<div class="container">

    <!-- Stats -->
    <div class="grid">
        <div class="card">
            <h3>Active Sessions</h3>
            <div class="value" id="stat-sessions">{{ session_count }}</div>
        </div>
        <div class="card">
            <h3>Model</h3>
            <div class="value" style="font-size:1.1rem;padding-top:8px">{{ model }}</div>
        </div>
        <div class="card">
            <h3>Uptime</h3>
            <div class="value" style="font-size:1.1rem;padding-top:8px" id="uptime">-</div>
        </div>
    </div>

    <!-- Send Message -->
    <div class="section">
        <h2>📤 Kirim Pesan</h2>
        <div class="form-row">
            <input type="text" id="send-to" name="to" placeholder="No HP (contoh: 628123456789)">
            <select id="send-type">
                <option value="text">Text</option>
                <option value="template">Template</option>
            </select>
        </div>
        <textarea id="send-body" placeholder="Tulis pesan di sini..."></textarea>
        <br><br>
        <button onclick="sendMessage()">Kirim Pesan</button>
        <div id="result"></div>
    </div>

    <!-- Sessions -->
    <div class="section">
        <h2>👥 Active Sessions</h2>
        <table>
            <thead><tr><th>Nomor HP</th><th>Jumlah Pesan</th><th>Terakhir Aktif</th><th>Aksi</th></tr></thead>
            <tbody id="sessions-tbody">
                {% for s in sessions %}
                <tr>
                    <td>{{ s.phone_number }}</td>
                    <td><span class="badge active">{{ s.message_count }} pesan</span></td>
                    <td>{{ s.last_active_str }}</td>
                    <td><button class="danger" onclick="resetSession('{{ s.phone_number }}')">Reset</button></td>
                </tr>
                {% else %}
                <tr><td colspan="4" style="text-align:center;color:#718096">Belum ada sesi aktif</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>

</div>
<script>
    // Uptime counter
    const start = Date.now();
    setInterval(() => {
        const s = Math.floor((Date.now() - start) / 1000);
        const h = String(Math.floor(s / 3600)).padStart(2,'0');
        const m = String(Math.floor((s % 3600) / 60)).padStart(2,'0');
        const sec = String(s % 60).padStart(2,'0');
        document.getElementById('uptime').textContent = h + ':' + m + ':' + sec;
    }, 1000);

    async function sendMessage() {
        const to   = document.getElementById('send-to').value.trim();
        const body = document.getElementById('send-body').value.trim();
        const type = document.getElementById('send-type').value;
        const res  = document.getElementById('result');
        if (!to || !body) { showResult('error', 'Nomor HP dan pesan wajib diisi.'); return; }

        try {
            const r = await fetch('/admin/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ to, message: body, type })
            });
            const data = await r.json();
            if (r.ok) showResult('success', '✅ Pesan berhasil dikirim!');
            else       showResult('error', '❌ ' + (data.error || 'Gagal mengirim pesan.'));
        } catch(e) { showResult('error', '❌ Network error.'); }
    }

    async function resetSession(phone) {
        if (!confirm('Reset sesi untuk ' + phone + '?')) return;
        const r = await fetch('/admin/sessions/' + phone + '/reset', { method: 'POST' });
        if (r.ok) { alert('Sesi berhasil direset.'); location.reload(); }
        else alert('Gagal mereset sesi.');
    }

    function showResult(type, msg) {
        const el = document.getElementById('result');
        el.className = type; el.textContent = msg; el.style.display = 'block';
        setTimeout(() => el.style.display = 'none', 4000);
    }
</script>
</body>
</html>
"""


@admin_bp.route('/', methods=['GET'])
@require_auth
def dashboard():
    """Render the admin dashboard."""
    sessions_raw = gemini_service.get_active_sessions()
    sessions = []
    for s in sessions_raw:
        last_active_dt = time.strftime('%d %b %Y %H:%M', time.localtime(s['last_active']))
        sessions.append({**s, 'last_active_str': last_active_dt})

    return render_template_string(
        ADMIN_TEMPLATE,
        sessions=sessions,
        session_count=len(sessions),
        model=current_app.config.get('GEMINI_MODEL', 'N/A'),
    )


# ── Admin API Endpoints ────────────────────────────────────────────────────────

@admin_bp.route('/send', methods=['POST'])
@require_auth
def send_message():
    """Send a WhatsApp message from the admin panel."""
    data    = request.get_json(silent=True) or {}
    to      = data.get('to', '').strip()
    message = data.get('message', '').strip()
    msg_type = data.get('type', 'text')

    if not to or not message:
        return jsonify({'error': 'to and message are required'}), 400

    if msg_type == 'text':
        result = whatsapp_service.send_text(to, message)
    elif msg_type == 'template':
        result = whatsapp_service.send_template(to, message)
    else:
        return jsonify({'error': 'Invalid message type'}), 400

    if result:
        logger.info("Admin sent %s message to %s", msg_type, to)
        return jsonify({'status': 'sent', 'result': result}), 200

    return jsonify({'error': 'Failed to send message via WhatsApp API'}), 500


@admin_bp.route('/sessions', methods=['GET'])
@require_auth
def list_sessions():
    """Return all active conversation sessions as JSON."""
    sessions = gemini_service.get_active_sessions()
    return jsonify({'sessions': sessions, 'count': len(sessions)}), 200


@admin_bp.route('/sessions/<phone_number>/reset', methods=['POST'])
@require_auth
def reset_session(phone_number: str):
    """Reset conversation history for a specific user."""
    success = gemini_service.reset_session(phone_number)
    if success:
        return jsonify({'status': 'reset', 'phone_number': phone_number}), 200
    return jsonify({'error': 'Session not found'}), 404


@admin_bp.route('/sessions/reset-all', methods=['POST'])
@require_auth
def reset_all_sessions():
    """Reset ALL active conversation sessions."""
    sessions = gemini_service.get_active_sessions()
    for s in sessions:
        gemini_service.reset_session(s['phone_number'])
    logger.info("All sessions reset by admin.")
    return jsonify({'status': 'all_reset', 'count': len(sessions)}), 200
