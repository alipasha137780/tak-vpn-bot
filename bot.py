import asyncio
import os
from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiohttp import web

# --- تنظیمات امنیتی (حتما در Render وارد کنید) ---
API_TOKEN = os.environ.get("API_TOKEN")
ADMIN_ID = os.environ.get("ADMIN_ID")

# --- بخش قلب تپنده برای جلوگیری از خاموش شدن توسط Render ---
async def handle_ping(request):
    return web.Response(text="Bot is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    # رندر معمولا از پورت 10000 استفاده می‌کند
    site = web.TCPSite(runner, '0.0.0.0', 10000)
    await site.start()
    print("Web server started on port 10000")

# --- ساختار اصلی ربات شما ---
dp = Dispatcher()

# در اینجا تمام دستورات قبلی خود را (مثل handlerها) اضافه کنید
# من فعلا یک دستور ساده برای تست قرار می‌دهم

@dp.message()
async def test_message(message: types.Message):
    await message.answer("ربات با موفقیت فعال شد و در حال اجراست! ✅")

async def main():
    if not API_TOKEN:
        print("خطا: API_TOKEN در محیط سیستم یافت نشد!")
        return

    bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    
    # شروع وب‌سرور برای زنده نگه داشتن ربات
    await start_web_server()
    
    # شروع پولینگ ربات
    print("Starting bot polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
