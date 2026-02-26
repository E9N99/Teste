#!/usr/bin/env python3
"""
لوحة التحكم للمطورين
====================
لوحة تحكم خاصة بالمطورين @a_s_q و @Dev_Mido
تتضمن: جلب/رفع الجلسات، إدارة المساعدين
"""

import os
import pyzipper
import asyncio
from datetime import datetime
from telethon import events, Button

try:
    from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active
    MONGODB_HANDLER_AVAILABLE = True
except ImportError:
    MONGODB_HANDLER_AVAILABLE = False
    def load_data(collection, default):
        return default
    def save_data(collection, data):
        return False
    def is_mongodb_active():
        return False

DEVELOPERS = [1260465030, 8087077168]
ZIP_PASSWORD = b"@DevMido"
TEPTHON_HELP = "@TepthonHelp"

assistants_data = {}
_assistants_cache_time = 0
_CACHE_TTL = 300  # 5 دقائق

def load_assistants(force_reload=False):
    """تحميل بيانات المساعدين مع تخزين مؤقت لتحسين الأداء"""
    global assistants_data, _assistants_cache_time
    import time
    current_time = time.time()
    
    # إذا البيانات محملة مسبقاً ولم تنتهي صلاحيتها
    if not force_reload and assistants_data and (current_time - _assistants_cache_time) < _CACHE_TTL:
        return
    
    try:
        assistants_data = load_data('assistants_data', {"assistants": [], "permissions": {}})
        if not assistants_data:
            assistants_data = {"assistants": [], "permissions": {}}
        _assistants_cache_time = current_time
    except:
        assistants_data = {"assistants": [], "permissions": {}}

def save_assistants():
    """حفظ بيانات المساعدين وإعادة تحميل الـ Cache"""
    global _assistants_cache_time
    try:
        result = save_data('assistants_data', assistants_data)
        if result:
            _assistants_cache_time = 0  # إبطال الـ Cache لإجبار إعادة التحميل
            load_assistants(force_reload=True)  # إعادة تحميل فورية
        return result
    except:
        return False

def is_developer(user_id):
    """التحقق من كون المستخدم مطور"""
    return user_id in DEVELOPERS

def is_assistant(user_id):
    """التحقق من كون المستخدم مساعد - مع تخزين مؤقت"""
    load_assistants()  # سيستخدم الـ Cache تلقائياً
    return user_id in assistants_data.get("assistants", [])

def get_user_permissions(user_id):
    """الحصول على صلاحيات المستخدم - محسن للأداء"""
    if is_developer(user_id):
        return {
            "role": "مطور رئيسي",
            "can_lock": True,
            "can_unlock": True,
            "can_add_assistant": True,
            "can_remove_assistant": True,
            "can_get_sessions": True,
            "can_upload_sessions": True,
            "full_access": True
        }
    elif is_assistant(user_id):
        # لا حاجة لـ load_assistants() مرة أخرى - is_assistant() قامت بذلك
        return {
            "role": "مساعد مطور",
            "can_lock": True,
            "can_unlock": True,
            "can_add_assistant": False,
            "can_remove_assistant": False,
            "can_get_sessions": False,
            "can_upload_sessions": False,
            "full_access": False
        }
    else:
        return {
            "role": "مستخدم عادي",
            "can_lock": False,
            "can_unlock": False,
            "can_add_assistant": False,
            "can_remove_assistant": False,
            "can_get_sessions": False,
            "can_upload_sessions": False,
            "full_access": False
        }

def init_feature(client):
    """تهيئة ميزة لوحة التحكم"""
    
    load_assistants()
    
    @client.on(events.NewMessage(pattern=r'^\.التحكم$', incoming=True))
    async def control_panel_handler(event):
        """معالج أمر لوحة التحكم"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            return
        
        buttons = [
            [Button.inline("📦 جلب التخزين", data=b"get_sessions")],
            [Button.inline("📤 رفع تخزين", data=b"upload_sessions")],
            [Button.inline("👥 إدارة المساعدين", data=b"manage_assistants")],
            [Button.inline("📊 إحصائيات النظام", data=b"system_stats")],
            [Button.inline("🔒 حفظ المحتوى", data=b"save_restricted_help")]
        ]
        
        try:
            await event.respond(
                "🎛️ **لوحة تحكم المطورين**\n\n"
                "اختر العملية المطلوبة:",
                buttons=buttons
            )
        except Exception as e:
            print(f"⚠️ خطأ في عرض لوحة التحكم: {e}")
    
    @client.on(events.CallbackQuery(pattern=b"get_sessions"))
    async def get_sessions_callback(event):
        """جلب جميع ملفات الجلسات"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
        
        await event.answer("⏳ جاري جمع الجلسات...")
        
        try:
            session_files = [f for f in os.listdir('.') if f.endswith('.session')]
            
            if not session_files:
                await event.edit("❌ لا توجد ملفات جلسات")
                return
            
            zip_filename = f"sessions_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            
            with pyzipper.AESZipFile(zip_filename, 'w', compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as zipf:
                zipf.setpassword(ZIP_PASSWORD)
                for session_file in session_files:
                    zipf.write(session_file)
            
            await client.send_file(
                event.chat_id,
                zip_filename,
                caption=f"📦 **نسخة احتياطية للجلسات**\n\n"
                        f"📊 عدد الجلسات: {len(session_files)}\n"
                        f"🔐 محمي بكلمة مرور\n"
                        f"📅 التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
            
            os.remove(zip_filename)
            
            await event.edit("✅ تم إرسال ملف الجلسات بنجاح")
            
        except Exception as e:
            await event.edit(f"❌ خطأ: {str(e)[:100]}")
    
    @client.on(events.CallbackQuery(pattern=b"upload_sessions"))
    async def upload_sessions_callback(event):
        """رفع ملفات الجلسات"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
        
        await event.edit(
            "📤 **رفع ملفات الجلسات**\n\n"
            "أرسل ملف ZIP يحتوي على ملفات الجلسات (.session)\n"
            "🔐 يدعم الملفات المحمية بكلمة مرور\n\n"
            "⏳ في انتظار الملف..."
        )
        
        async def wait_for_zip(e):
            if e.sender_id == user_id and e.file:
                if e.file.name and e.file.name.endswith('.zip'):
                    return True
            return False
        
        try:
            response = await client.wait_for(events.NewMessage(
                from_users=user_id,
                func=wait_for_zip
            ), timeout=120)
            
            zip_path = await response.download_media()
            
            session_count = 0
            try:
                with pyzipper.AESZipFile(zip_path, 'r') as zipf:
                    zipf.setpassword(ZIP_PASSWORD)
                    for name in zipf.namelist():
                        if name.endswith('.session'):
                            zipf.extract(name, '.')
                            session_count += 1
            except:
                with pyzipper.ZipFile(zip_path, 'r') as zipf:
                    for name in zipf.namelist():
                        if name.endswith('.session'):
                            zipf.extract(name, '.')
                            session_count += 1
            
            os.remove(zip_path)
            
            await event.respond(f"✅ تم استعادة {session_count} جلسة بنجاح")
            
        except asyncio.TimeoutError:
            await event.edit("⏱️ انتهى وقت الانتظار")
        except Exception as e:
            await event.edit(f"❌ خطأ: {str(e)[:100]}")
    
    @client.on(events.CallbackQuery(pattern=b"manage_assistants"))
    async def manage_assistants_callback(event):
        """إدارة المساعدين"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
        
        load_assistants()
        assistant_list = assistants_data.get("assistants", [])
        
        text = "👥 **إدارة المساعدين**\n\n"
        
        if assistant_list:
            text += f"📊 عدد المساعدين: {len(assistant_list)}\n\n"
            for i, aid in enumerate(assistant_list, 1):
                text += f"{i}. `{aid}`\n"
        else:
            text += "لا يوجد مساعدين حالياً\n"
        
        text += "\n**الأوامر:**\n"
        text += "• `رفع مساعد @username` - إضافة مساعد\n"
        text += "• `تنزيل مساعد @username` - إزالة مساعد"
        
        await event.edit(text)
    
    @client.on(events.CallbackQuery(pattern=b"system_stats"))
    async def system_stats_callback(event):
        """إحصائيات النظام"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
        
        try:
            session_files = len([f for f in os.listdir('.') if f.endswith('.session')])
            load_assistants()
            assistant_count = len(assistants_data.get("assistants", []))
            
            users_count = 0
            users_data = load_data('users_data', {})
            if users_data:
                users_count = len(users_data.get('users', {}))
            
            stats_text = (
                "📊 **إحصائيات النظام**\n\n"
                f"👥 المستخدمين: {users_count}\n"
                f"📱 الجلسات النشطة: {session_files}\n"
                f"🤝 المساعدين: {assistant_count}\n"
                f"📅 التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
            
            await event.edit(stats_text)
            
        except Exception as e:
            await event.edit(f"❌ خطأ: {str(e)[:100]}")

    @client.on(events.CallbackQuery(pattern=b"save_restricted_help"))
    async def save_restricted_help_callback(event):
        """شرح أمر حفظ المحتوى"""
        user_id = event.sender_id
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
            
        help_text = (
            "🛡️ **شرح أمر حفظ المحتوى المقيد**\n\n"
            "الأمر: `.حفظ` + الرابط\n\n"
            "• يستخرج المحتوى من القنوات والمجموعات المقيدة.\n"
            "• يعمل مع الروابط العامة والخاصة.\n"
            "• يتم إرسال المحتوى لك مباشرة.\n\n"
            "💡 مثال: `.حفظ https://t.me/c/1234567/89`"
        )
        await event.edit(help_text, buttons=[Button.inline("🔙 رجوع", data=b"back_to_panel")])

    @client.on(events.CallbackQuery(pattern=b"back_to_panel"))
    async def back_to_panel_callback(event):
        """العودة للوحة التحكم"""
        user_id = event.sender_id
        if not is_developer(user_id):
            return
        
        buttons = [
            [Button.inline("📦 جلب التخزين", data=b"get_sessions")],
            [Button.inline("📤 رفع تخزين", data=b"upload_sessions")],
            [Button.inline("👥 إدارة المساعدين", data=b"manage_assistants")],
            [Button.inline("📊 إحصائيات النظام", data=b"system_stats")],
            [Button.inline("🔒 حفظ المحتوى", data=b"save_restricted_help")]
        ]
        
        try:
            await event.edit(
                "🎛️ **لوحة تحكم المطورين**\n\n"
                "اختر العملية المطلوبة:",
                buttons=buttons
            )
        except Exception as e:
            print(f"⚠️ خطأ في العودة للوحة التحكم: {e}")

    @client.on(events.CallbackQuery(pattern=b"save_restricted_help"))
    async def save_restricted_help_callback(event):
        """شرح أمر حفظ المحتوى"""
        user_id = event.sender_id
        if not is_developer(user_id):
            await event.answer("❌ غير مصرح لك", alert=True)
            return
            
        help_text = (
            "🛡️ **شرح أمر حفظ المحتوى المقيد**\n\n"
            "الأمر: `.حفظ` + الرابط\n\n"
            "• يستخرج المحتوى من القنوات والمجموعات المقيدة.\n"
            "• يعمل مع الروابط العامة والخاصة.\n"
            "• يتم إرسال المحتوى لك مباشرة.\n\n"
            "💡 مثال: `.حفظ https://t.me/c/1234567/89`"
        )
        await event.edit(help_text, buttons=[Button.inline("🔙 رجوع", data=b"back_to_panel")])

    @client.on(events.CallbackQuery(pattern=b"back_to_panel"))
    async def back_to_panel_callback(event):
        await control_panel_handler(event)
    
    @client.on(events.NewMessage(pattern=r'^رفع مساعد\s+@?(\w+)$', incoming=True))
    async def add_assistant_handler(event):
        """إضافة مساعد جديد"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.respond("❌ هذا الأمر متاح للمطورين فقط")
            return
        
        username = event.pattern_match.group(1)
        
        try:
            user = await client.get_entity(username)
            assistant_id = user.id
            
            load_assistants()
            
            if assistant_id in assistants_data.get("assistants", []):
                await event.respond(f"⚠️ المستخدم @{username} مساعد بالفعل")
                return
            
            if "assistants" not in assistants_data:
                assistants_data["assistants"] = []
            
            assistants_data["assistants"].append(assistant_id)
            save_assistants()
            
            await event.respond(
                f"✅ تم إضافة @{username} كمساعد\n\n"
                f"📋 الصلاحيات:\n"
                f"• قفل/فتح المصنع ✅\n"
                f"• إضافة/إزالة مساعدين ❌\n"
                f"• جلب/رفع الجلسات ❌"
            )
            
            try:
                await client.send_message(
                    TEPTHON_HELP,
                    f"🔔 **إشعار المساعدين**\n\n"
                    f"تم إضافة مساعد جديد: @{username}\n"
                    f"بواسطة: {user_id}"
                )
            except:
                pass
            
        except Exception as e:
            await event.respond(f"❌ خطأ: لم يتم العثور على المستخدم @{username}")
    
    @client.on(events.NewMessage(pattern=r'^تنزيل مساعد\s+@?(\w+)$', incoming=True))
    async def remove_assistant_handler(event):
        """إزالة مساعد"""
        user_id = event.sender_id
        
        if not is_developer(user_id):
            await event.respond("❌ هذا الأمر متاح للمطورين فقط")
            return
        
        username = event.pattern_match.group(1)
        
        try:
            user = await client.get_entity(username)
            assistant_id = user.id
            
            load_assistants()
            
            if assistant_id not in assistants_data.get("assistants", []):
                await event.respond(f"⚠️ المستخدم @{username} ليس مساعداً")
                return
            
            assistants_data["assistants"].remove(assistant_id)
            save_assistants()
            
            await event.respond(f"✅ تم إزالة @{username} من قائمة المساعدين")
            
            try:
                await client.send_message(
                    TEPTHON_HELP,
                    f"🔔 **إشعار المساعدين**\n\n"
                    f"تم إزالة المساعد: @{username}\n"
                    f"بواسطة: {user_id}"
                )
            except:
                pass
            
        except Exception as e:
            await event.respond(f"❌ خطأ: لم يتم العثور على المستخدم @{username}")
    
    @client.on(events.NewMessage(pattern=r'^صلاحياتي$', incoming=True))
    async def my_permissions_handler(event):
        """عرض صلاحيات المستخدم"""
        user_id = event.sender_id
        permissions = get_user_permissions(user_id)
        
        text = f"📋 **صلاحياتك**\n\n"
        text += f"👤 الدور: {permissions['role']}\n\n"
        text += f"🔒 قفل المصنع: {'✅' if permissions['can_lock'] else '❌'}\n"
        text += f"🔓 فتح المصنع: {'✅' if permissions['can_unlock'] else '❌'}\n"
        text += f"➕ إضافة مساعد: {'✅' if permissions['can_add_assistant'] else '❌'}\n"
        text += f"➖ إزالة مساعد: {'✅' if permissions['can_remove_assistant'] else '❌'}\n"
        text += f"📦 جلب الجلسات: {'✅' if permissions['can_get_sessions'] else '❌'}\n"
        text += f"📤 رفع الجلسات: {'✅' if permissions['can_upload_sessions'] else '❌'}\n"
        text += f"🔑 وصول كامل: {'✅' if permissions['full_access'] else '❌'}"
        
        await event.respond(text)
    
    # ملاحظة: أوامر قفل/فتح المصنع موجودة في userbot_complete.py لتجنب التضارب
    
    @client.on(events.NewMessage(pattern=r'^حالة المصنع$', incoming=True))
    async def factory_status_handler(event):
        """عرض حالة المصنع - متاح للمطورين والمساعدين"""
        user_id = event.sender_id
        permissions = get_user_permissions(user_id)
        
        if not (permissions['can_lock'] or permissions['can_unlock']):
            await event.respond("❌ ليس لديك صلاحية عرض حالة المصنع")
            return
        
        try:
            is_locked = False
            lock_info = "غير متوفر"
            
            lock_data = load_data('factory_lock', {})
            if lock_data:
                is_locked = lock_data.get('is_locked', False)
                if is_locked:
                    lock_info = f"بواسطة: {lock_data.get('locked_by', 'غير معروف')}"
            
            status = "🔒 مقفل" if is_locked else "🔓 مفتوح"
            
            text = f"📊 **حالة المصنع**\n\n"
            text += f"الحالة: {status}\n"
            if is_locked:
                text += f"📌 {lock_info}\n"
            text += f"\n**الأوامر المتاحة:**\n"
            text += "• `قفل المصنع` - قفل المصنع\n"
            text += "• `فتح المصنع` - فتح المصنع\n"
            text += "• `صلاحياتي` - عرض صلاحياتك"
            
            await event.respond(text)
            
        except Exception as e:
            await event.respond(f"❌ خطأ: {str(e)[:100]}")
    
    print("✅ تم تحميل ميزة لوحة التحكم والمساعدين")
