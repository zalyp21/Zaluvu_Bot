import os
import time
import threading
import psycopg2
import telebot
from flask import Flask
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = "9180246817:AAHQTcbH6Ee6VvWzRX4mSXI5oS9DECZAaPU"
APP_URL = "https://github.io"
DB_URL = "postgresql://neondb_owner:npg_TzdX19fWnRSs@ep-dry-shape-behg8o31-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require"

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

def get_conn():
    return psycopg2.connect(DB_URL)

with get_conn() as conn, conn.cursor() as cur:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            uid TEXT PRIMARY KEY,
            refs INTEGER DEFAULT 0,
            bal INTEGER DEFAULT 0,
            invited_by TEXT
        )
    """)
    conn.commit()

@app.route("/")
def home():
    return "Bot is running 24/7!"

@bot.message_handler(commands=["start"])
def start(msg):
    uid = str(msg.from_user.id)
    args = msg.text.split()

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT refs, bal FROM users WHERE uid = %s", (uid,))
        row = cur.fetchone()

        if row is None:
            invited_by = None
            if len(args) > 1 and args[1].isdigit() and args[1] != uid:
                ref_id = args[1]
                cur.execute("SELECT bal FROM users WHERE uid = %s", (ref_id,))
                ref_row = cur.fetchone()
                if ref_row is not None:
                    invited_by = ref_id
                    new_bal = ref_row[0] + 50
                    cur.execute("UPDATE users SET refs = refs + 1, bal = %s WHERE uid = %s", (new_bal, ref_id))
                    try:
                        bot.send_message(ref_id, f"🎉 По вашей ссылке перешёл друг! Баланс: {new_bal} ₴")
                    except Exception:
                        pass

            cur.execute("INSERT INTO users (uid, refs, bal, invited_by) VALUES (%s, 0, 0, %s)", (uid, invited_by))
            conn.commit()
            refs, bal = 0, 0
        else:
            refs, bal = row[0], row[1]

    personal_url = f"{APP_URL}?id={uid}&bal={bal}&refs={refs}&v={int(time.time())}"
    ref_link = f"https://t.me{uid}"
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🚀 Открыть приложение", web_app=WebAppInfo(url=personal_url)))
    bot.send_message(
        msg.chat.id,
        f"👋 Добро пожаловать!\n"
        f"💰 Баланс: <b>{bal} ₴</b>\n"
        f"👥 Друзей: <b>{refs}</b>\n\n"
        f"🔗 Ваша ссылка для друзей:\n<code>{ref_link}</code>",
        parse_mode="HTML",
        reply_markup=kb
    )

def run_bot():
    bot.polling(none_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
