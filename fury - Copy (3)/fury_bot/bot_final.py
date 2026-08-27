import asyncio
import logging
import os
import uuid
import yt_dlp
from aiogram import Bot, Dispatcher, Router, types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile

# ================== الإعدادات (CONFIG) ==================
BOT_TOKEN = "8655735181:AAFzIiOzvct4liY05Tjd8aKNOfKP1-IZirg"
REQUIRED_CHANNELS = ["@channel1", "@channel2"] # استبدلها بقنواتك الحقيقية
ADMIN_ID = 123456789
DOWNLOAD_PATH = "downloads/"

# إعدادات yt-dlp المتقدمة لتجاوز الحظر
def get_ydl_opts(mode='video'):
    opts = {
        'quiet': True,
        'no_warnings': True,
        'cookiefile': 'cookies.txt' if os.path.exists('cookies.txt') else None,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
        'outtmpl': f'{DOWNLOAD_PATH}%(title)s.%(ext)s',
    }
    if mode == 'audio':
        opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        opts.update({
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
        })
    return opts

# ================== الأدوات المساعدة (UTILS) ==================
url_storage = {}

async def check_subscription(bot, user_id):
    for channel in REQUIRED_CHANNELS:
        try:
            member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
            if member.status == 'left':
                return False
        except Exception:
            return False
    return True

async def get_video_info(url):
    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL(get_ydl_opts()) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=False))
            return {
                'title': info.get('title', 'بدون عنوان'),
                'duration': info.get('duration'),
                'thumbnail': info.get('thumbnail'),
            }
    except Exception as e:
        print(f"Error fetching info: {e}")
        return None

async def download_media(url, mode='video'):
    if not os.path.exists(DOWNLOAD_PATH):
        os.makedirs(DOWNLOAD_PATH)
    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL(get_ydl_opts(mode)) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
            filename = ydl.prepare_filename(info)
            if mode == 'audio':
                filename = os.path.splitext(filename)[0] + '.mp3'
            return filename
    except Exception as e:
        print(f"Download error: {e}")
        return None

# ================== المعالجات (HANDLERS) ==================
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: types.Message, bot: Bot):
    is_subscribed = await check_subscription(bot, message.from_user.id)
    if not is_subscribed:
        builder = InlineKeyboardBuilder()
        for channel in REQUIRED_CHANNELS:
            builder.row(types.InlineKeyboardButton(text="اشترك هنا ✅", url=f"https://t.me/{channel.replace('@', '')}"))
        builder.row(types.InlineKeyboardButton(text="تحقق من الاشتراك 🔄", callback_data="verify_sub"))
        await message.answer("⚠️ **أهلاً بك في نظام التحميل الفاخر!**\n\nيرجى الاشتراك في القنوات الداعمة أولاً.", reply_markup=builder.as_markup(), parse_mode="Markdown")
        return

    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="📥 تحميل رابط", callback_data="menu_download"),
        types.InlineKeyboardButton(text="🔍 بحث سريع", callback_data="menu_search")
    )
    builder.row(
        types.InlineKeyboardButton(text="⚙️ الإعدادات", callback_data="menu_settings"),
        types.InlineKeyboardButton(text="ℹ️ معلومات", callback_data="menu_info")
    )
    await message.answer("🚀 **مرحباً بك في قمرة قيادة بوت التحميل الفائق!**\n\nأنت الآن تتحكم في أقوى محرك تحميل على تلغرام.", reply_markup=builder.as_markup(), parse_mode="Markdown")

@dp.callback_query(F.data == "verify_sub")
async def verify_sub(callback: types.CallbackQuery, bot: Bot):
    if await check_subscription(bot, callback.from_user.id):
        await callback.answer("✅ تم التحقق!")
        await cmd_start(callback.message, bot)
        await callback.message.delete()
    else:
        await callback.answer("❌ لم تشترك بعد!", show_alert=True)

@dp.callback_query(F.data == "menu_download")
async def download_menu(callback: types.CallbackQuery):
    await callback.message.answer("🔗 **أرسل لي رابط الفيديو الآن:**", parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "menu_search")
async def search_menu(callback: types.CallbackQuery):
    await callback.message.answer("🔍 **أدخل اسم الأغنية أو الفيديو للبحث عنه في يوتيوب:**", parse_mode="Markdown")
    await callback.answer()

@dp.message(F.text.contains("http"))
async def handle_link(message: types.Message, bot: Bot):
    url = message.text
    waiting = await message.answer("🔍 **جاري فحص الرابط...**", parse_mode="Markdown")
    info = await get_video_info(url)
    if not info:
        await waiting.edit_text("❌ **الرابط غير مدعوم أو الفيديو غير موجود.**", parse_mode="Markdown")
        return
    
    url_id = str(uuid.uuid4())[:8]
    url_storage[url_id] = url
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="📹 فيديو", callback_data=f"dl_video|{url_id}"),
        types.InlineKeyboardButton(text="🎧 صوت", callback_data=f"dl_audio|{url_id}")
    )
    await waiting.edit_text(f"✅ **وجدت المقطع!**\n\n📝 {info['title']}\n⏱ {info['duration']} ثانية", reply_markup=builder.as_markup(), parse_mode="Markdown")

@dp.message(F.text & ~F.text.contains("http"))
async def handle_search(message: types.Message, bot: Bot):
    query = message.text
    waiting = await message.answer(f"🔎 **بحث عن: {query}...**", parse_mode="Markdown")
    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'extract_flat': 'in_playlist'}) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(f"ytsearch5:{query}", download=False))
            results = info.get('entries', [])
            if not results:
                await waiting.edit_text("❌ لا نتائج.")
                return
            
            builder = InlineKeyboardBuilder()
            text = "🎯 **أفضل النتائج:**\n\n"
            for i, res in enumerate(results, 1):
                text += f"{i}. {res['title']}\n"
                builder.row(types.InlineKeyboardButton(text=f"📥 تحميل {i}", callback_data=f"dl_video|{res['id']}")) # This needs to be handled differently because res['id'] is not in url_storage
                # Correcting search callback:
                url = f"https://www.youtube.com/watch?v={res['id']}"
                url_id = str(uuid.uuid4())[:8]
                url_storage[url_id] = url
                # Overwrite the button with correct url_id
                builder.row(types.InlineKeyboardButton(text=f"📥 تحميل {i}", callback_data=f"dl_video|{url_id}"))
            
            # We need to clear previous rows to avoid duplicates in this loop
            builder = InlineKeyboardBuilder()
            text = "🎯 **أفضل النتائج:**\n\n"
            for i, res in enumerate(results, 1):
                text += f"{i}. {res['title']}\n"
                url = f"https://www.youtube.com/watch?v={res['id']}"
                url_id = str(uuid.uuid4())[:8]
                url_storage[url_id] = url
                builder.row(types.InlineKeyboardButton(text=f"📥 تحميل {i}", callback_data=f"dl_video|{url_id}"))

            await waiting.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    except Exception as e:
        await waiting.edit_text(f"❌ خطأ في البحث: {e}")

@dp.callback_query(F.data.startswith("dl_"))
async def process_dl(callback: types.CallbackQuery, bot: Bot):
    action, url_id = callback.data.split("|")
    url = url_storage.get(url_id)
    if not url:
        await callback.answer("❌ الرابط منتهي الصلاحية.")
        return
    
    mode = 'video' if action == "dl_video" else 'audio'
    await callback.answer("🚀 جاري المعالجة...")
    status = await callback.message.answer("⏳ **جاري التحميل...**", parse_mode="Markdown")
    
    file_path = await download_media(url, mode=mode)
    if file_path and os.path.exists(file_path):
        try:
            if mode == 'video':
                await bot.send_video(callback.message.chat.id, FSInputFile(file_path), caption="✨ بواسطة بوت الفخامة!")
            else:
                await bot.send_audio(callback.message.chat.id, FSInputFile(file_path), caption="🎧 صوت نقي")
            await status.delete()
        except Exception as e:
            await status.edit_text(f"❌ خطأ في الإرسال: {e}")
        finally:
            try: os.remove(file_path)
            except: pass
    else:
        await status.edit_text("❌ فشل التحميل.")

# ================== التشغيل (MAIN) ==================
async def main():
    bot = Bot(token=BOT_TOKEN)
    logging.basicConfig(level=logging.INFO)
    logging.info("🚀 بوت الفخامة (النسخة المدمجة) يعمل الآن!")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
