#!/usr/bin/env python3
"""
ميزة التاك والمنشن - UserBot Factory
تحتوي على أوامر منشن الأعضاء وتبليغ المشرفين
"""

import asyncio
from datetime import datetime
from telethon import events
from telethon.tl.types import ChannelParticipantsAdmins
from telethon.errors import ChatAdminRequiredError, FloodWaitError

# متغيرات عامة
active_mention_tasks = {}

def init_feature(client):
    """تسجيل أوامر التاك والمنشن"""
    
    @client.on(events.NewMessage(pattern=r'^\.all(?: (.+))?$', outgoing=True))
    async def tag_all_command(event):
        """أمر منشن جميع الأعضاء - انجليزي"""
        await handle_tag_all(event)
    
    @client.on(events.NewMessage(pattern=r'^\.تاك(?: (.+))?$', outgoing=True))
    async def tag_all_arabic(event):
        """أمر منشن جميع الأعضاء - عربي"""
        await handle_tag_all(event)
    
    @client.on(events.NewMessage(pattern=r'^\.ايقاف التاك$', outgoing=True))
    async def stop_tag_command(event):
        """إيقاف عملية التاك"""
        chat_id = event.chat_id
        
        if chat_id not in active_mention_tasks:
            await event.edit("❌ **لا يوجد عملية تاك نشطة لإيقافها**")
            return
        
        # إيقاف المهمة
        active_mention_tasks[chat_id] = False
        await event.edit("✅ **تم إيقاف عملية التاك بنجاح**")
        
        # تنظيف القائمة بعد ثانيتين
        await asyncio.sleep(2)
        if chat_id in active_mention_tasks:
            del active_mention_tasks[chat_id]
    
    @client.on(events.NewMessage(pattern=r'^\.منشن(?: (.+))?$', outgoing=True))
    async def mention_user(event):
        """منشن شخص محدد"""
        if event.is_reply:
            reply_msg = await event.get_reply_message()
            user = await reply_msg.get_sender()
            if user:
                first_name = user.first_name or "مستخدم"
                mention = f"[{first_name}](tg://user?id={user.id})"
                
                custom_text = event.pattern_match.group(1)
                if custom_text:
                    await event.edit(f"[{custom_text}](tg://user?id={user.id})")
                else:
                    await event.edit(mention)
            else:
                await event.edit("**↢ لم أتمكن من الحصول على معلومات المستخدم 💢**")
        else:
            text = event.pattern_match.group(1)
            if not text:
                await event.edit("**↢ استخدم الأمر بالرد على رسالة أو أضف معرف/ايدي المستخدم 💢**")
                return
            
            try:
                # محاولة البحث عن المستخدم
                user = await client.get_entity(text)
                first_name = user.first_name or "مستخدم"
                mention = f"[{first_name}](tg://user?id={user.id})"
                await event.edit(mention)
            except Exception as e:
                await event.edit(f"**↢ خطأ في العثور على المستخدم : ** `{str(e)}`")
    
    @client.on(events.NewMessage(pattern=r'^\.تبليغ$', outgoing=True))
    async def notify_admins(event):
        """تبليغ المشرفين"""
        if event.is_private:
            await event.edit("**↢ هذا الأمر يعمل في المجموعات والقنوات فقط 💢**")
            return
        
        try:
            # بناء رسالة التبليغ
            mentions = "**- انتباه للمشرفين 🚨 - تم تبليغكم **\n@admin"
            
            # جلب المشرفين وإضافة منشن خفي لكل واحد
            async for admin in client.iter_participants(event.chat_id, filter=ChannelParticipantsAdmins):
                if not getattr(admin, 'bot', False):  # تجاهل البوتات
                    mentions += f"[\u2063](tg://user?id={admin.id})"
            
            # إرسال الرسالة
            if event.is_reply:
                reply_to_msg = await event.get_reply_message()
                await client.send_message(event.chat_id, mentions, reply_to=reply_to_msg.id)
            else:
                await client.send_message(event.chat_id, mentions)
            
            # حذف الأمر الأصلي
            await event.delete()
            
        except ChatAdminRequiredError:
            await event.edit("**↢ تحتاج صلاحيات إدارية لاستخدام هذا الأمر 💢**")
        except Exception as e:
            await event.edit(f"**↢ خطأ في تبليغ المشرفين 💢:** `{str(e)}`")

async def handle_tag_all(event):
    """دالة مشتركة لمعالجة أمر تاك الكل"""
    if event.is_private:
        await event.edit("**↢ هذا الأمر يعمل في المجموعات والقنوات فقط 💢**")
        return
    
    chat_id = event.chat_id
    
    # التحقق من وجود مهمة نشطة
    if chat_id in active_mention_tasks and active_mention_tasks[chat_id]:
        await event.edit("**↢ يوجد عملية تاك نشطة بالفعل في هذه المجموعة ⚠️**\n**للايقاف استخدم :** `.ايقاف التاك`")
        return
    
    # تحديد نوع الرسالة
    custom_text = event.pattern_match.group(1)
    reply_to_msg = None
    
    if event.is_reply and not custom_text:
        # الرد على رسالة
        reply_to_msg = await event.get_reply_message()
        mode = "reply"
    elif custom_text:
        # رسالة مخصصة
        mode = "text"
    else:
        await event.edit("**↢ استخدم الأمر بالرد على رسالة أو أضف نص**\n\n**مثال :** `.تاك السلام عليكم`")
        return
    
    # بدء عملية التاك
    active_mention_tasks[chat_id] = True
    await event.edit("**↢ بدء عملية التاك 🩷...**")
    
    try:
        user_count = 0
        mention_text = ""
        batch_size = 5  # عدد المستخدمين في كل رسالة
        
        async for user in event.client.iter_participants(chat_id):
            # التحقق من إيقاف المهمة
            if chat_id not in active_mention_tasks or not active_mention_tasks[chat_id]:
                await event.edit("**↢ تم إيقاف عملية التاك 🕵️**")
                return
            
            # تجاهل البوتات
            if getattr(user, 'bot', False):
                continue
            
            # إضافة المستخدم للقائمة
            first_name = user.first_name or "مستخدم"
            mention_text += f"• [{first_name}](tg://user?id={user.id})\n"
            user_count += 1
            
            # إرسال كل 5 مستخدمين
            if user_count % batch_size == 0:
                if mode == "text":
                    full_message = f"{mention_text}\n**الرسالة 📝:** {custom_text}"
                else:
                    full_message = mention_text
                
                if mode == "reply" and reply_to_msg:
                    await event.client.send_message(chat_id, full_message, reply_to=reply_to_msg.id)
                else:
                    await event.client.send_message(chat_id, full_message)
                
                mention_text = ""
                await asyncio.sleep(2)  # تجنب الفلود
        
        # إرسال المتبقي
        if mention_text:
            if mode == "text":
                full_message = f"{mention_text}\n**الرسالة 📝:** {custom_text}"
            else:
                full_message = mention_text
            
            if mode == "reply" and reply_to_msg:
                await event.client.send_message(chat_id, full_message, reply_to=reply_to_msg.id)
            else:
                await event.client.send_message(chat_id, full_message)
        
        # إنهاء المهمة
        active_mention_tasks[chat_id] = False
        await event.edit(f"↢ **تم الانتهاء من تاك {user_count} عضو ✅**")
        
    except FloodWaitError as e:
        await event.edit(f"**↢ يجب الانتظار {e.seconds} ثانية قبل المحاولة مرة أخرى ✅**")
        active_mention_tasks[chat_id] = False
    except Exception as e:
        await event.edit(f"**↢ خطأ في عملية التاك ❌:** `{str(e)}`")
        active_mention_tasks[chat_id] = False
    finally:
        # تنظيف
        if chat_id in active_mention_tasks:
            del active_mention_tasks[chat_id]

def get_commands_list():
    """قائمة أوامر التاك والمنشن"""
    return {
        "التاك والمنشن": [
            "• `.تاك [النص]` - منشن جميع الأعضاء مع رسالة",
            "• `.all [النص]` - منشن جميع الأعضاء (انجليزي)",
            "• `.ايقاف التاك` - إيقاف عملية التاك النشطة",
            "• `.منشن [الشخص]` - منشن شخص محدد",
            "• `.تبليغ` - تبليغ جميع المشرفين",
            "",
            "**- ملاحظات 🤍:**",
            "- يمكن استخدام التاك بالرد على رسالة",
            "- يمكن إضافة نص مخصص مع التاك",
            "- التبليغ يرسل إشعار لجميع المشرفين"
        ]
    }

# معلومات الميزة
__doc__ = """
ميزة التاك والمنشن الشاملة:

الأوامر المتاحة:
• .تاك [النص] - منشن جميع الأعضاء مع رسالة اختيارية
• .all [النص] - نفس الوظيفة باللغة الإنجليزية
• .ايقاف التاك - إيقاف عملية التاك النشطة
• .منشن [المستخدم] - منشن شخص محدد بالرد أو المعرف
• .تبليغ - تبليغ جميع المشرفين بطريقة ذكية

المميزات:
- يعمل في المجموعات والقنوات
- إمكانية الإيقاف في أي وقت
- حماية من الفلود
- منشن ذكي للمشرفين
- دعم الرد على الرسائل
"""
