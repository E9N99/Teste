#!/usr/bin/env python3
"""
ميزة مراقبة الأشخاص
====================================
نظام مراقبة تغييرات الأشخاص في Telegram

المميزات:
- مراقبة تغيير الاسم
- مراقبة تغيير اليوزر
- مراقبة تغيير البايو
- مراقبة تغيير الصورة الشخصية
- إشعارات فورية عند أي تغيير

الأوامر:
- .راقب - إضافة شخص للمراقبة (بالرد أو @username)
- .المراقبين - عرض قائمة الأشخاص المراقبين
- .الغاء_مراقبة - إيقاف مراقبة شخص (بالرد أو @username)
"""

import asyncio
from datetime import datetime
from telethon import events, types
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.functions.photos import GetUserPhotosRequest
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active

# اسم collection في MongoDB
MONITORING_DATA_COLLECTION = 'monitoring_data'

def load_monitoring_data():
    """تحميل بيانات المراقبة من MongoDB"""
    try:
        return load_data(MONITORING_DATA_COLLECTION, {})
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات المراقبة: {e}")
        return {}

def save_monitoring_data(data):
    """حفظ بيانات المراقبة في MongoDB"""
    try:
        return save_data(MONITORING_DATA_COLLECTION, data)
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات المراقبة: {e}")
        return False

def get_monitored_users(user_id):
    """الحصول على قائمة الأشخاص المراقبين لمستخدم معين"""
    data = load_monitoring_data()
    user_key = str(user_id)
    return data.get(user_key, {})

def add_monitored_user(user_id, target_id, target_data):
    """إضافة شخص للمراقبة"""
    data = load_monitoring_data()
    user_key = str(user_id)
    target_key = str(target_id)
    
    if user_key not in data:
        data[user_key] = {}
    
    data[user_key][target_key] = target_data
    save_monitoring_data(data)
    return True

def remove_monitored_user(user_id, target_id):
    """إزالة شخص من المراقبة"""
    data = load_monitoring_data()
    user_key = str(user_id)
    target_key = str(target_id)
    
    if user_key in data and target_key in data[user_key]:
        del data[user_key][target_key]
        save_monitoring_data(data)
        return True
    return False

async def get_user_info(client, user_id):
    """الحصول على معلومات المستخدم الكاملة"""
    try:
        user = await client.get_entity(user_id)
        full_user = await client(GetFullUserRequest(user))
        
        # الحصول على عدد الصور
        photos = await client(GetUserPhotosRequest(
            user_id=user,
            offset=0,
            max_id=0,
            limit=1
        ))
        
        return {
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'username': user.username or '',
            'bio': getattr(full_user.full_user, 'about', '') or '',
            'photo_count': photos.count if hasattr(photos, 'count') else 0,
            'last_checked': datetime.now().isoformat()
        }
    except Exception as e:
        print(f"❌ خطأ في الحصول على معلومات المستخدم {user_id}: {e}")
        return None

async def check_user_changes(client, owner_id, target_id, old_data):
    """فحص التغييرات على المستخدم"""
    new_data = await get_user_info(client, target_id)
    
    if not new_data:
        return None, None
    
    changes = []
    
    # فحص تغيير الاسم
    old_name = f"{old_data.get('first_name', '')} {old_data.get('last_name', '')}".strip()
    new_name = f"{new_data.get('first_name', '')} {new_data.get('last_name', '')}".strip()
    
    if old_name != new_name:
        changes.append({
            'type': 'name',
            'old': old_name,
            'new': new_name
        })
    
    # فحص تغيير اليوزر
    if old_data.get('username', '') != new_data.get('username', ''):
        changes.append({
            'type': 'username',
            'old': old_data.get('username', 'بدون يوزر'),
            'new': new_data.get('username', 'بدون يوزر')
        })
    
    # فحص تغيير البايو
    if old_data.get('bio', '') != new_data.get('bio', ''):
        changes.append({
            'type': 'bio',
            'old': old_data.get('bio', 'بدون بايو'),
            'new': new_data.get('bio', 'بدون بايو')
        })
    
    # فحص تغيير الصورة
    if old_data.get('photo_count', 0) != new_data.get('photo_count', 0):
        changes.append({
            'type': 'photo',
            'old': old_data.get('photo_count', 0),
            'new': new_data.get('photo_count', 0)
        })
    
    return changes, new_data

async def send_change_notification(client, owner_id, target_id, changes):
    """إرسال إشعار بالتغييرات"""
    try:
        target_user = await client.get_entity(target_id)
        target_name = target_user.first_name or "مستخدم"
        
        for change in changes:
            if change['type'] == 'name':
                message = f"""⋄ : العينتين السيد قام بتغيير اسمه من
{change['old']} الي السيد
[{change['new']}](tg://user?id={target_id})
السيد
شلونكم

إرسال رسالة"""
                
            elif change['type'] == 'username':
                message = f"""⋄ : العينتين السيد قام بتغيير اليوزر من
@{change['old']} الى @{change['new']}
[{target_name}](tg://user?id={target_id})
السيد
شلونكم

إرسال رسالة"""
                
            elif change['type'] == 'bio':
                message = f"""⋄ : العينتين السيد قام بتغيير البايو
[{target_name}](tg://user?id={target_id})

📝 **البايو القديم:**
{change['old'][:100]}

📝 **البايو الجديد:**
{change['new'][:100]}

إرسال رسالة"""
                
            elif change['type'] == 'photo':
                message = f"""⋄ : العينتين السيد قام بتغيير الصورة الشخصية
[{target_name}](tg://user?id={target_id})
السيد
شلونكم

إرسال رسالة"""
            
            # إرسال الإشعار مع صورة المستخدم إن وجدت
            try:
                await client.send_message(
                    owner_id,
                    message,
                    file=target_user if hasattr(target_user, 'photo') and target_user.photo else None
                )
            except:
                await client.send_message(owner_id, message)
            
            # تأخير قصير بين الرسائل
            await asyncio.sleep(1)
            
    except Exception as e:
        print(f"❌ خطأ في إرسال الإشعار: {e}")

async def monitoring_loop(client, owner_id):
    """حلقة المراقبة الرئيسية"""
    while True:
        try:
            monitored = get_monitored_users(owner_id)
            
            for target_id, old_data in monitored.items():
                try:
                    changes, new_data = await check_user_changes(
                        client, 
                        owner_id, 
                        int(target_id), 
                        old_data
                    )
                    
                    if changes and new_data:
                        # إرسال الإشعارات
                        await send_change_notification(
                            client, 
                            owner_id, 
                            int(target_id), 
                            changes
                        )
                        
                        # تحديث البيانات
                        add_monitored_user(owner_id, int(target_id), new_data)
                    
                    # تأخير قصير بين فحص المستخدمين
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    print(f"❌ خطأ في فحص المستخدم {target_id}: {e}")
                    continue
            
            # الانتظار 30 ثانية قبل الفحص التالي
            await asyncio.sleep(30)
            
        except Exception as e:
            print(f"❌ خطأ في حلقة المراقبة: {e}")
            await asyncio.sleep(30)

def init_feature(client, owner_id, owner_name):
    """تهيئة ميزة مراقبة الأشخاص"""
    
    print(f"✅ تم تحميل ميزة مراقبة الأشخاص للمستخدم {owner_name}")
    
    # بدء حلقة المراقبة في الخلفية
    asyncio.create_task(monitoring_loop(client, owner_id))
    
    @client.on(events.NewMessage(pattern=r'^\.راقب(?:\s+@?(.+))?$', outgoing=True))
    async def monitor_user_command(event):
        """أمر إضافة شخص للمراقبة"""
        try:
            target_user = None
            args = event.pattern_match.group(1)
            
            # الحصول على المستخدم المستهدف
            if event.is_reply:
                reply = await event.get_reply_message()
                target_user = await reply.get_sender()
            elif args:
                try:
                    username = args.strip().lstrip('@')
                    target_user = await client.get_entity(username)
                except:
                    await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `@{username}`")
                    return
            else:
                await event.edit("❌ **الاستخدام:**\n`.راقب` - بالرد\n`.راقب @username`")
                return
            
            if not target_user:
                await event.edit("❌ **خطأ في الحصول على المستخدم**")
                return
            
            # فحص إذا كان مراقب مسبقاً
            monitored = get_monitored_users(owner_id)
            if str(target_user.id) in monitored:
                await event.edit(f"⚠️ **[{target_user.first_name}](tg://user?id={target_user.id}) مراقب مسبقاً**")
                return
            
            await event.edit(f"⏳ **جاري إضافة [{target_user.first_name}](tg://user?id={target_user.id}) للمراقبة...**")
            
            # الحصول على البيانات الحالية
            user_data = await get_user_info(client, target_user.id)
            
            if not user_data:
                await event.edit("❌ **خطأ في الحصول على بيانات المستخدم**")
                return
            
            # إضافة للمراقبة
            add_monitored_user(owner_id, target_user.id, user_data)
            
            success_msg = f"""✅ **تمت إضافة [{target_user.first_name}](tg://user?id={target_user.id}) للمراقبة بنجاح!**

📊 **البيانات الحالية:**
👤 الاسم: {user_data['first_name']} {user_data['last_name']}
🆔 اليوزر: @{user_data['username'] if user_data['username'] else 'بدون'}
📝 البايو: {user_data['bio'][:50] if user_data['bio'] else 'بدون'}...

⏱ **سيتم الفحص كل 30 ثانية**"""
            
            await event.edit(success_msg)
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
    
    @client.on(events.NewMessage(pattern=r'^\.المراقبين$', outgoing=True))
    async def list_monitored_command(event):
        """أمر عرض قائمة الأشخاص المراقبين"""
        try:
            monitored = get_monitored_users(owner_id)
            
            if not monitored:
                await event.edit("📭 **لا يوجد أشخاص مراقبين حالياً**\n\nاستخدم `.راقب` لإضافة شخص")
                return
            
            message = "👁 **قائمة الأشخاص المراقبين:**\n\n"
            
            for idx, (target_id, data) in enumerate(monitored.items(), 1):
                try:
                    target_user = await client.get_entity(int(target_id))
                    name = f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
                    username = data.get('username', 'بدون')
                    
                    message += f"{idx}. [{name}](tg://user?id={target_id})\n"
                    message += f"   🆔 @{username}\n"
                    message += f"   ⏰ آخر فحص: {data.get('last_checked', 'غير معروف')[:16]}\n\n"
                except:
                    continue
            
            message += f"📊 **المجموع:** {len(monitored)} شخص"
            
            await event.edit(message)
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
    
    @client.on(events.NewMessage(pattern=r'^\.الغاء_مراقبة(?:\s+@?(.+))?$', outgoing=True))
    async def stop_monitoring_command(event):
        """أمر إيقاف مراقبة شخص"""
        try:
            target_user = None
            args = event.pattern_match.group(1)
            
            # الحصول على المستخدم المستهدف
            if event.is_reply:
                reply = await event.get_reply_message()
                target_user = await reply.get_sender()
            elif args:
                try:
                    username = args.strip().lstrip('@')
                    target_user = await client.get_entity(username)
                except:
                    await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `@{username}`")
                    return
            else:
                await event.edit("❌ **الاستخدام:**\n`.الغاء_مراقبة` - بالرد\n`.الغاء_مراقبة @username`")
                return
            
            if not target_user:
                await event.edit("❌ **خطأ في الحصول على المستخدم**")
                return
            
            # إزالة من المراقبة
            if remove_monitored_user(owner_id, target_user.id):
                await event.edit(f"✅ **تم إيقاف مراقبة [{target_user.first_name}](tg://user?id={target_user.id}) بنجاح**")
            else:
                await event.edit(f"⚠️ **[{target_user.first_name}](tg://user?id={target_user.id}) غير مراقب أصلاً**")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")

def get_commands_list():
    """إرجاع قائمة الأوامر المتاحة"""
    return ["راقب", "المراقبين", "الغاء_مراقبة"]
