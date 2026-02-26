#!/usr/bin/env python3
"""
ميزة الأوامر الإنلاين - نسخة محسنة
===================================
أمر .اوامري لعرض قائمة الأوامر عبر الإنلاين
محسن بـ:
- Warmup System لتسخين الاتصال
- تخزين inline_bot_username في الذاكرة
- timeout قصير + retry ذكي (محاولتين)

الاستخدام:
- .اوامري - عرض قائمة الأوامر عبر بوت المستخدم الشخصي
"""

import os
import json
import asyncio
import time
from telethon import events

_inline_bot_cache = {}
_warmup_tasks = {}
_last_warmup_time = {}
WARMUP_INTERVAL = 300
SHORT_TIMEOUT = 5.0
MAX_RETRIES = 2

def get_user_inline_bot(user_id):
    """جلب يوزر البوت الإنلاين الخاص بالمستخدم من ملف users_data.json"""
    if user_id in _inline_bot_cache:
        return _inline_bot_cache[user_id]
    
    try:
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            user_data = data.get("active_users", {}).get(str(user_id), {})
            bot_username = user_data.get("inline_bot_username", "")
            if bot_username:
                _inline_bot_cache[user_id] = bot_username
            return bot_username
    except Exception as e:
        print(f"❌ خطأ في جلب بوت الإنلاين: {e}")
    return ""

def cache_inline_bot(user_id, bot_username):
    """تخزين بوت الإنلاين في الذاكرة"""
    if bot_username:
        _inline_bot_cache[user_id] = bot_username

async def warmup_inline_connection(client, bot_username, user_id):
    """تسخين الاتصال بالبوت الإنلاين"""
    try:
        bot_username_clean = bot_username.replace('@', '')
        await asyncio.wait_for(
            client.inline_query(bot_username_clean, 'warmup'),
            timeout=3.0
        )
        _last_warmup_time[user_id] = time.time()
        print(f"🔥 [Warmup] تم تسخين الاتصال بـ @{bot_username_clean}")
        return True
    except asyncio.TimeoutError:
        print(f"⚠️ [Warmup] timeout لـ @{bot_username}")
        return False
    except Exception as e:
        if "BOT_INLINE_DISABLED" not in str(e):
            print(f"⚠️ [Warmup] خطأ: {e}")
        return False

async def periodic_warmup(client, bot_username, user_id):
    """تسخين دوري للاتصال كل 5 دقائق"""
    while True:
        try:
            await asyncio.sleep(WARMUP_INTERVAL)
            if user_id in _warmup_tasks:
                await warmup_inline_connection(client, bot_username, user_id)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"⚠️ [Warmup] خطأ في التسخين الدوري: {e}")

def start_warmup_task(client, bot_username, user_id):
    """بدء مهمة التسخين الدوري - يُستدعى من داخل async handler"""
    if user_id in _warmup_tasks:
        return
    
    async def init_warmup():
        await warmup_inline_connection(client, bot_username, user_id)
        loop = asyncio.get_event_loop()
        task = loop.create_task(periodic_warmup(client, bot_username, user_id))
        _warmup_tasks[user_id] = task
    
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(init_warmup())
    except RuntimeError:
        pass

async def execute_inline_query_with_retry(client, bot_username, chat_id, max_retries=MAX_RETRIES):
    """تنفيذ استعلام إنلاين مع إعادة محاولة ذكية"""
    bot_username_clean = bot_username.replace('@', '')
    last_error = None
    
    for attempt in range(1, max_retries + 1):
        try:
            # محاولة جلب النتائج مع كيان محدد لتجنب مشاكل Peer
            results = await asyncio.wait_for(
                client.inline_query(bot_username_clean, '', entity=chat_id),
                timeout=SHORT_TIMEOUT
            )
            
            if results:
                try:
                    # محاولة النقر مع التعامل مع MESSAGE_ID_INVALID
                    await results[0].click(chat_id)
                    return True, None
                except Exception as click_err:
                    click_msg = str(click_err)
                    if "MESSAGE_ID_INVALID" in click_msg or "query is too old" in click_msg.lower():
                        await asyncio.sleep(0.5)
                        try:
                            # إعادة المحاولة مرة أخرى في حالة الخطأ الشائع
                            results = await asyncio.wait_for(
                                client.inline_query(bot_username_clean, '', entity=chat_id),
                                timeout=SHORT_TIMEOUT
                            )
                            if results:
                                await results[0].click(chat_id)
                                return True, None
                        except:
                            pass
                    return False, click_msg
            else:
                return False, "no_results"
                
        except asyncio.TimeoutError:
            last_error = "timeout"
            if attempt < max_retries:
                await asyncio.sleep(0.8)  # زيادة وقت الانتظار قليلاً
                continue
        except Exception as e:
            error_msg = str(e)
            if "query is too old" in error_msg.lower() or "timeout" in error_msg.lower():
                last_error = "timeout"
                if attempt < max_retries:
                    await asyncio.sleep(0.5)
                    continue
            else:
                last_error = error_msg
                break
    
    return False, last_error

def init_feature(user_bot_instance):
    """تهيئة ميزة الأوامر الإنلاين"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    
    inline_bot_username = getattr(user_bot_instance, 'inline_bot_username', '') or get_user_inline_bot(user_id)
    
    if inline_bot_username:
        cache_inline_bot(user_id, inline_bot_username)
        start_warmup_task(client, inline_bot_username, user_id)
    
    @client.on(events.NewMessage(pattern=r'^\.اوامري$', outgoing=True))
    async def my_commands_inline_handler(event):
        try:
            from userbot_complete import safe_execute
            await safe_execute(event, my_commands_inline_handler_logic)
        except ImportError:
            # Fallback if safe_execute is not available
            await my_commands_inline_handler_logic(event)

    async def my_commands_inline_handler_logic(event):
        """معالج أمر .اوامري - محسن مع retry ذكي"""
        nonlocal inline_bot_username
        
        if not inline_bot_username:
            inline_bot_username = get_user_inline_bot(user_id)
            if inline_bot_username:
                cache_inline_bot(user_id, inline_bot_username)
                start_warmup_task(client, inline_bot_username, user_id)
        
        if not inline_bot_username:
            await event.edit("""❌ **بوت الإنلاين غير مُعد**

لتفعيل أمر `.اوامري` تحتاج:
1️⃣ أنشئ بوت من @BotFather
2️⃣ فعّل الإنلاين بـ /setinline
3️⃣ أعد التنصيب وأضف توكن البوت

💡 أو تواصل مع الدعم: @TepthonHelp""")
            return
        
        try:
            await event.delete()
            
            bot_username = inline_bot_username.replace('@', '')
            
            success, error = await execute_inline_query_with_retry(
                client, 
                bot_username, 
                event.chat_id,
                max_retries=MAX_RETRIES
            )
            
            if success:
                return
            
            if error == "timeout":
                await event.respond(f"""**خطأ في السورس**

💌 **استخدم امر .م أو .الاوامر**
سيتم حل هذا الخطأ قريبا @Tepthon

💡 البوت: @{bot_username}""")
                await warmup_inline_connection(client, inline_bot_username, user_id)
                
            elif error == "no_results":
                await event.respond(f"❌ لم يتم العثور على نتائج\n\nتأكد من تشغيل بوتك @{bot_username}")
                
            elif error == "query_old":
                await event.respond("⏱️ **انتهت صلاحية الاستعلام**\n\nحاول مرة أخرى")
                
            elif "BOT_INLINE_DISABLED" in str(error):
                await event.respond(f"""❌ **البوت لا يدعم الإنلاين**

اذهب لـ @BotFather وأرسل:
1️⃣ /setinline
2️⃣ اختر @{inline_bot_username}
3️⃣ اكتب أي placeholder""")
                
            elif "BOT_INVALID" in str(error) or "not found" in str(error).lower():
                await event.respond(f"❌ **البوت غير موجود:** @{inline_bot_username}\n\nتأكد من عدم حذف البوت")
                
            elif "can't be used in inline mode" in str(error).lower() or "GetInlineBotResultsRequest" in str(error):
                await event.respond("""❈ قم بتفعيل انلاين لاستخدام أمر .اوامري 
@BotFather""")
            else:
                await event.respond(f"❌ **خطأ:** `{str(error)[:100]}`")
                
        except Exception as e:
            error_msg = str(e)
            await event.respond(f"❌ **خطأ غير متوقع:** `{error_msg[:100]}`")
    
    print("✅ تم تحميل ميزة الأوامر الإنلاين المحسنة (.اوامري)")
    print(f"   🔥 Warmup: {'مفعل' if inline_bot_username else 'ينتظر تعيين البوت'}")

def get_commands_list():
    """إرجاع قائمة الأوامر المتاحة"""
    return ["اوامري"]

def cleanup_warmup(user_id):
    """تنظيف مهمة التسخين عند الإيقاف"""
    if user_id in _warmup_tasks:
        _warmup_tasks[user_id].cancel()
        del _warmup_tasks[user_id]
    if user_id in _inline_bot_cache:
        del _inline_bot_cache[user_id]
    if user_id in _last_warmup_time:
        del _last_warmup_time[user_id]
