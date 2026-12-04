import json, os, threading, telebot
from flask import Flask
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = "9180246817:AAHQTcbH6Ee6VvWzRX4mSXI5oS9DECZAaPU"
APP_URL = "https://github.io"
DB_FILE = "users.json"

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is running 24/7!"

def load_db():
    return json.load(open(DB_FILE, encoding="utf-8")) if os.path.exists(DB_FILE) else {}

def save_db(data):
    json.dump(data, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

@bot.message_handler(commands=["start"])
def start(msg):
    db = load_db()
    uid = str(msg.from_user.id)
    args = msg.text.split()

    if uid not in db:
        db[uid] = {"refs": 0, "bal": 0, "invited_by": None}
        if len(args) > 1 and args[1].isdigit() and args[1] != uid:
            ref_id = args[1]
            if ref_id in db:
                db[ref_id]["refs"] += 1
                db[ref_id]["bal"] += 50
                db[uid]["invited_by"] = ref_id
                try:
                    bot.send_message(ref_id, f"🎉 По вашей ссылке перешёл друг! Баланс: {db[ref_id]['bal']} ₴")
                except Exception:
                    pass
        save_db(db)

    user = db[uid]
    personal_url = f"{APP_URL}?id={uid}&bal={user['bal']}&refs={user['refs']}"
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🚀 Открыть приложение", web_app=WebAppInfo(url=personal_url)))
    bot.send_message(msg.chat.id, f"👋 Добро пожаловать!\n💰 Баланс: <b>{user['bal']} ₴</b>\n👥 Друзей: <b>{user['refs']}</b>", parse_mode="HTML", reply_markup=kb)

def run_bot():
    bot.polling(none_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
