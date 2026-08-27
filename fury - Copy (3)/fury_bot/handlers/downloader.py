from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from utils.helpers import get_video_info, download_media
import os

router = Router()

# قاموس لتخزين الروابط مؤقتاً لتجنب مشكلة BUTTON_DATA_INVALID
url_storage = {}
import uuid

@router.callback_query(F.data == "menu_download")
async def download_menu(callback: types.CallbackQuery):
    await callback.message.answer("🔗 **أرسل لي الآن رابط الفيديو الذي تريد تحميله من (تيك توك، يوتيوب، إنستغرام، ثريدز... إلخ):**", parse_mode="Markdown")
    await callback.answer()

@router.message(F.text.contains("http"))
async def handle_link(message: types.Message, bot):
    url = message.text
    waiting_msg = await message.answer("🔍 **جاري فحص الرابط واستخراج البيانات...**", parse_mode="Markdown")
    
    info = await get_video_info(url)
    
    if not info:
        await waiting_msg.edit_text("❌ **عذراً، لم أتمكن من العثور على فيديو في هذا الرابط أو أن المنصة غير مدعومة.**", parse_mode="Markdown")
        return

    # توليد معرف قصير للرابط لتجنب مشكلة حجم بيانات الزر
    url_id = str(uuid.uuid4())[:8]
    url_storage[url_id] = url

    # تخصيص خيارات الاستلام (فيديو أو صوت)
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="📹 فيديو (جودة أصلية)", callback_data=f"dl_video|{url_id}"),
        types.InlineKeyboardButton(text="🎧 صوت (MP3)", callback_data=f"dl_audio|{url_id}")
    )

    await waiting_msg.edit_text(
        f"✅ **تم العثور على المقطع!**\n\n"
        f"📝 **العنوان:** {info['title']}\n"
        f"⏱ **المدة:** {info['duration']} ثانية\n\n"
        f"**اختر كيف تريد استلام الملف:**",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data.startswith("dl_"))
async def process_download(callback: types.CallbackQuery, bot):
    action, url_id = callback.data.split("|")
    url = url_storage.get(url_id)
    
    if not url:
        await callback.answer("❌ انتهت صلاحية الرابط، يرجى إرساله مرة أخرى.")
        return

    mode = 'video' if action == "dl_video" else 'audio'
    
    await callback.answer("🚀 **بدأت عملية التحميل والمعالجة...**", show_alert=False)
    
    status_msg = await callback.message.answer("⏳ **جاري المعالجة بأقصى سرعة...**", parse_mode="Markdown")
    
    file_path = await download_media(url, mode=mode)
    
    if file_path and os.path.exists(file_path):
        try:
            if mode == 'video':
                await bot.send_video(callback.message.chat.id, types.FSInputFile(file_path), caption="✨ تم التحميل بواسطة بوت الفخامة!")
            else:
                await bot.send_audio(callback.message.chat.id, types.FSInputFile(file_path), caption="🎧 استخراج صوتي عالي الدقة")
            
            await status_msg.delete()
        except Exception as e:
            await status_msg.edit_text(f"❌ حدث خطأ أثناء إرسال الملف: {e}")
        finally:
            # استخدام try-except عند الحذف لتجنب PermissionError في ويندوز
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except PermissionError:
                # إذا كان الملف مستخدماً، سنحاول حذفه لاحقاً أو نتجاهله حالياً
                print(f"Could not delete {file_path} immediately, it will be cleaned up later.")
    else:
        await status_msg.edit_text("❌ **فشل تحميل الملف، يرجى المحاولة لاحقاً.**")
