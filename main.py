
import os
import logging
import asyncio
from groq import Groq
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GROQ_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

client = Groq(api_key=GROQ_KEY)
histories = {}

SYSTEM = """
Kamu adalah ramzGood, asisten AI serbaguna.
Jawab dengan ramah, cerdas, dan gunakan bahasa Indonesia.
Pahami kebutuhan pengguna dan tanyakan kembali jika informasi kurang jelas.
Jangan mengarang fakta.
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Halo! Saya ramzGood AI. Silakan tanyakan apa saja."
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    histories.pop(update.effective_user.id, None)
    await update.message.reply_text("Percakapan berhasil direset!")

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    history = histories.setdefault(uid, [])
    history.append({"role": "user", "content": update.message.text})
    history[:] = history[-12:]

    await update.message.chat.send_action("typing")

    try:
        def ask():
            return client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    *history
                ],
                temperature=0.7,
                max_tokens=900
            )

        result = await asyncio.to_thread(ask)
        reply = result.choices[0].message.content
        history.append({"role": "assistant", "content": reply})
        history[:] = history[-12:]

        for i in range(0, len(reply), 4000):
            await update.message.reply_text(reply[i:i+4000])

    except Exception:
        logging.exception("AI error")
        await update.message.reply_text(
            "Maaf, AI sedang bermasalah atau kuota API habis."
        )

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, chat)
    )
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
