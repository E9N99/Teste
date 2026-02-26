            #!/usr/bin/env python3
"""
ميزة حفظ الرسائل الذاتية التدمير - UserBot Factory
نظام شامل لحفظ الرسائل الذاتية تلقائياً أو يدوياً
"""

import os
import asyncio
from datetime import datetime
from telethon import events
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active

# إعدادات الميزة
saved_media_folder = "saved_media"

def load_auto_save_settings():
    """تحميل إعدادات الحفظ التلقائي من الملف"""
    try:
        return load_data('auto_save_settings', {})
    except Exception:
        return {}

def save_auto_save_settings(settings):
    """حفظ إعدادات الحفظ التلقائي في الملف"""
    try:
        save_data('auto_save_settings', settings)
        return True
    except Exception:
        return False

def is_auto_save_enabled(user_id):
    """فحص إذا كان الحفظ التلقائي مفعل للمستخدم"""
    settings = load_auto_save_settings()
    return settings.get(str(user_id), False)

def set_auto_save_enabled(user_id, enabled):
    """تفعيل أو تعطيل الحفظ التلقائي للمستخدم"""
    settings = load_auto_save_settings()
    settings[str(user_id)] = enabled
    return save_auto_save_settings(settings)

def init_feature(client, user_id, owner_name):
    """تسجيل أوامر حفظ الذاتية"""
    
    # إنشاء مجلد الحفظ إذا لم يكن موجود
    if not os.path.exists(saved_media_folder):
        os.makedirs(saved_media_folder)
    
    @client.on(events.NewMessage(pattern=r'^\.ذاتيه$', outgoing=True))
    async def save_disappearing_manual(event):
        """حفظ رسالة ذاتية يدوياً"""
        if not event.is_reply:
            await event.edit("**↢ استخدم الأمر بالرد على رسالة ذاتية 💢**")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            
            # التحقق من أن الرسالة ذاتية (دعم الطرق الجديدة والقديمة)
            is_disappearing = False
            ttl_value = 0
            
            # فحص الطريقة الجديدة أولاً
            if hasattr(reply_msg, 'ttl_period') and reply_msg.ttl_period:
                is_disappearing = True
                ttl_value = reply_msg.ttl_period
            # ثم فحص الطريقة القديمة
            elif reply_msg.media and hasattr(reply_msg.media, 'ttl_seconds') and reply_msg.media.ttl_seconds:
                is_disappearing = True
                ttl_value = reply_msg.media.ttl_seconds
            
            if not is_disappearing:
                await event.edit("**↢ عـذرا : هذه ليست رسالة ذاتية التدمير ⚠️**")
                return
            
            # حذف الرسالة فوراً ⚡
            await event.delete()
            
            # تحميل الميديا
            media_path = await reply_msg.download_media(file=saved_media_folder)
            
            if media_path:
                # إرسال نسخة للرسائل المحفوظة
                sender = await reply_msg.get_sender()
                sender_name = sender.first_name if sender.first_name else "مجهول"
                
                # تقليص اسم المرسل إذا كان طويلاً (حد 50 حرف)
                if len(sender_name) > 50:
                    sender_name = sender_name[:47] + "..."
                
                caption = f"**↢ تم حفظ ذاتية جديدة 📁**\n\n"
                caption += f"**- المرسل :** [{sender_name}](tg://user?id={sender.id})\n"
                caption += f"**- التاريخ :** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                caption += f"**- مدة التدمير :** {ttl_value} ثانية"
                
                # حساب الحد الأقصى المتبقي للنص (Telegram limit: 1024)
                base_length = len(caption)
                max_message_length = 1024 - base_length - 15  # 15 للـ "\n💬 **النص:** "
                
                if reply_msg.message:
                    message_text = reply_msg.message
                    if len(message_text) > max_message_length:
                        message_text = message_text[:max_message_length-3] + "..."
                    caption += f"\n💬 **النص:** {message_text}"
                
                await client.send_file("me", media_path, caption=caption)
                
                # حذف الملف المؤقت
                try:
                    os.remove(media_path)
                except:
                    pass
            else:
                # فشل في تحميل الميديا - إرسال تنبيه للرسائل المحفوظة
                await client.send_message("me", "❌ **فشل في تحميل الرسالة الذاتية**\n\n⚠️ قد تكون الميديا غير مدعومة أو انتهت صلاحيتها")
                
        except Exception as e:
            # في حالة الخطأ، إرسال رسالة للرسائل المحفوظة
            await client.send_message("me", f"**↢ خطأ في حفظ الرسالة الذاتية :** `{str(e)}`")
    
    @client.on(events.NewMessage(pattern=r'^\.تفعيل الذاتيه$', outgoing=True))
    async def enable_auto_save(event):
        """تفعيل الحفظ التلقائي للرسائل الذاتية"""
        
        if is_auto_save_enabled(user_id):
            await event.edit("**↢ الحفظ التلقائي للرسائل الذاتية مُفعل بالفعل ✅.**")
            return
        
        if set_auto_save_enabled(user_id, True):
            await event.edit("**↢ تم تفعيل الحفظ التلقائي للرسائل الذاتية ✅**\n\n")
        else:
            await event.edit("**↢ خطأ في حفظ الإعدادات ❌**")
    
    @client.on(events.NewMessage(pattern=r'^\.تعطيل الذاتيه$', outgoing=True))
    async def disable_auto_save(event):
        """تعطيل الحفظ التلقائي للرسائل الذاتية"""
        
        if not is_auto_save_enabled(user_id):
            await event.edit("**↢ الحفظ التلقائي للرسائل الذاتية معطل بالفعل ✅**")
            return
        
        if set_auto_save_enabled(user_id, False):
            await event.edit("**↢ تم تعطيل الحفظ التلقائي للرسائل الذاتية**")
        else:
            await event.edit("**↢ خطأ في حفظ الإعدادات ❌**")
    
    @client.on(events.NewMessage(pattern=r'^\.حالة الذاتيه$', outgoing=True))
    async def check_auto_save_status(event):
        """فحص حالة الحفظ التلقائي"""
        status = "مُفعل ✅" if is_auto_save_enabled(user_id) else "معطل ❌"
        
        await event.edit(f"**↢ حالة الحفظ التلقائي للرسائل الذاتية 📊:**\n\n"
                        f"**الحالة :** {status}\n\n"
                        f"**الأوامر المتاحة:**\n"
                        f"• `.تفعيل الذاتيه` - تفعيل الحفظ التلقائي\n"
                        f"• `.تعطيل الذاتيه` - تعطيل الحفظ التلقائي\n"
                        f"• `.ذاتيه` - حفظ رسالة ذاتية يدوياً")
    
    # معالج الرسائل الذاتية الواردة (للحفظ التلقائي)
    @client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def auto_save_handler(event):
        """معالج الحفظ التلقائي للرسائل الذاتية"""
        
        # التحقق من تفعيل الحفظ التلقائي للمستخدم الحالي
        if not is_auto_save_enabled(user_id):
            return
        
        # فحص الاتصال أولاً
        try:
            if not client.is_connected():
                return
        except:
            return
        
        # التحقق من أن الرسالة ذاتية (دعم الطرق الجديدة والقديمة)
        is_disappearing = False
        ttl_value = 0
        
        # الحصول على كائن الرسالة
        msg = event.message if hasattr(event, 'message') else event
        
        # فحص الطريقة الجديدة أولاً
        if hasattr(msg, 'ttl_period') and msg.ttl_period:
            is_disappearing = True
            ttl_value = msg.ttl_period
        # ثم فحص الطريقة القديمة
        elif event.media and hasattr(event.media, 'ttl_seconds') and event.media.ttl_seconds:
            is_disappearing = True
            ttl_value = event.media.ttl_seconds
        
        if not is_disappearing:
            return
        
        # تجاهل رسائل البوتات
        try:
            sender = await event.get_sender()
            if getattr(sender, 'bot', False):
                return
        except (ConnectionError, Exception):
            return
        
        # إعداد معلومات المرسل (قبل try لتجنب UnboundLocalError)
        sender_name = sender.first_name if sender.first_name else "مجهول"
        
        try:
            # تحميل الميديا
            media_path = await event.download_media(file=saved_media_folder)
            
            if media_path:
                
                # تقليص اسم المرسل إذا كان طويلاً (حد 50 حرف)
                if len(sender_name) > 50:
                    sender_name = sender_name[:47] + "..."
                
                # إعداد النص المرافق
                caption = f"**↢ حفظ تلقائي للرسالة الذاتية  🖼️**\n\n"
                caption += f"**- المرسل 👤:** [{sender_name}](tg://user?id={sender.id})\n"
                caption += f"**- التاريخ 📅:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                caption += f"**مدة التدمير ⏰:** {ttl_value} ثانية"
                
                # حساب الحد الأقصى المتبقي للنص (Telegram limit: 1024)
                base_length = len(caption)
                max_message_length = 1024 - base_length - 15  # 15 للـ "\n💬 **النص:** "
                
                if event.message and event.message.message:
                    message_text = event.message.message
                    if len(message_text) > max_message_length:
                        message_text = message_text[:max_message_length-3] + "..."
                    caption += f"\n**النص 💬:** {message_text}"
                
                # إرسال للرسائل المحفوظة
                await client.send_file("me", media_path, caption=caption)
                
                # حذف الملف المؤقت
                try:
                    os.remove(media_path)
                except:
                    pass
                    
        except Exception as e:
            # إرسال تقرير خطأ للرسائل المحفوظة
            error_msg = f"**↢ خطأ في الحفظ التلقائي 💢**\n\n"
            error_msg += f"**المرسل 👤:** [{sender_name}](tg://user?id={sender.id})\n"
            error_msg += f"**الوقت 📅:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            error_msg += f"**الخطأ 🔍:** `{str(e)}`"
            
            await client.send_message("me", error_msg)

def get_commands_list():
    """قائمة أوامر حفظ الذاتية"""
    return {
        "حفظ الرسائل الذاتية": [
            "• `.ذاتيه` - حفظ رسالة ذاتية يدوياً (بالرد)",
            "• `.تفعيل الذاتيه` - تفعيل الحفظ التلقائي",
            "• `.تعطيل الذاتيه` - تعطيل الحفظ التلقائي", 
            "• `.حالة الذاتيه` - فحص حالة الحفظ التلقائي",
            "",
            "**💡 ملاحظات:**",
            "- يتم حفظ الرسائل في الرسائل المحفوظة",
            "- الحفظ التلقائي يعمل في الرسائل الخاصة فقط",
            "- يحفظ الصور والفيديوهات والملفات الذاتية"
        ]
    }

# معلومات الميزة
__doc__ = """
نظام حفظ الرسائل الذاتية التدمير:

الأوامر المتاحة:
• .ذاتيه - حفظ رسالة ذاتية يدوياً بالرد عليها
• .تفعيل الذاتيه - تفعيل الحفظ التلقائي للرسائل الذاتية
• .تعطيل الذاتيه - تعطيل الحفظ التلقائي
• .حالة الذاتيه - فحص حالة النظام

المميزات:
- حفظ تلقائي لجميع الرسائل الذاتية الواردة
- حفظ يدوي للرسائل المحددة
- حفظ معلومات المرسل والوقت
- دعم جميع أنواع الميديا
- حفظ آمن في الرسائل المحفوظة
"""
