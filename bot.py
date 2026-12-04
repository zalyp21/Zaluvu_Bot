import os
import threading
import psycopg2
import telebot
from flask import Flask, request, Response
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = "9180246817:AAHQTcbH6Ee6VvWzRX4mSXI5oS9DECZAaPU"
RENDER_URL = "https://onrender.com"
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
    uid = request.args.get("id", "")
    refs, bal = 0, 0
    if uid:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT refs, bal FROM users WHERE uid = %s", (uid,))
            row = cur.fetchone()
            if row:
                refs, bal = row[0], row[1]

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()
    
    inject = f"<script>window.USER_DATA = {{id: '{uid}', bal: {bal}, refs: {refs}}};</script>"
    html = html.replace("</head>", inject + "</head>")
    return Response(html, mimetype="text/html")

@bot.message_handler(commands=["start"])
def start(msg):
    uid = str(msg.from_user.id)
    parts = msg.text.split()
    ref_param = parts[1].replace("ref_", "") if len(parts) > 1 else ""

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT refs, bal, invited_by FROM users WHERE uid = %s", (uid,))
        row = cur.fetchone()

        if row is None:
            cur.execute("INSERT INTO users (uid, refs, bal, invited_by) VALUES (%s, 0, 0, NULL)", (uid,))
            conn.commit()
            refs, bal, invited_by = 0, 0, None
        else:
            refs, bal, invited_by = row[0], row[1], row[2]

        if ref_param.isdigit() and ref_param != uid and invited_by is None:
            cur.execute("SELECT bal FROM users WHERE uid = %s", (ref_param,))
            ref_row = cur.fetchone()
            if ref_row is None:
                cur.execute("INSERT INTO users (uid, refs, bal, invited_by) VALUES (%s, 1, 50, NULL)", (ref_param,))
                new_bal = 50
            else:
                new_bal = ref_row[0] + 50
                cur.execute("UPDATE users SET refs = refs + 1, bal = %s WHERE uid = %s", (new_bal, ref_param))
            
            cur.execute("UPDATE users SET invited_by = %s WHERE uid = %s", (ref_param, uid))
            conn.commit()
            try:
                bot.send_message(ref_param, f"🎉 По вашей ссылке перешёл друг! Баланс: {new_bal} ₴")
            except Exception:
                pass

    app_link = f"{RENDER_URL}/?id={uid}"
    ref_link = f"https://t.me{uid}"
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🚀 Открыть приложение", web_app=WebAppInfo(url=app_link)))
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
    bot.remove_webhook()
    bot.polling(none_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
