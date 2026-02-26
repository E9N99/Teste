from telethon import events, Button
import os

# التوكن المحدد من قبل المستخدم
DEFAULT_INLINE_TOKEN = "8472892536:AAF2BOUZGSaGt9v3xrxRcnl7i2KuaRi4IsI"

def init_experience(user_bot_instance):
    """
    ملف تجربة: إضافة وظائف الإنلاين والرسائل التفاعلية
    تحديث 2026: استخدام معالجات الأحداث الحديثة والأزرار التفاعلية
    """
    client = user_bot_instance.client
    
    @client.on(events.NewMessage(pattern=r"^\.تجربه$|^\.تجربة$"))
    async def experience_handler(event):
        if not event.out:
            return
            
        help_text = (
            "**👋 أهلاً بك في نظام المساعدة المتقدم (2026)**\n\n"
            "لقد تم ربط حسابك بنجاح. يمكنك الآن إعداد ميزة الإنلاين (Inline) لتعمل الأزرار التفاعلية بشكل كامل.\n\n"
            "**💡 كيف أقوم بتفعيل الإنلاين؟**\n"
            "1. اذهب إلى البوت @BotFather\n"
            "2. أرسل الأمر `/setinline` واختر بوتك.\n"
            "3. أرسل أي نص (مثلاً: `اوامري`) كـ Placeholder.\n"
            "4. مبروك! الآن يمكنك استخدام الأزرار في حسابك."
        )
        
        buttons = [
            [Button.url("🤖 اذهب لـ BotFather", "https://t.me/BotFather")],
            [Button.url("📢 قناة السورس", "https://t.me/Tepthon")],
            [Button.inline("✅ تم الإعداد", b"inline_setup_done")]
        ]
        
        await event.edit(help_text, buttons=buttons)

    @client.on(events.CallbackQuery(data=b"inline_setup_done"))
    async def callback_handler(event):
        await event.answer("✨ رائع! تم تفعيل ميزة الإنلاين بنجاح.", alert=True)
        await event.edit("**✅ تمت العملية بنجاح!**\n\nيمكنك الآن البدء باستخدام كامل مميزات اليوزر بوت.")

print("✅ تم تحميل ملف 'تجربه' بنجاح مع التوكن المحدد.")
