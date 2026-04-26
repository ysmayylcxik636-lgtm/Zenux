import telebot
from telebot import types
import sqlite3
import random
from datetime import datetime, timedelta

# --- KONFIGURASIÝA ---
TOKEN = '8622036468:AAGQvYzborOESACkI4lI0yYM79nOCo1hWMk' 
ADMIN_ID = 7280249064 
PAYMENT_NUMBER = "+99371612286" 
CHANNEL_ID = "@zenux_gaming" 

bot = telebot.TeleBot(TOKEN)

# --- DATABASE SETUP ---
def init_db():
    with sqlite3.connect('pazar.db') as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            game TEXT, photo_id TEXT, details TEXT)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, 
            balance INTEGER DEFAULT 0, 
            referred_by INTEGER, 
            last_bonus TEXT, 
            last_daily_gift TEXT, 
            vip_until TEXT,
            spin_count INTEGER DEFAULT 0)''')
        conn.commit()

init_db()

# --- KÖMEKÇI FUNKSIÝALAR ---
def is_vip(user_id):
    try:
        with sqlite3.connect('pazar.db') as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT vip_until FROM users WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if row and row[0]:
                until_date = datetime.strptime(row[0], '%Y-%m-%d %H:%M:%S')
                return datetime.now() < until_date
    except: return False
    return False

def is_subscribed(user_id):
    try:
        status = bot.get_chat_member(CHANNEL_ID, user_id).status
        return status in ['member', 'administrator', 'creator']
    except: return False

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("🛒 Hasap Satyn Almak", "💎 UC Satyn Almak")
    markup.row("💰 Hasap Satmak", "👥 Mugt UC (Referal)")
    markup.row("🎡 Sowgatly Çarh", "🎁 Günlik Bonus")
    markup.row("🏆 Liderler", "🌟 VIP Abuna")
    markup.row("📞 Admin")
    return markup

# --- START ---
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    args = message.text.split()
    with sqlite3.connect('pazar.db') as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        if not cursor.fetchone():
            ref_by = int(args[1]) if len(args) > 1 and args[1].isdigit() and int(args[1]) != user_id else None
            cursor.execute("INSERT INTO users (user_id, balance, referred_by) VALUES (?, ?, ?)", (user_id, 0, ref_by))
            conn.commit()
            if ref_by:
                cursor.execute("UPDATE users SET balance = balance + 3 WHERE user_id = ?", (ref_by,))
                conn.commit()
                try: bot.send_message(ref_by, "🔔 Täze referal goşuldy! +3 bal.")
                except: pass

    if not is_subscribed(user_id):
        m = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("📢 Kanala Goşul", url=f"https://t.me/{CHANNEL_ID[1:]}"))
        m.add(types.InlineKeyboardButton("✅ Barlag", callback_data="check_sub"))
        bot.send_message(user_id, "⚠️ Boty ulanmak üçin kanalymyza goşulyň!", parse_mode="HTML", reply_markup=m)
        return
    bot.send_message(user_id, "Hoş geldiňiz!", reply_markup=main_menu())

# --- CALLBACK HANDLER ---
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    if call.data == "check_sub":
        if is_subscribed(user_id):
            bot.delete_message(call.message.chat.id, call.message.id)
            bot.send_message(call.message.chat.id, "✅ Tassyklanyldy!", reply_markup=main_menu())
        else: bot.answer_callback_query(call.id, "❌ Agza bolmadyňyz!", show_alert=True)
    
    elif call.data.startswith("gift_"):
        gift_type = "60 UC" if call.data == "gift_uc" else "15 TMT"
        bot.send_message(ADMIN_ID, f"🎁 <b>SOWGAT TALEBI!</b>\nID: <code>{user_id}</code>\nSaýlanan: {gift_type}")
        bot.answer_callback_query(call.id, "Sargyt ugradyldy! Admin habarlaşar.", show_alert=True)
        bot.edit_message_text(f"✅ Sargyt kabul edildi ({gift_type}). Admin tassyklansoň balansyňyzdan 120 bal aýrylar.", call.message.chat.id, call.message.id)

# --- MESSAGE HANDLER ---
@bot.message_handler(content_types=['text', 'photo'])
def handle_all(message):
    chat_id = message.chat.id
    
    with sqlite3.connect('pazar.db') as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT balance, last_bonus, last_daily_gift, spin_count FROM users WHERE user_id = ?", (chat_id,))
        user_data = cursor.fetchone()

    # Eger ulanyjy bazada ýok bolsa awtomatiki goş
    if user_data is None:
        with sqlite3.connect('pazar.db') as conn:
            conn.execute("INSERT INTO users (user_id, balance) VALUES (?, 0)", (chat_id,))
        user_data = (0, None, None, 0)

    # --- ADMIN KOMANDALARY ---
    if chat_id == ADMIN_ID and message.text:
        # Bal Goşmak
        if message.text.startswith("/addbal"):
            try:
                _, uid, mukdar = message.text.split()
                with sqlite3.connect('pazar.db') as conn:
                    conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (mukdar, uid))
                bot.reply_to(message, f"✅ ID {uid} +{mukdar} bal.")
            except: bot.reply_to(message, "/addbal ID MUKDAR")
            return

        # VIP Bermek
        elif message.text.startswith("/vip"):
            try:
                _, uid, ay = message.text.split()
                v_date = (datetime.now() + timedelta(days=30*int(ay))).strftime('%Y-%m-%d %H:%M:%S')
                with sqlite3.connect('pazar.db') as conn:
                    conn.execute("UPDATE users SET vip_until = ? WHERE user_id = ?", (v_date, uid))
                bot.send_message(uid, "🌟 VIP Açyldy!")
                bot.reply_to(message, f"✅ ID {uid} VIP berildi.")
            except: pass
            return

        # VIP Aýyrmak (TÄZE!)
        elif message.text.startswith("/unvip"):
            try:
                _, uid = message.text.split()
                with sqlite3.connect('pazar.db') as conn:
                    conn.execute("UPDATE users SET vip_until = NULL WHERE user_id = ?", (uid,))
                bot.send_message(uid, "⚠️ VIP agzalygyňyz bes edildi.")
                bot.reply_to(message, f"✅ ID {uid} VIP aýryldy.")
            except: pass
            return

        # Hasap Goşmak
        elif message.text.startswith(("/addpubg", "/addclash")):
            if message.reply_to_message and message.reply_to_message.photo:
                game = "PUBG" if "pubg" in message.text else "Clash"
                details = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else "Maglumat ýok"
                p_id = message.reply_to_message.photo[-1].file_id
                with sqlite3.connect('pazar.db') as conn:
                    conn.execute("INSERT INTO accounts (game, photo_id, details) VALUES (?, ?, ?)", (game, p_id, details))
                bot.reply_to(message, "✅ Hasap goşuldy!")
            else: bot.reply_to(message, "Surata REPLY edip ýazyň!")
            return

    # --- ULANYJY BÖLÜMLERI ---
    if not is_subscribed(chat_id): return

    if "Çarh" in message.text:
        now = datetime.now()
        today = str(now.date())
        vip = is_vip(chat_id)
        last_date = user_data[1].split()[0] if user_data[1] else ""
        count = user_data[3] if last_date == today else 0
        limit = 3 if vip else 1

        if count >= limit:
            bot.send_message(chat_id, f"⚠️ Limit doldy ({count}/{limit}).\n🌟 VIP bolsanyz günde 3 gezek!")
        else:
            win = random.choice([0, 1, 2, 5, 10])
            new_count = count + 1
            with sqlite3.connect('pazar.db') as conn:
                conn.execute("UPDATE users SET balance = balance + ?, last_bonus = ?, spin_count = ? WHERE user_id = ?", 
                             (win, now.strftime('%Y-%m-%d %H:%M:%S'), new_count, chat_id))
            bot.send_message(chat_id, f"🎰 Netije: {win} bal!\n📊 Bugün: {new_count}/{limit}")

    elif "Referal" in message.text:
        bal = user_data[0]
        link = f"https://t.me/{bot.get_me().username}?start={chat_id}"
        txt = f"💰 Balans: {bal} bal\n🔗 Link: <code>{link}</code>"
        m = types.InlineKeyboardMarkup()
        if bal >= 120:
            m.add(types.InlineKeyboardButton("💎 60 UC", callback_data="gift_uc"),
                  types.InlineKeyboardButton("💸 15 TMT", callback_data="gift_money"))
            txt += "\n\n🎉 120 bala ýetdiňiz! Sowgadyňyzy saýlaň:"
        bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=m)

    elif "Hasap Satyn Almak" in message.text:
        m = types.ReplyKeyboardMarkup(resize_keyboard=True).row("🔫 PUBG", "🏰 Clash", "⬅️ Yza")
        bot.send_message(chat_id, "Oýun saýlaň:", reply_markup=m)

    elif message.text in ["🔫 PUBG", "🏰 Clash"]:
        g = "PUBG" if "PUBG" in message.text else "Clash"
        with sqlite3.connect('pazar.db') as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, photo_id, details FROM accounts WHERE game = ?", (g,))
            rows = cursor.fetchall()
        if not rows: bot.send_message(chat_id, "Hasap ýok.")
        else:
            for r in rows:
                m = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🛍️ Satyn Al", url="https://t.me/zenux_shop"))
                bot.send_photo(chat_id, r[1], caption=f"🆔 ID: {r[0]}\n📄 {r[2]}", reply_markup=m)

    elif "UC Satyn Almak" in message.text:
        bot.send_message(chat_id, "💎 60 UC - 23 TMT\n💎 120 UC - 46 TMT\n💎 325 UC - 110 TMT\nSargyt: @zenux_shop")

    elif "Hasap Satmak" in message.text:
        bot.send_message(chat_id, "💰 Hasabyňyzy satmak üçin @zenux_shop admine ýazyň.")

    elif "Liderler" in message.text:
        with sqlite3.connect('pazar.db') as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, balance FROM users ORDER BY balance DESC LIMIT 10")
            rows = cursor.fetchall()
        txt = "🏆 TOP 10 LIDERLER:\n\n"
        for i, r in enumerate(rows, 1):
            s = "🌟 " if is_vip(r[0]) else "👤 "
            txt += f"{i}. {s}<code>{r[0]}</code> - {r[1]} bal\n"
        bot.send_message(chat_id, txt, parse_mode="HTML")

    elif "VIP Abuna" in message.text:
        bot.send_message(chat_id, f"🌟 VIP ARTYKMAÇLYKLARY:\n- Günde 3 çarh\n- Liderlerde 🌟 belgi\n- Arzanlaşyk\n\nBahasy: 20 TMT\nTöleg: <code>{PAYMENT_NUMBER}</code>", parse_mode="HTML")

    elif "Bonus" in message.text:
        t = str(datetime.now().date())
        if user_data[2] == t: bot.send_message(chat_id, "Ertir gel!")
        else:
            with sqlite3.connect('pazar.db') as conn:
                conn.execute("UPDATE users SET balance = balance + 5, last_daily_gift = ? WHERE user_id = ?", (t, chat_id))
            bot.send_message(chat_id, "✅ +5 Bal!")

    elif "Yza" in message.text:
        bot.send_message(chat_id, "Menýu", reply_markup=main_menu())

    elif "Admin" in message.text:
        bot.send_message(chat_id, "Admin: @zenux_shop")

bot.infinity_polling()
import telebot
from telebot import types
import sqlite3
import random
from datetime import datetime, timedelta
import threading
from flask import Flask
import os

# --- KONFIGURASIÝA ---
TOKEN = '8622036468:AAGQvYzborOESACkI4lI0yYM79nOCo1hWMk' 
ADMIN_ID = 7280249064 
CHANNEL_ID = "@zenux_gaming" 

bot = telebot.TeleBot(TOKEN)
server = Flask(__name__)

@server.route("/")
def webhook():
    return "Bot 24/7 janly!", 200

# --- DATABASE WE BEÝLEKI FUNKSIÝALAR ---
# (Öňki ýazan ähli kodlaryňy şu ýere goşuň...)

def run_web():
    server.run(host="0.0.0.0", port=int(os.environ.get('PORT', 5000)))

if __name__ == "__main__":
    # Web serveri aýry bir akymda (thread) başladýarys
    threading.Thread(target=run_web).start()
    print("Bot Render-de 24/7 işläp başlady!")
    bot.infinity_polling()
    