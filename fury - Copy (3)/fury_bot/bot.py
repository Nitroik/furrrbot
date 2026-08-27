import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from handlers import start, downloader, search

# إعداد السجلات (Logging) لمراقبة أداء البوت وأي أخطاء تحدث
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

async def main():
    # إنشاء كائن البوت
    bot = Bot(token=BOT_TOKEN)
    
    # إنشاء الموزع (Dispatcher) الذي يدير الرسائل
    dp = Dispatcher()

    # ربط جميع الـ Routers (المعالجات) التي برمجناها
    dp.include_router(start.router)
    dp.include_router(downloader.router)
    dp.include_router(search.router)

    logging.info("🚀 بوت الفخامة يعمل الآن... قمرة القيادة جاهزة!")
    
    # بدء تشغيل البوت (Polling)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("👋 تم إيقاف البوت.")
