#!/usr/bin/env python3
"""
ميزة الترحيب الجماعي - أوامر المطورين (.م15)
نظام ترحيب جماعي يسمح للمطورين بإرسال أمر ترحيب
يرد عليه جميع المستخدمين المنصبين للسورس في جروب الدعم
"""

import asyncio
import re
from typing import Optional
from telethon import events
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.errors import UserAlreadyParticipantError, FloodWaitError

DEVELOPER_IDS = [1260465030, 8087077168]
SUPPORT_GROUP_USERNAME = "TepthonHelp"

class GroupGreetingFeature:
    """ميزة الترحيب الجماعي في جروب الدعم"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
    async def is_member_of_support_group(self) -> bool:
        """التحقق من العضوية في جروب الدعم"""
        try:
            entity = await self.client.get_entity(SUPPORT_GROUP_USERNAME)
            await self.client.get_permissions(entity, 'me')
            return True
        except Exception:
            return False
    
    async def join_support_group(self) -> bool:
        """الانضمام لجروب الدعم تلقائياً"""
        try:
            entity = await self.client.get_entity(SUPPORT_GROUP_USERNAME)
            await self.client(JoinChannelRequest(entity))
            await asyncio.sleep(1)
            return True
        except UserAlreadyParticipantError:
            return True
        except FloodWaitError as e:
            print(f"⏰ انتظار {e.seconds} ثانية قبل الانضمام للمجموعة")
            await asyncio.sleep(e.seconds)
            return await self.join_support_group()
        except Exception as e:
            print(f"❌ خطأ في الانضمام للمجموعة: {e}")
            return False
    
    async def send_greeting_reply(self, message_id: int, chat_id: int, name: str):
        """إرسال رد الترحيب على الرسالة الأصلية"""
        try:
            is_member = await self.is_member_of_support_group()
            
            if not is_member:
                join_success = await self.join_support_group()
                if not join_success:
                    print(f"❌ فشل الانضمام لجروب الدعم للمستخدم {self.user_id}")
                    return
                print(f"✅ تم الانضمام لجروب الدعم للمستخدم {self.user_id}")
            
            await asyncio.sleep(0.5)
            
            greeting_message = f"ـ اهلا السورس يعمل 🤍."
            
            await self.client.send_message(
                chat_id,
                greeting_message,
                reply_to=message_id
            )
            
            print(f"✅ تم إرسال رد الترحيب من المستخدم {self.user_id}")
            
        except FloodWaitError as e:
            print(f"⏰ FloodWait للمستخدم {self.user_id}: انتظار {e.seconds} ثانية")
            await asyncio.sleep(e.seconds)
            await self.send_greeting_reply(message_id, chat_id, name)
        except Exception as e:
            print(f"❌ خطأ في إرسال رد الترحيب للمستخدم {self.user_id}: {e}")

def setup_group_greeting_handlers(client, user_id: int, owner_name: str):
    """تسجيل معالجات الترحيب الجماعي"""
    
    feature = GroupGreetingFeature(client, user_id, owner_name)
    
    @client.on(events.NewMessage(pattern=r'^\.ترحيب\s+(.+)$', outgoing=True))
    async def developer_greeting_command(event):
        """أمر الترحيب للمطورين فقط"""
        if user_id not in DEVELOPER_IDS:
            return
        
        try:
            chat = await event.get_chat()
            chat_username = getattr(chat, 'username', None)
            
            if chat_username != SUPPORT_GROUP_USERNAME:
                await event.edit("⚠️ **هذا الأمر يعمل فقط في جروب الدعم @TepthonHelp**")
                return
            
            name = event.pattern_match.group(1).strip()
            
            await event.edit(
                f"🩷 **- هلا مطور سيتم الان الرد عليك**"
            )
            
        except Exception as e:
            await event.edit(f"**- خطأ في تنفيذ الأمر**\n`{str(e)}`")
    
    @client.on(events.NewMessage(incoming=True))
    async def auto_greeting_listener(event):
        """مستمع تلقائي للرد على أوامر الترحيب من المطورين"""
        if user_id in DEVELOPER_IDS:
            return
        
        try:
            chat = await event.get_chat()
            chat_username = getattr(chat, 'username', None)
            
            if chat_username != SUPPORT_GROUP_USERNAME:
                return
            
            if event.sender_id not in DEVELOPER_IDS:
                return
            
            event_text = event.raw_text if hasattr(event, 'raw_text') else ''
            
            match = re.match(r'^\.ترحيب\s+(.+)$', event_text)
            if not match:
                return
            
            name = match.group(1).strip()
            
            await asyncio.sleep(1 + (user_id % 10))
            
            await feature.send_greeting_reply(
                event.id,
                event.chat_id,
                name
            )
            
        except Exception as e:
            print(f"❌ خطأ في معالج الاستماع للترحيب: {e}")
    
    print(f"✅ تم تحميل ميزة الترحيب الجماعي للمستخدم {user_id}")
    
    return feature

async def init_feature(client, user_id: int, owner_name: str):
    """تهيئة ميزة الترحيب الجماعي"""
    feature = setup_group_greeting_handlers(client, user_id, owner_name)
    
    # انضمام تلقائي لجروب الدعم عند بدء التشغيل
    try:
        is_member = await feature.is_member_of_support_group()
        if not is_member:
            print(f"🔄 محاولة الانضمام لجروب الدعم تلقائياً للمستخدم {user_id}...")
            join_success = await feature.join_support_group()
            if join_success:
                print(f"✅ تم الانضمام التلقائي لجروب الدعم للمستخدم {user_id}")
            else:
                print(f"⚠️ فشل الانضمام التلقائي لجروب الدعم للمستخدم {user_id}")
        else:
            print(f"✅ المستخدم {user_id} موجود بالفعل في جروب الدعم")
    except Exception as e:
        print(f"⚠️ خطأ في فحص/انضمام جروب الدعم للمستخدم {user_id}: {e}")
    
    return feature
