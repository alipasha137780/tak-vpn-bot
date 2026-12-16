import os
import sqlite3
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# --- تنظیمات ربات (خواندن از متغیرهای محیطی برای امنیت) ---
API_TOKEN = os.getenv('API_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))

if not API_TOKEN:
    raise ValueError("خطا: API_TOKEN در تنظیمات محیطی یافت نشد!")

bot = telebot.TeleBot(API_TOKEN)
RECEIPT_AMOUNT = 10000

# --- بخش دیتابیس (SQLite) ---
def init_db():
    conn = sqlite3.connect('users_data.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, balance REAL DEFAULT 0.0)''')
    conn.commit()
    conn.close()

def get_balance(user_id):
    conn = sqlite3.connect('users_data.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else 0.0

def add_user(user_id):
    conn = sqlite3.connect('users_data.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)", (user_id,))
    conn.commit()
    conn.close()

def update_balance(user_id, amount):
    conn = sqlite3.connect('users_data.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def get_main_keyboard():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🛒 خرید سرویس", callback_data="buy_service"))
    markup.add(InlineKeyboardButton("👤 حساب کاربری", callback_data="profile"))
    markup.add(InlineKeyboardButton("📜 سرویس‌های من", callback_data="my_services"))
    markup.add(InlineKeyboardButton("💰 افزایش موجودی", callback_data="add_balance"))
    markup.add(InlineKeyboardButton("🧪 سرویس تستی", callback_data="test_service"))
    markup.add(InlineKeyboardButton("🛠 راهنمای اتصال", callback_data="guide"))
    markup.add(InlineKeyboardButton("📞 پشتیبانی", callback_data="support"))
    return markup

@bot.message_handler(commands=['start'])
def command_start(message):
    add_user(message.from_user.id)
    welcome_text = f"سلام {message.from_user.first_name} عزیز! 👋\nبه ربات **TAK VPN** خوش آمدید."
    bot.send_message(message.chat.id, welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data == "profile")
def profile_handler(call):
    balance = get_balance(call.from_user.id)
    text = (
        f"👤 **اطلاعات کاربری**\n\n"
        f"🆔 آیدی: `{call.from_user.id}`\n"
        f"💰 موجودی: {balance:,.0f} تومان\n"
    )
    bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=get_main_keyboard(), parse_mode="Markdown")
    bot.answer_callback_query(call.id)

@bot.message_handler(content_types=['photo'])
def handle_receipt(message):
    add_user(message.from_user.id)
    bot.reply_to(message, "✅ رسید شما ارسال شد. پس از تایید ادمین، موجودی شما افزایش می‌یابد.")
    
    caption = (
        f"🔔 **درخواست تایید رسید!**\n\n"
        f"👤 کاربر: {message.from_user.full_name}\n"
        f"🆔 آیدی: `{message.from_user.id}`\n"
        f"💵 مبلغ احتمالی: {RECEIPT_AMOUNT:,.0f} تومان"
    )
    
    admin_kb = InlineKeyboardMarkup()
    admin_kb.add(
        InlineKeyboardButton("✅ تایید", callback_data=f"approve_{message.from_user.id}"),
        InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_{message.from_user.id}")
    )
    
    photo_id = message.photo[-1].file_id
    bot.send_photo(chat_id=ADMIN_ID, photo=photo_id, caption=caption, reply_markup=admin_kb, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_") or call.data.startswith("reject_"))
def admin_action(call):
    data_parts = call.data.split("_")
    action = data_parts[0]
    target_user_id = int(data_parts[1])
    
    if action == "approve":
        update_balance(target_user_id, RECEIPT_AMOUNT)
        try:
            bot.edit_message_caption(chat_id=call.message.chat.id, message_id=call.message.message_id, caption=call.message.caption + "\n\n✅ **تایید شد.**", parse_mode="Markdown")
        except Exception:
            pass
        bot.send_message(target_user_id, f"🎉 رسید شما تایید شد! مبلغ {RECEIPT_AMOUNT:,.0f} تومان به حساب شما اضافه گردید.")
    elif action == "reject":
        try:
            bot.edit_message_caption(chat_id=call.message.chat.id, message_id=call.message.message_id, caption=call.message.caption + "\n\n❌ **رد شد.**", parse_mode="Markdown")
        except Exception:
            pass
        bot.send_message(target_user_id, "❌ متأسفانه رسید شما توسط ادمین رد شد. لطفاً دوباره تلاش کنید.")
    
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data in {"buy_service", "my_services", "add_balance", "test_service", "guide", "support"})
def dummy_handler(call):
    bot.answer_callback_query(call.id, "این بخش در حال توسعه است. 🛠", show_alert=True)

if __name__ == "__main__":
    init_db()
    print("Bot is running with PyTelegramBotAPI... ✅")
    bot.infinity_polling()
