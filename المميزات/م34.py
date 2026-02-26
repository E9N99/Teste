#!/usr/bin/env python3
"""
ميزة البريد المؤقت - م34
نظام البريد الإلكتروني المؤقت باستخدام 1SecMail API
Author: Tepthon Source
"""

import asyncio
import aiohttp
import json
from telethon import events, Button
from المميزات.handler_registry import safe_register_handler

# API Base URL
API_BASE = "https://www.1secmail.com/api/v1/"

# تخزين الإيميلات النشطة (user_id -> email_data)
active_emails = {}

async def generate_random_email(max_retries=3):
    """إنشاء إيميل عشوائي جديد مع إعادة المحاولة"""
    timeout = aiohttp.ClientTimeout(total=30)  # 30 ثانية timeout
    error = "لم يتم استلام بريد من الخدمة"  # تعريف افتراضي للخطأ
    
    for attempt in range(max_retries):
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"{API_BASE}?action=genRandomMailbox&count=1") as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        if result:
                            return result[0], None  # نجح، أرجع الإيميل بدون خطأ
                        else:
                            error = "الخدمة أرجعت قائمة فارغة"
                    else:
                        error = f"HTTP {resp.status}"
                        
        except asyncio.TimeoutError:
            error = "انتهى وقت الاتصال (Timeout)"
            print(f"⏰ Timeout في المحاولة {attempt + 1}/{max_retries}")
            
        except aiohttp.ClientError as e:
            error = f"خطأ في الشبكة: {str(e)[:50]}"
            print(f"🌐 خطأ شبكة في المحاولة {attempt + 1}/{max_retries}: {e}")
            
        except Exception as e:
            error = f"خطأ غير متوقع: {str(e)[:50]}"
            print(f"❌ خطأ في إنشاء الإيميل (محاولة {attempt + 1}/{max_retries}): {e}")
        
        # إذا فشلت وليست آخر محاولة، انتظر ثانيتين
        if attempt < max_retries - 1:
            await asyncio.sleep(2)
    
    # فشلت كل المحاولات
    return None, error

async def get_available_domains():
    """الحصول على النطاقات المتاحة"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE}?action=getDomainList") as resp:
                if resp.status == 200:
                    return await resp.json()
    except Exception as e:
        print(f"❌ خطأ في جلب النطاقات: {e}")
        return []

async def get_messages(login, domain):
    """جلب الرسائل من الإيميل"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE}?action=getMessages&login={login}&domain={domain}") as resp:
                if resp.status == 200:
                    return await resp.json()
    except Exception as e:
        print(f"❌ خطأ في جلب الرسائل: {e}")
        return []

async def read_message(login, domain, msg_id):
    """قراءة رسالة محددة"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE}?action=readMessage&login={login}&domain={domain}&id={msg_id}") as resp:
                if resp.status == 200:
                    return await resp.json()
    except Exception as e:
        print(f"❌ خطأ في قراءة الرسالة: {e}")
        return None

def parse_email(email):
    """فصل اسم المستخدم والنطاق من الإيميل"""
    if '@' in email:
        login, domain = email.split('@')
        return login, domain
    return None, None

async def setup_handlers(client):
    """إعداد معالجات أوامر البريد المؤقت"""
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م34.py', pattern=r'^\.بريد_جديد$', outgoing=True)
    async def create_temp_email(event):
        """إنشاء بريد مؤقت جديد"""
        try:
            user_id = event.sender_id
            
            # التحقق من وجود إيميل سابق
            if user_id in active_emails:
                current_email = active_emails[user_id]
                await event.edit(f"⚠️ **لديك إيميل نشط بالفعل!**\n\n📧 **الإيميل:** `{current_email}`\n\n💡 استخدم `.حذف_بريد` أولاً لحذفه")
                return
            
            # إنشاء إيميل جديد
            status_msg = await event.edit("⏳ **جاري إنشاء بريد مؤقت...**\n⏰ قد يستغرق حتى 30 ثانية\n🌐 الاتصال بخدمة 1SecMail...")
            
            email, error = await generate_random_email()
            
            if email:
                active_emails[user_id] = email
                
                text = f"""✅ **تم إنشاء البريد المؤقت بنجاح!**

📧 **البريد الإلكتروني:**
`{email}`

⏰ **مدة الصلاحية:** 10-60 دقيقة
🔄 **تحديث تلقائي:** كل 30 ثانية

📝 **الأوامر المتاحة:**
• `.ايميلي` - عرض الإيميل الحالي
• `.الرسائل` - عرض الرسائل الواردة
• `.قراءة [رقم]` - قراءة رسالة
• `.حذف_بريد` - حذف الإيميل
• `.حفظ [الرابط]` - حفظ المحتوى المقيد

💡 **نصيحة:** انسخ الإيميل واستخدمه في أي موقع!"""
                
                await status_msg.edit(text)
                print(f"✅ تم إنشاء بريد مؤقت لـ {user_id}: {email}")
            else:
                error_msg = f"""❌ **فشل في إنشاء البريد بعد 3 محاولات**

⚠️ **السبب:** {error if error else 'غير معروف'}

💡 **الأسباب المحتملة:**
• الخدمة بطيئة حالياً
• مشكلة في الاتصال بالإنترنت  
• الخدمة معطلة مؤقتاً

🔄 **حاول مرة أخرى بعد دقيقة**"""
                await status_msg.edit(error_msg)
                
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
            print(f"❌ خطأ في إنشاء البريد: {e}")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م34.py', pattern=r'^\.ايميلي$', outgoing=True)
    async def show_my_email(event):
        """عرض الإيميل الحالي"""
        try:
            user_id = event.sender_id
            
            if user_id not in active_emails:
                await event.edit("❌ **لا يوجد لديك بريد مؤقت نشط!**\n\n💡 استخدم `.بريد_جديد` لإنشاء واحد")
                return
            
            email = active_emails[user_id]
            
            text = f"""📧 **بريدك المؤقت الحالي:**

`{email}`

📝 **الأوامر:**
• `.الرسائل` - عرض الرسائل
• `.حذف_بريد` - حذف الإيميل

💾 **انسخ الإيميل:** اضغط عليه لنسخه"""
            
            await event.edit(text)
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
            print(f"❌ خطأ في عرض الإيميل: {e}")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م34.py', pattern=r'^\.الرسائل$', outgoing=True)
    async def show_messages(event):
        """عرض الرسائل الواردة"""
        try:
            user_id = event.sender_id
            
            if user_id not in active_emails:
                await event.edit("❌ **لا يوجد لديك بريد مؤقت!**\n\n💡 استخدم `.بريد_جديد` أولاً")
                return
            
            email = active_emails[user_id]
            login, domain = parse_email(email)
            
            if not login or not domain:
                await event.edit("❌ **خطأ في تحليل البريد الإلكتروني**")
                return
            
            status_msg = await event.edit("⏳ **جاري التحقق من الرسائل...**")
            
            messages = await get_messages(login, domain)
            
            if not messages:
                await status_msg.edit(f"""📭 **صندوق الوارد فارغ**

📧 **البريد:** `{email}`

⏰ **لا توجد رسائل بعد**
🔄 استخدم `.الرسائل` للتحديث

💡 **نصيحة:** الرسائل تصل خلال ثوانٍ عادةً""")
                return
            
            text = f"""📬 **صندوق الوارد** ({len(messages)} رسالة)

📧 **البريد:** `{email}`

"""
            
            for idx, msg in enumerate(messages[:10], 1):
                sender = msg.get('from', 'غير معروف')
                subject = msg.get('subject', 'بدون عنوان')
                msg_id = msg.get('id')
                date = msg.get('date', '')
                
                text += f"""**{idx}.** 📨 من: `{sender}`
   📝 الموضوع: {subject}
   🆔 الرقم: `{msg_id}`
   📅 التاريخ: {date}

"""
            
            text += f"""📖 **لقراءة رسالة:** `.قراءة [رقم]`
🔄 **تحديث:** `.الرسائل`"""
            
            await status_msg.edit(text)
            print(f"✅ تم عرض {len(messages)} رسالة لـ {user_id}")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
            print(f"❌ خطأ في عرض الرسائل: {e}")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م34.py', pattern=r'^\.قراءة\s+(\d+)$', outgoing=True)
    async def read_message_cmd(event):
        """قراءة رسالة محددة"""
        try:
            user_id = event.sender_id
            msg_number = int(event.pattern_match.group(1))
            
            if user_id not in active_emails:
                await event.edit("❌ **لا يوجد لديك بريد مؤقت!**")
                return
            
            email = active_emails[user_id]
            login, domain = parse_email(email)
            
            if not login or not domain:
                await event.edit("❌ **خطأ في تحليل البريد**")
                return
            
            status_msg = await event.edit("⏳ **جاري تحميل الرسالة...**")
            
            # جلب قائمة الرسائل
            messages = await get_messages(login, domain)
            
            if not messages:
                await status_msg.edit("❌ **لا توجد رسائل!**")
                return
            
            if msg_number < 1 or msg_number > len(messages):
                await status_msg.edit(f"❌ **رقم الرسالة غير صحيح!**\n\nلديك {len(messages)} رسالة فقط")
                return
            
            # قراءة الرسالة المحددة
            msg_id = messages[msg_number - 1].get('id')
            msg_data = await read_message(login, domain, msg_id)
            
            if not msg_data:
                await status_msg.edit("❌ **فشل في تحميل الرسالة**")
                return
            
            sender = msg_data.get('from', 'غير معروف')
            subject = msg_data.get('subject', 'بدون عنوان')
            date = msg_data.get('date', '')
            body = msg_data.get('textBody') or msg_data.get('htmlBody', 'لا يوجد محتوى')
            
            # تحديد طول النص
            max_length = 3000
            if len(body) > max_length:
                body = body[:max_length] + "\n\n... [تم اقتصاص الرسالة]"
            
            text = f"""📨 **رسالة رقم {msg_number}**

**من:** `{sender}`
**الموضوع:** {subject}
**التاريخ:** {date}

━━━━━━━━━━━━━━━━━━━━

{body}

━━━━━━━━━━━━━━━━━━━━

🔙 **رجوع:** `.الرسائل`"""
            
            await status_msg.edit(text)
            print(f"✅ تم قراءة الرسالة {msg_number} لـ {user_id}")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
            print(f"❌ خطأ في قراءة الرسالة: {e}")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م34.py', pattern=r'^\.حذف_بريد$', outgoing=True)
    async def delete_email(event):
        """حذف البريد المؤقت الحالي"""
        try:
            user_id = event.sender_id
            
            if user_id not in active_emails:
                await event.edit("❌ **لا يوجد لديك بريد مؤقت للحذف!**")
                return
            
            email = active_emails[user_id]
            del active_emails[user_id]
            
            text = f"""✅ **تم حذف البريد المؤقت**

📧 **البريد المحذوف:** `{email}`

💡 **لإنشاء بريد جديد:** `.بريد_جديد`"""
            
            await event.edit(text)
            print(f"✅ تم حذف البريد المؤقت لـ {user_id}")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
            print(f"❌ خطأ في حذف البريد: {e}")
    
    print("✅ [م34] تم تحميل أوامر البريد المؤقت بنجاح")
