#!/usr/bin/env python3
"""
ميزة الاشتراك الإجباري - UserBot Factory  
إعداد وإدارة الاشتراك الإجباري في القنوات للخاص والكروبات
محسن ضد التضارب
"""

import asyncio
from telethon import events, Button
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active
from telethon.errors.rpcerrorlist import UserNotParticipantError
from telethon.errors import UnauthorizedError, AuthKeyError
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator

# استيراد نظام منع التضارب
try:
    from .handler_registry import safe_register_handler
    CONFLICT_PREVENTION_ENABLED = True
    print("✅ [الاشتراك الاجباري] تم تحميل نظام منع التضارب")
except ImportError:
    CONFLICT_PREVENTION_ENABLED = False
    print("⚠️ [الاشتراك الاجباري] نظام منع التضارب غير متاح")

# متغيرات الإعدادات
subscription_data = {
    "pm_channel": None,       # قناة الاشتراك للخاص  
    "group_channel": None,    # قناة الاشتراك للكروبات
    "pm_enabled": False,      # تفعيل الاشتراك للخاص
    "group_enabled": False,   # تفعيل الاشتراك للكروبات
    "groups": {}              # قائمة الكروبات المفعل بها الاشتراك
}

# اسم collection في MongoDB
SUBSCRIPTION_COLLECTION = "subscription_settings"

def load_subscription_data():
    """تحميل إعدادات الاشتراك من MongoDB"""
    global subscription_data
    try:
        loaded_data = load_data(SUBSCRIPTION_COLLECTION, {})
        subscription_data.update(loaded_data)
    except Exception as e:
        print(f"خطأ في تحميل إعدادات الاشتراك: {e}")

def save_subscription_data():
    """حفظ إعدادات الاشتراك في MongoDB"""
    try:
        return save_data(SUBSCRIPTION_COLLECTION, subscription_data)
    except Exception as e:
        print(f"خطأ في حفظ إعدادات الاشتراك: {e}")
        return False

def get_setting(key, default=None):
    """الحصول على إعداد معين"""
    return subscription_data.get(key, default)

def set_setting(key, value):
    """تعيين إعداد معين وحفظه"""
    subscription_data[key] = value
    save_subscription_data()

# تحميل البيانات عند استيراد الملف
load_subscription_data()

def init_feature(client):
    """تهيئة ميزة الاشتراك الاجباري"""
    
    # ===== تسجيل آمن للمعالجات =====
    def safe_handler(pattern):
        """دالة مساعدة للتسجيل الآمن"""
        if CONFLICT_PREVENTION_ENABLED:
            return safe_register_handler(client, events.NewMessage, "المميزات/الاشتراك_الاجباري.py", pattern=pattern, outgoing=True)
        else:
            return client.on(events.NewMessage(pattern=pattern, outgoing=True))
    
    # ===== أمر .م26 =====
    @safe_handler(r'\.م26$')
    async def commands_help_26(event):
        """عرض أوامر الاشتراك الاجباري - .م26"""
        help_text = """**🔒 أوامر الاشتراك الاجباري (.م26):**
━━━━━━━━━━━━━━━━━━

**📋 إعداد الاشتراك:**
❈ `.ضع الاشتراك خاص` - إعداد الاشتراك للخاص
❈ `.ضع الاشتراك كروب` - إعداد الاشتراك للكروبات

**⚙️ تفعيل/تعطيل:**
❈ `.اشتراك خاص` - تفعيل الاشتراك للخاص
❈ `.اشتراك كروب` - تفعيل الاشتراك للكروبات
❈ `.تعطيل خاص` - تعطيل الاشتراك للخاص
❈ `.تعطيل كروب` - تعطيل الاشتراك للكروبات

**🗑️ إلغاء كامل:**
❈ `.الغاء الاشتراك` - إلغاء جميع إعدادات الاشتراك نهائياً

**ℹ️ ملاحظات:**
- يتطلب إعداد قناة الاشتراك أولاً
- يعمل مباشرة من حسابك الشخصي
- يعمل تلقائياً بعد التفعيل

╮◉ قـنـاة السـورس: @DeV_Mido ◉╯"""
        
        # إنشاء أزرار النسخ للأوامر
        buttons = [
            [Button.inline('.ضع الاشتراك خاص', 'copy_.ضع الاشتراك خاص'), Button.inline('.ضع الاشتراك كروب', 'copy_.ضع الاشتراك كروب')],
            [Button.inline('.اشتراك خاص', 'copy_.اشتراك خاص'), Button.inline('.اشتراك كروب', 'copy_.اشتراك كروب')],
            [Button.inline('.تعطيل خاص', 'copy_.تعطيل خاص'), Button.inline('.تعطيل كروب', 'copy_.تعطيل كروب')],
            [Button.inline('.الغاء الاشتراك', 'copy_.الغاء الاشتراك')]
        ]
        
        await event.edit(help_text, buttons=buttons)
        
    # ===== إعداد الاشتراك للخاص =====
    @client.on(events.NewMessage(pattern=r'^\.ضع الاشتراك خاص(?:\s+(.+))?$', outgoing=True))
    async def set_pm_subscription(event):
        """إعداد قناة الاشتراك للخاص"""
        try:
            channel_input = event.pattern_match.group(1)
            
            if not channel_input:
                if event.chat_id < 0:  # في قناة/كروب
                    # استخدام القناة الحالية
                    channel_id = event.chat_id
                    channel_info = await client.get_entity(channel_id)
                    channel_name = getattr(channel_info, 'title', 'القناة الحالية')
                else:
                    await event.edit("❌ **يجب تحديد معرف القناة أو استخدام الأمر داخل القناة**")
                    return
            else:
                # معرف قناة محدد
                try:
                    channel_info = await client.get_entity(channel_input)
                    channel_id = channel_info.id
                    if hasattr(channel_info, 'title'):
                        channel_name = channel_info.title
                    else:
                        channel_name = channel_input
                except Exception as e:
                    await event.edit(f"❌ **خطأ في العثور على القناة:** `{e}`")
                    return
            
            # حفظ إعدادات القناة
            set_setting("pm_channel", channel_id)
            
            success_msg = f"""**↢ تم إضافة قناة الاشتراك الإجباري للخاص بنجاح ✅.**

**- اسم القناة 🧚:** {channel_name}
**- معرف القناة 🆔:** `{channel_id}`

**- الخطوة التالية 🩷: ** أرسل `.اشتراك خاص` لتفعيل الميزة"""
            
            await event.edit(success_msg)
            
        except Exception as e:
            await event.edit(f"↢ **خطأ في إعداد الاشتراك 💢:** `{e}`")

    # ===== إعداد الاشتراك للكروبات =====
    @client.on(events.NewMessage(pattern=r'^\.ضع الاشتراك كروب(?:\s+(.+))?$', outgoing=True))
    async def set_group_subscription(event):
        """إعداد قناة الاشتراك للكروبات"""
        try:
            channel_input = event.pattern_match.group(1)
            
            if not channel_input:
                if event.chat_id < 0:  # في قناة/كروب
                    # استخدام القناة الحالية
                    channel_id = event.chat_id
                    channel_info = await client.get_entity(channel_id)
                    channel_name = getattr(channel_info, 'title', 'القناة الحالية')
                else:
                    await event.edit("**↢ خطا يجب تحديد معرف القناة أو استخدام الأمر داخل القناة 💢**")
                    return
            else:
                # معرف قناة محدد
                try:
                    channel_info = await client.get_entity(channel_input)
                    channel_id = channel_info.id
                    if hasattr(channel_info, 'title'):
                        channel_name = channel_info.title
                    else:
                        channel_name = channel_input
                except Exception as e:
                    await event.edit(f"**↢ خطأ في العثور على القناة 🧚:** `{e}`")
                    return
            
            # حفظ إعدادات القناة
            set_setting("group_channel", channel_id)
            
            success_msg = f"""↢ **تم إضافة قناة الاشتراك الإجباري للكروبات بنجاح ✅.**

**اسم القناة 🕵️:** {channel_name}
**معرف القناة 🆔:** `{channel_id}`

**الخطوة التالية 🩷:** أرسل `.اشتراك كروب` لتفعيل الميزة"""
            
            await event.edit(success_msg)
            
        except Exception as e:
            await event.edit(f"**↢ خطأ في إعداد الاشتراك 💢:** `{e}`")

    # ===== تفعيل الاشتراك =====
    @client.on(events.NewMessage(pattern=r'^\.اشتراك (خاص|كروب)$', outgoing=True))
    async def enable_subscription(event):
        """تفعيل الاشتراك الإجباري"""
        sub_type = event.pattern_match.group(1)
        
        if sub_type == "خاص":
            if not get_setting("pm_channel"):
                await event.edit("**↢ يجب إعداد قناة الاشتراك أولاً باستخدام :** `.ضع الاشتراك خاص` ✅")
                return
                
            if get_setting("pm_enabled"):
                await event.edit("**↢ الاشتراك الإجباري للخاص مفعل مسبقاً .**")
                return
                
            set_setting("pm_enabled", True)
            await event.edit("**↢ تم تفعيل الاشتراك الإجباري للخاص بنجاح ✅.**")
            
        elif sub_type == "كروب":
            if not event.is_group:
                await event.edit("**↢ يجب استخدام هذا الأمر في كروب .**")
                return
            
            # فحص إذا المستخدم عضو في الجروب
            try:
                chat = await event.get_chat()
                me = await client.get_me()
                
                # فحص العضوية
                try:
                    participant = await client(GetParticipantRequest(
                        channel=chat,
                        participant=me.id
                    ))
                    
                    # فحص صلاحيات المشرف (اختياري - تحذير فقط)
                    from telethon.tl.types import ChannelParticipantAdmin, ChannelParticipantCreator
                    if not isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                        await event.edit("**↢ تحذير ⚠️:** أنت لست مشرفاً في هذا الكروب. الميزة قد لا تعمل بشكل صحيح.")
                        await asyncio.sleep(2)
                    
                except UserNotParticipantError:
                    await event.edit("**↢ خطأ 💢:** أنت لست عضواً في هذا الكروب .")
                    return
                except Exception as e:
                    # قد تفشل العملية في بعض أنواع المجموعات، لكن نكمل
                    pass
                    
            except Exception as e:
                await event.edit(f"**↢ خطأ في التحقق من العضوية :** `{e}`")
                return
                
            if not get_setting("group_channel"):
                await event.edit("**↢ يجب إعداد قناة الاشتراك أولاً باستخدام:** `.ضع الاشتراك كروب`")
                return
            
            groups = get_setting("groups", {})
            group_id = str(event.chat_id)
            
            if group_id in groups:
                await event.edit("**↢ الاشتراك الإجباري مفعل مسبقاً في هذا الكروب ✅**")
                return
                
            groups[group_id] = True
            set_setting("groups", groups)
            await event.edit("**↢ تم تفعيل الاشتراك الإجباري لهذا الكروب بنجاح ✅**")

    # ===== تعطيل الاشتراك =====
    @client.on(events.NewMessage(pattern=r'^\.تعطيل (خاص|كروب)$', outgoing=True))
    async def disable_subscription(event):
        """تعطيل الاشتراك الإجباري"""
        sub_type = event.pattern_match.group(1)
        
        if sub_type == "خاص":
            if not get_setting("pm_enabled"):
                await event.edit("**↢ الاشتراك الإجباري للخاص غير مفعل ✅**")
                return
                
            set_setting("pm_enabled", False)
            await event.edit("✅ **تم تعطيل الاشتراك الإجباري للخاص بنجاح**")
            
        elif sub_type == "كروب":
            if not event.is_group:
                await event.edit("**↢ يجب استخدام هذا الأمر في كروب 💢**")
                return
                
            groups = get_setting("groups", {})
            group_id = str(event.chat_id)
            
            if group_id not in groups:
                await event.edit("**↢ الاشتراك الإجباري غير مفعل في هذا الكروب 💢.**")
                return
                
            del groups[group_id]
            set_setting("groups", groups)
            await event.edit("**↢ تم تعطيل الاشتراك الإجباري لهذا الكروب بنجاح ✅.**")

    # ===== إلغاء الاشتراك نهائياً =====
    @client.on(events.NewMessage(pattern=r'^\.الغاء الاشتراك$', outgoing=True))
    async def cancel_subscription(event):
        """إلغاء جميع إعدادات الاشتراك الإجباري نهائياً"""
        try:
            # التحقق من وجود إعدادات
            if (not get_setting("pm_channel") and 
                not get_setting("group_channel") and 
                not get_setting("pm_enabled") and 
                not get_setting("groups")):
                await event.edit("**↢ لا توجد إعدادات اشتراك إجباري لإلغائها ✅.**")
                return
            
            # عرض رسالة تأكيد
            confirm_msg = """**↢ تأكيد إلغاء الاشتراك الإجباري ✅**

🔸 سيتم حذف جميع الإعدادات التالية:
❈ قناة الاشتراك للخاص
❈ قناة الاشتراك للكروبات  
❈ تفعيل الاشتراك للخاص
❈ جميع الكروبات المفعل بها الاشتراك

❗ **هذا الإجراء لا يمكن التراجع عنه**

**اكتب "تأكيد" للمتابعة أو أي شيء آخر للإلغاء :**"""
            
            await event.edit(confirm_msg)
            
            # انتظار رد المستخدم
            response = await client.wait_for(
                events.NewMessage(outgoing=True, chats=event.chat_id),
                timeout=30
            )
            
            if response and response.raw_text.strip() == "تأكيد":
                # إلغاء جميع الإعدادات
                global subscription_data
                subscription_data = {
                    "pm_channel": None,
                    "group_channel": None,
                    "pm_enabled": False,
                    "group_enabled": False,
                    "groups": {}
                }
                
                # حفظ البيانات المحدثة
                if save_subscription_data():
                    success_msg = """**↢ تم إلغاء الاشتراك الإجباري بنجاح 🖤.**

🔹 تم حذف جميع الإعدادات :
❈ قناة الاشتراك للخاص ❌
❈ قناة الاشتراك للكروبات ❌
❈ تفعيل الاشتراك للخاص ❌
❈ جميع الكروبات المفعل بها ❌

**💡 يمكنك إعادة إعداد الاشتراك في أي وقت باستخدام:** `.م26`"""
                    
                    await event.respond(success_msg)
                    await response.delete()
                else:
                    await event.respond("**↢ حدث خطأ أثناء حفظ التغييرات 💢.**")
                    await response.delete()
            else:
                await event.respond("**↢ تم إلغاء العملية ✅**")
                if response:
                    await response.delete()
                    
        except asyncio.TimeoutError:
            await event.respond("**↢ انتهت مهلة الانتظار - تم إلغاء العملية ⏰**")
        except Exception as e:
            await event.edit(f"**↢ خطأ في إلغاء الاشتراك:** `{e}`")

    # ===== فحص الاشتراك في الرسائل الخاصة =====
    @client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
    async def check_pm_subscription(event):
        """فحص الاشتراك الإجباري في الرسائل الخاصة"""
        try:
            # فحص الاتصال أولاً
            if not client.is_connected():
                return
            
            # تجاهل البوتات والمطورين
            sender = await event.get_sender()
            if not sender or getattr(sender, 'bot', False):
                return
        except (ConnectionError, UnauthorizedError, AuthKeyError):
            return
        except Exception as e:
            return
            
        # فحص إذا كان الاشتراك الخاص مفعل
        if not get_setting("pm_enabled"):
            return
            
        channel_id = get_setting("pm_channel")
        if not channel_id:
            return
            
        user_id = event.sender_id
        
        try:
            # فحص عضوية المستخدم في القناة
            await client(GetParticipantRequest(channel_id, user_id))
            # إذا نجحت العملية، المستخدم مشترك
            return
            
        except UserNotParticipantError:
            # المستخدم غير مشترك
            try:
                channel_info = await client.get_entity(channel_id)
                if hasattr(channel_info, 'username') and channel_info.username:
                    channel_display = f"@{channel_info.username}"
                    channel_link = f"https://t.me/{channel_info.username}"
                else:
                    channel_display = getattr(channel_info, 'title', 'القناة')
                    channel_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}"
                
                subscription_message = f"""**↢ يجب عليك الاشتراك أولا لستطيع التحدث معي 🪪.**

** أنضم هنا :** {channel_display}
** الرابط 🤍 :** {channel_link}

**↢ بعد الاشتراك أعد إرسال رسالتك 🧚**"""
                
                await event.reply(subscription_message)
                await event.delete()
                
            except Exception as e:
                print(f"خطأ في فحص الاشتراك الخاص: {e}")
                await event.reply("**↢ يجب عليك الاشتراك في قناة الاشتراك أولاً للتحدث معي ✅.**")
                await event.delete()
                
        except Exception as e:
            # تجاهل أخطاء الصلاحيات والـ Entity وعدم إظهارها في السجل
            error_msg = str(e).lower()
            if ("chat admin privileges" not in error_msg and 
                "admin" not in error_msg and 
                "permission" not in error_msg and
                "could not find the input entity" not in error_msg and
                "peerchannel" not in error_msg and
                "peeruser" not in error_msg):
                print(f"⚠️ خطأ غير متوقع في فحص الاشتراك: {e}")
            # في حالة أي خطأ، نسمح بالمرور بدون فحص

    # ===== فحص الاشتراك في الكروبات =====
    @client.on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
    async def check_group_subscription(event):
        """فحص الاشتراك الإجباري في الكروبات"""
        try:
            # فحص الاتصال أولاً
            if not client.is_connected():
                return
            
            # تجاهل البوتات
            sender = await event.get_sender()
            if not sender or getattr(sender, 'bot', False):
                return
        except (ConnectionError, UnauthorizedError, AuthKeyError):
            return
        except Exception as e:
            return
            
        groups = get_setting("groups", {})
        group_id = str(event.chat_id)
        
        # فحص إذا كان الكروب مفعل فيه الاشتراك
        if group_id not in groups:
            return
            
        channel_id = get_setting("group_channel")
        if not channel_id:
            return
            
        user_id = event.sender_id
        
        try:
            # فحص عضوية المستخدم في القناة
            await client(GetParticipantRequest(channel_id, user_id))
            # إذا نجحت العملية، المستخدم مشترك
            return
            
        except UserNotParticipantError:
            # المستخدم غير مشترك
            try:
                channel_info = await client.get_entity(channel_id)
                if hasattr(channel_info, 'username') and channel_info.username:
                    channel_display = f"@{channel_info.username}"
                    channel_link = f"https://t.me/{channel_info.username}"
                else:
                    channel_display = getattr(channel_info, 'title', 'القناة')
                    channel_link = f"https://t.me/c/{str(channel_id).replace('-100', '')}"
                
                subscription_message = f"""**↢ يجب عليك الاشتراك في القناة لستطيع التحدث بالمجموعة 🪪.**

**❈ قناة الاشتراك :** {channel_display}
**❈ رابط الاشتراك :** {channel_link}

**↢ بعد الاشتراك يمكنك المشاركة بحرية**"""
                
                await event.reply(subscription_message)
                await event.delete()
                
            except Exception as e:
                print(f"خطأ في فحص الاشتراك الكروب: {e}")
                await event.reply("**↢ يجب عليك الاشتراك في قناة الاشتراك أولاً للمشاركة 💢**")
                await event.delete()
                
        except Exception as e:
            # تجاهل أخطاء الصلاحيات والـ Entity وعدم إظهارها في السجل
            error_msg = str(e).lower()
            if ("chat admin privileges" not in error_msg and 
                "admin" not in error_msg and 
                "permission" not in error_msg and
                "could not find the input entity" not in error_msg and
                "peerchannel" not in error_msg and
                "peeruser" not in error_msg):
                print(f"⚠️ خطأ غير متوقع في فحص الكروب: {e}")
            # في حالة أي خطأ، نسمح بالمرور بدون فحص

    print("🔒 تم تحميل ميزة الاشتراك الاجباري بنجاح")
    return True
