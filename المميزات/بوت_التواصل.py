#!/usr/bin/env python3
"""
بوت التواصل - Contact Bot Feature
==================================
نظام تحويل البوت الخاص بالمنصب إلى بوت تواصل

الميزات:
- رسالة ترحيب مخصصة باسم المنصب
- أزرار إنلاين لتحديد سبب التواصل
- توجيه الرسائل للمالك
- إمكانية الرد على المستخدمين
- لوحة تحكم للمالك لتخصيص الرسائل والأزرار
"""

import asyncio
import os
import glob as glob_module
from datetime import datetime
from telethon import TelegramClient, events, Button
from telethon.tl.types import User

try:
    from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False

contact_bots = {}
user_conversations = {}
contact_reasons = {}
bot_settings = {}
active_contact_bots = {}
activation_locks = {}

DEFAULT_CONTACT_REASONS = {
    'urgent': {
        'text': 'اريد التواصل وياك ضروري 🙏',
        'emoji': '🙏',
        'priority': 'عاجل'
    },
    'chat': {
        'text': 'اريد التحدث معك فقط ☕',
        'emoji': '☕',
        'priority': 'عادي'
    },
    'disturb': {
        'text': 'اريد ازعاجك فقط 😈',
        'emoji': '😈',
        'priority': 'منخفض'
    },
    'important': {
        'text': 'هناك أمر مهم جدا واريد التحدث معك ⚠️',
        'emoji': '⚠️',
        'priority': 'مهم جداً'
    }
}

def load_contact_data():
    """تحميل بيانات بوتات التواصل"""
    global contact_bots, user_conversations, bot_settings
    try:
        if MONGODB_AVAILABLE and is_mongodb_active():
            data = load_data('contact_bots', {})
            contact_bots = data.get('bots', {})
            user_conversations = data.get('conversations', {})
            bot_settings = data.get('settings', {})
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات بوت التواصل: {e}")

def save_contact_data():
    """حفظ بيانات بوتات التواصل"""
    try:
        if MONGODB_AVAILABLE:
            data = {
                'bots': contact_bots,
                'conversations': user_conversations,
                'settings': bot_settings,
                'updated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            save_data('contact_bots', data)
            return True
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات بوت التواصل: {e}")
    return False

def get_user_settings(owner_id):
    """الحصول على إعدادات المستخدم"""
    default = {
        'welcome_message': None,
        'custom_reasons': None,
        'show_reasons': True
    }
    return bot_settings.get(str(owner_id), default)

def save_user_settings(owner_id, settings):
    """حفظ إعدادات المستخدم"""
    bot_settings[str(owner_id)] = settings
    save_contact_data()

def cleanup_old_bot_files(owner_id):
    """حذف ملفات البوت القديم"""
    try:
        session_patterns = [
            f"contact_bot_{owner_id}.session",
            f"contact_bot_{owner_id}.session-journal"
        ]
        for pattern in session_patterns:
            for file_path in glob_module.glob(pattern):
                try:
                    os.remove(file_path)
                    print(f"🗑️ تم حذف ملف الجلسة القديم: {file_path}")
                except Exception as e:
                    print(f"⚠️ فشل حذف الملف {file_path}: {e}")
    except Exception as e:
        print(f"❌ خطأ في تنظيف ملفات البوت القديم: {e}")

async def stop_existing_bot(owner_id):
    """إيقاف البوت الموجود إن وجد"""
    global active_contact_bots
    try:
        if str(owner_id) in active_contact_bots:
            existing_bot = active_contact_bots[str(owner_id)]
            if existing_bot and hasattr(existing_bot, 'stop'):
                await existing_bot.stop()
            del active_contact_bots[str(owner_id)]
            print(f"⏹️ تم إيقاف البوت القديم للمستخدم {owner_id}")
    except Exception as e:
        print(f"⚠️ خطأ في إيقاف البوت القديم: {e}")

class ContactBot:
    """كلاس بوت التواصل"""
    
    def __init__(self, bot_token, owner_id, owner_name, api_id, api_hash):
        self.bot_token = bot_token
        self.owner_id = owner_id
        self.owner_name = owner_name
        self.api_id = api_id
        self.api_hash = api_hash
        self.client = None
        self.is_running = False
        self.user_states = {}
        self.owner_editing = {}
        self.bot_id = None
        
    async def start(self):
        """تشغيل بوت التواصل"""
        try:
            session_name = f"contact_bot_{self.owner_id}"
            self.client = TelegramClient(session_name, self.api_id, self.api_hash)
            await self.client.start(bot_token=self.bot_token)
            
            bot_me = await self.client.get_me()
            self.bot_id = bot_me.id
            
            await self.setup_handlers()
            self.is_running = True
            print(f"✅ تم تشغيل بوت التواصل لـ {self.owner_name}")
            return True
        except Exception as e:
            print(f"❌ خطأ في تشغيل بوت التواصل: {e}")
            return False
    
    async def stop(self):
        """إيقاف بوت التواصل"""
        try:
            self.is_running = False
            if self.client:
                await self.client.disconnect()
            print(f"⏹️ تم إيقاف بوت التواصل لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ خطأ في إيقاف بوت التواصل: {e}")
    
    def get_contact_reasons(self):
        """الحصول على أسباب التواصل"""
        settings = get_user_settings(self.owner_id)
        custom = settings.get('custom_reasons')
        if custom:
            return custom
        return DEFAULT_CONTACT_REASONS
    
    def get_welcome_message(self):
        """رسالة الترحيب"""
        settings = get_user_settings(self.owner_id)
        custom_msg = settings.get('welcome_message')
        if custom_msg:
            return custom_msg.replace('{name}', self.owner_name)
        return f"""❈ اهلا أنا بوت التواصل الخاص بـ {self.owner_name}

❈ الان يمكنك التواصل مع مالكي بكل سهوله

⇣ يرجى تحديد سبب للتواصل ⇣"""

    def get_welcome_buttons(self):
        """أزرار الترحيب"""
        settings = get_user_settings(self.owner_id)
        if not settings.get('show_reasons', True):
            return [[Button.inline("📝 إرسال رسالة", b"direct_message")]]
        
        reasons = self.get_contact_reasons()
        return [
            [Button.inline(reasons['urgent']['text'], b"reason_urgent")],
            [Button.inline(reasons['chat']['text'], b"reason_chat")],
            [Button.inline(reasons['disturb']['text'], b"reason_disturb")],
            [Button.inline(reasons['important']['text'], b"reason_important")]
        ]
    
    def get_owner_menu(self):
        """قائمة إعدادات المالك"""
        total_users = len(self.user_states)
        return [
            [Button.inline("تغيير رسالــة الترحيب ✏️", b"edit_welcome")],
            [Button.inline("وضع الزر ☕", b"edit_buttons")],
            [Button.inline("معاينه البوت 👁️", b"preview_bot")],
            [Button.inline("الاحصائيات 💮", b"bot_stats")]
        ]
    
    def get_owner_main_text(self):
        """نص الترحيب للمالك"""
        total_users = len(self.user_states)
        return (
            f"❈ مرحبًــا يا 🎉[{self.owner_name}]\n\n"
            f"❈ هذا بوت التواصل والأوامر الخاص بك\n\n"
            f"ستَصلك الرسائل هنا من المستخدمين 💌\n"
            f"للرد: رد على رسالة المستخدم مباشرة\n"
            f"اعدادات البوت 👇:"
        )
    
    async def setup_handlers(self):
        """إعداد معالجات البوت"""
        
        @self.client.on(events.NewMessage(pattern='/start'))
        async def start_handler(event):
            """معالج أمر البدء"""
            if event.sender_id == self.bot_id:
                return
            
            user_id = event.sender_id
            
            if user_id == self.owner_id:
                await event.respond(
                    self.get_owner_main_text(),
                    buttons=self.get_owner_menu()
                )
                return
            
            self.user_states[user_id] = {'state': 'choosing_reason'}
            
            await event.respond(
                self.get_welcome_message(),
                buttons=self.get_welcome_buttons()
            )
        
        @self.client.on(events.CallbackQuery(pattern=b'edit_welcome'))
        async def edit_welcome_callback(event):
            """تغيير رسالة الترحيب"""
            if event.sender_id != self.owner_id:
                await event.answer("⛔ هذا الخيار للمالك فقط", alert=True)
                return
            
            self.owner_editing[self.owner_id] = 'welcome'
            current = get_user_settings(self.owner_id).get('welcome_message', '')
            
            await event.edit(
                f"✏️ تغيير رسالة الترحيب\n\n"
                f"📝 الرسالة الحالية:\n{self.get_welcome_message()}\n\n"
                f"💡 أرسل الرسالة الجديدة الآن\n"
                f"استخدم {{name}} لإضافة اسمك تلقائياً\n\n"
                f"📤 أرسل /cancel للإلغاء",
                buttons=[[Button.inline("↩️ رجوع", b"back_menu")]]
            )
            await event.answer()
        
        @self.client.on(events.CallbackQuery(pattern=b'edit_buttons'))
        async def edit_buttons_callback(event):
            """تغيير الأزرار"""
            if event.sender_id != self.owner_id:
                await event.answer("⛔ هذا الخيار للمالك فقط", alert=True)
                return
            
            settings = get_user_settings(self.owner_id)
            show_reasons = settings.get('show_reasons', True)
            current_mode = "أزرار الأسباب" if show_reasons else "رسالة مباشرة"
            
            await event.edit(
                f"❈ إعدادات الازرار 🖤\n"
                f"❈ اختر الوضع 👇\n\n"
                f"الوضع الحالي : [{current_mode}]",
                buttons=[
                    [Button.inline("✅ أزرار الأسباب" if show_reasons else "⬜ أزرار الأسباب", b"toggle_reasons_on")],
                    [Button.inline("✅ رسالة مباشرة" if not show_reasons else "⬜ رسالة مباشرة", b"toggle_reasons_off")],
                    [Button.inline("↩️ رجوع", b"back_menu")]
                ]
            )
            await event.answer()
        
        @self.client.on(events.CallbackQuery(pattern=b'toggle_reasons_on'))
        async def toggle_reasons_on(event):
            if event.sender_id != self.owner_id:
                return
            settings = get_user_settings(self.owner_id)
            settings['show_reasons'] = True
            save_user_settings(self.owner_id, settings)
            await event.answer("✅ تم تفعيل أزرار الأسباب")
            await edit_buttons_callback(event)
        
        @self.client.on(events.CallbackQuery(pattern=b'toggle_reasons_off'))
        async def toggle_reasons_off(event):
            if event.sender_id != self.owner_id:
                return
            settings = get_user_settings(self.owner_id)
            settings['show_reasons'] = False
            save_user_settings(self.owner_id, settings)
            await event.answer("✅ تم تفعيل الرسالة المباشرة")
            await edit_buttons_callback(event)
        
        @self.client.on(events.CallbackQuery(pattern=b'preview_bot'))
        async def preview_bot_callback(event):
            """معاينة البوت"""
            if event.sender_id != self.owner_id:
                await event.answer("⛔ هذا الخيار للمالك فقط", alert=True)
                return
            
            await event.answer("👁 معاينة...")
            await self.client.send_message(
                self.owner_id,
                f"👁 معاينة رسالة الترحيب:\n\n{self.get_welcome_message()}",
                buttons=self.get_welcome_buttons()
            )
        
        @self.client.on(events.CallbackQuery(pattern=b'bot_stats'))
        async def bot_stats_callback(event):
            """إحصائيات البوت"""
            if event.sender_id != self.owner_id:
                await event.answer("⛔ هذا الخيار للمالك فقط", alert=True)
                return
            
            total_users = len(self.user_states)
            
            await event.edit(
                f"إحصائيات البوت :\n\n"
                f"❈ الحالة : ممتاز لم يظهر اخطاء ✅\n"
                f"❈ الاحصائيات : [{total_users} شخص بداخل البوت]",
                buttons=[[Button.inline("↩️ رجوع", b"back_menu")]]
            )
            await event.answer()
        
        @self.client.on(events.CallbackQuery(pattern=b'back_menu'))
        async def back_menu_callback(event):
            """رجوع للقائمة الرئيسية"""
            if event.sender_id != self.owner_id:
                return
            
            self.owner_editing.pop(self.owner_id, None)
            
            await event.edit(
                self.get_owner_main_text(),
                buttons=self.get_owner_menu()
            )
            await event.answer()
        
        @self.client.on(events.CallbackQuery(pattern=b'direct_message'))
        async def direct_message_callback(event):
            """إرسال رسالة مباشرة بدون سبب"""
            user_id = event.sender_id
            if user_id == self.owner_id:
                return
            
            self.user_states[user_id] = {
                'state': 'waiting_message',
                'reason': 'direct',
                'reason_text': 'رسالة مباشرة',
                'priority': 'عادي'
            }
            
            await event.edit(
                f"📝 أرسل رسالتك الآن وسيتم توجيهها لـ {self.owner_name}"
            )
            await event.answer()
        
        @self.client.on(events.CallbackQuery(pattern=br'reason_(\w+)'))
        async def reason_callback(event):
            """معالج اختيار سبب التواصل"""
            user_id = event.sender_id
            reason_key = event.pattern_match.group(1).decode()
            
            reasons = self.get_contact_reasons()
            if reason_key not in reasons:
                await event.answer("❌ خيار غير صالح", alert=True)
                return
            
            reason = reasons[reason_key]
            
            self.user_states[user_id] = {
                'state': 'waiting_message',
                'reason': reason_key,
                'reason_text': reason['text'],
                'priority': reason['priority']
            }
            
            await event.edit(
                f"❈ تم اختيار : {reason['text']}\n"
                f"❈ الان أرسل رسالتك وسيتم توجيهها لـ {self.owner_name}"
            )
            await event.answer(f"تم اختيار: {reason['text']}")
        
        @self.client.on(events.NewMessage())
        async def message_handler(event):
            """معالج الرسائل"""
            if event.sender_id == self.bot_id:
                return
            
            try:
                sender = await event.get_sender()
                if sender and getattr(sender, 'bot', False) and event.sender_id != self.owner_id:
                    return
            except:
                pass
            
            if event.text and event.text.startswith('/'):
                if event.text == '/cancel':
                    if event.sender_id == self.owner_id:
                        self.owner_editing.pop(self.owner_id, None)
                        await event.respond("✅ تم الإلغاء", buttons=self.get_owner_menu())
                return
            
            user_id = event.sender_id
            
            if user_id == self.owner_id:
                if self.owner_id in self.owner_editing:
                    edit_type = self.owner_editing[self.owner_id]
                    
                    if edit_type == 'welcome':
                        settings = get_user_settings(self.owner_id)
                        settings['welcome_message'] = event.text
                        save_user_settings(self.owner_id, settings)
                        self.owner_editing.pop(self.owner_id, None)
                        
                        await event.respond(
                            f"✅ تم تحديث رسالة الترحيب!\n\n"
                            f"📝 الرسالة الجديدة:\n{self.get_welcome_message()}",
                            buttons=[[Button.inline("↩️ رجوع للقائمة", b"back_menu")]]
                        )
                        return
                
                if event.is_reply:
                    try:
                        reply = await event.get_reply_message()
                        forward_info = reply.text if reply.text else ""
                        
                        if "❈ رسالة جديدة" in forward_info or "[" in forward_info:
                            import re
                            user_match = re.search(r'\[(\d+)\]', forward_info)
                            if user_match:
                                target_user_id = int(user_match.group(1))
                                await self.client.send_message(
                                    target_user_id,
                                    f"📨 رد من {self.owner_name}:\n\n{event.text}"
                                )
                                await event.reply("✅ تم إرسال الرد")
                                return
                    except Exception as e:
                        await event.reply(f"❌ خطأ في الرد: {str(e)}")
                return
            
            state = self.user_states.get(user_id, {})
            
            if state.get('state') != 'waiting_message':
                await event.respond(
                    "⚠️ يرجى اختيار سبب التواصل أولاً",
                    buttons=self.get_welcome_buttons()
                )
                return
            
            try:
                user = await event.get_sender()
                username = user.username if user.username else "لا يوجد"
                name = user.first_name or "مستخدم"
                is_premium = "نعم" if getattr(user, 'premium', False) else "لا"
                
                reason_text = state.get('reason_text', 'غير محدد')
                priority = state.get('priority', 'عادي')
                
                forward_text = f"""❈ رسالة جديدة

من : {name}
المعرف : @{username}
فاره : {is_premium}
السبب : {reason_text}

❈ الرسالة : {event.text or "[وسائط/ملف]"}

❈ للرد قم بعمل ريببلي علي رساله المستخدم [{user_id}]"""

                await self.client.send_message(self.owner_id, forward_text)
                
                if event.media:
                    await self.client.forward_messages(self.owner_id, event.id, event.chat_id)
                
                await event.respond(
                    f"❈ تم إرسال رسالتك لـ {self.owner_name}\n\n"
                    f"سيتم الرد عليك قريبا"
                )
                
                self.user_states[user_id] = {'state': 'waiting_reply'}
                
            except Exception as e:
                await event.respond(f"❌ خطأ في إرسال الرسالة:\n{str(e)}")
    
    async def run_forever(self):
        """تشغيل البوت بشكل دائم"""
        try:
            await self.client.run_until_disconnected()
        except Exception as e:
            print(f"❌ خطأ في تشغيل بوت التواصل: {e}")

async def create_contact_bot(bot_token, owner_id, owner_name, api_id=None, api_hash=None):
    """إنشاء بوت تواصل جديد"""
    global active_contact_bots
    
    if not api_id:
        api_id = int(os.environ.get('API_ID', 0))
    if not api_hash:
        api_hash = os.environ.get('API_HASH', '')
    
    if not api_id or not api_hash:
        return None, "API_ID و API_HASH مطلوبين"
    
    await stop_existing_bot(owner_id)
    cleanup_old_bot_files(owner_id)
    
    bot = ContactBot(bot_token, owner_id, owner_name, api_id, api_hash)
    
    if await bot.start():
        contact_bots[str(owner_id)] = {
            'bot_token': bot_token,
            'owner_name': owner_name,
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        active_contact_bots[str(owner_id)] = bot
        save_contact_data()
        return bot, None
    
    return None, "فشل في تشغيل البوت"

def get_user_contact_bot(user_id):
    """الحصول على بوت التواصل الخاص بمستخدم"""
    return contact_bots.get(str(user_id))

def init_feature(user_bot_instance):
    """تهيئة ميزة بوت التواصل"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    owner_name = user_bot_instance.owner_name
    
    load_contact_data()
    
    @client.on(events.NewMessage(pattern=r'^\.بوت تواصل$', outgoing=True))
    async def setup_contact_bot_command(event):
        """أمر إعداد بوت التواصل"""
        await event.edit(
            "🤖 إعداد بوت التواصل\n\n"
            "📋 الخطوات:\n"
            "1️⃣ أنشئ بوت جديد من @BotFather\n"
            "2️⃣ انسخ التوكن\n"
            "3️⃣ أرسل: `.تفعيل بوت توكن_البوت`\n\n"
            "💡 مثال:\n"
            "`.تفعيل بوت 123456789:ABCdefGHIjklMNO`"
        )
    
    @client.on(events.NewMessage(pattern=r'^\.تفعيل بوت\s+(.+)$', outgoing=True))
    async def activate_contact_bot_command(event):
        """تفعيل بوت التواصل بالتوكن"""
        global activation_locks
        
        if str(user_id) in activation_locks:
            await event.edit("⏳ جاري التفعيل بالفعل، انتظر...")
            return
        
        activation_locks[str(user_id)] = True
        
        try:
            bot_token = event.pattern_match.group(1).strip()
            
            if ':' not in bot_token:
                await event.edit("❌ توكن البوت غير صالح!\n\nتأكد من نسخ التوكن كاملاً من @BotFather")
                return
            
            await event.edit("⏳ جاري إيقاف البوت القديم وتنظيف الملفات...")
            
            await stop_existing_bot(user_id)
            cleanup_old_bot_files(user_id)
            
            if str(user_id) in contact_bots:
                del contact_bots[str(user_id)]
                save_contact_data()
            
            await event.edit("⏳ جاري تفعيل بوت التواصل الجديد...")
            
            api_id = int(os.environ.get('API_ID', 0))
            api_hash = os.environ.get('API_HASH', '')
            
            bot, error = await create_contact_bot(bot_token, user_id, owner_name, api_id, api_hash)
            
            if error:
                await event.edit(f"❌ فشل في تفعيل البوت:\n{error}")
                return
            
            bot_info = await bot.client.get_me()
            bot_username = f"@{bot_info.username}" if bot_info.username else "غير معروف"
            
            asyncio.create_task(bot.run_forever())
            
            await event.edit(
                f"✅ تم تفعيل بوت التواصل!\n\n"
                f"🤖 البوت: {bot_username}\n"
                f"👤 المالك: {owner_name}\n\n"
                f"📢 شارك رابط البوت مع من تريد التواصل معهم!\n"
                f"⚙️ للتحكم في البوت: أرسل /start للبوت"
            )
            
        except Exception as e:
            await event.edit(f"❌ خطأ في تفعيل البوت:\n{str(e)}")
        finally:
            activation_locks.pop(str(user_id), None)
    
    @client.on(events.NewMessage(pattern=r'^\.ايقاف بوت التواصل$', outgoing=True))
    async def stop_contact_bot_command(event):
        """إيقاف بوت التواصل"""
        user_bot = get_user_contact_bot(user_id)
        
        if not user_bot:
            await event.edit("❌ لا يوجد بوت تواصل مفعل!")
            return
        
        try:
            await stop_existing_bot(user_id)
            cleanup_old_bot_files(user_id)
            
            if str(user_id) in contact_bots:
                del contact_bots[str(user_id)]
                save_contact_data()
            
            await event.edit("✅ تم إيقاف بوت التواصل!")
        except Exception as e:
            await event.edit(f"❌ خطأ في إيقاف البوت:\n{str(e)}")
    
    @client.on(events.NewMessage(pattern=r'^\.م38$', outgoing=True))
    async def contact_bot_help_command(event):
        """قائمة أوامر بوت التواصل"""
        await event.edit(
            """⌯ قائمة أوامر بوت التواصل 🖤

❈ أوامر بوت التواصل:

• .تفعيل بوت + التوكن 
• .ايقاف بوت التواصل

مميزات بوت التواصل : 🎀 
❈ رسالة ترحيب باسمك
❈ ازرار لتحديد سبب التواصل
❈ توجيه الرسائل إليك مباشرة
❈ إمكانية الرد على المستخدمين

⌯ تطوير : @Tepthon"""
        )
    
    print(f"✅ تم تهيئة ميزة بوت التواصل لـ {owner_name}")
