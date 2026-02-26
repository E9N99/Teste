#!/usr/bin/env python3
"""
بوت الهمسات السرية - @HamsaTepBot
====================================
بوت منفصل لاستقبال وإرسال الهمسات السرية
يستخدم MongoDB للتخزين الدائم

الطريقة الجديدة:
1. المستخدم يرسل /start بعد أمر .همسه
2. يكتب نص الهمسة
3. يظهر زر [نعم] [لا]
4. عند نعم → ينشئ كود ويخزن الهمسة
"""

import asyncio
import os
import time
from datetime import datetime
from telethon import TelegramClient, events, Button

try:
    from sql_handler import load_data, save_data, init_postgres, is_postgres_active
    init_mongodb = init_postgres
    is_mongodb_active = is_postgres_active
    MONGODB_HANDLER_AVAILABLE = True
except ImportError:
    MONGODB_HANDLER_AVAILABLE = False
    is_mongodb_active = lambda: False
    load_data = lambda x, y: y
    save_data = lambda x, y: False
    print("⚠️ sql_handler غير متاح")

BOT_TOKEN = os.getenv('WHISPER_BOT_TOKEN')
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
DEVELOPER_ID = 8087077168

whispers_cache = {}
pending_whispers = {}
user_states = {}
bot_client = None

def load_whispers_data():
    """تحميل بيانات الهمسات من MongoDB"""
    global whispers_cache
    try:
        if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
            data = load_data('whispers_data', {})
            whispers_cache = data.get('whispers', {}) if isinstance(data, dict) else {}
            print(f"🔐 [MongoDB] تم تحميل {len(whispers_cache)} همسة")
        else:
            whispers_cache = {}
            print("⚠️ MongoDB غير متصل - بيانات الهمسات فارغة")
    except Exception as e:
        print(f"❌ خطأ في تحميل الهمسات: {e}")
        whispers_cache = {}

def save_whispers_data():
    """حفظ بيانات الهمسات في MongoDB"""
    try:
        if MONGODB_HANDLER_AVAILABLE:
            data = {
                'whispers': whispers_cache,
                'last_update': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'total_whispers': len(whispers_cache)
            }
            save_data('whispers_data', data)
            return True
        return False
    except Exception as e:
        print(f"❌ خطأ في حفظ الهمسات: {e}")
        return False

def load_pending_whispers():
    """تحميل الهمسات المعلقة من MongoDB"""
    global pending_whispers
    try:
        if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
            pending_whispers = load_data('pending_whispers', {})
        else:
            pending_whispers = {}
    except Exception as e:
        print(f"❌ خطأ في تحميل الهمسات المعلقة: {e}")
        pending_whispers = {}

def save_pending_whispers():
    """حفظ الهمسات المعلقة في MongoDB"""
    try:
        if MONGODB_HANDLER_AVAILABLE:
            save_data('pending_whispers', pending_whispers)
    except Exception as e:
        print(f"❌ خطأ في حفظ الهمسات المعلقة: {e}")

def generate_whisper_code():
    """توليد كود همسة"""
    count = len(whispers_cache) + 1
    return f"Tepthon{count}"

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

def get_whisper(whisper_code, user_id, delete_after_read=False):
    """استرجاع همسة - التعديل: لا تُحذف تلقائياً إلا بطلب"""
    if whisper_code not in whispers_cache:
        return None, "الهمسة غير موجودة أو انتهت صلاحيتها"
    
    whisper_data = whispers_cache[whisper_code].copy()
    
    if user_id == whisper_data['sender_id']:
        return whisper_data, "sender"
    elif user_id == whisper_data['target_id']:
        whisper_data['views'] += 1
        whisper_data['is_read'] = True
        
        # تحديث الحالة في الكاش الأصلي
        whispers_cache[whisper_code]['views'] += 1
        whispers_cache[whisper_code]['is_read'] = True
        save_whispers_data()
        
        if delete_after_read:
            del whispers_cache[whisper_code]
            save_whispers_data()
            print(f"🗑️ تم حذف الهمسة {whisper_code} بعد القراءة")
        return whisper_data, "receiver"
    elif user_id == DEVELOPER_ID:
        return whisper_data, "developer"
    else:
        return None, "ليس لديك صلاحية لرؤية هذه الهمسة"

async def setup_bot():
    """إعداد البوت"""
    global bot_client
    
    if not BOT_TOKEN:
        print("❌ توكن بوت الهمسات (WHISPER_BOT_TOKEN) غير متاح")
        return False
    
    if not API_ID or not API_HASH:
        print("❌ API_ID أو API_HASH غير متاحين")
        return False
    
    try:
        bot_client = TelegramClient('whisper_bot_session', int(API_ID), API_HASH)
        await bot_client.start(bot_token=BOT_TOKEN)
        print("✅ تم تشغيل بوت الهمسات بنجاح")
        return True
    except Exception as e:
        print(f"❌ خطأ في إعداد بوت الهمسات: {e}")
        return False

async def setup_handlers():
    """إعداد معالجات البوت"""
    
    @bot_client.on(events.NewMessage(pattern='/start'))
    async def start_handler(event):
        """معالج أمر البدء"""
        user_id = event.sender_id
        load_pending_whispers()
        
        if str(user_id) in pending_whispers:
            pending = pending_whispers[str(user_id)]
            target_name = pending.get('target_name', 'المستخدم')
            
            user_states[user_id] = {
                'state': 'waiting_whisper',
                'pending': pending
            }
            
            await event.respond(
                f"🔐 **بوت الهمسات السرية**\n\n"
                f"📩 أرسل الآن نص الهمسة لـ **{target_name}**\n\n"
                f"⏳ في انتظار الهمسة..."
            )
        else:
            await event.respond(
                "🔐 **مرحباً بك في بوت الهمسات السرية**\n\n"
                "📋 **الاستخدام:**\n"
                "• أرسل كود الهمسة لعرض محتواها\n"
                "• مثال: `Hamsa1`\n\n"
                "🔒 **الخصوصية:**\n"
                "• فقط المرسل والمستقبل يمكنهم رؤية الهمسة\n\n"
                "🛠️ **الدعم:** @TepthonHelp"
            )
    
    @bot_client.on(events.NewMessage())
    async def message_handler(event):
        """معالج الرسائل"""
        if event.text and event.text.startswith('/'):
            return
        
        user_id = event.sender_id
        text = event.text.strip() if event.text else ""
        
        if not text:
            return
        
        if user_id in user_states and user_states[user_id].get('state') == 'waiting_whisper':
            pending = user_states[user_id]['pending']
            target_name = pending.get('target_name', 'المستخدم')
            
            # منع التكرار إذا كان النص هو نفس الكود (حماية من اللوب)
            if text.startswith('Tepthon') or text.startswith('Hamsa'):
                # تجاهل إذا كان يحاول قراءة همسة وهو في حالة انتظار
                pass
            else:
                user_states[user_id] = {
                    'state': 'confirming',
                    'pending': pending,
                    'whisper_content': text
                }
                
                buttons = [
                    [
                        Button.inline("✅ نعم", data=f"confirm_yes_{user_id}".encode()),
                        Button.inline("❌ لا", data=f"confirm_no_{user_id}".encode())
                    ]
                ]
                
                await event.respond(
                    f"📩 **هل تريد إرسال هذه الهمسة؟**\n\n"
                    f"👤 المستلم: **{target_name}**\n"
                    f"📝 النص: {text[:100]}{'...' if len(text) > 100 else ''}\n\n"
                    f"اختر:",
                    buttons=buttons
                )
                return
        
        # التحقق من الأكواد (TepthonX أو HamsaX)
        if text.startswith('Tepthon') or text.startswith('Hamsa') or (len(text) <= 12 and any(char.isdigit() for char in text)):
            load_whispers_data()
            whisper_data, access_type = get_whisper(text, user_id)
            
            if whisper_data is None:
                await event.respond(f"❌ {access_type}")
                return
            
            if access_type == "receiver":
                await event.respond(
                    f"📩 **همستك السرية:**\n\n"
                    f"{whisper_data['content']}\n\n"
                    f"⏰ {datetime.fromtimestamp(whisper_data['created_at']).strftime('%Y-%m-%d %H:%M')}"
                )
            elif access_type == "sender":
                status = "✅ تم قراءتها" if whisper_data['is_read'] else "⏳ لم تُقرأ"
                await event.respond(
                    f"📊 **معلومات همستك:**\n\n"
                    f"📝 النص: {whisper_data['content'][:50]}...\n"
                    f"👀 المشاهدات: {whisper_data['views']}\n"
                    f"📌 الحالة: {status}"
                )
            elif access_type == "developer":
                await event.respond(
                    f"🔧 **[مطور] معلومات الهمسة:**\n\n"
                    f"المرسل: {whisper_data['sender_id']}\n"
                    f"المستقبل: {whisper_data['target_id']}\n"
                    f"النص: {whisper_data['content']}"
                )
    
    @bot_client.on(events.CallbackQuery(pattern=br'confirm_yes_(\d+)'))
    async def confirm_yes_callback(event):
        """تأكيد إرسال الهمسة"""
        callback_user_id = int(event.pattern_match.group(1).decode())
        user_id = event.sender_id
        
        if user_id != callback_user_id:
            await event.answer("❌ هذا الزر ليس لك", alert=True)
            return
        
        if user_id not in user_states or user_states[user_id].get('state') != 'confirming':
            await event.answer("❌ انتهت الجلسة", alert=True)
            return
        
        state = user_states[user_id]
        pending = state['pending']
        whisper_content = state['whisper_content']
        
        whisper_code = create_whisper(
            sender_id=user_id,
            target_id=pending['target_id'],
            content=whisper_content,
            target_username=pending.get('target_username'),
            target_name=pending.get('target_name')
        )
        
        target_name = pending.get('target_name', 'المستخدم')
        
        load_pending_whispers()
        if str(user_id) in pending_whispers:
            del pending_whispers[str(user_id)]
            save_pending_whispers()
        
        del user_states[user_id]
        
        await event.edit(
            f"✅ **تم إنشاء الهمسة بنجاح!**\n\n"
            f"📋 **الكود:** `{whisper_code}`\n\n"
            f"📤 **أرسل هذه الرسالة لـ {target_name}:**\n\n"
            f"يا {target_name} تم أرسال لك همسه واستخدم هذا الكود بداخل البوت لرؤيتها 🔐\n\n"
            f"الكود: `{whisper_code}`"
        )
        
        await event.answer("✅ تم إنشاء الهمسة!")
    
    @bot_client.on(events.CallbackQuery(pattern=br'confirm_no_(\d+)'))
    async def confirm_no_callback(event):
        """إلغاء إرسال الهمسة"""
        callback_user_id = int(event.pattern_match.group(1).decode())
        user_id = event.sender_id
        
        if user_id != callback_user_id:
            await event.answer("❌ هذا الزر ليس لك", alert=True)
            return
        
        if user_id in user_states:
            del user_states[user_id]
        
        load_pending_whispers()
        if str(user_id) in pending_whispers:
            del pending_whispers[str(user_id)]
            save_pending_whispers()
        
        await event.edit("❌ **تم إلغاء إرسال الهمسة**")
        await event.answer("تم الإلغاء")

    @bot_client.on(events.InlineQuery)
    async def inline_query_handler(event):
        """معالج الإنلاين - دعم استخدام الهمسات عبر الإنلاين"""
        try:
            query = event.text.strip()
            builder = event.builder
            results = []
            
            if query.startswith('Tepthon') or query.startswith('Hamsa'):
                load_whispers_data()
                results.append(
                    builder.article(
                        title=f"🔐 عرض الهمسة: {query}",
                        description="اضغط لعرض الهمسة (فقط للمستلم)",
                        text=f"🔐 **همسة سرية**\n\nالكود: `{query}`\n\n👆 أرسل الكود لبوت @HamsaTepthonBot لرؤية الهمسة"
                    )
                )
            else:
                results.append(
                    builder.article(
                        title="🔐 بوت الهمسات السرية",
                        description="لإرسال همسة استخدم أمر .همسه بالرد على شخص",
                        text="🔐 **بوت الهمسات السرية**\n\n📋 **طريقة الاستخدام:**\n1️⃣ رد على رسالة شخص واكتب `.همسه`\n2️⃣ ادخل هذا البوت\n3️⃣ اكتب نص الهمسة\n4️⃣ سيتم إنشاء كود للهمسة\n\n🔒 **الخصوصية:** الهمسة تُشاف مرة واحدة فقط ثم تُحذف!"
                    )
                )
            
            await event.answer(results, cache_time=0)
        except Exception as e:
            print(f"❌ خطأ في الإنلاين: {e}")

async def run_whisper_bot():
    """تشغيل بوت الهمسات"""
    print("🔐 بدء تشغيل بوت الهمسات...")
    
    if MONGODB_HANDLER_AVAILABLE:
        init_mongodb()
    
    load_whispers_data()
    load_pending_whispers()
    
    if not await setup_bot():
        print("❌ فشل في إعداد بوت الهمسات")
        return
    
    await setup_handlers()
    
    print("✅ بوت الهمسات جاهز ويعمل...")
    
    try:
        await bot_client.run_until_disconnected()
    except KeyboardInterrupt:
        print("🔐 تم إيقاف بوت الهمسات")
    finally:
        if bot_client:
            await bot_client.disconnect()

async def main():
    """الدالة الرئيسية"""
    await run_whisper_bot()

if __name__ == "__main__":
    asyncio.run(main())
