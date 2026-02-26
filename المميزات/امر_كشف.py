#!/usr/bin/env python3
"""
ميزة أمر الكشف عن معلومات المستخدمين (.ا و .كشف)
إضافة بواسطة نظام المميزات المنفصلة
"""

import asyncio
import random
from telethon import events
from telethon.errors import FloodWaitError, UserNotMutualContactError, UserPrivacyRestrictedError
from telethon.tl.types import User, Chat, Channel, ChannelParticipantAdmin, ChannelParticipantCreator
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.errors.rpcerrorlist import UserNotParticipantError
from datetime import datetime

class UserInfoFeature:
    """ميزة كشف معلومات المستخدمين - نظام منفصل"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
        self.interaction_levels = [
            "تفاعلك حلو",
            "لا يحكي أساساً", 
            "الاسطوره بالدردشه",
            "ما يهتم بأحد اصلا"
        ]
        
    def register_handlers(self):
        """تسجيل معالجات الأوامر - فقط .كشف (أمر .ايدي في userbot_complete.py)"""
        
        @self.client.on(events.NewMessage(pattern=r'^\.كشف$', outgoing=True))
        async def user_info_reply_command(event):
            """أمر .كشف بالريبلي على رسالة شخص آخر"""
            try:
                # التحقق من وجود ريبلي
                if not event.reply_to_msg_id:
                    await event.edit("**↢ يجب الرد على رسالة المستخدم المراد الكشف عنه 💢**")
                    return
                    
                await event.edit("**↢ جاري الكشف عن معلومات المستخدم 🔍...**")
                await asyncio.sleep(1)
                
                # الحصول على الرسالة المرد عليها
                replied_msg = await event.get_reply_message()
                if not replied_msg:
                    await event.edit("**↢ لا يمكن العثور على الرسالة المرد عليها 💢**")
                    return
                    
                # حفظ الـ event للاستخدام في format_user_info
                self._current_event = event
                
                # الحصول على معلومات المستخدم
                target_user = await self.client.get_entity(replied_msg.sender_id)
                user_info = await self.format_user_info(target_user, is_self=False)
                
                # محاولة إرسال صورة البروفايل مع المعلومات
                try:
                    photos = await self.client.get_profile_photos(target_user)
                    if photos:
                        await event.reply(user_info, file=photos[0])
                        await event.delete()  # حذف الرسالة الأصلية
                    else:
                        await event.edit(user_info)
                except Exception as photo_error:
                    print(f"↢ خطأ في جلب صورة المستخدم 💢: {photo_error}")
                    await event.edit(user_info)
                
            except Exception as e:
                await event.edit(f"**↢ خطأ في الحصول على معلومات المستخدم :** `{str(e)}`")
                
    async def format_user_info(self, user, is_self=False):
        """تنسيق معلومات المستخدم"""
        try:
            # الحصول على المعلومات الأساسية
            first_name = getattr(user, 'first_name', 'غير محدد') or 'غير محدد'
            last_name = getattr(user, 'last_name', '') or ''
            username = getattr(user, 'username', None)
            if not username:
                username = "لا يوجد"
            user_id = getattr(user, 'id', 'غير محدد')
            is_premium = getattr(user, 'premium', False)
            bio = getattr(user, 'about', 'غير محدد') or 'غير محدد'
            
            # تكوين الاسم الكامل
            full_name = first_name
            if last_name:
                full_name += f" {last_name}"
                
            # تحديد الرتبة بشكل ديناميكي
            try:
                from telethon import events
                if hasattr(self, '_current_event'):
                    event = self._current_event
                    if event.is_private:
                        rank = "محادثة 💬"
                    elif event.chat_id == self.user_id:
                        rank = "لا يوجد رتبة"
                    else:
                        try:
                            chat = await event.get_chat()
                            participant = await self.client(GetParticipantRequest(
                                channel=chat,
                                participant=user.id
                            ))
                            if isinstance(participant.participant, (ChannelParticipantAdmin, ChannelParticipantCreator)):
                                rank = "مشرف 👨‍💼"
                            else:
                                rank = "عضو 👤"
                        except:
                            rank = "عضو 👤"
                else:
                    rank = "مطور السورس 🫡" if is_self else "منصب السورس"
            except:
                rank = "مطور السورس 🫡" if is_self else "منصب السورس"
            
            premium_status = "نعم" if is_premium else "لا"
            
            # تحديد عدد الصور (محاكاة)
            try:
                photos = await self.client.get_profile_photos(user)
                photo_count = len(photos) if photos else 0
            except:
                photo_count = "غير محدد"
                
            # اختيار مستوى التفاعل عشوائياً
            interaction = random.choice(self.interaction_levels)
            
            # تنسيق المعلومات
            info_text = f"""◅ مـعلومـات المسـتخـدم مـن تيبـثون 

✮ الاسـم ⇠ {full_name}
✮ المعـرف ⇠ {f"@{username}" if username != "لا يوجد" else username}
✮ الايـدي ⇠ {user_id}
✮ الرتبـــه ⇠ {rank}
✮ الحـساب بريميوم ⇠ {premium_status}
✮ الصـور ⇠ {photo_count}
✮ البايـو ⇠ {bio}
✮ التفاعل ⇠ {interaction}"""

            return info_text
            
        except Exception as e:
            return f"**↢ خطأ في تنسيق المعلومات :** `{str(e)}`"

def init_feature(client, user_id: int, owner_name: str):
    """إعداد ميزة كشف معلومات المستخدمين"""
    try:
        feature = UserInfoFeature(client, user_id, owner_name)
        feature.register_handlers()
        print(f"✅ تم تحميل ميزة كشف معلومات المستخدمين لـ {owner_name}")
        return feature
    except Exception as e:
        print(f"❌ خطأ في إعداد ميزة كشف معلومات المستخدمين: {e}")
        return None
