#!/usr/bin/env python3
"""
ميزة الانتحال والتقليد
====================================
نظام انتحال الشخصيات وتقليد الرسائل للـ UserBot

المميزات:
- انتحال الصورة والاسم
- إرجاع الحساب للطبيعي
- تقليد رسائل المستخدمين
- حماية من الحلقات اللانهائية

الأوامر:
- .انتحال - انتحال شخص (بالرد)
- .ارجاع - إرجاع الحساب للطبيعي
- .تقليد - تقليد رسائل شخص (بالرد)
- .ايقاف_التقليد - إيقاف التقليد
"""

import asyncio
import os
from telethon import events
from telethon.errors import FloodWaitError
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.photos import GetUserPhotosRequest, UploadProfilePhotoRequest, DeletePhotosRequest

# بيانات الانتحال والتقليد
impersonation_data = {}  # {user_id: {'original_first_name': 'name', 'original_last_name': 'name', 'original_photo_id': int, 'is_impersonating': False}}
imitation_data = {}  # {user_id: {'target_user_id': int, 'chat_id': int, 'is_active': False}}

def init_feature(user_bot_instance):
    """تهيئة ميزة الانتحال والتقليد"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    is_bot = user_bot_instance.is_bot
    
    @client.on(events.NewMessage(pattern=r'\.انتحال$', outgoing=True))
    async def impersonate_command(event):
        """أمر انتحال شخص آخر (تقليد الصورة والاسم) مع نظام حماية المطورين"""
        if not event.is_reply:
            await event.edit("**↢ قم بالرد على رسالة الشخص المراد انتحاله 💢**\n\n-**الاستخدام :**\nارد على رسالة الشخص بـ `.انتحال`")
            return

        # التحقق من أن الحساب ليس بوت
        if is_bot:
            await event.edit("**↢ لا يمكن للبوتات استخدام ميزة الانتحال**\n\n🤖**السبب :**البوتات ليست مثل الحسابات 💢**")
            return

        # قائمة المطورين المحميين من الانتحال
        protected_developers = [8087077168, 1260465030]
        
        try:
            reply = await event.get_reply_message()
            target_user = await reply.get_sender()
            
            # نظام حماية المطورين - منع الانتحال
            if target_user.id in protected_developers:
                developer_names = {
                    8087077168: "@Dev_Mido",
                    1260465030: "@a_s_q"
                }
                
                dev_name = developer_names.get(target_user.id, f"مطور محمي (ID: {target_user.id})")
                
                await event.edit(f"""**↢ تم رفض الانتحال - حماية المطورين 🤍.**

**- لا يمكن انتحال :** {dev_name}
**السبب 🛡️:** هذا الحساب من مطوري تيبثون المحميين
**مستوى الحماية 🔐:** الحماية القصوي

❈ احترم حقوق المطورين والمبدعين """)
                return
                
        except Exception as fetch_error:
            await event.edit(f"❌ **خطأ في جلب بيانات المستهدف:**\n`{str(fetch_error)}`")
            return

        try:
            await event.edit("**↢ جاري الانتحال ⏳...**")
            
            reply = await event.get_reply_message()
            target_user = await reply.get_sender()
            
            # حفظ البيانات الأصلية أولاً إذا لم تكن محفوظة مسبقاً
            if user_id not in impersonation_data:
                # الحصول على البيانات الحالية
                me = await client.get_me()
                
                # حفظ الاسم الأصلي
                original_first_name = me.first_name or ""
                original_last_name = me.last_name or ""
                
                # حفظ معرف الصورة الأصلية
                original_photo_id = None
                try:
                    photos_result = await client(GetUserPhotosRequest(
                        user_id='me', offset=0, max_id=0, limit=1
                    ))
                    if photos_result.photos:
                        original_photo_id = photos_result.photos[0].id
                except Exception as photo_error:
                    print(f"تحذير: لا يمكن حفظ معرف الصورة الأصلية: {photo_error}")
                
                impersonation_data[user_id] = {
                    'original_first_name': original_first_name,
                    'original_last_name': original_last_name,
                    'original_photo_id': original_photo_id,
                    'is_impersonating': False
                }

            # تحديث الاسم مع معالجة أخطاء النظام
            target_first_name = target_user.first_name or "مستخدم"
            target_last_name = target_user.last_name or ""
            
            try:
                await client(UpdateProfileRequest(
                    first_name=target_first_name,
                    last_name=target_last_name
                ))
            except FloodWaitError as flood_error:
                await event.edit(f"**↢ حد المعدل متجاوز **\n\n⏳ **انتظر {flood_error.seconds} ثانية قبل المحاولة مرة أخرى**")
                return
            except Exception as name_error:
                print(f"خطأ في تغيير الاسم: {name_error}")
                await event.edit(f"**↢ خطأ في تغيير الاسم :**\n`{str(name_error)[:200]}`")
                return

            # تحديث الصورة مع معالجة أفضل للأخطاء
            try:
                target_photos = await client.get_profile_photos(target_user, limit=1)
                if target_photos:
                    # تحميل صورة الهدف
                    target_photo_path = await client.download_profile_photo(
                        target_user, file=f"target_photo_{user_id}.jpg"
                    )
                    
                    if target_photo_path and os.path.exists(target_photo_path):
                        # رفع الصورة كصورة بروفايل
                        uploaded_file = await client.upload_file(target_photo_path)
                        await client(UploadProfilePhotoRequest(file=uploaded_file))
                        
                        # حذف الصورة المؤقتة
                        try:
                            os.remove(target_photo_path)
                        except:
                            pass
                else:
                    print("لا توجد صورة بروفايل للهدف")
            
            except FloodWaitError as flood_error:
                print(f"حد المعدل للصور متجاوز: انتظار {flood_error.seconds} ثانية")
            except Exception as photo_error:
                print(f"خطأ في تغيير الصورة: {photo_error}")
            
            # تحديث حالة الانتحال
            impersonation_data[user_id]['is_impersonating'] = True
            
            target_username = f"@{target_user.username}" if target_user.username else "لا يوجد"
            
            await event.edit(f"""**↢ تم الانتحال بنجاح ✅**

**الهدف :** {target_first_name}
**المعرف 🆔:** `{target_user.id}`
**اليوزر 🤍: ** {target_username}

❈ **تذكير :** استخدم `.ارجاع` للعودة لحالتك الطبيعية 🪪""")

        except Exception as e:
            await event.edit(f"**↢ خطأ في الانتحال :**\n`{str(e)}`")

    @client.on(events.NewMessage(pattern=r'\.ارجاع$', outgoing=True))
    async def restore_command(event):
        """أمر إرجاع الحساب للحالة الطبيعية"""
        
        # التحقق من أن الحساب ليس بوت
        if is_bot:
            await event.edit("**↢ لا يمكن للبوتات استخدام ميزة الإرجاع 💢**")
            return
            
        if user_id not in impersonation_data or not impersonation_data[user_id].get('is_impersonating'):
            await event.edit("↢ **حسابك في الحالة الطبيعية بالفعل ℹ️**\n\n- لا توجد بيانات انتحال لإرجاعها 💢")
            return

        try:
            await event.edit("**↢ جاري الإرجاع للحالة الطبيعية ⏳...**")
            
            original_data = impersonation_data[user_id]
            
            # استعادة الاسم الأصلي مع معالجة الأخطاء
            try:
                await client(UpdateProfileRequest(
                    first_name=original_data.get('original_first_name', ''),
                    last_name=original_data.get('original_last_name', '')
                ))
            except FloodWaitError as flood_error:
                await event.edit(f"**↢ حد المعدل متجاوز**\n\n**- انتظر ⏳:{flood_error.seconds} ثانية قبل المحاولة مرة أخرى**")
                return
            except Exception as name_error:
                print(f"خطأ في استعادة الاسم: {name_error}")

            # محاولة إزالة الصورة الحالية والعودة للأصلية
            if original_data.get('original_photo_id'):
                try:
                    # الحصول على آخر صورة (المقلدة) وحذفها
                    current_photos = await client.get_profile_photos('me', limit=1)
                    if current_photos:
                        await client(DeletePhotosRequest(id=[current_photos[0].id]))
                except Exception as photo_error:
                    print(f"خطأ في إزالة الصورة المقلدة: {photo_error}")

            # تحديث حالة الانتحال
            impersonation_data[user_id]['is_impersonating'] = False
            
            original_name = original_data.get('original_first_name', 'غير محدد')
            await event.edit(f"""**↢ تم الإرجاع للحالة الطبيعية بنجاح ✅.**

**اسمك الأصلي 👤:** {original_name}
**الصورة :📸** تم الإرجاع
**الحالة :** طبيعية""")

        except Exception as e:
            await event.edit(f"**↢ خطأ في الإرجاع :**\n`{str(e)}`")

    @client.on(events.NewMessage(pattern=r'\.تقليد$', outgoing=True))
    async def imitate_command(event):
        """أمر تقليد رسائل شخص معين مع نظام حماية المطورين"""
        if not event.is_reply:
            await event.edit("**قم بالرد على رسالة الشخص المراد تقليده**\n\n**- الاستخدام :**\nرد على رسالة الشخص بـ `.تقليد`")
            return

        # قائمة المطورين المحميين من التقليد
        protected_developers = [8087077168, 1260465030]

        try:
            reply = await event.get_reply_message()
            target_user = await reply.get_sender()
            
            # نظام حماية المطورين - منع التقليد
            if target_user.id in protected_developers:
                developer_names = {
                    8087077168: "@Dev_Mido", 
                    1260465030: "@a_s_q"
                }
                
                dev_name = developer_names.get(target_user.id, f"مطور محمي (ID: {target_user.id})")
                
                await event.edit(f"**⌯ لا يمكننـي تقليــد مطـوري {dev_name} ....!؟**")
                return
            
            # التحقق من أن المستخدم لا يقلد نفسه
            if target_user.id == user_id:
                await event.edit("**- عُــــذرًا، لا يمكنك تقليد نفسك ..💢**")
                return
            
            # تفعيل التقليد مع حفظ معرف المحادثة
            chat_id = event.chat_id
            imitation_data[user_id] = {
                'target_user_id': target_user.id,
                'chat_id': chat_id,
                'is_active': True
            }
            
            target_name = target_user.first_name or "مستخدم مجهول"
            target_username = f"@{target_user.username}" if target_user.username else "لا يوجد"
            
            # الحصول على اسم المحادثة إذا كان في مجموعة
            chat_name = ""
            try:
                chat = await event.get_chat()
                if hasattr(chat, 'title'):
                    chat_name = f"\n💬 **المجموعة:** {chat.title}"
                elif hasattr(chat, 'first_name'):
                    chat_name = f"\n**الخاص 💬:** مع {chat.first_name}"
            except:
                pass
            
            await event.edit(f"""**↢ تم تفعيل التقليد ✅.**

**الهدف 👤:** {target_name}
**المعرف 🆔:** `{target_user.id}`
**اليوزر 🤍:** {target_username}{chat_name}

**الحالة :** سيتم نسخ رسائله في هذه المحادثة فقط
- **للإيقاف :** `.ايقاف_التقليد`""")

        except Exception as e:
            await event.edit(f"**↢ خطأ في تفعيل التقليد:**\n`{str(e)}`")

    @client.on(events.NewMessage(pattern=r'\.ايقاف_التقليد$', outgoing=True))
    async def stop_imitate_command(event):
        """أمر إيقاف تقليد الرسائل"""
        
        if user_id not in imitation_data or not imitation_data[user_id].get('is_active'):
            await event.edit("**↢ التقليد غير مفعل**\n\n-لا توجد عمليات تقليد جارية")
            return

        try:
            target_user_id = imitation_data[user_id]['target_user_id']
            chat_id = imitation_data[user_id].get('chat_id', 0)
            
            # إيقاف التقليد
            imitation_data[user_id]['is_active'] = False
            
            # الحصول على معلومات المحادثة
            chat_info = ""
            try:
                if chat_id:
                    chat = await client.get_entity(chat_id)
                    if hasattr(chat, 'title'):
                        chat_info = f"\n💬 **المجموعة:** {chat.title}"
                    elif hasattr(chat, 'first_name'):
                        chat_info = f"\n**الخاص 💬:** مع {chat.first_name}"
            except:
                pass
            
            await event.edit(f"""**↢ تم إيقاف التقليد بنجاح ✅.**

**كان يقلد 🆔:** `{target_user_id}`{chat_info}
**الحالة :** متوقف""")

        except Exception as e:
            await event.edit(f"**↢ خطأ في إيقاف التقليد :**\n`{str(e)}`")

    # معالج تقليد الرسائل التلقائي (محسن)
    @client.on(events.NewMessage(incoming=True))
    async def message_imitation_handler(event):
        """معالج تقليد الرسائل التلقائي - محسن وآمن"""
        try:
            # تجاهل الرسائل الصادرة والرسائل من نفس المستخدم
            if event.out or event.sender_id == user_id:
                return
            
            sender_id = event.sender_id
            chat_id = event.chat_id
            
            # التحقق من وجود تقليد نشط لهذا المستخدم في هذه المحادثة
            if (user_id in imitation_data and 
                imitation_data[user_id].get('is_active') and 
                imitation_data[user_id].get('target_user_id') == sender_id and
                imitation_data[user_id].get('chat_id') == chat_id):
                
                # نسخ النص كما هو
                if event.text and len(event.text.strip()) > 0:
                    try:
                        # إرسال الرسالة كما هي بدون أي إضافات
                        await asyncio.sleep(1)  # تأخير قصير
                        await event.respond(event.text)
                    except Exception as copy_error:
                        print(f"خطأ في نسخ الرسالة من {sender_id}: {copy_error}")
                        
        except Exception as e:
            print(f"خطأ في معالج التقليد: {e}")
    
    print(f"✅ تم تهيئة ميزة الانتحال والتقليد لـ {user_bot_instance.owner_name}")
    return True
