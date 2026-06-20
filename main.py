import telebot
import sqlite3
import os
from flask import Flask, request

# ---- TO'G'RI MA'LUMOTLARINGIZ ----
API_TOKEN = '8765410735:AAFY-ZREQB3Mxkeqxh0k9rUc1wNlKTLRZnc'
ADMIN_ID = 1997056990
BOT_USERNAME = 'VirtulaNomerRobot'

bot = telebot.TeleBot(API_TOKEN, threaded=False)
app = Flask(__name__)

DB_PATH = 'yangi_smm_bot.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY, 
                        balance INTEGER DEFAULT 0, 
                        referals INTEGER DEFAULT 0)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS referals_log (
                        user_id INTEGER, 
                        ref_by INTEGER, 
                        PRIMARY KEY (user_id, ref_by))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS channels (
                        channel_username TEXT PRIMARY KEY)''')
    conn.commit()
    conn.close()

try:
    init_db()
except:
    pass

def get_main_keyboard(user_id):
    markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(telebot.types.KeyboardButton("💵 Pul ishlash"), telebot.types.KeyboardButton("📱 Kabinet"))
    markup.row(telebot.types.KeyboardButton("📄 Qo‘llanma"), telebot.types.KeyboardButton("📨 Bog‘lanish"))
    if int(user_id) == int(ADMIN_ID):
        markup.row(telebot.types.KeyboardButton("🗄 Boshqarish (Admin)"))
    return markup

def check_sub(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT channel_username FROM channels")
    channels = cursor.fetchall()
    conn.close()
    
    if not channels:
        return True
        
    markup = telebot.types.InlineKeyboardMarkup()
    not_subbed = False
    
    for ch in channels:
        ch_name = ch[0].replace("@", "").strip()
        try:
            member = bot.get_chat_member(f"@{ch_name}", user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                not_subbed = True
                markup.add(telebot.types.InlineKeyboardButton(text=f"📢 Kanalga a'zo bo'lish", url=f"https://t.me/{ch_name}"))
        except:
            pass
            
    if not_subbed:
        markup.add(telebot.types.InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub_again"))
        bot.send_message(user_id, "🔐 <b>Botdan foydalanish uchun homiy kanallarga a'zo bo'lishingiz shart:</b>", parse_mode="HTML", reply_markup=markup)
        return False
    return True

@bot.message_handler(commands=['start'])
def start_cmd(message):
    user_id = message.from_user.id
    text = message.text
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    
    if len(text.split()) > 1:
        ref_by = text.split()[1]
        if ref_by.isdigit() and int(ref_by) != user_id:
            ref_by = int(ref_by)
            cursor.execute("SELECT 1 FROM referals_log WHERE user_id=?", (user_id,))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO referals_log (user_id, ref_by) VALUES (?, ?)", (user_id, ref_by))
                cursor.execute("UPDATE users SET balance = balance + 500, referals = referals + 1 WHERE user_id = ?", (ref_by,))
                conn.commit()
                try:
                    bot.send_message(ref_by, "<b>🔗 Sizda yangi taklif bor! Balansingizga 500 so'm qo'shildi.</b>", parse_mode="HTML")
                except:
                    pass
    conn.close()
    
    if check_sub(user_id):
        bot.send_message(user_id, f"🚀 <b>@{BOT_USERNAME}</b> botiga xush kelibsiz!\nQuyidagi menyulardan foydalaning:", parse_mode="HTML", reply_markup=get_main_keyboard(user_id))

@bot.callback_query_handler(func=lambda call: call.data == "check_sub_again")
def check_again(call):
    user_id = call.message.chat.id
    bot.delete_message(user_id, call.message.message_id)
    if check_sub(user_id):
        bot.send_message(user_id, "🚀 Rahmat! Obuna tasdiqlandi. Botdan foydalanishingiz mumkin:", reply_markup=get_main_keyboard(user_id))

@bot.message_handler(func=lambda message: message.text == "📱 Kabinet")
def cabinet_btn(message):
    user_id = message.from_user.id
    if not check_sub(user_id): return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT balance, referals FROM users WHERE user_id=?", (user_id,))
    data = cursor.fetchone()
    conn.close()
    
    balans = data[0] if data else 0
    ref_soni = data[1] if data else 0
        
    markup = telebot.types.InlineKeyboardMarkup()
    markup.row(telebot.types.InlineKeyboardButton("➕ Pul kiritish", callback_data="pul_kir"), telebot.types.InlineKeyboardButton("📞 Raqam olish", callback_data="raqam_ol"))
    bot.send_message(user_id, f"<b>🗄 Kabinetingiz:</b>\n\n<i>💵 Balansingiz:</i> <b>{balans} so‘m</b>\n<i>👥 Takliflaringiz:</i> <b>{ref_soni} ta</b>", parse_mode="HTML", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "💵 Pul ishlash")
def earn_btn(message):
    user_id = message.from_user.id
    if not check_sub(user_id): return
    
    link = f"https://t.me/{BOT_USERNAME}?start={user_id}"
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(telebot.types.InlineKeyboardButton("↗️ Do'stlarga ulashish", url=f"https://t.me/share/url?url={link}"))
    bot.send_message(user_id, f"<b>💵 Pul ishlash bo'limi:</b>\n\nHar bir taklif qilgan do'stingiz uchun <b>500 so'm</b> olasiz!\n\n<b>Sizning referal havolangiz:</b>\n{link}", parse_mode="HTML", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "📄 Qo‘llanma")
def guide_btn(message):
    if not check_sub(message.from_user.id): return
    bot.send_message(message.chat.id, "<b>📄 Botdan foydalanish qo'llanmasi:</b>\n\n1. Balansni to'ldiring.\n2. Raqam olish tugmasini bosing.\n3. Kerakli davlat va xizmatni tanlang.", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "📨 Bog‘lanish")
def contact_btn(message):
    if not check_sub(message.from_user.id): return
    bot.send_message(message.chat.id, "<b>📨 Muammolar yuzaga kelsa, adminga murojaat qiling:</b>\n\nAdmin: @NftGiftAnonim", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "🗄 Boshqarish (Admin)" and int(message.from_user.id) == int(ADMIN_ID))
def admin_panel(message):
    markup = telebot.types.InlineKeyboardMarkup()
    markup.row(telebot.types.InlineKeyboardButton("➕ Kanal qo'shish", callback_data="add_channel"), telebot.types.InlineKeyboardButton("❌ Kanalni o'chirish", callback_data="del_channel"))
    markup.row(telebot.types.InlineKeyboardButton("📋 Kanallar ro'yxati", callback_data="list_channels"))
    bot.send_message(ADMIN_ID, "<b>🗄 Admin boshqaruv paneli:</b>", parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data in ["add_channel", "del_channel", "list_channels"])
def admin_calls(call):
    if int(call.from_user.id) != int(ADMIN_ID): return
    
    if call.data == "list_channels":
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT channel_username FROM channels")
        channels = cursor.fetchall()
        conn.close()
        text = "<b>📋 Majburiy obuna kanallari:</b>\n\n"
        if channels:
            for i, ch in enumerate(channels, 1):
                text += f"{i}. {ch[0]}\n"
        else:
            text += "Hozircha hech qanday kanal qo'shilmagan."
        bot.send_message(ADMIN_ID, text, parse_mode="HTML")
        
    elif call.data == "add_channel":
        msg = bot.send_message(ADMIN_ID, "Kanalning usernamesini yuboring (Masalan: @kanal_nomi):")
        bot.register_next_step_handler(msg, save_channel)
        
    elif call.data == "del_channel":
        msg = bot.send_message(ADMIN_ID, "O'chirmoqchi bo'lgan kanal usernamesini kiriting (Masalan: @kanal_nomi):")
        bot.register_next_step_handler(msg, delete_channel)

def save_channel(message):
    if int(message.from_user.id) != int(ADMIN_ID): return
    ch_username = message.text.strip()
    if "@" in ch_username:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO channels (channel_username) VALUES (?)", (ch_username,))
        conn.commit()
        conn.close()
        bot.send_message(ADMIN_ID, f"✅ {ch_username} kanali qo'shildi!")
    else:
        bot.send_message(ADMIN_ID, "❌ Xato! Boshida @ belgisi bo'lishi shart.")

def delete_channel(message):
    if int(message.from_user.id) != int(ADMIN_ID): return
    ch_username = message.text.strip()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM channels WHERE channel_username=?", (ch_username,))
    conn.commit()
    conn.close()
    bot.send_message(ADMIN_ID, f"🗑 {ch_username} olib tashlandi.")

@app.route('/' + API_TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route("/")
def webhook():
    return "<h1>Bot faol!</h1>", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
  
