from aiogram import Router, types, F
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import BOT_TOKEN, REQUIRED_CHANNELS

router = Router()

async def check_subscription(bot, user_id):
    for channel in REQUIRED_CHANNELS:
        try:
            member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
            if member.status == 'left':
                return False
        except Exception:
            return False
    return True

@router.message(CommandStart())
async def cmd_start(message: types.Message, bot):
    is_subscribed = await check_subscription(bot, message.from_user.id)
    
    if not is_subscribed:
        builder = InlineKeyboardBuilder()
        for channel in REQUIRED_CHANNELS:
            builder.row(types.InlineKeyboardButton(text="اشترك هنا ✅", url=f"https://t.me/{channel.replace('@', '')}"))
        
        builder.row(types.InlineKeyboardButton(text="تحقق من الاشتراك 🔄", callback_data="verify_sub"))
        
        await message.answer(
            "⚠️ **أهلاً بك في نظام التحميل الفاخر!**\n\n"
            "من أجل استمرار الخدمة مجاناً للجميع، يرجى الاشتراك في القنوات الداعمة أولاً.",
            reply_markup=builder.as_markup(),
            parse_mode="Markdown"
        )
        return

    # قائمة قمرة القيادة (Cockpit Menu)
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="📥 تحميل رابط", callback_data="menu_download"),
        types.InlineKeyboardButton(text="🔍 بحث سريع", callback_data="menu_search")
    )
    builder.row(
        types.InlineKeyboardButton(text="⚙️ الإعدادات", callback_data="menu_settings"),
        types.InlineKeyboardButton(text="ℹ️ معلومات", callback_data="menu_info")
    )
    builder.row(types.InlineKeyboardButton(text="💎 نسخة الـ VIP", callback_data="menu_vip"))

    welcome_text = (
        "🚀 **مرحباً بك في قمرة قيادة بوت التحميل الفائق!**\n\n"
        "أنت الآن تتحكم في أقوى محرك تحميل على تلغرام. سرعة، خفة، ودقة عالية.\n\n"
        "**الخدمات المتاحة:**\n"
        "✅ تحميل من TikTok, YouTube, Instagram, Threads\n"
        "✅ استخراج صوت MP3 بجودة عالية\n"
        "✅ بحث داخلي مباشر\n"
        "✅ نظام معالجة متوازي لمنع الانهيار"
    )
    
    await message.answer(welcome_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

@router.callback_query(F.data == "verify_sub")
async def verify_sub_callback(callback: types.CallbackQuery, bot):
    is_subscribed = await check_subscription(bot, callback.from_user.id)
    if is_subscribed:
        await callback.answer("✅ تم التحقق بنجاح! يمكنك الآن استخدام البوت.")
        await cmd_start(callback.message, bot) # إظهار القائمة الرئيسية
        await callback.message.delete()
    else:
        await callback.answer("❌ أنت لم تشترك في جميع القنوات بعد!", show_alert=True)
