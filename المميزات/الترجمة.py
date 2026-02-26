#!/usr/bin/env python3
"""
ميزة الترجمة
============
ترجمة النصوص من أي لغة إلى العربية
"""

from telethon import events
from deep_translator import GoogleTranslator

def init_feature(user_bot_instance):
    """تهيئة ميزة الترجمة"""
    client = user_bot_instance.ensure_client()
    
    @client.on(events.NewMessage(pattern=r'^\.ترجمه(.*)$', outgoing=True))
    async def translate_handler(event):
        """معالج أمر الترجمة"""
        try:
            text_to_translate = event.pattern_match.group(1).strip()
            
            if event.is_reply:
                reply = await event.get_reply_message()
                if reply and reply.text:
                    text_to_translate = reply.text
            
            if not text_to_translate:
                await event.edit(
                    "📝 **أمر الترجمة**\n\n"
                    "**الاستخدام:**\n"
                    "• `.ترجمه Hello World` - ترجمة نص مباشر\n"
                    "• `.ترجمه` + رد على رسالة - ترجمة الرسالة\n\n"
                    "**ملاحظة:** يتم الترجمة تلقائياً إلى العربية"
                )
                return
            
            await event.edit("🔄 جاري الترجمة...")
            
            translator = GoogleTranslator(source='auto', target='ar')
            translated = translator.translate(text_to_translate)
            
            if not translated:
                await event.edit("❌ فشل في الترجمة")
                return
            
            detected_lang = translator.source
            lang_names = {
                'en': 'الإنجليزية',
                'fr': 'الفرنسية',
                'de': 'الألمانية',
                'es': 'الإسبانية',
                'it': 'الإيطالية',
                'pt': 'البرتغالية',
                'ru': 'الروسية',
                'zh': 'الصينية',
                'ja': 'اليابانية',
                'ko': 'الكورية',
                'tr': 'التركية',
                'fa': 'الفارسية',
                'ur': 'الأردية',
                'hi': 'الهندية',
                'id': 'الإندونيسية',
                'nl': 'الهولندية',
                'pl': 'البولندية',
                'ar': 'العربية'
            }
            
            lang_display = lang_names.get(detected_lang, detected_lang)
            
            result = (
                f"🌐 **الترجمة**\n\n"
                f"📥 **النص الأصلي** ({lang_display}):\n"
                f"`{text_to_translate[:500]}{'...' if len(text_to_translate) > 500 else ''}`\n\n"
                f"📤 **الترجمة** (العربية):\n"
                f"{translated}"
            )
            
            await event.edit(result)
            
        except Exception as e:
            await event.edit(f"❌ خطأ في الترجمة: {str(e)[:100]}")
    
    print("✅ تم تحميل ميزة الترجمة (.ترجمه)")
