#!/usr/bin/env python3
"""
ميزة تصدير واستيراد بيانات المنصبين
=====================================
أوامر للمالك فقط لتصدير واستيراد ملف users_data.json

الأوامر:
- .تصدير - إرسال ملف البيانات للمالك
- .استيراد - رد على ملف JSON لاستعادة البيانات
"""

import os
import json
import asyncio
from datetime import datetime
from telethon import events

OWNER_ID = os.environ.get('The_OwnDev_Can_Run_Only', '')

def get_owner_ids():
    """جلب قائمة معرفات المالكين"""
    owner_ids = []
    if OWNER_ID:
        for oid in OWNER_ID.replace(' ', '').split(','):
            try:
                owner_ids.append(int(oid))
            except:
                pass
    return owner_ids

def init_feature(user_bot_instance):
    """تهيئة ميزة التصدير والاستيراد"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    owner_ids = get_owner_ids()
    
    if user_id not in owner_ids:
        return
    
    @client.on(events.NewMessage(pattern=r'^\.تصدير$', outgoing=True))
    async def export_data_handler(event):
        """معالج أمر .تصدير"""
        try:
            await event.edit("📤 **جاري تصدير البيانات...**")
            
            if not os.path.exists('users_data.json'):
                await event.edit("❌ ملف البيانات غير موجود!")
                return
            
            with open('users_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            active_users = data.get('active_users', {})
            users_count = len(active_users)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"backup_users_{timestamp}.json"
            
            with open(backup_filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            caption = f"""📦 **نسخة احتياطية من بيانات المنصبين**

👥 عدد المستخدمين: {users_count}
📅 التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

⚠️ **احتفظ بهذا الملف في مكان آمن**
💡 استخدم `.استيراد` مع الرد على الملف لاستعادة البيانات"""
            
            await client.send_file(
                event.chat_id,
                backup_filename,
                caption=caption
            )
            
            await event.delete()
            
            os.remove(backup_filename)
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في التصدير:** `{str(e)[:100]}`")
    
    @client.on(events.NewMessage(pattern=r'^\.استيراد$', outgoing=True))
    async def import_data_handler(event):
        """معالج أمر .استيراد"""
        try:
            reply = await event.get_reply_message()
            
            if not reply or not reply.document:
                await event.edit("""❌ **يجب الرد على ملف JSON**

📝 **طريقة الاستخدام:**
1️⃣ أرسل ملف النسخة الاحتياطية
2️⃣ رد عليه بأمر `.استيراد`""")
                return
            
            if not reply.document.attributes:
                await event.edit("❌ الملف غير صالح!")
                return
            
            file_name = getattr(reply.document.attributes[0], 'file_name', '')
            if not file_name.endswith('.json'):
                await event.edit("❌ يجب أن يكون الملف بصيغة JSON!")
                return
            
            await event.edit("📥 **جاري استيراد البيانات...**")
            
            temp_file = await reply.download_media()
            
            try:
                with open(temp_file, 'r', encoding='utf-8') as f:
                    new_data = json.load(f)
            except json.JSONDecodeError:
                await event.edit("❌ الملف يحتوي على بيانات غير صالحة!")
                os.remove(temp_file)
                return
            
            if 'active_users' not in new_data:
                await event.edit("❌ صيغة الملف غير صحيحة! يجب أن يحتوي على `active_users`")
                os.remove(temp_file)
                return
            
            if os.path.exists('users_data.json'):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                os.rename('users_data.json', f'users_data_old_{timestamp}.json')
            
            with open('users_data.json', 'w', encoding='utf-8') as f:
                json.dump(new_data, f, ensure_ascii=False, indent=2)
            
            os.remove(temp_file)
            
            users_count = len(new_data.get('active_users', {}))
            
            await event.edit(f"""✅ **تم استيراد البيانات بنجاح!**

👥 عدد المستخدمين المستوردين: {users_count}

⚠️ **ملاحظة:** قد تحتاج لإعادة تشغيل البوت لتفعيل التغييرات""")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في الاستيراد:** `{str(e)[:100]}`")
    
    print(f"📦 تم تهيئة ميزة التصدير والاستيراد (.تصدير/.استيراد) لـ {user_bot_instance.owner_name}")

def get_commands_list():
    """إرجاع قائمة الأوامر المتاحة"""
    return ["تصدير", "استيراد"]
