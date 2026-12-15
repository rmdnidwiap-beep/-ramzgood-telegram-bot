import os
import logging
from flask import Flask, request
import requests
from groq import Groq

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
PUBLIC_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "ramzgood-secret")
MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

app = Flask(__name__)
ai = Groq(api_key=GROQ_API_KEY)
histories = {}

def telegram(method, payload):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    r = requests.post(url, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()

def answer(chat_id, user_id, text):
    history = histories.setdefault(user_id, [])
    history.append({"role": "user", "content": text})
    history[:] = history[-12:]
    try:
        result = ai.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content":
                 "Kamu adalah ramzGood, asisten AI Telegram yang ramah, cerdas, "
                 "sopan, dan selalu menjawab dalam bahasa Indonesia kecuali diminta lain. "
                 "Pahami maksud pengguna. Jika informasi penting belum jelas, tanyakan "
                 "satu pertanyaan lanjutan yang paling relevan. Jangan mengarang fakta."},
                *history
            ],
            temperature=0.7,
            max_tokens=900
        )
        reply = result.choices[0].message.content or "Maaf, saya belum bisa menjawab."
        history.append({"role": "assistant", "content": reply})
        history[:] = history[-12:]
    except Exception:
        logging.exception("AI request failed")
        reply = "Maaf, layanan AI sedang bermasalah atau kuotanya habis. Coba lagi nanti."
    telegram("sendMessage", {"chat_id": chat_id, "text": reply})

@app.get("/")
def home():
    return "ramzGood AI Telegram Bot aktif.", 200

@app.post("/webhook")
def webhook():
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        return "unauthorized", 403
    update = request.get_json(silent=True) or {}
    msg = update.get("message") or update.get("edited_message")
    if not msg or not msg.get("text"):
        return "ok", 200
    chat_id = msg["chat"]["id"]
    user_id = msg["from"]["id"]
    text = msg["text"].strip()
    if text == "/start":
        telegram("sendMessage", {"chat_id": chat_id, "text":
            "Halo! Saya ramzGood, asisten AI kamu. Silakan tanyakan apa saja."})
    elif text == "/reset":
        histories.pop(user_id, None)
        telegram("sendMessage", {"chat_id": chat_id, "text":
            "Konteks percakapan sudah direset. Kita mulai dari awal!"})
    else:
        answer(chat_id, user_id, text)
    return "ok", 200

@app.get("/set-webhook")
def set_webhook():
    result = telegram("setWebhook", {
        "url": PUBLIC_URL + "/webhook",
        "secret_token": WEBHOOK_SECRET
    })
    return result, 200
