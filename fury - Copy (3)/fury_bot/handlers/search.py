from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from utils.search_helper import search_youtube
import asyncio

router = Router()

@router.callback_query(F.data == "menu_search")
async def search_menu(callback: types.CallbackQuery):
    await callback.message.answer("🔍 **أدخل الآن اسم الأغنية أو الفيديو الذي تبحث عنه في يوتيوب:**", parse_mode="Markdown")
    await callback.answer()

@router.message(F.text & ~F.text.contains("http")) # البحث فقط للرسائل التي لا تحتوي على روابط
async def handle_search(message: types.Message, bot):
    query = message.text
    waiting_msg = await message.answer(f"🔎 **جاري البحث عن: {query}...**", parse_mode="Markdown")
    
    results = await search_youtube(query)
    
    if not results:
        await waiting_msg.edit_text("❌ **عذراً، لم أجد أي نتائج تطابق بحثك.**", parse_mode="Markdown")
        return

    # عرض النتائج في قائمة تفاعلية
    builder = InlineKeyboardBuilder()
    
    text = "🎯 **إليك أفضل النتائج التي وجدتها:**\n\n"
    for i, res in enumerate(results, 1):
        text += f"{i}. {res['title']}\n"
        # نمرر الرابط في الـ callback_data ليتم التعامل معه في handler التحميل
        builder.row(types.InlineKeyboardButton(
            text=f"📥 تحميل النتيجة {i}", 
            callback_data=f"dl_video|{res['url']}" 
        ))

    await waiting_msg.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
