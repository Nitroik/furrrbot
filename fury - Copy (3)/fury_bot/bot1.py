import os
import asyncio
import sys
import re
import json
import urllib.request
import urllib.parse
# For audio extraction
try:
    from moviepy import VideoFileClip
    MOVIEPY_AVAILABLE = True
except ImportError:
    MOVIEPY_AVAILABLE = False
    VideoFileClip = None

# Ensure there's an event loop for the current thread before importing Pyrogram
try:
    asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

# Try to use nest_asyncio to fix nested event loop issues
try:
    import nest_asyncio
    nest_asyncio.apply()
except ImportError:
    pass  # nest_asyncio not installed, continue without it

from hydrogram import Client, filters
from hydrogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from yt_dlp import YoutubeDL

# --- إعدادات البوت (استبدل هذه البيانات ببياناتك الخاصة) ---
API_ID = 35389177        # ضع هنا الـ API ID الخاص بك
API_HASH = "ee8bd05182a35d8a84243ce05282a0c7"  # ضع هنا الـ API Hash الخاص بك
BOT_TOKEN = "8655735181:AAFzIiOzvct4liY05Tjd8aKNOfKP1-IZirg"  # ضع هنا التوكن الخاص بالبوت من BotFather

# القنوات الإجبارية للاشتراك (يمكن إضافة عدد غير limitado)
# التنسيق الصحيح: {"username": "اسم_المستخدم_بدون_@", "title": "عنوان_القناة_المظهر"}
# ملاحظة: البوت يحتاج إلى أن يكون إداريًا في القناة لاستخدام get_chat_member للتحقق من الاشتراك
REQUIRED_CHANNELS = [
    {"username": "IQFURY", "title": "Fury"},
    {"username": "IQFURY1", "title": "Fury - عسكرية"},
    {"username": "IQFURY2", "title": "Fury - أَدَب"},
    {"username": "IQFURY3", "title": "Fury - memes"},
    # أضف قنوات إضافية هنا بالتنسيق: {"username": "channel_username", "title": "اسم القناة"}
]

print("Initializing bot...")
print(f"API_ID: {API_ID}")
print(f"API_HASH: {API_HASH[:10]}...")
print(f"BOT_TOKEN: {BOT_TOKEN[:20]}...")
print(f"Required channels: {len(REQUIRED_CHANNELS)} channel(s)")

app = Client("video_downloader_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

# مجلد مؤقت لحفظ الفيديوهات قبل إرسالها
DOWNLOAD_DIR = "./downloads"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

print("Bot initialized successfully")

# Temporary storage for pending URL verification
pending = {}

# Temporary storage for pending search queries (when user not subscribed)
pending_search = {}

# Temporary storage for search results
search_results = {}

# Temporary storage for offered audio files (after video sent)
pending_audio = {}

# Temporary storage for media files waiting for user choice (video/audio)
pending_media = {}

# دالة خاصة لمعالجة روابط ثريدز
async def process_threads_url(client: Client, message: Message, url: str, status_message):
    """معالجة خاصة لروابط ثريدز باستخدام استخراج البيانات الوصفية"""
    try:
        print(f"[THREADS-DEBUG] Processing Threads URL: {url}")
        # تحديث الرسالة
        await status_message.edit_text("⏳ جاري استخراج معلومات الفيديو من ثريدز...")
        print("[THREADS-DEBUG] Status message updated")
        
        # تنظيف الرابط من المعلمات غير الضرورية التي قد تسبب مشاكل
        cleaned_url = url.split('?')[0] if '?' in url else url
        if cleaned_url != url:
            print(f"[THREADS-DEBUG] Cleaned URL from {url} to {cleaned_url}")
            url = cleaned_url
        
        # محاولة استخدام yt-dlp أولاً (قد يعمل مع بعض الروابط)
        def try_yt_dlp():
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'format': 'best[ext=mp4]/best',
                'outtmpl': f'{DOWNLOAD_DIR}/threads_video.%(ext)s',
                'restrictfilenames': True,
                'windows_filenames': True,
                'geo_bypass': True,
                'nocheckcertificate': True,
                'headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            }
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=True)
        
        loop = asyncio.get_event_loop()
        print("[THREADS-DEBUG] Running yt-dlp in executor")
        info = await loop.run_in_executor(None, try_yt_dlp)
        print(f"[THREADS-DEBUG] yt-dlp result: {info is not None}")
        
        # إذا نجح yt-dlp
        if info:
            print("[THREADS-DEBUG] yt-dlp succeeded for Threads URL")
            video_title = info.get('title', 'threads_video')
            # البحث عن الملف المحمل
            import glob
            pattern = os.path.join(DOWNLOAD_DIR, "threads_video.*")
            files = glob.glob(pattern)
            files = [f for f in files if not f.endswith('.part') and not f.endswith('.tmp')]
            print(f"[THREADS-DEBUG] Found files: {files}")
            
            if files:
                file_path = files[0]
                await status_message.edit_text("🚀 جاري رفع الفيديو إلى تليجرام...")
                print("[THREADS-DEBUG] Upload status message sent")
                
                await message.reply_video(
                    video=file_path,
                    caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team"
                )
                print("[THREADS-DEBUG] Video sent to user")
                
                # تنظيف الملف
                if os.path.exists(file_path):
                    os.remove(file_path)
                await status_message.delete()
                print("[THREADS-DEBUG] Status message deleted, returning")
                return
        
    except Exception as yt_dlp_error:
        print(f"[THREADS-DEBUG] yt-dlp failed for Threads URL: {yt_dlp_error}")
        import traceback
        print(f"[THREADS-DEBUG] Traceback: {traceback.format_exc()}")
        # إذا فشل yt-dlp، نحاول استخراج البيانات الوصفية من الصفحة مباشرة
        pass
    
    # محاولة استخراج البيانات الوصفية من الصفحة
    try:
        print("[THREADS-DEBUG] Attempting to extract Threads data from page directly")
        await status_message.edit_text("⏳ جاري استخراج البيانات من صفحة ثريدز...")
        print("[THREADS-DEBUG] Status message updated for direct extraction")
        
        def fetch_threads_page():
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Connection': 'keep-alive',
                }
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.read().decode('utf-8', errors='ignore')
        
        loop = asyncio.get_event_loop()
        print("[THREADS-DEBUG] Fetching Threads page in executor")
        html_content = await loop.run_in_executor(None, fetch_threads_page)
        print(f"[THREADS-DEBUG] Fetched page content, length: {len(html_content) if html_content else 0}")
        
        # البحث عن رابط الفيديو في بيانات JSON المضمنة في الصفحة
        video_url = None
        video_title = "threads_video"
        
        # البحث عن نمط البيانات الوصفية لـ ثريدز
        # عادةً ما يحتوي ثريدز على بيانات في شكل JSON داخل علامات <script>
        import re
        
        # البحث عن روابط الفيديو الشائعة
        video_patterns = [
            r'"video_url"\s*:\s*"([^"]+\.(?:mp4|mov))"',
            r'"video"\s*:\s*{\s*"url"\s*:\s*"([^"]+)"',
            r'contentUrl\s*:\s*"([^"]+\.(?:mp4|mov))"',
            r'<meta property="og:video" content="([^"]+)"',
            r'<meta name="twitter:player:stream" content="([^"]+)"'
        ]
        
        for pattern in video_patterns:
            match = re.search(pattern, html_content, re.IGNORECASE)
            if match:
                video_url = match.group(1)
                # فك ترميز الـ URL إذا لزم الأمر
                video_url = urllib.parse.unquote(video_url)
                print(f"[THREADS-DEBUG] Found video URL with pattern {pattern}: {video_url}")
                break
        
        # البحث عن العنوان
        title_patterns = [
            r'<meta property="og:title" content="([^"]+)"',
            r'<title>([^<]+)</title>',
            r'"title"\s*:\s*"([^"]+)"'
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, html_content, re.IGNORECASE)
            if match:
                video_title = match.group(1)
                print(f"[THREADS-DEBUG] Found title with pattern {pattern}: {video_title}")
                break
        
        if video_url:
            print(f"[THREADS-DEBUG] Found Threads video URL: {video_url}")
            await status_message.edit_text("⏳ جاري تحميل الفيديو من ثريدز...")
            print("[THREADS-DEBUG] Download status message sent")
            
            # تحميل الفيديو مباشرة
            def download_video_direct():
                video_req = urllib.request.Request(
                    video_url,
                    headers={
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                    }
                )
                # إنشاء اسم file آمن
                safe_title = re.sub(r'[\\/*?:"<>|]', "", video_title)
                safe_title = re.sub(r'[\x00-\x1f\x80-\x9f]', "", safe_title)
                safe_title = safe_title.strip()[:50] or "threads_video"
                file_path = os.path.join(DOWNLOAD_DIR, f"{safe_title}.mp4")
                
                with urllib.request.urlopen(video_req, timeout=30) as response, open(file_path, 'wb') as out_file:
                    out_file.write(response.read())
                return file_path, video_title
            
            loop = asyncio.get_event_loop()
            print("[THREADS-DEBUG] Running direct download in executor")
            file_path, video_title = await loop.run_in_executor(None, download_video_direct)
            print(f"[THREADS-DEBUG] Direct download completed: {file_path}")
            
            await status_message.edit_text("🚀 جاري رفع الفيديو إلى تليجرام...")
            print("[THREADS-DEBUG] Upload status message sent")
            
            await message.reply_video(
                video=file_path,
                caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team"
            )
            print("[THREADS-DEBUG] Video sent to user")
            
            # تنظيف الملف
            if os.path.exists(file_path):
                os.remove(file_path)
            await status_message.delete()
            print("[THREADS-DEBUG] Status message deleted, returning")
            return
        else:
            # تحسين رسالة الخطأ لتوجيه المستخدم بشكل أفضل
            raise Exception("لم يتم العثور على رابط الفيديو في صفحة ثريدز. قد يكون المنشور خاصًا، محذوفًا، أو يتطلب تسجيل الدخول للعرض.")
            
    except Exception as e:
        print(f"[THREADS-DEBUG] Failed to process Threads URL: {e}")
        import traceback
        print(f"[THREADS-DEBUG] Traceback: {traceback.format_exc()}")
        raise Exception(f"فشل في معالجة رابط ثريدز: {str(e)}")

# دالة للتحقق من اشتراك المستخدم في جميع القنوات الإجبارية
async def check_subscription(client: Client, user_id: int) -> tuple:
    """
    يتحقق من whether the user is subscribed to all required channels
    Returns: (bool, list) - (is_subscribed_all, list_of_unsubscribed_channels)
    """
    print(f"[SUBSCRIPTION-DEBUG] Checking subscription for user {user_id}")
    if not REQUIRED_CHANNELS:  # إذا لا توجد قنوات إجبارية، السماح بالوصول
        print(f"[SUBSCRIPTION-DEBUG] No required channels, allowing access")
        return True, []
    
    unsubscribed_channels = []
    
    for channel in REQUIRED_CHANNELS:
        try:
            print(f"[SUBSCRIPTION-DEBUG] Checking status for channel {channel['username']}")
            member = await client.get_chat_member(channel["username"], user_id)
            print(f"[SUBSCRIPTION-DEBUG] Member status for {channel['username']}: {member.status}")
            # إذا كان العضو محظور أو غادر، اعتبره غير مشترك
            if member.status in ["left", "banned"]:
                print(f"[SUBSCRIPTION-DEBUG] User is {member.status} in {channel['username']}")
                unsubscribed_channels.append(channel)
            else:
                print(f"[SUBSCRIPTION-DEBUG] User is subscribed to {channel['username']}")
        except Exception as e:
            print(f"[SUBSCRIPTION-DEBUG] Error checking subscription for {channel['username']}: {e}")
            import traceback
            print(f"[SUBSCRIPTION-DEBUG] Traceback: {traceback.format_exc()}")
            # في حالة حدوث خطأ (مثل القناة غير موجودة أو البوت ليس إداريًا)، اعتبره غير مشترك للاحتياط
            unsubscribed_channels.append(channel)
    
    result = len(unsubscribed_channels) == 0
    print(f"[SUBSCRIPTION-DEBUG] Final result: subscribed={result}, unsubscribed_channels={unsubscribed_channels}")
    return result, unsubscribed_channels

# دالة للتحقق من الاشتراك قبل معالجة أي رسالة
async def subscription_filter(_, client, message: Message) -> bool:
    """فلتر للتحقق من الاشتراك في القنوات الإجبارية"""
    if not message.from_user:  # إذا لم يكن هناك مستخدم (مثلاً رسائل القنوات)
        return False
    
    user_id = message.from_user.id
    is_subscribed, unsubscribed_channels = await check_subscription(client, user_id)
    
    if not is_subscribed and message.text and message.text.startswith("/start"):
        # السماح بأمر /start حتى لو لم يكن مشتركاً لعرض رسالة الاشتراك
        return True
    
    return is_subscribed

# دالة تنظيف اسم الملف من الأحرف غير الصالحة على ويندوز بشكل قوي
def sanitize_filename(filename, max_length=50):
    if not filename:
        return "video"
    
    # إزالة أو استبدال الأحرف غير الصالحة في ويندوز: \ / : * ? " < > |
    filename = re.sub(r'[\\/*?:"<>|]', "", filename)
    # إزالة الأحرف التحكمية
    filename = re.sub(r'[\x00-\x1f\x80-\x9f]', "", filename)
    # استبدال النقاط المتتالية بنقطة واحدة
    filename = re.sub(r'\.+', '.', filename)
    # إزالة النقاط من البداية والنهاية
    filename = filename.strip('.')
    # استبدال المسافات المتعددة بمسافة واحدة
    filename = re.sub(r'\s+', ' ', filename)
    # إزالة المسافات من البداية والنهاية
    filename = filename.strip()
    # تحديد الطول الأقصى
    if len(filename) > max_length:
        filename = filename[:max_length].strip()
        # التأكد من عدم الانتهاء بمسافة أو نقطة بعد القص
        filename = filename.rstrip(' .')
    # إذا أصبح الاسم فارغاً بعد التنظيف
    if not filename:
        filename = "video"
    return filename

# دالة لتحميل الفيديو مع اسم ملف آمن
async def download_video(client: Client, message: Message, url: str = None):
    """تحميل الفيديو من الرابط المحدد أو من نص الرسالة إذا لم يتم تزويد برابط"""
    # إذا لم يتم تزويد برابط، استخدم نص الرسالة
    if url is None:
        url = message.text.strip()
    
    print(f"[URL-HANDLER] Received URL: {url}")
    print(f"[URL-HANDLER] Processing URL: {url}")
    
    # التحقق من وجود من أرسل الرسالة
    if message.from_user is None:
        print("[URL-HANDLER] Error: message.from_user is None")
        # في الرسائل الخاصة، يمكننا استخدام chat.id كمعرّف المستخدم
        user_id = message.chat.id
        print(f"[URL-HANDLER] Using chat.id ({user_id}) as fallback for user_id")
    else:
        user_id = message.from_user.id
    print(f"[URL-HANDLER] Checking subscription for user {user_id}")
    is_subscribed, unsubscribed_channels = await check_subscription(client, user_id)
    print(f"[URL-HANDLER] Subscription check result: is_subscribed={is_subscribed}, unsubscribed_count={len(unsubscribed_channels)}")
    
    if not is_subscribed:
        print(f"[URL-HANDLER] User {user_id} not subscribed, storing URL and requesting subscription")
        # تخزين الرابط لمعالجته بعد التحقق من الاشتراك
        pending[user_id] = url
        
        # إرسال رسالة طلب الاشتراك
        try:
            channels_text = ""
            buttons = []
            
            for i, channel in enumerate(unsubscribed_channels, 1):
                channels_text += f"{i}. {channel['title']} (@{channel['username']})\n"
                buttons.append([InlineKeyboardButton(text=f"الاشتراك في {channel['title']}", url=f"https://t.me/{channel['username']}")])
            
            # إضافة زر التحقق من الاشتراك مرة أخرى
            buttons.append([InlineKeyboardButton(text="تحقق من الاشتراك", callback_data="check_subscription")])
            
            # إنشاء لوحة المفاتيح المدمجة
            reply_markup = InlineKeyboardMarkup(buttons)
            
            await message.reply_text(
                f"🔒 يجب عليك الاشتراك في القنوات التالية لاستخدام البوت:\n\n{channels_text}\n"
                "بعد الاشتراك، اضغط على زر \"تحقق من الاشتراك\" لمتابعة استخدام البوت.",
                reply_markup=reply_markup
            )
            print("[URL-HANDLER] Sent subscription required message and stored URL")
        except Exception as e:
            print(f"[URL-HANDLER] Error sending subscription message: {e}")
            import traceback
            print(f"[URL-HANDLER] Traceback: {traceback.format_exc()}")
        return  # إيقاف معالجة الرابط
    
    print(f"[URL-HANDLER] User {user_id} is subscribed, proceeding with URL processing")
    
    # فحص خاص لروابط ثريدز
    if "threads.net" in url or "threads.com" in url:
        print("[URL-HANDLER] Detected Threads URL")
        try:
            status_message = await message.reply_text("⏳ جاري معالجة رابط ثريدز (الدعم تجريبي)...")
            await process_threads_url(client, message, url, status_message)
            return
        except Exception as e:
            print(f"[URL-HANDLER] Error processing Threads URL: {e}")
            try:
                await status_message.edit_text(f"❌ عذراً، فشل تحميل الفيديو من ثريدز.\nقد يكون الرابط خاصاً، محذوفاً، أو يتطلب تسجيل الدخول للعرض.\n\nالخطأ: {str(e)}")
            except:
                await message.reply_text(f"❌ عذراً، فشل تحميل الفيديو من ثريدز.\nقد يكون الرابط خاصاً، محذوفاً، أو يتطلب تسجيل الدخول للعرض.\n\nالخطأ: {str(e)}")
            return
    
    print("[URL-HANDLER] Processing regular URL")
    try:
        print("[URL-HANDLER] Sending initial status message")
        status_message = await message.reply_text("⏳ جاري فحص الرابط واستخراج الفيديو...")
        print("[URL-HANDLER] Initial status message sent successfully")
    except Exception as reply_error:
        print(f"[URL-HANDLER] Failed to use reply_text: {reply_error}")
        import traceback
        print(f"[URL-HANDLER] Traceback: {traceback.format_exc()}")
        # محاولة استخدام send_message كبديل
        try:
            print("[URL-HANDLER] Trying send_message as fallback")
            status_message = await client.send_message(chat_id=message.chat.id, text="⏳ جاري فحص الرابط واستخراج الفيديو...")
            print("[URL-HANDLER] Fallback send_message successful")
        except Exception as send_error:
            print(f"[URL-HANDLER] Failed to use send_message: {send_error}")
            print(f"[URL-HANDLER] Traceback: {traceback.format_exc()}")
            # إذا فشل كلا الطريقتين، نعيد رسالة خطأ للمستخدم
            await message.reply_text("❌ عذراً، حدث خطأ في إعداد البوت. يرجى المحاولة مرة أخرى لاحقًا.")
            return
    
    # دالة لتنظيف اسم الملف من الأحرف غير الصالحة على ويندوز بشكل قوي
    def sanitize_filename(filename, max_length=50):
        if not filename:
            return "video"
        
        # إزالة أو استبدال الأحرف غير الصالحة في ويندوز: \ / : * ? " < > |
        filename = re.sub(r'[\\/*?:"<>|]', "", filename)
        # إزالة الأحرف التحكمية
        filename = re.sub(r'[\x00-\x1f\x80-\x9f]', "", filename)
        # استبدال النقاط المتتالية بنقطة واحدة
        filename = re.sub(r'\.+', '.', filename)
        # إزالة النقاط من البداية والنهاية
        filename = filename.strip('.')
        # استبدال المسافات المتعددة بمسافة واحدة
        filename = re.sub(r'\s+', ' ', filename)
        # إزالة المسافات من البداية والنهاية
        filename = filename.strip()
        # تحديد الطول الأقصى
        if len(filename) > max_length:
            filename = filename[:max_length].strip()
            # التأكد من عدم الانتهاء بمسافة أو نقطة بعد القص
            filename = filename.rstrip(' .')
        # إذا أصبح الاسم فارغاً بعد التنظيف
        if not filename:
            filename = "video"
        return filename
    
    try:
        print("[URL-HANDLER] Starting video information extraction")
        # أولاً، استخراج معلومات الفيديو دون تحميل للحصول على العنوان والمعرف
        def extract_info():
            ydl_opts_info = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
                'extractor_args': {
                    'tiktok': {
                        'api_hostname': ['api16-normal-c-alisg.tiktokv.com', 'api16-normal-c-useast1a.tiktokv.com'],
                        'webpage_url_hostname': ['www.tiktok.com', 'tiktok.com'],
                    }
                },
                'geo_bypass': True,
                'geo_bypass_country': 'US',
                'nocheckcertificate': True,
                'headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                }
            }
            with YoutubeDL(ydl_opts_info) as ydl:
                return ydl.extract_info(url, download=False)
        
        loop = asyncio.get_event_loop()
        print("[URL-HANDLER] Running extract_info in executor")
        info = await loop.run_in_executor(None, extract_info)
        if info is None:
            raise Exception("فشل في استخراج معلومات الفيديو")
        print(f"[URL-HANDLER] Extracted info: title={info.get('title')}, id={info.get('id')}")
        
        # الحصول على العنوان والمعرف وتنظيفهما
        video_title = info.get('title', 'video')
        video_id = info.get('id', '')
        clean_title = sanitize_filename(video_title, 50)
        # إذا كان المعرف متوفراً، نضيفه لضمان unicidad
        if video_id:
            clean_title = f"{clean_title}_{video_id}"
        else:
            # إذا لم يتوفر المعرف، نضيف timestamp لتجنب التضارب
            import time
            clean_title = f"{clean_title}_{int(time.time())}"
        print(f"[URL-HANDLER] Clean title for file: {clean_title}")
        
        # إعدادات مكتبة yt-dlp للتحميل مع اسم ملف آمن
        ydl_opts = {
            'format': 'best[ext=mp4]/best', # اختيار أفضل جودة MP4 مدعومة، وإذا لم يتوفر MP4 فاختر أفضل صيغة متاحة
            'outtmpl': f'{DOWNLOAD_DIR}/{clean_title}.%(ext)s', # صيغة اسم الملف المحفوظ (آمن)
            'restrictfilenames': True, # تجنب المشاكل في أسماء الملفات باللغة العربية
            'windows_filenames': True, # تجنب الأحرف غير الصالحة في أسماء الملفات على ويندوز
            'no_warnings': True,
            'quiet': True,
            'headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            },
            # إضافة خيارات لتجاوز بعض القيود - محسّنة لتيك توك
            'extractor_args': {
                'tiktok': {
                    'api_hostname': ['api16-normal-c-alisg.tiktokv.com', 'api16-normal-c-useast1a.tiktokv.com'],
                    'webpage_url_hostname': ['www.tiktok.com', 'tiktok.com'],
                },
                'youtube': {
                    'player_client': ['android', 'web'],
                }
            },
            # محاولة تجاوز الحجب الجغرافي
            'geo_bypass': True,
            'geo_bypass_country': 'US',
            # خيارات إضافية للاستقرار
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'logtostderr': False,
        }
        print("[URL-HANDLER] yt-dlp options configured")
        
        # دالة لتحديث رسالة التقدم أثناء التحميل
        last_update_time = 0
        
        def progress_hook(d):
            nonlocal last_update_time
            if d['status'] == 'downloading':
                # تحديث كل ثانيتين لتجنب الإفراط في الطلبات
                import time
                current_time = time.time()
                if current_time - last_update_time >= 2:
                    last_update_time = current_time
                    if 'total_bytes' in d and d['total_bytes']:
                        percent = d['downloaded_bytes'] / d['total_bytes'] * 100
                        speed = d.get('speed', 0)
                        if speed:
                            speed_mb = speed / 1024 / 1024
                            speed_text = f"{speed_mb:.1f} MB/s"
                        else:
                            speed_text = "unknown speed"
                        
                        # إكمال النسبة إلى عدد صحيح للعرض
                        percent_text = f"{int(percent)}%"
                        
                        # إنشاء شريط تقدم بسيط
                        bar_length = 10
                        filled_length = int(bar_length * percent / 100)
                        bar = '█' * filled_length + '░' * (bar_length - filled_length)
                        
                        # محاولة تحديث الرسالة (قد تفشل إذا كان البوت مشغولاً)
                        try:
                            # إنشاء مهمة غير متزمنة لتحديث الرسالة
                            asyncio.run_coroutine_threadsafe(
                                status_message.edit_text(
                                    f"⏳ جاري التحميل... {percent_text} {bar}\n"
                                    f"السرعة: {speed_text}"
                                ), loop
                            )
                        except:
                            pass  # تجاهل الأخطاء في تحديث التقدم لتوقف التحميل
                    elif '_percent_str' in d:
                        # تنسيق بديل إذا كان yt-dlp يوفر النسبة مباشرة
                        try:
                            loop = asyncio.get_event_loop()
                            asyncio.run_coroutine_threadsafe(
                                status_message.edit_text(
                                    f"⏳ جاري التحميل... {d['_percent_str']} "
                                    f"بسرعة {d.get('_speed_str', 'unknown')}"
                                ), loop
                            )
                        except:
                            pass
            elif d['status'] == 'finished':
                # التحميل انتهى،準備 لتحويل الملف
                try:
                    loop = asyncio.get_event_loop()
                    asyncio.run_coroutine_threadsafe(
                        status_message.edit_text("⏳ جاري معالجة الفيديو..."), loop
                    )
                except:
                    pass
        
        # تشغيل عملية التحميل في خلفية غير معطلة للبوت (Async)
        def download():
            print("[URL-HANDLER] Starting actual download process")
            # إضافة مؤشر التقدم إلى الخيارات
            ydl_opts_with_progress = ydl_opts.copy()
            ydl_opts_with_progress['progress_hooks'] = [progress_hook]
            
            with YoutubeDL(ydl_opts_with_progress) as ydl:
                print("[URL-HANDLER] Calling ydl.download")
                ydl.download([url])
                print("[URL-HANDLER] ydl.download completed")
                # تحديد الملف الذي تم تحميله فعلياً
                # yt-dlp قد يضيف الامتداد بعد المعالجة، لذا نبحث عن الملف الذي يبدأ باسمنا النظيف
                import glob
                pattern = os.path.join(DOWNLOAD_DIR, clean_title + ".*")
                files = glob.glob(pattern)
                print(f"[URL-HANDLER] Found files matching pattern: {files}")
                # استبعاد الملفات المؤقتة (التي تنتهي بـ .part أو .tmpなど)
                files = [f for f in files if not f.endswith('.part') and not f.endswith('.tmp') and not f.endswith('.temp')]
                print(f"[URL-HANDLER] After filtering temp files: {files}")
                if not files:
                    # إذا لم نجد ملفاً، نبحث عن أي ملف تم إنشاؤه مؤخراً في المجلد
                    list_of_files = glob.glob(os.path.join(DOWNLOAD_DIR, '*'))
                    print(f"[URL-HANDLER] All files in download dir: {list_of_files}")
                    if list_of_files:
                        latest_file = max(list_of_files, key=os.path.getctime)
                        print(f"[URL-HANDLER] Using latest file: {latest_file}")
                        return latest_file, video_title
                    else:
                        raise FileNotFoundError("لم يتم العثور على الملف المحمل")
                # نفترض أن أول ملف匹配 هو الملف الصحيح (يجب أن يكون واحداً فقط)
                print(f"[URL-HANDLER] Returning first file: {files[0]}")
                return files[0], video_title
        
        # تنفيذ دالة التحميل دون تجميد البوت عن باقي المستخدمين
        print("[URL-HANDLER] Running download in executor")
        file_path, video_title = await loop.run_in_executor(None, download)
        print(f"[URL-HANDLER] Download completed, file_path={file_path}, video_title={video_title}")
        
        # تخزين ملف الفيديو للمستخدم لاختياره لاحقًا (فيديو أو صوت)
        pending_media[user_id] = {
            'file_path': file_path,
            'video_title': video_title
        }
        
        # إرسال أزرار الاختيار للمستخدم
        try:
            await status_message.edit_text(
                "✅ تم تحميل الفيديو بنجاح!\n\n"
                "ما هو التنسيق الذي ترغب في استلامه؟",
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton("📹 فيديو", callback_data=f"media_choice_video_{user_id}"),
                        InlineKeyboardButton("🎧 صوت فقط", callback_data=f"media_choice_audio_{user_id}")
                    ]
                ])
            )
        except Exception as e:
            print(f"[URL-HANDLER] Failed to send media choice: {e}")
            # في حالة الفشل، نرسل الفيديو كافتراضي ونحذفه
            try:
                await message.reply_video(
                    video=file_path,
                    caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team"
                )
            except Exception as send_error:
                print(f"[URL-HANDLER] Failed to send video as fallback: {send_error}")
                try:
                    await message.reply_document(
                        document=file_path,
                        caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team"
                    )
                except Exception as doc_error:
                    print(f"[URL-HANDLER] Failed to send document as fallback: {doc_error}")
                    await message.reply_text(f"❌ فشل إرسال الملف: {str(doc_error)}")
            finally:
                # حذف الملف المؤقت
                if os.path.exists(file_path):
                    os.remove(file_path)
            await status_message.delete()
    
    except Exception as e:
        print(f"[URL-HANDLER] Error processing URL: {e}")
        import traceback
        print(f"[URL-HANDLER] Traceback: {traceback.format_exc()}")
        try:
            await status_message.edit_text(f"❌ عذراً، حدث خطأ أثناء التحميل.\nتأكد من أن الرابط مدعوم أو جرب لاحقاً.\n\nالخطأ: {str(e)}")
        except:
            await message.reply_text(f"❌ عذراً، حدث خطأ أثناء التحميل.\nتأكد من أن الرابط مدعوم أو جرب لاحقاً.\n\nالخطأ: {str(e)}")
        # تنظيف الملف في حال فشل الرفع بعد التحميل
        if 'file_path' in locals() and os.path.exists(file_path):
            os.remove(file_path)
# أمر البداية /start (عرض رسالة ترحيب ثابتة)
@app.on_message(filters.command("start"))
async def start_command(client: Client, message: Message):
    print(f"[START-HANDLER] Received /start from user {message.from_user.id if message.from_user else 'Unknown'}")
    
    try:
        welcome_message = """أهلا وسهلا 
 
 هنا تگدر تحمل فيديوهات واغاني من المنصات : 
 - انستگرام 
 - تيك توك 
 - يوتيوب 
 - سناب چات 
 - فيسبوك 
 
 اشترك بقنوات منصة فيوري حتى يشتغل عندك البوت طبيعي . 
 
 ©️ Powered by fury platform team"""
        
        await message.reply_text(welcome_message)
        print("[START-HANDLER] Sent welcome message")
    except Exception as e:
        print(f"[START-HANDLER] Error sending welcome message: {e}")

#معالج زر التحقق من الاشتراك
@app.on_callback_query(filters.regex("^check_subscription$"))
async def check_subscription_callback(client: Client, callback_query):
    """معالج زر التحقق من الاشتراك"""
    if callback_query.from_user is None:
        await callback_query.answer("خطأ: لم يتم التعرف على المستخدم", show_alert=True)
        return
        
    user_id = callback_query.from_user.id
    is_subscribed, unsubscribed_channels = await check_subscription(client, user_id)
    
    if is_subscribed:
        await callback_query.answer("✅ تم التحقق من اشتراكك بنجاح! يمكنك الآن استخدام البوت.", show_alert=True)
        # معالجة الرابط المخزن إن وجد
        try:
            if user_id in pending and pending[user_id]:
                url = pending.pop(user_id)
                # معالجة الرابط مباشرة في نفس السياق
                # إنشاء رسالة تشير إلى أن المعالجة جارية
                processing_message = await callback_query.message.reply_text("⏳ جاري معالجة الرابط المخزن...")
                await download_video(client, processing_message, url)
        except Exception as e:
            print(f"[CALLBACK] Error processing pending URL: {e}")
        
        # معالجة البحث المخزن إن وجد
        try:
            if user_id in pending_search and pending_search[user_id]:
                search_query = pending_search.pop(user_id)
                # معالجة البحث مباشرة في نفس السياق
                # إنشاء رسالة تشير إلى أن البحث جاري
                processing_message = await callback_query.message.reply_text("⏳ جاري معالجة البحث المخزن...")
                await process_search_query(client, processing_message, search_query)
        except Exception as e:
            print(f"[CALLBACK] Error processing pending search: {e}")
    else:
        channels_text = ""
        buttons = []
        
        for i, channel in enumerate(unsubscribed_channels, 1):
            channels_text += f"{i}. {channel['title']} (@{channel['username']})\n"
            buttons.append([InlineKeyboardButton(text=f"الاشتراك في {channel['title']}", url=f"https://t.me/{channel['username']}")])
        
        # إضافة زر التحقق من الاشتراك مرة أخرى
        buttons.append([InlineKeyboardButton(text="تحقق من الاشتراك", callback_data="check_subscription")])
        
        # إنشاء لوحة المفاتيح المدمجة
        reply_markup = InlineKeyboardMarkup(buttons)
        
        await callback_query.answer("❌ يجب عليك الاشتراك في جميع القنوات المطلوبة أولاً.", show_alert=True)
        try:
            await callback_query.edit_message_text(
                text=f"🔒 يجب عليك الاشتراك في القنوات التالية لاستخدام البوت:\n\n{channels_text}\n"
                     "بعد الاشتراك، اضغط على زر \"تحقق من الاشتراك\" لمتابعة استخدام البوت.",
                reply_markup=reply_markup
            )
        except Exception as e:
            print(f"[CALLBACK] Error updating message: {e}")

#معالجة نتائج البحث من يوتيوب
@app.on_callback_query(filters.regex(r"^yt_result_\d+$"))
async def youtube_result_callback(client: Client, callback_query):
    """معالجة اختيار نتيجة من يوتيوب"""
    try:
        user_id = callback_query.from_user.id if callback_query.from_user else None
        if user_id is None:
            await callback_query.answer("خطأ: لم يتم التعرف على المستخدم", show_alert=True)
            return
            
        result_index = int(callback_query.data.split("_")[2])
        if user_id in search_results and "youtube" in search_results[user_id]:
            results = search_results[user_id]["youtube"]
            if 0 <= result_index < len(results):
                video_info = results[result_index]
                if video_info is None:
                    await callback_query.answer("خطأ: نتيجة البحث غير صالحة", show_alert=True)
                    return
                video_url = video_info.get('url') or video_info.get('webpage_url')
                if video_url:
                    await callback_query.answer("جاري تحميل الفيديو من يوتيوب...", show_alert=True)
                    # إنشاء رسالة تشير إلى أن التحميل جاري
                    processing_message = await callback_query.message.reply_text("⏳ جاري تحميل الفيديو من يوتيوب...")
                    await download_video(client, processing_message, video_url)
                else:
                    await callback_query.answer("خطأ: لم يتم العثور على رابط الفيديو", show_alert=True)
            else:
                await callback_query.answer("خطأ: فهرس النتيجة غير صالح", show_alert=True)
        else:
            await callback_query.answer("خطأ: لم يتم العثور على نتائج البحث", show_alert=True)
    except Exception as e:
        print(f"[YOUTUBE_RESULT] Error: {e}")
        try:
            await callback_query.answer("حدث خطأ أثناء معالجة выборك", show_alert=True)
        except:
            pass  # إذا فشل حتى الرد على الاستعلام

#معالجة نتائج البحث من تيك توك
@app.on_callback_query(filters.regex(r"^tt_result_\d+$"))
async def tiktok_result_callback(client: Client, callback_query):
    """معالجة اختيار نتيجة من تيك توك"""
    try:
        user_id = callback_query.from_user.id if callback_query.from_user else None
        if user_id is None:
            await callback_query.answer("خطأ: لم يتم التعرف على المستخدم", show_alert=True)
            return
            
        result_index = int(callback_query.data.split("_")[2])
        if user_id in search_results and "tiktok" in search_results[user_id]:
            results = search_results[user_id]["tiktok"]
            if 0 <= result_index < len(results):
                video_info = results[result_index]
                if video_info is None:
                    await callback_query.answer("خطأ: نتيجة البحث غير صالحة", show_alert=True)
                    return
                video_url = video_info.get('url') or video_info.get('webpage_url')
                if video_url:
                    await callback_query.answer("جاري تحميل الفيديو من تيك توك...", show_alert=True)
                    # إنشاء رسالة تشير إلى أن التحميل جاري
                    processing_message = await callback_query.message.reply_text("⏳ جاري تحميل الفيديو من تيك توك...")
                    await download_video(client, processing_message, video_url)
                else:
                    await callback_query.answer("خطأ: لم يتم العثور على رابط الفيديو", show_alert=True)
            else:
                await callback_query.answer("خطأ: فهرس النتيجة غير صالح", show_alert=True)
        else:
            await callback_query.answer("خطأ: لم يتم العثور على نتائج البحث", show_alert=True)
    except Exception as e:
        print(f"[TIKTOK_RESULT] Error: {e}")
        try:
            await callback_query.answer("حدث خطأ أثناء معالجة 선택ك", show_alert=True)
        except:
            pass  # إذا فشل حتى الرد على الاستعلام



#معالج اختيار نوع الوسائط (فيديو أو صوت)
@app.on_callback_query(filters.regex(r"^media_choice_(video|audio)_(\d+)$"))
async def media_choice_callback(client: Client, callback_query):
    """معالج اختيار نوع الوسائط (فيديو أو صوت)"""
    try:
        parts = callback_query.data.split("_")
        # تسجيل تفاصيل للتصحيح
        print(f"[DEBUG] callback_query.data: '{callback_query.data}'")
        print(f"[DEBUG] parts: {parts}")
        print(f"[DEBUG] parts length: {len(parts)}")
        
        if len(parts) < 4:
            await callback_query.answer("❌ تنسيق بيانات غير صالح", show_alert=True)
            return
            
        choice_type = parts[2]  # video أو audio
        # التحقق من أن الجزء الرابع هو بالفعل رقم قبل التحويل
        if not parts[3].isdigit():
            await callback_query.answer("❌ معرّف المستخدم غير صالح", show_alert=True)
            return
            
        user_id = int(parts[3])
        print(f"[DEBUG] choice_type: '{choice_type}', user_id: {user_id}")
        
        if user_id not in pending_media or not pending_media[user_id]:
            await callback_query.answer("❌ الطلب غير صالح أو منتهي الصلاحية", show_alert=True)
            return
            
        media_data = pending_media.pop(user_id)
        file_path = media_data['file_path']
        video_title = media_data['video_title']
        
        # التحقق من وجود الملف
        if not os.path.exists(file_path):
            await callback_query.answer("❌ الملف غير موجود", show_alert=True)
            try:
                await callback_query.message.edit_text("❌ فشل معالجة الطلب: الملف غير موجود")
            except:
                await callback_query.message.reply_text("❌ فشل معالجة الطلب: الملف غير موجود")
            return
            
        await callback_query.answer("🔄 جاري معالجة طلبك...", show_alert=False)
        
        if choice_type == "video":
            # إرسال كفيديو
            try:
                start_time = asyncio.get_event_loop().time()
                
                # دالة لتتبع تقدم الرفع
                async def progress_callback(current, total):
                    if total > 0:
                        percent = (current * 100) / total
                        # تحديث كل 5% أو كل ثانيتين لتجنب الإفراط في الطلبات
                        if int(percent) % 5 == 0:
                            try:
                                elapsed = asyncio.get_event_loop().time() - start_time
                                speed = current / elapsed if elapsed > 0 else 0
                                speed_mb = speed / 1024 / 1024
                                await callback_query.message.edit_text(
                                    f"🚀 جاري رفع الفيديو إلى تليجرام... ({int(percent)}%)\n"
                                    f"الرفع: {current // 1024 // 1024} MB / {total // 1024 // 1024} MB\n"
                                    f"السرعة: {speed_mb:.1f} MB/s"
                                )
                            except:
                                pass  # تجاهل أخطاء التحديث
                
                # محاولة إرسال كفيديو أولًا
                try:
                    await callback_query.message.edit_text("🚀 جاري رفع الفيديو إلى تليجرام...")
                    
                    # إرسال الفيديو للمستخدم مع تتبع التقدم
                    sent_message = await callback_query.message.reply_video(
                        video=file_path,
                        caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team",
                        progress=progress_callback
                    )
                    
                    elapsed_time = asyncio.get_event_loop().time() - start_time
                    await callback_query.message.edit_text(f"✅ تم رفع الفيديو بنجاح! (الوقت: {elapsed_time:.1f}ث)")
                    
                except Exception as video_error:
                    print(f"[MEDIA_CHOICE] Failed to send as video: {video_error}")
                    # إذا فشل الإرسال كفيديو، جرّب إرساله كمستند
                    try:
                        await callback_query.message.edit_text("📎 جاري إرسال الملف كمستند...")
                        
                        # إعادة تعيين عداد التقدم للملف كملف
                        async def document_progress_callback(current, total):
                            if total > 0:
                                percent = (current * 100) / total
                                if int(percent) % 5 == 0:
                                    try:
                                        elapsed = asyncio.get_event_loop().time() - start_time
                                        speed = current / elapsed if elapsed > 0 else 0
                                        speed_mb = speed / 1024 / 1024
                                        await callback_query.message.edit_text(
                                            f"📎 جاري إرسال الملف كمستند... ({int(percent)}%)\n"
                                            f"الرفع: {current // 1024 // 1024} MB / {total // 1024 // 1024} MB\n"
                                            f"السرعة: {speed_mb:.1f} MB/s"
                                        )
                                    except:
                                        pass  # تجاهل أخطاء التحديث
                        
                        sent_message = await callback_query.message.reply_document(
                            document=file_path,
                            caption=f"🎬 Downloaded by @IQFURYbot\n\n© Powered by fury platform team",
                            progress=document_progress_callback
                        )
                        
                        elapsed_time = asyncio.get_event_loop().time() - start_time
                        await callback_query.message.edit_text(f"✅ تم إرسال الملف كمستند بنجاح! (الوقت: {elapsed_time:.1f}ث)")
                        
                    except Exception as doc_error:
                        print(f"[MEDIA_CHOICE] Failed to send as document: {doc_error}")
                        await callback_query.message.edit_text(f"❌ فشل إرسال الملف: {str(doc_error)}")
                        
            except Exception as e:
                print(f"[MEDIA_CHOICE] Error sending video: {e}")
                try:
                    await callback_query.message.edit_text(f"❌ فشل إرسال الفيديو: {str(e)}")
                except:
                    await callback_query.message.reply_text(f"❌ فشل إرسال الفيديو: {str(e)}")
                    
        elif choice_type == "audio":
            # إرسال كصوت فقط
            if not MOVIEPY_AVAILABLE:
                await callback_query.message.edit_text("❌ خدمة استخراج الصوت غير متاحة حالياً. يرجى تثبيت moviepy.")
                # تنظيف الملف المؤقت
                if os.path.exists(file_path):
                    os.remove(file_path)
                return
                
            try:
                # إرسال رسالة-processing
                processing_msg = await callback_query.message.edit_text("⏳ جاري استخراج الصوت من الفيديو...")
                
                # إنشاء مسار مؤقت لملف الصوت
                safe_title = re.sub(r'[\\/*?:"<>|]', "", video_title)
                safe_title = re.sub(r'[\x00-\x1f\x80-\x9f]', "", safe_title)
                safe_title = safe_title.strip()[:50] or "audio"
                audio_file_path = os.path.join(DOWNLOAD_DIR, f"{safe_title}_{int(asyncio.get_event_loop().time())}.mp3")
                
                # استخراج الصوت
                clip = VideoFileClip(file_path)
                if clip.audio is None:
                    await processing_msg.edit_text("❌ لا يحتوي الفيديو على مسار صوتي")
                    clip.close()
                    # تنظيف الملفات المؤقتة
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    return
                
                clip.audio.write_audiofile(audio_file_path, logger=None)
                clip.close()
                
                # حذف ملف الفيديو المؤقت
                if os.path.exists(file_path):
                    os.remove(file_path)
                
                # تحديث رسالة المعالجة
                await processing_msg.edit_text("⏳ جاري رفع الملف الصوتي...")
                
                # دالة لتتبع تقدم الرفع للملف الصوتي
                async def progress_callback(current, total):
                    if total > 0:
                        percent = (current * 100) / total
                        # تحديث كل 5% أو كل ثانيتين لتجنب الإفراط في الطلبات
                        if int(percent) % 5 == 0:
                            try:
                                elapsed = asyncio.get_event_loop().time() - start_time
                                speed = current / elapsed if elapsed > 0 else 0
                                speed_mb = speed / 1024 / 1024
                                await processing_msg.edit_text(
                                    f"🚀 جاري رفع الملف الصوتي... ({int(percent)}%)\n"
                                    f"الرفع: {current // 1024 // 1024} MB / {total // 1024 // 1024} MB\n"
                                    f"السرعة: {speed_mb:.1f} MB/s"
                                )
                            except:
                                pass  # تجاهل أخطاء التحديث
                
                # إرسال الملف الصوتي
                await callback_query.message.reply_audio(
                    audio=open(audio_file_path, 'rb'),
                    title=video_title,
                    caption=f"🎧 Audio extracted by @IQFURYbot\n\n© Powered by fury platform team",
                    progress=progress_callback
                )
                await processing_msg.delete()
                
                # حذف ملف الصوت المؤقت بعد الإرسال
                if os.path.exists(audio_file_path):
                    os.remove(audio_file_path)
                    
            except Exception as e:
                print(f"[MEDIA_CHOICE_AUDIO] Error sending audio: {e}")
                import traceback
                print(f"[MEDIA_CHOICE_AUDIO] Traceback: {traceback.format_exc()}")
                try:
                    await callback_query.message.edit_text(f"❌ فشل إرسال الملف الصوتي.\nالخطأ: {str(e)}")
                except:
                    await callback_query.message.reply_text(f"❌ فشل إرسال الملف الصوتي.\nالخطأ: {str(e)}")
                # تنظيف الملفات المؤقتة في حالة الخطأ
                try:
                    if 'file_path' in locals() and os.path.exists(file_path):
                        os.remove(file_path)
                    if 'audio_file_path' in locals() and os.path.exists(audio_file_path):
                        os.remove(audio_file_path)
                except:
                    pass
        
    except Exception as e:
        print(f"[MEDIA_CHOICE] General error: {e}")
        import traceback
        print(f"[MEDIA_CHOICE] Traceback: {traceback.format_exc()}")
        try:
            await callback_query.answer("حدث خطأ معالجة طلبك", show_alert=True)
        except:
            pass
        try:
            await callback_query.message.edit_text("❌ حدث خطأ أثناء معالجة طلبك")
        except:
            await callback_query.message.reply_text("❌ حدث خطأ أثناء معالجة طلبك")

# دالة معالجة البحث على يوتيوب وتيكتوك
async def process_search_query(client: Client, message: Message, query: str):
    """معالجة استعلام البحث وعرض النتائج على يوتيوب وتيكتوك"""
    # الحصول على معرف المستخدم
    user_id = message.from_user.id if message.from_user else 0
    # Safely print search query to avoid encoding issues
    try:
        print(f"[SEARCH-DEBUG] Processing search query for user {user_id}: {query}")
    except UnicodeEncodeError:
        # If we can't print the query directly, show a safe version
        safe_query = repr(query)
        print(f"[SEARCH-DEBUG] Processing search query for user {user_id}: {safe_query}")
    
    # إرسال رسالة أن البحث جاري
    status_message = await message.reply_text("⏳ جاري البحث على يوتيوب وتيكتوك...")
    print("[SEARCH-DEBUG] Initial status message sent")
    try:
        loop = asyncio.get_event_loop()
        # دالة لاستخراج نتائج البحث لمنصة معينة
        def extract_search(search_query):
            ydl_opts = {
                'quiet': True,
                'extract_flat': True,
                'skip_download': True,
            }
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(search_query, download=False)
        
        # البحث على يوتيوب
        print("[SEARCH-DEBUG] Starting YouTube search")
        youtube_raw = await loop.run_in_executor(None, lambda: extract_search("ytsearch10:" + query))
        print(f"[SEARCH-DEBUG] YouTube raw result: {youtube_raw is not None}")
        youtube_results = []
        if youtube_raw and '_type' in youtube_raw and youtube_raw['_type'] == 'playlist' and 'entries' in youtube_raw:
            print(f"[SEARCH-DEBUG] Processing {len(youtube_raw['entries'])} YouTube entries")
            for entry in youtube_raw['entries']:
                if entry:
                    title = entry.get('title', 'بدون عنوان')
                    url = entry.get('url') or entry.get('webpage_url')
                    if not url and entry.get('id'):
                        url = f"https://www.youtube.com/watch?v={entry['id']}"
                    # استخراج مدة الفيديو وتحويلها إلى تنسيق مقروء
                    duration = entry.get('duration', 0)
                    duration_str = ""
                    if duration:
                        minutes = duration // 60
                        seconds = duration % 60
                        duration_str = f"{minutes}:{seconds:02d}"
                    youtube_results.append({'title': title, 'url': url, 'duration': duration_str})
            print(f"[SEARCH-DEBUG] Processed {len(youtube_results)} YouTube results")
        else:
            print("[SEARCH-DEBUG] YouTube search did not return expected playlist format")
        
        # البحث على تيك توك
        print("[SEARCH-DEBUG] Starting TikTok search")
        try:
            # استخدام ttsearch للبحث في تيك توك (إذا كان مدعومًا) أو ytsearch مع تخصيص لـ تيك توك
            tiktok_raw = await loop.run_in_executor(None, lambda: extract_search("ttsearch10:" + query))
            print(f"[SEARCH-DEBUG] TikTok raw result: {tiktok_raw is not None}")
        except Exception as tiktok_error:
            print(f"[SEARCH-DEBUG] TikTok search failed with ttsearch: {tiktok_error}")
            # محاولة بديلة باستخدام ytsearch مع تصفية لتك توك
            try:
                tiktok_raw = await loop.run_in_executor(None, lambda: extract_search("ytsearch10:" + query))
                print(f"[SEARCH-DEBUG] TikTok raw result (fallback): {tiktok_raw is not None}")
            except Exception as fallback_error:
                print(f"[SEARCH-DEBUG] TikTok search fallback also failed: {fallback_error}")
                import traceback
                print(f"[SEARCH-DEBUG] Traceback: {traceback.format_exc()}")
                tiktok_raw = None
        tiktok_results = []
        if tiktok_raw and '_type' in tiktok_raw and tiktok_raw['_type'] == 'playlist' and 'entries' in tiktok_raw:
            print(f"[SEARCH-DEBUG] Processing {len(tiktok_raw['entries'])} TikTok entries")
            for entry in tiktok_raw['entries']:
                if entry:
                    title = entry.get('title', 'بدون عنوان')
                    url = entry.get('url') or entry.get('webpage_url')
                    # استخراج مدة الفيديو وتحويلها إلى تنسيق مقروء
                    duration = entry.get('duration', 0)
                    duration_str = ""
                    if duration:
                        minutes = duration // 60
                        seconds = duration % 60
                        duration_str = f"{minutes}:{seconds:02d}"
                    tiktok_results.append({'title': title, 'url': url, 'duration': duration_str})
            print(f"[SEARCH-DEBUG] Processed {len(tiktok_results)} TikTok results")
        else:
            print("[SEARCH-DEBUG] TikTok search did not return expected playlist format")
        
        # تخزين النتائج
        search_results[user_id] = {
            'youtube': youtube_results,
            'tiktok': tiktok_results
        }
        print(f"[SEARCH-DEBUG] Stored results: YouTube={len(youtube_results)}, TikTok={len(tiktok_results)}")
        
        # إرسال نتائج يوتيوب
        print("[SEARCH-DEBUG] Sending YouTube results")
        if youtube_results:
            buttons = []
            for i, result in enumerate(youtube_results[:5]):  # حد أقصى 5 نتائج
                duration_text = f" | ⏱️ {result['duration']}" if result['duration'] else ""
                buttons.append([InlineKeyboardButton(
                    text=f"{i+1}. {result['title'][:30]}{duration_text}",  # تقصير العنوان إذا كان طويلاً وإضافة المدة
                    callback_data=f"yt_result_{i}"
                )])
            await message.reply_text(
                "🔍 نتائج البحث على يوتيوب:",
                reply_markup=InlineKeyboardMarkup(buttons)
            )
            print("[SEARCH-DEBUG] YouTube results sent")
        else:
            await message.reply_text("🔍 لم يتم العثور على نتائج على يوتيوب.")
            print("[SEARCH-DEBUG] No YouTube results message sent")
        
        # إرسال نتائج تيك توك
        print("[SEARCH-DEBUG] Sending TikTok results")
        if tiktok_results:
            buttons = []
            for i, result in enumerate(tiktok_results[:5]):  # حد أقصى 5 نتائج
                duration_text = f" | ⏱️ {result['duration']}" if result['duration'] else ""
                buttons.append([InlineKeyboardButton(
                    text=f"{i+1}. {result['title'][:30]}{duration_text}",  # تقصير العنوان إذا كان طويلاً وإضافة المدة
                    callback_data=f"tt_result_{i}"
                )])
            await message.reply_text(
                "🔍 نتائج البحث على تيك توك:",
                reply_markup=InlineKeyboardMarkup(buttons)
            )
            print("[SEARCH-DEBUG] TikTok results sent")
        else:
            await message.reply_text("🔍 لم يتم العثور على نتائج على تيك توك.")
            print("[SEARCH-DEBUG] No TikTok results message sent")
        
        await status_message.delete()
        print("[SEARCH-DEBUG] Status message deleted")
    except Exception as e:
        print(f"[SEARCH-DEBUG] Error: {e}")
        import traceback
        print(f"[SEARCH-DEBUG] Traceback: {traceback.format_exc()}")
        try:
            await status_message.edit_text(f"❌ حدث خطأ أثناء البحث: {str(e)}")
        except:
            await message.reply_text(f"❌ حدث خطأ أثناء البحث: {str(e)}")

# معالجة جميع الرسائل النصية في الخاص (روابط أو بحث)
@app.on_message((filters.text & ~filters.command("start") & ~filters.regex(r"^/")) & ~filters.group)
async def handle_private_message(client: Client, message: Message):
    """معالجة الرسائل في الخاص: إذا كان رابطاً يتم تحميله، وإذا كان نصاً يتم البحث عنه"""
    text = message.text.strip()
    if not text:
        return

    # 1. التحقق إذا كان الرابط صالحاً
    if is_valid_url(text):
        print(f"[PRIVATE-HANDLER] Valid URL detected: {text}")
        await download_video(client, message)
        return

    # 2. إذا لم يكن رابطاً، يتم اعتباره طلب بحث (سواء بدأ بـ 'يوت' أو لا)
    print(f"[PRIVATE-HANDLER] Text detected, treating as search: {text}")
    search_query = text[3:].strip() if text.startswith("يوت") else text
    
    if not search_query:
        await message.reply_text("❌ يرجى كتابة ما تريد البحث عنه")
        return
        
    # التحقق من الاشتراك في القنوات الإجبارية قبل البحث
    user_id = message.from_user.id if message.from_user else message.chat.id
    is_subscribed, unsubscribed_channels = await check_subscription(client, user_id)
    
    if not is_subscribed:
        pending_search[user_id] = search_query
        
        channels_text = ""
        buttons = []
        for i, channel in enumerate(unsubscribed_channels, 1):
            channels_text += f"{i}. {channel['title']} (@{channel['username']})\n"
            buttons.append([InlineKeyboardButton(text=f"الاشتراك في {channel['title']}", url=f"https://t.me/{channel['username']}")])
        
        buttons.append([InlineKeyboardButton(text="تحقق من الاشتراك", callback_data="check_subscription")])
        reply_markup = InlineKeyboardMarkup(buttons)
        
        await message.reply_text(
            f"🔒 يجب عليك الاشتراك في القنوات التالية لاستخدام البوت:\n\n{channels_text}\n"
            "بعد الاشتراك، اضغط على زر \"تحقق من الاشتراك\" لمتابعة استخدام البوت.",
            reply_markup=reply_markup
        )
        return

    await process_search_query(client, message, search_query)

# معالجة الرسائل في المجموعات (روابط أو أمر يوت فقط)
@app.on_message((filters.regex(r"^\s*يوت\s+.+") | (filters.text & ~filters.command("start") & ~filters.regex(r"^/"))) & filters.group)
async def handle_group_message(client: Client, message: Message):
    """معالجة الرسائل في المجموعات: يستجيب فقط للروابط أو لأمر 'يوت'"""
    text = message.text.strip()
    if not text:
        return

    # 1. إذا كان يبدأ بـ 'يوت' -> بحث
    if text.startswith("يوت"):
        search_query = text[3:].strip()
        if not search_query:
            await message.reply_text("❌ يرجى كتابة ما تريد البحث عنه بعد كلمة 'يوت'")
            return
        await process_search_query(client, message, search_query)
        return

    # 2. إذا كان رابطاً -> تحميل
    if is_valid_url(text):
        await download_video(client, message)
        return

    # 3. غير ذلك -> تجاهل الرسالة تماماً
    return


def is_valid_url(text):
    """التحقق مما إذا كان النص يبدو كرابط حقيقي"""
    # يجب أن يبدأ النص بـ http://, https://, أو www.
    text_lower = text.lower()
    if not (text_lower.startswith('http://') or 
            text_lower.startswith('https://') or 
            text_lower.startswith('www.')):
        return False
    
    # يجب أن يحتوي على نقطة بعد المخطط أو www (لنطاقات مثل .com, .org, إلخ)
    if 'www.' in text_lower:
        # يجب أن يكون هناك شيء بعد www. ونقطة بعد ذلك
        if not text_lower.replace('www.', '', 1).__contains__('.'):
            return False
    else:
        # للروابط التي تبدأ بـ http/https، يجب أن تكون هناك نقطة بعد المخطط
        protocol_end = text_lower.find('://') + 3 if '://' in text_lower else 0
        if protocol_end >= len(text_lower) or '.' not in text_lower[protocol_end:]:
            return False
    
    # تجنب معالجة الأوامر الشائعة التي قد تبدو مثل الروابط بالخطأ
    common_non_urls = ['/', '\\', '.', '..', '...', ':', ';', '،', '؟', '!', '@', '#', '$', '%', '^', '&', '*', '(', ')', '_', '+', '=', '[', ']', '{', '}', '|', '\\', '"', "'", '<', '>', ',', '?', ' ']
    if text in common_non_urls or len(text) < 10:  # الروابط الحقيقية عادة أطول من 10 أحرف
        return False
        
    return True

# تشغيل البوت
if __name__ == "__main__":
    print("Bot is running successfully...")
    print("Waiting for messages from Telegram...")
    print("Try sending /start or a video link to the bot in Telegram")
    app.run()
