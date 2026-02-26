#!/usr/bin/env python3
"""
ميزة الأوامر الوقتية - UserBot Factory
نظام شامل للأوامر الوقتية وزخرفة الأرقام مع دعم 15 دولة عربية
Author: Tepthon Source
"""

import os
import time
import asyncio
import pytz
import re
from datetime import datetime
from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active
from telethon import events
from telethon.tl.functions.account import UpdateProfileRequest
import logging
import random

logger = logging.getLogger(__name__)

class SimpleDB:
    """نظام قاعدة بيانات بسيط لحفظ إعدادات المستخدم + حفظ تلقائي"""
    def __init__(self, collection_name='simple_time_db'):
        self.data = {}
        self.collection_name = collection_name
        self.load()
    
    def load(self):
        """تحميل البيانات من MongoDB"""
        try:
            self.data = load_data(self.collection_name, {})
        except Exception as e:
            print(f"⚠️ خطأ في تحميل قاعدة بيانات الأوامر الوقتية: {e}")
            self.data = {}
    
    def save(self):
        """حفظ البيانات إلى MongoDB"""
        try:
            save_data(self.collection_name, self.data)
        except Exception as e:
            print(f"❌ خطأ في حفظ قاعدة بيانات الأوامر الوقتية: {e}")
    
    def set_key(self, key, value):
        """حفظ قيمة في القاعدة + حفظ تلقائي"""
        self.data[key] = value
        self.save()  # حفظ تلقائي
        return True
    
    def get_key(self, key):
        """استرجاع قيمة من القاعدة"""
        return self.data.get(key)
    
    def del_key(self, key):
        """حذف قيمة من القاعدة + حفظ تلقائي"""
        if key in self.data:
            del self.data[key]
            self.save()  # حفظ تلقائي
            return True
        return False

udB = SimpleDB()

active_tasks = {}
number_decorations = {}
country_timezones = {}
original_bios = {}
bio_mode = {}
last_bio_suffix = {}

TIMEZONE_MAP = {
    'مصر': 'Africa/Cairo', 'egypt': 'Africa/Cairo',
    'فلسطين': 'Asia/Jerusalem', 'palestine': 'Asia/Jerusalem',
    'الأردن': 'Asia/Amman', 'الاردن': 'Asia/Amman', 'عمان': 'Asia/Amman', 'jordan': 'Asia/Amman',
    'العراق': 'Asia/Baghdad', 'iraq': 'Asia/Baghdad',
    'السعودية': 'Asia/Riyadh', 'السعوديه': 'Asia/Riyadh', 'saudi': 'Asia/Riyadh',
    'سوريا': 'Asia/Damascus', 'syria': 'Asia/Damascus',
    'لبنان': 'Asia/Beirut', 'lebanon': 'Asia/Beirut',
    'قطر': 'Asia/Qatar', 'qatar': 'Asia/Qatar',
    'الإمارات': 'Asia/Dubai', 'الامارات': 'Asia/Dubai', 'uae': 'Asia/Dubai',
    'عُمان': 'Asia/Muscat', 'سلطنة عمان': 'Asia/Muscat', 'oman': 'Asia/Muscat',
    'اليمن': 'Asia/Aden', 'yemen': 'Asia/Aden',
    'المغرب': 'Africa/Casablanca', 'morocco': 'Africa/Casablanca',
    'الجزائر': 'Africa/Algiers', 'algeria': 'Africa/Algiers',
    'السودان': 'Africa/Khartoum', 'sudan': 'Africa/Khartoum',
    'تونس': 'Africa/Tunis', 'tunisia': 'Africa/Tunis'
}

COUNTRY_FLAGS = {
    'مصر': '🇪🇬', 'egypt': '🇪🇬', 'فلسطين': '🇵🇸', 'palestine': '🇵🇸',
    'الأردن': '🇯🇴', 'الاردن': '🇯🇴', 'عمان': '🇯🇴', 'jordan': '🇯🇴', 'العراق': '🇮🇶', 'iraq': '🇮🇶',
    'السعودية': '🇸🇦', 'السعوديه': '🇸🇦', 'saudi': '🇸🇦', 'سوريا': '🇸🇾', 'syria': '🇸🇾',
    'لبنان': '🇱🇧', 'lebanon': '🇱🇧', 'قطر': '🇶🇦', 'qatar': '🇶🇦',
    'الإمارات': '🇦🇪', 'الامارات': '🇦🇪', 'uae': '🇦🇪', 'عُمان': '🇴🇲', 'سلطنة عمان': '🇴🇲', 'oman': '🇴🇲',
    'اليمن': '🇾🇪', 'yemen': '🇾🇪', 'المغرب': '🇲🇦', 'morocco': '🇲🇦', 'الجزائر': '🇩🇿', 'algeria': '🇩🇿',
    'السودان': '🇸🇩', 'sudan': '🇸🇩', 'تونس': '🇹🇳', 'tunisia': '🇹🇳'
}

ALL_DECORATIONS = {
    'normal': {'0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'},
    'arabic': {'0': '٠', '1': '١', '2': '٢', '3': '٣', '4': '٤', '5': '٥', '6': '٦', '7': '٧', '8': '٨', '9': '٩'},
    'bold': {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'},
    'circled': {'0': '⓪', '1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'},
    'squared': {'0': '0️⃣', '1': '1️⃣', '2': '2️⃣', '3': '3️⃣', '4': '4️⃣', '5': '5️⃣', '6': '6️⃣', '7': '7️⃣', '8': '8️⃣', '9': '9️⃣'},
    'negative_circled': {'0': '⓿', '1': '❶', '2': '❷', '3': '❸', '4': '❹', '5': '❺', '6': '❻', '7': '❼', '8': '❽', '9': '❾'},
    'superscript': {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'},
    'subscript': {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉'},
    'fullwidth': {'0': '０', '1': '１', '2': '２', '3': '３', '4': '４', '5': '５', '6': '６', '7': '７', '8': '８', '9': '９'},
    'dotted': {'0': '⒪', '1': '⒈', '2': '⒉', '3': '⒊', '4': '⒋', '5': '⒌', '6': '⒍', '7': '⒎', '8': '⒏', '9': '⒐'},
    'double_struck': {'0': '𝟘', '1': '𝟙', '2': '𝟚', '3': '𝟛', '4': '𝟜', '5': '𝟝', '6': '𝟞', '7': '𝟟', '8': '𝟠', '9': '𝟡'},
    'monospace': {'0': '𝚘', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺', '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'},
    'sans_serif': {'0': '𝟢', '1': '𝟣', '2': '𝟤', '3': '𝟥', '4': '𝟦', '5': '𝟧', '6': '𝟨', '7': '𝟩', '8': '𝟪', '9': '𝟫'},
    'roman': {'0': 'O', '1': 'I', '2': 'II', '3': 'III', '4': 'IV', '5': 'V', '6': 'VI', '7': 'VII', '8': 'VIII', '9': 'IX'},
    'shadow': {'0': '🄌', '1': '➊', '2': '➋', '3': '➌', '4': '➍', '5': '➎', '6': '➏', '7': '➐', '8': '➑', '9': '➒'},
    'elegant': {'0': '𝟬', '1': '𝟭', '2': '𝟮', '3': '𝟯', '4': '𝟰', '5': '𝟱', '6': '𝟲', '7': '𝟳', '8': '𝟴', '9': '𝟵'},
    'retro': {'0': '𝙾', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺', '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'},
    'neon': {'0': '⓪', '1': '①̳', '2': '②̳', '3': '③̳', '4': '④̳', '5': '⑤̳', '6': '⑥̳', '7': '⑦̳', '8': '⑧̳', '9': '⑨̳'},
    'space': {'0': '⚫', '1': '🌍', '2': '🌏', '3': '⭐', '4': '🌙', '5': '🔥', '6': '⚡', '7': '✨', '8': '🎆', '9': '🌟'},
    'cyber': {'0': '０̆', '1': 'Ł̵', '2': 'ƻ̵', '3': 'Ɛ̵', '4': 'ᔤ̵', '5': 'Ƽ̵', '6': '９̵', '7': 'Ł̵', '8': 'Ȣ̵', '9': '６̵'},
    'bubble': {'0': 'ⓄⒹ', '1': 'ⓁⒶ', '2': 'ⓂⒷ', '3': 'ⓃⒸ', '4': 'ⓄⒹ', '5': 'ⓅⒺ', '6': 'ⓆⒻ', '7': 'ⓇⒼ', '8': 'ⓈⒽ', '9': 'ⓉⒾ'},
    'emoji': {'0': '🌀', '1': '❗', '2': '‼️', '3': '🥰', '4': '🔥', '5': '✨', '6': '🎉', '7': '🎆', '8': '☯️', '9': '💫'},
    'outlined': {'0': '🅞', '1': '🅛', '2': '🅜', '3': '🅝', '4': '🅞', '5': '🅟', '6': '🅠', '7': '🅡', '8': '🅢', '9': '🅣'},
    'small': {'0': 'ᵒ', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'},
    'underlined': {'0': '0̲', '1': '1̲', '2': '2̲', '3': '3̲', '4': '4̲', '5': '5̲', '6': '6̲', '7': '7̲', '8': '8̲', '9': '9̲'},
    'strikethrough': {'0': '0̶', '1': '1̶', '2': '2̶', '3': '3̶', '4': '4̶', '5': '5̶', '6': '6̶', '7': '7̶', '8': '8̶', '9': '9̶'},
    'inverted': {'0': '0̸', '1': '1̸', '2': '2̸', '3': '3̸', '4': '4̸', '5': '5̸', '6': '6̸', '7': '7̸', '8': '8̸', '9': '9̸'}
}

def normalize_decorated_digits(text, active_style='normal'):
    """تطبيع الأرقام المزخرفة إلى أرقام عادية باستخدام النمط النشط فقط"""
    normalized = text
    mapping = ALL_DECORATIONS.get(active_style, ALL_DECORATIONS['normal'])
    sorted_items = sorted(mapping.items(), key=lambda x: len(x[1]), reverse=True)
    for normal_digit, decorated_digit in sorted_items:
        normalized = normalized.replace(decorated_digit, normal_digit)
    return normalized

def apply_number_decoration(time_string, user_id):
    """تطبيق زخرفة الأرقام حسب الطلب"""
    decoration_style = number_decorations.get(user_id, 'normal')
    decoration_map = ALL_DECORATIONS.get(decoration_style, ALL_DECORATIONS['normal'])
    decorated_string = time_string
    for normal, decorated in decoration_map.items():
        decorated_string = decorated_string.replace(normal, decorated)
    return decorated_string

async def update_name_loop(client, user_id):
    """حلقة تحديث الاسم كل 30 ثانية مع دعم المناطق الزمنية المتعددة"""
    while udB.get_key(f"AUTONAME_{user_id}"):
        try:
            user_country = country_timezones.get(user_id, 'مصر')
            timezone_name = TIMEZONE_MAP.get(user_country, 'Africa/Cairo')
            tz = pytz.timezone(timezone_name)
            current_time = datetime.now(tz).strftime("%I:%M").lstrip('0')
            decorated_time = apply_number_decoration(current_time, user_id)
            await client(UpdateProfileRequest(last_name=decorated_time))
            await asyncio.sleep(30)
        except Exception as e:
            print(f"خطأ في تحديث الاسم: {e}")
            await asyncio.sleep(30)

async def update_bio_loop(client, user_id):
    """حلقة تحديث البايو كل 30 ثانية مع دعم المناطق الزمنية والبايو الأصلي"""
    while udB.get_key(f"AUTOBIO_{user_id}"):
        try:
            user_country = country_timezones.get(user_id, 'مصر')
            timezone_name = TIMEZONE_MAP.get(user_country, 'Africa/Cairo')
            tz = pytz.timezone(timezone_name)
            current_time = datetime.now(tz).strftime("%I:%M").lstrip('0')
            decorated_time = apply_number_decoration(current_time, user_id)
            
            if bio_mode.get(user_id) == 'random':
                bio_messages = [
                    "﴾ لا تحزن إن الله معنا ﴿",
                    "🌟 الحمد لله رب العالمين",
                    "✨ وما من صعب إلا يهون",
                    "🤲 ربي اجعل هذا البلد آمناً",
                    "💫 وعسى أن تكرهوا شيئاً وهو خير لكم",
                    "🕊️ ومن يتق الله يجعل له مخرجاً",
                    "🌙 ولا تيأسوا من روح الله"
                ]
                bio_text = random.choice(bio_messages)
                full_bio = f"{bio_text} | {decorated_time}"
            else:
                original_bio = original_bios.get(user_id, "")
                TIME_MARKER_START = "\u200B"
                TIME_MARKER_END = "\u200B"
                
                if original_bio:
                    full_bio = f"{original_bio}{TIME_MARKER_START} ⏰ {decorated_time}{TIME_MARKER_END}"
                else:
                    full_bio = f"{TIME_MARKER_START}⏰ {decorated_time}{TIME_MARKER_END}"
                
                last_bio_suffix[user_id] = f"{TIME_MARKER_START} ⏰ {decorated_time}{TIME_MARKER_END}"
            
            # تقليص البايو إذا تجاوز 70 حرف (حد Telegram)
            if len(full_bio) > 70:
                full_bio = full_bio[:67] + "..."
            
            await client(UpdateProfileRequest(about=full_bio))
            await asyncio.sleep(30)
        except Exception as e:
            print(f"خطأ في تحديث البايو: {e}")
            await asyncio.sleep(30)

def init_feature(client, user_id, owner_name):
    """تسجيل جميع الأوامر الوقتية وأوامر الزخرفة"""
    
    @client.on(events.NewMessage(pattern=r'^\.اسم وقتي( (.+))?$', outgoing=True))
    async def start_autoname(event):
        """تشغيل الاسم الوقتي مع دعم اختيار المنطقة الزمنية"""
        country_name = event.pattern_match.group(2)
        
        if udB.get_key(f"AUTONAME_{user_id}"):
            await event.edit("↢ الاسم الوقتي مفعل بالفعل ✅\nلايقاف اكتب : `.انهاء وقتي`")
            return
        
        if country_name:
            country_name = country_name.strip()
            if country_name not in TIMEZONE_MAP:
                await event.edit(f"❌ الدولة '{country_name}' غير مدعومة 💢\n\nلعرض القائمة : `.قائمة_المناطق`")
                return
            country_timezones[user_id] = country_name
            flag = COUNTRY_FLAGS.get(country_name, '🌍')
        else:
            country_timezones[user_id] = 'مصر'
            flag = '🇪🇬'
            country_name = 'مصر'
        
        old_task = active_tasks.get(f"name_{user_id}")
        if old_task:
            old_task.cancel()
        
        udB.set_key(f"AUTONAME_{user_id}", True)
        task = asyncio.create_task(update_name_loop(client, user_id))
        active_tasks[f"name_{user_id}"] = task
        
        decoration_style = number_decorations.get(user_id, 'normal')
        style_name = {
            'normal': 'عادية', 'arabic': 'أرقام عربية',
            'bold': 'أرقام مُثخنة', 'circled': 'أرقام دائرية'
        }.get(decoration_style, decoration_style)
        
        await event.edit(f"**↢ تم تفعيل الاسم الوقتي ✅**\n\n{flag} **المنطقة 🌐:** {country_name}\n**الزخرفة 🎨:** {style_name}\n**للإيقاف :** `.انهاء وقتي`")
    
    @client.on(events.NewMessage(pattern=r'^\.بايو وقتي( (.+))?$', outgoing=True))
    async def start_autobio(event):
        """تشغيل البايو الوقتي مع دعم اختيار المنطقة الزمنية"""
        country_name = event.pattern_match.group(2)
        
        if udB.get_key(f"AUTOBIO_{user_id}"):
            await event.edit("⚠️ البايو الوقتي مُفعل بالفعل!\n\nلإيقافه اكتب: `.انهاء وقتي`")
            return
        
        if country_name:
            country_name = country_name.strip()
            if country_name not in TIMEZONE_MAP:
                await event.edit(f"↢ الدولة '{country_name}' غير مدعومة 💢\n\nلعرض القائمة : `.قائمة_المناطق`")
                return
            country_timezones[user_id] = country_name
            flag = COUNTRY_FLAGS.get(country_name, '🌍')
        else:
            country_timezones[user_id] = 'مصر'
            flag = '🇪🇬'
            country_name = 'مصر'
        
        bio_mode[user_id] = 'original'
        
        me = await client.get_me()
        current_bio = me.about or ""
        
        TIME_MARKER_START = "\u200B"
        TIME_MARKER_END = "\u200B"
        
        if user_id in last_bio_suffix and current_bio.endswith(last_bio_suffix[user_id]):
            bio_clean = current_bio[:-len(last_bio_suffix[user_id])].strip()
        else:
            if TIME_MARKER_START in current_bio:
                marker_pos = current_bio.rfind(TIME_MARKER_START)
                bio_clean = current_bio[:marker_pos].strip()
            else:
                bio_clean = re.sub(r'\s*⏰.*$', '', current_bio).strip()
                
                if re.search(r'\s*\|[^|]*$', bio_clean):
                    legacy_patterns = [
                        r'\s*\|\s*[IVXO]+:[IVXO]+\s*$',
                        r'\s*\|\s*[\d٠-٩𝟎-𝟗①-⑨⓪-⑨❶-❾⁰-⁹₀-₉０-９⒈-⒐𝟘-𝟡𝟷-𝟿𝟢-𝟫]+:[\d٠-٩𝟎-𝟗①-⑨⓪-⑨❶-❾⁰-⁹₀-₉０-９⒈-⒐𝟘-𝟡𝟷-𝟿𝟢-𝟫]+\s*$',
                    ]
                    
                    for pattern in legacy_patterns:
                        if re.search(pattern, bio_clean):
                            bio_clean = re.sub(pattern, '', bio_clean).strip()
                            break
        
        original_bios[user_id] = bio_clean
        
        old_task = active_tasks.get(f"bio_{user_id}")
        if old_task:
            old_task.cancel()
        
        udB.set_key(f"AUTOBIO_{user_id}", True)
        task = asyncio.create_task(update_bio_loop(client, user_id))
        active_tasks[f"bio_{user_id}"] = task
        
        decoration_style = number_decorations.get(user_id, 'normal')
        style_name = {
            'normal': 'عادية', 'arabic': 'أرقام عربية',
            'bold': 'أرقام مُثخنة', 'circled': 'أرقام دائرية'
        }.get(decoration_style, decoration_style)
        
        mode_text = "البايو الأصلي + الوقت" if bio_mode.get(user_id) == 'original' else "رسائل عشوائية + الوقت"
        await event.edit(f"✅ **تم تفعيل البايو الوقتي!**\n\n{flag} **المنطقة:** {country_name}\n🎨 **الزخرفة:** {style_name}\n📝 **النمط:** {mode_text}\n⏰ **التحديث:** كل 30 ثانية\n⏹️ **لإيقافه:** `.انهاء وقتي`")
    
    @client.on(events.NewMessage(pattern=r'^\.انهاء وقتي$', outgoing=True))
    async def stop_all_time(event):
        """إيقاف جميع الأوامر الوقتية"""
        stopped_services = []
        
        if udB.get_key(f"AUTONAME_{user_id}"):
            udB.del_key(f"AUTONAME_{user_id}")
            task = active_tasks.get(f"name_{user_id}")
            if task:
                task.cancel()
                del active_tasks[f"name_{user_id}"]
            stopped_services.append("الاسم الوقتي")
        
        if udB.get_key(f"AUTOBIO_{user_id}"):
            udB.del_key(f"AUTOBIO_{user_id}")
            task = active_tasks.get(f"bio_{user_id}")
            if task:
                task.cancel()
                del active_tasks[f"bio_{user_id}"]
            stopped_services.append("البايو الوقتي")
        
        if stopped_services:
            services_list = " و ".join(stopped_services)
            await event.edit(f"**↢ تم إيقاف {services_list} بنجاح ✅**\n**- تم إعادة الملف الشخصي للوضع الطبيعي**")
        else:
            await event.edit("**- لا توجد خدمات وقتية نشطة 🧚.**")
        
        logger.info(f"Stopped time services for {owner_name}: {stopped_services}")
    
    @client.on(events.NewMessage(pattern=r'^\.قائمة_المناطق$', outgoing=True))
    async def timezone_list_command(event):
        """عرض قائمة المناطق الزمنية المتاحة"""
        text = """🌍 **قائمة المناطق الزمنية المتاحة**

**الدول العربية المدعومة:**

🇪🇬 **مصر** - Africa/Cairo (GMT+2)
🇵🇸 **فلسطين** - Asia/Jerusalem (GMT+2/+3)
🇯🇴 **الأردن / عمان** - Asia/Amman (GMT+3)
🇮🇶 **العراق** - Asia/Baghdad (GMT+3)
🇸🇦 **السعودية** - Asia/Riyadh (GMT+3)
🇸🇾 **سوريا** - Asia/Damascus (GMT+3)
🇱🇧 **لبنان** - Asia/Beirut (GMT+2/+3)
🇶🇦 **قطر** - Asia/Qatar (GMT+3)
🇦🇪 **الإمارات** - Asia/Dubai (GMT+4)
🇴🇲 **عُمان** - Asia/Muscat (GMT+4)
🇾🇪 **اليمن** - Asia/Aden (GMT+3)
🇲🇦 **المغرب** - Africa/Casablanca (GMT+0/+1)
🇩🇿 **الجزائر** - Africa/Algiers (GMT+1)
🇸🇩 **السودان** - Africa/Khartoum (GMT+2)
🇹🇳 **تونس** - Africa/Tunis (GMT+1)

**طريقة الاستخدام 📝:**
• `.اسم وقتي [اسم الدولة]`
• `.بايو وقتي [اسم الدولة]`

**أمثلة 💡:**
• `.اسم وقتي السعودية` 🇸🇦
• `.بايو وقتي فلسطين` 🇵🇸
• `.اسم وقتي` (مصر افتراضي) 🇪🇬"""
        
        await event.edit(text)

    decoration_commands = [
        ("وقتي1", "arabic", "أرقام عربية", "١٢:٣٠ م"),
        ("وقتي2", "bold", "أرقام مُثخنة", "𝟏𝟐:𝟑𝟎 م"),
        ("وقتي3", "circled", "أرقام دائرية", "①②:③⓪ م"),
        ("وقتي4", "squared", "أرقام مُربعة", "1⃣2⃣:3⃣0⃣ م"),
        ("وقتي5", "negative_circled", "دوائر ملونة", "❶❷:❸⓿ م"),
        ("وقتي6", "superscript", "أرقام فوقية", "¹²:³⁰ م"),
        ("وقتي7", "subscript", "أرقام تحتية", "₁₂:₃₀ م"),
        ("وقتي8", "fullwidth", "أرقام عريضة", "１２:３０ م"),
        ("وقتي9", "dotted", "أرقام منقطة", "⒈⒉:⒊⒪ م"),
        ("وقتي10", "roman", "أرقام رومانية", "XII:III O م"),
        ("وقتي11", "shadow", "أرقام مُظللة", "➊➋:➌🄌 م"),
        ("وقتي12", "elegant", "أرقام أنيقة", "𝟭𝟮:𝟯𝟬 م"),
        ("وقتي13", "double_struck", "أرقام مزدوجة", "𝟙𝟚:𝟛𝟘 م"),
        ("وقتي14", "monospace", "أرقام متساوية", "𝟷𝟸:𝟹𝚘 م"),
        ("وقتي15", "sans_serif", "أرقام نظيفة", "𝟣𝟤:𝟥𝟢 م"),
        ("وقتي16", "retro", "أرقام كلاسيكية", "𝟷𝟸:𝟹𝟿 م"),
        ("وقتي17", "neon", "أرقام نيون", "①̳②̳:③̳⓪̳ م"),
        ("وقتي18", "space", "أرقام فضائية", "🌍🌏:⭐⚫ م"),
        ("وقتي19", "cyber", "أرقام سايبر", "Ł̵ƻ̵:Ɛ̵０̆ م"),
        ("وقتي20", "bubble", "أرقام فقاعية", "ⓁⒶ:ⓂⒷ م"),
        ("وقتي21", "emoji", "أرقام رموز", "❗‼️:🥰🌀 م"),
        ("وقتي22", "outlined", "أرقام محاطة", "🅛🅜:🅝🅞 م"),
        ("وقتي23", "small", "أرقام صغيرة", "¹²:³ᵒ م"),
        ("وقتي24", "underlined", "أرقام مسطرة", "1̲2̲:3̲0̲ م"),
        ("وقتي25", "strikethrough", "أرقام مشطوبة", "1̶2̶:3̶0̶ م"),
        ("وقتي26", "inverted", "أرقام مقلوبة", "1̸2̸:3̸0̸ م"),
        ("وقتي27", "normal", "أرقام عادية", "12:30 م")
    ]
    
    for cmd, style, description, example in decoration_commands:
        pattern = f'^\\.{cmd}$'
        
        @client.on(events.NewMessage(pattern=pattern, outgoing=True))
        async def time_decoration_command(event, style=style, description=description, example=example):
            """زخرفة الأرقام"""
            number_decorations[user_id] = style
            
            if udB.get_key(f"AUTONAME_{user_id}"):
                try:
                    user_country = country_timezones.get(user_id, 'مصر')
                    timezone_name = TIMEZONE_MAP.get(user_country, 'Africa/Cairo')
                    tz = pytz.timezone(timezone_name)
                    current_time = datetime.now(tz).strftime("%I:%M").lstrip('0')
                    decorated_time = apply_number_decoration(current_time, user_id)
                    await event.client(UpdateProfileRequest(last_name=decorated_time))
                except:
                    pass
            
            await event.edit(f"**↢ تم تغيير زخرفة الأرقام**\n **النمط 🎨:** {description}\n**مثال 📝: ** {example}\n\n**ملاحظة 🤍:** إذا كان الاسم التلقائي مفعل ستظهر الزخرفة فوراً ")
    
    logger.info(f"Initialized enhanced time commands for {owner_name}")

def get_number_decorations():
    """إرجاع قاموس زخارف الأرقام"""
    return number_decorations

def get_active_tasks():
    """إرجاع قاموس المهام النشطة"""
    return active_tasks

def get_udb():
    """إرجاع كائن قاعدة البيانات"""
    return udB

async def auto_restart_time_commands(client, user_id):
    """إعادة تشغيل الأوامر الوقتية تلقائياً عند بدء السورس"""
    try:
        restarted_services = []
        
        # فحص الاسم الوقتي
        if udB.get_key(f"AUTONAME_{user_id}"):
            old_task = active_tasks.get(f"name_{user_id}")
            if old_task:
                old_task.cancel()
            
            task = asyncio.create_task(update_name_loop(client, user_id))
            active_tasks[f"name_{user_id}"] = task
            restarted_services.append("الاسم الوقتي ⏰")
        
        # فحص البايو الوقتي
        if udB.get_key(f"AUTOBIO_{user_id}"):
            old_task = active_tasks.get(f"bio_{user_id}")
            if old_task:
                old_task.cancel()
            
            task = asyncio.create_task(update_bio_loop(client, user_id))
            active_tasks[f"bio_{user_id}"] = task
            restarted_services.append("البايو الوقتي 📝")
        
        if restarted_services:
            services_text = " و ".join(restarted_services)
            print(f"🔄 تم إعادة تشغيل {services_text} تلقائياً لـ {user_id}")
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ خطأ في إعادة تشغيل الأوامر الوقتية تلقائياً: {e}")
        return False
