# WhatsApp Admin Chatbot — Python Flask + Google Gemini

Aplikasi chatbot WhatsApp berbasis Flask yang terintegrasi dengan **Google Gemini AI**
dan **Meta WhatsApp Business Cloud API**.

---

## 📁 Struktur Project

```
chat bot/
├── app.py                          # Entry point (Flask app factory)
├── config.py                       # Konfigurasi terpusat
├── requirements.txt                # Dependensi Python
├── .env.example                    # Template environment variables
│
├── routes/
│   ├── __init__.py
│   ├── webhook.py                  # Handler webhook WhatsApp (GET + POST)
│   └── admin.py                    # Admin panel & API endpoints
│
├── services/
│   ├── __init__.py
│   ├── gemini_service.py           # Integrasi Google Gemini API
│   └── whatsapp_service.py         # Integrasi WhatsApp Cloud API
│
├── utils/
│   ├── __init__.py
│   ├── logger.py                   # Konfigurasi logging
│   └── helpers.py                  # Fungsi utilitas bersama
│
├── tests/
│   ├── __init__.py
│   ├── test_webhook.py             # Test webhook handler
│   ├── test_gemini_service.py      # Test Gemini service
│   └── test_helpers.py             # Test utility helpers
│
└── logs/                           # Log files (auto-created)
    └── chatbot.log
```

---

## 🚀 Cara Menjalankan

### 1. Clone & Install Dependencies

```bash
cd "c:\mkanan\chat bot"
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Setup Environment Variables

```bash
copy .env.example .env
# Edit .env dengan API key dan token Anda
```

### 3. Jalankan Aplikasi

```bash
python app.py
```

Server berjalan di: `http://localhost:5000`

### 4. Jalankan Tests

```bash
python -m pytest tests/ -v
```

---

## ⚙️ Konfigurasi

Edit file `.env`:

| Variable | Deskripsi |
|---|---|
| `GEMINI_API_KEY` | API key dari [Google AI Studio](https://aistudio.google.com/app/apikey) |
| `WHATSAPP_TOKEN` | Permanent access token dari Meta Business Suite |
| `WHATSAPP_PHONE_ID` | Phone Number ID dari Meta Developer Console |
| `WHATSAPP_VERIFY_TOKEN` | Token verifikasi webhook (bebas diisi sendiri) |
| `ADMIN_USERNAME` | Username untuk admin panel |
| `ADMIN_PASSWORD` | Password untuk admin panel |
| `SYSTEM_PROMPT` | Instruksi kepribadian bot |

---

## 🔗 Endpoint API

| Method | URL | Deskripsi |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/webhook/` | Verifikasi webhook Meta |
| `POST` | `/webhook/` | Terima pesan WhatsApp |
| `GET` | `/admin/` | Dashboard admin (Basic Auth) |
| `POST` | `/admin/send` | Kirim pesan dari admin |
| `GET` | `/admin/sessions` | Lihat semua sesi aktif |
| `POST` | `/admin/sessions/<phone>/reset` | Reset sesi pengguna |
| `POST` | `/admin/sessions/reset-all` | Reset semua sesi |

---

## 💬 Perintah Bot

Pengguna bisa mengirim perintah berikut di WhatsApp:

| Perintah | Fungsi |
|---|---|
| `/help` | Tampilkan menu bantuan |
| `/reset` | Hapus riwayat percakapan |
| `/status` | Cek status bot |

---

## 🌐 Setup Webhook Meta

1. Buka [Meta Developer Console](https://developers.facebook.com/)
2. Pilih App → WhatsApp → Configuration
3. Set **Callback URL**: `https://your-domain.com/webhook/`
4. Set **Verify Token**: sama dengan `WHATSAPP_VERIFY_TOKEN` di `.env`
5. Subscribe events: `messages`

> **Catatan**: URL harus HTTPS. Gunakan [ngrok](https://ngrok.com/) untuk development lokal:
> ```bash
> ngrok http 5000
> ```

---

## 🏭 Production (Gunicorn)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```
