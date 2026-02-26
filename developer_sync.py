#!/usr/bin/env python3
"""
نظام مزامنة بيانات المنصبين للمطورين - نسخة محسنة
===================================================
- يرسل ملف DevHmd-Ahmed.json للقناة @TepthonRender عند كل تنصيب جديد
- أمر `استرجاع` لتحميل الملف من القناة وتشغيل المنصبين
- دعم الاسترجاع بالرد على ملف محدد في القناة
- حذف تلقائي للجلسة عند إلغاء التنصيب

المطورين:
- Ahmed (ID من متغير البيئة The_OwnDev_Can_Run_Only)
- Hamad (ID من متغير البيئة The_OwnDev_Can_Run_Only)

طرق الاسترجاع:
1. كتابة `استرجاع` في أي مكان → يسترجع آخر ملف من القناة
2. الرد بـ `استرجاع` على ملف في القناة → يسترجع من الملف المحدد
"""

import os
import json
import asyncio
from datetime import datetime
from typing import Optional, Dict, List
from telethon import TelegramClient, events
from telethon.sessions import StringSession

CHANNEL_USERNAME = "@Tepthmak"
CHANNEL_ID = -1003657187265
DEV_FILE_NAME = "DevHmd-Ahmed.json"

OWNER_ID = os.environ.get('The_OwnDev_Can_Run_Only', '')

def get_developer_ids() -> List[int]:
    """جلب قائمة معرفات المطورين"""
    dev_ids = []
    if OWNER_ID:
        for oid in OWNER_ID.replace(' ', '').split(','):
            try:
                dev_ids.append(int(oid))
            except:
                pass
    return dev_ids

def is_developer(user_id: int) -> bool:
    """التحقق إذا كان المستخدم مطور"""
    return user_id in get_developer_ids()

async def get_channel_entity(client):
    """الحصول على entity القناة"""
    try:
        channel = await client.get_entity(CHANNEL_USERNAME)
        print(f"✅ تم الوصول للقناة {CHANNEL_USERNAME} بنجاح")
        return channel
    except Exception as e:
        print(f"⚠️ فشل الوصول للقناة {CHANNEL_USERNAME}: {e}")
        try:
            channel = await client.get_entity("TepthonRender")
            print(f"✅ تم الوصول للقناة TepthonRender بنجاح (بدون @)")
            return channel
        except Exception as e2:
            print(f"❌ فشل نهائي في الوصول للقناة: {e2}")
            print("💡 تأكد من:")
            print("   1. البوت مضاف كمشرف في القناة @TepthonRender")
            print("   2. البوت لديه صلاحية نشر الرسائل")
            print("   3. معرف القناة صحيح")
            return None

async def is_tepthon_render_channel(client, chat_id) -> bool:
    """التحقق إذا كانت المحادثة هي قناة TepthonRender"""
    try:
        channel = await get_channel_entity(client)
        if channel:
            return chat_id == channel.id or chat_id == getattr(channel, 'id', None)
    except:
        pass
    return False

async def send_dev_file_to_channel(client, users_data: dict, action: str = "تحديث"):
    """
    إرسال ملف DevHmd-Ahmed.json للقناة
    
    Args:
        client: عميل Telegram
        users_data: بيانات المستخدمين
        action: نوع العملية (تنصيب جديد/حذف/تحديث)
    """
    try:
        print(f"📤 بدء عملية إرسال ملف المنصبين ({action})...")
        
        channel = await get_channel_entity(client)
        if not channel:
            print("❌ لا يمكن الوصول للقناة - تأكد من إضافة البوت كمشرف")
            return False
        
        if hasattr(channel, 'left') and channel.left:
            print("⚠️ البوت ليس عضواً في القناة!")
            print("💡 أضف البوت للقناة كمشرف أولاً")
            return False
        
        if hasattr(channel, 'admin_rights') and not channel.admin_rights:
            print("⚠️ البوت ليس مشرفاً في القناة!")
            print("💡 أضف البوت كمشرف مع صلاحية نشر الرسائل")
        
        print(f"✅ تم الاتصال بالقناة: {getattr(channel, 'title', channel)}")
        
        dev_data = {
            "sync_info": {
                "last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "action": action,
                "total_users": len(users_data.get('active_users', {})),
                "sync_by": "TepthonFactory"
            },
            "active_users": users_data.get('active_users', {}),
            "metadata": users_data.get('metadata', {}),
            "version": users_data.get('version', '3.2')
        }
        
        with open(DEV_FILE_NAME, 'w', encoding='utf-8') as f:
            json.dump(dev_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ تم إنشاء الملف {DEV_FILE_NAME} محلياً")
        
        users_count = len(dev_data['active_users'])
        
        caption = f"""📦 **ملف بيانات المنصبين - {action}**

👥 عدد المنصبين: {users_count}
📅 التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
🔄 العملية: {action}

⚡ **TepthonFactory - نظام المزامنة التلقائي**"""
        
        print("📤 جاري إرسال الملف للقناة...")
        await client.send_file(
            channel,
            DEV_FILE_NAME,
            caption=caption
        )
        
        if os.path.exists(DEV_FILE_NAME):
            os.remove(DEV_FILE_NAME)
        
        print(f"✅ تم إرسال ملف المنصبين للقناة ({action})")
        return True
        
    except Exception as e:
        print(f"❌ فشل إرسال الملف للقناة: {e}")
        import traceback
        traceback.print_exc()
        if "ChatWriteForbiddenError" in str(type(e).__name__) or "forbidden" in str(e).lower():
            print("💡 البوت ليس لديه صلاحية الكتابة في القناة!")
            print("   حل: أضف البوت كمشرف مع صلاحية 'نشر الرسائل'")
        elif "ChannelPrivateError" in str(type(e).__name__):
            print("💡 القناة خاصة أو البوت غير عضو فيها!")
            print("   حل: أضف البوت للقناة أولاً")
        return False

async def download_dev_file_from_channel(client) -> Optional[dict]:
    """
    تحميل آخر ملف DevHmd-Ahmed.json من القناة
    
    Returns:
        dict أو None
    """
    try:
        channel = await get_channel_entity(client)
        if not channel:
            return None
        
        async for message in client.iter_messages(channel, limit=50):
            if message.document:
                file_name = getattr(message.document.attributes[0], 'file_name', '') if message.document.attributes else ''
                if file_name == DEV_FILE_NAME or 'DevHmd' in file_name:
                    temp_file = await message.download_media()
                    
                    try:
                        with open(temp_file, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        
                        os.remove(temp_file)
                        print(f"✅ تم تحميل ملف المنصبين من القناة")
                        return data
                    except json.JSONDecodeError:
                        os.remove(temp_file)
                        continue
        
        print("⚠️ لم يتم العثور على ملف المنصبين في القناة")
        return None
        
    except Exception as e:
        print(f"❌ فشل تحميل الملف من القناة: {e}")
        return None

async def download_dev_file_from_message(client, message) -> Optional[dict]:
    """
    تحميل ملف المنصبين من رسالة محددة (reply)
    
    Args:
        client: عميل Telegram
        message: الرسالة التي تحتوي على الملف
    
    Returns:
        dict أو None
    """
    try:
        if not message or not message.document:
            return None
        
        file_name = ''
        if message.document.attributes:
            for attr in message.document.attributes:
                if hasattr(attr, 'file_name'):
                    file_name = attr.file_name
                    break
        
        if not (file_name == DEV_FILE_NAME or 'DevHmd' in file_name or file_name.endswith('.json')):
            return None
        
        temp_file = await message.download_media()
        
        try:
            with open(temp_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            os.remove(temp_file)
            print(f"✅ تم تحميل ملف المنصبين من الرسالة: {file_name}")
            return data
        except json.JSONDecodeError:
            os.remove(temp_file)
            print(f"❌ الملف ليس JSON صالح: {file_name}")
            return None
            
    except Exception as e:
        print(f"❌ فشل تحميل الملف من الرسالة: {e}")
        return None

async def sync_new_installation(client, user_data: dict, user_id: str):
    """
    مزامنة تنصيب جديد مع القناة
    
    يتم استدعاء هذه الدالة عند كل تنصيب جديد
    """
    try:
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                all_data = json.load(f)
        else:
            all_data = {'active_users': {}}
        
        user_name = user_data.get('name', 'غير معروف')
        action = f"تنصيب جديد - {user_name}"
        
        await send_dev_file_to_channel(client, all_data, action)
        
    except Exception as e:
        print(f"⚠️ فشل مزامنة التنصيب الجديد: {e}")

async def sync_user_removal(client, user_id: str, user_name: str = ""):
    """
    مزامنة حذف مستخدم مع القناة
    
    يتم استدعاء هذه الدالة عند إلغاء تنصيب
    """
    try:
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                all_data = json.load(f)
        else:
            return
        
        action = f"إلغاء تنصيب - {user_name or user_id}"
        
        await send_dev_file_to_channel(client, all_data, action)
        
    except Exception as e:
        print(f"⚠️ فشل مزامنة الحذف: {e}")

async def restore_users_from_data(dev_data: dict, event, source: str = "القناة") -> bool:
    """
    استرجاع المنصبين من بيانات الملف
    
    Args:
        dev_data: بيانات الملف
        event: حدث الرسالة للرد
        source: مصدر البيانات للعرض
    
    Returns:
        True إذا نجح، False إذا فشل
    """
    try:
        active_users = dev_data.get('active_users', {})
        
        if not active_users:
            await event.reply("⚠️ الملف فارغ - لا يوجد منصبين!")
            return False
        
        if os.path.exists('users_data.json'):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            os.rename('users_data.json', f'users_data_backup_{timestamp}.json')
        
        restored_data = {
            'active_users': active_users,
            'version': dev_data.get('version', '3.2'),
            'last_update': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'total_users': len(active_users),
            'metadata': {
                'created': datetime.now().strftime("%Y-%m-%d"),
                'description': f'ملف مستعاد من {source} - مصنع اليوزر بوت',
                'restored_from': source
            }
        }
        
        with open('users_data.json', 'w', encoding='utf-8') as f:
            json.dump(restored_data, f, ensure_ascii=False, indent=2)
        
        users_count = len(active_users)
        sync_info = dev_data.get('sync_info', {})
        last_sync = sync_info.get('last_sync', 'غير معروف')
        
        result_msg = f"""✅ **تم استرجاع بيانات المنصبين بنجاح!**

👥 عدد المنصبين: {users_count}
📅 آخر مزامنة: {last_sync}
📁 المصدر: {source}

⚠️ **ملاحظة:** أعد تشغيل البوت لتفعيل المنصبين"""
        
        await event.reply(result_msg)
        return True
        
    except Exception as e:
        await event.reply(f"❌ **خطأ في الاسترجاع:** `{str(e)[:100]}`")
        return False

async def restore_users_from_channel(client, event) -> bool:
    """
    استرجاع وتشغيل المنصبين من ملف القناة
    
    Returns:
        True إذا نجح، False إذا فشل
    """
    try:
        dev_data = await download_dev_file_from_channel(client)
        
        if not dev_data:
            await event.reply("❌ لم يتم العثور على ملف المنصبين في القناة!")
            return False
        
        return await restore_users_from_data(dev_data, event, "TepthonRender Channel")
        
    except Exception as e:
        await event.reply(f"❌ **خطأ في الاسترجاع:** `{str(e)[:100]}`")
        return False

async def restore_users_from_reply(client, event) -> bool:
    """
    استرجاع المنصبين من ملف مُرد عليه
    
    Returns:
        True إذا نجح، False إذا فشل
    """
    try:
        reply_msg = await event.get_reply_message()
        
        if not reply_msg:
            await event.reply("❌ **لم يتم العثور على رسالة للرد عليها!**\n\nاستخدم الأمر كرد على ملف المنصبين.")
            return False
        
        if not reply_msg.document:
            await event.reply("❌ **الرسالة المُرد عليها لا تحتوي على ملف!**\n\nرد على ملف DevHmd-Ahmed.json")
            return False
        
        dev_data = await download_dev_file_from_message(client, reply_msg)
        
        if not dev_data:
            await event.reply("❌ **الملف غير صالح!**\n\nتأكد من أنه ملف JSON صحيح للمنصبين.")
            return False
        
        file_name = ''
        if reply_msg.document.attributes:
            for attr in reply_msg.document.attributes:
                if hasattr(attr, 'file_name'):
                    file_name = attr.file_name
                    break
        
        return await restore_users_from_data(dev_data, event, f"ملف: {file_name}")
        
    except Exception as e:
        await event.reply(f"❌ **خطأ في الاسترجاع:** `{str(e)[:100]}`")
        return False

def init_developer_sync(bot_client):
    """
    تهيئة نظام المزامنة للمطورين
    
    Args:
        bot_client: عميل البوت الرئيسي
    """
    
    @bot_client.on(events.NewMessage(pattern=r'^استرجاع$'))
    async def restore_handler(event):
        """معالج أمر استرجاع - يدعم الرد على ملف في القناة"""
        sender = await event.get_sender()
        sender_id = sender.id if sender else event.sender_id
        
        if not is_developer(sender_id):
            return
        
        reply_msg = await event.get_reply_message()
        
        if reply_msg and reply_msg.document:
            await event.reply("🔄 **جاري استرجاع بيانات المنصبين من الملف المحدد...**")
            await restore_users_from_reply(bot_client, event)
        else:
            await event.reply("🔄 **جاري استرجاع بيانات المنصبين من القناة...**")
            await restore_users_from_channel(bot_client, event)
    
    print(f"📦 تم تهيئة نظام مزامنة المطورين (استرجاع + رد على ملف)")

def init_userbot_sync(userbot_instance):
    """
    تهيئة نظام المزامنة لليوزربوت
    يُستخدم لإرسال التحديثات عند التنصيب/الحذف
    
    Args:
        userbot_instance: نسخة اليوزربوت
    """
    client = userbot_instance.ensure_client()
    user_id = userbot_instance.user_id
    owner_ids = get_developer_ids()
    
    if user_id not in owner_ids:
        return
    
    @client.on(events.NewMessage(pattern=r'^استرجاع$', outgoing=True))
    async def userbot_restore_handler(event):
        """معالج أمر استرجاع من اليوزربوت - يدعم الرد على ملف"""
        reply_msg = await event.get_reply_message()
        
        if reply_msg and reply_msg.document:
            await event.edit("🔄 **جاري استرجاع بيانات المنصبين من الملف المحدد...**")
            success = await restore_users_from_reply(client, event)
        else:
            await event.edit("🔄 **جاري استرجاع بيانات المنصبين من القناة...**")
            success = await restore_users_from_channel(client, event)
        
        if not success:
            await event.edit("❌ فشل في استرجاع البيانات!")
    
    print(f"📦 تم تهيئة نظام مزامنة المطورين لـ {userbot_instance.owner_name}")

_main_bot_client = None

def set_main_bot_client(client):
    """تعيين البوت الرئيسي للاستخدام في المزامنة"""
    global _main_bot_client
    _main_bot_client = client
    print("✅ [مزامنة] تم تعيين البوت الرئيسي للمزامنة")

async def notify_new_installation(user_data: dict, user_id: str):
    """
    إشعار بتنصيب جديد - يُستدعى من userbot_complete.py
    يستخدم البوت الرئيسي المتصل بالفعل
    """
    global _main_bot_client
    
    if not _main_bot_client:
        print("⚠️ [مزامنة] البوت الرئيسي غير متاح للمزامنة")
        return
    
    try:
        user_name = user_data.get('name', 'غير معروف')
        print(f"🔄 [مزامنة] إرسال ملف المنصبين للقناة {CHANNEL_USERNAME}...")
        print(f"   📝 المستخدم الجديد: {user_name} (ID: {user_id})")
        
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                all_data = json.load(f)
            print(f"✅ [مزامنة] تم تحميل بيانات {len(all_data.get('active_users', {}))} مستخدم")
        else:
            all_data = {'active_users': {}}
        
        result = await send_dev_file_to_channel(_main_bot_client, all_data, f"تنصيب جديد - {user_name}")
        
        if result:
            print(f"✅ [مزامنة] تم إرسال ملف المنصبين بنجاح (تنصيب: {user_name})")
        else:
            print(f"❌ [مزامنة] فشل إرسال الملف - تأكد من صلاحيات البوت في القناة")
        
    except Exception as e:
        print(f"⚠️ [مزامنة] فشل إشعار التنصيب: {e}")

async def notify_user_removal(user_id: str, user_name: str = ""):
    """
    إشعار بإلغاء تنصيب - يُستدعى من userbot_complete.py
    يستخدم البوت الرئيسي المتصل بالفعل
    """
    global _main_bot_client
    
    if not _main_bot_client:
        print("⚠️ [مزامنة] البوت الرئيسي غير متاح للمزامنة (حذف)")
        return
    
    try:
        print(f"🔄 [مزامنة] إرسال ملف المنصبين للقناة {CHANNEL_USERNAME} (حذف)...")
        
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                all_data = json.load(f)
        else:
            all_data = {'active_users': {}}
        
        result = await send_dev_file_to_channel(_main_bot_client, all_data, f"إلغاء تنصيب - {user_name or user_id}")
        
        if result:
            print(f"✅ [مزامنة] تم إرسال الملف بنجاح (حذف: {user_name or user_id})")
        else:
            print(f"❌ [مزامنة] فشل إرسال الملف (حذف)")
        
    except Exception as e:
        print(f"⚠️ [مزامنة] فشل إشعار الحذف: {e}")

def get_sync_commands():
    """إرجاع قائمة أوامر المزامنة"""
    return ["استرجاع"]
