#!/usr/bin/env python3
"""
ميزة حفظ المحتوى المقيد - .حفظ
نظام حفظ المحتوى من القنوات والمجموعات المقيدة (عامة وخاصة)
"""

import os
import asyncio
import re
from telethon import events, Button
from telethon.tl.types import MessageMediaDocument, MessageMediaPhoto
from المميزات.handler_registry import safe_register_handler

# نمط استخراج الرابط
LINK_PATTERN = r'^\.حفظ\s+(https?://t\.me/(?:c/)?([^/]+)/(\d+))$'

async def setup_handlers(client):
    """إعداد معالجات أوامر حفظ المحتوى"""
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/حفظ_المحتوى.py', pattern=LINK_PATTERN, outgoing=True)
    async def save_restricted_handler(event):
        """معالج أمر حفظ المحتوى المقيد"""
        try:
            link = event.pattern_match.group(1)
            chat_id_str = event.pattern_match.group(2)
            msg_id = int(event.pattern_match.group(3))
            
            await event.edit("⏳ **جاري جلب المحتوى المقيد...**")
            
            # تحديد المعرف الصحيح للدردشة
            if "/c/" in link:
                # قناة أو مجموعة خاصة
                chat_id = int("-100" + chat_id_str)
            else:
                # قناة أو مجموعة عامة
                chat_id = chat_id_str
            
            try:
                # جلب الرسالة
                msg = await client.get_messages(chat_id, ids=msg_id)
                
                if not msg:
                    await event.edit("❌ **لم يتم العثور على الرسالة!**\nتأكد من أنك مشترك في القناة/المجموعة.")
                    return

                if not msg.media:
                    if msg.text:
                        await event.edit(f"📝 **نص الرسالة:**\n\n{msg.text}")
                    else:
                        await event.edit("❌ **الرسالة لا تحتوي على وسائط أو نص.**")
                    return

                # معالجة روابط المواقع (WebPage) التي لا تعتبر ملفات قابلة للإرسال
                from telethon.tl.types import MessageMediaWebPage
                if isinstance(msg.media, MessageMediaWebPage):
                    if msg.text:
                        await event.edit(f"📝 **نص الرسالة:**\n\n{msg.text}")
                    else:
                        await event.edit("❌ **هذا رابط ويب وليس وسائط قابلة للحفظ.**")
                    return

                await event.edit("⬇️ **جاري تحميل الوسائط...**")
                
                # تحميل الوسائط وإرسالها
                # ملاحظة: نرسلها مباشرة لتجنب القيود
                await client.send_file(
                    'me', # إرسالها للرسائل المحفوظة أو لنفس الشخص
                    msg.media,
                    caption=msg.text or "تم حفظ المحتوى المقيد بواسطة تيبثون"
                )
                
                # إرسالها للمستخدم في الدردشة الحالية أيضاً
                await client.send_message(
                    event.chat_id,
                    "✅ **تم جلب المحتوى بنجاح!**\nسيتم إرساله الآن:",
                    reply_to=event.id
                )
                
                await client.send_file(
                    event.chat_id,
                    msg.media,
                    caption=msg.text or "تم حفظ المحتوى المقيد"
                )
                
                await event.delete()
                
            except Exception as e:
                error_msg = str(e)
                if "ChannelPrivateError" in error_msg:
                    await event.edit("❌ **خطأ:** القناة خاصة وأنت لست عضواً فيها.")
                else:
                    await event.edit(f"❌ **حدث خطأ:** `{error_msg}`")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع:** `{str(e)}`")

    print("✅ [حفظ المحتوى] تم تحميل الميزة بنجاح")
