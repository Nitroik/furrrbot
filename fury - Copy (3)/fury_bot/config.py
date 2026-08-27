# config.py
import os

# توكن البوت من @BotFather
BOT_TOKEN = "8655735181:AAFzIiOzvct4liY05Tjd8aKNOfKP1-IZirg"

# معرفات القنوات للاشتراك الإجباري (قائمة)
REQUIRED_CHANNELS = ["@IQFURY", "@IQFURY1", "@IQFURY2", "@IQFURY3"]

# معرف مدير البوت (لإدارة النظام)
ADMIN_ID = 123456789

# مسار المجلد المؤقت للتحميلات
DOWNLOAD_PATH = "downloads/"

# إعدادات محرك التحميل
YDL_OPTIONS = {
    'format': 'best',
    'outtmpl': f'{DOWNLOAD_PATH}%(title)s.%(ext)s',
    'noplaylist': True,
    'quiet': True,
}
