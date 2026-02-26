#!/usr/bin/env python3
"""
ميزة التجميع التلقائي والبنك - م32
نظام بنك افتراضي متكامل مع التجميع التلقائي من بوت وعد
Author: Tepthon Source
"""

import asyncio
import random
from datetime import datetime, timedelta
from telethon import events
from المميزات.handler_registry import safe_register_handler
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active

# اسم collection في MongoDB
BANK_DATA_COLLECTION = "bank_data"

# بيانات البنك
bank_accounts = {}
last_salary = {}
last_tip = {}
last_steal = {}

# تحميل البيانات من MongoDB
def load_bank_data():
    """تحميل بيانات البنك من MongoDB"""
    global bank_accounts, last_salary, last_tip, last_steal
    try:
        data = load_data(BANK_DATA_COLLECTION, {})
        bank_accounts = data.get('accounts', {})
        last_salary = data.get('last_salary', {})
        last_tip = data.get('last_tip', {})
        last_steal = data.get('last_steal', {})
        print("✅ [م32] تم تحميل بيانات البنك بنجاح")
    except Exception as e:
        print(f"❌ [م32] خطأ في تحميل بيانات البنك: {e}")

# حفظ البيانات في MongoDB
def save_bank_data():
    """حفظ بيانات البنك في MongoDB"""
    try:
        data = {
            'accounts': bank_accounts,
            'last_salary': last_salary,
            'last_tip': last_tip,
            'last_steal': last_steal
        }
        save_data(BANK_DATA_COLLECTION, data)
    except Exception as e:
        print(f"❌ [م32] خطأ في حفظ بيانات البنك: {e}")

# دالة لتوليد رقم حساب عشوائي
def generate_account_number():
    """توليد رقم حساب بنكي عشوائي"""
    return ''.join([str(random.randint(0, 9)) for _ in range(10)])

# فحص الوقت المنقضي
def check_time_passed(last_time_dict, user_id, hours):
    """فحص إذا مر الوقت المطلوب (بالساعات)"""
    user_id_str = str(user_id)
    if user_id_str not in last_time_dict:
        return True
    
    last_time = datetime.fromisoformat(last_time_dict[user_id_str])
    time_diff = datetime.now() - last_time
    return time_diff >= timedelta(hours=hours)

# تحديث وقت آخر استخدام
def update_last_time(last_time_dict, user_id):
    """تحديث وقت آخر استخدام للأمر"""
    last_time_dict[str(user_id)] = datetime.now().isoformat()

# حساب الوقت المتبقي
def get_remaining_time(last_time_dict, user_id, hours):
    """حساب الوقت المتبقي بالساعات والدقائق"""
    user_id_str = str(user_id)
    if user_id_str not in last_time_dict:
        return "جاهز الآن"
    
    last_time = datetime.fromisoformat(last_time_dict[user_id_str])
    time_diff = datetime.now() - last_time
    remaining = timedelta(hours=hours) - time_diff
    
    if remaining.total_seconds() <= 0:
        return "جاهز الآن"
    
    hours_left = int(remaining.total_seconds() // 3600)
    minutes_left = int((remaining.total_seconds() % 3600) // 60)
    
    if hours_left > 0:
        return f"{hours_left} ساعة و {minutes_left} دقيقة"
    else:
        return f"{minutes_left} دقيقة"

async def setup_handlers(client):
    """إعداد معالجات أوامر البنك والتجميع التلقائي"""
    
    # تحميل البيانات عند البدء
    load_bank_data()
    
    # ===== أوامر إدارة الحساب =====
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.انشاء حساب بنكي$', outgoing=True)
    async def create_account(event):
        """إنشاء حساب بنكي"""
        user_id = str(event.sender_id)
        
        if user_id in bank_accounts:
            await event.edit("❌ **لديك حساب بنكي بالفعل!**")
            return
        
        account_number = generate_account_number()
        bank_accounts[user_id] = {
            'account_number': account_number,
            'balance': 1000,
            'total_stolen': 0,
            'total_earned': 0
        }
        save_bank_data()
        
        await event.edit(f"""✅ **تم إنشاء حسابك البنكي بنجاح!**

💳 **رقم الحساب:** `{account_number}`
💰 **الرصيد الابتدائي:** 1,000 فلوس

**الأوامر المتاحة:**
• `.فلوسي` - عرض رصيدك
• `.حسابي` - عرض رقم حسابك
• `.راتب` - احصل على راتبك (كل 5 ساعات)
• `.بخشيش` - احصل على بقشيش (كل 5 ساعات)
• `.زرف` - اسرق من الآخرين (كل 5 ساعات)
• `.استثمار [المبلغ]` - استثمر أموالك
• `.حظ [المبلغ]` - لعبة حظ
• `.مضاربه [المبلغ]` - لعبة مضاربة""")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.مسح حساب بنكي$', outgoing=True)
    async def delete_account(event):
        """حذف الحساب البنكي"""
        user_id = str(event.sender_id)
        
        if user_id not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!**")
            return
        
        del bank_accounts[user_id]
        if user_id in last_salary:
            del last_salary[user_id]
        if user_id in last_tip:
            del last_tip[user_id]
        if user_id in last_steal:
            del last_steal[user_id]
        
        save_bank_data()
        await event.edit("✅ **تم حذف حسابك البنكي بنجاح!**")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.حسابي$', outgoing=True)
    async def my_account(event):
        """عرض رقم الحساب"""
        user_id = str(event.sender_id)
        
        if user_id not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        account = bank_accounts[user_id]
        await event.edit(f"💳 **رقم حسابك:** `{account['account_number']}`")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.فلوسي$', outgoing=True)
    async def my_balance(event):
        """عرض الرصيد"""
        user_id = str(event.sender_id)
        
        if user_id not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        account = bank_accounts[user_id]
        await event.edit(f"""💰 **رصيدك الحالي:** {account['balance']:,} فلوس

📊 **الإحصائيات:**
🏆 إجمالي الأرباح: {account['total_earned']:,}
🔥 إجمالي السرقات: {account['total_stolen']:,}""")
    
    # ===== أوامر التجميع التلقائي =====
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.راتب$', outgoing=True)
    async def salary(event):
        """الحصول على الراتب كل 5 ساعات"""
        user_id = event.sender_id
        user_id_str = str(user_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        if not check_time_passed(last_salary, user_id, 5):
            remaining = get_remaining_time(last_salary, user_id, 5)
            await event.edit(f"⏰ **يجب الانتظار {remaining} للحصول على الراتب!**")
            return
        
        amount = random.randint(100, 500)
        bank_accounts[user_id_str]['balance'] += amount
        bank_accounts[user_id_str]['total_earned'] += amount
        update_last_time(last_salary, user_id)
        save_bank_data()
        
        await event.edit(f"💵 **تم إضافة راتبك!**\n\n💰 المبلغ: {amount} فلوس\n📈 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.بخشيش$', outgoing=True)
    async def tip(event):
        """الحصول على بقشيش كل 5 ساعات"""
        user_id = event.sender_id
        user_id_str = str(user_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        if not check_time_passed(last_tip, user_id, 5):
            remaining = get_remaining_time(last_tip, user_id, 5)
            await event.edit(f"⏰ **يجب الانتظار {remaining} للحصول على بقشيش!**")
            return
        
        amount = random.randint(50, 200)
        bank_accounts[user_id_str]['balance'] += amount
        bank_accounts[user_id_str]['total_earned'] += amount
        update_last_time(last_tip, user_id)
        save_bank_data()
        
        await event.edit(f"🎁 **تم إضافة البقشيش!**\n\n💰 المبلغ: {amount} فلوس\n📈 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.زرف$', outgoing=True)
    async def steal(event):
        """سرقة أموال من مستخدم عشوائي كل 5 ساعات"""
        user_id = event.sender_id
        user_id_str = str(user_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        if not check_time_passed(last_steal, user_id, 5):
            remaining = get_remaining_time(last_steal, user_id, 5)
            await event.edit(f"⏰ **يجب الانتظار {remaining} للسرقة مرة أخرى!**")
            return
        
        # فرصة النجاح 60%
        if random.randint(1, 100) > 60:
            update_last_time(last_steal, user_id)
            save_bank_data()
            await event.edit("❌ **فشلت محاولة السرقة! حاول مرة أخرى.**")
            return
        
        amount = random.randint(30, 150)
        bank_accounts[user_id_str]['balance'] += amount
        bank_accounts[user_id_str]['total_stolen'] += amount
        update_last_time(last_steal, user_id)
        save_bank_data()
        
        await event.edit(f"🦹 **نجحت في السرقة!**\n\n💰 المبلغ المسروق: {amount} فلوس\n📈 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس")
    
    # ===== أوامر الألعاب =====
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.استثمار(?: (.+))?$', outgoing=True)
    async def invest(event):
        """استثمار الأموال مع عائد 0-9%"""
        user_id_str = str(event.sender_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        amount_text = event.pattern_match.group(1)
        if not amount_text or not amount_text.isdigit():
            await event.edit("❌ **استخدام خاطئ!\n\nالصيغة:** `.استثمار [المبلغ]`\n**مثال:** `.استثمار 500`")
            return
        
        amount = int(amount_text)
        if amount <= 0:
            await event.edit("❌ **المبلغ يجب أن يكون أكبر من صفر!**")
            return
        
        if bank_accounts[user_id_str]['balance'] < amount:
            await event.edit(f"❌ **رصيدك غير كافٍ!\n\n💰 رصيدك:** {bank_accounts[user_id_str]['balance']:,} فلوس")
            return
        
        profit_percentage = random.randint(0, 9)
        profit = int(amount * profit_percentage / 100)
        total = amount + profit
        
        # خصم المبلغ المستثمر أولاً
        bank_accounts[user_id_str]['balance'] -= amount
        # ثم إضافة الإجمالي (الأصل + الربح)
        bank_accounts[user_id_str]['balance'] += total
        # تحديث إجمالي الأرباح
        bank_accounts[user_id_str]['total_earned'] += profit
        save_bank_data()
        
        await event.edit(f"""📊 **نتيجة الاستثمار:**

💵 المبلغ المستثمر: {amount:,} فلوس
📈 نسبة الربح: {profit_percentage}%
💰 الربح: {profit:,} فلوس
🏆 الإجمالي: {total:,} فلوس

📊 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس""")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.حظ(?: (.+))?$', outgoing=True)
    async def luck_game(event):
        """لعبة حظ - مضاعفة أو خسارة المبلغ"""
        user_id_str = str(event.sender_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        amount_text = event.pattern_match.group(1)
        if not amount_text or not amount_text.isdigit():
            await event.edit("❌ **استخدام خاطئ!\n\nالصيغة:** `.حظ [المبلغ]`\n**مثال:** `.حظ 100`")
            return
        
        amount = int(amount_text)
        if amount <= 0:
            await event.edit("❌ **المبلغ يجب أن يكون أكبر من صفر!**")
            return
        
        if bank_accounts[user_id_str]['balance'] < amount:
            await event.edit(f"❌ **رصيدك غير كافٍ!\n\n💰 رصيدك:** {bank_accounts[user_id_str]['balance']:,} فلوس")
            return
        
        # فرصة الفوز 50%
        won = random.choice([True, False])
        
        if won:
            bank_accounts[user_id_str]['balance'] += amount
            save_bank_data()
            await event.edit(f"""🎉 **مبروك! فزت!**

💰 ربحت: {amount:,} فلوس
📈 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس""")
        else:
            bank_accounts[user_id_str]['balance'] -= amount
            save_bank_data()
            await event.edit(f"""😢 **للأسف، خسرت!**

💸 خسرت: {amount:,} فلوس
📉 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس""")
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.مضاربه(?: (.+))?$', outgoing=True)
    async def speculation(event):
        """لعبة المضاربة مع عائد -90% إلى +90%"""
        user_id_str = str(event.sender_id)
        
        if user_id_str not in bank_accounts:
            await event.edit("❌ **ليس لديك حساب بنكي!\n\nاستخدم:** `.انشاء حساب بنكي`")
            return
        
        amount_text = event.pattern_match.group(1)
        if not amount_text or not amount_text.isdigit():
            await event.edit("❌ **استخدام خاطئ!\n\nالصيغة:** `.مضاربه [المبلغ]`\n**مثال:** `.مضاربه 200`")
            return
        
        amount = int(amount_text)
        if amount <= 0:
            await event.edit("❌ **المبلغ يجب أن يكون أكبر من صفر!**")
            return
        
        if bank_accounts[user_id_str]['balance'] < amount:
            await event.edit(f"❌ **رصيدك غير كافٍ!\n\n💰 رصيدك:** {bank_accounts[user_id_str]['balance']:,} فلوس")
            return
        
        percentage = random.randint(-90, 90)
        result = int(amount * percentage / 100)
        
        bank_accounts[user_id_str]['balance'] += result
        save_bank_data()
        
        if result > 0:
            await event.edit(f"""📈 **نتيجة المضاربة: ربح!**

💵 المبلغ: {amount:,} فلوس
📊 النسبة: +{percentage}%
💰 الربح: +{result:,} فلوس

📊 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس""")
        else:
            await event.edit(f"""📉 **نتيجة المضاربة: خسارة!**

💵 المبلغ: {amount:,} فلوس
📊 النسبة: {percentage}%
💸 الخسارة: {result:,} فلوس

📊 رصيدك الجديد: {bank_accounts[user_id_str]['balance']:,} فلوس""")
    
    # ===== قوائم المتصدرين =====
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.توب الفلوس$', outgoing=True)
    async def top_rich(event):
        """عرض قائمة أغنى 10 مستخدمين"""
        if not bank_accounts:
            await event.edit("❌ **لا توجد حسابات بنكية بعد!**")
            return
        
        sorted_accounts = sorted(
            bank_accounts.items(),
            key=lambda x: x[1]['balance'],
            reverse=True
        )[:10]
        
        message = "🏆 **توب 10 الأغنى:**\n\n"
        medals = ['🥇', '🥈', '🥉'] + ['🏅'] * 7
        
        for i, (user_id, account) in enumerate(sorted_accounts, 1):
            message += f"{medals[i-1]} **#{i}** - `{user_id}`: {account['balance']:,} فلوس\n"
        
        await event.edit(message)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م32.py', pattern=r'^\.توب الحراميه$', outgoing=True)
    async def top_thieves(event):
        """عرض قائمة أكبر السارقين"""
        if not bank_accounts:
            await event.edit("❌ **لا توجد حسابات بنكية بعد!**")
            return
        
        sorted_thieves = sorted(
            bank_accounts.items(),
            key=lambda x: x[1]['total_stolen'],
            reverse=True
        )[:10]
        
        # تصفية الحسابات التي لديها سرقات
        sorted_thieves = [(uid, acc) for uid, acc in sorted_thieves if acc['total_stolen'] > 0]
        
        if not sorted_thieves:
            await event.edit("❌ **لا توجد سرقات بعد!**")
            return
        
        message = "🦹 **توب 10 الحرامية:**\n\n"
        medals = ['🥇', '🥈', '🥉'] + ['🏅'] * 7
        
        for i, (user_id, account) in enumerate(sorted_thieves, 1):
            message += f"{medals[i-1]} **#{i}** - `{user_id}`: {account['total_stolen']:,} فلوس مسروقة\n"
        
        await event.edit(message)
    
    print("✅ [م32] تم تحميل أوامر البنك والتجميع التلقائي بنجاح")
