"""
نظام حماية الخاص المتطور - نسخة منفصلة ومحسنة
=======================================================
يوفر حماية كاملة للرسائل الخاصة مع عداد ذكي وحظر تلقائي
"""

import asyncio
import os
from datetime import datetime
from telethon import events, Button
from telethon.tl.functions.contacts import BlockRequest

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

try:
    from cache_system import json_cache
    CACHE_ENABLED = True
except ImportError:
    json_cache = None
    CACHE_ENABLED = False

# استيراد دوال الحصول على الكليشات المخصصة
try:
    from المميزات.تغيير_الكليشات import get_custom_pm_template
    CUSTOM_TEMPLATES_AVAILABLE = True
except ImportError:
    get_custom_pm_template = None
    CUSTOM_TEMPLATES_AVAILABLE = False

# ===== بيانات نظام حماية الخاص =====
pm_protection_data = {}  # {user_id: {'enabled': False, 'max_messages': 3, 'allowed_users': set(), 'blocked_users': set(), 'message_count': {}, 'auto_archive': False, 'auto_block_enabled': True, 'disable_fallback_archive': True, 'welcome_photo': None, 'welcome_video': None}}

# تخزين آخر رسالة حماية لكل محادثة لحذفها عند إرسال جديدة
last_protection_messages = {}  # {owner_id: {sender_id: message_id}}

# قفل المزامنة لنظام حماية الخاص لتجنب race conditions  
pm_protection_lock = asyncio.Lock()

# بيانات حماية الخاص تم تحميلها؟
pm_protection_data_loaded = False

def save_pm_protection_data():
    """حفظ بيانات حماية الخاص في ملف + تحديث الـ Cache"""
    try:
        data_to_save = {}
        for user_id, data in pm_protection_data.items():
            data_to_save[str(user_id)] = {
                'enabled': data.get('enabled', False),
                'max_messages': data.get('max_messages', 3),
                'allowed_users': list(data.get('allowed_users', set())),
                'blocked_users': list(data.get('blocked_users', set())),
                'message_count': data.get('message_count', {}),
                'auto_archive': data.get('auto_archive', False),
                'auto_block_enabled': data.get('auto_block_enabled', True),
                'disable_fallback_archive': data.get('disable_fallback_archive', True),
                'welcome_photo': data.get('welcome_photo', None),
                'welcome_video': data.get('welcome_video', None)
            }
        
        final_data = {
            'users': data_to_save,
            'version': '1.0',
            'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
            return save_data('pm_protection', final_data)
        
        if CACHE_ENABLED and json_cache:
            json_cache.save_json('pm_protection.json', final_data)
            return True
        
        import json
        with open('pm_protection.json', 'w', encoding='utf-8') as f:
            json.dump(final_data, f, ensure_ascii=False, indent=2)
        
        return True
    except Exception as e:
        print(f"**❌ خطــأٌ في حفظ بيانات حماية الخاص: {e}**")
        return False

def load_pm_protection_data():
    """تحميل بيانات حماية الخاص من الملف مع Cache"""
    global pm_protection_data
    try:
        saved_data = {}
        storage_type = "JSON"
        
        if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
            saved_data = load_data('pm_protection', {})
            storage_type = "MongoDB"
        elif CACHE_ENABLED and json_cache:
            saved_data = json_cache.load_json('pm_protection.json', default={})
            storage_type = "Cache"
        else:
            if not os.path.exists('pm_protection.json'):
                return True
            import json
            with open('pm_protection.json', 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
        
        for user_id_str, data in saved_data.get('users', {}).items():
            user_id = int(user_id_str)
            pm_protection_data[user_id] = {
                'enabled': data.get('enabled', False),
                'max_messages': data.get('max_messages', 3),
                'allowed_users': set(data.get('allowed_users', [])),
                'blocked_users': set(data.get('blocked_users', [])),
                'message_count': data.get('message_count', {}),
                'auto_archive': data.get('auto_archive', False),
                'auto_block_enabled': data.get('auto_block_enabled', True),
                'disable_fallback_archive': data.get('disable_fallback_archive', True),
                'welcome_photo': data.get('welcome_photo', None),
                'welcome_video': data.get('welcome_video', None)
            }
        
        if pm_protection_data:
            print(f"✅ تم تحميل بيانات حماية الخاص لـ {len(pm_protection_data)} مستخدم ({storage_type})")
        
        return True
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات حماية الخاص: {e}")
        return False

def get_pm_protection_settings(user_id):
    """الحصول على إعدادات حماية الخاص للمستخدم"""
    if user_id not in pm_protection_data:
        pm_protection_data[user_id] = {
            'enabled': False,
            'max_messages': 3,
            'allowed_users': set(),
            'blocked_users': set(),
            'message_count': {},
            'auto_archive': False,
            'auto_block_enabled': True,
            'disable_fallback_archive': True,
            'welcome_photo': None,
            'welcome_video': None
        }
    return pm_protection_data[user_id]

def get_user_counter(settings, sender_id, increment=True):
    """دالة مساعدة للحصول على عداد الرسائل للمستخدم مع إصلاح مشكلة keys
    
    Args:
        settings: إعدادات حماية الخاص
        sender_id: معرف المرسل (int)
        increment: هل نزيد العداد أم لا
    
    Returns:
        int: عدد الرسائل الحالي
    """
    sender_str = str(sender_id)
    current_count = 0
    
    # البحث في المفاتيح بكلا الشكلين (str و int) لضمان التوافق
    if sender_str in settings['message_count']:
        current_count = settings['message_count'][sender_str]
    elif sender_id in settings['message_count']:
        # تحويل المفتاح من int إلى str وحذف القديم
        current_count = settings['message_count'][sender_id]
        del settings['message_count'][sender_id]
        settings['message_count'][sender_str] = current_count
    
    if increment:
        current_count += 1
        settings['message_count'][sender_str] = current_count
    
    return current_count

async def ensure_pm_protection_loaded():
    """ضمان تحميل بيانات حماية الخاص مرة واحدة فقط"""
    global pm_protection_data_loaded
    
    if not pm_protection_data_loaded:
        print("🔄 تحميل بيانات حماية الخاص...")
        load_pm_protection_data()
        pm_protection_data_loaded = True
        print("✅ تم تحميل بيانات حماية الخاص")

class PMProtectionSystem:
    """نظام حماية الخاص المتطور - منفصل ومستقل"""
    
    def __init__(self, userbot_instance):
        self.userbot = userbot_instance
        self.client = userbot_instance.ensure_client()
        self.user_id = userbot_instance.user_id
        self.owner_name = userbot_instance.owner_name
        
    async def setup(self):
        """تهيئة نظام حماية الخاص وتسجيل الأوامر والمعالجات"""
        try:
            # ضمان تحميل البيانات
            await ensure_pm_protection_loaded()
            
            # تسجيل الأوامر
            await self._register_commands()
            
            # تسجيل المعالج الرئيسي
            await self._register_handler()
            
            print(f"✅ تم تهيئة نظام حماية الخاص بنجاح لـ {self.owner_name}")
            return True
            
        except Exception as e:
            print(f"❌ فشل في تهيئة نظام حماية الخاص: {e}")
            return False
    
    async def _register_commands(self):
        """تسجيل جميع أوامر نظام حماية الخاص"""
        
        # ===== ملاحظة: أوامر حماية الخاص تم دمجها في (.م8) =====
        # لا نحتاج handler منفصل لـ .م9 - كل شيء في .م8 الآن
        
        # تعديل: تم إزالة .م9 handler لتجنب التضارب مع نظام التحميل الجديد
        # جميع أوامر حماية الخاص متوفرة الآن في .م8 في الملف الرئيسي
        pass

        # أوامر التحكم في حماية الخاص

        @self.client.on(events.NewMessage(pattern=r'\.بلوك$', outgoing=True))
        async def block_user_command(event):
            """حظر مستخدم نهائياً"""
            if not event.is_reply:
                await event.edit("**- عُــــذرًا، يجب عليك الرد على المستـخدم ..**")
                return
                
            try:
                if not self.client.is_connected():
                    await event.edit("⚠️ **البوت غير متصل حاليًــا**")
                    return
                    
                settings = get_pm_protection_settings(self.user_id)
                reply_msg = await event.get_reply_message()
                user_id = reply_msg.sender_id
                sender = await reply_msg.get_sender()
                
                # إضافة للقائمة السوداء
                settings['blocked_users'].add(user_id)
                settings['allowed_users'].discard(user_id)  # إزالة من المسموحين
                
                # إعادة تعيين عداد الرسائل (لا حاجة لعداد بعد الحظر)
                sender_str = str(user_id)
                if sender_str in settings['message_count']:
                    del settings['message_count'][sender_str]
                # أيضاً فحص المفتاح بصيغة int للتوافق العكسي
                if user_id in settings['message_count']:
                    del settings['message_count'][user_id]
                
                # حفظ البيانات
                save_pm_protection_data()
                
                user_name = getattr(sender, 'first_name', 'مستخدم مجهول')
                await event.edit(f"🚫 **تم حظر المستخدم!**\n\n👤 **- الاســــم:** {user_name}\n🆔 **المعرف:** `{user_id}`\n\n🔒 **تم حظره نهائياً من التواصل**")
                
                print(f"🚫 تم حظر المستخدم {user_name} ({user_id}) بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في حظر المستخدم:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.الغاء البلوك$', outgoing=True))
        async def unblock_user_command(event):
            """إلغاء حظر مستخدم واحد (يستخدم في المحادثة الخاصة معه)"""
            if not event.is_private:
                await event.edit("❌ **هذا الأمـر يعمـل في المحادثـات الخاصـة فقط.**")
                return
                
            try:
                settings = get_pm_protection_settings(self.user_id)
                user_id = event.chat_id
                
                if user_id not in settings['blocked_users']:
                    await event.edit("ℹ️ **هذا المستخـدم غير محظور-**")
                    return
                
                # إزالة من القائمة السوداء
                settings['blocked_users'].discard(user_id)
                
                # حفظ البيانات
                save_pm_protection_data()
                
                sender = await event.get_chat()
                user_name = getattr(sender, 'first_name', 'مستخدم مجهول')
                await event.edit(f"✅ **تم إلغاء حظر المستخدم!**\n\n👤 **الاسم:** {user_name}\n🆔 **المعرف:** `{user_id}`\n\n🔓 **يمكنه الآن التواصل معك**")
                
                print(f"✅ تم إلغاء حظر المستخدم {user_name} ({user_id}) بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إلغاء الحظر:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.الغاء البلوك للكل$', outgoing=True))
        async def unblock_all_command(event):
            """إلغاء حظر جميع المستخدمين المحظورين"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if not settings['blocked_users']:
                    await event.edit("ℹ️ **لا يوجد مستخدمين محظورين**")
                    return
                
                blocked_count = len(settings['blocked_users'])
                
                # مسح القائمة السوداء
                settings['blocked_users'].clear()
                
                # حفظ البيانات
                save_pm_protection_data()
                
                await event.edit(f"✅ **تم إلغاء حظر جميع المستخدمين!**\n\n📊 **العدد:** {blocked_count} مستخدم\n🔓 **يمكنهم الآن التواصل معك**")
                
                print(f"✅ تم إلغاء حظر {blocked_count} مستخدم بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إلغاء حظر الجميع:**\n`{str(e)}`")

        # أوامر إعدادات الحماية
        @self.client.on(events.NewMessage(pattern=r'\.ضبط الحماية (\d+)$', outgoing=True))
        async def set_protection_limit_command(event):
            """ضبط عدد الرسائل المسموحة قبل الحظر التلقائي"""
            try:
                limit = int(event.pattern_match.group(1))
                
                if limit < 1 or limit > 50:
                    await event.edit("❌ **العدد يجب أن يكون بين 1 و 50**")
                    return
                
                settings = get_pm_protection_settings(self.user_id)
                old_limit = settings['max_messages']
                settings['max_messages'] = limit
                save_pm_protection_data()
                
                await event.edit(f"""✅ **تم تحديث إعـدادات الحماية!**

📊 **الحـد القديم:** {old_limit} رسالة
🆕 **الحد الجديد:** {limit} رسالة
⚡ **التطبيق:** فوري على جميع المستخدمين الجدد

🔄 **ملاحــظة:** المستخدمون الحاليون يحتفظون بعدادهم الحالي""")
                
                print(f"⚙️ تم تحديث حد الرسائل من {old_limit} إلى {limit} بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في ضبط الحماية:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.إعدادات الحماية$', outgoing=True))
        async def show_protection_settings_command(event):
            """عرض إعدادات حماية الخاص الحالية"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                status_text = "🟢 **مفعل**" if settings['enabled'] else "🔴 **معطل**"
                archive_status = "🟢 **مفعل**" if settings.get('auto_archive', False) else "🔴 **معطل**"
                
                allowed_count = len(settings['allowed_users'])
                blocked_count = len(settings['blocked_users'])
                pending_count = len(settings['message_count'])
                
                settings_text = f"""⚙️ **إعـدادات حماية الخاص الحالية-:**

🛡️ **• حالــة النظام:** {status_text}
📊 **• الحد الأقصــى للرسائل:** {settings['max_messages']} رسالة
📁 **• الأرشـــفة التلقائية:** {archive_status}

📈 **الإحصــائيات:**
✅ **المسموحون:** {allowed_count} مستخدم
🚫 **المحظورون:** {blocked_count} مستخدم
⏳ **في الانتظار:** {pending_count} مستخدم

🔧 **للتغيير:**
• `.تفعيل الحماية` - تفعيل النظام
• `.ايقاف الحماية` - إيقاف النظام
• `.ضبط الحماية [رقم]` - تحديد عدد الرسائل
• `.تشغيل الارشفة` - تفعيل الأرشفة التلقائية

النظــام يـعملُ بكفاءة عالية! 🚀"""

                await event.edit(settings_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الإعدادات:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.قبول$', outgoing=True))
        async def accept_user_command(event):
            """قبول مستخدم وإيقاف الحماية تجاهه"""
            if not event.is_reply:
                await event.edit("❌ **استخدم الأمر بالرد على رسالة المستخدم**")
                return
                
            try:
                settings = get_pm_protection_settings(self.user_id)
                reply_msg = await event.get_reply_message()
                user_id = reply_msg.sender_id
                sender = await reply_msg.get_sender()
                
                # إضافة للمسموحين وإزالة من المحظورين
                settings['allowed_users'].add(user_id)
                settings['blocked_users'].discard(user_id)
                
                # مسح عداد الرسائل (لا حاجة لعداد بعد القبول)
                sender_str = str(user_id)
                if sender_str in settings['message_count']:
                    del settings['message_count'][sender_str]
                if user_id in settings['message_count']:
                    del settings['message_count'][user_id]
                
                # حفظ البيانات
                save_pm_protection_data()
                
                user_name = getattr(sender, 'first_name', 'مستخدم مجهول')
                
                # حذف رسائل الحماية السابقة من المحادثة
                try:
                    deleted_count = 0
                    async for message in self.client.iter_messages(user_id, limit=50):
                        # حذف رسائل الحماية التلقائية (الرسائل التي تحتوي على نص الحماية)
                        if message.out and message.text and any(keyword in message.text for keyword in [
                            "⚠️ تحذير حماية الخاص",
                            "🛡️ نظام حماية الخاص",
                            "تم تجاوز الحد المسموح",
                            "سيتم حظرك تلقائياً",
                            "رسالة تحذير"
                        ]):
                            await message.delete()
                            deleted_count += 1
                    
                    if deleted_count > 0:
                        print(f"🗑️ تم حذف {deleted_count} رسائل حماية من محادثة {user_name}")
                except Exception as delete_error:
                    print(f"⚠️ تحذير: لم يتمكن من حذف رسائل الحماية: {delete_error}")
                
                await event.edit(f"""✅ 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 – قبول المستخدم
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
- المستـخدم: {user_name}
- المُـعرف: {user_id}
- الحالـة: مقبول

- للرفض: .رفض بالرد على الرسالة
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆""")
                
                print(f"✅ تم قبول المستخدم {user_name} ({user_id}) بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في قبول المستخدم:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.رفض$|\.ر$', outgoing=True))
        async def reject_user_command(event):
            """رفض مستخدم وإعادة تفعيل الحماية تجاهه مع إرسال تحذير"""
            if not event.is_reply:
                await event.edit("❌ **استخدم الأمر بالرد على رسالة المستخدم**")
                return
                
            try:
                settings = get_pm_protection_settings(self.user_id)
                reply_msg = await event.get_reply_message()
                user_id = reply_msg.sender_id
                sender = await reply_msg.get_sender()
                
                was_accepted = user_id in settings['allowed_users']
                
                # إزالة من المسموحين
                settings['allowed_users'].discard(user_id)
                settings['blocked_users'].discard(user_id)
                
                # إعادة تعيين عداد الرسائل لإعطاء فرصة جديدة
                sender_str = str(user_id)
                if sender_str in settings['message_count']:
                    del settings['message_count'][sender_str]
                if user_id in settings['message_count']:
                    del settings['message_count'][user_id]
                
                # حفظ البيانات
                save_pm_protection_data()
                
                user_name = getattr(sender, 'first_name', 'مستخدم مجهول')
                
                # إرسال تحذير للمستخدم المرفوض
                try:
                    max_messages = settings.get('max_messages', 3)
                    warning_message = f"""ᯓ 𝐓𝐄𝐏𝐓𝐇𝐎𝐍  - الـرد التلقـائي 〽️
•──────────────•

❞ مرحبًـا {user_name} ❝

⤶ قد اكـون مشغـول او غيـر موجـود حاليـًا ؟!
⤶ لا تقـم بـ إزعاجـي والا سـوف يتم حظـرك تلقائــيًا . . .

⤶ عدد رسائلك 1 اذا تم ارسال اكثر من {max_messages} رسائل ، سيتم حظرك

⤶ فقط قُل سبب مجيئك وانتظـر الـرد ⏳"""
                    
                    await self.client.send_message(user_id, warning_message)
                    print(f"⚠️ تم إرسال تحذير لـ {user_name} بعد الرفض")
                except Exception as warn_error:
                    print(f"⚠️ فشل إرسال التحذير لـ {user_name}: {warn_error}")
                
                status_msg = "تم إرجـاعه للنظـام العادي" if was_accepted else "يخضع الآن للحماية"
                
                await event.edit(f"""**❌ 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 – رفـض المستخدم**
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
**- المستـخدم: {user_name}**
**- المُـعرف: {user_id}**
**- الحالـة: مرفوض**

**- للقبول : ``.قبول`` بالرد على الرسالة**
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆""")
                
                print(f"🚫 تم رفض المستخدم {user_name} ({user_id}) بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في رفض المستخدم:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.تفعيل الحماية$', outgoing=True))
        async def enable_simple_protection_command(event):
            """تفعيل نظام حماية الخاص البسيط"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if settings['enabled']:
                    await event.edit("ℹ️ **نظام الحماية مفعل بالفعل**")
                    return
                
                settings['enabled'] = True
                save_pm_protection_data()
                
                await event.edit(f"""🛡️ **تم تفعيل نظام حماية الخاص!**

✅ **الحالة:** مفعل ويعمل
🔢 **الحد الأقصى:** {settings['max_messages']} رسالة
⚡ **الحماية:** فورية ضد المتطفلين

🎯 **كيف يعمل:**
• المستخدمون الجدد يحصلون على تحذيرات تلقائية
• بعد تجاوز الحد يتم حظرهم تلقائياً
• يمكنك قبول/رفض المستخدمين يدوياً

🔧 **للإدارة:** استخدم `.م8` لعرض جميع أوامر الحماية

النظام يحمي خصوصيتك الآن! 🔒""")
                
                print(f"🛡️ تم تفعيل نظام حماية الخاص للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تفعيل الحماية:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.ايقاف الحماية$', outgoing=True))
        async def disable_simple_protection_command(event):
            """إيقاف نظام حماية الخاص البسيط"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if not settings['enabled']:
                    await event.edit("ℹ️ **نظام الحماية معطل بالفعل**")
                    return
                
                settings['enabled'] = False
                save_pm_protection_data()
                
                await event.edit(f"""⚠️ **تم إيقاف نظام حماية الخاص!**

🔴 **- الحالـة:** معـطل مؤقتاً
📊 **البيانات:** محفوظة (المسموحين/المحظورين)
⚡ **التأثير:** لن يتم إرسال تحذيرات تلقائية

ℹ️ **ملاحظـات:**
• يمكن إعادة تفعيله بـ `.تفعيل الحماية`
• القوائم والإعدادات لن تتغير
• الحماية اليدوية (.بلوك/.قبول) تعمل

🔧 **للإدارة:** استخدم `.م8` لعرض جميع أوامر الحماية""")
                
                print(f"⚠️ تم إيقاف نظام حماية الخاص للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف الحماية:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.قائمة المسموحين$', outgoing=True))
        async def show_allowed_users_command(event):
            """عرض قائمة المستخدمين المسموحين"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if not settings['allowed_users']:
                    await event.edit("ℹ️ **لا يوجد مستخدمين مقبولين حالياً**\n\n📝 **لإضافة مستخدم:** استخدم `.قبول` بالرد على رسالته")
                    return
                
                # جمع معلومات المستخدمين المقبولين
                users_list = []
                count = 0
                for user_id in settings['allowed_users']:
                    if count >= 50:  # حد أقصى لعدم إطالة الرسالة
                        break
                    
                    try:
                        user = await self.client.get_entity(user_id)
                        user_name = getattr(user, 'first_name', 'مستخدم مجهول')
                        username = f"@{user.username}" if getattr(user, 'username', None) else "لا يوجد معرف"
                        users_list.append(f"👤 {user_name} | `{user_id}`\n🔗 {username}")
                        count += 1
                    except:
                        users_list.append(f"👤 مستخدم محذوف | `{user_id}`")
                        count += 1
                
                total_count = len(settings['allowed_users'])
                users_text = '\n\n'.join(users_list)
                
                if count < total_count:
                    users_text += f"\n\n... وأكثر من {total_count - count} مستخدم آخر"
                
                list_text = f"""✅ **قائمة المستخدمين المقبولين ({total_count}):**

{users_text}

🔧 **للإدارة:**
• `.رفض` - إزالة من القائمة (بالرد على رسالته)
• `.قبول` - إضافة للقائمة (بالرد على رسالته)

هؤلاء المستخدمون يمكنهم مراسلتك بحرية 🟢"""

                await event.edit(list_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض قائمة المسموحين:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.تشغيل الارشفة$', outgoing=True))
        async def enable_auto_archive_command(event):
            """تفعيل الأرشفة التلقائية للمحادثات المحظورة"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if settings.get('auto_archive', False):
                    await event.edit("ℹ️ **الأرشفة التلقائية مفعلة بالفعل**")
                    return
                
                settings['auto_archive'] = True
                save_pm_protection_data()
                
                await event.edit("""✅ **تم تفعيل الأرشفة التلقائية!**

📁 **الحالة:** مفعل
⚡ **التأثير:** سيتم أرشفة المحادثات تلقائياً عند حظر المستخدمين

ℹ️ **ملاحظات:**
• يعمل مع نظام الحماية التلقائي
• يحفظ المحادثات في الأرشيف عند الحظر
• يمكن إيقافه بـ `.ايقاف الارشفة`

🔧 **للإدارة:** استخدم `.م29` لعرض جميع أوامر الحماية""")
                
                print(f"📁 تم تفعيل الأرشفة التلقائية للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تفعيل الأرشفة:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.ايقاف الارشفة$', outgoing=True))
        async def disable_auto_archive_command(event):
            """إيقاف الأرشفة التلقائية للمحادثات"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                if not settings.get('auto_archive', False):
                    await event.edit("ℹ️ **الأرشفة التلقائية معطلة بالفعل**")
                    return
                
                settings['auto_archive'] = False
                save_pm_protection_data()
                
                await event.edit("""⚠️ **تم إيقاف الأرشفة التلقائية!**

🔴 **الحالة:** معطل
⚡ **التأثير:** لن يتم أرشفة المحادثات تلقائياً

ℹ️ **ملاحظات:**
• المحظورون سيبقون محظورين بدون أرشفة
• المحادثات المؤرشفة سابقاً لن تتأثر
• يمكن إعادة تفعيله بـ `.تشغيل الارشفة`

🔧 **للإدارة:** استخدم `.م29` لعرض جميع أوامر الحماية""")
                
                print(f"⚠️ تم إيقاف الأرشفة التلقائية للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف الأرشفة:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.تعيين صورة ترحيب$', outgoing=True))
        async def set_welcome_photo_command(event):
            """تعيين صورة ترحيب للحماية التلقائية"""
            if not event.is_reply:
                await event.edit("❌ **استخدم الأمر بالرد على صورة**")
                return
            
            try:
                reply_msg = await event.get_reply_message()
                
                if not reply_msg.photo:
                    await event.edit("❌ **الرجاء الرد على صورة**")
                    return
                
                await event.edit("⏳ **جاري حفظ صورة الترحيب...**")
                
                welcome_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'welcome_media')
                if not os.path.exists(welcome_dir):
                    os.makedirs(welcome_dir)
                
                photo_path = os.path.join(welcome_dir, f'welcome_photo_{self.user_id}.jpg')
                downloaded_path = await self.client.download_media(reply_msg.photo, photo_path)
                
                if not downloaded_path or not os.path.exists(downloaded_path):
                    await event.edit("❌ **فشل في تحميل الصورة، حاول مرة أخرى**")
                    return
                
                settings = get_pm_protection_settings(self.user_id)
                settings['welcome_photo'] = downloaded_path
                save_pm_protection_data()
                
                await event.edit("""✅ **تم تعيين صورة الترحيـب بنجاح!**

📸 **الحالة:** صورة الترحيب محفوظة
⚡ **التأثير:** سترسل مع رسائل التحذير التلقائية

ℹ️ **ملاحظات:**
• تعمل عند تفعيل نظام الحماية
• لمسحها استخدم `.مسح صورة ترحيب`
• لتعيين فيديو بدلاً منها استخدم `.تعيين فيديو ترحيب`""")
                
                print(f"📸 تم تعيين صورة ترحيب للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تعيين صورة الترحيب:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.تعيين فيديو ترحيب$', outgoing=True))
        async def set_welcome_video_command(event):
            """تعيين فيديو ترحيب للحماية التلقائية"""
            if not event.is_reply:
                await event.edit("❌ **استخدم الأمر بالرد على فيديو**")
                return
            
            try:
                reply_msg = await event.get_reply_message()
                
                if not reply_msg.video:
                    await event.edit("❌ **الرجاء الرد على فيديو**")
                    return
                
                await event.edit("⏳ **جاري حفظ فيديو الترحيب...**")
                
                welcome_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'welcome_media')
                if not os.path.exists(welcome_dir):
                    os.makedirs(welcome_dir)
                
                video_path = os.path.join(welcome_dir, f'welcome_video_{self.user_id}.mp4')
                downloaded_path = await self.client.download_media(reply_msg.video, video_path)
                
                if not downloaded_path or not os.path.exists(downloaded_path):
                    await event.edit("❌ **فشل في تحميل الفيديو، حاول مرة أخرى**")
                    return
                
                settings = get_pm_protection_settings(self.user_id)
                settings['welcome_video'] = downloaded_path
                save_pm_protection_data()
                
                await event.edit("""✅ **تم تعيين فيديو الترحيب بنجاح!**

🎬 **الحالة:** فيديو الترحيب محفوظ
⚡ **التأثير:** سيرسل مع رسائل التحذير التلقائية

ℹ️ **ملاحظات:**
• يعمل عند تفعيل نظام الحماية
• لمسحه استخدم `.مسح فيديو ترحيب`
• لتعيين صورة بدلاً منه استخدم `.تعيين صورة ترحيب`""")
                
                print(f"🎬 تم تعيين فيديو ترحيب للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تعيين فيديو الترحيب:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.مسح صورة ترحيب$', outgoing=True))
        async def clear_welcome_photo_command(event):
            """مسح صورة الترحيب"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                photo_path = settings.get('welcome_photo')
                if not photo_path:
                    await event.edit("ℹ️ **لا توجد صورة ترحيب محفوظة**")
                    return
                
                if os.path.exists(photo_path):
                    os.remove(photo_path)
                
                settings['welcome_photo'] = None
                save_pm_protection_data()
                
                await event.edit("""✅ **تم مسح صورة الترحيب بنجاح!**

📸 **الحالة:** لا توجد صورة ترحيب
⚡ **التأثير:** سترسل رسائل التحذير بدون صورة

ℹ️ **لتعيين صورة جديدة:** استخدم `.تعيين صورة ترحيب` بالرد على صورة""")
                
                print(f"🗑️ تم مسح صورة الترحيب للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مسح صورة الترحيب:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.مسح فيديو ترحيب$', outgoing=True))
        async def clear_welcome_video_command(event):
            """مسح فيديو الترحيب"""
            try:
                settings = get_pm_protection_settings(self.user_id)
                
                video_path = settings.get('welcome_video')
                if not video_path:
                    await event.edit("ℹ️ **لا يوجد فيديو ترحيب محفوظ**")
                    return
                
                if os.path.exists(video_path):
                    os.remove(video_path)
                
                settings['welcome_video'] = None
                save_pm_protection_data()
                
                await event.edit("""✅ **تم مسح فيديو الترحيب بنجاح!**

🎬 **الحالة:** لا يوجد فيديو ترحيب
⚡ **التأثير:** سترسل رسائل التحذير بدون فيديو

ℹ️ **لتعيين فيديو جديد:** استخدم `.تعيين فيديو ترحيب` بالرد على فيديو""")
                
                print(f"🗑️ تم مسح فيديو الترحيب للمستخدم {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مسح فيديو الترحيب:**\n`{str(e)}`")

        @self.client.on(events.NewMessage(pattern=r'\.مسح الارشفة$', outgoing=True))
        async def clear_archived_chats_command(event):
            """مسح جميع المحادثات المؤرشفة"""
            try:
                from telethon.tl.functions.folders import EditPeerFoldersRequest
                from telethon.tl.types import InputFolderPeer
                
                # الحصول على المحادثات المؤرشفة
                dialogs = await self.client.get_dialogs(folder=1)
                
                if not dialogs:
                    await event.edit("ℹ️ **لا توجد محادثات مؤرشفة**")
                    return
                
                count = len(dialogs)
                await event.edit(f"🔄 **جاري مسح {count} محادثة من الأرشيف...**")
                
                # إزالة المحادثات من الأرشيف
                unarchived = 0
                for dialog in dialogs:
                    try:
                        await self.client.edit_folder(dialog.id, folder=0)
                        unarchived += 1
                    except:
                        continue
                
                await event.edit(f"""✅ **تم مسح الأرشيف بنجاح!**

📊 **الإحصائيات:**
• المحادثات المؤرشفة: {count}
• تم إزالتها من الأرشيف: {unarchived}

ℹ️ **ملاحظة:** المحادثات تم نقلها للمحادثات العادية

🔧 **للإدارة:** استخدم `.م29` لعرض جميع أوامر الحماية""")
                
                print(f"🗑️ تم مسح {unarchived}/{count} محادثة من الأرشيف لـ {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مسح الأرشيف:**\n`{str(e)}`")

    async def _register_handler(self):
        """تسجيل المعالج الرئيسي لحماية الخاص"""
        
        async def simple_pm_protection_handler(event):
            """معالج حماية الخاص البسيط - تحذير تلقائي لجميع المستخدمين غير المقبولين"""
            try:
                # التأكد من تحميل البيانات
                await ensure_pm_protection_loaded()
                
                # استخدام القفل لضمان الأمان في المزامنة
                async with pm_protection_lock:
                    settings = get_pm_protection_settings(self.user_id)
                    
                    # التحقق من تفعيل نظام الحماية
                    if not settings.get('enabled', False):
                        return
                    
                    sender_id = event.sender_id
                    
                    # تجاهل الرسائل من نفس المالك
                    if sender_id == self.user_id:
                        return
                    
                    # الحصول على معلومات المرسل
                    try:
                        sender = await event.get_sender()
                        user_name = getattr(sender, 'first_name', None) or 'مستخدم مجهول'
                        
                        # تجاهل البوتات والحسابات المحذوفة
                        if getattr(sender, 'bot', False) or getattr(sender, 'deleted', False):
                            return
                    except Exception as sender_error:
                        print(f"⚠️ خطأ في الحصول على معلومات المرسل: {sender_error}")
                        user_name = "مستخدم مجهول"
                    
                    # ★ إصلاح 1: فحص المحظورين أولاً - إذا كان محظور، تجاهل الرسالة تماماً
                    if sender_id in settings['blocked_users']:
                        print(f"🚫 رسالة من مستخدم محظور مسبقاً: {user_name} ({sender_id}) - تم تجاهلها")
                        return
                    
                    # التحقق من المستخدمين المقبولين
                    if sender_id in settings['allowed_users']:
                        # المستخدم مقبول - يمكنه المراسلة بحرية
                        print(f"✅ رسالة من مستخدم مقبول: {user_name} ({sender_id})")
                        return
                    
                    # المستخدم غير مقبول - حساب العداد وإرسال تحذير مع معلومات العداد
                    current_count = get_user_counter(settings, sender_id, increment=True)
                    max_messages = settings.get('max_messages', 3)
                    
                    print(f"⚠️ رسالة من مستخدم غير مقبول: {user_name} ({sender_id}) - العداد: {current_count}/{max_messages}")
                    
                    # ★ إصلاح 2: تغيير شرط الحظر من >= إلى > لضمان الحظر عند التجاوز وليس عند الوصول
                    if current_count > max_messages:
                        # إضافة المستخدم للمحظورين وحظره
                        try:
                            # ★ إصلاح 3: إرسال رسالة الحظر قبل الحظر الفعلي - مع دعم الكليشة المخصصة
                            block_message = """- تم تحذريك مسبقاً وانت ما سمعت الكلام 

- تم حظرك الان ، انتظر مالك الحساب لفك الحظر عنك 🗝️"""
                            
                            try:
                                # حذف الرسالة السابقة قبل إرسال رسالة الحظر
                                if self.user_id in last_protection_messages:
                                    if sender_id in last_protection_messages[self.user_id]:
                                        try:
                                            old_msg_id = last_protection_messages[self.user_id][sender_id]
                                            await self.client.delete_messages(sender_id, old_msg_id)
                                            print(f"🗑️ تم حذف رسالة الحماية السابقة")
                                        except:
                                            pass
                                
                                sent_msg = await event.respond(block_message)
                                print(f"📨 تم إرسال رسالة الحظر للمستخدم {user_name} ({sender_id})")
                            except Exception as block_msg_error:
                                print(f"⚠️ فشل في إرسال رسالة الحظر: {block_msg_error}")
                            
                            # الآن إضافة للمحظورين وحفظ البيانات
                            settings['blocked_users'].add(sender_id)
                            save_pm_protection_data()
                            
                            print(f"🚫 تم حظر المستخدم {user_name} ({sender_id}) تلقائياً لتجاوز الحد الأقصى ({current_count}/{max_messages})")
                            
                            # حظر المستخدم فعلياً في التليجرام
                            try:
                                # أرشفة المحادثة فقط إذا كانت الأرشفة التلقائية مفعلة
                                if settings.get('auto_archive', False):
                                    await self.client.edit_folder(sender_id, folder=1)
                                    print(f"📁 تم أرشفة المحادثة مع {user_name} ({sender_id})")
                                
                                # حظر المستخدم
                                await self.client(BlockRequest(id=sender_id))
                                
                                if settings.get('auto_archive', False):
                                    print(f"✅ تم حظر وأرشفة المستخدم {user_name} ({sender_id}) في التليجرام")
                                else:
                                    print(f"✅ تم حظر المستخدم {user_name} ({sender_id}) في التليجرام")
                            except Exception as telegram_block_error:
                                print(f"⚠️ فشل في حظر المستخدم {user_name} ({sender_id}) في التليجرام: {telegram_block_error}")
                            
                            return  # توقف المعالجة هنا
                            
                        except Exception as block_error:
                            print(f"❌ فشل في حظر المستخدم {user_name} ({sender_id}): {block_error}")
                            # متابعة إرسال التحذير العادي إذا فشل الحظر
                    
                    # إرسال تحذير - محاولة استخدام الكليشة المخصصة أولاً
                    warning_message = None
                    
                    # محاولة الحصول على كليشة مخصصة
                    if CUSTOM_TEMPLATES_AVAILABLE and get_custom_pm_template:
                        try:
                            custom_template = get_custom_pm_template(self.user_id)
                            if custom_template:
                                # استبدال المتغيرات في الكليشة المخصصة
                                try:
                                    # إعداد جميع المتغيرات المطلوبة للكليشات
                                    template_vars = {
                                        'username': user_name,
                                        'name': user_name,
                                        'fullname': user_name,
                                        'mention': f"@{getattr(sender, 'username', user_name)}" if hasattr(sender, 'username') and sender.username else user_name,
                                        'warns': current_count,
                                        'totalwarns': max_messages,
                                        'count': current_count,
                                        'max_count': max_messages,
                                        'messages_count': current_count,
                                        'max_messages': max_messages,
                                        'remaining': max(0, max_messages - current_count),
                                        'userid': sender_id,
                                        'id': sender_id,
                                        'first_name': getattr(sender, 'first_name', user_name) if sender else user_name,
                                        'last_name': getattr(sender, 'last_name', '') if sender else '',
                                        'phone': getattr(sender, 'phone', 'مخفي') if sender else 'مخفي',
                                        'bio': getattr(sender, 'about', 'لا يوجد نبذة') if sender else 'لا يوجد نبذة',
                                        'is_premium': 'نعم' if sender and hasattr(sender, 'premium') and sender.premium else 'لا',
                                        'is_bot': 'نعم' if sender and hasattr(sender, 'bot') and sender.bot else 'لا',
                                        'title': user_name,  # للمستخدمين العاديين اسمهم هو العنوان
                                        'type': "مستخدم عادي"
                                    }
                                    warning_message = custom_template.format(**template_vars)
                                except (KeyError, ValueError) as e:
                                    print(f"❌ خطأ في كليشة الحماية المخصصة: {e}")
                                    print(f"🔧 سيتم استخدام الكليشة الافتراضية")
                                    # استخدام الكليشة الافتراضية عند فشل التطبيق
                                    warning_message = None
                        except Exception as template_error:
                            print(f"❌ خطأ في تطبيق كليشة الحماية المخصصة: {template_error}")
                    
                    # إذا لم تنجح الكليشة المخصصة، استخدم الكليشة الافتراضية
                    if not warning_message:
                        warning_message = f"""ᯓ 𝐓𝐄𝐏𝐓𝐇𝐎𝐍 - الـرد التلقـائي 〽️
•──────────────•

❞ مرحبًـا {user_name} ❝

⤶ قد اكـون مشغـول او غيـر موجـود حاليـًا ؟!
⤶ لا تقـم بـ إزعاجـي وإلّا سـوف يتم حظـرك تلقائــيًا . . .

⤶ عدد رسائلك {current_count} اذا تم ارسال اكثر من {max_messages} رسائل ، سيتم حظرك

⤶ فقط قل سبب مجيئك وانتظـر الـرد ⏳"""
                    
                    try:
                        # حذف الرسالة السابقة قبل إرسال الجديدة
                        if self.user_id in last_protection_messages:
                            if sender_id in last_protection_messages[self.user_id]:
                                try:
                                    old_msg_id = last_protection_messages[self.user_id][sender_id]
                                    await self.client.delete_messages(sender_id, old_msg_id)
                                    print(f"🗑️ تم حذف رسالة الحماية السابقة")
                                except:
                                    pass
                        
                        welcome_photo = settings.get('welcome_photo')
                        welcome_video = settings.get('welcome_video')
                        media_sent = False
                        sent_msg = None
                        
                        if welcome_video and os.path.exists(welcome_video):
                            try:
                                sent_msg = await self.client.send_file(
                                    sender_id,
                                    welcome_video,
                                    caption=warning_message
                                )
                                print(f"📨🎬 تم إرسال تحذير مع فيديو للمستخدم {user_name} ({sender_id})")
                                media_sent = True
                            except Exception as video_error:
                                print(f"⚠️ فشل إرسال الفيديو: {video_error}")
                        
                        if not media_sent and welcome_photo and os.path.exists(welcome_photo):
                            try:
                                sent_msg = await self.client.send_file(
                                    sender_id,
                                    welcome_photo,
                                    caption=warning_message
                                )
                                print(f"📨📸 تم إرسال تحذير مع صورة للمستخدم {user_name} ({sender_id})")
                                media_sent = True
                            except Exception as photo_error:
                                print(f"⚠️ فشل إرسال الصورة: {photo_error}")
                        
                        if not media_sent:
                            sent_msg = await event.respond(warning_message)
                            print(f"📨 تم إرسال تحذير للمستخدم {user_name} ({sender_id})")
                        
                        # حفظ معرف الرسالة الجديدة لحذفها لاحقاً
                        if sent_msg:
                            if self.user_id not in last_protection_messages:
                                last_protection_messages[self.user_id] = {}
                            last_protection_messages[self.user_id][sender_id] = sent_msg.id
                    except Exception as warn_error:
                        print(f"⚠️ فشل في إرسال رسالة التحذير: {warn_error}")
                
            except Exception as e:
                print(f"❌ خطأ عام في معالج الحماية البسيط: {e}")
                import traceback
                print(f"📋 تفاصيل الخطأ: {traceback.format_exc()}")
        
        # تسجيل معالج الحماية البسيط بشكل صريح وآمن بعد إنشاء العميل
        try:
            self.client.add_event_handler(
                simple_pm_protection_handler,
                events.NewMessage(incoming=True, func=lambda e: e.is_private and not e.out)
            )
            print(f"✅ تم تسجيل معالج الحماية البسيط بنجاح لـ {self.owner_name}")
        except Exception as handler_error:
            print(f"❌ فشل في تسجيل معالج الحماية البسيط: {handler_error}")

# دالة للاستخدام في الملف الرئيسي
async def initialize_pm_protection(userbot_instance):
    """تهيئة نظام حماية الخاص لمثيل UserBot"""
    try:
        pm_system = PMProtectionSystem(userbot_instance)
        success = await pm_system.setup()
        
        if success:
            print(f"🛡️ تم تهيئة نظام حماية الخاص بنجاح لـ {userbot_instance.owner_name}")
            return pm_system
        else:
            print(f"❌ فشل في تهيئة نظام حماية الخاص لـ {userbot_instance.owner_name}")
            return None
            
    except Exception as e:
        print(f"❌ خطأ في تهيئة نظام حماية الخاص: {e}")
        return None
