import logging
import asyncio
import sqlite3
import os  # اضافه شد برای خواندن متغیرهای محیطی
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery

# --- تنظیمات ربات (برداشت از محیط سیستم برای امنیت بالا) ---
API_TOKEN = os.getenv('API_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))

# بررسی اینکه آیا توکن درست وارد شده یا خیر
if not API_TOKEN:
    raise ValueError("خطا: API_TOKEN در تنظیمات محیطی یافت نشد! لطفاً در تنظیمات هاست آن را وارد کنید.")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# --- بخش دیتابیس (SQLite) ---
def init_db():
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, balance REAL DEFAULT 0.0)''')
    conn.commit()
    conn.close()

def get_balance(user_id):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else 0.0

def add_user(user_id):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)", (user_id,))
    conn.commit()
    conn.close()

def update_balance(user_id, amount):
    conn = sqlite3.connect('users_data.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

RECEIPT_AMOUNT = 10000 

def get_main_keyboard():
    buttons = [
        [InlineKeyboardButton(text="🛒 خرید سرویس", callback_data="buy_service")],
        [InlineKeyboardButton(text="👤 حساب کاربری", callback_data="profile")],
        [InlineKeyboardButton(text="📜 سرویس‌های من", callback_data="my_services")],
        [InlineKeyboardButton(text="💰 افزایش موجودی", callback_data="add_balance")],
        [InlineKeyboardButton(text="🧪 سرویس تستی", callback_data="test_service")],
        [InlineKeyboardButton(text="🛠 راهنمای اتصال", callback_data="guide")],
        [InlineKeyboardButton(text="📞 پشتیبانی", callback_data="support")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    add_user(message.from_user.id)
    welcome_text = f"سلام {message.from_user.full_name} عزیز! 👋\nبه ربات **TAK VPN** خوش آمدید."
    await message.answer(welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

@dp.callback_query(F.data == "profile")
async def profile_handler(callback: CallbackQuery):
    balance = get_balance(callback.from_user.id)
    text = (
        f"👤 **اطلاعات کاربری**\n\n"
        f"🆔 آیدی: `{callback.from_user.id}`\n"
        f"💰 موجودی: {balance:,.0f} تومان\n"
    )
    await callback.message.edit_text(text, reply_markup=get_main_keyboard(), parse_mode="Markdown")
    await callback.answer()

@dp.message(F.photo)
async def handle_receipt(message: Message):
    add_user(message.from_user.id)
    await message.answer("✅ رسید شما ارسال شد. پس از تایید ادمین، موجودی شما افزایش می‌یابد.")
    
    caption = (
        f"🔔 **درخواست تایید رسید!**\n\n"
        f"👤 کاربر: {message.from_user.full_name}\n"
        f"🆔 آیدی: `{message.from_user.id}`\n"
        f"💵 مبلغ احتمالی: {RECEIPT_AMOUNT:,.0f} تومان"
    )
    
    admin_kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ تایید", callback_data=f"approve_{message.from_user.id}"),
            InlineKeyboardButton(text="❌ رد کردن", callback_data=f"reject_{message.from_user.id}")
        ]
    ])
    
    await bot.send_photo(chat_id=ADMIN_ID, photo=message.photo[-1].file_id, caption=caption, reply_markup=admin_kb, parse_mode="Markdown")

@dp.callback_query(F.data.startswith("approve_"))
async def approve_callback(callback: CallbackQuery):
    try:
        target_user_id = int(callback.data.split("_")[1])
        update_balance(target_user_id, RECEIPT_AMOUNT)
        await callback.message.edit_caption(caption=callback.message.caption + "\n\n✅ **تایید شد.**")
        await bot.send_message(target_user_id, f"🎉 رسید شما تایید شد! مبلغ {RECEIPT_AMOUNT:,.0f} تومان به حساب شما اضافه گردید.")
    except Exception as e:
        logging.error(f"Error in approve: {e}")
    await callback.answer()

@dp.callback_query(F.data.startswith("reject_"))
async def reject_callback(callback: CallbackQuery):
    try:
        target_user_id = int(callback.data.split("_")[1])
        await callback.message.edit_caption(caption=callback.message.caption + "\n\n❌ **رد شد.**")
        await bot.send_message(target_user_id, "❌ متأسفانه رسید شما توسط ادمین رد شد. لطفاً دوباره تلاش کنید.")
    except Exception as e:
        logging.error(f"Error in reject: {e}")
    await callback.answer()

@dp.callback_query(F.data.in_({"buy_service", "my_services", "add_balance", "test_service", "guide", "support"}))
async def dummy_handler(callback: CallbackQuery):
    await callback.answer("این بخش در حال توسعه است. 🛠")

async def main() -> None:
    init_db()
    print("Bot is running... ✅")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot stopped 🛑")
