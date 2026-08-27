import yt_dlp
import asyncio
import os
from config import DOWNLOAD_PATH

async def get_video_info(url):
    """يجلب معلومات الفيديو دون تحميله (الفحص الذكي)"""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'cookiefile': 'cookies.txt' if os.path.exists('cookies.txt') else None,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
    }
    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=False))
            return {
                'title': info.get('title', 'بدون عنوان'),
                'duration': info.get('duration'),
                'thumbnail': info.get('thumbnail'),
                'ext': info.get('ext', 'mp4')
            }
    except Exception as e:
        print(f"Error fetching info: {e}")
        return None

async def download_media(url, mode='video'):
    """
    يقوم بتحميل الميديا بناءً على النوع المختار
    mode: 'video' للتحميل الأصلي، 'audio' لاستخراج الصوت فقط
    """
    if not os.path.exists(DOWNLOAD_PATH):
        os.makedirs(DOWNLOAD_PATH)

    ydl_opts = {
        'outtmpl': f'{DOWNLOAD_PATH}%(title)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'cookiefile': 'cookies.txt' if os.path.exists('cookies.txt') else None,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
    }

    if mode == 'audio':
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        })
    else:
        ydl_opts.update({
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
        })

    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
            filename = ydl.prepare_filename(info)
            
            if mode == 'audio':
                filename = os.path.splitext(filename)[0] + '.mp3'
                
            return filename
    except Exception as e:
        print(f"Download error: {e}")
        return None
