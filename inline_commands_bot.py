#!/usr/bin/env python3
"""
مدير بوتات الأوامر الإنلاين وبوت التواصل - TEPTHON
===================================================
نظام قوائم متداخلة - عند الضغط على قسم يظهر الأوامر الداخلية
مع دعم النسخ (Mono style) عند الضغط على أي أمر
+ بوت تواصل متكامل مع لوحة تحكم
"""

import os
import json
import asyncio
import re
from telethon import TelegramClient, events, Button
from datetime import datetime

API_ID = int(os.environ.get('API_ID', 0))
API_HASH = os.environ.get('API_HASH', '')

try:
    from sql_handler import load_data, save_data, is_postgres_active
    is_mongodb_active = is_postgres_active
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    is_mongodb_active = lambda: False
    is_postgres_active = lambda: False
    load_data = lambda x, y: y
    save_data = lambda x, y: False

bot_settings = {}
user_states = {}
owner_editing = {}

def load_bot_settings():
    """تحميل إعدادات البوتات"""
    global bot_settings
    try:
        if MONGODB_AVAILABLE and is_mongodb_active():
            data = load_data('inline_bot_settings', {})
            bot_settings = data.get('settings', {})
    except Exception as e:
        print(f"⚠️ خطأ في تحميل إعدادات البوت: {e}")

def save_bot_settings():
    """حفظ إعدادات البوتات"""
    try:
        if MONGODB_AVAILABLE:
            data = {
                'settings': bot_settings,
                'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            save_data('inline_bot_settings', data)
            return True
    except Exception as e:
        print(f"⚠️ خطأ في حفظ إعدادات البوت: {e}")
    return False

def get_user_settings(owner_id):
    """الحصول على إعدادات المستخدم"""
    default = {
        'welcome_message': None,
        'show_reasons': True
    }
    return bot_settings.get(str(owner_id), default)

def save_user_settings(owner_id, settings):
    """حفظ إعدادات المستخدم"""
    bot_settings[str(owner_id)] = settings
    save_bot_settings()

CONTACT_REASONS = {
    'urgent': {'text': 'اريد التواصل وياك ضروري 🙏', 'priority': 'عاجل'},
    'chat': {'text': 'اريد التحدث معك فقط ☕', 'priority': 'عادي'},
    'disturb': {'text': 'اريد ازعاجك فقط 😈', 'priority': 'منخفض'},
    'important': {'text': 'هناك أمر مهم جدا 📋', 'priority': 'مهم'}
}

# ========== بيانات الأقسام والأوامر الحقيقية من السورس ==========
CATEGORIES = {
    1: {
        "title": "أوامر المجموعة والإدارة",
        "emoji": "👥",
        "commands": [
            ".طرد", ".حظر", ".كتم", ".الغاء_كتم", ".حذف", ".تفليش",
            ".رفع_مشرف", ".تنزيل_مشرف", ".محادثة_صوتية",
            ".قفل البوتات", ".قفل الروابط", ".قفل المعرفات", ".قفل الميديا",
            ".قفل الفشار", ".قفل التوجيه", ".قفل الفارسية", ".قفل الانلاين",
            ".قفل الاضافة", ".قفل الدخول", ".قفل الكل", ".فتح الكل",
            ".الاعدادات", ".منع_التصفية", ".الاعضاء", ".البوتات", ".المشرفين", ".تنظيف"
        ]
    },
    2: {
        "title": "أوامر التسلية والترفيه",
        "emoji": "🎮",
        "commands": [
            ".نرد", ".عملة", ".رقم_عشوائي", ".اختيار",
            ".تايبنج", ".قلب", ".نجوم", ".برق",
            ".هلو", ".صباح_الخير", ".تصبح_على_خير",
            ".تخ", ".مح", ".تف"
        ]
    },
    3: {
        "title": "الأوامر الأساسية والإعدادات",
        "emoji": "⚙️",
        "commands": [
            ".ping", ".فحص", ".ايدي", ".كشف", ".الانشاء", ".وقت",
            ".رد_ذكي", ".الدردشة_الذكية",
            ".النظام", ".ريستارت", ".ايقاف", ".تحديث",
            ".الاوامر", ".بحث_امر"
        ]
    },
    4: {
        "title": "أوامر متقدمة",
        "emoji": "🔧",
        "commands": [
            ".بحث", ".خريطة", ".طقس",
            ".رفع", ".نسخ_احتياطي", ".تشفير", ".احصائياتي",
            ".تنسيق_النص", ".زخرفة_الارقام", ".تقليد"
        ]
    },
    5: {
        "title": "الأوامر الوقتية",
        "emoji": "⏰",
        "commands": [
            ".اسم وقتي", ".بايو وقتي", ".انهاء وقتي", ".قائمة_المناطق",
            ".وقتي1", ".وقتي2", ".وقتي3", ".وقتي4", ".وقتي5",
            ".وقتي6", ".وقتي7", ".وقتي8", ".وقتي9", ".وقتي10",
            ".وقتي11", ".وقتي12", ".وقتي13", ".وقتي14", ".وقتي15",
            ".وقتي16", ".وقتي17", ".وقتي18", ".وقتي19", ".وقتي20",
            ".وقتي21", ".وقتي22", ".وقتي23", ".وقتي24", ".وقتي25",
            ".وقتي26", ".وقتي27"
        ]
    },
    6: {
        "title": "أوامر إضافة الأعضاء",
        "emoji": "➕",
        "commands": [
            ".ضيف"
        ]
    },
    7: {
        "title": "الذكاء الاصطناعي",
        "emoji": "🤖",
        "commands": [
            ".س", ".تيبثون"
        ]
    },
    10: {
        "title": "انتحال الحسابات",
        "emoji": "🎭",
        "commands": [
            ".انتحال", ".ارجاع", ".تقليد", ".ايقاف التقليد"
        ]
    },
    11: {
        "title": "الهمسات السرية",
        "emoji": "🔒",
        "commands": [
            ".همسه"
        ]
    },
    12: {
        "title": "ربط الواتساب",
        "emoji": "📱",
        "commands": [
            ".واتس", ".حالة_واتس", ".ارسال", ".جهات_واتس",
            ".احصائيات_واتس", ".حفظ_جهة"
        ]
    },
    13: {
        "title": "أوقات الصلاة",
        "emoji": "🕌",
        "commands": [
            ".وقت_مصر", ".وقت_الاسكندرية", ".وقت_الجيزة", ".وقت_الاقصر",
            ".وقت_اسوان", ".وقت_طنطا", ".وقت_المنصورة", ".وقت_اسيوط",
            ".وقت_بورسعيد", ".وقت_السويس", ".وقت_دمياط", ".وقت_بنها",
            ".وقت_الفيوم", ".وقت_الزقازيق", ".وقت_قنا", ".وقت_سوهاج",
            ".وقت_بني_سويف", ".وقت_المنيا", ".وقت_كفر_الشيخ",
            ".اذان_اشترك", ".اذان_الحالة", ".اذان_الغاء", ".اذان_تجربة"
        ]
    },
    14: {
        "title": "النشر التلقائي",
        "emoji": "📢",
        "commands": [
            ".تك", ".وقف تك", ".كل المجموعات", ".وقف للكل",
            ".نشر تلقائي", ".وقف", ".تفكيك"
        ]
    },
    15: {
        "title": "أوامر المطور",
        "emoji": "👨‍💻",
        "commands": [
            ".قائمة_المنصبين", ".ايقاف_مستخدم", ".تشغيل_مستخدم", ".حذف_مستخدم",
            ".احصائيات_شاملة", ".تقرير_الاستخدام", ".مراقبة_الاخطاء",
            ".تحديث_اجباري", ".رسالة_جماعية", ".صيانة_تشغيل", ".صيانة_ايقاف",
            ".ترحيب"
        ]
    },
    16: {
        "title": "صنع ومغادرة المجموعات",
        "emoji": "🏠",
        "commands": [
            ".صنع كروبات", ".غادر", ".مغادرة المجموعات", ".مغادرة القنوات"
        ]
    },
    17: {
        "title": "البث والأذكار",
        "emoji": "📻",
        "commands": [
            ".اذاعه_خاص", ".اذاعه_كروبات", ".ايقاف_الاذاعة",
            ".اذكار", ".تسبيح", ".دعاء"
        ]
    },
    18: {
        "title": "تحويل النص والترجمة",
        "emoji": "🎤",
        "commands": [
            ".صوت النص", ".صوت فينوم", ".صوت", ".ترجمه"
        ]
    },
    19: {
        "title": "الميوزك والأوامر الإضافية",
        "emoji": "🎵",
        "commands": [
            ".تشغيل", ".صوتي", ".ايقاف_صوتي", ".حالة_صوتي",
            ".فحص الحساب"
        ]
    },
    21: {
        "title": "الافتارات والمحتوى",
        "emoji": "🖼️",
        "commands": [
            ".حالات", ".ستوري انمي", ".رقيه", ".غنيلي", ".شعر", ".ميمز",
            ".رمادي", ".رماديه", ".بيست", ".حب", ".ولد انمي", ".بنت انمي",
            ".بنات", ".رياكشن", ".ادت", ".ري اكشن",
            ".معلومه", ".تويت", ".خيرني"
        ]
    },
    22: {
        "title": "التهكير المزحي",
        "emoji": "💀",
        "commands": [
            ".تهكير", ".تهكير2", ".تهكير3", ".هكر", ".اختراق"
        ]
    },
    23: {
        "title": "التاك والمنشن",
        "emoji": "📣",
        "commands": [
            ".تاك", ".all", ".ايقاف التاك", ".منشن", ".تبليغ"
        ]
    },
    24: {
        "title": "حفظ الذاتية",
        "emoji": "💾",
        "commands": [
            ".ذاتيه", ".تفعيل الذاتيه", ".تعطيل الذاتيه", ".حالة الذاتيه"
        ]
    },
    25: {
        "title": "الرفع والنسب",
        "emoji": "⬆️",
        "commands": [
            ".رفع مطي", ".رفع كلب", ".رفع حيوان", ".رفع زاحف",
            ".رفع مرتي", ".رفع زوجي", ".رفع تاج", ".رفع بقلبي",
            ".رفع بزون", ".رفع قرد",
            ".نسبة الحب", ".نسبة الانوثة", ".نسبة الرجولة", ".نسبة الغباء", ".نسبة المثلية",
            ".كت", ".اوصف", ".هينه", ".شغله", ".نزوج", ".طلاق"
        ]
    },
    27: {
        "title": "صيد اليوزرات",
        "emoji": "🎯",
        "commands": [
            ".ثلاثيات", ".خماسيات", ".سداسيات", ".بوتات",
            ".صيد", ".ايقاف الصيد",
            ".تفعيل التخزين", ".تعطيل التخزين",
            ".تفعيل الحجز", ".تعطيل الحجز",
            ".الاحصائيات"
        ]
    },
    29: {
        "title": "حماية الخاص",
        "emoji": "🛡️",
        "commands": [
            ".تفعيل الحماية", ".ايقاف الحماية", ".قبول", ".رفض",
            ".بلوك", ".الغاء البلوك", ".الغاء البلوك للكل",
            ".ضبط الحماية", ".إعدادات الحماية", ".قائمة المسموحين",
            ".تشغيل الارشفة", ".ايقاف الارشفة", ".مسح الارشفة"
        ]
    },
    30: {
        "title": "تحميل الاستوري",
        "emoji": "📥",
        "commands": [
            ".ستوري"
        ]
    },
    31: {
        "title": "الخطوط التلقائية",
        "emoji": "✍️",
        "commands": [
            ".خط_غامق", ".خط_مائل", ".خط_كود", ".خط_مشطوب", ".خط_تحته_خط",
            ".ايقاف_التنسيق", ".حالة_الخط"
        ]
    },
    32: {
        "title": "البنك والتجميع",
        "emoji": "🏦",
        "commands": [
            ".انشاء حساب بنكي", ".مسح حساب بنكي", ".حسابي", ".فلوسي",
            ".راتب", ".بخشيش", ".زرف",
            ".استثمار", ".حظ", ".مضاربه",
            ".توب الفلوس", ".توب الحراميه"
        ]
    },
    33: {
        "title": "الحالات الوهمية",
        "emoji": "👻",
        "commands": [
            ".كتابة وهمية", ".تسجيل وهمي", ".فيديو وهمي",
            ".رفع صورة وهمي", ".رفع ملف وهمي", ".لعب وهمي", ".موقع وهمي"
        ]
    },
    34: {
        "title": "البريد المؤقت",
        "emoji": "📧",
        "commands": [
            ".بريد_جديد", ".ايميلي", ".الرسائل", ".قراءة", ".حذف_بريد"
        ]
    },
    35: {
        "title": "مراقبة الأشخاص",
        "emoji": "👁️",
        "commands": [
            ".راقب", ".المراقبين", ".الغاء_مراقبة"
        ]
    },
    36: {
        "title": "التسلية الإضافية",
        "emoji": "🎉",
        "commands": [
            ".شرطة", ".دائرة", ".تنصيب", ".بشرة", ".قرد",
            ".قياس", ".يد", ".العد_التنازلي", ".قتل",
            ".معاكسة", ".فاك", ".المطور", ".السورس",
            ".زوجني", ".طلاق", ".اضف_جهاتي", ".تحميل"
        ]
    },
    37: {
        "title": "أوامر التعيين",
        "emoji": "📝",
        "commands": [
            ".تعيين كليشة الفحص", ".تعيين كليشة الحمايه", ".تعيين كليشة الايدي",
            ".تعيين صورة ترحيب", ".تعيين فيديو ترحيب",
            ".مسح صورة الترحيب", ".مسح فيديو الترحيب"
        ]
    },
    38: {
        "title": "بوت التواصل",
        "emoji": "🤖",
        "commands": [
            ".بوت تواصل", ".تفعيل بوت", ".ايقاف بوت التواصل"
        ]
    }
}

TOTAL_CATEGORIES = len(CATEGORIES)
ITEMS_PER_PAGE = 8

def get_sorted_category_ids():
    """ترتيب معرفات الأقسام"""
    return sorted(CATEGORIES.keys())

def get_main_menu_text(page=1):
    """إنشاء نص القائمة الرئيسية"""
    text = "✦──  𝗧𝗲𝗽𝘁𝗵𝗼𝗻 𝗔𝗿𝗮𝗯 🖤  ──✦\n\n"
    text += "اختر القسم لعرض أوامره:\n\n"
    
    sorted_ids = get_sorted_category_ids()
    start_idx = (page - 1) * ITEMS_PER_PAGE
    end_idx = min(start_idx + ITEMS_PER_PAGE, len(sorted_ids))
    
    numbers = ["➊", "➋", "➌", "➍", "➎", "➏", "➐", "➑"]
    
    for i, cat_id in enumerate(sorted_ids[start_idx:end_idx]):
        cat = CATEGORIES[cat_id]
        text += f"{numbers[i]} {cat['emoji']} م{cat_id} - {cat['title']}\n"
    
    total_pages = (len(sorted_ids) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    text += f"\n📄 الصفحة {page} من {total_pages}"
    
    return text

def get_main_menu_buttons(page=1):
    """إنشاء أزرار القائمة الرئيسية"""
    buttons = []
    
    sorted_ids = get_sorted_category_ids()
    start_idx = (page - 1) * ITEMS_PER_PAGE
    end_idx = min(start_idx + ITEMS_PER_PAGE, len(sorted_ids))
    
    row = []
    for cat_id in sorted_ids[start_idx:end_idx]:
        cat = CATEGORIES[cat_id]
        row.append(Button.inline(f"{cat['emoji']} م{cat_id}", f"cat_{cat_id}".encode()))
        if len(row) == 4:
            buttons.append(row)
            row = []
    
    if row:
        buttons.append(row)
    
    nav_row = []
    total_pages = (len(sorted_ids) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    
    if page > 1:
        nav_row.append(Button.inline("◀️ السابق", f"main_{page-1}".encode()))
    
    if page < total_pages:
        nav_row.append(Button.inline("التالي ▶️", f"main_{page+1}".encode()))
    
    if nav_row:
        buttons.append(nav_row)
    
    return buttons

def get_category_text(cat_id):
    """إنشاء نص قسم معين"""
    if cat_id not in CATEGORIES:
        return "❌ القسم غير موجود"
    
    cat = CATEGORIES[cat_id]
    text = f"✦──  {cat['emoji']} م{cat_id} - {cat['title']}  ──✦\n\n"
    text += "قائمة الأوامر:\n\n"
    
    for cmd in cat['commands']:
        text += f"◅ `{cmd}`\n"
    
    return text

def get_category_buttons(cat_id):
    """إنشاء زر الرجوع فقط - الأوامر تظهر كنص"""
    return [[Button.inline("↩️ رجوع للقائمة", b"main_1")]]


class InlineBotManager:
    """مدير بوتات الإنلاين للمستخدمين"""
    
    def __init__(self):
        self.active_bots = {}
    
    async def start_user_bot(self, user_id, bot_token, owner_name=None):
        """تشغيل بوت إنلاين وتواصل لمستخدم معين"""
        if user_id in self.active_bots:
            bot = self.active_bots[user_id]
            try:
                if bot.is_connected():
                    return bot
            except:
                pass
            await self.stop_user_bot(user_id)
        
        if not bot_token or not API_ID or not API_HASH:
            return None
        
        try:
            session_name = f'inline_bot_{user_id}'
            bot = TelegramClient(session_name, API_ID, API_HASH)
            await bot.start(bot_token=bot_token)
            
            self._setup_handlers(bot, owner_id=user_id, owner_name=owner_name or "المالك")
            
            self.active_bots[user_id] = bot
            
            print(f"✅ تم تشغيل بوت الإنلاين والتواصل للمستخدم {user_id}")
            return bot
            
        except Exception as e:
            print(f"❌ فشل تشغيل بوت الإنلاين للمستخدم {user_id}: {e}")
            return None
    
    def _setup_handlers(self, bot, owner_id=None, owner_name=None):
        """إعداد معالجات البوت"""
        
        load_bot_settings()
        
        def get_welcome_message():
            """رسالة الترحيب"""
            if not owner_id:
                return "مرحباً بك!"
            settings = get_user_settings(owner_id)
            custom_msg = settings.get('welcome_message')
            if custom_msg:
                return custom_msg.replace('{name}', owner_name or 'المالك')
            return f"""اهلا بك 🖤
انا بوت التواصل الخاص بـ {owner_name or 'المالك'}
الان يمكنك التواصل مع مالكي بكل سهوله

⇣ حدد سبب التواصل ⇣"""

        def get_welcome_buttons():
            """أزرار الترحيب"""
            if not owner_id:
                return []
            settings = get_user_settings(owner_id)
            if not settings.get('show_reasons', True):
                return [[Button.inline("📝 إرسال رسالة", b"direct_msg")]]
            
            return [
                [Button.inline(CONTACT_REASONS['urgent']['text'], b"reason_urgent")],
                [Button.inline(CONTACT_REASONS['chat']['text'], b"reason_chat")],
                [Button.inline(CONTACT_REASONS['disturb']['text'], b"reason_disturb")],
                [Button.inline(CONTACT_REASONS['important']['text'], b"reason_important")]
            ]

        def get_owner_menu():
            """قائمة إعدادات المالك"""
            return [
                [Button.inline("✏️ تغيير رسالة الترحيب", b"edit_welcome")],
                [Button.inline("🔘 تغيير الأزرار", b"edit_buttons")],
                [Button.inline("👁 معاينة البوت", b"preview_bot")],
                [Button.inline("📊 إحصائيات", b"bot_stats")]
            ]

        @bot.on(events.NewMessage(pattern='/start'))
        async def start_handler(event):
            """معالج أمر البدء"""
            sender_id = event.sender_id
            
            if owner_id and sender_id == owner_id:
                await event.respond(
                    f"👋 مرحباً {owner_name or 'المالك'}\n\n"
                    f"🤖 هذا بوت التواصل والأوامر الخاص بك\n\n"
                    f"📥 ستصلك الرسائل هنا من المستخدمين\n"
                    f"📤 للرد: رد على رسالة المستخدم مباشرة\n\n"
                    f"⚙️ إعدادات البوت:",
                    buttons=get_owner_menu()
                )
                return
            
            user_states[sender_id] = {'state': 'choosing_reason', 'owner_id': owner_id}
            
            await event.respond(
                get_welcome_message(),
                buttons=get_welcome_buttons()
            )

        @bot.on(events.CallbackQuery(pattern=b'edit_welcome'))
        async def edit_welcome_cb(event):
            if event.sender_id != owner_id:
                await event.answer("⛔ للمالك فقط", alert=True)
                return
            owner_editing[owner_id] = 'welcome'
            await event.edit(
                f"✏️ تغيير رسالة الترحيب\n\n"
                f"📝 الرسالة الحالية:\n{get_welcome_message()}\n\n"
                f"💡 أرسل الرسالة الجديدة الآن\n"
                f"استخدم {{name}} لإضافة اسمك\n\n"
                f"📤 أرسل /cancel للإلغاء",
                buttons=[[Button.inline("↩️ رجوع", b"back_menu")]]
            )
            await event.answer()

        @bot.on(events.CallbackQuery(pattern=b'edit_buttons'))
        async def edit_buttons_cb(event):
            if event.sender_id != owner_id:
                await event.answer("⛔ للمالك فقط", alert=True)
                return
            settings = get_user_settings(owner_id)
            show_reasons = settings.get('show_reasons', True)
            await event.edit(
                f"🔘 إعدادات الأزرار\n\n"
                f"الوضع الحالي: {'أزرار الأسباب' if show_reasons else 'رسالة مباشرة'}\n\n"
                f"اختر الوضع:",
                buttons=[
                    [Button.inline("✅ أزرار الأسباب" if show_reasons else "⬜ أزرار الأسباب", b"reasons_on")],
                    [Button.inline("✅ رسالة مباشرة" if not show_reasons else "⬜ رسالة مباشرة", b"reasons_off")],
                    [Button.inline("↩️ رجوع", b"back_menu")]
                ]
            )
            await event.answer()

        @bot.on(events.CallbackQuery(pattern=b'reasons_on'))
        async def reasons_on_cb(event):
            if event.sender_id != owner_id:
                return
            settings = get_user_settings(owner_id)
            settings['show_reasons'] = True
            save_user_settings(owner_id, settings)
            await event.answer("✅ تم تفعيل أزرار الأسباب")
            await edit_buttons_cb(event)

        @bot.on(events.CallbackQuery(pattern=b'reasons_off'))
        async def reasons_off_cb(event):
            if event.sender_id != owner_id:
                return
            settings = get_user_settings(owner_id)
            settings['show_reasons'] = False
            save_user_settings(owner_id, settings)
            await event.answer("✅ تم تفعيل الرسالة المباشرة")
            await edit_buttons_cb(event)

        @bot.on(events.CallbackQuery(pattern=b'preview_bot'))
        async def preview_bot_cb(event):
            if event.sender_id != owner_id:
                await event.answer("⛔ للمالك فقط", alert=True)
                return
            await event.answer("👁 معاينة...")
            await bot.send_message(
                owner_id,
                f"👁 معاينة:\n\n{get_welcome_message()}",
                buttons=get_welcome_buttons()
            )

        @bot.on(events.CallbackQuery(pattern=b'bot_stats'))
        async def bot_stats_cb(event):
            if event.sender_id != owner_id:
                await event.answer("⛔ للمالك فقط", alert=True)
                return
            await event.edit(
                f"📊 إحصائيات البوت\n\n"
                f"👤 المالك: {owner_name}\n"
                f"🕐 الحالة: يعمل ✅",
                buttons=[[Button.inline("↩️ رجوع", b"back_menu")]]
            )
            await event.answer()

        @bot.on(events.CallbackQuery(pattern=b'back_menu'))
        async def back_menu_cb(event):
            if event.sender_id != owner_id:
                return
            owner_editing.pop(owner_id, None)
            await event.edit(
                f"👋 مرحباً {owner_name}\n\n"
                f"🤖 بوت التواصل والأوامر\n\n"
                f"📥 ستصلك الرسائل هنا\n"
                f"📤 للرد: رد على الرسالة\n\n"
                f"⚙️ الإعدادات:",
                buttons=get_owner_menu()
            )
            await event.answer()

        @bot.on(events.CallbackQuery(pattern=b'direct_msg'))
        async def direct_msg_cb(event):
            sender_id = event.sender_id
            if sender_id == owner_id:
                return
            user_states[sender_id] = {
                'state': 'waiting_message',
                'owner_id': owner_id,
                'reason': 'direct',
                'reason_text': 'رسالة مباشرة',
                'priority': 'عادي'
            }
            await event.edit(f"📝 أرسل رسالتك الآن وسيتم توجيهها لـ {owner_name}")
            await event.answer()

        @bot.on(events.CallbackQuery(pattern=br'reason_(\w+)'))
        async def reason_cb(event):
            sender_id = event.sender_id
            reason_key = event.pattern_match.group(1).decode()
            if reason_key not in CONTACT_REASONS:
                await event.answer("❌ خيار غير صالح", alert=True)
                return
            reason = CONTACT_REASONS[reason_key]
            user_states[sender_id] = {
                'state': 'waiting_message',
                'owner_id': owner_id,
                'reason': reason_key,
                'reason_text': reason['text'],
                'priority': reason['priority']
            }
            await event.edit(
                f"✅ تم اختيار: {reason['text']}\n\n"
                f"📝 أرسل رسالتك الآن"
            )
            await event.answer()

        @bot.on(events.NewMessage())
        async def message_handler(event):
            if event.text and event.text.startswith('/'):
                if event.text == '/cancel' and event.sender_id == owner_id:
                    owner_editing.pop(owner_id, None)
                    await event.respond("✅ تم الإلغاء", buttons=get_owner_menu())
                return
            
            sender_id = event.sender_id
            
            if sender_id == owner_id:
                if owner_id in owner_editing:
                    edit_type = owner_editing[owner_id]
                    if edit_type == 'welcome':
                        settings = get_user_settings(owner_id)
                        settings['welcome_message'] = event.text
                        save_user_settings(owner_id, settings)
                        owner_editing.pop(owner_id, None)
                        await event.respond(
                            f"✅ تم تحديث رسالة الترحيب!\n\n{get_welcome_message()}",
                            buttons=[[Button.inline("↩️ رجوع", b"back_menu")]]
                        )
                        return
                
                if event.is_reply:
                    try:
                        reply = await event.get_reply_message()
                        forward_info = reply.text if reply.text else ""
                        user_match = re.search(r'\[(\d+)\]', forward_info)
                        if user_match:
                            target_id = int(user_match.group(1))
                            await bot.send_message(
                                target_id,
                                f"📨 رد من {owner_name}:\n\n{event.text}"
                            )
                            await event.reply("✅ تم إرسال الرد")
                            return
                    except Exception as e:
                        await event.reply(f"❌ خطأ: {str(e)}")
                return
            
            state = user_states.get(sender_id, {})
            if state.get('state') != 'waiting_message':
                await event.respond(
                    "⚠️ اختر سبب التواصل أولاً",
                    buttons=get_welcome_buttons()
                )
                return
            
            try:
                user = await event.get_sender()
                username = f"@{user.username}" if user.username else "لا يوجد"
                name = user.first_name or "مستخدم"
                reason_text = state.get('reason_text', 'غير محدد')
                priority = state.get('priority', 'عادي')
                
                forward_text = f"""📬 رسالة جديدة

👤 من: {name} [{sender_id}]
🔗 اليوزر: {username}
📋 السبب: {reason_text}

━━━━━━━━━━━━━━━━

📝 الرسالة:
{event.text or "[وسائط]"}

━━━━━━━━━━━━━━━━
💡 للرد: رد على هذه الرسالة"""

                if owner_id:
                    await bot.send_message(owner_id, forward_text)
                    if event.media:
                        await bot.forward_messages(owner_id, event.id, event.chat_id)
                
                await event.respond(f"✅ تم إرسال رسالتك لـ {owner_name}\n\n📌 سيتم الرد قريباً")
                user_states[sender_id] = {'state': 'waiting_reply', 'owner_id': owner_id}
                
            except Exception as e:
                await event.respond(f"❌ خطأ: {str(e)}")
        
        @bot.on(events.InlineQuery)
        async def inline_handler(event):
            """معالج استعلامات الإنلاين"""
            try:
                query = event.text.strip()
                builder = event.builder
                results = []
                
                if query:
                    results.append(
                        builder.article(
                            title=f"📋 نسخ: {query}",
                            description="اضغط لإرسال الأمر",
                            text=query
                        )
                    )
                else:
                    main_buttons = get_main_menu_buttons(1)
                    main_text = get_main_menu_text(1)
                    
                    results.append(
                        builder.article(
                            title="✦── 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 𝗔𝗿𝗮𝗯 🖤 ──✦",
                            description="اضغط لعرض قائمة الأوامر",
                            text=main_text,
                            buttons=main_buttons
                        )
                    )
                
                await event.answer(results, cache_time=0)
                
            except Exception as e:
                print(f"❌ خطأ في معالج الإنلاين: {e}")
                try:
                    await event.answer([
                        event.builder.article(
                            title="✦── 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 𝗔𝗿𝗮𝗯 🖤 ──✦",
                            text="اضغط لعرض الأوامر",
                            description="قائمة الأوامر"
                        )
                    ], cache_time=0)
                except:
                    pass
        
        @bot.on(events.CallbackQuery)
        async def callback_handler(event):
            """معالج أزرار التفاعل للإنلاين"""
            try:
                data = event.data.decode('utf-8')
                
                if data.startswith("main_"):
                    page = int(data.replace("main_", ""))
                    text = get_main_menu_text(page)
                    buttons = get_main_menu_buttons(page)
                    await event.edit(text, buttons=buttons)
                
                elif data.startswith("cat_"):
                    cat_id = int(data.replace("cat_", ""))
                    text = get_category_text(cat_id)
                    buttons = get_category_buttons(cat_id)
                    await event.edit(text, buttons=buttons, parse_mode='md')
                
                await event.answer()
                
            except Exception as e:
                pass
    
    async def stop_user_bot(self, user_id):
        """إيقاف بوت مستخدم"""
        if user_id in self.active_bots:
            try:
                await self.active_bots[user_id].disconnect()
                del self.active_bots[user_id]
                print(f"✅ تم إيقاف بوت الإنلاين للمستخدم {user_id}")
            except:
                pass
    
    async def stop_all(self):
        """إيقاف جميع البوتات"""
        for user_id in list(self.active_bots.keys()):
            await self.stop_user_bot(user_id)


inline_bot_manager = InlineBotManager()

async def start_inline_bot_for_user(user_id, bot_token, owner_name=None):
    """تشغيل بوت إنلاين وتواصل لمستخدم (واجهة خارجية)"""
    return await inline_bot_manager.start_user_bot(user_id, bot_token, owner_name)

async def start_inline_bot():
    """للتوافق مع الكود القديم"""
    print("ℹ️ نظام الإنلاين الجديد يستخدم بوت خاص لكل مستخدم")
    return None

def get_user_inline_token(user_id):
    """جلب توكن البوت الإنلاين من ملف البيانات"""
    try:
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            user_data = data.get("active_users", {}).get(str(user_id), {})
            encrypted_token = user_data.get("inline_bot_token", "")
            
            if encrypted_token:
                return encrypted_token
    except Exception as e:
        print(f"❌ خطأ في جلب توكن الإنلاين: {e}")
    return ""
