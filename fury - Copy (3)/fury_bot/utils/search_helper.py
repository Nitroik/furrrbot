import yt_dlp
import asyncio

async def search_youtube(query):
    """يبحث في يوتيوب عن أفضل النتائج بناءً على الاستعلام"""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': 'in_playlist', # لجلب الروابط بسرعة دون تحميل بيانات الفيديو الكاملة
    }
    
    # استخدام yt-dlp للبحث (ytsearch)
    search_query = f"ytsearch5:{query}" # جلب أفضل 5 نتائج
    
    loop = asyncio.get_event_loop()
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(search_query, download=False))
            
            results = []
            if 'entries' in info:
                for entry in info['entries']:
                    results.append({
                        'title': entry.get('title'),
                        'url': f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'duration': entry.get('duration')
                    })
            return results
    except Exception as e:
        print(f"Search error: {e}")
        return None
