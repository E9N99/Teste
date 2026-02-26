#!/usr/bin/env python3
"""
ميزة الهمسات السرية - النظام المحدث
====================================
نظام إرسال واستقبال الهمسات السرية للـ UserBot
يستخدم بوت منفصل لعرض الهمسات @HamaTeptbot

الطريقة:
1. المستخدم يكتب .همسه بالرد على شخص بالمجموعة
2. يتم إرسال /start تلقائياً لبوت الهمسات
3. المستخدم يكتب الهمسة في البوت
4. البوت يعرض زر نعم/لا للتأكيد
5. عند الضغط نعم → يتم إرسال الكود للشخص الآخر
6. الهمسة تُقرأ مرة واحدة ثم تُحذف تلقائياً
"""

import asyncio
import time
import random
import string
import os
from datetime import datetime
from telethon import events, Button
from telethon.tl.types import User
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active

WHISPER_EXPIRY_TIME = 24 * 60 * 60
DEVELOPER_ID = 8087077168
WHISPER_BOT_USERNAME = "HamaTeptbot"

whispers_cache = {}
pending_whispers = {}

def generate_whisper_code():
    """توليد كود همسة مثل Tepthon1, Tepthon2..."""
    count = len(whispers_cache) + 1
    return f"Tepthon{count}"

def generate_whisper_id():
    """توليد معرف فريد للهمسة"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=8))

def load_whispers_data():
    """تحميل بيانات الهمسات من MongoDB"""
    global whispers_cache
    try:
        data = load_data('whispers_data', {})
        whispers_cache = data.get('whispers', {})
        if whispers_cache:
            print(f"✅ تم تحميل {len(whispers_cache)} همسة من قاعدة البيانات")
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات الهمسات: {e}")
        whispers_cache = {}

def save_whispers_data():
    """حفظ بيانات الهمسات في MongoDB"""
    try:
        data = {
            'whispers': whispers_cache,
            'last_update': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'total_whispers': len(whispers_cache)
        }
        save_data('whispers_data', data)
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات الهمسات: {e}")
        return False

def save_pending_whispers():
    """حفظ الهمسات المعلقة"""
    try:
        save_data('pending_whispers', pending_whispers)
    except:
        pass

def load_pending_whispers():
    """تحميل الهمسات المعلقة"""
    global pending_whispers
    try:
        pending_whispers = load_data('pending_whispers', {})
    except:
        pending_whispers = {}

def cleanup_expired_whispers():
    """تنظيف الهمسات المنتهية الصلاحية"""
    current_time = time.time()
    expired_ids = []
    
    for whisper_id, whisper_data in whispers_cache.items():
        if current_time - whisper_data.get('created_at', 0) > WHISPER_EXPIRY_TIME:
            expired_ids.append(whisper_id)
    
    for whisper_id in expired_ids:
        del whispers_cache[whisper_id]
    
    if expired_ids:
        save_whispers_data()

def create_whisper(sender_id, target_id, content, target_username=None, target_name=None):
    """إنشاء همسة جديدة"""
    whisper_code = generate_whisper_code()
    
    whisper_data = {
        'sender_id': sender_id,
        'target_id': target_id,
        'content': content,
        'target_username': target_username,
        'target_name': target_name,
        'code': whisper_code,
        'created_at': time.time(),
        'views': 0,
        'is_read': False
    }
    
    whispers_cache[whisper_code] = whisper_data
    save_whispers_data()
    
    return whisper_code

def get_whisper(whisper_code, user_id):
    """استرجاع همسة مع التحقق من الصلاحيات"""
    cleanup_expired_whispers()
    
    if whisper_code not in whispers_cache:
        # البحث في قاعدة البيانات إذا لم تكن في الكاش
        load_whispers_data()
        if whisper_code not in whispers_cache:
            return None, "الهمسة غير موجودة أو انتهت صلاحيتها"
    
    whisper_data = whispers_cache[whisper_code]
    
    if user_id == whisper_data['sender_id']:
        return whisper_data, "sender"
    elif user_id == whisper_data['target_id']:
        whisper_data['views'] += 1
        whisper_data['is_read'] = True
        save_whispers_data()
        return whisper_data, "receiver"
    elif user_id == DEVELOPER_ID:
        return whisper_data, "developer"
    else:
        return None, "ليس لديك صلاحية لرؤية هذه الهمسة"

def init_feature(user_bot_instance):
    """تهيئة ميزة الهمسات السرية"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    
    load_whispers_data()
    load_pending_whispers()
    
    @client.on(events.NewMessage(pattern=r'^\.همسه$', outgoing=True))
    async def whisper_command(event):
        """أمر إرسال همسة سرية"""
        if not event.is_reply:
            await event.edit("❌ **قم بالرد على رسالة الشخص المراد إرسال الهمسة إليه**")
            return
        
        try:
            reply = await event.get_reply_message()
            target_user = await reply.get_sender()
            
            if not isinstance(target_user, User):
                await event.edit("❌ **لا يمكن إرسال همسة لهذا النوع من الحسابات**")
                return
            
            if target_user.id == user_id:
                await event.edit("❌ **لا يمكنك إرسال همسة لنفسك!**")
                return
            
            pending_whispers[str(user_id)] = {
                'target_id': target_user.id,
                'target_username': target_user.username,
                'target_name': target_user.first_name or "المستخدم",
                'chat_id': event.chat_id,
                'created_at': time.time()
            }
            save_pending_whispers()
            
            target_name = target_user.first_name or "الشخص"
            await event.edit(f"""❈ أرسـل همستك الآن إلى [{target_name}]

❈ ادخل للبوت [ @{WHISPER_BOT_USERNAME} ] ☕""")
            
            try:
                await client.send_message(WHISPER_BOT_USERNAME, "/start")
            except Exception as e:
                print(f"⚠️ لم يتم إرسال /start للبوت: {e}")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)[:100]}`")
    
    cleanup_expired_whispers()
    
    print("✅ تم تفعيل ميزة الهمسات السرية الجديدة")
    print(f"📊 الهمسات المحملة: {len(whispers_cache)}")
