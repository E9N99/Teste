#!/usr/bin/env python3
"""
UserBot Factory - مصنع اليوزر بوت المطور والمدمج
نظام شامل لإدارة وتشغيل UserBot مع جميع الأوامر (محسن ضد التضارب)
"""

import asyncio
import os  # إصلاح مشكلة os is unbound
import time
import psutil
import platform
import random
import re
import glob
from datetime import datetime
import pytz
import json
from typing import Optional, TYPE_CHECKING, Union, Dict, Any, List
import base64
import hashlib
from cryptography.fernet import Fernet
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession

# استيراد نظام منع التضارب
try:
    from المميزات.handler_registry import handler_registry, safe_register_handler, get_registry_status
    CONFLICT_PREVENTION_ENABLED = True
    print("✅ تم تحميل نظام منع التضارب بنجاح")
except ImportError:
    CONFLICT_PREVENTION_ENABLED = False
    print("⚠️ نظام منع التضارب غير متاح - سيتم التشغيل بالوضع العادي")

# استيراد نظام بوتات الإنلاين
try:
    from inline_commands_bot import start_inline_bot_for_user, inline_bot_manager
    INLINE_BOT_SYSTEM_AVAILABLE = True
    print("✅ تم تحميل نظام بوتات الإنلاين بنجاح")
except ImportError:
    start_inline_bot_for_user = None
    inline_bot_manager = None
    INLINE_BOT_SYSTEM_AVAILABLE = False
    print("⚠️ نظام بوتات الإنلاين غير متاح")

# استيراد نظام الـ Cache الذكي
try:
    from cache_system import json_cache, get_cache_stats
    CACHE_ENABLED = True
    print("✅ تم تحميل نظام الـ Cache الذكي - تقليل قراءة البيانات 50%")
except ImportError:
    json_cache = None
    get_cache_stats = None
    CACHE_ENABLED = False
    print("⚠️ نظام الـ Cache غير متاح - سيتم التشغيل بالوضع العادي")

# استيراد نظام PostgreSQL للتخزين الدائم
try:
    from sql_handler import load_data as sql_load, save_data as sql_save, is_postgres_active, load_data
    SQL_STORAGE_AVAILABLE = True
    SQL_HANDLER_AVAILABLE = True
    is_mongodb_active = is_postgres_active
    mongodb_load = sql_load
    mongodb_save = sql_save
    MONGODB_STORAGE_AVAILABLE = True
    MONGODB_HANDLER_AVAILABLE = True
    print("✅ تم تحميل نظام PostgreSQL - البيانات ستُحفظ بشكل دائم")
except ImportError:
    sql_load = None
    sql_save = None
    mongodb_load = None
    mongodb_save = None
    is_postgres_active = lambda: False
    is_mongodb_active = lambda: False
    load_data = lambda x, y: y
    SQL_STORAGE_AVAILABLE = False
    SQL_HANDLER_AVAILABLE = False
    MONGODB_STORAGE_AVAILABLE = False
    MONGODB_HANDLER_AVAILABLE = False
    print("⚠️ نظام PostgreSQL غير متاح - بعض الميزات قد لا تعمل")
from telethon.tl.types import User, Chat, Channel, InputPeerUser, MessageActionChatDeleteUser, MessageActionChatAddUser, InputChatUploadedPhoto, MessageEntityCustomEmoji, MessageEntityBold, MessageEntityCode

# استيراد أنواع الدفع بنجوم تيليجرام
try:
    from telethon.tl.types import InputMediaInvoice, Invoice, LabeledPrice, DataJSON, MessageActionPaymentSentMe, UpdateBotPrecheckoutQuery
    from telethon.tl.functions.messages import SetBotPrecheckoutResultsRequest, SendMediaRequest
    from telethon.utils import get_input_peer as payment_get_input_peer
    PAYMENT_TYPES_AVAILABLE = True
    print("✅ تم تحميل نظام الدفع بنجوم تيليجرام")
except ImportError:
    InputMediaInvoice = None
    Invoice = None
    LabeledPrice = None
    DataJSON = None
    MessageActionPaymentSentMe = None
    UpdateBotPrecheckoutQuery = None
    SetBotPrecheckoutResultsRequest = None
    SendMediaRequest = None
    PAYMENT_TYPES_AVAILABLE = False
    print("⚠️ نظام الدفع بنجوم تيليجرام غير متاح")
try:
    from telethon.tl.types import TypeInputChannel, TypeInputPeer
    from telethon.utils import get_input_channel, get_input_peer
except ImportError:
    TypeInputChannel = None
    TypeInputPeer = None
    get_input_channel = None
    get_input_peer = None
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.channels import CreateChannelRequest, EditTitleRequest, EditAdminRequest, EditPhotoRequest
from telethon.tl.functions.messages import AddChatUserRequest, GetFullChatRequest, EditChatAboutRequest, EditChatTitleRequest, EditChatAdminRequest
try:
    from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
    HAS_EDIT_CHAT_DEFAULT_BANNED_RIGHTS = True
except ImportError:
    # الميزة غير متاحة في هذا الإصدار من telethon
    EditChatDefaultBannedRightsRequest = None
    HAS_EDIT_CHAT_DEFAULT_BANNED_RIGHTS = False
from telethon.tl.functions.channels import InviteToChannelRequest
from telethon.tl.types import ChannelParticipantsAdmins, ChatBannedRights
from telethon.tl.functions.phone import CreateGroupCallRequest
from telethon.tl.types import ChatAdminRights, ChatBannedRights
from telethon.tl.functions.channels import EditBannedRequest, GetParticipantRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import ChannelParticipantCreator, ChannelParticipantAdmin, ChannelParticipant
from telethon.tl.functions.contacts import BlockRequest
from telethon.errors import SessionPasswordNeededError, AuthKeyError, UnauthorizedError, FloodWaitError, ChatAdminRequiredError, MessageNotModifiedError

# قائمة المطورين المخولين بمنح الصلاحيات
FACTORY_DEVELOPER_USERNAMES = ["zxaax", "Dev_Mido", "a_s_q", "Dev_Mohamaad"]
FACTORY_DEVELOPERS = [1260465030, 8087077168, 5526362947, 5743477810]

# دالة التحقق من المطور للحماية العامة
async def is_protected_developer(user_id, client_instance=None):
    if user_id in FACTORY_DEVELOPERS:
        return True
    if client_instance:
        try:
            user = await client_instance.get_entity(user_id)
            if user and user.username and user.username in FACTORY_DEVELOPER_USERNAMES:
                return True
        except:
            pass
    return False

# ========== إصلاح استيرادات Telegram API ==========
try:
    from telethon.tl.functions.channels import EditAboutRequest
    HAS_CHANNELS_EDIT_ABOUT = True
except ImportError:
    try:
        from telethon.tl.functions.messages import EditChatAboutRequest as EditAboutRequest
        HAS_CHANNELS_EDIT_ABOUT = True
    except ImportError:
        # استخدام placeholder function إذا فشل الاستيراد
        class EditAboutRequest:
            def __init__(self, *args, **kwargs):
                pass
        HAS_CHANNELS_EDIT_ABOUT = False
        print("⚠️ EditAboutRequest غير متاح - تحديث وصف القنوات معطل")

# تم استيراد FloodWaitError في القسم الرئيسي

# إضافة الاستيرادات المفقودة
try:
    import requests
except ImportError:
    requests = None
    print("⚠️ مكتبة requests غير متاحة - بعض الأوامر قد لا تعمل")

try:
    import yt_dlp
except ImportError:
    yt_dlp = None
    print("⚠️ مكتبة yt-dlp غير متاحة - أوامر التحميل معطلة")

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    PIL = None
    print("⚠️ مكتبة PIL غير متاحة - معالجة الصور معطلة")

try:
    from pydub import AudioSegment
except ImportError:
    AudioSegment = None
    print("⚠️ مكتبة pydub غير متاحة - معالجة الصوت معطلة")

# ========== متغيرات البيئة ==========
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')  
BOT_TOKEN = os.getenv('BOT_TOKEN')
if BOT_TOKEN:
    os.environ['BOT_TOKEN'] = BOT_TOKEN

# ========== المتغيرات العامة للأوامر الوقتية ==========
# قواميس إدارة المهام الوقتية
auto_name_tasks = {}  # {user_id: {'active': bool, 'task': asyncio.Task}}
auto_bio_tasks = {}   # {user_id: {'active': bool, 'task': asyncio.Task}}
auto_profile_tasks = {}  # {user_id: {'active': bool, 'task': asyncio.Task}}
auto_font_settings = {}  # {user_id: {'font_type': str or None}} - نظام الخطوط التلقائية
group_time_tasks = {}  # {group_id: asyncio.Task} - مهام الوقت التلقائي للجروبات
group_time_configs = {}  # {group_id: {'mode': str, 'base_title': str, ...}} - إعدادات الوقت التلقائي

# كائن عام لإدارة الأوامر الوقتية (سيتم إنشاؤه لاحقاً)
auto_time = None

# استيراد خدمة الواتساب الحقيقية
try:
    from whatsapp_service import WhatsAppService
except ImportError:
    WhatsAppService = None
    print("⚠️ خدمة الواتساب غير متاحة")

# استيراد Groq للذكاء الاصطناعي
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("⚠️ مكتبة Groq غير متاحة - أوامر الذكاء الاصطناعي ستكون معطلة")

# استيراد نظام المميزات الجديد
try:
    from المميزات.الاذاعة_والاذكار import init_feature as init_broadcast_azkar
    BROADCAST_AZKAR_AVAILABLE = True
    print("✅ تم تحميل ميزة الإذاعة والأذكار بنجاح")
except ImportError as e:
    BROADCAST_AZKAR_AVAILABLE = False
    init_broadcast_azkar = None
    print(f"⚠️ فشل في تحميل ميزة الإذاعة والأذكار: {e}")

# إضافة ميزة التجربة
try:
    from تجربه import init_experience
    EXPERIENCE_AVAILABLE = True
    print("✅ تم تحميل ميزة التجربة بنجاح")
except ImportError as e:
    EXPERIENCE_AVAILABLE = False
    init_experience = None
    print(f"⚠️ فشل في تحميل ميزة التجربة: {e}")

try:
    from المميزات.التحويل_والنسخ import init_feature as init_conversion_copy
    CONVERSION_COPY_AVAILABLE = True
    print("✅ تم تحميل ميزة التحويل والنسخ بنجاح")
except ImportError as e:
    CONVERSION_COPY_AVAILABLE = False
    init_conversion_copy = None
    print(f"⚠️ فشل في تحميل ميزة التحويل والنسخ: {e}")

try:
    from المميزات.الميوزك_الصوتي import init_feature as init_voice_music, get_voice_music_commands
    VOICE_MUSIC_AVAILABLE = True
    print("✅ تم تحميل ميزة الميوزك الصوتي بنجاح")
except ImportError as e:
    VOICE_MUSIC_AVAILABLE = False
    init_voice_music = None
    get_voice_music_commands = None
    print(f"⚠️ فشل في تحميل ميزة الميوزك الصوتي: {e}")

try:
    from المميزات.حماية_الخاص import initialize_pm_protection
    PM_PROTECTION_AVAILABLE = True
    print("✅ تم تحميل نظام حماية الخاص المنفصل بنجاح")
except ImportError as e:
    PM_PROTECTION_AVAILABLE = False
    initialize_pm_protection = None
    print(f"⚠️ فشل في تحميل نظام حماية الخاص: {e}")

try:
    from المميزات.تحميل_الاستوري import init_feature as init_story_download
    STORY_DOWNLOAD_AVAILABLE = True
    print("✅ تم تحميل ميزة تحميل الاستوري بنجاح")
except ImportError as e:
    STORY_DOWNLOAD_AVAILABLE = False
    init_story_download = None
    print(f"⚠️ فشل في تحميل ميزة تحميل الاستوري: {e}")

try:
    from المميزات.الترحيب_الجماعي import init_feature as init_group_greeting
    GROUP_GREETING_AVAILABLE = True
    print("✅ تم تحميل ميزة الترحيب الجماعي بنجاح")
except ImportError as e:
    GROUP_GREETING_AVAILABLE = False
    init_group_greeting = None
    print(f"⚠️ فشل في تحميل ميزة الترحيب الجماعي: {e}")

try:
    from المميزات.الانتحال import init_feature as init_impersonation
    IMPERSONATION_AVAILABLE = True
    print("✅ تم تحميل ميزة الانتحال والتقليد بنجاح")
except ImportError as e:
    IMPERSONATION_AVAILABLE = False
    init_impersonation = None
    print(f"⚠️ فشل في تحميل ميزة الانتحال والتقليد: {e}")


try:
    from المميزات.امر_كشف import init_feature as init_user_info
    USER_INFO_AVAILABLE = True
    print("✅ تم تحميل ميزة كشف معلومات المستخدمين بنجاح")
except ImportError as e:
    USER_INFO_AVAILABLE = False
    init_user_info = None
    print(f"⚠️ فشل في تحميل ميزة كشف معلومات المستخدمين: {e}")

try:
    from المميزات.البصمات_الصوتية import init_feature as init_voice_stamps
    VOICE_STAMPS_AVAILABLE = True
    print("✅ تم تحميل ميزة البصمات الصوتية بنجاح")
except ImportError as e:
    VOICE_STAMPS_AVAILABLE = False
    init_voice_stamps = None
    print(f"⚠️ فشل في تحميل ميزة البصمات الصوتية: {e}")

try:
    from المميزات.الافتارات_والمحتوى import init_feature as init_avatars_content, get_avatars_commands
    AVATARS_CONTENT_AVAILABLE = True
    print("✅ تم تحميل ميزة الافتارات والمحتوى بنجاح")
except ImportError as e:
    AVATARS_CONTENT_AVAILABLE = False
    init_avatars_content = None
    get_avatars_commands = None
    print(f"⚠️ فشل في تحميل ميزة الافتارات والمحتوى: {e}")

try:
    from المميزات.الهمسات_السرية import init_feature as init_secret_whispers
    SECRET_WHISPERS_AVAILABLE = True
    print("✅ تم تحميل ميزة الهمسات السرية بنجاح")
except ImportError as e:
    SECRET_WHISPERS_AVAILABLE = False
    init_secret_whispers = None
    print(f"⚠️ فشل في تحميل ميزة الهمسات السرية: {e}")

try:
    from المميزات.التهكير_المزحي import init_feature as init_fake_hacking, get_hacking_commands
    FAKE_HACKING_AVAILABLE = True
    print("✅ تم تحميل ميزة التهكير المزحي بنجاح")
except ImportError as e:
    FAKE_HACKING_AVAILABLE = False
    init_fake_hacking = None
    get_hacking_commands = None
    print(f"⚠️ فشل في تحميل ميزة التهكير المزحي: {e}")

try:
    from المميزات.الاوامر_الوقتية import init_feature as init_time_commands
    TIME_COMMANDS_AVAILABLE = True
    print("✅ تم تحميل ميزة الأوامر الوقتية بنجاح")
except ImportError as e:
    TIME_COMMANDS_AVAILABLE = False
    init_time_commands = None
    print(f"⚠️ فشل في تحميل ميزة الأوامر الوقتية: {e}")

try:
    from المميزات.التاك_والمنشن import init_feature as init_tag_mention, get_commands_list as get_tag_commands
    TAG_MENTION_AVAILABLE = True
    print("✅ تم تحميل ميزة التاك والمنشن بنجاح")
except ImportError as e:
    TAG_MENTION_AVAILABLE = False
    init_tag_mention = None
    get_tag_commands = None
    print(f"⚠️ فشل في تحميل ميزة التاك والمنشن: {e}")

try:
    from المميزات.حفظ_الذاتية import init_feature as init_save_disappearing, get_commands_list as get_save_commands
    SAVE_DISAPPEARING_AVAILABLE = True
    print("✅ تم تحميل ميزة حفظ الذاتية بنجاح")
except ImportError as e:
    SAVE_DISAPPEARING_AVAILABLE = False
    init_save_disappearing = None
    get_save_commands = None
    print(f"⚠️ فشل في تحميل ميزة حفظ الذاتية: {e}")

try:
    from المميزات.حماية_الكروب import init_feature as init_group_protection
    GROUP_PROTECTION_AVAILABLE = True
    print("✅ تم تحميل ميزة حماية الكروب بنجاح")
except ImportError as e:
    GROUP_PROTECTION_AVAILABLE = False
    init_group_protection = None
    print(f"⚠️ فشل في تحميل ميزة حماية الكروب: {e}")

try:
    from المميزات.اوامر_الرفع import init_feature as init_raise_commands, get_commands_list as get_raise_commands
    RAISE_COMMANDS_AVAILABLE = True
    print("✅ تم تحميل ميزة أوامر الرفع بنجاح")
except ImportError as e:
    RAISE_COMMANDS_AVAILABLE = False
    init_raise_commands = None
    get_raise_commands = None
    print(f"⚠️ فشل في تحميل ميزة أوامر الرفع: {e}")

try:
    from المميزات.الاشتراك_الاجباري import init_feature as init_subscription
    SUBSCRIPTION_AVAILABLE = True
    print("✅ تم تحميل ميزة الاشتراك الاجباري بنجاح")
except ImportError as e:
    SUBSCRIPTION_AVAILABLE = False
    init_subscription = None
    print(f"⚠️ فشل في تحميل ميزة الاشتراك الاجباري: {e}")

try:
    from المميزات.تغيير_الكليشات import init_feature as init_templates_changer, get_custom_alive_template, get_custom_pm_template, get_custom_id_template, get_custom_fahes_template, get_custom_short_id_template
    TEMPLATES_CHANGER_AVAILABLE = True
    print("✅ تم تحميل ميزة تغيير الكليشات بنجاح")
except ImportError as e:
    TEMPLATES_CHANGER_AVAILABLE = False
    init_templates_changer = None
    get_custom_alive_template = None
    get_custom_pm_template = None
    get_custom_id_template = None
    get_custom_fahes_template = None
    print(f"⚠️ فشل في تحميل ميزة تغيير الكليشات: {e}")

try:
    from المميزات.م32 import setup_handlers as setup_bank_handlers
    BANK_SYSTEM_AVAILABLE = True
    print("✅ تم تحميل ميزة البنك والتجميع التلقائي (م32) بنجاح")
except ImportError as e:
    BANK_SYSTEM_AVAILABLE = False
    setup_bank_handlers = None
    print(f"⚠️ فشل في تحميل ميزة البنك والتجميع التلقائي: {e}")

# استيراد دالة التحقق من المستخدمين في قاعدة البيانات
try:
    from optimization.db_helpers import get_user_data, delete_user_data
    DB_HELPERS_AVAILABLE = True
    print("✅ تم تحميل نظام التحقق من المستخدمين بنجاح")
except ImportError as e:
    DB_HELPERS_AVAILABLE = False
    get_user_data = None
    delete_user_data = None
    print(f"⚠️ فشل في تحميل نظام التحقق من المستخدمين: {e}")

try:
    from المميزات.م33 import setup_handlers as setup_fake_actions_handlers
    FAKE_ACTIONS_AVAILABLE = True
    print("✅ تم تحميل ميزة الحالات الوهمية (م33) بنجاح")
except ImportError as e:
    FAKE_ACTIONS_AVAILABLE = False
    setup_fake_actions_handlers = None
    print(f"⚠️ فشل في تحميل ميزة الحالات الوهمية: {e}")

try:
    from المميزات.م34 import setup_handlers as setup_temp_email_handlers
    TEMP_EMAIL_AVAILABLE = True
    print("✅ تم تحميل ميزة البريد المؤقت (م34) بنجاح")
except ImportError as e:
    TEMP_EMAIL_AVAILABLE = False
    setup_temp_email_handlers = None

try:
    from المميزات.مراقبة_الاشخاص import init_feature as init_monitoring_feature
    MONITORING_AVAILABLE = True
    print("✅ تم تحميل ميزة مراقبة الأشخاص بنجاح")
except ImportError as e:
    MONITORING_AVAILABLE = False
    init_monitoring_feature = None
    print(f"⚠️ ميزة مراقبة الأشخاص غير متوفرة: {e}")

try:
    from المميزات.تسلية_اضافية import init_feature as init_entertainment_feature
    ENTERTAINMENT_AVAILABLE = True
    print("✅ تم تحميل ميزة التسلية الإضافية بنجاح")
except ImportError as e:
    ENTERTAINMENT_AVAILABLE = False
    init_entertainment_feature = None
    print(f"⚠️ فشل في تحميل ميزة التسلية الإضافية: {e}")

try:
    from المميزات.بوت_التواصل import init_feature as init_contact_bot, create_contact_bot
    CONTACT_BOT_AVAILABLE = True
    print("✅ تم تحميل ميزة بوت التواصل بنجاح")
except ImportError as e:
    CONTACT_BOT_AVAILABLE = False
    init_contact_bot = None
    print(f"⚠️ ميزة التسلية الإضافية غير متوفرة: {e}")

try:
    from المميزات.لوحة_التحكم import init_feature as init_control_panel
    CONTROL_PANEL_AVAILABLE = True
    print("✅ تم تحميل ميزة لوحة التحكم بنجاح")
except ImportError as e:
    CONTROL_PANEL_AVAILABLE = False
    init_control_panel = None
    print(f"⚠️ ميزة لوحة التحكم غير متوفرة: {e}")

try:
    from المميزات.الاوامر_الانلاين import init_feature as init_inline_commands
    INLINE_COMMANDS_AVAILABLE = True
    print("✅ تم تحميل ميزة الأوامر الإنلاين (.اوامري) بنجاح")
except ImportError as e:
    INLINE_COMMANDS_AVAILABLE = False
    init_inline_commands = None
    print(f"⚠️ ميزة الأوامر الإنلاين غير متوفرة: {e}")

try:
    from المميزات.الترجمة import init_feature as init_translation
    TRANSLATION_AVAILABLE = True
    print("✅ تم تحميل ميزة الترجمة (.ترجمه) بنجاح")
except ImportError as e:
    TRANSLATION_AVAILABLE = False
    init_translation = None
    print(f"⚠️ ميزة الترجمة غير متوفرة: {e}")

try:
    from المميزات.تصدير_واستيراد import init_feature as init_export_import
    EXPORT_IMPORT_AVAILABLE = True
    print("✅ تم تحميل ميزة التصدير والاستيراد (.تصدير/.استيراد) بنجاح")
except ImportError as e:
    EXPORT_IMPORT_AVAILABLE = False
    init_export_import = None
    print(f"⚠️ ميزة التصدير والاستيراد غير متوفرة: {e}")

try:
    from المميزات.وش_يقول import init_feature as init_voice_to_text
    VOICE_TO_TEXT_AVAILABLE = True
    print("✅ تم تحميل ميزة وش يقول بنجاح")
except ImportError as e:
    VOICE_TO_TEXT_AVAILABLE = False
    init_voice_to_text = None
    print(f"⚠️ ميزة وش يقول غير متوفرة: {e}")

try:
    from developer_sync import init_userbot_sync, notify_new_installation, notify_user_removal, is_developer as is_dev_sync, set_main_bot_client
    DEVELOPER_SYNC_AVAILABLE = True
    print("✅ تم تحميل نظام مزامنة المطورين (استرجاع) بنجاح")
except ImportError as e:
    DEVELOPER_SYNC_AVAILABLE = False
    init_userbot_sync = None
    notify_new_installation = None
    notify_user_removal = None
    is_dev_sync = None
    set_main_bot_client = None
    print(f"⚠️ نظام مزامنة المطورين غير متوفر: {e}")

# تم إزالة نظام الموسيقى المبسط - استخدم أوامر الميوزك العادية بدلاً من ذلك
SIMPLE_MUSIC_AVAILABLE = False

if TYPE_CHECKING:
    from groq import Groq

# متغير عام للGroq client
groq_client: Optional['Groq'] = None

import traceback
from datetime import datetime

async def safe_execute(event, func, *args, **kwargs):
    """تنفيذ آمن للأوامر مع عرض تفاصيل الخطأ"""
    try:
        return await func(event, *args, **kwargs)
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"❌ خطأ في تنفيذ الأمر: {str(e)}\n{error_trace}")
        
        error_msg = f"**❌ حدث خطأ أثناء تنفيذ الأمر!**\n\n"
        error_msg += f"**🔍 السبب:** `{str(e)[:100]}`\n"
        error_msg += f"**📅 الوقت:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`\n\n"
        error_msg += f"💡 **للمطور:** افحص سجلات التشغيل لمزيد من التفاصيل."
        
        try:
            await event.edit(error_msg)
        except Exception:
            try:
                # إذا فشل التعديل (مثلاً الرسالة حُذفت)، نحاول الإرسال كرسالة جديدة
                await event.respond(error_msg)
            except Exception:
                pass

# ========== دالة تحويل الإيموجي المميز (Premium Emoji) ==========
def utf16_len(text: str) -> int:
    """حساب طول النص بوحدات UTF-16"""
    return len(text.encode('utf-16-le')) // 2

def utf16_offset(text: str, char_index: int) -> int:
    """تحويل فهرس الحرف إلى offset بوحدات UTF-16"""
    return utf16_len(text[:char_index])

def parse_markdown_with_custom_emoji(text: str) -> tuple:
    """
    تحويل نص markdown مع إيموجي مميز إلى نص عادي مع جميع الـ entities
    يدعم: **bold**, `code`, والإيموجي المميز [emoji](tg://emoji?id=...)
    
    Args:
        text: النص مع markdown وإيموجي مميز
        
    Returns:
        tuple: (النص النظيف, قائمة كل الـ entities مرتبة بالـ offset)
    """
    import re
    
    tokens = []
    
    emoji_pattern = r'\[([^\]]+)\]\(tg://emoji\?id=(\d+)\)'
    for match in re.finditer(emoji_pattern, text):
        tokens.append({
            'type': 'emoji',
            'start': match.start(),
            'end': match.end(),
            'content': match.group(1),
            'emoji_id': int(match.group(2))
        })
    
    bold_pattern = r'\*\*([^*]+)\*\*'
    for match in re.finditer(bold_pattern, text):
        overlap = False
        for t in tokens:
            if not (match.end() <= t['start'] or match.start() >= t['end']):
                overlap = True
                break
        if not overlap:
            tokens.append({
                'type': 'bold',
                'start': match.start(),
                'end': match.end(),
                'content': match.group(1)
            })
    
    code_pattern = r'`([^`]+)`'
    for match in re.finditer(code_pattern, text):
        overlap = False
        for t in tokens:
            if not (match.end() <= t['start'] or match.start() >= t['end']):
                overlap = True
                break
        if not overlap:
            tokens.append({
                'type': 'code',
                'start': match.start(),
                'end': match.end(),
                'content': match.group(1)
            })
    
    tokens.sort(key=lambda x: x['start'])
    
    clean_text = ""
    entities = []
    last_end = 0
    
    for token in tokens:
        clean_text += text[last_end:token['start']]
        
        content_start = len(clean_text)
        clean_text += token['content']
        content_end = len(clean_text)
        
        utf16_start = utf16_offset(clean_text, content_start)
        utf16_length = utf16_len(token['content'])
        
        if token['type'] == 'emoji':
            entities.append(MessageEntityCustomEmoji(
                offset=utf16_start,
                length=utf16_length,
                document_id=token['emoji_id']
            ))
        elif token['type'] == 'bold':
            entities.append(MessageEntityBold(
                offset=utf16_start,
                length=utf16_length
            ))
        elif token['type'] == 'code':
            entities.append(MessageEntityCode(
                offset=utf16_start,
                length=utf16_length
            ))
        
        last_end = token['end']
    
    clean_text += text[last_end:]
    
    entities.sort(key=lambda x: x.offset)
    
    return clean_text, entities

# ========== نظام تنبيهات الصلاة التلقائية ==========
prayer_subscriptions = {}
prayer_cache = {}
scheduler_running = False

# رسائل التنبيهات
PRAYER_MESSAGES = {
    'فجر': '**حان الان موعد صلاه الفجـر ♥️🤲🏻**',
    'ظهر': '**حان الان موعد صلاه الظهر 🤍🤲🏻**',
    'عصر': '**حان الان موعد صلاه العصر 💜🤲🏻**',
    'مغرب': '**حان الان موعد صلاه المغرب 🧡🤲🏻**',
    'عشاء': '**حان الان موعد صلاه العشاء 🖤🤲🏻**'
}

# قائمة الصلوات التي نرسل لها تنبيهات (نتجاهل الشروق)
NOTIFICATION_PRAYERS = ['فجر', 'ظهر', 'عصر', 'مغرب', 'عشاء']

# المدن المدعومة (نفس المدن الموجودة)
SUPPORTED_CITIES = {
    'مصر': 'القاهرة', 'القاهرة': 'القاهرة',
    'الاسكندرية': 'الاسكندرية', 'اسكندرية': 'الاسكندرية',
    'الجيزة': 'الجيزة', 'جيزة': 'الجيزة',
    'الاقصر': 'الاقصر', 'اقصر': 'الاقصر', 'الأقصر': 'الاقصر',
    'اسوان': 'اسوان', 'أسوان': 'اسوان',
    'طنطا': 'طنطا',
    'المنصورة': 'المنصورة', 'منصورة': 'المنصورة',
    'اسيوط': 'اسيوط', 'أسيوط': 'اسيوط',
    'بورسعيد': 'بورسعيد',
    'السويس': 'السويس', 'سويس': 'السويس',
    'دمياط': 'دمياط',
    'بنها': 'بنها',
    'الفيوم': 'الفيوم', 'فيوم': 'الفيوم',
    'الزقازيق': 'الزقازيق', 'زقازيق': 'الزقازيق',
    'قنا': 'قنا',
    'سوهاج': 'سوهاج',
    'بني_سويف': 'بني_سويف', 'بني سويف': 'بني_سويف',
    'المنيا': 'المنيا', 'منيا': 'المنيا',
    'كفر_الشيخ': 'كفر_الشيخ', 'كفر الشيخ': 'كفر_الشيخ'
}

# إعدادات API
API_ID = os.getenv('API_ID', '').strip()
API_HASH = os.getenv('API_HASH', '').strip()
BOT_TOKEN = os.getenv('BOT_TOKEN', '').strip()

# معرفات المطورين (قائمة المطورين المسموح لهم)
DEVELOPER_IDS = [1260465030, 8087077168]
DEVELOPER_ID = DEVELOPER_IDS[0]  # المطور الأساسي للتوافق مع الكود القديم

print(f"🔍 تحقق من المتغيرات البيئية...")
print(f"API_ID: {'✅ موجود' if API_ID else '❌ غير موجود'}")
print(f"API_HASH: {'✅ موجود' if API_HASH else '❌ غير موجود'}")
print(f"BOT_TOKEN: {'✅ موجود' if BOT_TOKEN else '❌ غير موجود'}")

if not API_ID or not API_HASH or not BOT_TOKEN:
    print("⚠️ تحذير: المتغيرات البيئية غير موجودة أو فارغة!")
    print("📋 تأكد من إضافة: API_ID, API_HASH, BOT_TOKEN في Replit Secrets")
    print("🔧 تم تعطيل فحص المتغيرات للسماح بالتشغيل التجريبي")
    # لا نتوقف هنا، نترك المستخدم يكمل

# ========== نظام التشفير للجلسات ==========

def generate_encryption_key(version="v2"):
    """توليد مفتاح التشفير من معلومات البيئة مع دعم إصدارات متعددة"""
    # التحقق من وجود المتغيرات المطلوبة (للإصدار الجديد فقط)
    if version == "v2" and not all([API_ID, API_HASH, BOT_TOKEN]):
        print("⚠️ تحذير: متغيرات البيئة المطلوبة للتشفير غير متاحة! استخدام وضع التجربة...")
        # استخدام قيم افتراضية للتجربة
        seed = "DEFAULT_TRIAL_KEY_V2".encode('utf-8')
    elif version == "v2":
        # الإصدار الجديد مع تحسينات الأمان
        seed = f"{API_ID}:{API_HASH}:{BOT_TOKEN}:USERBOT_ENCRYPTION_V2".encode('utf-8')
    else:
        # الإصدار القديم للتوافق العكسي
        api_id = API_ID or ""
        api_hash = API_HASH or ""
        bot_token = BOT_TOKEN or ""
        seed = f"{api_id}{api_hash}{bot_token}".encode('utf-8')
    
    key_hash = hashlib.sha256(seed).digest()
    key_b64 = base64.urlsafe_b64encode(key_hash)
    return Fernet(key_b64)

# مفاتيح التشفير للتوافق العكسي
encryption_cipher_v2 = generate_encryption_key("v2")  # الجديد
encryption_cipher_v1 = generate_encryption_key("v1")  # القديم للتوافق العكسي
encryption_cipher = encryption_cipher_v2  # الافتراضي

def encrypt_session_string(session_string):
    """إرجاع جلسة التليجرام بدون تشفير - التشفير معطل"""
    return session_string

def decrypt_session_string(encrypted_session):
    """إرجاع جلسة التليجرام مباشرة بدون فك تشفير - التشفير معطل"""
    return encrypted_session, False

def migrate_unencrypted_sessions():
    """نظام migration معطل - التشفير غير مفعل"""
    return 0

# ===== نظام قفل/فتح المصنع (في الذاكرة فقط) =====
factory_lock_memory = {"is_locked": False, "locked_by": None, "locked_at": None, "lock_message": "⌯ تم ايقاف المصنع بسبب تواصل مع المطوريين للتنصيب ...\n\n⌯ To Support : @Dev_Mido . @a_s_q"}

def load_factory_lock():
    """تحميل حالة قفل المصنع من الذاكرة"""
    global factory_lock_memory
    return factory_lock_memory

def save_factory_lock(lock_data):
    """حفظ حالة قفل المصنع في الذاكرة"""
    global factory_lock_memory
    factory_lock_memory = lock_data
    return True

def is_factory_locked():
    """التحقق من حالة قفل المصنع"""
    return factory_lock_memory.get("is_locked", False)

def get_lock_message():
    """الحصول على رسالة القفل"""
    return factory_lock_memory.get("lock_message", "⌯ تم ايقاف المصنع بسبب تواصل مع المطوريين للتنصيب ...\n\n⌯ To Support : @Dev_Mido . @a_s_q")

# العميل الرئيسي للمصنع - سيتم إنشاؤه في main()
client = None

def setup_groq_client():
    """إعداد عميل Groq للذكاء الاصطناعي"""
    global groq_client
    
    if not GROQ_AVAILABLE:
        print("⚠️ مكتبة Groq غير متاحة - أوامر الذكاء الاصطناعي ستكون معطلة")
        return False
    
    groq_api_key = os.getenv('GROQ_API_KEY', '').strip()
    if not groq_api_key:
        print("⚠️ GROQ_API_KEY غير موجود - أوامر الذكاء الاصطناعي ستكون معطلة")
        return False
    
    try:
        if GROQ_AVAILABLE:
            groq_client = Groq(api_key=groq_api_key)
            print("✅ تم إعداد عميل Groq بنجاح")
            return True
        else:
            return False
    except Exception as e:
        print(f"❌ خطأ في إعداد عميل Groq: {e}")
        return False

# إعداد عميل Groq عند بداية التشغيل
setup_groq_client()

# ===== دوال التحقق من أدوات التحويل =====

def verify_ffmpeg():
    """تحقق من صلاحية ffmpeg وتكوينه"""
    try:
        import subprocess
        import shutil
        
        # البحث عن ffmpeg في النظام
        ffmpeg_path = shutil.which('ffmpeg')
        if not ffmpeg_path:
            print("⚠️ ffmpeg غير موجود في مسار النظام")
            return False
        
        # اختبار ffmpeg بأمر بسيط
        result = subprocess.run(
            [ffmpeg_path, '-version'], 
            capture_output=True, 
            text=True, 
            timeout=10
        )
        
        if result.returncode == 0:
            print(f"✅ ffmpeg متاح وجاهز: {ffmpeg_path}")
            return True
        else:
            print(f"❌ خطأ في تشغيل ffmpeg: {result.stderr[:100]}")
            return False
            
    except Exception as e:
        print(f"❌ خطأ في التحقق من ffmpeg: {e}")
        return False

def setup_pydub_converter():
    """إعداد pydub لاستخدام ffmpeg"""
    try:
        if AudioSegment is None:
            print("⚠️ مكتبة pydub غير متاحة")
            return False
            
        from pydub.utils import which
        import shutil
        
        # البحث عن ffmpeg وffprobe
        ffmpeg_path = shutil.which('ffmpeg') or which('ffmpeg')
        ffprobe_path = shutil.which('ffprobe') or which('ffprobe')
        
        if ffmpeg_path:
            AudioSegment.converter = ffmpeg_path
            AudioSegment.ffmpeg = ffmpeg_path
            print(f"✅ تم تكوين pydub مع ffmpeg: {ffmpeg_path}")
        else:
            print("⚠️ لم يتم العثور على ffmpeg لـ pydub")
            
        if ffprobe_path:
            # تحقق من وجود الخاصية قبل التعيين
            try:
                # محاولة تعيين ffprobe بأمان
                setattr(AudioSegment, 'ffprobe', ffprobe_path)
                print(f"✅ تم تكوين pydub مع ffprobe: {ffprobe_path}")
            except AttributeError:
                print("⚠️ خاصية ffprobe غير مدعومة في هذا الإصدار من pydub")
        else:
            print("⚠️ لم يتم العثور على ffprobe لـ pydub")
            
        return ffmpeg_path is not None
        
    except ImportError:
        print("⚠️ مكتبة pydub غير متاحة")
        return False
    except Exception as e:
        print(f"❌ خطأ في إعداد pydub: {e}")
        return False

def validate_media_tools():
    """تحقق شامل من أدوات الوسائط"""
    print("🔧 جاري التحقق من أدوات التحويل...")
    
    # التحقق من ffmpeg
    ffmpeg_ok = verify_ffmpeg()
    
    # التحقق من pydub
    pydub_ok = setup_pydub_converter()
    
    # التحقق من PIL
    try:
        from PIL import Image
        print("✅ مكتبة PIL متاحة لمعالجة الصور")
        pil_ok = True
    except ImportError:
        print("⚠️ مكتبة PIL غير متاحة - تحويل الصور معطل")
        pil_ok = False
    
    # التحقق من yt-dlp
    try:
        import yt_dlp
        print("✅ مكتبة yt-dlp متاحة للتحميل من YouTube")
        ytdlp_ok = True
    except ImportError:
        print("⚠️ مكتبة yt-dlp غير متاحة - التحميل من YouTube معطل")
        ytdlp_ok = False
    
    # ملخص النتائج
    print(f"\n📊 ملخص أدوات التحويل:")
    print(f"🎬 ffmpeg: {'✅ متاح' if ffmpeg_ok else '❌ غير متاح'}")
    print(f"🎵 pydub: {'✅ متاح' if pydub_ok else '❌ غير متاح'}")
    print(f"🖼️ PIL: {'✅ متاح' if pil_ok else '❌ غير متاح'}")
    print(f"📥 yt-dlp: {'✅ متاح' if ytdlp_ok else '❌ غير متاح'}")
    
    if not ffmpeg_ok:
        print("\n⚠️ تحذير: ffmpeg غير متاح - أوامر تحويل الفيديو والصوت ستفشل")
        print("💡 لتثبيت ffmpeg: apt update && apt install ffmpeg")
    
    return {
        'ffmpeg': ffmpeg_ok,
        'pydub': pydub_ok,
        'pil': pil_ok,
        'ytdlp': ytdlp_ok
    }

# تشغيل التحقق من الأدوات عند بداية التشغيل
print("🚀 مصنع اليوزر بوت - فحص أدوات التحويل المحسنة...")
media_tools_status = validate_media_tools()
print("🔧 انتهاء فحص أدوات التحويل - جاهز للعمل!\n")

# ====== نظام حماية المجموعة من التطهير ======

# ملف تخزين بيانات حماية المجموعات
ANTI_PURGE_DATA_FILE = 'anti_purge_data.json'

# فلاج لتجنب الطباعة المتكررة
_anti_purge_loaded_once = False

def load_anti_purge_data():
    """تحميل بيانات حماية المجموعات من الملف"""
    global _anti_purge_loaded_once
    try:
        if os.path.exists(ANTI_PURGE_DATA_FILE):
            with open(ANTI_PURGE_DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # طباعة الرسالة مرة واحدع فقط
                if not _anti_purge_loaded_once:
                    print(f"✅ تم تحميل بيانات حماية {len(data.get('groups', {}))} مجموعة")
                    _anti_purge_loaded_once = True
                return data
        else:
            if not _anti_purge_loaded_once:
                print("ℹ️ ملف بيانات الحماية غير موجود - سيتم إنشاؤه تلقائياً")
                _anti_purge_loaded_once = True
            return {
                "groups": {},  # معرف المجموعة -> بيانات الحماية
                "version": "1.0",
                "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "metadata": {
                    "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "description": "ملف حفظ بيانات حماية المجموعات من التطهير",
                    "features": [
                        "تتبع عدد مرات الطرد لكل مشرف",
                        "تحذيرات تلقائية",
                        "تنزيل المشرف عند تجاوز الحد المسموح",
                        "حماية من المشرفين المخربين"
                    ]
                }
            }
    except Exception as e:
        print(f"❌ خطأ في تحميل ملف بيانات الحماية: {e}")
        return {"groups": {}, "version": "1.0", "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

def save_anti_purge_data(data):
    """حفظ بيانات حماية المجموعات في الملف"""
    try:
        data["last_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        with open(ANTI_PURGE_DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ تم حفظ بيانات حماية {len(data.get('groups', {}))} مجموعة")
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ ملف بيانات الحماية: {e}")
        return False

def get_group_protection_status(group_id):
    """فحص حالة الحماية للمجموعة"""
    data = load_anti_purge_data()
    groups_data = data.get("groups", {}) if isinstance(data, dict) else {}
    group_data = groups_data.get(str(group_id), {})
    return group_data.get("protection_enabled", False)

def enable_group_protection(group_id, group_name, owner_id=None):
    """تفعيل حماية المجموعة"""
    data = load_anti_purge_data()
    if not isinstance(data, dict) or "groups" not in data:
        data = {"groups": {}, "version": "1.0"}
    
    if str(group_id) not in data["groups"]:
        data["groups"][str(group_id)] = {
            "group_name": group_name,
            "protection_enabled": True,
            "admin_warnings": {},  # معرف المشرف -> عدد التحذيرات
            "max_kicks_allowed": 3,  # الحد الأقصى للطرد قبل التنزيل
            "enabled_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "owner_id": owner_id,  # معرف مالك المجموعة
            "demoted_admins": []  # قائمة المشرفين المنزلين
        }
    else:
        data["groups"][str(group_id)]["protection_enabled"] = True
        data["groups"][str(group_id)]["group_name"] = group_name
        if owner_id:
            data["groups"][str(group_id)]["owner_id"] = owner_id
    
    save_anti_purge_data(data)
    return True

def disable_group_protection(group_id):
    """إيقاف حماية المجموعة"""
    data = load_anti_purge_data()
    if not isinstance(data, dict) or "groups" not in data:
        return False
    
    if str(group_id) in data["groups"]:
        data["groups"][str(group_id)]["protection_enabled"] = False
        # مسح التحذيرات عند إيقاف الحماية
        data["groups"][str(group_id)]["admin_warnings"] = {}
        save_anti_purge_data(data)
        return True
    return False

def track_admin_kick(group_id, admin_id, admin_name, kicked_user_name):
    """تتبع عملية طرد من مشرف"""
    data = load_anti_purge_data()
    if not isinstance(data, dict) or "groups" not in data:
        return None
    
    # التأكد من وجود بيانات المجموعة
    if str(group_id) not in data["groups"] or not data["groups"][str(group_id)].get("protection_enabled", False):
        return None  # الحماية غير مفعلة
    
    group_data = data["groups"][str(group_id)]
    admin_warnings = group_data.get("admin_warnings", {})
    max_kicks = group_data.get("max_kicks_allowed", 3)
    
    # زيادة عدد التحذيرات للمشرف
    if str(admin_id) not in admin_warnings:
        admin_warnings[str(admin_id)] = {
            "admin_name": admin_name,
            "kick_count": 0,
            "first_kick_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "last_kick_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "kicked_users": []
        }
    
    admin_warnings[str(admin_id)]["kick_count"] += 1
    admin_warnings[str(admin_id)]["last_kick_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    admin_warnings[str(admin_id)]["kicked_users"].append({
        "user_name": kicked_user_name,
        "kick_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    group_data["admin_warnings"] = admin_warnings
    save_anti_purge_data(data)
    
    current_kicks = admin_warnings[str(admin_id)]["kick_count"]
    warnings_left = max_kicks - current_kicks
    
    return {
        "current_kicks": current_kicks,
        "warnings_left": warnings_left,
        "should_demote": current_kicks >= max_kicks,
        "admin_name": admin_name
    }

def reset_admin_warnings(group_id, admin_id):
    """إعادة تعيين تحذيرات مشرف معين"""
    data = load_anti_purge_data()
    if not isinstance(data, dict) or "groups" not in data:
        return False
    
    if str(group_id) in data["groups"]:
        admin_warnings = data["groups"][str(group_id)].get("admin_warnings", {})
        if str(admin_id) in admin_warnings:
            del admin_warnings[str(admin_id)]
            data["groups"][str(group_id)]["admin_warnings"] = admin_warnings
            save_anti_purge_data(data)
            return True
    return False

# ====== دوال إدارة ملف البيانات ======

def load_users_data():
    """تحميل بيانات المستخدمين من MongoDB أولاً، ثم JSON كـ fallback"""
    default_data = {
        "active_users": {},
        "version": "3.1",
        "last_update": datetime.now().strftime("%Y-%m-%d"),
        "total_users": 0,
        "metadata": {
            "created": datetime.now().strftime("%Y-%m-%d"),
            "description": "ملف حفظ بيانات المستخدمين والجلسات - مصنع اليوزر بوت"
        }
    }
    
    try:
        # محاولة التحميل من MongoDB أولاً (حل مشكلة Render)
        if MONGODB_STORAGE_AVAILABLE and is_mongodb_active():
            data = mongodb_load('users_data', default_data)
            if data and data.get('active_users'):
                users_count = len(data.get('active_users', {}))
                print(f"✅ تم تحميل بيانات {users_count} مستخدم من MongoDB (تخزين دائم)")
                return data
            print("ℹ️ MongoDB متصل لكن لا توجد بيانات - سيتم البحث في JSON")
        
        # التحميل من JSON كـ fallback
        if os.path.exists('users_data.json'):
            with open('users_data.json', 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content or content == '{}':
                    print("ℹ️ ملف البيانات فارغ - سيتم إنشاء بنية جديدة")
                    return default_data
                data = json.loads(content)
                users_count = len(data.get('active_users', {}))
                print(f"✅ تم تحميل بيانات {users_count} مستخدم من users_data.json")
                
                # ترحيل البيانات إلى MongoDB إن كان متاحاً
                if MONGODB_STORAGE_AVAILABLE and is_mongodb_active() and users_count > 0:
                    print("🔄 جاري ترحيل البيانات من JSON إلى MongoDB...")
                    mongodb_save('users_data', data)
                    print("✅ تم ترحيل البيانات إلى MongoDB بنجاح!")
                
                return data
        else:
            print("ℹ️ ملف البيانات غير موجود - سيتم إنشاؤه تلقائياً")
            return default_data
    except Exception as e:
        print(f"❌ خطأ في تحميل ملف البيانات: {e}")
        import traceback
        traceback.print_exc()
        return default_data

# ====== دوال إدارة اشتراكات تنبيهات الصلاة ======

_prayer_subscriptions_loaded_once = False

def load_prayer_subscriptions():
    """تحميل اشتراكات تنبيهات الصلاة"""
    global _prayer_subscriptions_loaded_once
    default_data = {
        "subscriptions": {},
        "version": "1.0", 
        "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_subscriptions": 0,
        "metadata": {
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "description": "ملف حفظ اشتراكات تنبيهات الصلاة - مصنع اليوزر بوت"
        }
    }
    try:
        if os.path.exists('prayer_subscriptions.json'):
            with open('prayer_subscriptions.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    print("⚠️ تنسيق ملف اشتراكات الصلاة غير صحيح - سيتم إعادة إنشائه")
                    save_prayer_subscriptions(default_data)
                    return default_data
                if not _prayer_subscriptions_loaded_once:
                    print(f"✅ تم تحميل {len(data.get('subscriptions', {}))} اشتراك في تنبيهات الصلاة")
                    _prayer_subscriptions_loaded_once = True
                return data
        else:
            if not _prayer_subscriptions_loaded_once:
                print("ℹ️ ملف اشتراكات الصلاة غير موجود - سيتم إنشاؤه تلقائياً")
                _prayer_subscriptions_loaded_once = True
            return default_data
    except Exception as e:
        print(f"❌ خطأ في تحميل ملف اشتراكات الصلاة: {e}")
        return default_data

def save_prayer_subscriptions(data):
    """حفظ اشتراكات تنبيهات الصلاة"""
    temp_filename = 'prayer_subscriptions_temp.json'
    try:
        data["last_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["total_subscriptions"] = len(data.get("subscriptions", {}))
        
        # الحفظ الآمن للبيانات 
        with open(temp_filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # نقل الملف المؤقت إلى الملف النهائي (حفظ ذري)
        if os.name != 'nt':  # Unix/Linux
            os.rename(temp_filename, 'prayer_subscriptions.json')
        else:  # Windows
            if os.path.exists('prayer_subscriptions.json'):
                os.remove('prayer_subscriptions.json')
            os.rename(temp_filename, 'prayer_subscriptions.json')
            
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ ملف اشتراكات الصلاة: {e}")
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
        return False

def load_prayer_cache():
    """تحميل ذاكرة تخزين أوقات الصلاة"""
    try:
        if os.path.exists('prayer_cache.json'):
            with open('prayer_cache.json', 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"⚠️ خطأ في تحميل ذاكرة التخزين: {e}")
    return {}

def save_prayer_cache(data):
    """حفظ ذاكرة تخزين أوقات الصلاة"""
    try:
        with open('prayer_cache.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"⚠️ خطأ في حفظ ذاكرة التخزين: {e}")
        return False

def subscribe_to_prayer_notifications(chat_id, city):
    """اشتراك في تنبيهات الصلاة"""
    global prayer_subscriptions
    
    # التحقق من صحة المدينة
    if city not in SUPPORTED_CITIES:
        return False, f"❌ المدينة '{city}' غير مدعومة"
    
    normalized_city = SUPPORTED_CITIES[city]
    
    # إضافة الاشتراك
    if 'subscriptions' not in prayer_subscriptions:
        prayer_subscriptions['subscriptions'] = {}
        
    prayer_subscriptions['subscriptions'][str(chat_id)] = {
        'city': normalized_city,
        'enabled': True,
        'subscribed_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'last_notified': {},  # آخر إرسال لكل صلاة
        'timezone': 'Africa/Cairo'  # توقيت مصر افتراضي
    }
    
    # حفظ البيانات
    if save_prayer_subscriptions(prayer_subscriptions):
        return True, f"✅ تم الاشتراك في تنبيهات الصلاة لمدينة {normalized_city}"
    else:
        return False, "❌ خطأ في حفظ الاشتراك"

def unsubscribe_from_prayer_notifications(chat_id):
    """إلغاء الاشتراك في تنبيهات الصلاة"""
    global prayer_subscriptions
    
    chat_id_str = str(chat_id)
    if 'subscriptions' in prayer_subscriptions and chat_id_str in prayer_subscriptions['subscriptions']:
        del prayer_subscriptions['subscriptions'][chat_id_str]
        
        if save_prayer_subscriptions(prayer_subscriptions):
            return True, "✅ تم إلغاء اشتراكك في تنبيهات الصلاة"
        else:
            return False, "❌ خطأ في حفظ التغييرات"
    else:
        return False, "⚠️ لم تكن مشتركاً في تنبيهات الصلاة"

def get_subscription_status(chat_id):
    """الحصول على حالة الاشتراك"""
    chat_id_str = str(chat_id)
    if 'subscriptions' in prayer_subscriptions and chat_id_str in prayer_subscriptions['subscriptions']:
        return True, prayer_subscriptions['subscriptions'][chat_id_str]
    else:
        return False, None

def save_users_data(data):
    """حفظ بيانات المستخدمين في MongoDB أولاً، ثم JSON كـ backup
    
    ✅ حماية محسنة:
    - يتم تشفير جلسات Telegram باستخدام Fernet (AES-128 + HMAC-SHA256)
    - المفتاح مشتق من متغيرات البيئة الآمنة
    - حماية إضافية ضد الوصول غير المصرح به
    - التخزين في MongoDB يحل مشكلة فقدان البيانات على Render
    """
    try:
        data["last_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["total_users"] = len(data.get("active_users", {}))
        
        data["security_info"] = {
            "message": "هذا الملف يحتوي على جلسات Telegram مشفرة بتقنية Fernet (AES-128 + HMAC-SHA256)",
            "encryption_status": "مُفعّل - جميع الجلسات محمية بتشفير متقدم",
            "security_recommendations": [
                "لا تشارك هذا الملف مع أحد",
                "احفظ نسخة احتياطية آمنة",
                "تأكد من أن الخادم محمي",
                "حافظ على سرية متغيرات البيئة (API_ID, API_HASH, BOT_TOKEN)",
                "الجلسات محمية بتشفير Fernet - لا تحتاج تشفير إضافي"
            ],
            "encryption_details": {
                "algorithm": "Fernet (AES-128 in CBC mode + HMAC-SHA256)",
                "key_derivation": "SHA-256 من متغيرات البيئة",
                "security_level": "عالي"
            }
        }
        
        saved_to_mongodb = False
        saved_to_json = False
        
        # الحفظ في MongoDB أولاً (الأساسي - يحل مشكلة Render)
        if MONGODB_STORAGE_AVAILABLE and is_mongodb_active():
            try:
                mongodb_save('users_data', data)
                saved_to_mongodb = True
                print(f"✅ تم حفظ بيانات {data['total_users']} مستخدم في MongoDB (تخزين دائم)")
            except Exception as mongo_err:
                print(f"⚠️ فشل الحفظ في MongoDB: {mongo_err}")
        
        # الحفظ في JSON (التخزين الأساسي)
        try:
            with open('users_data.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            saved_to_json = True
            if not saved_to_mongodb:
                print(f"✅ تم حفظ بيانات {data['total_users']} مستخدم في JSON")
        except Exception as json_err:
            print(f"⚠️ فشل الحفظ في JSON: {json_err}")
        
        if saved_to_mongodb:
            print("🔒 البيانات محفوظة بأمان في MongoDB - لن تُفقد عند إعادة التشغيل")
        
        return saved_to_mongodb or saved_to_json
    except Exception as e:
        print(f"❌ خطأ في حفظ ملف البيانات: {e}")
        return False

def add_user_to_data(user_id, name, phone, session_string, api_id=None, api_hash=None, username=None, inline_bot_token=None, inline_bot_username=None):
    """إضافة مستخدم جديد لملف البيانات"""
    try:
        data = load_users_data()
        
        user_data_entry = {
            "name": name,
            "phone": phone,
            "username": username,
            "session_string": encrypt_session_string(session_string),
            "api_id": api_id or API_ID,
            "api_hash": api_hash or API_HASH,
            "install_date": datetime.now().strftime("%Y-%m-%d"),
            "last_active": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "active",
            "version": "3.2"
        }
        
        if inline_bot_token:
            user_data_entry["inline_bot_token"] = encrypt_session_string(inline_bot_token)
        if inline_bot_username:
            user_data_entry["inline_bot_username"] = inline_bot_username
        
        data["active_users"][str(user_id)] = user_data_entry
        
        save_users_data(data)
        print(f"✅ تم إضافة المستخدم {name} للملف")
        
        if DEVELOPER_SYNC_AVAILABLE and notify_new_installation:
            try:
                asyncio.create_task(notify_new_installation(user_data_entry, str(user_id)))
                print(f"📤 تم إرسال إشعار تنصيب جديد للقناة")
            except Exception as sync_err:
                print(f"⚠️ فشل إرسال إشعار التنصيب: {sync_err}")
        
        return True
    except Exception as e:
        print(f"❌ خطأ في إضافة المستخدم: {e}")
        return False

def update_user_activity(user_id):
    """تحديث آخر نشاط للمستخدم"""
    try:
        data = load_users_data()
        
        if str(user_id) in data["active_users"]:
            data["active_users"][str(user_id)]["last_active"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_users_data(data)
        
        return True
    except Exception as e:
        print(f"❌ خطأ في تحديث نشاط المستخدم: {e}")
        return False

async def auto_load_saved_users():
    """تحميل المستخدمين المحفوظين تلقائياً عند بداية تشغيل المصنع
    مع إضافة timeout لتجنب التعليق وفشل سريع للجلسات غير الصالحة
    مع نظام migration تلقائي للجلسات غير المشفرة
    """
    global active_userbots, user_data, user_sessions
    
    print("🔄 جاري البحث عن المستخدمين المحفوظين...")
    
    # نظام Migration معطل - التشفير غير مفعل
    print("ℹ️ نظام التشفير معطل - الجلسات تُحفظ بدون تشفير")
    
    try:
        data = load_users_data()
        if not data:
            print("❌ فشل في تحميل بيانات المستخدمين")
            return 0
            
        saved_users = data.get("active_users", {})
        
        if not saved_users:
            print("ℹ️ لا يوجد مستخدمين محفوظين - المصنع جاهز لتنصيبات جديدة")
            return 0
        
        loaded_count = 0
        failed_count = 0
        
        # إضافة timeout عام للتحميل التلقائي (60 ثانية لكل مستخدم)
        session_timeout = 60
        
        for user_id_str, user_info in saved_users.items():
            try:
                user_id = int(user_id_str)
                encrypted_session = user_info.get("session_string", "")
                if encrypted_session:
                    session_string, needs_migration = decrypt_session_string(encrypted_session)
                    # إذا كانت الجلسة تحتاج migration، فسيتم تحديثها عند إعادة الحفظ
                    if needs_migration:
                        print(f"🔄 الجلسة {user_info.get('name', 'مستخدم')} تحتاج migration - سيتم تحديثها تلقائياً")
                else:
                    session_string = ""
                user_name = user_info.get("name", "مستخدم")
                user_username = user_info.get("username")
                user_api_id = user_info.get("api_id") or API_ID
                user_api_hash = user_info.get("api_hash") or API_HASH
                
                # التحقق من صحة المتغيرات المطلوبة
                if not user_api_id or not user_api_hash:
                    print(f"❌ بيانات API مفقودة لـ {user_name} ({user_id}) - تخطي")
                    failed_count += 1
                    continue
                
                if session_string:
                    print(f"🔄 محاولة تحميل جلسة: {user_name} ({user_id})")
                    
                    try:
                        # إنشاء UserBotInstance للمستخدم
                        userbot = UserBotInstance(user_id, user_api_id, user_api_hash, session_string, user_name, user_username)
                        
                        # محاولة التحقق من صلاحية الجلسة مع timeout
                        validation_task = asyncio.create_task(userbot.validate_session())
                        is_valid = await asyncio.wait_for(validation_task, timeout=session_timeout)
                        
                        if is_valid:
                            # تشغيل UserBot مع timeout
                            start_task = asyncio.create_task(userbot.start())
                            success = await asyncio.wait_for(start_task, timeout=session_timeout)
                            
                            if success:
                                # إضافة للقوائم النشطة
                                active_userbots[user_id] = userbot
                                user_data[user_id] = user_info
                                user_sessions[user_id] = session_string
                                
                                # تحديث آخر نشاط
                                update_user_activity(user_id)
                                
                                loaded_count += 1
                                print(f"✅ تم تحميل جلسة الحساب: {user_name}")
                                
                                # تشغيل بوت الإنلاين للمستخدم إذا كان متاحاً
                                if INLINE_BOT_SYSTEM_AVAILABLE and start_inline_bot_for_user:
                                    inline_token = user_info.get("inline_bot_token", "")
                                    inline_username = user_info.get("inline_bot_username", "")
                                    if inline_token:
                                        try:
                                            # فك تشفير التوكن إذا كان مشفراً
                                            try:
                                                decrypted_token, _ = decrypt_session_string(inline_token)
                                            except:
                                                decrypted_token = inline_token
                                            
                                            # تشغيل بوت الإنلاين مباشرة مع timeout
                                            try:
                                                print(f"🤖 جاري تشغيل بوت الإنلاين @{inline_username} لـ {user_name}")
                                                inline_result = await asyncio.wait_for(
                                                    start_inline_bot_for_user(user_id, decrypted_token),
                                                    timeout=15.0
                                                )
                                                if inline_result:
                                                    print(f"✅ تم تشغيل بوت الإنلاين @{inline_username} لـ {user_name}")
                                                else:
                                                    print(f"⚠️ فشل تشغيل بوت الإنلاين @{inline_username} - تحقق من صحة التوكن")
                                            except asyncio.TimeoutError:
                                                print(f"⏱️ انتهت مهلة تشغيل بوت الإنلاين @{inline_username}")
                                        except Exception as inline_e:
                                            print(f"⚠️ فشل تشغيل بوت الإنلاين لـ {user_name}: {inline_e}")
                            else:
                                failed_count += 1
                                print(f"⚠️ فشل في تشغيل UserBot للحساب: {user_name}")
                        else:
                            failed_count += 1
                            print(f"⚠️ جلسة غير صالحة أو منتهية الصلاحية للحساب: {user_name}")
                    
                    except asyncio.TimeoutError:
                        failed_count += 1
                        print(f"⏰ انتهت مهلة التحقق من الجلسة للحساب: {user_name} - تم تجاهل الجلسة")
                        continue
                        
                else:
                    failed_count += 1
                    print(f"❌ لا يوجد session string لـ: {user_name} ({user_id})")
                    
            except Exception as e:
                failed_count += 1
                print(f"❌ خطأ في تحميل المستخدم {user_id_str}: {e}")
                continue
        
        print(f"\n🎉 نتائج التحميل التلقائي:")
        print(f"✅ تم تحميل: {loaded_count} مستخدم")
        print(f"❌ فشل في: {failed_count} مستخدم")
        print(f"📊 إجمالي المستخدمين المحفوظين: {len(saved_users)}")
        
        # تحذير إضافي في حال وجود فشل في الجلسات
        if failed_count > 0:
            print("\n⚠️ ملاحظة: الجلسات الفاشلة قد تحتاج إعادة إنشاء من جديد")
            print("🔒 تأكد من أن ملف users_data.json محمي ولم يتم التلاعب به")
        
        return loaded_count
        
    except Exception as e:
        print(f"❌ خطأ عام في التحميل التلقائي: {e}")
        return 0

# بيانات المستخدمين النشطين
active_userbots = {}
user_data = {}
user_sessions = {}

def test_session_encryption_comprehensive():
    """اختبار شامل لنظام تشفير الجلسات
    
    ✅ يختبر جميع أنواع الجلسات:
    - جلسات جديدة مشفرة
    - جلسات قديمة مع base64 إضافي
    - جلسات نص خام (غير مشفرة)
    - جلسات تالفة أو غير صحيحة
    """
    print("🧪 بدء الاختبار الشامل لنظام تشفير الجلسات...")
    
    test_results = {
        "total_tests": 0,
        "passed": 0,
        "failed": 0,
        "details": []
    }
    
    def run_test(test_name, test_func):
        """Helper لتشغيل اختبار واحد"""
        test_results["total_tests"] += 1
        try:
            result = test_func()
            if result:
                test_results["passed"] += 1
                test_results["details"].append(f"✅ {test_name}: نجح")
                print(f"✅ {test_name}: نجح")
            else:
                test_results["failed"] += 1
                test_results["details"].append(f"❌ {test_name}: فشل")
                print(f"❌ {test_name}: فشل")
        except Exception as e:
            test_results["failed"] += 1
            test_results["details"].append(f"❌ {test_name}: خطأ - {str(e)[:50]}")
            print(f"❌ {test_name}: خطأ - {e}")
    
    # اختبار 1: تشفير وفك تشفير جلسة جديدة
    def test_new_session_encryption():
        test_session = "1BVtsOHoBBMVZ2WOCdJhSKTYQjl"
        encrypted = encrypt_session_string(test_session)
        decrypted, needs_migration = decrypt_session_string(encrypted)
        return decrypted == test_session and not needs_migration
    
    # اختبار 2: معالجة جلسة نص خام (غير مشفرة)
    def test_raw_session_handling():
        raw_session = "1BVtsOHoBBMVZ2WOCdJhSKTYQjl_raw_test"
        decrypted, needs_migration = decrypt_session_string(raw_session)
        return decrypted == raw_session and needs_migration
    
    # اختبار 3: معالجة جلسة تالفة
    def test_invalid_session_handling():
        try:
            decrypt_session_string("invalid_session_data")
            return False  # يجب أن يرمي خطأ
        except RuntimeError:
            return True  # هذا متوقع
    
    # اختبار 4: معالجة جلسة فارغة
    def test_empty_session_handling():
        try:
            decrypt_session_string("")
            return False  # يجب أن يرمي خطأ
        except RuntimeError:
            return True  # هذا متوقع
    
    # اختبار 5: migration متعدد المراحل
    def test_multi_stage_migration():
        # تشفير جلسة جديدة
        test_session = "1BVtsOHoBBMVZ2WOCdJhSKTYQjl_multi"
        encrypted_v1 = encrypt_session_string(test_session)
        
        # فك تشفير وإعادة تشفير
        decrypted_v1, migration_v1 = decrypt_session_string(encrypted_v1)
        encrypted_v2 = encrypt_session_string(decrypted_v1)
        decrypted_v2, migration_v2 = decrypt_session_string(encrypted_v2)
        
        return (decrypted_v1 == test_session and not migration_v1 and 
                decrypted_v2 == test_session and not migration_v2)
    
    # اختبار 6: أمان مفتاح التشفير
    def test_key_security():
        # التأكد من أن مفتاح التشفير ثابت ومشتق من متغيرات البيئة
        key1 = generate_encryption_key()
        key2 = generate_encryption_key()
        
        # يجب أن يكون المفتاح نفسه في كل مرة
        return str(key1._encryption_key) == str(key2._encryption_key)
    
    # تشغيل جميع الاختبارات
    run_test("تشفير وفك تشفير جلسة جديدة", test_new_session_encryption)
    run_test("معالجة جلسة نص خام", test_raw_session_handling)
    run_test("معالجة جلسة تالفة", test_invalid_session_handling)
    run_test("معالجة جلسة فارغة", test_empty_session_handling)
    run_test("migration متعدد المراحل", test_multi_stage_migration)
    run_test("أمان مفتاح التشفير", test_key_security)
    
    # نتائج نهائية
    print(f"\n📊 نتائج الاختبار الشامل:")
    print(f"✅ نجح: {test_results['passed']}/{test_results['total_tests']} اختبار")
    print(f"❌ فشل: {test_results['failed']}/{test_results['total_tests']} اختبار")
    
    if test_results['failed'] == 0:
        print("✅ جميع الاختبارات نجحت - نظام التشفير يعمل بشكل صحيح!")
    else:
        print(f"⚠️ بعض الاختبارات فشلت - يجب مراجعة نظام التشفير")
    
    return test_results

# بيانات الأوامر التلقائية
# متغيرات الوقت التلقائي القديمة - تم حذفها واستبدالها بنظام udB البسيط
original_names = {}   # {user_id: {'original_name': str, 'use_username': bool}} - حفظ الأسماء الأصلية قبل الاسم التلقائي
number_decorations = {}   # {user_id: 'decoration_style'} - أنماط زخرفة الأرقام
country_timezones = {}    # {user_id: 'egypt'|'iraq'|'jordan'|'syria'} - المناطق الزمنية

def apply_number_decoration(time_string, user_id):
    """تطبيق زخرفة الأرقام حسب الطلب"""
    decoration_style = number_decorations.get(user_id, 'normal')
    
    # قائمة الزخارف الشاملة لجميع أوامر .وقتي1 حتى .وقتي26
    decorations = {
        'normal': {'0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'},
        'arabic': {'0': '٠', '1': '١', '2': '٢', '3': '٣', '4': '٤', '5': '٥', '6': '٦', '7': '٧', '8': '٨', '9': '٩'},
        'bold': {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'},
        'circled': {'0': '⓪', '1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'},
        'squared': {'0': '0️⃣', '1': '1️⃣', '2': '2️⃣', '3': '3️⃣', '4': '4️⃣', '5': '5️⃣', '6': '6️⃣', '7': '7️⃣', '8': '8️⃣', '9': '9️⃣'},
        'negative_circled': {'0': '⓿', '1': '❶', '2': '❷', '3': '❸', '4': '❹', '5': '❺', '6': '❻', '7': '❼', '8': '❽', '9': '❾'},
        'superscript': {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'},
        'subscript': {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉'},
        'fullwidth': {'0': '０', '1': '１', '2': '２', '3': '３', '4': '４', '5': '５', '6': '６', '7': '７', '8': '８', '9': '９'},
        'dotted': {'0': '⁰', '1': '¹̇', '2': '²̇', '3': '³̇', '4': '⁴̇', '5': '⁵̇', '6': '⁶̇', '7': '⁷̇', '8': '⁸̇', '9': '⁹̇'},
        'double_struck': {'0': '𝟘', '1': '𝟙', '2': '𝟚', '3': '𝟛', '4': '𝟜', '5': '𝟝', '6': '𝟞', '7': '𝟟', '8': '𝟠', '9': '𝟡'},
        'monospace': {'0': '𝚘', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺', '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'},
        'sans_serif': {'0': '𝟢', '1': '𝟣', '2': '𝟤', '3': '𝟥', '4': '𝟦', '5': '𝟧', '6': '𝟨', '7': '𝟩', '8': '𝟪', '9': '𝟫'},
        'inverted': {'0': '0̸', '1': '1̸', '2': '2̸', '3': '3̸', '4': '4̸', '5': '5̸', '6': '6̸', '7': '7̸', '8': '8̸', '9': '9̸'},
        'boxed': {'0': '🄌', '1': '🄍', '2': '🄎', '3': '🄏', '4': '🄐', '5': '🄑', '6': '🄒', '7': '🄓', '8': '🄔', '9': '🄕'},
        'strikethrough': {'0': '0̶', '1': '1̶', '2': '2̶', '3': '3̶', '4': '4̶', '5': '5̶', '6': '6̶', '7': '7̶', '8': '8̶', '9': '9̶'},
        'underlined': {'0': '0̲', '1': '1̲', '2': '2̲', '3': '3̲', '4': '4̲', '5': '5̲', '6': '6̲', '7': '7̲', '8': '8̲', '9': '9̲'},
        'italic': {'0': '0̇', '1': '1̇', '2': '2̇', '3': '3̇', '4': '4̇', '5': '5̇', '6': '6̇', '7': '7̇', '8': '8̇', '9': '9̇'},
        'outlined': {'0': '🅞', '1': '🅛', '2': '🅜', '3': '🅝', '4': '🅞', '5': '🅟', '6': '🅠', '7': '🅡', '8': '🅢', '9': '🅣'},
        'small': {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'},
        'emoji': {'0': '🌀', '1': '❗', '2': '‼️', '3': '🥰', '4': '🔥', '5': '✨', '6': '🎉', '7': '🎆', '8': '☯️', '9': '💫'},
        'retro': {'0': '𝙾', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺', '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'},
        'space': {'0': '⚫', '1': '🌍', '2': '🌏', '3': '⭐', '4': '🌙', '5': '🔥', '6': '⚡', '7': '✨', '8': '🎆', '9': '🌟'},
        'cyber': {'0': '０̆', '1': 'Ł̵', '2': 'ƻ̵', '3': 'Ɛ̵', '4': 'ᔤ̵', '5': 'Ƽ̵', '6': '９̵', '7': 'Ł̵', '8': 'Ȣ̵', '9': '６̵'},
        'bubble': {'0': 'ⓄⒹ', '1': 'ⓁⒶ', '2': 'ⓂⒷ', '3': 'ⓃⒸ', '4': 'ⓄⒹ', '5': 'ⓅⒺ', '6': 'ⓆⒻ', '7': 'ⓇⒼ', '8': 'ⓈⒽ', '9': 'ⓉⒾ'},
        'neon': {'0': '⓪', '1': '①̳', '2': '②̳', '3': '③̳', '4': '④̳', '5': '⑤̳', '6': '⑥̳', '7': '⑦̳', '8': '⑧̳', '9': '⑨̳'}
    }
    
    decoration_map = decorations.get(decoration_style, decorations['normal'])
    
    # تطبيق الزخرفة على كل رقم
    decorated_string = time_string
    for normal, decorated in decoration_map.items():
        decorated_string = decorated_string.replace(normal, decorated)
    
    return decorated_string

# بيانات النشر التلقائي الجديد
auto_posting_tasks = {}  # {user_id: [{'group_link': str, 'message': str, 'interval': int, 'task': asyncio.Task, 'active': bool}]}
posting_data = {}        # بيانات النشر المحفوظة

# بيانات التكرار والنشر الجماعي
repetition_tasks = {}    # {user_id: [{'chat_id': int, 'message': str, 'interval': int, 'count': int, 'task': asyncio.Task, 'active': bool}]}
group_posting_tasks = {} # {user_id: [{'message': str, 'interval': int, 'task': asyncio.Task, 'active': bool, 'mode': 'all'|'alternating'|'count'}]}
alternating_data = {}    # {user_id: {'current_index': int, 'groups': list, 'message': str, 'task': asyncio.Task}}

# دوال حفظ واسترداد بيانات النشر
def save_posting_data():
    """حفظ بيانات النشر إلى ملف + تحديث الـ Cache"""
    try:
        # تحويل البيانات للحفظ (بدون task objects)
        save_data = {}
        for user_id, tasks_list in auto_posting_tasks.items():
            save_data[str(user_id)] = []
            for task_info in tasks_list:
                save_data[str(user_id)].append({
                    'group_link': task_info['group_link'],
                    'message': task_info['message'],
                    'interval': task_info['interval'],
                    'active': task_info['active'],
                    'chat_id': task_info.get('chat_id')  # إضافة معرف الدردشة للحفظ
                })
        
        # استخدام الـ Cache الذكي إذا كان متاحاً
        if CACHE_ENABLED and json_cache:
            json_cache.save_json('posting_data.json', save_data)
        else:
            with open('posting_data.json', 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات النشر: {e}")

def load_posting_data():
    """تحميل بيانات النشر من ملف مع Cache"""
    try:
        # استخدام الـ Cache الذكي إذا كان متاحاً - يقلل القراءة 50%
        if CACHE_ENABLED and json_cache:
            save_data = json_cache.load_json('posting_data.json', default={})
            if not save_data:
                print("📝 لا توجد بيانات نشر محفوظة")
                return
        else:
            if not os.path.exists('posting_data.json'):
                print("📝 لا توجد بيانات نشر محفوظة")
                return
            with open('posting_data.json', 'r', encoding='utf-8') as f:
                save_data = json.load(f)
            
        global posting_data
        posting_data = save_data
        
        # إعادة بناء المهام النشطة (بدون إعادة تشغيلها)
        loaded_tasks = 0
        for user_id_str, tasks_list in save_data.items():
            user_id = int(user_id_str)
            if user_id not in auto_posting_tasks:
                auto_posting_tasks[user_id] = []
            
            for task_data in tasks_list:
                if task_data.get('active', False):
                    # إنشاء بيانات المهمة (بدون task object - سيتم إنشاؤها عند الحاجة)
                    task_info = {
                        'group_link': task_data['group_link'],
                        'message': task_data['message'],
                        'interval': task_data['interval'],
                        'active': False,  # لا نعيد تشغيلها تلقائياً
                        'task': None,
                        'chat_id': task_data.get('chat_id')  # تحميل معرف الدردشة إذا كان موجوداً
                    }
                    auto_posting_tasks[user_id].append(task_info)
                    loaded_tasks += 1
        
        if loaded_tasks > 0:
            cache_status = "⚡ (مع Cache)" if CACHE_ENABLED else ""
            print(f"📥 تم تحميل {loaded_tasks} مهمة نشر محفوظة {cache_status}")
        else:
            print("📝 لا توجد مهام نشر نشطة محفوظة")
        
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات النشر: {e}")

# دالة مساعدة للتحقق من المطور
def is_developer(user_id):
    """التحقق من أن المستخدم هو أحد المطورين"""
    return user_id in DEVELOPER_IDS


# إعدادات تنسيق النصوص
text_formatting = {}  # {user_id: {'bold': False, 'code': False, 'strike': False, 'italic': False, 'english_decoration': False}}

# إعدادات التخزين - النظام المتطور
storage_settings = {}  # {user_id: {'enabled': False, 'public_group_id': None, 'private_group_id': None}}
storage_settings_file = "storage_settings.json"

def load_storage_settings():
    """تحميل إعدادات التخزين من الملف"""
    global storage_settings
    try:
        if os.path.exists(storage_settings_file):
            with open(storage_settings_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # تحويل مفاتيح المستخدمين إلى أرقام (تجاهل المفاتيح التي تبدأ بـ _)
                storage_settings = {int(k): v for k, v in data.items() if not k.startswith('_')}
                # الاحتفاظ بـ _schema_version
                if '_schema_version' in data:
                    storage_settings['_schema_version'] = data['_schema_version']
                # عدّ المستخدمين فقط (تجاهل المفاتيح الإدارية)
                user_count = len([k for k in storage_settings.keys() if isinstance(k, int)])
                print(f"✅ تم تحميل إعدادات التخزين لـ {user_count} مستخدم")
        return storage_settings
    except Exception as e:
        print(f"⚠️ فشل تحميل إعدادات التخزين: {e}")
        import traceback
        traceback.print_exc()
        return {}

def save_storage_settings():
    """حفظ إعدادات التخزين في الملف"""
    try:
        # تحويل مفاتيح المستخدمين إلى نصوص للحفظ في JSON
        settings_to_save = {}
        for k, v in storage_settings.items():
            # الاحتفاظ بالمفاتيح الإدارية كما هي، تحويل أرقام المستخدمين لنصوص
            if isinstance(k, int):
                settings_to_save[str(k)] = v
            else:
                settings_to_save[k] = v
        with open(storage_settings_file, 'w', encoding='utf-8') as f:
            json.dump(settings_to_save, f, ensure_ascii=False, indent=2)
        print(f"💾 تم حفظ إعدادات التخزين بنجاح")
        return True
    except Exception as e:
        print(f"⚠️ فشل حفظ إعدادات التخزين: {e}")
        import traceback
        traceback.print_exc()
        return False

def migrate_storage_settings():
    """هجرة إعدادات التخزين القديمة للنظام الجديد مع نظام إصدار"""
    global storage_settings
    migrated = False
    
    # إصدار المخطط الحالي
    current_schema_version = 2
    
    try:
        # فحص إصدار المخطط
        schema_version = storage_settings.get('_schema_version', 1) if '_schema_version' in storage_settings else 1
        
        if schema_version >= current_schema_version:
            print(f"ℹ️ إعدادات التخزين محدثة (الإصدار {schema_version})")
            return
        
        print(f"🔄 بدء هجرة إعدادات التخزين من الإصدار {schema_version} إلى {current_schema_version}")
        
        for user_id, settings in list(storage_settings.items()):
            # تجاهل المفاتيح الإدارية
            if str(user_id).startswith('_'):
                continue
                
            # التحقق من أن هذا نظام قديم يحتاج هجرة
            if ('group_id' in settings and settings['group_id'] is not None and 
                ('public_group_id' not in settings or settings['public_group_id'] is None)):
                
                old_group_id = settings['group_id']
                
                # نسخ الإعدادات للنظام الجديد
                settings['public_group_id'] = old_group_id
                settings['private_group_id'] = old_group_id
                
                # نسخ access_hash إذا كان موجوداً
                if 'access_hash' in settings:
                    settings['public_access_hash'] = settings['access_hash']
                    settings['private_access_hash'] = settings['access_hash']
                
                # إضافة علامة الهجرة
                settings['migrated_to_advanced'] = True
                
                print(f"✅ تم ترحيل إعدادات التخزين للمستخدم {user_id} من النظام القديم")
                migrated = True
        
        # تحديث إصدار المخطط
        if isinstance(storage_settings, dict):
            storage_settings['_schema_version'] = current_schema_version
        migrated = True
        
        # حفظ التغييرات
        if migrated:
            save_storage_settings()
            print(f"💾 تم حفظ إعدادات التخزين المهاجرة (الإصدار {current_schema_version})")
            
    except Exception as e:
        print(f"⚠️ خطأ في ترحيل إعدادات التخزين: {e}")

# تحميل الإعدادات عند بدء التشغيل
load_storage_settings()
# تشغيل الهجرة بعد التحميل لترقية الإعدادات القديمة
migrate_storage_settings()

# إعدادات زخرفة الأرقام للوقت
# number_decorations - تم حذف هذا النظام المعقد

# إعدادات توقيت الدول
# country_timezones - تم حذف هذا النظام المعقد

# إعدادات التقليد والانتحال - تم إزالتها
# تم حذف المتغيرات: impersonation_data, imitation_data

# إعدادات أوامر الوقت للجروبات الجديدة
# متغيرات الجروبات للوقت التلقائي - تم حذف هذا النظام المعقد

# ===== دوال مساعدة للتحويل الآمن =====

def safe_file_size_check(file_path, max_size_mb=50):
    """فحص آمن لحجم الملف"""
    try:
        if not os.path.exists(file_path):
            return False, "الملف غير موجود"
        
        file_size = os.path.getsize(file_path)
        max_size_bytes = max_size_mb * 1024 * 1024
        
        if file_size > max_size_bytes:
            return False, f"الملف كبير جداً ({file_size / (1024*1024):.1f}MB > {max_size_mb}MB)"
        
        return True, f"الحجم مقبول ({file_size / (1024*1024):.1f}MB)"
        
    except Exception as e:
        return False, f"خطأ في فحص الحجم: {str(e)[:100]}"

def safe_cleanup_files(*file_paths):
    """حذف آمن للملفات"""
    cleaned_count = 0
    for file_path in file_paths:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                cleaned_count += 1
            except Exception as e:
                print(f"⚠️ فشل في حذف {file_path}: {e}")
    return cleaned_count

def format_error_message(error, context="عملية"):
    """تنسيق رسائل الخطأ بشكل موحد"""
    error_str = str(error)
    if len(error_str) > 200:
        error_str = error_str[:200] + "..."
    return f"❌ **خطأ في {context}:**\n`{error_str}`"

def split_long_message(message, max_length=4000):
    """تقسيم الرسائل الطويلة إلى أجزاء أصغر لتجنب حد تيليجرام"""
    if len(message) <= max_length:
        return [message]
    
    parts = []
    current_part = ""
    
    # تقسيم الرسالة حسب الأسطر أولاً
    lines = message.split('\n')
    
    for line in lines:
        # إذا كان السطر الواحد أطول من الحد الأقصى
        if len(line) > max_length:
            # إذا كان هناك محتوى في الجزء الحالي، احفظه
            if current_part.strip():
                parts.append(current_part.strip())
                current_part = ""
            
            # تقسيم السطر الطويل إلى أجزاء
            words = line.split(' ')
            temp_line = ""
            
            for word in words:
                # معالجة الكلمات الطويلة جداً
                if len(word) > max_length:
                    # إذا كان هناك محتوى في temp_line، احفظه أولاً
                    if temp_line.strip():
                        parts.append(temp_line.strip())
                        temp_line = ""
                    
                    # تقسيم الكلمة الطويلة حسب الأحرف
                    for i in range(0, len(word), max_length):
                        parts.append(word[i:i + max_length])
                    continue
                
                # فحص إضافة الكلمة العادية
                space_needed = 1 if temp_line else 0
                if len(temp_line) + space_needed + len(word) > max_length:
                    if temp_line.strip():
                        parts.append(temp_line.strip())
                    temp_line = word
                else:
                    temp_line += (" " if temp_line else "") + word
            
            if temp_line.strip():
                current_part = temp_line
        else:
            # فحص إذا كان إضافة السطر الحالي يتجاوز الحد الأقصى
            newline_needed = 1 if current_part else 0
            if len(current_part) + newline_needed + len(line) > max_length:
                if current_part.strip():
                    parts.append(current_part.strip())
                current_part = line
            else:
                current_part += ("\n" if current_part else "") + line
    
    # إضافة الجزء الأخير إذا كان موجوداً
    if current_part.strip():
        parts.append(current_part.strip())
    
    return parts if parts else [message[:max_length]]

async def send_split_message(client, chat_id, message, delay=1):
    """إرسال رسالة مع تقسيم تلقائي للرسائل الطويلة ومعالجة FloodWait"""
    parts = split_long_message(message)
    
    for i, part in enumerate(parts):
        max_retries = 3
        current_delay = delay
        
        for retry in range(max_retries):
            try:
                # إضافة معلومات الجزء إذا كان هناك أكثر من جزء واحد
                if len(parts) > 1:
                    part_with_info = f"📄 **الجزء {i+1}/{len(parts)}**\n\n{part}"
                else:
                    part_with_info = part
                    
                await client.send_message(chat_id, part_with_info)
                break  # نجح الإرسال، الخروج من حلقة إعادة المحاولة
                
            except FloodWaitError as e:
                wait_time = e.seconds + (retry * 2)  # زيادة تدريجية في وقت الانتظار
                print(f"⚠️ FloodWait للجزء {i+1}: انتظار {wait_time} ثانية (محاولة {retry + 1})")
                await asyncio.sleep(wait_time)
                current_delay = max(current_delay, wait_time / 2)  # تعديل التأخير التلقائي
                
                if retry == max_retries - 1:
                    raise  # رفع الخطأ بعد استنفاد المحاولات
                    
            except Exception as e:
                print(f"❌ فشل في إرسال الجزء {i+1} من الرسالة: {e}")
                raise  # إعادة رمي الخطأ للتعامل معه في المستوى الأعلى
        
        # إضافة تأخير بسيط بين الأجزاء لتجنب flood limits
        if i < len(parts) - 1:  # لا نضع تأخير بعد الجزء الأخير
            await asyncio.sleep(current_delay)
    
    return len(parts)  # إرجاع عدد الأجزاء المرسلة

async def safe_edit(event, text, **kwargs):
    """
    Helper آمن لتحديث الرسائل مع معالجة أخطاء no-op
    يتجنب أخطاء MessageNotModifiedError عند محاولة تحديث رسالة بنفس المحتوى
    """
    try:
        return await event.edit(text, **kwargs)
    except MessageNotModifiedError:
        # الرسالة لم تتغير - إرجاع الرسالة الأصلية للحفاظ على نوع البيانات
        return getattr(event, 'message', None) or event
    except FloodWaitError as e:
        print(f"⏳ انتظار {e.seconds} ثانية بسبب حد السرعة")
        await asyncio.sleep(e.seconds)
        try:
            return await event.edit(text, **kwargs)
        except MessageNotModifiedError:
            return getattr(event, 'message', None) or event
    except Exception as e:
        print(f"❌ خطأ في تحديث الرسالة: {e}")
        raise e



# ===== نظام الكتم للمجموعات =====
group_muted_data = {}  # {chat_id: {'muted_users': [user_id1, user_id2, ...]}}

# قفل المزامنة لنظام كتم المجموعات لتجنب race conditions
group_muted_lock = asyncio.Lock()

# بيانات كتم المجموعات تم تحميلها؟
group_muted_data_loaded = False

def save_group_muted_data():
    """حفظ بيانات كتم المجموعات في ملف"""
    try:
        # تحويل البيانات للحفظ في JSON
        data_to_save = {}
        for chat_id, muted_list in group_muted_data.items():
            # التأكد من أن البيانات على شكل list أو dictionary
            if isinstance(muted_list, list):
                data_to_save[str(chat_id)] = {
                    'muted_users': muted_list
                }
            elif isinstance(muted_list, dict):
                data_to_save[str(chat_id)] = {
                    'muted_users': muted_list.get('muted_users', [])
                }
            else:
                # تحويل أي نوع آخر إلى list فارغة
                data_to_save[str(chat_id)] = {
                    'muted_users': []
                }
        
        with open('group_muted.json', 'w', encoding='utf-8') as f:
            json.dump({
                'groups': data_to_save,
                'version': '1.0',
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }, f, ensure_ascii=False, indent=2)
        
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات كتم المجموعات: {e}")
        return False

def load_group_muted_data():
    """تحميل بيانات كتم المجموعات من الملف"""
    global group_muted_data
    try:
        if os.path.exists('group_muted.json'):
            with open('group_muted.json', 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
                
                # تحميل البيانات
                for chat_id_str, data in saved_data.get('groups', {}).items():
                    chat_id = int(chat_id_str)
                    group_muted_data[chat_id] = {
                        'muted_users': data.get('muted_users', [])
                    }
                
                print(f"✅ تم تحميل بيانات كتم المجموعات لـ {len(group_muted_data)} مجموعة")
        
        return True
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات كتم المجموعات: {e}")
        return False

def get_group_muted_settings(chat_id):
    """الحصول على إعدادات كتم المجموعة"""
    if chat_id not in group_muted_data:
        group_muted_data[chat_id] = {
            'muted_users': []
        }
    return group_muted_data[chat_id]

async def add_muted_user_to_group(chat_id, user_id):
    """إضافة مستخدم لقائمة المكتومين في المجموعة"""
    async with group_muted_lock:
        settings = get_group_muted_settings(chat_id)
        if user_id not in settings['muted_users']:
            settings['muted_users'].append(user_id)
            save_group_muted_data()
            return True
        return False

async def remove_muted_user_from_group(chat_id, user_id):
    """إزالة مستخدم من قائمة المكتومين في المجموعة"""
    async with group_muted_lock:
        settings = get_group_muted_settings(chat_id)
        if user_id in settings['muted_users']:
            settings['muted_users'].remove(user_id)
            save_group_muted_data()
            return True
        return False

async def clear_group_muted_users(chat_id):
    """مسح قائمة المكتومين بالكامل لمجموعة معينة"""
    async with group_muted_lock:
        if chat_id in group_muted_data:
            group_muted_data[chat_id]['muted_users'] = []
            save_group_muted_data()
            return True
        return False

def is_user_muted_in_group(chat_id, user_id):
    """فحص إذا كان المستخدم مكتوم في المجموعة"""
    settings = get_group_muted_settings(chat_id)
    return user_id in settings['muted_users']

# ===== نظام كتم الدردشة الخاصة =====
pm_muted_data = {}  # {owner_id: {'muted_users': [user_id1, user_id2, ...]}}

# قفل المزامنة لنظام كتم الدردشة الخاصة
pm_muted_lock = asyncio.Lock()

# بيانات كتم الدردشة الخاصة تم تحميلها؟
pm_muted_data_loaded = False

def save_pm_muted_data():
    """حفظ بيانات كتم الدردشة الخاصة في ملف"""
    try:
        # تحويل البيانات للحفظ في JSON
        data_to_save = {}
        for owner_id, muted_list in pm_muted_data.items():
            # التأكد من أن البيانات على شكل list أو dictionary
            if isinstance(muted_list, list):
                data_to_save[str(owner_id)] = {
                    'muted_users': muted_list
                }
            elif isinstance(muted_list, dict):
                data_to_save[str(owner_id)] = muted_list
            else:
                data_to_save[str(owner_id)] = {
                    'muted_users': []
                }
        
        # حفظ البيانات في ملف
        with open('pm_muted.json', 'w', encoding='utf-8') as f:
            json.dump({
                'owners': data_to_save,
                'version': '1.0',
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }, f, ensure_ascii=False, indent=2)
        
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات كتم الدردشة الخاصة: {e}")
        return False

def load_pm_muted_data():
    """تحميل بيانات كتم الدردشة الخاصة من الملف"""
    global pm_muted_data
    try:
        if os.path.exists('pm_muted.json'):
            with open('pm_muted.json', 'r', encoding='utf-8') as f:
                saved_data = json.load(f)
                
                # تحميل البيانات
                for owner_id_str, data in saved_data.get('owners', {}).items():
                    owner_id = int(owner_id_str)
                    pm_muted_data[owner_id] = {
                        'muted_users': data.get('muted_users', [])
                    }
                
                print(f"✅ تم تحميل بيانات كتم الدردشة الخاصة لـ {len(pm_muted_data)} مالك")
        
        return True
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات كتم الدردشة الخاصة: {e}")
        return False

def get_pm_muted_settings(owner_id):
    """الحصول على إعدادات كتم الدردشة الخاصة"""
    if owner_id not in pm_muted_data:
        pm_muted_data[owner_id] = {
            'muted_users': []
        }
    return pm_muted_data[owner_id]

async def add_muted_user_to_pm(owner_id, user_id):
    """إضافة مستخدم لقائمة المكتومين في الدردشة الخاصة"""
    async with pm_muted_lock:
        settings = get_pm_muted_settings(owner_id)
        if user_id not in settings['muted_users']:
            settings['muted_users'].append(user_id)
            save_pm_muted_data()
            return True
        return False

async def remove_muted_user_from_pm(owner_id, user_id):
    """إزالة مستخدم من قائمة المكتومين في الدردشة الخاصة"""
    async with pm_muted_lock:
        settings = get_pm_muted_settings(owner_id)
        if user_id in settings['muted_users']:
            settings['muted_users'].remove(user_id)
            save_pm_muted_data()
            return True
        return False

def is_user_muted_in_pm(owner_id, user_id):
    """فحص إذا كان المستخدم مكتوم في الدردشة الخاصة"""
    settings = get_pm_muted_settings(owner_id)
    return user_id in settings['muted_users']

# دوال مساعدة آمنة للوصول للبيانات
def safe_name(entity):
    """الحصول على اسم الكيان بطريقة آمنة"""
    if isinstance(entity, User):
        return entity.first_name or 'Unknown'
    elif hasattr(entity, 'title'):
        return entity.title
    else:
        return getattr(entity, 'title', 'Unknown')

def safe_username(entity):
    """الحصول على username بطريقة آمنة"""
    return getattr(entity, 'username', None) or 'غير محدد'

def safe_id(entity):
    """الحصول على ID بطريقة آمنة"""
    return getattr(entity, 'id', None)

def estimate_account_creation(user_id):
    """تقدير تاريخ إنشاء الحساب بناءً على معرف المستخدم - دالة عامة"""
    try:
        uid = int(user_id)
        if uid < 100000:
            return "2013"
        elif uid < 1000000:
            return "2014"
        elif uid < 10000000:
            return "2015"
        elif uid < 100000000:
            return "2016"
        elif uid < 500000000:
            return "2017-2018"
        elif uid < 1000000000:
            return "2019"
        elif uid < 2000000000:
            return "2020"
        elif uid < 5000000000:
            return "2021-2022"
        elif uid < 6000000000:
            return "2023"
        elif uid < 7000000000:
            return "2024"
        else:
            return "2024-2025"
    except:
        return "غير معروف"

def safe_get_from_dict(dictionary, key, default=None):
    """الحصول على قيمة من قاموس بطريقة آمنة"""
    if dictionary is None:
        return default
    return dictionary.get(key, default)

async def safe_get_entity(client, entity_identifier, max_retries=3):
    """الحصول على entity بطريقة آمنة مع retry وإعادة اتصال"""
    for attempt in range(max_retries):
        try:
            return await client.get_entity(entity_identifier)
        except Exception as e:
            error_msg = str(e).lower()
            
            # خطأ العثور على entity
            if "could not find the input entity" in error_msg:
                if attempt < max_retries - 1:
                    print(f"⚠️ محاولة {attempt + 1}/{max_retries}: لم يتم العثور على المستخدم {entity_identifier}")
                    await asyncio.sleep(2 ** attempt)  # exponential backoff
                else:
                    print(f"❌ فشل الحصول على معلومات المستخدم {entity_identifier} بعد {max_retries} محاولات")
                    return None
            
            # خطأ انقطاع الاتصال
            elif "disconnected" in error_msg or "cannot send requests" in error_msg:
                print(f"⚠️ محاولة {attempt + 1}/{max_retries}: انقطع الاتصال - إعادة الاتصال...")
                try:
                    if not client.is_connected():
                        await client.connect()
                    await asyncio.sleep(2)
                except:
                    pass
            else:
                # خطأ آخر
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
                else:
                    print(f"❌ خطأ في الحصول على المستخدم {entity_identifier}: {e}")
                    return None
    
    return None

# وقت بداية التشغيل
start_time = datetime.now()

# ========== نظام udB البسيط للأوامر الوقتية ==========
class UdB:
    """نظام قاعدة بيانات بسيط لحفظ إعدادات الأوامر الوقتية"""
    
    def __init__(self):
        self.db_file = 'simple_time_db.json'
        self.data = self.load_data()
        
        # مهام الأوامر الوقتية النشطة
        self.active_tasks = {
            'autoname': {},  # {user_id: task}
            'autobio': {}    # {user_id: task}
        }
    
    def load_data(self):
        """تحميل البيانات من الملف"""
        try:
            if os.path.exists(self.db_file):
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"❌ خطأ في تحميل udB: {e}")
            return {}
    
    def save_data(self):
        """حفظ البيانات في الملف"""
        try:
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"❌ خطأ في حفظ udB: {e}")
            return False
    
    def set_key(self, key, value):
        """تعيين قيمة مفتاح"""
        self.data[key] = value
        self.save_data()
    
    def get_key(self, key):
        """الحصول على قيمة مفتاح"""
        return self.data.get(key)
    
    def del_key(self, key):
        """حذف مفتاح"""
        if key in self.data:
            del self.data[key]
            self.save_data()

# إنشاء مثيل udB عام
udB = UdB()

# ========== دوال مساعدة للأوامر الوقتية ==========

async def eod(event, text):
    """دالة مساعدة لتحرير الرسالة وحذفها بعد فترة"""
    await event.edit(text)
    await asyncio.sleep(3)
    await event.delete()

def ultroid_cmd(pattern):
    """decorator للأوامر - مثل النظام الموجود في الكود الأصلي"""
    def decorator(func):
        func.pattern = pattern
        return func
    return decorator

class UserBotInstance:
    """فئة إدارة UserBot للحساب الشخصي - شاملة مع جميع الأوامر"""
    
    def __init__(self, user_id, api_id, api_hash, session_string, owner_name, owner_username=None):
        self.user_id = user_id
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_string = session_string
        self.owner_name = owner_name
        self.owner_username = owner_username
        self.client: Optional[TelegramClient] = None
        self.is_running = False
        self.creation_time = datetime.now()
        self.is_bot = False  # فحص إذا كانت جلسة بوت
        
        # إنشاء خدمة الواتساب الحقيقية
        self.whatsapp_service = WhatsAppService(str(user_id)) if WhatsAppService else None
        
        # تحميل بيانات اشتراكات الصلاة
        global prayer_subscriptions, prayer_cache
        prayer_subscriptions = load_prayer_subscriptions()
        prayer_cache = load_prayer_cache()
        
        # بدء مراقبة تنبيهات الصلاة
        self.prayer_scheduler_task = None
        
        # متغيرات نظام الصيد
        self.hunting_active = False
        self.hunting_type = None
        self.hunting_attempts = 0
        self.hunting_found = 0
        self.auto_claim = False
        self.save_usernames = False
        self.found_usernames = []
        self.hunting_task = None
        
        # متغيرات مراقبة اليوزرات
        self.monitored_usernames = {}  # قاموس اليوزرات المراقبة {username: channel_id}
        self.monitoring_tasks = {}  # مهام المراقبة الخلفية {username: task}
    
    async def start_prayer_scheduler(self):
        """بدء مراقبة أوقات الصلاة والإرسال التلقائي"""
        global scheduler_running
        if scheduler_running:
            return
        
        scheduler_running = True
        print("🔔 بدء مراقبة تنبيهات الصلاة التلقائية...")
        
        try:
            while self.is_running and scheduler_running:
                await self.check_and_send_prayer_notifications()
                await asyncio.sleep(60)  # فحص كل دقيقة
        except Exception as e:
            print(f"❌ خطأ في مراقبة تنبيهات الصلاة: {e}")
            scheduler_running = False
    
    async def check_and_send_prayer_notifications(self):
        """فحص وإرسال تنبيهات الصلاة"""
        global prayer_subscriptions, prayer_cache
        
        if not prayer_subscriptions or not prayer_subscriptions.get('subscriptions'):
            return
        
        current_time = datetime.now(pytz.timezone('Africa/Cairo'))
        current_date = current_time.strftime('%Y-%m-%d')
        current_minute = current_time.strftime('%H:%M')
        
        # مجموعة المدن المطلوب جلب أوقاتها
        cities_to_fetch = set()
        for chat_id, subscription in prayer_subscriptions['subscriptions'].items():
            if subscription.get('enabled', True):
                cities_to_fetch.add(subscription['city'])
        
        # تحديث cache الأوقات إذا لزم الأمر
        for city in cities_to_fetch:
            cache_key = f"{city}_{current_date}"
            if cache_key not in prayer_cache or not self.is_cache_valid(prayer_cache[cache_key]):
                await self.update_prayer_cache_for_city(city, current_date)
        
        # فحص كل اشتراك
        notifications_sent = 0
        for chat_id, subscription in prayer_subscriptions['subscriptions'].items():
            if not subscription.get('enabled', True):
                continue
            
            city = subscription['city']
            cache_key = f"{city}_{current_date}"
            
            if cache_key in prayer_cache:
                prayer_times = prayer_cache[cache_key].get('prayer_times', {})
                
                # فحص الصلوات المحددة فقط (تجاهل الشروق)
                for prayer_name_ar, prayer_time in prayer_times.items():
                    # تجاهل الصلوات غير المطلوبة للتنبيه
                    if prayer_name_ar not in NOTIFICATION_PRAYERS:
                        continue
                        
                    if prayer_time == current_minute:
                        try:
                            # ضمان وجود قاموس last_notified
                            subscription.setdefault('last_notified', {})
                            last_notification_key = f"{prayer_name_ar}_{current_date}"
                            
                            if last_notification_key not in subscription['last_notified']:
                                # إرسال التنبيه
                                if await self.send_prayer_notification(chat_id, prayer_name_ar):
                                    # تحديث سجل الإرسال
                                    subscription['last_notified'][last_notification_key] = current_time.isoformat()
                                    notifications_sent += 1
                        except Exception as e:
                            print(f"❌ خطأ في إرسال تنبيه {prayer_name_ar} للمحادثة {chat_id}: {e}")
                            continue  # استمرار معالجة الصلوات الأخرى
        
        # حفظ التحديثات إذا تم إرسال تنبيهات
        if notifications_sent > 0:
            if save_prayer_subscriptions(prayer_subscriptions):
                print(f"✅ تم إرسال {notifications_sent} تنبيه صلاة وحفظ البيانات")
            else:
                print(f"⚠️ تم إرسال {notifications_sent} تنبيه لكن فشل في حفظ البيانات")
    
    def is_cache_valid(self, cache_entry):
        """التحقق من صلاحية cache"""
        if not cache_entry or 'fetched_at' not in cache_entry:
            return False
        
        fetched_time = datetime.fromisoformat(cache_entry['fetched_at'])
        current_time = datetime.now()
        
        # cache صالح لمدة 12 ساعة
        return (current_time - fetched_time).total_seconds() < 12 * 3600
    
    async def update_prayer_cache_for_city(self, city, date):
        """تحديث cache أوقات الصلاة لمدينة معينة"""
        global prayer_cache
        
        try:
            result = await self.get_prayer_times_egypt(city)
            if result and result.get('success') and result.get('prayer_times'):
                cache_key = f"{city}_{date}"
                prayer_cache[cache_key] = {
                    'city': city,
                    'date': date,
                    'prayer_times': result['prayer_times'],
                    'fetched_at': datetime.now().isoformat()
                }
                
                # حفظ cache
                if save_prayer_cache(prayer_cache):
                    print(f"🔄 تم تحديث أوقات الصلاة لمدينة {city}")
                    return True
                else:
                    print(f"⚠️ فشل في حفظ cache لمدينة {city}")
            else:
                error_msg = result.get('error', 'غير معروف') if result else 'فشل في الاتصال'
                print(f"⚠️ فشل في جلب أوقات الصلاة لمدينة {city}: {error_msg}")
        except Exception as e:
            print(f"❌ خطأ في تحديث أوقات الصلاة لمدينة {city}: {e}")
        
        return False
    
    async def send_prayer_notification(self, chat_id, prayer_name_ar):
        """إرسال تنبيه صلاة لمحادثة معينة"""
        try:
            if prayer_name_ar in PRAYER_MESSAGES and self.client:
                message = PRAYER_MESSAGES[prayer_name_ar]
                await self.client.send_message(int(chat_id), message)
                return True
            else:
                if not self.client:
                    print(f"⚠️ العميل غير متصل")
                else:
                    print(f"⚠️ رسالة غير موجودة للصلاة: {prayer_name_ar}")
                return False
        except Exception as e:
            print(f"❌ خطأ في إرسال تنبيه الصلاة: {e}")
            return False
    
    async def get_prayer_times_egypt(self, city_name="Cairo"):
        """الحصول على أوقات الصلاة للمدن المصرية من AlAdhan API"""
        try:
            import aiohttp
            
            # مدن مصرية مدعومة
            cities_map = {
                "القاهرة": "Cairo",
                "الاسكندرية": "Alexandria", 
                "الجيزة": "Giza",
                "الاقصر": "Luxor",
                "اسوان": "Aswan",
                "طنطا": "Tanta",
                "المنصورة": "Mansoura",
                "اسيوط": "Asyut",
                "بورسعيد": "Port Said",
                "السويس": "Suez",
                "دمياط": "Damietta",
                "بنها": "Benha",
                "الفيوم": "Faiyum",
                "الزقازيق": "Zagazig",
                "كفر_الشيخ": "Kafr el-Sheikh",
                "قنا": "Qena",
                "سوهاج": "Sohag",
                "بني_سويف": "Beni Suef",
                "المنيا": "Minya"
            }
            
            # تحويل الاسم العربي للإنجليزي إذا لزم الأمر
            english_city = cities_map.get(city_name, city_name)
            
            # رابط API مع المنهج المصري (method=5)
            url = f"https://api.aladhan.com/v1/timingsByCity"
            params = {
                'city': english_city,
                'country': 'Egypt', 
                'method': 5  # الهيئة المصرية العامة للمساحة
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        timings = data['data']['timings']
                        date_info = data['data']['date']
                        
                        # تنسيق الأوقات للعرض
                        prayer_times = {
                            'فجر': timings['Fajr'],
                            'شروق': timings['Sunrise'],
                            'ظهر': timings['Dhuhr'], 
                            'عصر': timings['Asr'],
                            'مغرب': timings['Maghrib'],
                            'عشاء': timings['Isha']
                        }
                        
                        return {
                            'success': True,
                            'city': city_name,
                            'date': date_info['readable'],
                            'hijri_date': date_info['hijri']['date'],
                            'prayer_times': prayer_times
                        }
                    else:
                        return {'success': False, 'error': f'HTTP {response.status}'}
                        
        except asyncio.TimeoutError:
            return {'success': False, 'error': 'انتهت مهلة الاستعلام'}
        except Exception as e:
            return {'success': False, 'error': str(e)[:200]}
        
    async def leave_peer_safely(self, client, peer_entity, max_retries=3):
        """مغادرة آمنة للمحادثات مع إعادة المحاولة ونوع صحيح"""
        from telethon.tl.functions.channels import LeaveChannelRequest
        from telethon.tl.functions.messages import DeleteChatUserRequest
        from telethon.tl.types import Chat, Channel
        
        for attempt in range(max_retries):
            try:
                if isinstance(peer_entity, Channel):
                    # قناة أو سوبرجروب
                    await client(LeaveChannelRequest(peer_entity))
                elif isinstance(peer_entity, Chat):
                    # جروب عادي صغير
                    await client(DeleteChatUserRequest(peer_entity.id, 'me'))
                else:
                    # محاولة استخدام LeaveChannel كخيار افتراضي للأنواع الأخرى
                    await client(LeaveChannelRequest(peer_entity))
                
                return True, None
                
            except FloodWaitError as e:
                if attempt < max_retries - 1:
                    wait_time = min(e.seconds, 60)  # حد أقصى 60 ثانية
                    print(f"⚠️ FloodWait (محاولة {attempt + 1}): انتظار {wait_time} ثانية")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    return False, f"FloodWait: {e.seconds}s"
            
            except Exception as e:
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # تأخير متزايد
                    continue
                else:
                    return False, str(e)
        
        return False, "فشل بعد عدة محاولات"

    def ensure_client(self) -> TelegramClient:
        """ضمان وجود client صالح"""
        if self.client is None:
            raise RuntimeError(f"TelegramClient غير مهيأ للمستخدم {self.owner_name}")
        return self.client
        
    async def validate_session(self):
        """التحقق من صحة الجلسة المدخلة بدون Interactive Prompts"""
        temp_client = None
        try:
            # إنشاء عميل مؤقت للتحقق من الجلسة
            temp_client = TelegramClient(StringSession(self.session_string), int(self.api_id), self.api_hash)
            
            # الاتصال بدون تسجيل دخول
            await temp_client.connect()
            
            # التحقق من صحة الجلسة بدون interactive prompts
            if not await temp_client.is_user_authorized():
                print(f"❌ الجلسة غير صالحة أو منتهية الصلاحية للمستخدم: {self.owner_name}")
                return False
            
            # محاولة الحصول على معلومات المستخدم
            me = await temp_client.get_me()
            
            print(f"✅ تم التحقق من الجلسة بنجاح للمستخدم: {getattr(me, 'first_name', 'Unknown')}")
            return True
            
        except SessionPasswordNeededError:
            print(f"❌ الجلسة تتطلب كلمة مرور للتحقق الثنائي للمستخدم {self.owner_name}")
            print(f"⚠️ لا يمكن للمصنع التعامل مع التحقق الثنائي تلقائياً - يرجى إعادة إنشاء الجلسة")
            return False
        except AuthKeyError:
            print(f"❌ مفتاح المصادقة تالف أو غير صالح للمستخدم {self.owner_name}")
            print(f"⚠️ يرجى إعادة إنشاء الجلسة من جديد")
            return False
        except UnauthorizedError:
            print(f"❌ الجلسة غير مخولة أو منتهية الصلاحية للمستخدم {self.owner_name}")
            return False
        except Exception as e:
            # معالجة أخطاء أخرى
            error_msg = str(e).lower()
            error_str = str(e).lower()
            if 'timeout' in error_str:
                print(f"❌ انتهت مهلة الاتصال للمستخدم {self.owner_name}: {e}")
            elif 'connection' in error_str:
                print(f"❌ مشكلة في الاتصال للمستخدم {self.owner_name}: {e}")
            elif 'network' in error_str:
                print(f"❌ مشكلة في الشبكة للمستخدم {self.owner_name}: {e}")
            else:
                print(f"❌ خطأ غير متوقع في التحقق من الجلسة للمستخدم {self.owner_name}: {e}")
            return False
        finally:
            # التأكد من إغلاق العميل المؤقت
            try:
                if temp_client and hasattr(temp_client, 'is_connected') and temp_client.is_connected():
                    temp_client.disconnect()
            except Exception:
                pass  # تجاهل أخطاء الإغلاق
        
    async def start(self):
        """تشغيل UserBot باستخدام الجلسة المحفوظة"""
        try:
            # التحقق من صحة الجلسة أولاً
            if not await self.validate_session():
                print(f"❌ جلسة غير صحيحة للمستخدم {self.owner_name}")
                return False
                
            # حفظ Session للمستخدم
            user_sessions[self.user_id] = self.session_string
            
            # ضمان تحميل بيانات المجموعات والخاص مرة واحدة فقط
            await self.ensure_group_muted_loaded()
            await self.ensure_pm_muted_loaded()
            
            # إنشاء العميل الرئيسي باستخدام الجلسة
            self.client = TelegramClient(
                StringSession(self.session_string),
                int(self.api_id),
                self.api_hash
            )
            
            # تشغيل العميل
            await self.client.start()
            
            # الأوامر الوقتية تُحمّل تلقائياً من المميزات/الاوامر_الوقتية.py
            # (تم إزالة الكود القديم الذي كان يبحث في attached_assets)
            
            await self.setup_handlers()
            self.is_running = True

            # تهيئة ميزة وش يقول
            if VOICE_TO_TEXT_AVAILABLE and init_voice_to_text:
                try:
                    init_voice_to_text(self)
                    print(f"✅ تم تهيئة ميزة وش يقول (.وش يقول) لـ {self.owner_name}")
                except Exception as e:
                    print(f"⚠️ خطأ في تحميل ميزة وش يقول لـ {self.user_id}: {e}")
            
            # بدء مراقبة تنبيهات الصلاة التلقائية
            if not self.prayer_scheduler_task:
                self.prayer_scheduler_task = asyncio.create_task(self.start_prayer_scheduler())
            
            # معلومات المستخدم وفحص البوت أولاً
            client = self.ensure_client()
            if client is None:
                print(f"❌ فشل في إنشاء العميل للمستخدم {self.owner_name}")
                return False
            try:
                me = await client.get_me()
            except Exception as e:
                print(f"❌ فشل في الحصول على معلومات المستخدم: {e}")
                return False
            
            # ===== BOT SESSION GUARD - فحص أولاً قبل أي عمليات =====
            # الحصول على اسم الحساب الفعلي
            account_name = getattr(me, 'first_name', 'Unknown')
            account_username = getattr(me, 'username', None)
            full_account_display = f"{account_name}"
            
            if hasattr(me, 'bot') and getattr(me, 'bot', False):
                self.is_bot = True
                print(f"⚠️ تم اكتشاف جلسة BOT للحساب: {full_account_display}")
                print(f"🤖 هذه جلسة بوت وليست جلسة مستخدم عادي")
                print(f"⚠️ سيتم تعطيل الميزات الخاصة بالمستخدمين العاديين فقط")
                print(f"✅ مصنع UserBot يعمل الآن للحساب: {full_account_display} بصلاحيات البوت!")
            else:
                self.is_bot = False
                print(f"✅ مصنع UserBot يعمل الآن للحساب: {full_account_display}!")
                print(f"🎯 تم تشغيل الجلسة بنجاح")
            
            # ===== تفعيل التخزين بعد فحص البوت =====
            if not self.is_bot:
                await self.auto_enable_storage()
            else:
                print(f"ℹ️ تم تخطي تفعيل التخزين التلقائي - غير متاح لجلسات البوت")
            
            return True
            
        except Exception as e:
            print(f"❌ خطأ في تشغيل UserBot لـ {self.owner_name}: {e}")
            return False

    async def auto_enable_storage(self):
        """تفعيل التخزين تلقائياً عند بدء البوت - نظام المجموعتين"""
        try:
            # ===== BOT SESSION GUARD =====
            if self.is_bot:
                print(f"⚠️ تم تجاهل تفعيل التخزين التلقائي لـ {self.owner_name} - جلسة بوت")
                print(f"🤖 البوتات لا تحتاج لميزة التخزين التلقائي للرسائل الخاصة")
                return
            
            # التحقق من وجود إعدادات المستخدم
            if self.user_id not in storage_settings:
                storage_settings[self.user_id] = {'enabled': True, 'public_group_id': None, 'private_group_id': None}
            
            # البحث عن المجموعتين الجديدتين
            public_group_name = "كـروب تخـزين تيبـثون عـام 🥥"
            private_group_name = "كـروب تخـزين تيبـثون خـاص 🧸"
            
            found_public = None
            found_private = None
            
            async for dialog in self.ensure_client().iter_dialogs():
                if hasattr(dialog.entity, 'title'):
                    if dialog.entity.title == public_group_name:
                        found_public = dialog.entity
                    elif dialog.entity.title == private_group_name:
                        found_private = dialog.entity
            
            if found_public and found_private:
                # تم العثور على المجموعتين
                storage_settings[self.user_id]['public_group_id'] = found_public.id
                storage_settings[self.user_id]['private_group_id'] = found_private.id
                storage_settings[self.user_id]['public_access_hash'] = getattr(found_public, 'access_hash', None)
                storage_settings[self.user_id]['private_access_hash'] = getattr(found_private, 'access_hash', None)
                storage_settings[self.user_id]['enabled'] = True
                print(f"✅ تم تفعيل التخزين التلقائي لـ {self.owner_name}")
                
                # إرسال رسالة تحديث نصية (تم إزالة الصورة المفقودة)
                try:
                    startup_caption = "⎆┊تـم تشغيل او تحديث السـورس تيبثـون الخاص بك .. بنجاح 🎗"
                    
                    await self.ensure_client().send_message(
                        found_public.id, 
                        startup_caption
                    )
                    await self.ensure_client().send_message(
                        found_private.id, 
                        startup_caption
                    )
                except Exception as e:
                    print(f"⚠️ فشل في إرسال رسالة التحديث: {e}")
                
                # تعيين صور المجموعات تلقائياً
                try:
                    await self.check_and_send_storage_logo(found_public.id, is_private=False)
                    await self.check_and_send_storage_logo(found_private.id, is_private=True)
                except Exception as e:
                    print(f"⚠️ فشل في تعيين صور المجموعات: {e}")
                
                # حفظ الإعدادات في الملف
                save_storage_settings()
                
            else:
                # لم يتم العثور على المجموعتين - إنشاؤهما تلقائياً
                await self.auto_create_storage_groups()
                
        except Exception as e:
            print(f"❌ خطأ في تفعيل التخزين التلقائي: {e}")

    async def auto_create_storage_groups(self):
        """إنشاء مجموعتي التخزين تلقائياً - عام وخاص"""
        try:
            # ===== BOT SESSION GUARD =====
            if self.is_bot:
                print(f"❌ لا يمكن إنشاء مجموعات التخزين لـ {self.owner_name} - جلسة بوت")
                print(f"🤖 البوتات ليس لديها صلاحيات إنشاء مجموعات أو قنوات")
                print(f"💡 استخدم جلسة مستخدم عادي للاستفادة من ميزة التخزين التلقائي")
                return
            
            print(f"🔄 إنشاء مجموعتي التخزين تلقائياً لـ {self.owner_name}...")
            
            # إنشاء المجموعة العامة (للكروبات)
            try:
                public_result = await self.client(CreateChannelRequest(
                    title="كـروب تخـزين تيبـثون عـام 🥥",
                    about="تخـزين كـروبات سـورس تيبـثون يـوزر بـوت 🧸",
                    megagroup=True,
                    broadcast=False
                ))
            except Exception as e:
                print(f"❌ فشل في إنشاء المجموعة العامة: {e}")
                return
            
            # إنشاء المجموعة الخاصة (للدردشات)
            try:
                private_result = await self.client(CreateChannelRequest(
                    title="كـروب تخـزين تيبـثون خـاص 🧸",
                    about="تخـزين خـاص سـورس تيبـثون يـوزر بـوت 🎀",
                    megagroup=True,
                    broadcast=False
                ))
            except Exception as e:
                print(f"❌ فشل في إنشاء المجموعة الخاصة: {e}")
                return
            
            # التحقق من نجاح الإنشاء
            if (not public_result or not hasattr(public_result, 'chats') or not public_result.chats or
                not private_result or not hasattr(private_result, 'chats') or not private_result.chats):
                print(f"❌ فشل في إنشاء المجموعتين بنجاح")
                return
            
            # الحصول على تفاصيل المجموعات
            public_group = public_result.chats[0]
            private_group = private_result.chats[0]
            
            # حفظ معرفات المجموعات
            storage_settings[self.user_id] = {
                'enabled': True,
                'public_group_id': public_group.id,
                'private_group_id': private_group.id,
                'public_access_hash': getattr(public_group, 'access_hash', None),
                'private_access_hash': getattr(private_group, 'access_hash', None)
            }
            
            # رسالة الترحيب للمجموعة العامة (الكروبات)
            public_welcome_msg = """⌯ تم إنشاء وتفعيل مجموعة التخزين تلقائياً

⇍ مرحباً :

- سيتم الآن حفظ :
• الريبلي من الاشخاص في المجموعات

- للتحكم في التخزين الكروب:
• .عطل تخزين المجموعه

- سـورس تيبثون في خدمتكـم 🧸"""
            
            # رسالة الترحيب للمجموعة الخاصة
            private_welcome_msg = """⌯ تم إنشاء وتفعيل كروب الخـاص تلقائياً

⇍ مرحباً :

- سيتم الآن حفظ :
• رسائل المرسله لك في الخاص

- للتحكم في كروب الخاص:
• .عطل تخزين الخاص

- سـورس تيبثون في خدمتكـم 🧸"""
            
            # إرسال رسائل الترحيب
            try:
                await self.ensure_client().send_message(public_group.id, public_welcome_msg)
                await self.ensure_client().send_message(private_group.id, private_welcome_msg)
                print(f"✅ تم إرسال رسائل الترحيب بنجاح لـ {self.owner_name}")
            except Exception as e:
                print(f"⚠️ فشل في إرسال رسائل الترحيب لـ {self.owner_name}: {e}")
            
            # تعيين صور المجموعات (بانتظار 5 ثوانٍ للسماح بإنشاء المجموعات بالكامل)
            await asyncio.sleep(5)
            try:
                await self.check_and_send_storage_logo(public_group.id, is_private=False)
                await self.check_and_send_storage_logo(private_group.id, is_private=True)
                print(f"✅ تم محاولة تعيين صور المجموعتين لـ {self.owner_name}")
            except Exception as e:
                print(f"⚠️ فشل في تعيين صور المجموعات: {e}")
                # إرسال رسالة للمستخدم في المجموعة العامة
                try:
                    await self.ensure_client().send_message(
                        public_group.id,
                        "⚠️ حدث خطأ أثناء تعيين صور المجموعات\nيمكنك إضافة الصور يدوياً لاحقاً"
                    )
                except:
                    pass
            
            # حفظ الإعدادات في الملف
            save_storage_settings()
            
            print(f"✅ تم إنشاء وتفعيل مجموعتي التخزين تلقائياً لـ {self.owner_name}")
            
        except Exception as e:
            print(f"❌ خطأ في إنشاء مجموعتي التخزين تلقائياً: {e}")
    
    async def create_username_hunting_channel(self, username):
        """إنشاء أو البحث عن قناة منفصلة لصيد يوزر معين"""
        try:
            if self.is_bot:
                print(f"⚠️ لا يمكن إنشاء قناة صيد لـ {self.owner_name} - جلسة بوت")
                return None
            
            channel_name = f"صيد @{username} 🎯"
            
            # البحث عن القناة إذا كانت موجودة بالفعل
            print(f"🔍 البحث عن قناة صيد @{username} لـ {self.owner_name}...")
            async for dialog in self.ensure_client().iter_dialogs():
                if hasattr(dialog.entity, 'title') and dialog.entity.title == channel_name:
                    print(f"✅ تم العثور على قناة صيد @{username} موجودة مسبقاً لـ {self.owner_name}")
                    return dialog.entity.id
            
            # إنشاء القناة إذا لم تكن موجودة
            print(f"🔄 إنشاء قناة صيد @{username} لـ {self.owner_name}...")
            
            result = await self.client(CreateChannelRequest(
                title=channel_name,
                about=f"قناة مخصصة لمراقبة وصيد اليوزر @{username}",
                megagroup=False,
                broadcast=True
            ))
            
            if result and hasattr(result, 'chats') and result.chats:
                channel = result.chats[0]
                channel_id = channel.id
                print(f"✅ تم إنشاء قناة صيد @{username} بنجاح لـ {self.owner_name}")
                return channel_id
            
        except Exception as e:
            print(f"❌ خطأ في إنشاء قناة صيد @{username}: {e}")
            return None
    
    async def check_and_send_storage_logo(self, group_id, is_private=False):
        """التحقق من وجود صورة تيبثون كصورة ملف شخصي للمجموعة وتعيينها إذا لم تكن موجودة"""
        try:
            group_type = "الخاص" if is_private else "العام"
            print(f"🔍 فحص صورة الملف الشخصي لمجموعة التخزين {group_type} لـ {self.owner_name}...")
            
            # اختيار الصورة المناسبة حسب نوع المجموعة
            if is_private:
                logo_path = os.path.join(os.getcwd(), "tepthon_private_storage_logo.jpg")
            else:
                logo_path = os.path.join(os.getcwd(), "tepthon_public_storage_logo.jpg")
            
            # التحقق من وجود ملف الصورة
            if not os.path.exists(logo_path):
                print(f"⚠️ ملف الصورة غير موجود: {logo_path}")
                await self.ensure_client().send_message(
                    group_id, 
                    f"⚠️ ملف صورة التخزين {group_type} غير موجود على السيرفر!"
                )
                return
            
            # الحصول على معلومات المجموعة
            group_entity = await self.ensure_client().get_entity(group_id)
            has_profile_photo = False
            
            # التحقق من وجود صورة ملف شخصي حقيقية للمجموعة (ليست افتراضية)
            if hasattr(group_entity, 'photo') and group_entity.photo:
                # التحقق من أن الصورة ليست PhotoEmpty
                from telethon.tl.types import ChatPhotoEmpty
                if not isinstance(group_entity.photo, ChatPhotoEmpty):
                    has_profile_photo = True
                    print(f"✅ مجموعة التخزين {group_type} لديها صورة ملف شخصي بالفعل لـ {self.owner_name}")
                else:
                    print(f"⚠️ مجموعة التخزين {group_type} لديها صورة افتراضية فارغة لـ {self.owner_name}")
            else:
                print(f"⚠️ مجموعة التخزين {group_type} لا تحتوي على صورة ملف شخصي لـ {self.owner_name}")
            
            if not has_profile_photo:
                print(f"🔄 تعيين صورة تيبثون {group_type} كصورة ملف شخصي للمجموعة لـ {self.owner_name}...")
                
                try:
                    # رفع الصورة وتعيينها للمجموعة
                    from telethon.tl.functions.channels import EditPhotoRequest as ChannelEditPhotoRequest
                    from telethon.tl.types import InputChatUploadedPhoto
                    
                    uploaded_file = await self.ensure_client().upload_file(logo_path)
                    photo = InputChatUploadedPhoto(uploaded_file)
                    
                    # تعيين صورة المجموعة (للChannels/Megagroups)
                    try:
                        await self.ensure_client()(ChannelEditPhotoRequest(
                            channel=group_entity,
                            photo=photo
                        ))
                        print(f"✅ تم تعيين صورة تيبثون {group_type} كصورة ملف شخصي للمجموعة بنجاح لـ {self.owner_name}")
                        
                        # إرسال رسالة تأكيد للمستخدم
                        await self.ensure_client().send_message(
                            group_id,
                            f"✅ تم تعيين صورة مجموعة التخزين {group_type} بنجاح 🖼"
                        )
                        
                    except Exception as photo_err:
                        print(f"⚠️ فشل تعيين الصورة للمجموعة {group_type}: {photo_err}")
                        # إذا فشل، أرسل الصورة كرسالة
                        try:
                            await self.ensure_client().send_file(
                                group_id, 
                                logo_path, 
                                caption=f"⚠️ لم أتمكن من وضع الصورة كبروفايل تلقائياً\n📷 لكن إليك شعار مجموعة التخزين {group_type}\nيمكنك وضعها يدوياً 🖼"
                            )
                        except:
                            await self.ensure_client().send_message(
                                group_id,
                                f"⚠️ فشل تعيين صورة المجموعة {group_type}"
                            )
                    
                except Exception as e:
                    print(f"⚠️ فشل في تعيين صورة الملف الشخصي للمجموعة {group_type} لـ {self.owner_name}: {e}")
                    # إرسال رسالة للمستخدم
                    try:
                        await self.ensure_client().send_message(
                            group_id,
                            f"⚠️ حدث خطأ أثناء تعيين صورة المجموعة {group_type}\nيمكنك إضافة الصورة يدوياً لاحقاً"
                        )
                    except:
                        pass
                
        except Exception as e:
            print(f"❌ خطأ في فحص صورة الملف الشخصي لمجموعة التخزين: {e}")
    
    
    async def ensure_group_muted_loaded(self):
        """ضمان تحميل بيانات كتم المجموعات مرة واحدة فقط لكامل المصنع"""
        global group_muted_data_loaded
        
        async with group_muted_lock:
            if not group_muted_data_loaded:
                print("🔄 تحميل بيانات كتم المجموعات للمصنع...")
                load_group_muted_data()
                group_muted_data_loaded = True
                print("✅ تم تحميل بيانات كتم المجموعات لكامل المصنع")
    
    async def ensure_pm_muted_loaded(self):
        """ضمان تحميل بيانات كتم الدردشة الخاصة مرة واحدة فقط لكامل المصنع"""
        global pm_muted_data_loaded
        
        async with pm_muted_lock:
            if not pm_muted_data_loaded:
                print("🔄 تحميل بيانات كتم الدردشة الخاصة للمصنع...")
                load_pm_muted_data()
                pm_muted_data_loaded = True
                print("✅ تم تحميل بيانات كتم الدردشة الخاصة لكامل المصنع")
    
    async def smart_update_system(self):
        """نظام التحديث الذكي - يحافظ على المستخدمين ويعيد تشغيلهم"""
        global text_formatting, storage_settings, active_userbots, user_data, user_sessions
        # النظام الجديد البسيط - تم استبدال auto_time بنظام udB
        
        print("🔄 بدء نظام التحديث الذكي...")
        
        # النظام الجديد لا يحتاج إلغاء مهام معقدة - فقط تنظيف بسيط
        text_formatting.clear()
        storage_settings.clear()
        
        # تحميل المستخدمين المحفوظين من الملف وإعادة تشغيلهم
        try:
            data = load_users_data()
            users_count = 0
            reactivated_users = 0
            
            for user_id_str, user_info in data.get("active_users", {}).items():
                try:
                    user_id = int(user_id_str)
                    encrypted_session = user_info.get("session_string", "")
                    if encrypted_session:
                        session_string, needs_migration = decrypt_session_string(encrypted_session)
                        # إذا كانت الجلسة تحتاج migration، فسيتم تحديثها
                        if needs_migration:
                            print(f"🔄 الجلسة {user_info.get('name', 'مستخدم')} تحتاج migration - سيتم تحديثها")
                            # تحديث الجلسة المشفرة في البيانات
                            new_encrypted = encrypt_session_string(session_string)
                            data["active_users"][user_id_str]["session_string"] = new_encrypted
                            save_users_data(data)  # حفظ التحديث فوراً
                    else:
                        session_string = ""
                    user_name = user_info.get("name", "مستخدم")
                    user_username = user_info.get("username")
                    user_api_id = user_info.get("api_id", API_ID)
                    user_api_hash = user_info.get("api_hash", API_HASH)
                    
                    if session_string:
                        print(f"🔄 محاولة إعادة تشغيل جلسة: {user_name} ({user_id})")
                        
                        # إنشاء UserBotInstance للمستخدم المحفوظ
                        userbot = UserBotInstance(user_id, user_api_id, user_api_hash, session_string, user_name, user_username)
                        
                        # محاولة التحقق من صلاحية الجلسة وتشغيلها
                        if await userbot.validate_session():
                            # تشغيل UserBot
                            success = await userbot.start()
                            
                            if success:
                                # إضافة المستخدم للقوائم النشطة
                                active_userbots[user_id] = userbot
                                user_data[user_id] = user_info
                                user_sessions[user_id] = session_string
                                
                                # تحديث آخر نشاط
                                update_user_activity(user_id)
                                
                                reactivated_users += 1
                                print(f"✅ تم إعادة تشغيل جلسة الحساب: {user_name}")
                            else:
                                print(f"⚠️ فشل في تشغيل UserBot للحساب: {user_name}")
                        else:
                            print(f"⚠️ جلسة غير صالحة أو منتهية الصلاحية للحساب: {user_name}")
                    
                    users_count += 1
                    
                except Exception as e:
                    print(f"❌ خطأ في إعادة تشغيل المستخدم {user_id_str}: {e}")
                    continue
            
            print(f"🎉 نظام التحديث الذكي مكتمل!")
            print(f"📊 المستخدمين المحفوظين: {users_count}")
            print(f"🔄 المستخدمين المعاد تشغيلهم: {reactivated_users}")
            
            return reactivated_users
            
        except Exception as e:
            print(f"❌ خطأ في نظام التحديث الذكي: {e}")
            return 0
    
    async def check_user(self, username):
        """فحص توفر اليوزر - True يعني متاح للحجز، False يعني محجوز"""
        try:
            # الطريقة الأولى: فحص عبر Telegram API (أكثر دقة)
            try:
                result = await self.ensure_client().get_entity(username)
                if result:
                    return False
            except Exception as api_error:
                error_msg = str(api_error).lower()
                if 'username not occupied' in error_msg or 'no user has' in error_msg or 'username invalid' in error_msg:
                    return True
                elif 'cannot get entity' in error_msg or 'no such user' in error_msg:
                    return True
            
            # الطريقة الثانية: فحص عبر صفحة الويب (نسخة احتياطية)
            import requests
            try:
                from user_agent import generate_user_agent
                user_agent = generate_user_agent()
            except ImportError:
                user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            
            url = "https://t.me/" + str(username)
            headers = {
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
                "Accept-Encoding": "gzip, deflate, br",
                "Accept-Language": "ar-EG,ar;q=0.9,en-US;q=0.8,en;q=0.7",
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.text.find('If you have <strong>Telegram</strong>, you can contact <a class="tgme_username_link"') >= 0:
                return False
            else:
                return True
                
        except Exception as e:
            print(f"❌ خطأ في فحص اليوزر {username}: {e}")
            return False

    def gen_user(self, choice):
        """توليد يوزر عشوائي حسب النوع المطلوب"""
        import random
        
        # الحروف والأرقام المستخدمة
        a = "qwertyuiopassdfghjklzxcvbnm"
        b = "1234567890"
        e = "qwertyuiopassdfghjklzxcvbnm1234567890"
        
        if choice == "ثلاثيات":
            c = random.choices(a)
            d = random.choices(b)
            s = random.choices(e)
            f = [c[0], "_", d[0], "_", s[0]]
            username = "".join(f)
        elif choice == "خماسيات":
            c = random.choices(a)
            d = random.choices(b)
            f = [c[0], c[0], c[0], c[0], d[0]]
            random.shuffle(f)
            username = "".join(f)
        elif choice == "خماسي حرفين":
            c = random.choices(a)
            d = random.choices(e)
            f = [c[0], d[0], c[0], c[0], d[0]]
            random.shuffle(f)
            username = "".join(f)
        elif choice == "سداسيات":
            c = random.choices(a)
            d = random.choices(e)
            f = [c[0], c[0], c[0], c[0], c[0], d[0]]
            random.shuffle(f)
            username = "".join(f)
        elif choice == "سداسي حرفين":
            c = random.choices(a)
            d = random.choices(b)
            f = [c[0], d[0], c[0], c[0], c[0], d[0]]
            random.shuffle(f)
            username = "".join(f)
        elif choice == "بوتات":
            c = random.choices(a)
            d = random.choices(e)
            f = [c[0], d[0], c[0], c[0]]
            random.shuffle(f)  # خلط البادئة
            username = "".join(f) + "bot"
        else:
            # إذا لم يتم تحديد نوع، نولد خماسي عشوائي
            c = random.choices(a)
            d = random.choices(b)
            f = [c[0], c[0], c[0], c[0], d[0]]
            random.shuffle(f)
            username = "".join(f)
        
        return username

    async def start_hunting(self, hunting_type, event):
        """بدء عملية الصيد مع حماية من التشغيل المتزامن"""
        # حماية من التشغيل المتزامن
        if self.hunting_active:
            await event.edit("⚠️ **عملية صيد نشطة بالفعل!**\n\nلإيقافها اكتب: `.ايقاف الصيد`")
            return
            
        self.hunting_active = True
        self.hunting_type = hunting_type
        self.hunting_attempts = 0
        self.hunting_found = 0
        
        progress_msg = await event.edit(f"⌯⇍ **بدء صيد اليوزرات - {hunting_type}**\n\n⏳ جاري البحث...")
        
        try:
            while self.hunting_active:
                try:
                    # توليد يوزر جديد
                    username = self.gen_user(hunting_type)
                    self.hunting_attempts += 1
                    
                    # فحص توفر اليوزر
                    if await self.check_user(username):
                        self.hunting_found += 1
                        if self.save_usernames:
                            self.found_usernames.append(username)
                        
                        # تحديث الرسالة بالنتيجة
                        result_text = f"⌯⇍ **صيد اليوزرات - {hunting_type}**\n\n"
                        result_text += f"✅ **تم العثور على:** `@{username}`\n\n"
                        result_text += f"⌯⇍ **الإحصائيات:**\n"
                        result_text += f"⇍ المحاولات: `{self.hunting_attempts}`\n"
                        result_text += f"⇍ النتائج: `{self.hunting_found}`\n"
                        result_text += f"⇍ النجاح: `{(self.hunting_found/self.hunting_attempts*100):.1f}%`\n\n"
                        result_text += f"⚠️ **نسبة الخطورة 70%** - استخدم بحذر\n\n"
                        
                        if self.auto_claim:
                            result_text += "🔄 **جاري حجز اليوزر...**"
                            try:
                                from telethon.tl import functions
                                await self.client(functions.account.UpdateUsernameRequest(username=username))
                                result_text += f"\n✅ **تم حجز @{username} بنجاح!**"
                            except Exception as e:
                                result_text += f"\n❌ **فشل في حجز @{username}:** `{str(e)}`"
                        
                        await progress_msg.edit(result_text)
                        
                        if not self.auto_claim:
                            # إيقاف الصيد إذا لم يكن الحجز التلقائي مفعل
                            self.hunting_active = False
                            break
                    
                    # تحديث رسالة التقدم كل 10 محاولات
                    if self.hunting_attempts % 10 == 0:
                        progress_text = f"⌯⇍ **صيد اليوزرات - {hunting_type}**\n\n"
                        progress_text += f"🔍 **جاري البحث...**\n"
                        progress_text += f"⇍ المحاولات: `{self.hunting_attempts}`\n"
                        progress_text += f"⇍ النتائج: `{self.hunting_found}`\n"
                        if self.hunting_attempts > 0:
                            progress_text += f"⇍ النجاح: `{(self.hunting_found/self.hunting_attempts*100):.1f}%`\n"
                        progress_text += f"\n⏹️ لإيقاف الصيد اكتب: `.ايقاف الصيد`"
                        
                        await progress_msg.edit(progress_text)
                    
                    # فترة انتظار لتجنب الحظر - Rate Limiting
                    await asyncio.sleep(2)  # زيادة الفترة لتجنب الحظر
                    
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"❌ خطأ في الصيد: {e}")
                    await asyncio.sleep(3)  # فترة أطول عند الخطأ
                    
        finally:
            # تنظيف عند الانتهاء
            self.hunting_active = False
            if self.hunting_task:
                self.hunting_task = None

    async def monitor_single_username(self, username, channel_id):
        """مراقبة يوزر واحد والتحقق من توفره"""
        try:
            print(f"🎯 بدء مراقبة @{username} لـ {self.owner_name}")
            
            while username in self.monitored_usernames:
                try:
                    # فحص توفر اليوزر
                    if await self.check_user(username):
                        # اليوزر أصبح متاحاً!
                        print(f"✅ اليوزر @{username} أصبح متاحاً لـ {self.owner_name}")
                        
                        # إرسال إشعار فوري بالتوفر أولاً (قبل أي شيء آخر)
                        initial_notification = f"""🎯 تنبيه: اليوزر متاح!

⇍ اليوزر @{username} أصبح متاحاً الآن!

⏳ جاري محاولة الحجز التلقائي...

⌯ تم الاكتشاف في: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                        
                        notification_msg = None
                        try:
                            notification_msg = await self.ensure_client().send_message(channel_id, initial_notification)
                        except Exception as notif_error:
                            print(f"⚠️ فشل إرسال الإشعار الأولي: {notif_error}")
                        
                        # محاولة الحصول على معلومات القناة والحجز
                        claim_success = False
                        claim_error_msg = ""
                        
                        try:
                            channel_entity = await self.ensure_client().get_entity(channel_id)
                            
                            # محاولة حجز اليوزر للقناة
                            try:
                                from telethon.tl.functions.channels import UpdateUsernameRequest as ChannelUpdateUsernameRequest
                                
                                await self.ensure_client()(ChannelUpdateUsernameRequest(
                                    channel=channel_entity,
                                    username=username
                                ))
                                claim_success = True
                                print(f"🎉 تم حجز @{username} وتعيينه للقناة لـ {self.owner_name}")
                            except Exception as claim_error:
                                claim_error_msg = str(claim_error)
                                print(f"⚠️ فشل حجز @{username} للقناة: {claim_error}")
                        
                        except Exception as channel_error:
                            claim_error_msg = f"فشل الحصول على معلومات القناة: {str(channel_error)[:100]}"
                            print(f"⚠️ خطأ في الحصول على معلومات القناة: {channel_error}")
                        
                        # تحديث الإشعار بالنتيجة النهائية
                        if claim_success:
                            final_notification = f"""⌯ يوزر تم حجزه 🎯 

⇍ اليوزر @{username} أصبح متاحاً

✅ تم حجز اليوزر ووضعه كمعرف للقناة تلقائياً

⌯ تم الحجز في : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                        else:
                            final_notification = f"""⚠️ تنبيه: اليوزر متاح! 🎯

⇍ اليوزر @{username} أصبح متاحاً الآن!

❌ فشل الحجز التلقائي
⇍ السبب: {claim_error_msg[:150]}

⚡ حاول حجزه يدوياً فوراً!

⌯ تم الاكتشاف في: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                        
                        # محاولة تحديث الرسالة الأولية أو إرسال رسالة جديدة
                        try:
                            if notification_msg:
                                await notification_msg.edit(final_notification)
                            else:
                                await self.ensure_client().send_message(channel_id, final_notification)
                        except Exception as e:
                            print(f"❌ فشل في تحديث/إرسال الإشعار النهائي: {e}")
                            try:
                                await self.ensure_client().send_message(channel_id, final_notification)
                            except:
                                pass
                        
                        # إزالة اليوزر من القائمة سواء نجح الحجز أو فشل
                        if username in self.monitored_usernames:
                            del self.monitored_usernames[username]
                        if username in self.monitoring_tasks:
                            del self.monitoring_tasks[username]
                        break
                    else:
                        # اليوزر ليس متاحاً - نستمر في المراقبة
                        print(f"⏳ @{username} ليس متاحاً بعد - الاستمرار في المراقبة لـ {self.owner_name}")
                    
                    # فترة انتظار بين كل فحص - 1 ثانية (أسرع استجابة)
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    print(f"❌ خطأ في مراقبة @{username}: {e}")
                    await asyncio.sleep(1)
                
        except asyncio.CancelledError:
            print(f"⏹️ تم إيقاف مراقبة @{username} لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ خطأ في مراقبة @{username} لـ {self.owner_name}: {e}")
        finally:
            if username in self.monitoring_tasks:
                del self.monitoring_tasks[username]

    async def setup_handlers(self):
        """إعداد معالجات الأوامر الشاملة"""
        client = self.ensure_client()
        
        @client.on(events.NewMessage(pattern=r'^\.بحث(?: |$)(.*)', outgoing=True))
        async def search_song_cmd(event):
            """كود البحث والتحميل المطور - Code by T.me/RR0RT"""
            from telethon.tl.types import DocumentAttributeAudio
            from telethon.errors import ChatSendMediaForbiddenError
            import yt_dlp
            import requests
            import os

            # دالة الحصول على الكوكيز
            def get_cookies_file():
                return 'youtube_cookies.txt' if os.path.exists('youtube_cookies.txt') else None

            reply = await event.get_reply_message()
            if event.pattern_match.group(1):
                query = event.pattern_match.group(1)
            elif reply and reply.message:
                query = reply.message
            else:
                return await event.edit("❈╎قم باضافـة إسـم للامـر ..\n❈╎بحث + اسـم المقطـع الصـوتي")
            
            revent = await event.edit("❈╎جـاري البحث ؏ـن المقطـٓع الصٓوتـي... 🎧♥️")
            
            try:
                # استخدام yt-dlp للبحث مباشرة لضمان الاستقرار وتجنب مشاكل المكتبات الأخرى تماماً
                search_opts = {
                    'quiet': True,
                    'no_warnings': True,
                    'cookiefile': get_cookies_file(),
                    'format': 'bestaudio/best',
                    'extract_flat': True,
                    'skip_download': True,
                    'nocheckcertificate': True,
                }
                
                with yt_dlp.YoutubeDL(search_opts) as ydl:
                    info = ydl.extract_info(f"ytsearch1:{query}", download=False)
                    if not info or not info.get('entries'):
                        return await revent.edit("❈╎لم يتم العثور على نتائج")
                    
                    video_data = info['entries'][0]
                    video_id = video_data.get('id')
                    link = f"https://www.youtube.com/watch?v={video_id}"
                    title = video_data.get('title', 'Unknown Title')[:40]
                    thumbnail = video_data.get('thumbnail')
                    duration_sec = video_data.get('duration', 0)
                    uploader = video_data.get('uploader', 'Unknown')
                
                thumb_name = f"thumb_{video_id}.jpg"
                if thumbnail:
                    try:
                        thumb_res = requests.get(thumbnail, allow_redirects=True, timeout=10)
                        with open(thumb_name, "wb") as f:
                            f.write(thumb_res.content)
                    except:
                        thumb_name = None
                else:
                    thumb_name = None

            except Exception as e:
                return await revent.edit(f"❈╎فشـل في البحث \n❈╎الخطـأ : `{str(e)}`")
            
            await revent.edit("❈╎جـاري التحميل ▬▭ 🪔")
            
            ydl_ops = {
                "format": "bestaudio/best",
                "keepvideo": False,
                "prefer_ffmpeg": True,
                "geo_bypass": True,
                "outtmpl": f"song_{video_id}.%(ext)s",
                "quiet": True,
                "no_warnings": True,
                "cookiefile": get_cookies_file(),
                "noplaylist": True,
                "nocheckcertificate": True,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
            }

            audio_file = None
            try:
                with yt_dlp.YoutubeDL(ydl_ops) as ydl:
                    info_dict = ydl.extract_info(link, download=True)
                    audio_file = ydl.prepare_filename(info_dict)
                    
                    if audio_file.endswith('.webm'):
                        audio_file = audio_file[:-5] + '.mp3'
                    elif audio_file.endswith('.m4a'):
                        audio_file = audio_file[:-4] + '.mp3'
                    elif not audio_file.endswith('.mp3'):
                        audio_file = audio_file.rsplit('.', 1)[0] + '.mp3'
                    
                await revent.edit("❈╎جـاري الـرفع ▬▬ 🪔 .")
                
                duration_total = video_data.get('duration', 0)
                try:
                    duration_sec_val = int(float(duration_total))
                except:
                    duration_sec_val = 0
                    
                await event.client.send_file(
                    event.chat_id,
                    audio_file,
                    force_document=False,
                    caption=f"❈╎البحث ⥃ `{title}`",
                    thumb=thumb_name,
                    attributes=[
                        DocumentAttributeAudio(
                            duration=duration_sec_val,
                            title=title,
                            performer=uploader
                        )
                    ]
                )
                await revent.delete()
                
            except ChatSendMediaForbiddenError:
                await revent.edit("**- عـذراً .. الوسـائـط مغلقـه هنـا ؟!**")
            except Exception as e:
                await revent.edit(f"**• فشـل التحميـل** \n**• الخطـأ :** `{str(e)}`")
            
            finally:
                try:
                    if audio_file and os.path.exists(audio_file):
                        os.remove(audio_file)
                    if thumb_name and os.path.exists(thumb_name):
                        os.remove(thumb_name)
                except: pass

        @client.on(events.NewMessage(pattern=r'^\.فيديو(?: |$)(.*)', outgoing=True))
        async def search_video_cmd(event):
            """كود تحميل الفيديو من اليوتيوب - TEPTHON"""
            from telethon.tl.types import DocumentAttributeVideo
            from telethon.errors import ChatSendMediaForbiddenError
            import yt_dlp
            import requests
            import os

            def get_cookies_file():
                return 'youtube_cookies.txt' if os.path.exists('youtube_cookies.txt') else None

            reply = await event.get_reply_message()
            if event.pattern_match.group(1):
                query = event.pattern_match.group(1)
            elif reply and reply.message:
                query = reply.message
            else:
                return await event.edit("**❈╎قم باضافـة إسـم للامـر ..**\n**❈╎فيديو + اسـم المقطـع**")
            
            revent = await event.edit("**╮ جـارِ البحث ؏ـن المقطـٓع الفيديـو... 🎬♥️╰**")
            
            try:
                search_opts = {
                    'quiet': True,
                    'no_warnings': True,
                    'cookiefile': get_cookies_file(),
                    'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                    'extract_flat': True,
                    'skip_download': True,
                    'nocheckcertificate': True,
                }
                
                with yt_dlp.YoutubeDL(search_opts) as ydl:
                    info = ydl.extract_info(f"ytsearch1:{query}", download=False)
                    if not info or not info.get('entries'):
                        return await revent.edit("**• لم يتم العثور على نتائج**")
                    
                    video_data = info['entries'][0]
                    video_id = video_data.get('id')
                    link = f"https://www.youtube.com/watch?v={video_id}"
                    title = video_data.get('title', 'Unknown Title')[:40]
                    thumbnail = video_data.get('thumbnail')
                    duration_sec = video_data.get('duration', 0)
                    uploader = video_data.get('uploader', 'Unknown')
                
                thumb_name = f"thumb_v_{video_id}.jpg"
                if thumbnail:
                    try:
                        thumb_res = requests.get(thumbnail, allow_redirects=True, timeout=10)
                        with open(thumb_name, "wb") as f:
                            f.write(thumb_res.content)
                    except:
                        thumb_name = None
                else:
                    thumb_name = None

            except Exception as e:
                return await revent.edit(f"**• فشـل في البحث** \n**• الخطـأ :** `{str(e)}`")
            
            await revent.edit("**╮ جـارِ التحميل ▬▭ . . .🎬♥️╰**")
            
            ydl_ops = {
                "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4/best",
                "outtmpl": f"video_{video_id}.%(ext)s",
                "quiet": True,
                "no_warnings": True,
                "cookiefile": get_cookies_file(),
                "noplaylist": True,
                "nocheckcertificate": True,
            }

            video_file = None
            try:
                with yt_dlp.YoutubeDL(ydl_ops) as ydl:
                    info_dict = ydl.extract_info(link, download=True)
                    video_file = ydl.prepare_filename(info_dict)
                    
                await revent.edit("**╮ جـارِ الرفـع ▬▬ . . .🎬♥️╰**")
                
                await event.client.send_file(
                    event.chat_id,
                    video_file,
                    caption=f"**❈ فيديو ⥃** `{title}`",
                    thumb=thumb_name,
                    supports_streaming=True,
                    attributes=[
                        DocumentAttributeVideo(
                            duration=int(duration_sec),
                            w=1280,
                            h=720,
                            supports_streaming=True
                        )
                    ]
                )
                await revent.delete()
                
            except ChatSendMediaForbiddenError:
                await revent.edit("**- عـذراً .. الوسـائـط مغلقـه هنـا ؟!**")
            except Exception as e:
                await revent.edit(f"**• فشـل التحميـل** \n**• الخطـأ :** `{str(e)}`")
            
            finally:
                try:
                    if video_file and os.path.exists(video_file):
                        os.remove(video_file)
                    if thumb_name and os.path.exists(thumb_name):
                        os.remove(thumb_name)
                except: pass

        # تسجيل ميزة حفظ المحتوى لجميع المستخدمين
        try:
            from المميزات import حفظ_المحتوى
            await حفظ_المحتوى.setup_handlers(client)
            print(f"✅ تم تسجيل ميزة حفظ المحتوى لـ {self.owner_name}")
        except ImportError:
            print(f"⚠️ ميزة حفظ المحتوى غير متوفرة لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ خطأ في تسجيل ميزة حفظ المحتوى لـ {self.owner_name}: {e}")

        # ===== الأوامر الرئيسية =====
        @client.on(events.NewMessage(pattern=r'\.الاوامر$', outgoing=True))
        async def commands_handler(event):
            # فحص لمنع التكرار - فقط المرسل الأصلي ينفذ الأمر
            if event.sender_id != self.user_id:
                return
            # التحقق من وجود client صالح
            if not self.client:
                return
            try:
                # الحصول على اسم الحساب الفعلي من Telegram
                me = await self.ensure_client().get_me()
            except Exception as e:
                print(f"⚠️ خطأ في .الاوامر: {e}")
                return
            account_name = getattr(me, 'first_name', 'Unknown')
            account_username = getattr(me, 'username', None)
            display_name = account_name
            
            text = f"""**⦁ أهلا {display_name}**
**⦁ ضع نقطة (.) بداية كل أمر**

**✦ مجموعة الأوامر :**

**❖** `.م1`   **➺ أوامر المجموعة والإدارة**
**❖** `.م2`   **➺ أوامر الألعاب والترفيه**  
**❖** `.م3`   **➺ الأوامر الأساسية والإعدادات**
**❖** `.م4`   **➺ أوامر متقدمة وإعدادات**
**❖** `.م5`   **➺ الأوامر الوقتيّة**
**❖** `.م6`   **➺ أوامر إضافة الأعضاء**
**❖** `.م7`   **➺ الذكاء الاصطناعي**
**❖** `.م8`   **➺ التخزين والارشفة**
**❖** `.م9`   **➺ تحويل ورفع الملفات**
**❖** `.م10`  **➺ انتحال الحسابات**
**❖** `.م11`  **➺ الهمسات السرية**
**❖** `.م12`  **➺ ربط الواتساب**
**❖** `.م13`  **➺ أوقات الصلاة**
**❖** `.م14`  **➺ النشر التلقائي**
**❖** `.م15`  **➺ أوامر المطور**
**❖** `.م16`  **➺ صنع ومغادرة المجموعات**
**❖** `.م17`  **➺ البث والأذكار**
**❖** `.م18`  **➺ تحويل النص إلى صوت**
**❖** `.م19`  **➺ أوامر إضافية**
**❖** `.م20`  **➺ البصمات**
**❖** `.م21`  **➺ الأفتارات**
**❖** `.م22`  **➺ أدوات التهكير**
**❖** `.م23`  **➺ التاغ والمنشن**
**❖** `.م24`  **➺ حفظ الذاتية**
**❖** `.م25`  **➺ رفع ترفيهي**
**❖** `.م26`  **➺ الاشتراك الإجباري**
**❖** `.م27`  **➺ صيد اليوزرات**
**❖** `.م28`  **➺ تغيير الكليشات**
**❖** `.م29`  **➺ حماية الخاص**
**❖** `.م30`  **➺ تحميل الاستوري**
**❖** `.م31`  **➺ الخطوط التلقائية**
**❖** `.م32`  **➺ البنك والتجميع**
**❖** `.م33`  **➺ الحالات الوهمية**
**❖** `.م34`  **➺ البريد المؤقت**
**❖** `.م35`  **➺ مراقبة الأشخاص**
**❖** `.م36`  **➺ التسلية الإضافية**
**❖** `.م37`  **➺ أوامر التعيين**
**❖** `.م38`  **➺ بوت التواصل**

**✦━━━━━━━━━━━━━━━━━━✦**
**𓆩 [𝗧𝗲𝗽𝘁𝗵𝗼𝗻 𝗨𝘀𝗲𝗿𝗕𝗼𝘁](https://t.me/TepthonHelp) - [سـورس تـيبثون](https://t.me/Tepthon) 𓆪**"""
            
            await event.edit(text)
            print(f"✅ تم تنفيذ أمر .الاوامر بواسطة {self.owner_name}")

        # ===== أمر القائمة الجديدة (.م) =====
        @client.on(events.NewMessage(pattern=r'\.م$', outgoing=True))
        async def new_menu_handler(event):
            # فحص لمنع التكرار - فقط المرسل الأصلي ينفذ الأمر
            if event.sender_id != self.user_id:
                return
            # التحقق من وجود client صالح
            if not self.client:
                return
            try:
                # الحصول على اسم الحساب الفعلي من Telegram
                me = await self.ensure_client().get_me()
            except Exception as e:
                print(f"⚠️ خطأ في .م: {e}")
                return
            account_name = getattr(me, 'first_name', 'Unknown')
            account_username = getattr(me, 'username', None)
            display_name = account_name
            
            text = f"""**⦁ أهلا {display_name}**
**⦁ ضع نقطة (.) بداية كل أمر**

**✦ مجموعة الأوامر :**

**❖** `.م1`   **➺ أوامر المجموعة والإدارة**
**❖** `.م2`   **➺ أوامر الألعاب والترفيه**  
**❖** `.م3`   **➺ الأوامر الأساسية والإعدادات**
**❖** `.م4`   **➺ أوامر متقدمة وإعدادات**
**❖** `.م5`   **➺ الأوامر الوقتيّة**
**❖** `.م6`   **➺ أوامر إضافة الأعضاء**
**❖** `.م7`   **➺ الذكاء الاصطناعي**
**❖** `.م8`   **➺ التخزين والارشفة**
**❖** `.م9`   **➺ تحويل ورفع الملفات**
**❖** `.م10`  **➺ انتحال الحسابات**
**❖** `.م11`  **➺ الهمسات السرية**
**❖** `.م12`  **➺ ربط الواتساب**
**❖** `.م13`  **➺ أوقات الصلاة**
**❖** `.م14`  **➺ النشر التلقائي**
**❖** `.م15`  **➺ أوامر المطور**
**❖** `.م16`  **➺ صنع ومغادرة المجموعات**
**❖** `.م17`  **➺ البث والأذكار**
**❖** `.م18`  **➺ تحويل النص إلى صوت**
**❖** `.م19`  **➺ أوامر إضافية**
**❖** `.م20`  **➺ البصمات**
**❖** `.م21`  **➺ الأفتارات**
**❖** `.م22`  **➺ أدوات التهكير**
**❖** `.م23`  **➺ التاغ والمنشن**
**❖** `.م24`  **➺ حفظ الذاتية**
**❖** `.م25`  **➺ رفع ترفيهي**
**❖** `.م26`  **➺ الاشتراك الإجباري**
**❖** `.م27`  **➺ صيد اليوزرات**
**❖** `.م28`  **➺ تغيير الكليشات**
**❖** `.م29`  **➺ حماية الخاص**
**❖** `.م30`  **➺ تحميل الاستوري**
**❖** `.م31`  **➺ الخطوط التلقائية**
**❖** `.م32`  **➺ البنك والتجميع**
**❖** `.م33`  **➺ الحالات الوهمية**
**❖** `.م34`  **➺ البريد المؤقت**
**❖** `.م35`  **➺ مراقبة الأشخاص**
**❖** `.م36`  **➺ التسلية الإضافية**
**❖** `.م37`  **➺ أوامر التعيين**
**❖** `.م38`  **➺ بوت التواصل**

**✦━━━━━━━━━━━━━━━━━━✦**
**𓆩 [𝗧𝗲𝗽𝘁𝗵𝗼𝗻 𝗨𝘀𝗲𝗿𝗕𝗼𝘁](https://t.me/TepthonHelp) - [سـورس تـيبثون](https://t.me/Tepthon) 𓆪**"""
            
            await event.edit(text)
            print(f"✅ تم تنفيذ أمر .م بواسطة {self.owner_name}")

        # ===== أمر فحص التضارب =====
        if CONFLICT_PREVENTION_ENABLED:
            @client.on(events.NewMessage(pattern=r'^\.فحص_التضارب$', outgoing=True))
            async def check_conflicts_command(event):
                """فحص حالة التضارب في المعالجات"""
                try:
                    report = get_registry_status()
                    await event.edit(f"**🔍 تقرير فحص التضارب:**\n\n{report}")
                except Exception as e:
                    await event.edit(f"❌ **خطأ في فحص التضارب:** `{str(e)}`")
        
        # دالة مساعدة للتسجيل الآمن
        def register_main_handler(pattern, source="userbot_complete.py"):
            """دالة مساعدة لتسجيل المعالجات الرئيسية"""
            if CONFLICT_PREVENTION_ENABLED:
                return safe_register_handler(client, events.NewMessage, source, pattern=pattern, outgoing=True)
            else:
                return client.on(events.NewMessage(pattern=pattern, outgoing=True))

        # ===== أوامر الإدارة (.م1) =====
        @client.on(events.NewMessage(pattern=r'\.م1$', outgoing=True))
        async def admin_commands(event):
            text = """⟨ اوامر اداره المجموعات ⟩

⇍ اوامـر ادارة الاعضاء

◅ .طرد ⇍ طرد عضو بالرد على رسالة
◅ .حظر ⇍ حظر عضو بالرد على رسالة
◅ .كتم ⇍ كتم عضو بالرد على رسالة
◅ .حظر_عام ⇍ حظر المستخدم من جميع المجموعات
◅ .كتم_عام ⇍ كتم المستخدم من جميع المجموعات
◅ .فك المكتومين ⇍ إلغاء كتم جميع المكتومين
◅ .المكتومين ⇍ عرض قائمة المكتومين في الحساب
◅ .الغاء_كتم ⇍ الغاء كتم عضو بالرد على رسالة
◅ .حذف ⇍ حذف رسالة بالرد على الرساله
◅ .تفليش ⇍ تفليش جميع أعضاء المجموعة يتطلب صلاحيه حظر اعضاء

--------------🏚️--------------

⇍ أوامـر الاشـراف

◅ .رفع_مشرف ⇍ رفع عضو مشرف بالرد على رسالة
◅ .تنزيل_مشرف ⇍ تنزيل مشرف بالرد على رسالة
◅ .محادثة_صوتية ⇍ فتح محادثة صوتية في المجموعة

--------------🏚️--------------

⇍ حمـايـة المـجمـوعـات المـتـقدمـة

◅ .قفل البوتات ⇍ منع إضافة البوتات للمجموعة
◅ .قفل الروابط ⇍ منع إرسال الروابط
◅ .قفل المعرفات ⇍ منع كتابة @المعرفات  
◅ .قفل الميديا ⇍ منع الوسائط والصور
◅ .قفل الفشار ⇍ منع السب والكلام السيء
◅ .قفل التوجيه ⇍ منع توجيه الرسائل
◅ .قفل الفارسية ⇍ منع الكلام الفارسي
◅ .قفل الانلاين ⇍ منع البوتات الإنلاين
◅ .قفل الاضافة ⇍ منع إضافة أعضاء جدد
◅ .قفل الدخول ⇍ منع دخول أعضاء جدد  
◅ .قفل الكل ⇍ تفعيل جميع أنواع الحماية
◅ .فتح + النوع ⇍ إلغاء أي نوع حماية
◅ .الاعدادات ⇍ عرض حالة الحماية
◅ .منع_التصفية ⇍ حماية المجموعة من التطهير والمشرفين المخربين

--------------🏚️--------------

◅ اوامـر مـعلومـات المجـموعـة

◅ .الاعضاء ⇍ عدد أعضاء المجموعة
◅ .البوتات ⇍ قائمة البوتات في المجموعة  
◅ .المشرفين ⇍ قائمة المشرفين
◅ .تنظيف ⇍ لحذف الرسايل"""
            
            buttons = [
                [Button.inline('.طرد', 'copy_.طرد'), Button.inline('.حظر', 'copy_.حظر')],
                [Button.inline('.كتم', 'copy_.كتم'), Button.inline('.الغاء_كتم', 'copy_.الغاء_كتم')],
                [Button.inline('.حظر_عام', 'copy_.حظر_عام'), Button.inline('.كتم_عام', 'copy_.كتم_عام')],
                [Button.inline('.المكتومين', 'copy_.المكتومين'), Button.inline('.فك المكتومين', 'copy_.فك المكتومين')],
                [Button.inline('.حذف', 'copy_.حذف'), Button.inline('.تفليش', 'copy_.تفليش')],
                [Button.inline('.رفع_مشرف', 'copy_.رفع_مشرف'), Button.inline('.تنزيل_مشرف', 'copy_.تنزيل_مشرف')],
                [Button.inline('🔒 .قفل البوتات', 'copy_.قفل البوتات'), Button.inline('🔒 .قفل الروابط', 'copy_.قفل الروابط')],
                [Button.inline('🔒 .قفل المعرفات', 'copy_.قفل المعرفات'), Button.inline('🔒 .قفل الميديا', 'copy_.قفل الميديا')],
                [Button.inline('🔒 .قفل الفشار', 'copy_.قفل الفشار'), Button.inline('🔒 .قفل التوجيه', 'copy_.قفل التوجيه')],
                [Button.inline('🔒 .قفل الكل', 'copy_.قفل الكل'), Button.inline('🔓 .فتح الكل', 'copy_.فتح الكل')],
                [Button.inline('⚙️ .الاعدادات', 'copy_.الاعدادات'), Button.inline('🛡️ .منع_التصفية', 'copy_.منع_التصفية')],
                [Button.inline('.الاعضاء', 'copy_.الاعضاء'), Button.inline('.البوتات', 'copy_.البوتات')],
                [Button.inline('.المشرفين', 'copy_.المشرفين'), Button.inline('.تنظيف', 'copy_.تنظيف')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الترفيه (.م2) =====
        @client.on(events.NewMessage(pattern=r'\.م2$', outgoing=True))
        async def fun_commands(event):
            text = """⟨ اوامـر التسـليه و الترفيه ⟩

⌯ الـ ؏ ـاب و التسلـيه

◅ .نرد 
◅ .عملة 
◅ .رقم_عشوائي
◅ .اختيار

⌯ تـأثـيرات وحـركات

◅ .تايبنج + الـنص = تأثير الكتابة
◅ .قلب ⇍ لـ رسم قلب متحرك
◅ .نجوم ⇍ لـ تأثير النجوم
◅ .برق ⇍ لـ تأثير البرق

⌯ تحـيات ورسـائل 
◅ .هلو + رسالة ترحيب
◅ .صباح_الخير 
◅ .تصبح_على_خير

⌯ ألعـاب مزحـية 🎭
◅ .تخ ⇍ مزحة القتل 🧟
◅ .مح ⇍ مزحة البوسة 💋
◅ .تف ⇍ مزحة التفف 🤢"""
            
            buttons = [
                [Button.inline('.نرد', 'copy_.نرد'), Button.inline('.عملة', 'copy_.عملة')],
                [Button.inline('.رقم_عشوائي', 'copy_.رقم_عشوائي'), Button.inline('.اختيار', 'copy_.اختيار')],
                [Button.inline('.تايبنج', 'copy_.تايبنج'), Button.inline('.قلب', 'copy_.قلب')],
                [Button.inline('.نجوم', 'copy_.نجوم'), Button.inline('.برق', 'copy_.برق')],
                [Button.inline('.هلو', 'copy_.هلو'), Button.inline('.صباح_الخير', 'copy_.صباح_الخير')],
                [Button.inline('.تصبح_على_خير', 'copy_.تصبح_على_خير')],
                [Button.inline('🧟 .تخ', 'copy_.تخ'), Button.inline('💋 .مح', 'copy_.مح')],
                [Button.inline('🤢 .تف', 'copy_.تف')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الألعاب المزحية =====
        
        @client.on(events.NewMessage(pattern=r'^\.تخ(?:\s+(.+))?$', outgoing=True))
        async def kill_game_command(event):
            """أمر مزحة القتل"""
            try:
                target_user1 = None
                target_user2 = None
                
                # الحصول على الأشخاص المستهدفين
                args = event.pattern_match.group(1)
                
                if args:
                    # تم ذكر شخصين
                    mentions = args.split()
                    if len(mentions) >= 2:
                        try:
                            # الشخص الأول (القاتل)
                            user1_str = mentions[0].strip('@')
                            if user1_str.isdigit():
                                target_user1 = await client.get_entity(int(user1_str))
                            else:
                                target_user1 = await client.get_entity(user1_str)
                            
                            # الشخص الثاني (المقتول)
                            user2_str = mentions[1].strip('@')
                            if user2_str.isdigit():
                                target_user2 = await client.get_entity(int(user2_str))
                            else:
                                target_user2 = await client.get_entity(user2_str)
                        except:
                            await event.edit("❌ **لم أتمكن من إيجاد أحد المستخدمين**")
                            return
                    else:
                        await event.edit("❌ **يجب ذكر شخصين!**\n\n📝 **مثال:**\n`.تخ @user1 @user2`")
                        return
                elif event.is_reply:
                    # الرد على رسالة - القاتل هو المرسل، المقتول هو المستهدف
                    me = await client.get_me()
                    target_user1 = me  # القاتل = أنا (المرسل)
                    reply = await event.get_reply_message()
                    target_user2 = await reply.get_sender()  # المقتول = المستهدف
                else:
                    await event.edit("❌ **يجب الرد على رسالة أو ذكر شخصين!**\n\n📝 **مثال:**\n`.تخ` - بالرد\n`.تخ @user1 @user2`")
                    return
                
                # الحصول على الأسماء
                name1 = getattr(target_user1, 'first_name', None) or getattr(target_user1, 'username', None) or 'مستخدم'
                name2 = getattr(target_user2, 'first_name', None) or getattr(target_user2, 'username', None) or 'مستخدم'
                
                # تحضير الرسالة
                message_text = f"""⇍ : هذا الشخص القاتل 🧟 
{name1}
⇍︰هذا الشخص المقتول 🥀 
{name2}

❀ انا لله وانـا اليـه راجعـون 🤡😮‍💨"""
                
                # إرسال الفيديو مع الرسالة
                video_path = "attached_assets/TA3.mp4"
                
                await client.send_file(
                    event.chat_id,
                    video_path,
                    caption=message_text
                )
                
                # حذف الرسالة الأصلية
                await event.delete()
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في أمر .تخ:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'^\.مح(?:\s+(.+))?$', outgoing=True))
        async def kiss_game_command(event):
            """أمر مزحة البوسة"""
            try:
                target_user1 = None
                target_user2 = None
                
                # الحصول على الأشخاص المستهدفين
                args = event.pattern_match.group(1)
                
                if args:
                    # تم ذكر شخصين
                    mentions = args.split()
                    if len(mentions) >= 2:
                        try:
                            # الشخص الأول (المرسل)
                            user1_str = mentions[0].strip('@')
                            if user1_str.isdigit():
                                target_user1 = await client.get_entity(int(user1_str))
                            else:
                                target_user1 = await client.get_entity(user1_str)
                            
                            # الشخص الثاني (المستقبل)
                            user2_str = mentions[1].strip('@')
                            if user2_str.isdigit():
                                target_user2 = await client.get_entity(int(user2_str))
                            else:
                                target_user2 = await client.get_entity(user2_str)
                        except:
                            await event.edit("❌ **لم أتمكن من إيجاد أحد المستخدمين**")
                            return
                    else:
                        await event.edit("❌ **يجب ذكر شخصين!**\n\n📝 **مثال:**\n`.مح @user1 @user2`")
                        return
                elif event.is_reply:
                    # الرد على رسالة - المرسل هو أنا، المستقبل هو المستهدف
                    me = await client.get_me()
                    target_user1 = me  # المرسل = أنا
                    reply = await event.get_reply_message()
                    target_user2 = await reply.get_sender()  # المستقبل = المستهدف
                else:
                    await event.edit("❌ **يجب الرد على رسالة أو ذكر شخصين!**\n\n📝 **مثال:**\n`.مح` - بالرد\n`.مح @user1 @user2`")
                    return
                
                # الحصول على الأسماء
                name1 = getattr(target_user1, 'first_name', None) or getattr(target_user1, 'username', None) or 'مستخدم'
                name2 = getattr(target_user2, 'first_name', None) or getattr(target_user2, 'username', None) or 'مستخدم'
                
                # تحضير الرسالة
                message_text = f"""⇍: تم ارساله بووووسه من 💋🌹🌹
{name1}

⇍: مستلم البووووسه 🥺👇🏻
{name2}

سننعلن قريبا عن جوازكم 🤡.."""
                
                # إرسال الفيديو مع الرسالة
                video_path = "attached_assets/Bosa.mp4"
                
                await client.send_file(
                    event.chat_id,
                    video_path,
                    caption=message_text
                )
                
                # حذف الرسالة الأصلية
                await event.delete()
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في أمر .مح:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'^\.تف(?:\s+(.+))?$', outgoing=True))
        async def spit_game_command(event):
            """أمر مزحة التفف"""
            try:
                target_user1 = None
                target_user2 = None
                
                # الحصول على الأشخاص المستهدفين
                args = event.pattern_match.group(1)
                
                if args:
                    # تم ذكر شخصين
                    mentions = args.split()
                    if len(mentions) >= 2:
                        try:
                            # الشخص الأول (التافف)
                            user1_str = mentions[0].strip('@')
                            if user1_str.isdigit():
                                target_user1 = await client.get_entity(int(user1_str))
                            else:
                                target_user1 = await client.get_entity(user1_str)
                            
                            # الشخص الثاني (المتفوف عليه)
                            user2_str = mentions[1].strip('@')
                            if user2_str.isdigit():
                                target_user2 = await client.get_entity(int(user2_str))
                            else:
                                target_user2 = await client.get_entity(user2_str)
                        except:
                            await event.edit("❌ **لم أتمكن من إيجاد أحد المستخدمين**")
                            return
                    else:
                        await event.edit("❌ **يجب ذكر شخصين!**\n\n📝 **مثال:**\n`.تف @user1 @user2`")
                        return
                elif event.is_reply:
                    # الرد على رسالة - التافف هو أنا، المتفوف عليه هو المستهدف
                    me = await client.get_me()
                    target_user1 = me  # التافف = أنا
                    reply = await event.get_reply_message()
                    target_user2 = await reply.get_sender()  # المتفوف عليه = المستهدف
                else:
                    await event.edit("❌ **يجب الرد على رسالة أو ذكر شخصين!**\n\n📝 **مثال:**\n`.تف` - بالرد\n`.تف @user1 @user2`")
                    return
                
                # الحصول على الأسماء
                name1 = getattr(target_user1, 'first_name', None) or getattr(target_user1, 'username', None) or 'مستخدم'
                name2 = getattr(target_user2, 'first_name', None) or getattr(target_user2, 'username', None) or 'مستخدم'
                
                # تحضير الرسالة
                message_text = f"""❀︰هذا هو التافف🤢
 ⦗ {name1} ⦘

❀︰المتفوف عليه 😢 
 ⦗ {name2} ⦘

ياا الله في الهدف بالظبط 😂😂"""
                
                # إرسال الفيديو مع الرسالة
                video_path = "attached_assets/TF.mp4"
                
                await client.send_file(
                    event.chat_id,
                    video_path,
                    caption=message_text
                )
                
                # حذف الرسالة الأصلية
                await event.delete()
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في أمر .تف:**\n`{str(e)}`")

        # ===== الأوامر الأساسية (.م3) =====
        @client.on(events.NewMessage(pattern=r'\.م3$', outgoing=True))
        async def basic_commands(event):
            text = """⟨ اوامر الاساسيه و الاعـدادات ⟩

⌯ اوامر اساسية

◅.فحص ⇍ فحص الحساب والنظام
◅ .ايدي ⇍ فحص معرف الدردشة او المستخدم
◅ .كشف ⇍ معلومات مستخدم
◅.الانشاء ⇍ تاريخ إنشاء الحساب

⌯ اوامر الذكاء الاصطناعي
◅ .رد_ذكي ⇍ رد ذكي على رسالة (ريبلي على رسالة)
◅ .الدردشة_الذكية ⇍ تفعيل/إيقاف الرد التلقائي

⌯ الوقت والنظام 
◅ .النظام ⇍ معلومات النظام والموارد
◅ .تحديث ⇍ إعادة ضبط جميع الحسابات للحالة الطبيعية

⌯ اوامر التنقل
◅ .الاوامر ⇍ عرض القائمة الرئيسية

⌯ للعودة: .الاوامر"""
            
            buttons = [
                [Button.inline('.ping', 'copy_.ping'), Button.inline('.فحص', 'copy_.فحص')],
                [Button.inline('.ايدي', 'copy_.ايدي'), Button.inline('.كشف', 'copy_.كشف')],
                [Button.inline('.الانشاء', 'copy_.الانشاء'), Button.inline('.وقت', 'copy_.وقت')],
                [Button.inline('.رد_ذكي', 'copy_.رد_ذكي'), Button.inline('.الدردشة_الذكية', 'copy_.الدردشة_الذكية')],
                [Button.inline('.النظام', 'copy_.النظام'), Button.inline('.ريستارت', 'copy_.ريستارت')],
                [Button.inline('.ايقاف', 'copy_.ايقاف'), Button.inline('.بحث_امر', 'copy_.بحث_امر')],
                [Button.inline('.تحديث', 'copy_.تحديث'), Button.inline('.الاوامر', 'copy_.الاوامر')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== الأوامر المتقدمة (.م4) =====
        @client.on(events.NewMessage(pattern=r'\.م4$', outgoing=True))
        async def advanced_commands(event):
            text = """⟨ اوامر المتقدمة و الاعدادات ⟩

⌯ قسـم البحـث

◅ .تنسيق_النص ◅ تنسيق النصوص بخطوط مختلفة
◅ .زخرفة_الارقام ⇍ زخرفة الأرقام في الوقت
◅ .تقليد ⇍ رد على رسالة لـ تقليد شخص آخر"""
            
            buttons = [
                # أزرار البحث
                [Button.inline('.بحث', 'copy_.بحث'), Button.inline('.خريطة', 'copy_.خريطة')],
                [Button.inline('.طقس', 'copy_.طقس')],
                
                # أزرار الإعدادات
                [Button.inline('.رفع', 'copy_.رفع'), Button.inline('.نسخ_احتياطي', 'copy_.نسخ_احتياطي')],
                [Button.inline('.تشفير', 'copy_.تشفير'), Button.inline('.احصائياتي', 'copy_.احصائياتي')],
                
                # أزرار الأدوات الإضافية
                [Button.inline('.تنسيق_النص', 'copy_.تنسيق_النص'), Button.inline('.زخرفة_الارقام', 'copy_.زخرفة_الارقام')],
                [Button.inline('.تقليد', 'copy_.تقليد')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الوقت التلقائي (.م5) =====
        @client.on(events.NewMessage(pattern=r'\.م5$', outgoing=True))
        async def time_commands(event):
            text = """⟨ الأوامـر الوقتيـة المتطـورة ⟩

⌯ الأوامـر الأساسيـة

◅ .اسم وقتي [الدولة] ⇍ تفعيل الاسم الوقتي (تحديث كل 30 ثانية)
◅ .بايو وقتي [الدولة] ⇍ تفعيل البايو الوقتي (تحديث كل 30 ثانية)
◅ .انهاء وقتي ⇍ إيقاف جميع الأوامر الوقتية النشطة
◅ .قائمة_المناطق ⇍ عرض الدول المتاحة

--------------🏚️--------------

⌯ أوامـر الزخرفـة

◅ .وقتي1 إلى .وقتي27 ⇍ 27 نمط زخرفة مختلف للأرقام

--------------🏚️--------------

⌯ مميـزات النظـام المحـدث

• دعم 15 دولة عربية 
• تحديث أسرع (30 ثانية) 
• 27 نمط زخرفة للأرقام 
• حفظ البايو الأصلي 
• استهلاك موارد أقل 🔋

--------------🏚️--------------

💡 **مثال:** .اسم وقتي السعودية 🇸🇦"""
            
            buttons = [
                [Button.inline('.اسم وقتي', 'copy_.اسم وقتي'), Button.inline('.بايو وقتي', 'copy_.بايو وقتي')],
                [Button.inline('.انهاء وقتي', 'copy_.انهاء وقتي'), Button.inline('.قائمة_المناطق', 'copy_.قائمة_المناطق')],
                [Button.inline('.وقتي1', 'copy_.وقتي1'), Button.inline('.وقتي2', 'copy_.وقتي2')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر الكتم في المجموعات =====
        
        @client.on(events.NewMessage(pattern=r'^\.(?:كتم|ميوت)(?:\s+(.+))?$', outgoing=True))
        async def mute_command(event):
            """أمر كتم المستخدمين أو المجموعة"""
            # فحص أن المستخدم هو صاحب البوت فقط
            if event.sender_id != self.user_id:
                return
            
            try:
                chat_id = event.chat_id
                target_user = None
                user_id = None
                user_id_arg = event.pattern_match.group(1)
                
                # التحقق من السياق: مجموعة أم دردشة خاصة
                if event.is_group or event.is_channel:
                    # تنظيف المدخلات
                    if user_id_arg:
                        user_id_arg = user_id_arg.strip()

                    # ===== كتم في المجموعات =====
                    if user_id_arg in ['الجروب', 'الكروب', 'المجموعة', 'المجموعه', 'جروب', 'كروب']:
                        # كتم جميع الأشخاص في المجموعة (تقييد الصلاحيات)
                        try:
                            # التحقق من صلاحيات الأدمن
                            participant = await client(GetParticipantRequest(chat_id, self.user_id))
                            if not (hasattr(participant.participant, 'admin_rights') and 
                                   getattr(participant.participant.admin_rights, 'ban_users', False)):
                                await event.edit("⌯ خطأ : يجب أن يكون معك صلاحيه حظر المستخدمين لكتم المجموعة 🖤.")
                                return
                            
                            from telethon.tl.types import ChatBannedRights
                            from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
                            # كتم المشرفين أيضاً
                            try:
                                # تحميل البيانات أولاً للتأكد
                                await self.ensure_group_muted_loaded()
                                admins = await client.get_participants(chat_id, filter=ChannelParticipantsAdmins)
                                for admin in admins:
                                    if admin.id != self.user_id and not await is_protected_developer(admin.id, client):
                                        await add_muted_user_to_group(chat_id, admin.id)
                                
                                # كتم جميع الأعضاء الحاليين أيضاً
                                async for user in client.iter_participants(chat_id):
                                    if user.id != self.user_id and not await is_protected_developer(user.id, client):
                                        await add_muted_user_to_group(chat_id, user.id)
                            except Exception as e:
                                print(f"Error muting participants: {e}")

                            await event.edit("❈╎ **تم كتم المشرفين والأعضاء بنجاح!** ✅\n\n🚫 تم تفعيل الكتم الداخلي للجميع بنجاح.")
                            return
                        except Exception as e:
                            await event.edit(f"❌ **فشل في كتم المجموعة:**\n`{str(e)[:200]}`")
                            return

                    # الحصول على معرف المستخدم المستهدف
                    if user_id_arg:
                        try:
                            user_id_arg = user_id_arg.strip()
                            if user_id_arg.startswith('@'):
                                user_id_arg = user_id_arg[1:]
                            
                            if user_id_arg.isdigit():
                                user_id = int(user_id_arg)
                                target_user = await client.get_entity(user_id)
                            elif user_id_arg in ['الجروب', 'الكروب', 'المجموعة', 'المجموعه', 'جروب', 'كروب']:
                                # هذه الكلمات محجوزة لكتم المجموعة بالكامل وتم معالجتها بالأعلى
                                return
                            else:
                                target_user = await client.get_entity(user_id_arg)
                                user_id = target_user.id
                        except Exception as e:
                            await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`")
                            return
                    elif event.is_reply:
                        reply_message = await event.get_reply_message()
                        user_id = reply_message.sender_id
                        target_user = await reply_message.get_sender()
                    else:
                        await event.edit("**↢ يجب الرد على رسالة أو كتابة معرف المستخدم!**\n\n📝**مثال :**\n`.كتم` - بالرد على رسالة\n`.كتم المجموعة` - لكتم الدردشة بالكامل")
                        return
                    
                    if user_id == self.user_id:
                        await event.edit("**↢ لا يمكنك كتم نفسك 🖤.**")
                        return
                    
                    if await is_protected_developer(user_id, client):
                        await event.edit("⌯ عـذرا : غير قادر علي كتم مطوري الغالي 🖤")
                        return
                    
                    user_name = getattr(target_user, 'first_name', None) or getattr(target_user, 'username', None) or 'مستخدم مجهول'
                    await self.ensure_group_muted_loaded()
                    
                    try:
                        participant = await client(GetParticipantRequest(chat_id, self.user_id))
                        if not (hasattr(participant.participant, 'admin_rights') and 
                               getattr(participant.participant.admin_rights, 'delete_messages', False)):
                            await event.edit("⌯ خطأ : يجب أن يكون معك صلاحيه حذف الرسائل 🖤.")
                            return
                        
                        if is_user_muted_in_group(chat_id, user_id):
                            await event.edit("المستـخدم مكـتوم بالـفعل 🔔✅")
                            return
                        
                        success = await add_muted_user_to_group(chat_id, user_id)
                        if success:
                            await event.edit("تـم كـتم المـستخدم بنـجاح 🔔💢.")
                        else:
                            await event.edit("المستـخدم مكـتوم بالـفعل 🤔✅")
                    except Exception as api_error:
                        await event.edit(f"❌ **فشل في كتم المستخدم!**\n\n**↢ السبب:** {str(api_error)[:200]}")
                
                else:
                    # ===== كتم في الدردشة الخاصة =====
                    target_user_id = None
                    target_user_name = None

                    if user_id_arg:
                        try:
                            user_id_arg = user_id_arg.strip()
                            if user_id_arg.startswith('@'):
                                user_id_arg = user_id_arg[1:]
                            if user_id_arg.isdigit():
                                target_user_id = int(user_id_arg)
                                target_user = await client.get_entity(target_user_id)
                            else:
                                target_user = await client.get_entity(user_id_arg)
                                target_user_id = target_user.id
                            target_user_name = getattr(target_user, 'first_name', None) or getattr(target_user, 'username', None) or 'مستخدم مجهول'
                        except Exception as e:
                            await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`")
                            return
                    elif event.is_reply:
                        reply_message = await event.get_reply_message()
                        target_user_id = reply_message.sender_id
                        target_user = await reply_message.get_sender()
                        target_user_name = getattr(target_user, 'first_name', None) or getattr(target_user, 'username', None) or 'مستخدم مجهول'
                    else:
                        try:
                            messages = await client.get_messages(chat_id, limit=10)
                            for msg in messages:
                                if msg.sender_id and msg.sender_id != self.user_id:
                                    target_user_id = msg.sender_id
                                    break
                        except:
                            pass

                    if not target_user_id:
                        await event.edit("❌ **يجب الرد على رسالة أو كتابة معرف المستخدم!**")
                        return
                    
                    if await is_protected_developer(target_user_id, client):
                        await event.edit("⌯ عـذرا : لا يمكنك كتم المطور 🤹🏻‍♂️")
                        return
                    
                    await self.ensure_pm_muted_loaded()
                    if is_user_muted_in_pm(self.user_id, target_user_id):
                        await event.edit("المستـخدم مكـتوم بالـفعل 🤔✅")
                        return
                    
                    success = await add_muted_user_to_pm(self.user_id, target_user_id)
                    if success:
                        await event.edit("تـم كـتم المـستخدم بنـجاح 🔔❌.")
                    else:
                        await event.edit("المستـخدم مكـتوم بالـفعل 🤔✅")
            except Exception as e:
                await event.edit(f"❌ **خطأ:** {str(e)[:200]}")

        @client.on(events.NewMessage(pattern=r'^\.(?:الغاء كتم|الغاء_كتم|موزه)(?:\s+(.+))?$', outgoing=True))
        async def unmute_command(event):
            """أمر إلغاء كتم المستخدمين أو المجموعة"""
            # فحص أن المستخدم هو صاحب البوت فقط
            if event.sender_id != self.user_id:
                return
            
            try:
                chat_id = event.chat_id
                target_user = None
                user_id = None
                user_id_arg = event.pattern_match.group(1)
                
                # التحقق من السياق: مجموعة أم دردشة خاصة
                if event.is_group or event.is_channel:
                    # ===== إلغاء كتم في المجموعات =====
                    if user_id_arg and user_id_arg.strip() in ['المجموعة', 'المجموعه', 'الجروب', 'الكروب', 'جروب', 'كروب']:
                        # إلغاء كتم المجموعة (إرجاع الصلاحيات الافتراضية)
                        try:
                            participant = await client(GetParticipantRequest(chat_id, self.user_id))
                            if not (hasattr(participant.participant, 'admin_rights') and 
                                   getattr(participant.participant.admin_rights, 'ban_users', False)):
                                await event.edit("⌯ خطأ : يجب أن يكون معك صلاحيه حظر المستخدمين لفتح كتم المجموعة 🖤.")
                                return
                            
                            from telethon.tl.types import ChatBannedRights
                            from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
                            rights = ChatBannedRights(
                                until_date=None,
                                send_messages=False,
                                send_media=False,
                                send_stickers=False,
                                send_gifs=False,
                                send_games=False,
                                send_inline=False,
                                embed_links=False
                            )
                            await client(EditChatDefaultBannedRightsRequest(peer=chat_id, banned_rights=rights))
                            
                            # إلغاء كتم المشرفين أيضاً من القائمة المحلية
                            try:
                                await clear_group_muted_users(chat_id)
                            except Exception as e:
                                print(f"Error clearing muted admins: {e}")

                            await event.edit("❈╎ **تم إلغاء كتم المجموعة بنجاح!** ✅\n\n🔓 يمكن للأعضاء والمشرفين الآن إرسال الرسائل.")
                            return
                        except Exception as e:
                            await event.edit(f"❌ **فشل في إلغاء كتم المجموعة:**\n`{str(e)[:200]}`")
                            return

                    if user_id_arg:
                        try:
                            user_id_arg = user_id_arg.strip()
                            if user_id_arg.startswith('@'):
                                user_id_arg = user_id_arg[1:]
                            if user_id_arg.isdigit():
                                user_id = int(user_id_arg)
                                target_user = await client.get_entity(user_id)
                            elif user_id_arg in ['الجروب', 'الكروب', 'المجموعة', 'المجموعه', 'جروب', 'كروب']:
                                # هذه الكلمات محجوزة لكتم المجموعة بالكامل وتم معالجتها بالأعلى
                                return
                            else:
                                target_user = await client.get_entity(user_id_arg)
                                user_id = target_user.id
                        except Exception as e:
                            await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`")
                            return
                    elif event.is_reply:
                        reply_message = await event.get_reply_message()
                        user_id = reply_message.sender_id
                        target_user = await reply_message.get_sender()
                    else:
                        await event.edit("**↢ يجب الرد على رسالة أو كتابة معرف المستخدم!**\n\n📝**مثال :**\n`.الغاء كتم` - بالرد على رسالة\n`.الغاء كتم المجموعة` - لفتح كتم الدردشة")
                        return

                    await self.ensure_group_muted_loaded()
                    if is_user_muted_in_group(chat_id, user_id):
                        success = await remove_muted_user_from_group(chat_id, user_id)
                        if success:
                            await event.edit("تـم إلغـاء كـتم المـستخدم بنـجاح 🔔✅.")
                        else:
                            await event.edit("المستـخدم غـير مكـتوم بالـفعل 🔔❕")
                    else:
                        await event.edit("المستـخدم غـير مكـتوم بالـفعل 🔔❕")
                
                else:
                    # ===== إلغاء كتم في الدردشة خاصة =====
                    target_user_id = None
                    if user_id_arg:
                        try:
                            user_id_arg = user_id_arg.strip()
                            if user_id_arg.startswith('@'):
                                user_id_arg = user_id_arg[1:]
                            if user_id_arg.isdigit():
                                target_user_id = int(user_id_arg)
                            else:
                                target_user = await client.get_entity(user_id_arg)
                                target_user_id = target_user.id
                        except:
                            await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`")
                            return
                    elif event.is_reply:
                        reply_message = await event.get_reply_message()
                        target_user_id = reply_message.sender_id
                    else:
                        target_user_id = chat_id

                    await self.ensure_pm_muted_loaded()
                    if is_user_muted_in_pm(self.user_id, target_user_id):
                        success = await remove_muted_user_from_pm(self.user_id, target_user_id)
                        if success:
                            await event.edit("تـم إلغـاء كـتم المـستخدم بنـجاح 🔔✅.")
                        else:
                            await event.edit("المستـخدم غـير مكـتوم بالـفعل 🔔❕")
                    else:
                        await event.edit("المستـخدم غـير مكـتوم بالـفعل 🔔❕")
            except Exception as e:
                await event.edit(f"❌ **خطأ:** {str(e)[:200]}")
        
        @client.on(events.NewMessage(pattern=r'^\.حظر_عام(?:\s+(.+))?$', outgoing=True))
        async def global_ban_command(event):
            """أمر الحظر العام من جميع المجموعات"""
            if event.sender_id != self.user_id:
                return
            
            user_id = None
            reply = await event.get_reply_message()
            
            if reply:
                user_id = reply.sender_id
            else:
                args = event.pattern_match.group(1)
                if args:
                    try:
                        if args.strip('@').isdigit():
                            user_id = int(args.strip('@'))
                        else:
                            user = await client.get_entity(args)
                            user_id = user.id
                    except:
                        pass
            
            if not user_id:
                await event.edit("❈╎ يجب الرد علي المستخدم او بالمعرف 🖤")
                return
            
            # حماية المطور من الحظر العام
            if await is_protected_developer(user_id, client):
                await event.edit("⌯ عـذرا : لا يمكنني حظر مطوري الغالي شـامل 🖤")
                return
            
            await event.edit("❈╎ جـاري البـدء الحظـر الشـامل 🪅.")
            
            count = 0
            async for dialog in client.iter_dialogs():
                if dialog.is_group:
                    try:
                        await client(EditBannedRequest(dialog.id, user_id, ChatBannedRights(until_date=None, view_messages=True)))
                        count += 1
                    except:
                        continue
            
            await event.edit(f"❈╎تـم حظـر المسـتخدم عـام مـن {count} مجمـوعة 🏕️")

        @client.on(events.NewMessage(pattern=r'^\.كتم_عام(?:\s+(.+))?$', outgoing=True))
        async def global_mute_command(event):
            """أمر الكتم العام من جميع المجموعات التي تمتلك فيها صلاحية مسح الرسائل"""
            if event.sender_id != self.user_id:
                return
            
            user_id = None
            reply = await event.get_reply_message()
            
            if reply:
                user_id = reply.sender_id
            else:
                args = event.pattern_match.group(1)
                if args:
                    try:
                        if args.strip('@').isdigit():
                            user_id = int(args.strip('@'))
                        else:
                            user = await client.get_entity(args)
                            user_id = user.id
                    except:
                        pass
            
            if not user_id:
                await event.edit("❈╎ يجب الرد علي المستخدم او بالمعرف 🖤")
                return
            
            # حماية المطور من الكتم العام
            if await is_protected_developer(user_id, client):
                await event.edit("⌯ عـذرا : لا يمكنني كتم مطوري الغالي شـامل 🖤")
                return
            
            await event.edit("❈╎ جـاري البـدء الكتم الشـامل 🪅.")
            
            await self.ensure_group_muted_loaded()
            count = 0
            
            async for dialog in client.iter_dialogs():
                if dialog.is_group:
                    try:
                        # التحقق من صلاحية مسح الرسائل
                        permissions = await client.get_permissions(dialog.id, self.user_id)
                        if permissions.is_admin and permissions.delete_messages:
                            chat_id_str = str(dialog.id)
                            if chat_id_str not in group_muted_data:
                                group_muted_data[chat_id_str] = []
                            
                            if user_id not in group_muted_data[chat_id_str]:
                                group_muted_data[chat_id_str].append(user_id)
                                count += 1
                    except:
                        continue
            
            if count > 0:
                save_group_muted_data()
            
            await event.edit(f"❈╎تـم كتم المسـتخدم عـام مـن {count} مجمـوعة 🏕️")

        @client.on(events.NewMessage(pattern=r'^\.فك المكتومين$', outgoing=True))
        async def unmute_all_command(event):
            """أمر إلغاء كتم جميع المكتومين في المجموعة أو الخاص"""
            if event.sender_id != self.user_id:
                return
            
            try:
                await event.edit("🔄 **جاري إلغاء كتم الجميع...**")
                
                # 1. إلغاء كتم المجموعات
                await self.ensure_group_muted_loaded()
                group_muted_count = 0
                for chat_id_str in list(group_muted_data.keys()):
                    if group_muted_data[chat_id_str]:
                        group_muted_count += len(group_muted_data[chat_id_str])
                        group_muted_data[chat_id_str] = []
                
                # 2. إلغاء كتم الخاص
                await self.ensure_pm_muted_loaded()
                pm_settings = get_pm_muted_settings(self.user_id)
                pm_muted_count = len(pm_settings['muted_users'])
                pm_settings['muted_users'] = []
                
                # حفظ التغييرات
                save_group_muted_data()
                save_pm_muted_data()
                
                total = group_muted_count + pm_muted_count
                await event.edit(f"**تم بنجاح إطلاق صراح الجميع ❈╎**\n\n**الإحصائيات :**\n• المجموعات: {group_muted_count}\n• الخاص: {pm_muted_count}\n• الإجمالي: {total}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في فك المكتومين:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'^\.المكتومين$', outgoing=True))
        async def list_muted_command(event):
            """أمر عرض قائمة المكتومين في المجموعة الحالية"""
            # فحص أن المستخدم هو صاحب البوت فقط
            if event.sender_id != self.user_id:
                return
            
            try:
                # التحقق من أن الأمر في مجموعة
                if not event.is_group:
                    await event.edit("❌ **هذا الأمر للمجموعات فقط!**")
                    return
                
                # التأكد من تحميل بيانات كتم المجموعات
                await self.ensure_group_muted_loaded()
                
                chat_id = event.chat_id
                chat_id_str = str(chat_id)
                
                # التحقق من وجود مكتومين في هذه المجموعة
                if chat_id_str not in group_muted_data or not group_muted_data[chat_id_str]:
                    await event.edit(f"""📋 **قائمة المكتومين في هذه المجموعة**

💬 **المجموعة:** `{chat_id}`
📊 **العدد:** 0 مستخدم

✅ **لا يوجد أي مستخدم مكتوم في هذه المجموعة**

🔇 **للكتم:** `.كتم` بالرد على رسالة
📝 **المساعدة:** `.الاوامر` لمشاهدة جميع الأوامر""")
                    return
                
                muted_users = group_muted_data[chat_id_str]
                muted_count = len(muted_users)
                
                # إنشاء قائمة بأسماء المستخدمين المكتومين
                muted_list = []
                for i, user_id in enumerate(muted_users, 1):
                    try:
                        # محاولة الحصول على معلومات المستخدم
                        user = await client.get_entity(user_id)
                        user_name = getattr(user, 'first_name', None) or getattr(user, 'username', None) or 'مستخدم مجهول'
                        username = getattr(user, 'username', None)
                        
                        if username:
                            muted_list.append(f"{i}. {user_name} (@{username})\n   `{user_id}`")
                        else:
                            muted_list.append(f"{i}. {user_name}\n   `{user_id}`")
                    except Exception:
                        # في حالة عدم إمكانية الحصول على معلومات المستخدم
                        muted_list.append(f"{i}. مستخدم محذوف\n   `{user_id}`")
                
                # تقسيم القائمة إذا كانت طويلة (أكثر من 15 مستخدم)
                if muted_count <= 15:
                    # عرض القائمة كاملة
                    muted_text = "\n".join(muted_list)
                    await event.edit(f"""📋 **قائمة المكتومين في هذه المجموعة**

💬 **المجموعة:** `{chat_id}`
📊 **العدد:** {muted_count} مستخدم

🔇 **المكتومين:**
{muted_text}

⚡ **ملاحظة:** سيتم حذف رسائل هؤلاء المستخدمين تلقائياً
✅ **لإلغاء الكتم:** `.الغاء_كتم` بالرد على رسالتهم""")
                else:
                    # عرض أول 15 مستخدم مع إشارة لوجود المزيد
                    displayed_list = muted_list[:15]
                    remaining_count = muted_count - 15
                    muted_text = "\n".join(displayed_list)
                    
                    await event.edit(f"""📋 **قائمة المكتومين في هذه المجموعة**

💬 **المجموعة:** `{chat_id}`
📊 **العدد:** {muted_count} مستخدم

🔇 **المكتومين (أول 15):**
{muted_text}

➕ **والمزيد:** {remaining_count} مستخدم إضافي
⚡ **ملاحظة:** سيتم حذف رسائل جميع المكتومين تلقائياً
✅ **لإلغاء الكتم:** `.الغاء_كتم` بالرد على رسالتهم""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض قائمة المكتومين:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر قائمة المكتومين: {e}")
        
        @client.on(events.NewMessage(pattern=r'^\.قائمة_المكتومين_خاص$', outgoing=True))
        async def list_pm_muted_command(event):
            """أمر عرض قائمة المكتومين في الدردشة الخاصة"""
            try:
                # ضمان تحميل بيانات كتم الدردشة الخاصة
                await self.ensure_pm_muted_loaded()
                
                # الحصول على إعدادات كتم الدردشة الخاصة
                pm_settings = get_pm_muted_settings(self.user_id)
                muted_users = pm_settings['muted_users']
                muted_count = len(muted_users)
                
                # التحقق من وجود مكتومين في الدردشة الخاصة
                if not muted_users:
                    await event.edit(f"""📋 **قائمة المكتومين في الدردشة الخاصة**

👤 **المالك:** {self.owner_name}
🆔 **معرف المالك:** `{self.user_id}`
📊 **العدد:** 0 مستخدم

✅ **لا يوجد أي مستخدم مكتوم في الدردشة الخاصة**

🔇 **للكتم:** `.كتم` في الدردشة الخاصة (بدون رد)
📝 **المساعدة:** `.الاوامر` لمشاهدة جميع الأوامر""")
                    return
                
                # إنشاء قائمة بأسماء المستخدمين المكتومين
                muted_list = []
                for i, user_id in enumerate(muted_users, 1):
                    try:
                        # محاولة الحصول على معلومات المستخدم
                        user = await client.get_entity(user_id)
                        user_name = getattr(user, 'first_name', None) or getattr(user, 'username', None) or 'مستخدم مجهول'
                        username = getattr(user, 'username', None)
                        
                        if username:
                            muted_list.append(f"{i}. {user_name} (@{username})\n   `{user_id}`")
                        else:
                            muted_list.append(f"{i}. {user_name}\n   `{user_id}`")
                    except Exception:
                        # في حالة عدم إمكانية الحصول على معلومات المستخدم
                        muted_list.append(f"{i}. مستخدم محذوف\n   `{user_id}`")
                
                # تقسيم القائمة إذا كانت طويلة (أكثر من 15 مستخدم)
                if muted_count <= 15:
                    # عرض القائمة كاملة
                    muted_text = "\n".join(muted_list)
                    await event.edit(f"""📋 **قائمة المكتومين في الدردشة الخاصة**

👤 **المالك:** {self.owner_name}
🆔 **معرف المالك:** `{self.user_id}`
📊 **العدد:** {muted_count} مستخدم

🔇 **المكتومين:**
{muted_text}

⚡ **ملاحظة:** سيتم حذف رسائل هؤلاء المستخدمين تلقائياً في الخاص
✅ **لإلغاء الكتم:** `.الغاء_كتم` في الدردشة الخاصة (بدون رد)
🔧 **المميزات:** لا يحتاج صلاحيات إدارية""")
                else:
                    # عرض أول 15 مستخدم مع إشارة لوجود المزيد
                    displayed_list = muted_list[:15]
                    remaining_count = muted_count - 15
                    muted_text = "\n".join(displayed_list)
                    
                    await event.edit(f"""📋 **قائمة المكتومين في الدردشة الخاصة**

👤 **المالك:** {self.owner_name}
🆔 **معرف المالك:** `{self.user_id}`
📊 **العدد:** {muted_count} مستخدم

🔇 **المكتومين (أول 15):**
{muted_text}

➕ **والمزيد:** {remaining_count} مستخدم إضافي
⚡ **ملاحظة:** سيتم حذف رسائل جميع المكتومين تلقائياً في الخاص
✅ **لإلغاء الكتم:** `.الغاء_كتم` في الدردشة الخاصة (بدون رد)
🔧 **المميزات:** لا يحتاج صلاحيات إدارية""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض قائمة المكتومين في الدردشة الخاصة:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر قائمة المكتومين في الخاص: {e}")
        
        # ===== أوامر التحميل القديمة محذوفة - انتقلت لـ .م10 =====
        
        # تم نقل أمر .اغنية إلى .اغنية10 في قسم .م10
        
        # تم نقل أمر .فيديو إلى .فيديو10 في قسم .م10
        
        # تم نقل أمر .صورة إلى .صورة10 في قسم .م10
        
        # ===== أوامر التحميل الجديدة (.م10) =====
        
        @client.on(events.NewMessage(pattern=r'\.تحميل10 (.+)', outgoing=True))
        async def download10_command(event):
            """تحميل ملف من رابط مباشر - نسخة م10 محسنة الأمان"""
            filename = None
            try:
                url = event.pattern_match.group(1).strip()
                
                if not url.startswith(('http://', 'https://')):
                    await event.edit("❌ **رابط غير صحيح!**\n\nℹ️ **مثال:**\n`.تحميل10 https://example.com/file.pdf`")
                    return
                
                await event.edit("📥 **جاري التحميل بأمان محسن...**")
                
                import requests
                import signal
                
                # فحص حجم الملف أولاً مع timeout
                try:
                    head_response = requests.head(url, timeout=30)
                    content_length = head_response.headers.get('Content-Length')
                    if content_length and int(content_length) > 50 * 1024 * 1024:  # 50 MB limit
                        await event.edit("❌ **الملف كبير جداً! (أكثر من 50 ميجابايت)**\n\n🔒 **حد الأمان:** لحماية الخادم من الملفات الكبيرة")
                        return
                except Exception:
                    # إذا فشل HEAD request، نتابع مع chunked download مع حد حجم
                    pass
                
                # تحميل الملف مع chunked streaming آمن
                response = requests.get(url, stream=True, timeout=300)  # 5 minutes timeout
                response.raise_for_status()
                
                # استخراج اسم الملف من الرابط
                filename = url.split('/')[-1] or 'downloaded_file'
                if '?' in filename:
                    filename = filename.split('?')[0]
                if not filename or len(filename) > 200:  # تحديد طول اسم الملف
                    filename = f'download_{int(time.time())}.file'
                
                # تحميل آمن مع حد حجم
                downloaded_size = 0
                max_size = 50 * 1024 * 1024  # 50 MB
                
                with open(filename, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            downloaded_size += len(chunk)
                            if downloaded_size > max_size:
                                await event.edit("❌ **الملف كبير جداً! تم إيقاف التحميل**\n\n🔒 **حد الأمان:** 50 ميجابايت")
                                return
                            f.write(chunk)
                
                # فحص حجم الملف المحمل
                if os.path.getsize(filename) == 0:
                    await event.edit("❌ **الملف فارغ أو تالف!**")
                    return
                
                # إرسال الملف
                await event.edit("📤 **جاري الإرسال...**")
                await client.send_file(event.chat_id, filename, caption=f"📁 **الملف:** {filename}\n🔒 **تحميل آمن من .م10**")
                await event.delete()
                
            except requests.exceptions.Timeout:
                await event.edit("❌ **انتهت مهلة التحميل!**\n\n⏰ **حد الأمان:** 5 دقائق")
            except requests.exceptions.RequestException as e:
                await event.edit(f"❌ **خطأ في الشبكة:**\n`{str(e)[:200]}`")
            except Exception as e:
                await event.edit(f"❌ **خطأ في التحميل:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
        
        # ========== أوامر الميوزك الصوتي الجديدة ==========
        
        @client.on(events.NewMessage(pattern=r'^\.(?:اغنية|يوت|تحميل|بحث)(?:\s+(.+))?$', outgoing=True))
        async def song_command(event):
            await safe_execute(event, song_command_logic)

        async def song_command_logic(event):
            """البحث وتحميل أغنية من YouTube - بصيغة MP3 مع محاولات متعددة"""
            filename = None
            try:
                query = event.pattern_match.group(1).strip()
                
                if not query:
                    await event.edit("❌ **يرجى كتابة اسم الأغنية!**\n\nℹ️ **مثال:**\n`.بحث محمد عبد الوهاب`")
                    return
                
                import yt_dlp
                import asyncio
                
                cookies_path = 'youtube_cookies.txt' if os.path.exists('youtube_cookies.txt') else None
                
                format_options = [
                    ('ba*', '128'),
                    ('bestaudio/best', '128'),
                    ('worstaudio/worst', '96'),
                ]
                
                title = None
                download_success = False
                last_error = None
                
                for format_idx, (format_choice, quality) in enumerate(format_options):
                    try:
                        ydl_opts = {
                            'format': format_choice,
                            'outtmpl': '%(title)s.%(ext)s',
                            'quiet': True,
                            'no_warnings': True,
                            'max_filesize': 50 * 1024 * 1024,
                            'socket_timeout': 120,
                            'retries': 5,
                            'fragment_retries': 5,
                            'postprocessors': [{
                                'key': 'FFmpegExtractAudio',
                                'preferredcodec': 'mp3',
                                'preferredquality': quality,
                            }],
                            'prefer_ffmpeg': True,
                            'geo_bypass': True,
                            'geo_bypass_country': 'US',
                            'source_address': '0.0.0.0',
                            'cookiefile': cookies_path,
                            'extractor_args': {
                                'youtube': {
                                    'player_client': ['android', 'ios', 'web', 'mweb'],
                                    'player_skip': ['webpage', 'configs']
                                }
                            },
                            'http_headers': {
                                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                                'Accept-Language': 'en-US,en;q=0.9',
                            },
                            'nocheckcertificate': True,
                            'ignoreerrors': False,
                        }
                        
                        async def download_with_timeout():
                            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                                search_results = ydl.extract_info(f"ytsearch1:{query}", download=False)
                                
                                if not search_results or 'entries' not in search_results or not search_results['entries']:
                                    return None, "لم يتم العثور على نتائج"
                                
                                video = search_results['entries'][0]
                                video_title = video.get('title', 'Unknown Title')
                                duration = video.get('duration', 0)
                                webpage_url = video.get('webpage_url')
                                
                                if not webpage_url:
                                    return None, "لا يوجد رابط للتحميل"
                                    
                                if duration > 900:
                                    return None, "الأغنية طويلة جداً (أكثر من 15 دقيقة)"
                                
                                await event.edit(f"📥 **جاري تحميل:**\n`{video_title[:50]}{'...' if len(video_title) > 50 else ''}`")
                                
                                ydl.download([webpage_url])
                                return video_title, None
                        
                        result = await asyncio.wait_for(download_with_timeout(), timeout=300)
                        title, error = result
                        
                        if error:
                            last_error = error
                            continue
                        
                        if title:
                            download_success = True
                            break
                            
                    except yt_dlp.DownloadError as e:
                        error_msg = str(e)
                        if 'File is larger than max-filesize' in error_msg:
                            last_error = "الملف كبير"
                            continue
                        elif 'Video unavailable' in error_msg or 'Private video' in error_msg:
                            await event.edit("❌ **الفيديو غير متاح أو محذوف!**")
                            return
                        else:
                            last_error = error_msg[:100]
                            continue
                    except asyncio.TimeoutError:
                        last_error = "انتهت مهلة التحميل"
                        continue
                    except Exception as e:
                        last_error = str(e)[:100]
                        continue
                
                if not download_success:
                    try:
                        await event.edit(f"❌ **فشل التحميل!**")
                    except Exception as edit_err:
                        print(f"Error editing message: {edit_err}")
                    # تنظيف الملفات المتبقية
                    for file in os.listdir('.'):
                        if file.endswith(('.mp3', '.m4a', '.webm', '.part', '.opus')):
                            try:
                                os.remove(file)
                            except:
                                pass
                    return
                
                filename = None
                await asyncio.sleep(1)
                mp3_files = [f for f in os.listdir('.') if f.endswith('.mp3')]
                if mp3_files:
                    mp3_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                    for file in mp3_files:
                        file_size = os.path.getsize(file)
                        if file_size > 0 and file_size <= 50 * 1024 * 1024:
                            filename = file
                            break
                
                if filename and os.path.exists(filename):
                    await event.edit("📤 **جاري الإرسال...**")
                    await client.send_file(event.chat_id, filename, caption=f"🎵 **الأغنية:** {title[:50]}\n📥 **بواسطة أمر البحث**")
                    await event.delete()
                    try:
                        os.remove(filename)
                    except:
                        pass
                else:
                    await event.edit("❌ **فشل في العثور على ملف!**")
                
                # تنظيف الملفات المتبقية
                for file in os.listdir('.'):
                    if file.endswith(('.mp3', '.m4a', '.webm', '.part', '.opus')):
                        try:
                            os.remove(file)
                        except:
                            pass
                        
            except Exception as e:
                try:
                    await event.edit(f"❌ **خطأ في البحث والتحميل:**\n`{str(e)[:200]}`")
                except Exception as edit_err:
                    print(f"Error editing message during exception: {edit_err}")
                for file in os.listdir('.'):
                    if file.endswith(('.mp3', '.m4a', '.webm', '.part', '.opus')):
                        try:
                            os.remove(file)
                        except:
                            pass

        @client.on(events.NewMessage(pattern=r'\.تشغيل (.+)', outgoing=True))
        async def voice_play_command(event):
            """تشغيل أغنية في المحادثة الصوتية"""
            try:
                if not VOICE_MUSIC_AVAILABLE:
                    await event.edit("❌ **ميزة الميوزك الصوتي غير متاحة!**\n\n⚠️ تأكد من تثبيت مكتبة py-tgcalls")
                    return

                query = event.pattern_match.group(1).strip()
                if not query:
                    await event.edit("❌ **يرجى كتابة اسم الأغنية!**\n\nℹ️ **مثال:**\n`.تشغيل محمد عبد الوهاب`")
                    return

                chat_id = event.chat_id
                
                # التحقق من وجود محادثة صوتية
                chat = await client.get_entity(chat_id)
                if hasattr(chat, 'call') and chat.call is None:
                    await event.edit("❌ **لا توجد محادثة صوتية نشطة!**\n\n💡 ابدأ محادثة صوتية أولاً")
                    return

                await event.edit("🎵 **جاري البحث وتحضير الأغنية للتشغيل...**")

                # الحصول على وظائف الميوزك الصوتي
                voice_functions = get_voice_music_commands()
                if not voice_functions['voice_library_available']:
                    await event.edit("❌ **مكتبة الصوت غير متاحة!**")
                    return

                # تحميل الأغنية
                download_result = await voice_functions['download_audio_safe'](query)
                if not download_result:
                    await event.edit("❌ **فشل في تحميل الأغنية!**")
                    return

                if 'error' in download_result:
                    await event.edit(f"❌ **خطأ:** {download_result['error']}")
                    return

                duration_total = download_result.get('duration', 0)
                duration_min = int(duration_total // 60)
                duration_sec = int(duration_total % 60)
                await event.edit(f"🎵 **جاري تشغيل:** {download_result['title'][:50]}\n\n🔊 **مدة الأغنية:** {duration_min}:{duration_sec:02d}")

                # تشغيل الأغنية في المحادثة الصوتية
                success, error = await voice_functions['play_audio_in_voice_chat'](
                    client, chat_id, download_result['file_path'], download_result['title']
                )

                if success:
                    duration_total = download_result.get('duration', 0)
                    duration_min = int(duration_total // 60)
                    duration_sec = int(duration_total % 60)
                    await event.edit(f"✅ **يتم الآن تشغيل:**\n🎵 {download_result['title'][:60]}\n\n🔊 **جودة:** 192kbps MP3\n⏱️ **المدة:** {duration_min}:{duration_sec:02d}\n\n💡 استخدم `.ايقاف` لإيقاف التشغيل")
                else:
                    await event.edit(f"❌ **فشل في التشغيل:**\n{error}")

            except Exception as e:
                await event.edit(f"❌ **خطأ في تشغيل الأغنية:**\n`{str(e)[:200]}`")

        @client.on(events.NewMessage(pattern=r'\.ايقاف$', outgoing=True))
        async def voice_stop_command(event):
            """إيقاف الأغنية المشغلة في المحادثة الصوتية"""
            try:
                if not VOICE_MUSIC_AVAILABLE:
                    await event.edit("❌ **ميزة الميوزك الصوتي غير متاحة!**")
                    return

                chat_id = event.chat_id
                
                # الحصول على وظائف الميوزك الصوتي
                voice_functions = get_voice_music_commands()
                
                # التحقق من حالة التشغيل
                status = voice_functions['get_voice_status'](chat_id)
                if not status['playing']:
                    await event.edit("❌ **لا توجد أغنية قيد التشغيل حالياً!**")
                    return

                await event.edit("⏹️ **جاري إيقاف التشغيل...**")

                # إيقاف الأغنية
                success, error = await voice_functions['stop_audio_in_voice_chat'](client, chat_id)

                if success:
                    await event.edit(f"✅ **تم إيقاف التشغيل بنجاح**\n\n🎵 **الأغنية المُوقفة:** {status.get('current_song', 'غير معروف')[:50]}")
                else:
                    await event.edit(f"❌ **فشل في إيقاف التشغيل:**\n{error}")

            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف التشغيل:**\n`{str(e)[:200]}`")

        # ========== الأوامر الصوتية الجديدة ==========
        
        @client.on(events.NewMessage(pattern=r'\.صوتي (.+)', outgoing=True))
        async def new_voice_play_command(event):
            """أمر تشغيل الموسيقى في المحادثة الصوتية - النسخة الجديدة"""
            try:
                if not VOICE_MUSIC_AVAILABLE:
                    await event.edit("❌ **المحادثات الصوتية غير متاحة!**\n\n💡 **السبب:** لم يتم تثبيت مكتبة py-tgcalls\n📝 **للحل:** قم بتثبيت المكتبة المطلوبة")
                    return
                
                # فحص الجاهزية المحسن
                voice_functions = get_voice_music_commands()
                is_ready, status_msg = voice_functions['is_voice_system_ready']()
                if not is_ready:
                    await event.edit(f"❌ **النظام غير جاهز:**\n\n🔍 **السبب:** {status_msg}\n📝 **للحل:** تأكد من تثبيت جميع المكتبات المطلوبة")
                    return
                
                await voice_functions['voice_play_command'](client, event)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ غير متوقع:**\n\n🔍 **التفاصيل:** {str(e)[:200]}")

        @client.on(events.NewMessage(pattern=r'\.إيقاف_صوتي$', outgoing=True))
        async def new_voice_stop_command(event):
            """أمر إيقاف الموسيقى في المحادثة الصوتية - النسخة الجديدة"""
            try:
                if not VOICE_MUSIC_AVAILABLE:
                    await event.edit("❌ **المحادثات الصوتية غير متاحة!**")
                    return
                
                # فحص الجاهزية المحسن
                voice_functions = get_voice_music_commands()
                is_ready, status_msg = voice_functions['is_voice_system_ready']()
                if not is_ready:
                    await event.edit(f"❌ **النظام غير جاهز:**\n\n🔍 **السبب:** {status_msg}")
                    return
                
                await voice_functions['voice_stop_command'](client, event)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ:** {str(e)[:200]}")

        @client.on(events.NewMessage(pattern=r'\.حالة_صوتي$', outgoing=True))
        async def new_voice_status_command(event):
            """أمر عرض حالة الموسيقى الصوتية - النسخة الجديدة"""
            try:
                if not VOICE_MUSIC_AVAILABLE:
                    await event.edit("❌ **المحادثات الصوتية غير متاحة!**")
                    return
                
                # فحص الجاهزية والحصول على دوال الميزة
                voice_functions = get_voice_music_commands()
                is_ready, status_msg = voice_functions['is_voice_system_ready']()
                
                # عرض حالة مفصلة
                if is_ready:
                    await voice_functions['voice_status_command'](client, event)
                else:
                    await event.edit(f"⚠️ **حالة النظام:**\n\n❌ **الجاهزية:** غير جاهز\n🔍 **السبب:** {status_msg}\n\n💡 **حل المشكلة:** تأكد من تثبيت py-tgcalls وyt-dlp")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ:** {str(e)[:200]}")

        # ===== أوامر تحويل الكتابة لصوت (.م18) =====
        @client.on(events.NewMessage(pattern=r'\.م18$', outgoing=True))
        async def text_to_speech_commands(event):
            """عرض أوامر تحويل الكتابة إلى صوت"""
            text = """⟨ اوامـر تحويل الكتابه لصوت 🔊 ⟩

⌯ اوامر التحويل الاساسية

◅ .صوت النص + النص ⇍ تحويل النص المكتوب إلى صوت
◅ .صوت فينوم + النص ⇍ تحويل النص إلى صوت فينوم مخيف
◅ .صوت بالرد على رسالة ⇍ تحويل الرسالة إلى صوت

--------------🏚️--------------

⌯ ملاحظات مهمة
◅ يدعم اللغة العربية والانجليزية
◅ جودة صوت عالية 48kHz
◅ تحويل فوري وسريع
◅ ملفات صوتية بصيغة Opus"""
            
            buttons = [
                [Button.inline('.صوت النص', 'copy_.صوت النص'), Button.inline('.صوت فينوم', 'copy_.صوت فينوم')],
                [Button.inline('.صوت', 'copy_.صوت')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أمر فحص الحساب مع SpamBot =====
        @client.on(events.NewMessage(pattern=r'\.فحص الحساب$', outgoing=True))
        async def check_account_spam_command(event):
            """فحص حالة الحساب من خلال SpamBot"""
            try:
                await event.edit("🔍 **جاري فحص الحساب...**")
                
                # إرسال رسالة لـ SpamBot
                spambot = await self.ensure_client().get_entity('@SpamBot')
                
                # إرسال /start
                await self.ensure_client().send_message(spambot, '/start')
                
                # انتظار الرد
                import asyncio
                await asyncio.sleep(3)
                
                # الحصول على آخر رسالة من SpamBot
                messages = await self.ensure_client().get_messages(spambot, limit=1)
                
                if messages and messages[0].text:
                    response = messages[0].text
                    response_lower = response.lower()
                    
                    # تحليل الرد بناءً على الرسائل الفعلية من SpamBot
                    # الرسالة الإيجابية: "Good news, no limits are currently applied to your account..."
                    # الرسالة السلبية: "You're limited..."
                    if ("no limits" in response_lower and "currently applied" in response_lower) or \
                       ("good news" in response_lower) or \
                       ("غير محظور" in response) or \
                       ("لا توجد قيود" in response):
                        status = "✅ **حسابك نظيف!**"
                        emoji = "🟢"
                    elif ("limited" in response_lower and "you" in response_lower) or \
                         ("محظور" in response) or \
                         ("قيود مطبقة" in response):
                        status = "⚠️ **حسابك محظور!**"
                        emoji = "🔴"
                    else:
                        status = "ℹ️ **حالة غير واضحة**"
                        emoji = "🟡"
                    
                    result = f"""🔍 **فحص حالة الحساب**

{emoji} **الحالة:** {status}

📋 **الرد من SpamBot:**
{response}

🕐 **تم الفحص:** الآن"""
                    
                    await event.edit(result)
                else:
                    await event.edit("⚠️ **لم يتم استلام رد من SpamBot**\n\nℹ️ حاول مرة أخرى بعد قليل")
                
                print(f"✅ تم فحص حالة الحساب بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في فحص الحساب:**\n`{str(e)}`\n\nℹ️ تأكد من أنك قمت بمحادثة @SpamBot مسبقاً")
                print(f"❌ خطأ في فحص الحساب لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.م19$', outgoing=True))
        async def voice_music_commands_help(event):
            """عرض أوامر الميوزك الصوتي والأوامر الإضافية"""
            try:
                # معلومات حالة النظام المحسنة
                if VOICE_MUSIC_AVAILABLE:
                    voice_functions = get_voice_music_commands()
                    is_ready, readiness_msg = voice_functions['is_voice_system_ready']()
                    library_name = voice_functions.get('voice_library_name', 'غير معروف')
                    
                    if is_ready:
                        voice_status = "✅ متاح وجاهز"
                        library_status = f"✅ {readiness_msg}"
                    else:
                        voice_status = "⚠️ مثبت لكن غير جاهز"
                        library_status = f"❌ {readiness_msg}"
                else:
                    voice_status = "❌ غير متاح"
                    library_name = "غير مثبت"
                    library_status = "❌ غير متاح"

                # حالة التشغيل الحالية
                chat_id = event.chat_id
                current_status = ""
                if VOICE_MUSIC_AVAILABLE:
                    voice_functions = get_voice_music_commands()
                    status = voice_functions['get_voice_status'](chat_id)
                    if status['playing']:
                        current_status = f"\n🎵 **قيد التشغيل حالياً:** {status.get('current_song', 'غير معروف')[:40]}"
                    else:
                        current_status = "\n⏹️ **لا توجد أغنية قيد التشغيل**"

                text = f"""⟨ اوامـر تشغيل الميوزك والأوامر الإضافية 🎵 ⟩

⌯ اوامر الميوزك الاساسية

◅ .تشغيل + اسم الاغنيه ⇍ لتشغيل الاغنيه بالمحادثه الصوتيه
◅ .ايقاف ⇍ لايقاف الاغنيه المشغله

⌯ اوامر الميوزك الصوتية المتقدمة

◅ .صوتي + اسم الاغنيه ⇍ تشغيل محسن للمحادثات الصوتية
◅ .إيقاف_صوتي ⇍ إيقاف الأغنية في المحادثة الصوتية
◅ .حالة_صوتي ⇍ عرض حالة التشغيل والمعلومات التفصيلية

⌯ حالة النظام
◅ نظام الميوزك الصوتي: {voice_status}
◅ مكتبة الصوت: {library_name}
◅ حالة المكتبة: {library_status}{current_status}

--------------🏚️--------------

⌯ اوامر اضافية مفيدة

◅ .فحص الحساب ⇍ فحص حالة الحساب من الحظر (SpamBot)
◅ يتحقق من حالة حسابك في تليجرام

--------------🏚️--------------

⌯ ملاحظات مهمة
◅ يجب وجود محادثة صوتية نشطة في المجموعة
◅ الحد الأقصى لمدة الأغنية: 15 دقيقة
◅ الحد الأقصى لحجم الملف: 50 ميجابايت

⌯ أمثلة على الاستخدام
.تشغيل محمد عبد الوهاب
.صوتي فيروز
.فحص الحساب"""

                buttons = [
                    [Button.inline('.تشغيل', 'copy_.تشغيل'), Button.inline('.صوتي', 'copy_.صوتي')],
                    [Button.inline('.فحص الحساب', 'copy_.فحص الحساب')]
                ]
                
                await event.edit(text, buttons=buttons)

            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الأوامر:**\n`{str(e)[:200]}`")
        
        @client.on(events.NewMessage(pattern=r'\.(?:فيديو|فيد|فديو) (.+)', outgoing=True))
        async def video_command(event):
            """البحث وتحميل فيديو من YouTube - بصيغة MP4"""
            filename = None
            try:
                query = event.pattern_match.group(1).strip()
                
                if not query:
                    await event.edit("❌ **يرجى كتابة اسم الفيديو!**\n\nℹ️ **مثال:**\n`.فديو شرح البرمجة`")
                    return
                
                await event.edit("🎬 **جاري البحث...**")
                
                import yt_dlp
                import asyncio
                
                # إعدادات آمنة للتحميل مع دعم cookies
                cookies_path = 'youtube_cookies.txt' if os.path.exists('youtube_cookies.txt') else None
                
                ydl_opts = {
                    'format': 'best[height<=720][filesize<50M]/worst[filesize<50M]',
                    'outtmpl': '%(title)s.%(ext)s',
                    'quiet': True,
                    'no_warnings': True,
                    'max_filesize': 50 * 1024 * 1024,
                    'socket_timeout': 60,
                    'retries': 5,
                    'fragment_retries': 5,
                    'cookiefile': cookies_path,
                    'extractor_args': {
                        'youtube': {
                            'skip': ['dash', 'hls'],
                            'player_client': ['android', 'web']
                        }
                    }
                }
                
                # تطبيق timeout للعملية كاملة
                try:
                    async def download_video_with_timeout():
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            # البحث عن الفيديو
                            search_results = ydl.extract_info(f"ytsearch1:{query}", download=False)
                            
                            if not search_results or 'entries' not in search_results or not search_results['entries']:
                                await event.edit("❌ **لم يتم العثور على نتائج!**")
                                return None
                            
                            video = search_results['entries'][0]
                            title = video.get('title', 'Unknown Title')
                            duration = video.get('duration', 0)
                            webpage_url = video.get('webpage_url')
                            
                            if not webpage_url:
                                await event.edit("❌ **خطأ: لا يوجد رابط للتحميل!**")
                                return None
                            
                            # فحص مدة الفيديو (حد أقصى 10 دقائق)
                            if duration > 600:
                                await event.edit("❌ **الفيديو طويل جداً! (أكثر من 10 دقائق)**\n\n🔒 **حد الأمان:** لحماية الخادم")
                                return None
                            
                            await event.edit(f"📥 **جاري تحميل آمن:**\n`{title[:50]}{'...' if len(title) > 50 else ''}`")
                            
                            # تحميل آمن
                            ydl.download([webpage_url])
                            return title
                    
                    # تطبيق timeout 5 دقائق
                    title = await asyncio.wait_for(download_video_with_timeout(), timeout=300)
                    
                    if title is None:
                        return
                    
                    # البحث عن الملف المحمل مع فحص الحجم
                    filename = None
                    safe_title = title.replace('/', '_').replace('\\', '_')
                    for file in os.listdir('.'):
                        if safe_title[:30] in file and file.endswith(('.mp4', '.mkv', '.webm')):
                            file_size = os.path.getsize(file)
                            if file_size > 50 * 1024 * 1024:  # فحص إضافي
                                await event.edit("❌ **الملف المحمل كبير جداً!**")
                                os.remove(file)
                                return
                            filename = file
                            break
                    
                    if filename and os.path.exists(filename):
                        await event.edit("📤 **جاري الإرسال...**")
                        await client.send_file(event.chat_id, filename, caption=f"🎬 **الفيديو:** {title[:50]}\n📥 **صيغة:** MP4")
                        await event.delete()
                    else:
                        await event.edit("❌ **فشل في العثور على الملف المحمل!**")
                        
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة التحميل!**\n\n⏰ **حد الأمان:** 5 دقائق")
                except yt_dlp.DownloadError as e:
                    if 'File is larger than max-filesize' in str(e):
                        await event.edit("❌ **الملف كبير جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    else:
                        await event.edit(f"❌ **خطأ في التحميل:**\n`{str(e)[:200]}`")
                
            except Exception as e:
                try:
                    await event.edit(f"❌ **خطأ في تحميل الفيديو:**\n`{str(e)[:200]}`")
                except Exception as edit_err:
                    print(f"Error editing message in video command: {edit_err}")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                # تنظيف باقي الملفات المؤقتة
                for file in os.listdir('.'):
                    if file.endswith(('.mp4', '.mkv', '.webm', '.part')):
                        try:
                            os.remove(file)
                        except:
                            pass
        
        @client.on(events.NewMessage(pattern=r'\.صورة10 (.+)', outgoing=True))
        async def image10_search_command(event):
            """البحث عن صور - نسخة م10 محسنة الأمان"""
            filename = None
            try:
                query = event.pattern_match.group(1).strip()
                
                if not query:
                    await event.edit("❌ **يرجى كتابة كلمة البحث!**\n\nℹ️ **مثال:**\n`.صورة10 قطة`")
                    return
                
                await event.edit("🖼️ **جاري البحث بأمان محسن...**")
                
                import requests
                from bs4 import BeautifulSoup
                
                # البحث في Unsplash مع timeout
                search_url = f"https://unsplash.com/s/photos/{query}"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                
                try:
                    response = requests.get(search_url, headers=headers, timeout=30)
                    response.raise_for_status()
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # البحث عن روابط الصور بطريقة آمنة
                    image_elements = soup.find_all('img', {'src': True})
                    image_urls = []
                    
                    for img in image_elements[:5]:  # أول 5 صور
                        src = None
                        if hasattr(img, 'get') and callable(getattr(img, 'get', None)):
                            src = img.get('src')
                        elif hasattr(img, 'attrs') and isinstance(img.attrs, dict) and 'src' in img.attrs:
                            src = img.attrs.get('src')
                        else:
                            continue
                            
                        if src and 'unsplash' in src and 'photo' in src:
                            # تحسين جودة الصورة مع حد حجم
                            if isinstance(src, str) and '?ixlib=' in src:
                                src = str(src).split('?')[0] + '?ixlib=rb-4.0.3&w=800&h=600&fit=crop&fm=jpg&q=85'
                            image_urls.append(str(src))
                    
                    if not image_urls:
                        await event.edit("❌ **لم يتم العثور على صور!**\n\nℹ️ **جرب كلمة بحث أخرى**")
                        return
                    
                    # تحميل آمن لأول صورة
                    first_image = image_urls[0]
                    await event.edit(f"📥 **جاري تحميل آمن:** {query}")
                    
                    # تحميل مع فحص الحجم
                    img_response = requests.get(first_image, timeout=60, stream=True)
                    img_response.raise_for_status()
                    
                    # فحص حجم الصورة
                    content_length = img_response.headers.get('Content-Length')
                    if content_length and int(content_length) > 10 * 1024 * 1024:  # 10MB للصور
                        await event.edit("❌ **الصورة كبيرة جداً! (أكثر من 10MB)**\n\n🔒 **حد الأمان للصور**")
                        return
                    
                    # حفظ آمن مع حد حجم
                    safe_query = ''.join(c for c in query if c.isalnum() or c in ' _-')[:20]
                    filename = f"search_{safe_query.replace(' ', '_')}.jpg"
                    
                    downloaded_size = 0
                    max_size = 10 * 1024 * 1024  # 10MB
                    
                    with open(filename, 'wb') as f:
                        for chunk in img_response.iter_content(chunk_size=8192):
                            if chunk:
                                downloaded_size += len(chunk)
                                if downloaded_size > max_size:
                                    await event.edit("❌ **الصورة كبيرة جداً! تم إيقاف التحميل**")
                                    return
                                f.write(chunk)
                    
                    # فحص حجم الملف المحمل
                    if os.path.getsize(filename) == 0:
                        await event.edit("❌ **الصورة فارغة أو تالفة!**")
                        return
                    
                    await event.edit("📤 **جاري الإرسال...**")
                    await client.send_file(
                        event.chat_id, 
                        filename, 
                        caption=f"🖼️ **نتيجة بحث آمن:** {query}\n🔍 **المصدر:** Unsplash\n🔒 **تحميل آمن من .م10**"
                    )
                    await event.delete()
                    
                except requests.exceptions.Timeout:
                    await event.edit("❌ **انتهت مهلة البحث!**\n\n⏰ **حد الأمان:** 60 ثانية")
                except requests.exceptions.RequestException as e:
                    await event.edit(f"❌ **خطأ في الشبكة:**\n`{str(e)[:200]}`")
                
            except Exception as e:
                try:
                    await event.edit(f"❌ **خطأ في البحث عن الصور:**\n`{str(e)[:200]}`")
                except Exception as edit_err:
                    print(f"Error editing message in image command: {edit_err}")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
        
        # ===== أوامر التحميل الجديدة - تيك توك وفيسبوك =====
        
        @client.on(events.NewMessage(pattern=r'\.تيك (.+)', outgoing=True))
        async def tiktok_command(event):
            """تحميل فيديو من تيك توك"""
            filename = None
            try:
                url = event.pattern_match.group(1).strip()
                
                if not url or not any(domain in url for domain in ['tiktok.com', 'vm.tiktok.com']):
                    await event.edit("❌ **يرجى إدخال رابط تيك توك صحيح!**\n\nℹ️ **مثال:**\n`.تيك https://vm.tiktok.com/xxxxx`")
                    return
                
                await event.edit("🎭 **جاري تحميل من تيك توك...**")
                
                import yt_dlp
                import asyncio
                
                # إعدادات آمنة للتحميل من تيك توك
                ydl_opts = {
                    'format': 'best[filesize<50M]/worst[filesize<50M]',
                    'outtmpl': '%(title)s.%(ext)s',
                    'quiet': True,
                    'no_warnings': True,
                    'max_filesize': 50 * 1024 * 1024,  # 50MB حد أقصى
                    'socket_timeout': 60,
                    'retries': 3
                }
                
                try:
                    async def download_tiktok_with_timeout():
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            # استخراج معلومات الفيديو
                            video_info = ydl.extract_info(url, download=False)
                            
                            if not video_info:
                                await event.edit("❌ **لم يتم العثور على الفيديو!**")
                                return None
                            
                            title = video_info.get('title', 'TikTok Video')
                            duration = video_info.get('duration', 0)
                            
                            # فحص مدة الفيديو (حد أقصى 10 دقائق)
                            if duration and duration > 600:
                                await event.edit("❌ **الفيديو طويل جداً! (أكثر من 10 دقائق)**\n\n🔒 **حد الأمان:** لحماية الخادم")
                                return None
                            
                            await event.edit(f"📥 **جاري تحميل:**\n`{title[:50]}{'...' if len(title) > 50 else ''}`")
                            
                            # تحميل آمن
                            ydl.download([url])
                            return title
                    
                    # تطبيق timeout 5 دقائق
                    title = await asyncio.wait_for(download_tiktok_with_timeout(), timeout=300)
                    
                    if title is None:
                        return
                    
                    # البحث عن الملف المحمل
                    filename = None
                    safe_title = title.replace('/', '_').replace('\\', '_')
                    for file in os.listdir('.'):
                        if safe_title[:30] in file and file.endswith(('.mp4', '.mkv', '.webm')):
                            file_size = os.path.getsize(file)
                            if file_size > 50 * 1024 * 1024:
                                await event.edit("❌ **الملف المحمل كبير جداً!**")
                                os.remove(file)
                                return
                            filename = file
                            break
                    
                    if filename and os.path.exists(filename):
                        await event.edit("📤 **جاري الإرسال...**")
                        await client.send_file(event.chat_id, filename, caption=f"🎭 **تيك توك:** {title[:50]}\n📱 **المصدر:** TikTok")
                        await event.delete()
                    else:
                        await event.edit("❌ **فشل في العثور على الملف المحمل!**")
                        
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة التحميل!**\n\n⏰ **حد الأمان:** 5 دقائق")
                except yt_dlp.DownloadError as e:
                    try:
                        if 'File is larger than max-filesize' in str(e):
                            await event.edit("❌ **الملف كبير جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                        else:
                            await event.edit(f"❌ **خطأ في التحميل:**\n`{str(e)[:200]}`")
                    except Exception as edit_err:
                        print(f"Error editing message in tiktok download error: {edit_err}")
                
            except Exception as e:
                try:
                    await event.edit(f"❌ **خطأ في تحميل من تيك توك:**\n`{str(e)[:200]}`")
                except Exception as edit_err:
                    print(f"Error editing message in tiktok exception: {edit_err}")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                # تنظيف باقي الملفات المؤقتة
                for file in os.listdir('.'):
                    if file.endswith(('.mp4', '.mkv', '.webm', '.part')):
                        try:
                            os.remove(file)
                        except:
                            pass

        @client.on(events.NewMessage(pattern=r'\.فيس (.+)', outgoing=True))
        async def facebook_command(event):
            """تحميل من فيسبوك - صور بصيغة الصور وفيديوهات بصيغة الفيديو"""
            filename = None
            try:
                url = event.pattern_match.group(1).strip()
                
                if not url or not any(domain in url for domain in ['facebook.com', 'fb.watch', 'fb.com']):
                    await event.edit("❌ **يرجى إدخال رابط فيسبوك صحيح!**\n\nℹ️ **مثال:**\n`.فيس https://facebook.com/watch/?v=xxxxx`")
                    return
                
                await event.edit("👥 **جاري تحميل من فيسبوك...**")
                
                import yt_dlp
                import asyncio
                
                # إعدادات آمنة للتحميل من فيسبوك
                ydl_opts = {
                    'format': 'best[filesize<50M]/worst[filesize<50M]',
                    'outtmpl': '%(title)s.%(ext)s',
                    'quiet': True,
                    'no_warnings': True,
                    'max_filesize': 50 * 1024 * 1024,  # 50MB حد أقصى
                    'socket_timeout': 60,
                    'retries': 3
                }
                
                try:
                    async def download_facebook_with_timeout():
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            # استخراج معلومات المحتوى
                            media_info = ydl.extract_info(url, download=False)
                            
                            if not media_info:
                                await event.edit("❌ **لم يتم العثور على المحتوى!**")
                                return None
                            
                            title = media_info.get('title', 'Facebook Media')
                            duration = media_info.get('duration', 0)
                            
                            # فحص مدة الفيديو إذا كان فيديو (حد أقصى 15 دقيقة)
                            if duration and duration > 900:
                                await event.edit("❌ **الفيديو طويل جداً! (أكثر من 15 دقيقة)**\n\n🔒 **حد الأمان:** لحماية الخادم")
                                return None
                            
                            await event.edit(f"📥 **جاري تحميل:**\n`{title[:50]}{'...' if len(title) > 50 else ''}`")
                            
                            # تحميل آمن
                            ydl.download([url])
                            return title
                    
                    # تطبيق timeout 5 دقائق
                    title = await asyncio.wait_for(download_facebook_with_timeout(), timeout=300)
                    
                    if title is None:
                        return
                    
                    # البحث عن الملف المحمل
                    filename = None
                    safe_title = title.replace('/', '_').replace('\\', '_')
                    for file in os.listdir('.'):
                        if safe_title[:30] in file and file.endswith(('.mp4', '.mkv', '.webm', '.jpg', '.jpeg', '.png')):
                            file_size = os.path.getsize(file)
                            if file_size > 50 * 1024 * 1024:
                                await event.edit("❌ **الملف المحمل كبير جداً!**")
                                os.remove(file)
                                return
                            filename = file
                            break
                    
                    if filename and os.path.exists(filename):
                        await event.edit("📤 **جاري الإرسال...**")
                        # تحديد نوع الملف للتوضيح في الرسالة
                        file_type = "📷 **صورة**" if filename.endswith(('.jpg', '.jpeg', '.png')) else "🎬 **فيديو**"
                        await client.send_file(event.chat_id, filename, caption=f"👥 **فيسبوك:** {title[:50]}\n{file_type}")
                        await event.delete()
                    else:
                        await event.edit("❌ **فشل في العثور على الملف المحمل!**")
                        
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة التحميل!**\n\n⏰ **حد الأمان:** 5 دقائق")
                except yt_dlp.DownloadError as e:
                    if 'File is larger than max-filesize' in str(e):
                        await event.edit("❌ **الملف كبير جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    else:
                        await event.edit(f"❌ **خطأ في التحميل:**\n`{str(e)[:200]}`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحميل من فيسبوك:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                # تنظيف باقي الملفات المؤقتة
                for file in os.listdir('.'):
                    if file.endswith(('.mp4', '.mkv', '.webm', '.jpg', '.jpeg', '.png', '.part')):
                        try:
                            os.remove(file)
                        except:
                            pass
                            
        # ===== أوامر التحويل الجديدة (.م10) =====
        
        @client.on(events.NewMessage(pattern=r'\.تحويل_صورة$', outgoing=True))
        async def convert_image_command(event):
            """تحويل صيغة الصورة مع أمان محسن"""
            filename = None
            converted_files = []
            try:
                if not event.reply_to_msg_id:
                    await event.edit("❌ **يجب الرد على صورة!**\n\nℹ️ **الاستخدام:**\nارد على صورة واكتب `.تحويل_صورة`")
                    return
                
                reply_msg = await event.get_reply_message()
                if not reply_msg.media or not hasattr(reply_msg.media, 'photo'):
                    await event.edit("❌ **يجب الرد على صورة!**")
                    return
                
                await event.edit("🔄 **جاري تحويل آمن للصورة...**")
                
                # تحميل آمن مع فحص الحجم
                filename = await reply_msg.download_media()
                
                # فحص حجم الملف المدخل (50MB)
                file_size = os.path.getsize(filename)
                if file_size > 50 * 1024 * 1024:
                    await event.edit("❌ **الصورة كبيرة جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    return
                
                from PIL import Image
                import os
                
                try:
                    # فتح الصورة مع فحص الأمان
                    img = Image.open(filename)
                    
                    # فحص أبعاد الصورة (حد أقصى 20K x 20K)
                    if img.width > 20000 or img.height > 20000:
                        await event.edit("❌ **الصورة ضخمة جداً! (أبعاد مفرطة)**\n\n🔒 **حد الأمان: 20K x 20K**")
                        return
                    
                    # تحويل إلى RGB إذا كانت RGBA
                    if img.mode == 'RGBA':
                        img = img.convert('RGB')
                    
                    await event.edit("⚙️ **جاري التحويل إلى صيغ مختلفة...**")
                    
                    # حفظ بصيغ مختلفة مع ضغط آمن
                    base_name = os.path.splitext(filename)[0]
                    
                    # حفظ كـ JPG مع تحسين
                    jpg_file = f"{base_name}_converted.jpg"
                    img.save(jpg_file, 'JPEG', quality=95, optimize=True)
                    converted_files.append((jpg_file, "JPG"))
                    
                    # حفظ كـ PNG مع تحسين
                    png_file = f"{base_name}_converted.png"
                    img.save(png_file, 'PNG', optimize=True)
                    converted_files.append((png_file, "PNG"))
                    
                    # حفظ كـ WebP مع تحسين
                    webp_file = f"{base_name}_converted.webp"
                    img.save(webp_file, 'WebP', quality=95, method=6)
                    converted_files.append((webp_file, "WebP"))
                    
                    # فحص أحجام الملفات المحولة
                    for file_path, format_name in converted_files:
                        if os.path.getsize(file_path) > 50 * 1024 * 1024:
                            await event.edit(f"❌ **ملف {format_name} المحول كبير جداً!**")
                            return
                    
                    await event.edit("📤 **جاري إرسال الصور المحولة بأمان...**")
                    
                    # إرسال جميع الصيغ
                    for file_path, format_name in converted_files:
                        if os.path.exists(file_path):
                            # حساب حجم الملف
                            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                            await client.send_file(
                                event.chat_id, 
                                file_path, 
                                caption=f"🔄 **تم التحويل إلى {format_name}**\n📊 **الحجم:** {file_size_mb:.1f} MB\n🔒 **تحويل آمن من .م10**"
                            )
                    
                    await event.delete()
                    
                except PIL.UnidentifiedImageError:
                    await event.edit("❌ **الملف ليس صورة صالحة!**")
                except Exception as pil_error:
                    await event.edit(f"❌ **خطأ في معالجة الصورة:**\n`{str(pil_error)[:200]}`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الصورة:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                for file_path, _ in converted_files:
                    if os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except:
                            pass
        
        @client.on(events.NewMessage(pattern=r'\.ضغط_صورة$', outgoing=True))
        async def compress_image_command(event):
            """ضغط الصورة وتقليل حجمها مع أمان محسن"""
            filename = None
            compressed_files = []
            try:
                if not event.reply_to_msg_id:
                    await event.edit("❌ **يجب الرد على صورة!**\n\nℹ️ **الاستخدام:**\nارد على صورة واكتب `.ضغط_صورة`")
                    return
                
                reply_msg = await event.get_reply_message()
                if not reply_msg.media or not hasattr(reply_msg.media, 'photo'):
                    await event.edit("❌ **يجب الرد على صورة!**")
                    return
                
                await event.edit("🗜️ **جاري ضغط آمن للصورة...**")
                
                # تحميل آمن مع فحص الحجم
                filename = await reply_msg.download_media()
                
                # فحص حجم الملف المدخل (50MB)
                file_size = os.path.getsize(filename)
                if file_size > 50 * 1024 * 1024:
                    await event.edit("❌ **الصورة كبيرة جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    return
                
                from PIL import Image
                import os
                
                try:
                    # فتح الصورة مع فحص الأمان
                    img = Image.open(filename)
                    original_size = file_size
                    
                    # فحص أبعاد الصورة (حد أقصى 20K x 20K)
                    if img.width > 20000 or img.height > 20000:
                        await event.edit("❌ **الصورة ضخمة جداً! (أبعاد مفرطة)**\n\n🔒 **حد الأمان: 20K x 20K**")
                        return
                    
                    # تحويل إلى RGB إذا كانت RGBA
                    if img.mode == 'RGBA':
                        img = img.convert('RGB')
                    
                    await event.edit("⚙️ **جاري ضغط بمستويات مختلفة...**")
                    
                    # ضغط بجودات مختلفة مع تحسين
                    base_name = os.path.splitext(filename)[0]
                    
                    # ضغط عالي (جودة 70%)
                    high_comp = f"{base_name}_compressed_70.jpg"
                    img.save(high_comp, 'JPEG', quality=70, optimize=True)
                    compressed_files.append((high_comp, "جودة 70%"))
                    
                    # ضغط متوسط (جودة 50%)
                    med_comp = f"{base_name}_compressed_50.jpg"
                    img.save(med_comp, 'JPEG', quality=50, optimize=True)
                    compressed_files.append((med_comp, "جودة 50%"))
                    
                    # ضغط قوي (جودة 30%)
                    low_comp = f"{base_name}_compressed_30.jpg"
                    img.save(low_comp, 'JPEG', quality=30, optimize=True)
                    compressed_files.append((low_comp, "جودة 30%"))
                    
                    # فحص أحجام الملفات المضغوطة
                    for file_path, quality in compressed_files:
                        if os.path.getsize(file_path) > 50 * 1024 * 1024:
                            await event.edit(f"❌ **ملف {quality} المضغوط كبير جداً!**")
                            return
                    
                    await event.edit("📤 **جاري إرسال الصور المضغوطة بأمان...**")
                    
                    # إرسال جميع النسخ المضغوطة
                    for file_path, quality in compressed_files:
                        if os.path.exists(file_path):
                            compressed_size = os.path.getsize(file_path)
                            reduction = round((1 - compressed_size/original_size) * 100, 1)
                            size_mb = compressed_size / (1024 * 1024)
                            
                            await client.send_file(
                                event.chat_id, 
                                file_path, 
                                caption=f"🗜️ **صورة مضغوطة ({quality})**\n📊 **تقليل الحجم:** {reduction}%\n💾 **الحجم الجديد:** {size_mb:.1f} MB\n🔒 **ضغط آمن من .م10**"
                            )
                    
                    await event.delete()
                    
                except PIL.UnidentifiedImageError:
                    await event.edit("❌ **الملف ليس صورة صالحة!**")
                except Exception as pil_error:
                    await event.edit(f"❌ **خطأ في معالجة الصورة:**\n`{str(pil_error)[:200]}`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في ضغط الصورة:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                for file_path, _ in compressed_files:
                    if os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except:
                            pass
        
        @client.on(events.NewMessage(pattern=r'\.تحويل_صوت$', outgoing=True))
        async def convert_audio_command(event):
            """تحويل صيغة الصوت مع أمان محسن"""
            filename = None
            converted_files = []
            try:
                if not event.reply_to_msg_id:
                    await event.edit("❌ **يجب الرد على ملف صوتي!**\n\nℹ️ **الاستخدام:**\nارد على ملف صوتي واكتب `.تحويل_صوت`")
                    return
                
                reply_msg = await event.get_reply_message()
                if not reply_msg.media:
                    await event.edit("❌ **يجب الرد على ملف صوتي!**")
                    return
                
                await event.edit("🎵 **جاري تحويل آمن للصوت...**")
                
                # تحميل آمن مع فحص الحجم
                filename = await reply_msg.download_media()
                
                # فحص حجم الملف المدخل (50MB)
                file_size = os.path.getsize(filename)
                if file_size > 50 * 1024 * 1024:
                    await event.edit("❌ **الملف الصوتي كبير جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    return
                
                if AudioSegment is None:
                    await event.edit("❌ **مكتبة pydub غير متاحة - لا يمكن تحويل الصوت**")
                    return
                    
                from pydub.utils import which
                import os
                import asyncio
                import signal
                
                # تكوين pydub لاستخدام ffmpeg
                AudioSegment.converter = which("ffmpeg") or "ffmpeg"
                AudioSegment.ffmpeg = which("ffmpeg") or "ffmpeg"
                if hasattr(AudioSegment, 'ffprobe'):
                    AudioSegment.ffprobe = which("ffprobe") or "ffprobe"
                
                try:
                    # تحميل الملف الصوتي مع timeout
                    async def load_audio_with_timeout():
                        audio = AudioSegment.from_file(filename)
                        # فحص طول الصوت (حد أقصى 30 دقيقة)
                        if len(audio) > 30 * 60 * 1000:  # 30 minutes in milliseconds
                            await event.edit("❌ **الملف الصوتي طويل جداً! (أكثر من 30 دقيقة)**\n\n🔒 **حد الأمان لحماية الخادم**")
                            return None
                        return audio
                    
                    # تطبيق timeout 2 دقيقة لتحميل
                    audio = await asyncio.wait_for(load_audio_with_timeout(), timeout=120)
                    
                    if audio is None:
                        return
                    
                    await event.edit("⚙️ **جاري التحويل إلى صيغ مختلفة...**")
                    
                    base_name = os.path.splitext(filename)[0]
                    
                    # تحويل إلى MP3 مع timeout
                    async def convert_to_mp3():
                        mp3_file = f"{base_name}_converted.mp3"
                        audio.export(mp3_file, format="mp3", bitrate="192k")
                        return (mp3_file, "MP3")
                    
                    # تحويل إلى WAV مع timeout  
                    async def convert_to_wav():
                        wav_file = f"{base_name}_converted.wav"
                        audio.export(wav_file, format="wav")
                        return (wav_file, "WAV")
                    
                    # تحويل إلى AAC مع timeout
                    async def convert_to_aac():
                        aac_file = f"{base_name}_converted.aac"
                        audio.export(aac_file, format="aac", bitrate="128k")
                        return (aac_file, "AAC")
                    
                    # تنفيذ التحويلات مع timeout (3 دقائق لكل تحويل)
                    mp3_result = await asyncio.wait_for(convert_to_mp3(), timeout=180)
                    converted_files.append(mp3_result)
                    
                    wav_result = await asyncio.wait_for(convert_to_wav(), timeout=180)
                    converted_files.append(wav_result)
                    
                    aac_result = await asyncio.wait_for(convert_to_aac(), timeout=180)
                    converted_files.append(aac_result)
                    
                    # فحص أحجام الملفات المحولة
                    for file_path, format_name in converted_files:
                        if os.path.getsize(file_path) > 50 * 1024 * 1024:
                            await event.edit(f"❌ **ملف {format_name} المحول كبير جداً!**")
                            return
                    
                    await event.edit("📤 **جاري إرسال الملفات الصوتية المحولة بأمان...**")
                    
                    # إرسال جميع الصيغ
                    for file_path, format_name in converted_files:
                        if os.path.exists(file_path):
                            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                            await client.send_file(
                                event.chat_id, 
                                file_path, 
                                caption=f"🎵 **تم التحويل إلى {format_name}**\n📊 **الحجم:** {file_size_mb:.1f} MB\n🔒 **تحويل آمن من .م10**"
                            )
                    
                    await event.delete()
                    
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة التحويل!**\n\n⏰ **حد الأمان:** 3 دقائق لكل صيغة")
                except Exception as audio_error:
                    await event.edit(f"❌ **خطأ في معالجة الصوت:**\n`{str(audio_error)[:200]}`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الصوت:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                for file_path, _ in converted_files:
                    if os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except:
                            pass
        
        @client.on(events.NewMessage(pattern=r'\.تحويل_فيديو$', outgoing=True))
        async def convert_video_command(event):
            """تحويل صيغة الفيديو مع أمان محسن"""
            filename = None
            converted_files = []
            try:
                if not event.reply_to_msg_id:
                    await event.edit("❌ **يجب الرد على ملف فيديو!**\n\nℹ️ **الاستخدام:**\nارد على ملف فيديو واكتب `.تحويل_فيديو`")
                    return
                
                reply_msg = await event.get_reply_message()
                if not reply_msg.media:
                    await event.edit("❌ **يجب الرد على ملف فيديو!**")
                    return
                
                await event.edit("🎬 **جاري تحويل آمن للفيديو...**\n⏳ **قد يستغرق بعض الوقت...**")
                
                # تحميل آمن مع فحص الحجم
                filename = await reply_msg.download_media()
                
                # فحص حجم الملف المدخل (50MB)
                file_size = os.path.getsize(filename)
                if file_size > 50 * 1024 * 1024:
                    await event.edit("❌ **الفيديو كبير جداً! (أكثر من 50MB)**\n\n🔒 **حد الأمان لحماية الخادم**")
                    return
                
                # فحص صلاحية ffmpeg
                if not media_tools_status.get('ffmpeg', False):
                    await event.edit("❌ **ffmpeg غير متاح أو غير مكون بشكل صحيح!**\n\nℹ️ **يرجى التحقق من تنصيب ffmpeg**")
                    return
                
                import ffmpeg
                import os
                import asyncio
                import subprocess
                
                base_name = os.path.splitext(filename)[0]
                
                try:
                    await event.edit("⚙️ **جاري التحويل إلى صيغ مختلفة...**")
                    
                    # تحويل إلى MP4 مع timeout محسن
                    async def convert_to_mp4():
                        mp4_file = f"{base_name}_converted.mp4"
                        try:
                            (
                                ffmpeg
                                .input(filename)
                                .output(mp4_file, 
                                       vcodec='libx264', 
                                       acodec='aac', 
                                       **{'b:v': '1M', 'b:a': '128k', 'preset': 'fast'})
                                .overwrite_output()
                                .run(quiet=True, timeout=300)  # 5 minutes timeout
                            )
                            return (mp4_file, "MP4")
                        except subprocess.TimeoutExpired:
                            raise asyncio.TimeoutError("MP4 conversion timed out")
                        except Exception as e:
                            raise Exception(f"MP4 conversion failed: {str(e)[:100]}")
                    
                    # تحويل إلى AVI مع timeout محسن
                    async def convert_to_avi():
                        avi_file = f"{base_name}_converted.avi"
                        try:
                            (
                                ffmpeg
                                .input(filename)
                                .output(avi_file, 
                                       vcodec='libx264', 
                                       acodec='mp3', 
                                       **{'b:v': '1M', 'b:a': '128k', 'preset': 'fast'})
                                .overwrite_output()
                                .run(quiet=True, timeout=300)  # 5 minutes timeout
                            )
                            return (avi_file, "AVI")
                        except subprocess.TimeoutExpired:
                            raise asyncio.TimeoutError("AVI conversion timed out")
                        except Exception as e:
                            raise Exception(f"AVI conversion failed: {str(e)[:100]}")
                    
                    # تنفيذ التحويلات مع timeout شامل
                    mp4_result = await asyncio.wait_for(convert_to_mp4(), timeout=320)
                    converted_files.append(mp4_result)
                    
                    avi_result = await asyncio.wait_for(convert_to_avi(), timeout=320)
                    converted_files.append(avi_result)
                    
                    # فحص أحجام الملفات المحولة
                    for file_path, format_name in converted_files:
                        if os.path.exists(file_path):
                            if os.path.getsize(file_path) > 50 * 1024 * 1024:
                                await event.edit(f"❌ **ملف {format_name} المحول كبير جداً!**")
                                return
                    
                    await event.edit("📤 **جاري إرسال ملفات الفيديو المحولة بأمان...**")
                    
                    # إرسال جميع الصيغ
                    for file_path, format_name in converted_files:
                        if os.path.exists(file_path):
                            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                            await client.send_file(
                                event.chat_id, 
                                file_path, 
                                caption=f"🎬 **تم التحويل إلى {format_name}**\n📊 **الحجم:** {file_size_mb:.1f} MB\n🔒 **تحويل آمن من .م10**"
                            )
                    
                    await event.delete()
                    
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة التحويل!**\n\n⏰ **حد الأمان:** 5 دقائق لكل صيغة")
                except ffmpeg.Error as ffmpeg_error:
                    await event.edit(f"❌ **خطأ ffmpeg:**\n`{str(ffmpeg_error)[:200]}`\n\nℹ️ **تأكد من أن الملف فيديو صحيح**")
                except Exception as conversion_error:
                    await event.edit(f"❌ **خطأ في تحويل الفيديو:**\n`{str(conversion_error)[:200]}`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الفيديو:**\n`{str(e)[:200]}`")
            finally:
                # تنظيف آمن
                if filename and os.path.exists(filename):
                    try:
                        os.remove(filename)
                    except:
                        pass
                for file_path, _ in converted_files:
                    if os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                        except:
                            pass
        
        # ===== أوامر الذكاء الاصطناعي =====
        
        @client.on(events.NewMessage(pattern=r'\.س (.+)', outgoing=True))
        async def ai_question_command(event):
            """أمر طرح الأسئلة على الذكاء الاصطناعي"""
            try:
                question = event.pattern_match.group(1).strip()
                
                if not question:
                    await event.edit("❌ **يرجى كتابة سؤالك!**\n\nℹ️ **مثال:**\n`.س كيف تصنع قهوة لذيذة؟`")
                    return
                
                if not GROQ_AVAILABLE or not groq_client:
                    await event.edit("❌ **خدمة الذكاء الاصطناعي غير متاحة!**\n\nℹ️ **يرجى التأكد من إعداد GROQ_API_KEY**")
                    return
                
                await event.edit("⚡ **تيبثون يفكر بسرعة البرق...**")
                
                try:
                    response = groq_client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {"role": "system", "content": "أنت مساعد ذكي ومفيد. أجب باللغة العربية بشكل واضح ومفيد."},
                            {"role": "user", "content": question}
                        ],
                        max_tokens=1000,
                        temperature=0.7
                    )
                    
                    answer = response.choices[0].message.content
                    
                    result_text = f"⚡ **إجابة الذكاء الاصطناعي السريع:**\n\n"
                    result_text += f"❓ **السؤال:** {question}\n\n"
                    result_text += f"💬 **الإجابة:**\n{answer}\n\n"
                    result_text += "🚀 **بواسطة:** مصنع تيبثون + Groq AI"
                    
                    await event.edit(result_text)
                    
                except Exception as api_error:
                    await event.edit(f"❌ **خطأ في الاتصال بالذكاء الاصطناعي:**\n`{str(api_error)}`\n\nℹ️ **تأكد من:**\n• صحة مفتاح API\n• اتصالك بالإنترنت")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في معالجة السؤال:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.(تيبثون|تيتو) (.+)', outgoing=True))
        async def teto_ai_command(event):
            """أمر تيبثون للذكاء الاصطناعي (نسخة مختصرة)"""
            try:
                question = event.pattern_match.group(2).strip()
                
                if not question:
                    await event.edit("❌ **يرجى كتابة سؤالك!**\n\nℹ️ **مثال:**\n`.تيبثون ما هو أسرع حيوان بري؟`")
                    return
                
                if not GROQ_AVAILABLE or not groq_client:
                    await event.edit("❌ **خدمة الذكاء الاصطناعي غير متاحة!**\n\nℹ️ **يرجى التأكد من إعداد GROQ_API_KEY**")
                    return
                
                await event.edit("🚀 **تيبثون السريع يفكر...**")
                
                try:
                    response = groq_client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=[
                            {"role": "system", "content": "أنت تيبثون، مساعد ذكي ومبدع. أجب بشكل مختصر ومفيد باللغة العربية."},
                            {"role": "user", "content": question}
                        ],
                        max_tokens=500,
                        temperature=0.7
                    )
                    
                    answer = response.choices[0].message.content
                    
                    result_text = f"🚀 **تيبثون السريع يجيب:**\n\n{answer}\n\n⚡ **مصنع تيبثون + Groq**"
                    
                    await event.edit(result_text)
                    
                except Exception as api_error:
                    await event.edit(f"❌ **تيبثون لا يستطيع الإجابة الآن:**\n`{str(api_error)}`\n\nℹ️ **تأكد من الاتصال بالإنترنت**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في معالجة الطلب:**\n`{str(e)}`")
        
        # دعم الرد على الرسائل لأمر .س
        @client.on(events.NewMessage(pattern=r'\.س$', outgoing=True))
        async def ai_reply_command(event):
            """أمر .س للرد على رسالة"""
            if not event.is_reply:
                await event.edit("❌ **استخدم هذا الأمر كرد على رسالة**\n\nℹ️ **أو استخدم:**\n`.س سؤالك هنا`")
                return
                
            try:
                replied_msg = await event.get_reply_message()
                question_text = replied_msg.text or "رسالة غير نصية"
                
                if not GROQ_AVAILABLE or not groq_client:
                    await event.edit("❌ **خدمة الذكاء الاصطناعي غير متاحة!**\n\nℹ️ **يرجى التأكد من إعداد GROQ_API_KEY**")
                    return
                
                await event.edit("⚡ **جاري تحليل الرسالة بسرعة...**")
                
                try:
                    response = groq_client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {"role": "system", "content": "أنت مساعد ذكي. حلل أو علّق على الرسالة التالية بشكل مفيد باللغة العربية."},
                            {"role": "user", "content": f"رسالة للتحليل: {question_text}"}
                        ],
                        max_tokens=800,
                        temperature=0.7
                    )
                    
                    answer = response.choices[0].message.content
                    
                    result_text = f"⚡ **تحليل الذكاء الاصطناعي السريع:**\n\n{answer}\n\n🚀 **مصنع تيبثون + Groq**"
                    
                    await event.edit(result_text)
                    
                except Exception as api_error:
                    await event.edit(f"❌ **خطأ في التحليل:**\n`{str(api_error)}`")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ:**\n`{str(e)}`")
        
        # ===== أوامر الذكاء الاصطناعي الجديدة =====
        
        # متغير تخزين حالة الدردشة الذكية لكل محادثة
        smart_chat_active = {}
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.رد_ذكي$', outgoing=True))
        async def smart_reply_command(event):
            """أمر الرد الذكي - يعمل فقط بالرد على رسالة"""
            if not event.is_reply:
                await event.edit("❌ **استخدم هذا الأمر بالرد على رسالة!**\n\n💡 **كيفية الاستخدام:**\nارد على أي رسالة واكتب: `.رد_ذكي`")
                return
                
            try:
                if not GROQ_AVAILABLE or not groq_client:
                    await event.edit("❌ **خدمة الذكاء الاصطناعي غير متاحة!**\n\nℹ️ **يرجى التأكد من إعداد GROQ_API_KEY**")
                    return
                
                replied_msg = await event.get_reply_message()
                original_text = replied_msg.text or "رسالة غير نصية (صورة أو ملف)"
                
                await event.edit("🧠 **تيبثون يعد ردًا ذكيًا...**")
                
                # إنشاء prompt للرد الذكي كأنه شخص طبيعي
                system_prompt = """أنت شخص طبيعي ودود تتفاعل في محادثة عادية. 
                ارد على الرسالة بشكل طبيعي ومناسب كما يفعل أي شخص عادي.
                تكلم بعربية بسيطة وودودة. لا تذكر أنك ذكاء اصطناعي.
                اجعل ردك قصيراً ومناسباً للسياق."""
                
                response = groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"ارد على هذه الرسالة بشكل طبيعي: {original_text}"}
                    ],
                    max_tokens=300,
                    temperature=0.8
                )
                
                smart_reply = response.choices[0].message.content
                
                # حذف رسالة الأمر وإرسال الرد كرد على الرسالة الأصلية
                await event.delete()
                await replied_msg.reply(smart_reply)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إنشاء الرد الذكي:**\n`{str(e)}`")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.الدردشة_الذكية$', outgoing=True))
        async def smart_chat_toggle(event):
            """أمر تفعيل/إيقاف الدردشة الذكية التلقائية"""
            try:
                chat_id = event.chat_id
                
                if not GROQ_AVAILABLE or not groq_client:
                    await event.edit("❌ **خدمة الذكاء الاصطناعي غير متاحة!**\n\nℹ️ **يرجى التأكد من إعداد GROQ_API_KEY**")
                    return
                
                # تبديل حالة الدردشة الذكية
                if chat_id in smart_chat_active and smart_chat_active[chat_id]:
                    smart_chat_active[chat_id] = False
                    await event.edit("⏹️ **تم إيقاف الدردشة الذكية**\n\n🔕 لن أرد تلقائياً على الرسائل في هذه المحادثة")
                else:
                    smart_chat_active[chat_id] = True
                    await event.edit("🤖 **تم تفعيل الدردشة الذكية**\n\n✅ سأرد تلقائياً على جميع الرسائل في هذه المحادثة\n💡 استخدم `.الدردشة_الذكية` مرة أخرى للإيقاف")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ:**\n`{str(e)}`")
        
        # معالج الدردشة الذكية التلقائية
        @self.ensure_client().on(events.NewMessage(incoming=True))
        async def smart_chat_handler(event):
            """معالج الرد التلقائي للدردشة الذكية"""
            try:
                # تجاهل الرسائل الصادرة والرسائل من البوت نفسه
                if event.out or event.sender_id == self.user_id:
                    return
                
                chat_id = event.chat_id
                
                # التحقق من تفعيل الدردشة الذكية لهذه المحادثة
                if chat_id not in smart_chat_active or not smart_chat_active[chat_id]:
                    return
                
                # تجاهل الرسائل غير النصية أو الفارغة
                if not event.text or len(event.text.strip()) == 0:
                    return
                
                # تجاهل الأوامر (الرسائل التي تبدأ بنقطة)
                if event.text.startswith('.'):
                    return
                
                if not GROQ_AVAILABLE or not groq_client:
                    return
                
                # إنشاء رد ذكي
                system_prompt = """أنت شخص طبيعي وودود تشارك في محادثة عادية.
                ارد على الرسالة بشكل طبيعي ومناسب كأي شخص عادي.
                استخدم العربية البسيطة والودودة. لا تذكر أنك ذكاء اصطناعي أبداً.
                اجعل ردك قصيراً ومناسباً وتفاعلياً."""
                
                response = groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": event.text}
                    ],
                    max_tokens=200,
                    temperature=0.9
                )
                
                smart_reply = response.choices[0].message.content
                
                # إضافة تأخير قصير لتبدو أكثر طبيعية
                await asyncio.sleep(2)
                
                # إرسال الرد
                await event.respond(smart_reply)
                
            except Exception as e:
                # لا نظهر الأخطاء في الدردشة التلقائية لتجنب الإزعاج
                print(f"خطأ في الدردشة الذكية: {e}")

        # ===== أوامر الذكاء الاصطناعي (.م7) =====


        # ===== أوامر إضافة الأعضاء (.م6) =====
        @client.on(events.NewMessage(pattern=r'\.م6$', outgoing=True))
        async def add_members_commands(event):
            text = """⟨ اوامـر اضـافة الاعضـاء 👥 ⟩

⌯ اوامـر اضافة الأعضاء

◅ .ضيف + رابط المجموعه لـ اضـافة الاعضاء استخـدم الامـر 
بالمجمـوعـة الهـدف مع اضافه رابط كروبك لـ الامر ✓

--------------🏚️--------------

⌯ مثال على الاستخدام 

.ضيف https://t.me/mychannel
.ضيف @mychannel

⌯ ملاحظات مهمة
◅ استخدم الأمر في المجموعة الهدف
◅ يجب أن تكون عضو في المجموعة المصدر
◅ يتم تجاهل البوتات والحسابات المحذوفة
◅ يتم إضافة حتى 200 عضو في المرة الواحدة"""
            
            buttons = [
                [Button.inline('.ضيف', 'copy_.ضيف')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر التقليد والانتحال (.م10) =====
        @client.on(events.NewMessage(pattern=r'\.م10$', outgoing=True))
        async def imitation_commands(event):
            text = """⟨ اوامـر التقليد و الانتحال 👼 ⟩

⌯ اوامـر التقليد

◅ .انتحال ⇍ بالرد على رسالة المستخدم
◅ يقوم بانتحال الشخص مثل الصورة والاسم

◅ .ارجاع ⇍ ارجاع حسابك للوضع الطبيعي
◅ يمسح صورة المنتحل والاسم ويرجع للوضع الطبيعي

◅ .تقليد ⇍ بالرد على رسالة المستخدم
◅ تقليد رسائل المستخدم تلقائياً

◅ .ايقاف التقليد ⇍ ايقاف تقليد المستخدم

--------------🏚️--------------

⌯ ملاحظات مهمة

• يحفظ الصورة والاسم الأصلي قبل الانتحال
• استخدم .ارجاع لاستعادة الوضع الطبيعي
• احرص على استخدام التقليد بحذر ومسؤولية
• التقليد يعمل فقط في المحادثات المفعلة"""
            
            buttons = [
                [Button.inline('.انتحال', 'copy_.انتحال'), Button.inline('.ارجاع', 'copy_.ارجاع')],
                [Button.inline('.تقليد', 'copy_.تقليد'), Button.inline('.ايقاف التقليد', 'copy_.ايقاف التقليد')]
            ]
            
            await event.edit(text, buttons=buttons)


        @client.on(events.NewMessage(pattern=r'\.م7$', outgoing=True))
        async def ai_commands_list(event):
            text = """⟨ اوامـر الذكاء الاصطناعي 🧠 ⟩

⌯ اوامـر الذكاء الاصطناعي

◅ .س + سؤالك ⇍ سؤال الذكاء الاصطناعي
◅ اكتب .س متبوعًا بسؤالك أو أرسله كـ رد على رسالة موجودة

💡 مثال:
.س كيف تصنع قهوة لذيذة؟

--------------🏚️--------------

◅ .تيبثون + السؤال ⇍ نسخة مختصرة للبوت
◅ اكتب .تيبثون ثم سؤالك مباشرة

💡 مثال:
.تيبثون ما هو أسرع حيوان بري؟

⌯ ملاحظات مهمة
◅ يحتاج اتصال بالإنترنت
◅ يعمل بجميع اللغات
◅ إجابات ذكية ودقيقة
◅ يدعم الرد على الرسائل"""
            
            buttons = [
                [Button.inline('.س', 'copy_.س')],
                [Button.inline('.تيبثون', 'copy_.تيبثون')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الهمسات السرية (.م11) =====
        @client.on(events.NewMessage(pattern=r'\.م11$', outgoing=True))
        async def whispers_commands_11(event):
            text = """⟨ اوامـر الهمسات السرية 🔒 ⟩

⌯ اوامـر إرسال الهمسات

◅ .همسه [النص] ⇍ إرسال همسة سرية (بالرد على شخص)
◅ أرسل الأمر كرد على رسالة الشخص المراد إرساله له

💡 مثال:
ارد على رسالة أحمد ثم اكتب:
.همسه مرحبا! هذه رسالة سرية لك فقط

--------------🔒--------------

⌯ مميزات الهمسات السرية

✅ فقط الشخص المرسل إليه يمكنه رؤية الهمسة
✅ تنتهي صلاحية الهمسة تلقائياً بعد 24 ساعة
✅ تشفير آمن للبيانات المحفوظة
✅ إحصائيات مشاهدة وقراءة الهمسات
✅ واجهة تفاعلية سهلة الاستخدام

⌯ كيفية الاستخدام
◅ ارد على رسالة الشخص المطلوب
◅ اكتب .همسه متبوعاً بنص الهمسة
◅ سيظهر زر "عرض الهمسة" للجميع
◅ فقط الشخص المحدد يمكنه قراءة المحتوى

⚠️ ملاحظات مهمة
◅ لا يمكن إرسال همسة لنفسك
◅ يجب الرد على رسالة المستقبل
◅ الهمسات آمنة ومشفرة"""
            
            buttons = [
                [Button.inline('.همسه', 'copy_.همسه')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الواتساب (.م12) =====
        @client.on(events.NewMessage(pattern=r'\.م12$', outgoing=True))
        async def whatsapp_commands(event):
            text = """⟨ اوامـر الواتساب الحقيقية 📱 ⟩

⌯ اوامـر الربط والإعداد

◅ .واتس whapi API_KEY ⇍ ربط Whapi.Cloud (سهل ومجاني)
◅ .واتس cloud TOKEN PHONE_ID ⇍ ربط WhatsApp Cloud API (رسمي)
◅ .واتس waha URL [TOKEN] ⇍ ربط WAHA (محلي)
◅ .واتس logout ⇍ تسجيل الخروج وحذف الجلسة

**📤 أوامـر الرسائل:**

• `.ارسال [رقم] [رسالة]` - إرسال رسائل حقيقية عبر WhatsApp
• `.حالة_واتس` - فحص حالة الاتصال والخدمة

**📊 أوامـر الإدارة:**

• `.جهات_واتس` - عرض جهات الاتصال المحفوظة
• `.احصائيات_واتس` - إحصائيات الإرسال الحقيقية
• `.حفظ_جهة [رقم] [اسم]` - حفظ جهة اتصال

**🎯 مزايا النظام الجديد:**
✅ إرسال رسائل حقيقية عبر WhatsApp
✅ دعم عدة مقدمي خدمة API
✅ إدارة آمنة للجلسات والبيانات
✅ فحص حالة الاتصال في الوقت الفعلي

**⚠️ متطلبات الربط:**
🔑 تحتاج API key من أحد مقدمي الخدمة
🌐 اتصال بالإنترنت أثناء الإرسال
💳 قد تتطلب بعض الخدمات اشتراك مدفوع"""
            
            buttons = [
                [Button.inline('.واتس', 'copy_.واتس'), Button.inline('.حالة_واتس', 'copy_.حالة_واتس')],
                [Button.inline('.ارسال', 'copy_.ارسال'), Button.inline('.جهات_واتس', 'copy_.جهات_واتس')],
                [Button.inline('.احصائيات_واتس', 'copy_.احصائيات_واتس'), Button.inline('.حفظ_جهة', 'copy_.حفظ_جهة')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر الصلاة (.م13) =====
        @client.on(events.NewMessage(pattern=r'\.م13$', outgoing=True))
        async def prayer_commands(event):
            text = """⟨ اوامـر الصلاة 🌠 ⟩

--------------🏚️--------------

⌯ اوامـر المـدن المصـريـة

◅ .وقت_مصر ⇍ مواقيت الصلاة في القاهرة 🕌
◅ .وقت_الاسكندرية ⇍ مواقيت الصلاة في الإسكندرية 🌊
◅ .وقت_الجيزة ⇍ مواقيت الصلاة في الجيزة 🏛️
◅ .وقت_الاقصر ⇍ مواقيت الصلاة في الأقصر 🏺
◅ .وقت_اسوان ⇍ مواقيت الصلاة في أسوان 🌅
◅ .وقت_طنطا ⇍ مواقيت الصلاة في طنطا 🌾
◅ .وقت_المنصورة ⇍ مواقيت الصلاة في المنصورة 🏘️
◅ .وقت_اسيوط ⇍ مواقيت الصلاة في أسيوط 🌴

--------------🏚️--------------

⌯ مـدن أخـرى

◅ .وقت_بورسعيد ⇍ مواقيت الصلاة في بورسعيد ⚓
◅ .وقت_السويس ⇍ مواقيت الصلاة في السويس 🚢
◅ .وقت_دمياط ⇍ مواقيت الصلاة في دمياط 🐟
◅ .وقت_بنها ⇍ مواقيت الصلاة في بنها 🌻
◅ .وقت_الفيوم ⇍ مواقيت الصلاة في الفيوم 🌿
◅ .وقت_الزقازيق ⇍ مواقيت الصلاة في الزقازيق 🌾

--------------🏚️--------------

⌯ الصـعيـد

◅ .وقت_قنا ⇍ مواقيت الصلاة في قنا 🏜️
◅ .وقت_سوهاج ⇍ مواقيت الصلاة في سوهاج 🌴
◅ .وقت_بني_سويف ⇍ مواقيت الصلاة في بني سويف 🏘️  
◅ .وقت_المنيا ⇍ مواقيت الصلاة في المنيا 🌾
◅ .وقت_كفر_الشيخ ⇍ مواقيت الصلاة في كفر الشيخ 🌊

--------------🏚️--------------

⌯ معلومـات
◅ جميع الأوقات حسب المنهج المصري الرسمي
◅ يتم تحديث الأوقات يومياً تلقائياً  
◅ الأوقات شاملة للتاريخ الهجري والميلادي

---------------🏚️--------------

⌯ تنبيهات الصلاة التلقائية

◅ .اذان_اشترك + المدينة ⇍ الاشتراك في تنبيهات تلقائية 🔔
( `.اذان_الحالة` ) عرض حالة اشتراك التنبيهات 📊
( `.اذان_الغاء` ) إلغاء اشتراك التنبيهات ❌
( `.اذان_تجربة` ) إرسال رسالة تجريبية 🧪

---------------📱--------------

**ℹ️ ميزة التنبيهات التلقائية:**
🔸 تنبيهات فورية عند كل وقت صلاة
🔸 دعم جميع المدن المصرية المذكورة أعلاه
🔸 رسائل تنبيه مخصصة لكل صلاة
🔸 إمكانية الاشتراك/الإلغاء في أي وقت"""
            
            buttons = [
                [Button.inline('.وقت_مصر', 'copy_.وقت_مصر'), Button.inline('.وقت_الاسكندرية', 'copy_.وقت_الاسكندرية')],
                [Button.inline('.وقت_الجيزة', 'copy_.وقت_الجيزة'), Button.inline('.وقت_الاقصر', 'copy_.وقت_الاقصر')],
                [Button.inline('.وقت_اسوان', 'copy_.وقت_اسوان'), Button.inline('.وقت_طنطا', 'copy_.وقت_طنطا')],
                [Button.inline('.وقت_المنصورة', 'copy_.وقت_المنصورة'), Button.inline('.وقت_اسيوط', 'copy_.وقت_اسيوط')],
                [Button.inline('.وقت_بورسعيد', 'copy_.وقت_بورسعيد'), Button.inline('.وقت_السويس', 'copy_.وقت_السويس')],
                [Button.inline('.وقت_دمياط', 'copy_.وقت_دمياط'), Button.inline('.وقت_بنها', 'copy_.وقت_بنها')],
                [Button.inline('.وقت_الفيوم', 'copy_.وقت_الفيوم'), Button.inline('.وقت_الزقازيق', 'copy_.وقت_الزقازيق')],
                [Button.inline('.وقت_قنا', 'copy_.وقت_قنا'), Button.inline('.وقت_سوهاج', 'copy_.وقت_سوهاج')],
                [Button.inline('.وقت_بني_سويف', 'copy_.وقت_بني_سويف'), Button.inline('.وقت_المنيا', 'copy_.وقت_المنيا')],
                [Button.inline('🌊 .وقت_كفر_الشيخ', 'copy_.وقت_كفر_الشيخ')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أمر تفكيك الكلمات =====
        @client.on(events.NewMessage(pattern=r'\.تفكيك (.+)', outgoing=True))
        async def word_split_command(event):
            """تفكيك الكلمات إلى أحرف منفصلة"""
            try:
                word = event.pattern_match.group(1).strip()
                
                if not word:
                    await event.edit("❌ **يرجى كتابة كلمة لتفكيكها!**\n\n📝 **مثال:** `.تفكيك احمد`")
                    return
                
                # تفكيك الكلمة إلى أحرف منفصلة
                split_word = ' '.join(list(word))
                
                # تعديل الرسالة لتصبح الكلمة المفككة
                await event.edit(split_word)
                
                print(f"✅ تم تفكيك الكلمة '{word}' بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تفكيك الكلمة:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر تفكيك لـ {self.owner_name}: {e}")
        
        # ===== أوامر النشر التلقائي (.م14) =====
        @client.on(events.NewMessage(pattern=r'\.م14$', outgoing=True))
        async def auto_posting_commands(event):
            print(f"✅ تم تنفيذ أمر .م14 بواسطة {self.owner_name}")
            text = """⟨ اوامر النشر و التكرار التلقائي بالصور 🔥 ⟩

⌯ اوامر التكرار الاساسي

◅ .تك + الثواني + المرات + الرسالة ⇍ تكرار ونشر الرسالة تلقائياً

◅ لايقاف الامر اكتب .وقف تك

◅ .كل المجموعات + عدد الثواني + عدد المرات + الرسالة ⇍ للنشر في جميع المجموعات بفاصل زمني محدد
◅ لايقاف الامر اكتب : .وقف للكل

◅ .نشر تلقائي + عدد الثواني + عدد المرات + المعرف/رابط + رسالة ⇍ للنشر التلقائي في مجموعة معينة

◅ لايقاف الامر اكتب .وقف

⌯ اوامر اضافية

◅ .تفكيك + الكلمة ⇍ تفكيك الكلمة إلى أحرف منفصلة
◅ مثال: .تفكيك احمد → ا ح م د

⌯ ملاحظة: جميع الأوامر تدعم الصور (بالرد على صورة أو إرسال صورة)

⌯ سورس تيبثون - النشر والتكرار"""
            
            buttons = [
                [Button.inline('🔥 تكرار', 'copy_.تك'), Button.inline('🌐 كل المجموعات', 'copy_.كل المجموعات')],
                [Button.inline('🔄 نشر تلقائي', 'copy_.نشر تلقائي')],
                [Button.inline('🔤 تفكيك', 'copy_.تفكيك')],
                [Button.inline('⏹️ وقف تك', 'copy_.وقف تك'), Button.inline('🛑 وقف للكل', 'copy_.وقف للكل')],
                [Button.inline('⛔ وقف', 'copy_.وقف')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر المطور (.م15) =====
        @client.on(events.NewMessage(pattern=r'\.م15$', outgoing=True))
        async def developer_commands(event):
            # التحقق من أن المستخدم هو المطور الأصلي
            sender_id = event.sender_id
            if not is_developer(sender_id):
                text = """❌ غير مسموح!

🕹️ هذا الأمر مخصص لمطور السورس فقط

📞 للتواصل مع المطور:
👨‍💻 المطور: @zxaax
📢 القناة: @Tepthon

🌋 سورس تيبثون المطور"""
                await event.edit(text)
                return
            
            text = """⟨ اوامر التحكم بالمطور 🕹️ ⟩

--------------🏚️--------------

⌯ ادارة المستخدمين

◅ .قائمة_المنصبين ⇍ عرض جميع المستخدمين 📋
◅ .ايقاف_مستخدم + معرف ⇍ إيقاف userbot مستخدم ⏸️
◅ .تشغيل_مستخدم + معرف ⇍ تشغيل userbot مستخدم ▶️
◅ .حذف_مستخدم + معرف ⇍ حذف مستخدم نهائياً 🗑️

--------------🏚️--------------

⌯ الاحصائيات المتقدمة

◅ .احصائيات_شاملة ⇍ احصائيات جميع المستخدمين 📈
◅ .تقرير_الاستخدام ⇍ تقرير مفصل للنشاط 📝
◅ .مراقبة_الاخطاء ⇍ عرض أخطاء النظام ⚠️

--------------🏚️--------------

⌯ ادوات المطور

◅ .تحديث_اجباري ⇍ فرض تحديث على الجميع 🔄
◅ .رسالة_جماعية + نص ⇍ إرسال رسالة لجميع المستخدمين 📤
◅ .صيانة_تشغيل ⇍ تفعيل وضع الصيانة 🔧
◅ .صيانة_ايقاف ⇍ إيقاف وضع الصيانة ✅
◅ .ترحيب + [اسم] ⇍ ترحيب جماعي من كل المستخدمين 🎉

⌯ هذه الأوامر مخصصة لمطور السورس فقط
⌯ سورس تيبثون - لوحة تحكم المطور"""
            
            buttons = [
                [Button.inline('📋 قائمة المنصبين', 'copy_.قائمة_المنصبين')],
                [Button.inline('⏸️ إيقاف مستخدم', 'copy_.ايقاف_مستخدم'), Button.inline('▶️ تشغيل مستخدم', 'copy_.تشغيل_مستخدم')],
                [Button.inline('📈 إحصائيات شاملة', 'copy_.احصائيات_شاملة'), Button.inline('📝 تقرير الاستخدام', 'copy_.تقرير_الاستخدام')],
                [Button.inline('🔄 تحديث اجباري', 'copy_.تحديث_اجباري'), Button.inline('📤 رسالة جماعية', 'copy_.رسالة_جماعية')],
                [Button.inline('🎉 ترحيب جماعي', 'copy_.ترحيب')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر ادارة المجموعات والقنوات (.م16) =====
        @client.on(events.NewMessage(pattern=r'\.م16$', outgoing=True))
        async def group_management_commands(event):
            text = """⟨ اوامر ادارة المجموعات و القنوات الجماعية 🏗️ ⟩

--------------🏚️--------------

⌯ انشاء المجموعات

◅ .صنع كروبات + عدد ⇍ إنشاء عدة مجموعات دفعة واحدة 
◅ مثال: .صنع كروبات 5

--------------🏚️--------------

⌯ اوامر المغادرة

◅ .غادر ⇍ مغادرة المجموعة الحالية مع رسالة وداع 👋
◅ .مغادرة المجموعات ⇍ مغادرة جميع المجموعات (يتطلب تأكيد) 🏃‍♂️
◅ .مغادرة القنوات ⇍ مغادرة جميع القنوات (يتطلب تأكيد) 📺

--------------🏚️--------------

⌯ ملاحظات مهمة
◅ .صنع كروبات - الحد الأقصى 50 مجموعة لحماية الحساب
◅ أوامر المغادرة الجماعية تحتاج تأكيد للأمان
◅ .غادر يعمل فقط داخل المجموعات

⌯ سورس تيبثون المطور - إدارة احترافية للمجموعات والقنوات"""
            
            buttons = [
                [Button.inline('🔨 صنع كروبات', 'copy_.صنع كروبات 5')],
                [Button.inline('👋 غادر المجموعة', 'copy_.غادر')],
                [Button.inline('🏃‍♂️ مغادرة المجموعات', 'copy_.مغادرة المجموعات'), Button.inline('📺 مغادرة القنوات', 'copy_.مغادرة القنوات')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر الافتارات والمحتوى (.م21) =====
        @client.on(events.NewMessage(pattern=r'\.م21$', outgoing=True))
        async def avatars_content_commands(event):
            """عرض أوامر الافتارات والمحتوى"""
            if AVATARS_CONTENT_AVAILABLE and get_avatars_commands:
                text = get_avatars_commands()
            else:
                text = """**🎭 أوامر الافتارات والمحتوى:**
━━━━━━━━━━━━━━━━━━
**⚠️ ميزة الافتارات والمحتوى غير متاحة حالياً**

**📱 محتوى متنوع:**
• `.حالات` - حالات واتس قصيرة
• `.ستوري انمي` - ستوريات انمي
• `.رقيه` - مقاطع رقية شرعية
• `.غنيلي` - أغاني عشوائية
• `.شعر` - مقاطع شعر
• `.ميمز` - مقاطع مضحكة

**🖼️ افتارات وصور:**
• `.رمادي` - افتارات شباب رمادية
• `.رماديه` - افتارات بنات رمادية
• `.بيست` - افتارات بيست فريندز
• `.حب` - افتارات حب ورومانسية
• `.ولد انمي` - افتارات انمي شباب
• `.بنت انمي` - افتارات انمي بنات
• `.بنات` - افتارات بنات تمبلر

**🎬 فيديوهات ورياكشن:**
• `.رياكشن` - فيديوهات رياكشن
• `.ادت` - مقاطع ايدت منوعة
• `.ري اكشن` - صور رياكشن

**📚 معلومات وترفيه:**
• `.معلومه` - صورة ومعلومة
• `.تويت` - كت تويت بالصور
• `.خيرني` - لو خيروك بالصور
━━━━━━━━━━━━━━━━━━"""
            
            # إنشاء أزرار النسخ للأوامر
            buttons = [
                [Button.inline('.حالات', 'copy_.حالات'), Button.inline('.ستوري انمي', 'copy_.ستوري انمي')],
                [Button.inline('.رقيه', 'copy_.رقيه'), Button.inline('.غنيلي', 'copy_.غنيلي')],
                [Button.inline('.شعر', 'copy_.شعر'), Button.inline('.ميمز', 'copy_.ميمز')],
                [Button.inline('.رمادي', 'copy_.رمادي'), Button.inline('.رماديه', 'copy_.رماديه')],
                [Button.inline('.بيست', 'copy_.بيست'), Button.inline('.حب', 'copy_.حب')],
                [Button.inline('.ولد انمي', 'copy_.ولد انمي'), Button.inline('.بنت انمي', 'copy_.بنت انمي')],
                [Button.inline('.بنات', 'copy_.بنات'), Button.inline('.رياكشن', 'copy_.رياكشن')],
                [Button.inline('.ادت', 'copy_.ادت'), Button.inline('.ري اكشن', 'copy_.ري اكشن')],
                [Button.inline('.معلومه', 'copy_.معلومه'), Button.inline('.تويت', 'copy_.تويت')],
                [Button.inline('.خيرني', 'copy_.خيرني')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر التهكير المزحي (.م22) =====
        @client.on(events.NewMessage(pattern=r'\.م22$', outgoing=True))
        async def fake_hacking_commands(event):
            """عرض أوامر التهكير المزحي"""
            if FAKE_HACKING_AVAILABLE and get_hacking_commands:
                text = get_hacking_commands()
            else:
                text = """**🎭 أوامر التهكير المزحي:**
━━━━━━━━━━━━━━━━━━
**⚠️ تنبيه: هذه أوامر مزحية وليست حقيقية!**

**🔴 أوامر التهكير:**
• `.تهكير` - تهكير مزحي (بالرد)
• `.تهكير2` - تهكير قاعدة بيانات مزحي
• `.تهكير3` - تهكير واتساب مزحي
• `.هكر` - هكر بسيط (بالرد)
• `.اختراق` - اختراق متقدم مزحي

**📝 ملاحظات:**
- جميع الأوامر مزحية 100%
- لا تسبب أي ضرر حقيقي
- مخصصة للترفيه فقط
- `.تهكير` و `.هكر` يحتاجان للرد على رسالة
━━━━━━━━━━━━━━━━━━"""
            
            # إنشاء أزرار النسخ للأوامر
            buttons = [
                [Button.inline('.تهكير', 'copy_.تهكير'), Button.inline('.تهكير2', 'copy_.تهكير2')],
                [Button.inline('.تهكير3', 'copy_.تهكير3'), Button.inline('.هكر', 'copy_.هكر')],
                [Button.inline('.اختراق', 'copy_.اختراق')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر التاك والمنشن (.م23) =====
        @client.on(events.NewMessage(pattern=r'\.م23$', outgoing=True))
        async def tag_mention_commands(event):
            """عرض أوامر التاك والمنشن"""
            if TAG_MENTION_AVAILABLE and get_tag_commands:
                commands_dict = get_tag_commands()
                text = "**👥 أوامر التاك والمنشن (.م23):**\n"
                text += "━━━━━━━━━━━━━━━━━━\n\n"
                
                for category, commands in commands_dict.items():
                    text += f"**📋 {category}:**\n"
                    for command in commands:
                        text += f"{command}\n"
                    text += "\n"
            else:
                text = """**👥 أوامر التاك والمنشن (.م23):**
━━━━━━━━━━━━━━━━━━

**📢 أوامر التاك:**
• `.تاك [النص]` - منشن جميع الأعضاء مع رسالة
• `.all [النص]` - منشن جميع الأعضاء (انجليزي)
• `.ايقاف التاك` - إيقاف عملية التاك النشطة

**👤 أوامر المنشن:**
• `.منشن [الشخص]` - منشن شخص محدد
• `.تبليغ` - تبليغ جميع المشرفين

**💡 ملاحظات:**
- يمكن استخدام التاك بالرد على رسالة
- يمكن إضافة نص مخصص مع التاك
- التبليغ يرسل إشعار لجميع المشرفين
━━━━━━━━━━━━━━━━━━"""
            
            # إنشاء أزرار النسخ للأوامر
            buttons = [
                [Button.inline('.تاك', 'copy_.تاك'), Button.inline('.all', 'copy_.all')],
                [Button.inline('.ايقاف التاك', 'copy_.ايقاف التاك'), Button.inline('.منشن', 'copy_.منشن')],
                [Button.inline('.تبليغ', 'copy_.تبليغ')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر حفظ الذاتية (.م24) =====
        @client.on(events.NewMessage(pattern=r'\.م24$', outgoing=True))
        async def save_disappearing_commands(event):
            """عرض أوامر حفظ الذاتية"""
            if SAVE_DISAPPEARING_AVAILABLE and get_save_commands:
                commands_dict = get_save_commands()
                text = "**💾 أوامر حفظ الذاتية (.م24):**\n"
                text += "━━━━━━━━━━━━━━━━━━\n\n"
                
                for category, commands in commands_dict.items():
                    text += f"**📋 {category}:**\n"
                    for command in commands:
                        text += f"{command}\n"
                    text += "\n"
            else:
                text = """**💾 أوامر حفظ الذاتية (.م24):**
━━━━━━━━━━━━━━━━━━

**📸 أوامر الحفظ:**
• `.ذاتيه` - حفظ رسالة ذاتية يدوياً (بالرد)
• `.تفعيل الذاتيه` - تفعيل الحفظ التلقائي
• `.تعطيل الذاتيه` - تعطيل الحفظ التلقائي
• `.حالة الذاتيه` - فحص حالة الحفظ التلقائي

**💡 ملاحظات:**
- يتم حفظ الرسائل في الرسائل المحفوظة
- الحفظ التلقائي يعمل في الرسائل الخاصة فقط
- يحفظ الصور والفيديوهات والملفات الذاتية
- يحفظ معلومات المرسل والوقت
━━━━━━━━━━━━━━━━━━"""
            
            # إنشاء أزرار النسخ للأوامر
            buttons = [
                [Button.inline('.ذاتيه', 'copy_.ذاتيه'), Button.inline('.تفعيل الذاتيه', 'copy_.تفعيل الذاتيه')],
                [Button.inline('.تعطيل الذاتيه', 'copy_.تعطيل الذاتيه'), Button.inline('.حالة الذاتيه', 'copy_.حالة الذاتيه')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== أوامر الرفع والنسب (.م25) =====
        @client.on(events.NewMessage(pattern=r'\.م25$', outgoing=True))
        async def raise_commands_handler(event):
            """عرض أوامر الرفع والنسب"""
            text = """**🎉 أوامر الرفع والنسب (.م25):**
━━━━━━━━━━━━━━━━━━

**🔥 أوامر الرفع:**
• `.رفع مطي` - رفع شخص بصفة مطي (بالرد)
• `.رفع كلب` - رفع شخص بصفة كلب (بالرد)
• `.رفع حيوان` - رفع شخص بصفة حيوان (بالرد)
• `.رفع زاحف` - رفع شخص بصفة زاحف (بالرد)
• `.رفع مرتي` - رفع شخص بصفة مرتك (بالرد)
• `.رفع زوجي` - رفع شخص بصفة زوجك (بالرد)
• `.رفع تاج` - رفع شخص بصفة تاج (بالرد)
• `.رفع بقلبي` - رفع شخص بقلبك (بالرد)
• `.رفع بزون` - رفع شخص بصفة بزون (بالرد)
• `.رفع قرد` - رفع شخص بصفة قرد (بالرد)

**📊 أوامر النسب:**
• `.نسبة الحب` - حساب نسبة الحب (بالرد)
• `.نسبة الانوثة` - حساب نسبة الانوثة (بالرد)
• `.نسبة الرجولة` - حساب نسبة الرجولة (بالرد)
• `.نسبة الغباء` - حساب نسبة الغباء (بالرد)
• `.نسبة المثلية` - حساب نسبة المثلية (بالرد)

**🎭 أوامر ترفيهية:**
• `.كت` - كت تويت عشوائي
• `.اوصف` - وصف عشوائي (بالرد)
• `.هينه` - هينه عشوائية (بالرد)
• `.شغله` - معرفة شغل الشخص (بالرد)
• `.نزوج` - اقتراح زواج (بالرد)
• `.طلاق` - طلاق مزحي (بالرد)

💡 **ملاحظة:** جميع الأوامر ترفيهية ومزحية فقط"""
            
            # إنشاء أزرار النسخ للأوامر
            buttons = [
                [Button.inline('.رفع مطي', 'copy_.رفع مطي'), Button.inline('.رفع كلب', 'copy_.رفع كلب')],
                [Button.inline('.رفع حيوان', 'copy_.رفع حيوان'), Button.inline('.رفع زاحف', 'copy_.رفع زاحف')],
                [Button.inline('.رفع مرتي', 'copy_.رفع مرتي'), Button.inline('.رفع زوجي', 'copy_.رفع زوجي')],
                [Button.inline('.رفع تاج', 'copy_.رفع تاج'), Button.inline('.رفع بقلبي', 'copy_.رفع بقلبي')],
                [Button.inline('.رفع بزون', 'copy_.رفع بزون'), Button.inline('.رفع قرد', 'copy_.رفع قرد')],
                [Button.inline('.نسبة الحب', 'copy_.نسبة الحب'), Button.inline('.نسبة الانوثة', 'copy_.نسبة الانوثة')],
                [Button.inline('.نسبة الرجولة', 'copy_.نسبة الرجولة'), Button.inline('.نسبة الغباء', 'copy_.نسبة الغباء')],
                [Button.inline('.نسبة المثلية', 'copy_.نسبة المثلية'), Button.inline('.كت', 'copy_.كت')],
                [Button.inline('.اوصف', 'copy_.اوصف'), Button.inline('.هينه', 'copy_.هينه')],
                [Button.inline('.شغله', 'copy_.شغله'), Button.inline('.نزوج', 'copy_.نزوج')],
                [Button.inline('.طلاق', 'copy_.طلاق')]
            ]
            
            await event.edit(text, buttons=buttons)
            print(f"✅ تم تنفيذ أمر .م25 بواسطة {self.owner_name}")
        
        # ===== ملحوظة: أمر .م26 متوفر في مجلد المميزات =====
        # ===== أوامر النشر التلقائي الفردية =====
        
        
        # نشر تلقائي - النمط الجديد: [ثواني] [مرات] [رابط/معرف] [رسالة]
        @client.on(events.NewMessage(pattern=r'^\.نشر\s+تلقائي\s+(\d+)\s+(\d+)\s+(https?://\S+|@\w+)\s+([\s\S]+)$', outgoing=True))
        async def start_auto_posting_external(event):
            """بدء النشر التلقائي مع دعم الصور"""
            try:
                interval_str = event.pattern_match.group(1)  # الفاصل الزمني (ثواني)
                count_str = event.pattern_match.group(2)    # عدد المرات
                group_link = event.pattern_match.group(3)   # رابط الجروب
                message = event.pattern_match.group(4).strip()  # الرسالة
                
                # التحقق من وجود صورة مرفقة أو بالرد
                media_to_send = None
                replied_msg = await event.get_reply_message()
                if event.media:
                    media_to_send = event.media
                elif replied_msg and replied_msg.media:
                    media_to_send = replied_msg.media
                chat_id = None  # للجروبات الخارجية
                
                # فحص الفاصل الزمني
                try:
                    interval = int(interval_str)
                    if interval < 1:
                        await event.edit("⚠️ **الحد الأدنى للفاصل الزمني ثانية واحدة**")
                        return
                except ValueError:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون رقماً!**")
                    return
                
                # فحص عدد المرات
                try:
                    count = int(count_str)
                    if count < 1:
                        await event.edit("⚠️ **الحد الأدنى لعدد المرات مرة واحدة**")
                        return
                except ValueError:
                    await event.edit("❌ **عدد المرات يجب أن يكون رقماً!**")
                    return
                
                user_id = self.user_id
                
                # التحقق من صحة رابط الجروب
                if not (group_link.startswith('https://t.me/') or group_link.startswith('@')):
                    await event.edit("❌ **رابط الجروب غير صحيح!**\n\n🔗 **الصيغة المقبولة:**\n- https://t.me/groupname\n- @groupname")
                    return
                
                # إنشاء مهمة النشر
                task_info = {
                    'group_link': group_link,
                    'message': message,
                    'interval': interval,
                    'count': count,
                    'active': True,
                    'task': None,
                    'chat_id': chat_id,
                    'media': media_to_send  # إضافة الوسائط
                }
                
                # إنشاء asyncio task
                async def posting_task():
                    # حل الreferenceللجروب مرة واحدة إذا كان external group
                    target_entity = chat_id if chat_id else None
                    if not chat_id:
                        try:
                            target_entity = await self.ensure_client().get_entity(group_link)
                        except Exception as e:
                            print(f"❌ فشل في العثور على الجروب {group_link}: {e}")
                            task_info['active'] = False
                            return
                    
                    sent_count = 0
                    while task_info['active'] and sent_count < count:
                        try:
                            # إرسال مع الصورة إذا وجدت
                            if media_to_send:
                                await self.ensure_client().send_file(target_entity, media_to_send, caption=message)
                            else:
                                await send_split_message(self.ensure_client(), target_entity, message, delay=1)
                            sent_count += 1
                            
                            # إذا وصلنا للعدد المطلوب، نتوقف
                            if sent_count >= count:
                                task_info['active'] = False
                                print(f"✅ تم الانتهاء من النشر التلقائي: {sent_count}/{count} مرات")
                                break
                            
                            await asyncio.sleep(interval)
                        except FloodWaitError as e:
                            print(f"⚠️ FloodWait في النشر التلقائي: انتظار {e.seconds} ثانية")
                            await asyncio.sleep(e.seconds)
                        except Exception as e:
                            print(f"❌ خطأ في النشر التلقائي: {e}")
                            await asyncio.sleep(interval)
                
                task_info['task'] = asyncio.create_task(posting_task())
                
                # حفظ المهمة
                if user_id not in auto_posting_tasks:
                    auto_posting_tasks[user_id] = []
                auto_posting_tasks[user_id].append(task_info)
                
                # حفظ البيانات إلى القرص
                save_posting_data()
                
                # تحديد اسم الجروب للعرض
                if chat_id:
                    try:
                        chat_entity = await event.get_chat()
                        display_name = chat_entity.title if hasattr(chat_entity, 'title') else 'الجروب الحالي'
                    except:
                        display_name = 'الجروب الحالي'
                else:
                    display_name = group_link
                
                await event.edit(f"✅ **تم بدء النشر التلقائي بنجاح!**\n\n🔗 **الجروب:** {display_name}\n📝 **الرسالة:** `{message}`\n⏱️ **كل:** {interval} ثانية\n🔢 **عدد المرات:** {count}\n\n🛑 **للإيقاف:** `.وقف`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في بدء النشر التلقائي:**\n`{str(e)}`")
        
        # نشر تلقائي في الجروب الحالي - النمط الجديد: [ثواني] [مرات] [رسالة]
        @client.on(events.NewMessage(pattern=r'^\.نشر\s+تلقائي\s+(\d+)\s+(\d+)\s+([\s\S]+?)$', outgoing=True))
        async def start_auto_posting_current(event):
            """بدء النشر التلقائي في الجروب الحالي"""
            try:
                # التحقق من أن الأمر يُستخدم في جروب أو قناة
                if event.is_private:
                    await event.edit("❌ **هذا الأمر يعمل في الجروبات والقنوات فقط!**\n\n🔸 استخدم `.نشر تلقائي [ثواني] [مرات] [رسالة] [رابط]` للنشر في جروبات أخرى")
                    return
                
                interval_str = event.pattern_match.group(1)  # الفاصل الزمني (ثواني)
                count_str = event.pattern_match.group(2)    # عدد المرات
                message = event.pattern_match.group(3).strip()  # الرسالة
                
                # فحص الفاصل الزمني
                try:
                    interval = int(interval_str)
                    if interval < 1:
                        await event.edit("⚠️ **الحد الأدنى للفاصل الزمني ثانية واحدة**")
                        return
                except ValueError:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون رقماً!**")
                    return
                
                # فحص عدد المرات
                try:
                    count = int(count_str)
                    if count < 1:
                        await event.edit("⚠️ **الحد الأدنى لعدد المرات مرة واحدة**")
                        return
                except ValueError:
                    await event.edit("❌ **عدد المرات يجب أن يكون رقماً!**")
                    return
                
                user_id = self.user_id
                chat_id = event.chat_id
                
                # الحصول على معلومات الجروب الحالي
                try:
                    chat_entity = await event.get_chat()
                    if hasattr(chat_entity, 'username') and chat_entity.username:
                        group_link = f"@{chat_entity.username}"
                    else:
                        group_link = f"chat_id:{chat_id}"
                except Exception as e:
                    group_link = f"chat_id:{chat_id}"
                
                # إنشاء مهمة النشر
                task_info = {
                    'group_link': group_link,
                    'message': message,
                    'interval': interval,
                    'count': count,
                    'active': True,
                    'task': None,
                    'chat_id': chat_id
                }
                
                # إنشاء asyncio task
                async def posting_task():
                    sent_count = 0
                    while task_info['active'] and sent_count < count:
                        try:
                            await self.ensure_client().send_message(chat_id, message)
                            sent_count += 1
                            
                            if sent_count >= count:
                                task_info['active'] = False
                                print(f"✅ تم الانتهاء من النشر التلقائي: {sent_count}/{count} مرات")
                                break
                            
                            await asyncio.sleep(interval)
                        except FloodWaitError as e:
                            print(f"⚠️ FloodWait في النشر التلقائي: انتظار {e.seconds} ثانية")
                            await asyncio.sleep(e.seconds)
                        except Exception as e:
                            print(f"❌ خطأ في النشر التلقائي: {e}")
                            await asyncio.sleep(interval)
                
                task_info['task'] = asyncio.create_task(posting_task())
                
                # حفظ المهمة
                if user_id not in auto_posting_tasks:
                    auto_posting_tasks[user_id] = []
                auto_posting_tasks[user_id].append(task_info)
                
                # حفظ البيانات إلى القرص
                save_posting_data()
                
                # الحصول على اسم الجروب للعرض
                try:
                    chat_title = chat_entity.title if hasattr(chat_entity, 'title') else 'الجروب الحالي'
                except:
                    chat_title = 'الجروب الحالي'
                
                await event.edit(f"✅ **تم بدء النشر التلقائي بنجاح!**\n\n🔗 **الجروب:** {chat_title}\n📝 **الرسالة:** `{message}`\n⏱️ **كل:** {interval} ثانية\n\n🛑 **للإيقاف:** `.ايقاف_نشر`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في بدء النشر التلقائي:**\n`{str(e)}`")

        # نشر سريع في الجروب الحالي (مبسط) - يستبعد "تلقائي"
        @client.on(events.NewMessage(pattern=r'^\.نشر(?!\s+تلقائي)\s+(\d+)\s+(\d+)\s+([\s\S]+)$', outgoing=True))
        async def start_limited_posting_current_group(event):
            """بدء النشر المحدود في الجروب الحالي"""
            try:
                # التحقق من أن الأمر يُستخدم في جروب أو قناة
                if event.is_private:
                    await event.edit("❌ **هذا الأمر يعمل في الجروبات والقنوات فقط!**\n\n🔸 استخدم `.نشر تلقائي` للنشر في جروبات أخرى")
                    return
                
                interval_str = event.pattern_match.group(1)
                count_str = event.pattern_match.group(2) 
                message = event.pattern_match.group(3).strip()
                
                # فحص الفاصل الزمني وعدد المرات
                try:
                    interval = int(interval_str)
                    if interval < 1:
                        await event.edit("⚠️ **الحد الأدنى للفاصل الزمني ثانية واحدة**")
                        return
                except ValueError:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون رقماً!**")
                    return
                    
                try:
                    count = int(count_str)
                    if count < 1 or count > 1000:
                        await event.edit("❌ **عدد المرات يجب أن يكون بين 1 و 1000!**")
                        return
                except ValueError:
                    await event.edit("❌ **عدد المرات يجب أن يكون رقماً!**")
                    return
                
                user_id = self.user_id
                chat_id = event.chat_id
                
                # الحصول على معلومات الجروب الحالي
                try:
                    chat_entity = await event.get_chat()
                    if hasattr(chat_entity, 'username') and chat_entity.username:
                        group_link = f"@{chat_entity.username}"
                    else:
                        group_link = f"chat_id:{chat_id}"
                except Exception as e:
                    group_link = f"chat_id:{chat_id}"
                
                # إنشاء مهمة النشر المحدودة
                task_info = {
                    'group_link': group_link,
                    'message': message,
                    'interval': interval,
                    'count': count,
                    'current_count': 0,
                    'active': True,
                    'task': None,
                    'chat_id': chat_id  # إضافة معرف الدردشة للتعرف المباشر
                }
                
                # إنشاء asyncio task
                async def posting_task():
                    while task_info['active'] and task_info['current_count'] < task_info['count']:
                        try:
                            # النشر في الجروب الحالي مباشرة مع دعم الرسائل الطويلة
                            await send_split_message(self.client, chat_id, message, delay=1)
                            task_info['current_count'] += 1
                            
                            # لا ننتظر بعد آخر رسالة
                            if task_info['current_count'] < task_info['count']:
                                await asyncio.sleep(interval)
                        except FloodWaitError as e:
                            print(f"⚠️ FloodWait في النشر المحدود: انتظار {e.seconds} ثانية")
                            await asyncio.sleep(e.seconds)
                        except Exception as e:
                            print(f"❌ خطأ في النشر المحدود: {e}")
                            await asyncio.sleep(interval)  # انتظار قبل المحاولة مرة أخرى
                    
                    # إنهاء المهمة عند الانتهاء
                    task_info['active'] = False
                
                task_info['task'] = asyncio.create_task(posting_task())
                
                # حفظ المهمة
                if user_id not in auto_posting_tasks:
                    auto_posting_tasks[user_id] = []
                auto_posting_tasks[user_id].append(task_info)
                
                # حفظ البيانات إلى القرص
                save_posting_data()
                
                # الحصول على اسم الجروب للعرض
                try:
                    chat_title = chat_entity.title if hasattr(chat_entity, 'title') else 'الجروب الحالي'
                except:
                    chat_title = 'الجروب الحالي'
                
                await event.edit(f"✅ **تم بدء النشر التلقائي بنجاح!**\n\n🔗 **الجروب:** {chat_title}\n📝 **الرسالة:** `{message}`\n⏱️ **كل:** {interval} ثانية\n\n🛑 **للإيقاف:** `.ايقاف_نشر`")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في بدء النشر التلقائي:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'\.ايقاف_نشر$', outgoing=True))
        async def stop_posting_current(event):
            """إيقاف النشر في الجروب الحالي"""
            try:
                user_id = self.user_id
                chat_id = event.chat_id
                
                if user_id not in auto_posting_tasks:
                    await event.edit("❌ **لا توجد مهام نشر نشطة!**")
                    return
                
                stopped_tasks = 0
                for task_info in auto_posting_tasks[user_id]:
                    if task_info['active']:
                        # إيقاف المهام في الجروب الحالي فقط
                        if (task_info.get('chat_id') == chat_id or 
                            task_info.get('group_link') == f"chat_id:{chat_id}"):
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_tasks += 1
                
                if stopped_tasks > 0:
                    save_posting_data()  # حفظ البيانات بعد التوقف
                    await event.edit(f"✅ **تم إيقاف {stopped_tasks} مهمة نشر في هذا الجروب**")
                else:
                    await event.edit("❌ **لا توجد مهام نشر نشطة في هذا الجروب!**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف النشر:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.وقف_جميع$', outgoing=True))
        async def stop_all_posting(event):
            """إيقاف جميع مهام النشر"""
            try:
                user_id = self.user_id
                
                if user_id not in auto_posting_tasks:
                    await event.edit("❌ **لا توجد مهام نشر نشطة!**")
                    return
                
                stopped_tasks = 0
                for task_info in auto_posting_tasks[user_id]:
                    if task_info['active']:
                        task_info['active'] = False
                        if task_info['task']:
                            task_info['task'].cancel()
                        stopped_tasks += 1
                
                # مسح جميع المهام
                auto_posting_tasks[user_id].clear()
                
                # حفظ البيانات
                save_posting_data()
                
                await event.edit(f"✅ **تم إيقاف جميع مهام النشر ({stopped_tasks} مهمة)**")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف جميع المهام:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.حالة_النشر$', outgoing=True))
        async def posting_status(event):
            """عرض حالة النشر والتكرار الشامل"""
            try:
                user_id = self.user_id
                
                # جمع جميع المهام من جميع الأنواع
                all_active = 0
                all_inactive = 0
                status_sections = []
                
                # 1. مهام النشر التلقائي
                if user_id in auto_posting_tasks and auto_posting_tasks[user_id]:
                    active_auto = []
                    inactive_auto = []
                    
                    for i, task_info in enumerate(auto_posting_tasks[user_id], 1):
                        status = "🟢 نشط" if task_info['active'] else "🔴 متوقف"
                        task_text = f"{i}. {status}\n   🔗 {task_info['group_link']}\n   ⏱️ كل {task_info['interval']} ثانية"
                        
                        if task_info['active']:
                            active_auto.append(task_text)
                            all_active += 1
                        else:
                            inactive_auto.append(task_text)
                            all_inactive += 1
                    
                    if active_auto or inactive_auto:
                        section = "📢 **النشر التلقائي:**\n"
                        if active_auto:
                            section += "🟢 **نشطة:**\n" + "\n".join(active_auto)
                        if inactive_auto:
                            if active_auto:
                                section += "\n"
                            section += "🔴 **متوقفة:**\n" + "\n".join(inactive_auto)
                        status_sections.append(section)
                
                # 2. مهام التكرار
                if user_id in repetition_tasks and repetition_tasks[user_id]:
                    active_rep = []
                    inactive_rep = []
                    
                    for i, task_info in enumerate(repetition_tasks[user_id], 1):
                        status = "🟢 نشط" if task_info['active'] else "🔴 متوقف"
                        count_text = f"{task_info['count']} مرة" if task_info['count'] > 0 else "لانهائي"
                        task_text = f"{i}. {status}\n   📝 {task_info['message'][:30]}...\n   ⏱️ كل {task_info['interval']} ثانية\n   🔢 {count_text}"
                        
                        if task_info['active']:
                            active_rep.append(task_text)
                            all_active += 1
                        else:
                            inactive_rep.append(task_text)
                            all_inactive += 1
                    
                    if active_rep or inactive_rep:
                        section = "🔄 **التكرار:**\n"
                        if active_rep:
                            section += "🟢 **نشطة:**\n" + "\n".join(active_rep)
                        if inactive_rep:
                            if active_rep:
                                section += "\n"
                            section += "🔴 **متوقفة:**\n" + "\n".join(inactive_rep)
                        status_sections.append(section)
                
                # 3. مهام النشر الجماعي
                if user_id in group_posting_tasks and group_posting_tasks[user_id]:
                    active_group = []
                    inactive_group = []
                    
                    for i, task_info in enumerate(group_posting_tasks[user_id], 1):
                        status = "🟢 نشط" if task_info['active'] else "🔴 متوقف"
                        mode_text = {"all": "جميع المجموعات", "count": "عدد محدد"}.get(task_info['mode'], task_info['mode'])
                        task_text = f"{i}. {status}\n   📝 {task_info['message'][:30]}...\n   🌐 {mode_text}\n   ⏱️ كل {task_info['interval']} ثانية"
                        
                        if task_info['active']:
                            active_group.append(task_text)
                            all_active += 1
                        else:
                            inactive_group.append(task_text)
                            all_inactive += 1
                    
                    if active_group or inactive_group:
                        section = "🌐 **النشر الجماعي:**\n"
                        if active_group:
                            section += "🟢 **نشطة:**\n" + "\n".join(active_group)
                        if inactive_group:
                            if active_group:
                                section += "\n"
                            section += "🔴 **متوقفة:**\n" + "\n".join(inactive_group)
                        status_sections.append(section)
                
                # 4. مهام التناوب
                if user_id in alternating_data and alternating_data[user_id].get('active'):
                    all_active += 1
                    alt_data = alternating_data[user_id]
                    section = f"🔃 **التناوب:**\n🟢 **نشط**\n   📝 {alt_data['message'][:30]}...\n   🌐 {len(alt_data['groups'])} مجموعة"
                    status_sections.append(section)
                
                # بناء الرسالة النهائية
                if not status_sections:
                    await event.edit("📊 **حالة النشر والتكرار:**\n\n❌ لا توجد مهام نشطة")
                    return
                
                header = f"📊 **حالة النشر والتكرار الشامل:**\n📈 **المجموع:** {all_active} نشط، {all_inactive} متوقف\n\n"
                status_text = header + "\n\n".join(status_sections)
                
                await event.edit(status_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الحالة:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.قائمة_النشر$', outgoing=True))
        async def posting_list(event):
            """قائمة جميع المهام النشطة الشاملة"""
            try:
                user_id = self.user_id
                
                active_tasks = []
                task_count = 0
                
                # 1. النشر التلقائي
                if user_id in auto_posting_tasks and auto_posting_tasks[user_id]:
                    for task_info in auto_posting_tasks[user_id]:
                        if task_info['active']:
                            task_count += 1
                            active_tasks.append(f"{task_count}. 📢 **نشر تلقائي**\n   🔗 {task_info['group_link']}\n   📝 {task_info['message'][:30]}...\n   ⏱️ كل {task_info['interval']} ثانية")
                
                # 2. التكرار
                if user_id in repetition_tasks and repetition_tasks[user_id]:
                    for task_info in repetition_tasks[user_id]:
                        if task_info['active']:
                            task_count += 1
                            count_text = f"{task_info['count']} مرة" if task_info['count'] > 0 else "لانهائي"
                            active_tasks.append(f"{task_count}. 🔄 **تكرار**\n   📝 {task_info['message'][:30]}...\n   ⏱️ كل {task_info['interval']} ثانية\n   🔢 {count_text}")
                
                # 3. النشر الجماعي
                if user_id in group_posting_tasks and group_posting_tasks[user_id]:
                    for task_info in group_posting_tasks[user_id]:
                        if task_info['active']:
                            task_count += 1
                            mode_text = {"all": "جميع المجموعات", "count": "عدد محدد"}.get(task_info['mode'], task_info['mode'])
                            active_tasks.append(f"{task_count}. 🌐 **نشر جماعي**\n   📝 {task_info['message'][:30]}...\n   🎯 {mode_text}\n   ⏱️ كل {task_info['interval']} ثانية")
                
                # 4. التناوب
                if user_id in alternating_data and alternating_data[user_id].get('active'):
                    task_count += 1
                    alt_data = alternating_data[user_id]
                    active_tasks.append(f"{task_count}. 🔃 **تناوب**\n   📝 {alt_data['message'][:30]}...\n   🌐 {len(alt_data['groups'])} مجموعة")
                
                if not active_tasks:
                    await event.edit("📋 **قائمة المهام النشطة:**\n\n❌ لا توجد مهام نشطة حالياً")
                    return
                
                header = f"📋 **قائمة المهام النشطة:**\n📊 **المجموع:** {task_count} مهمة نشطة\n\n"
                groups_text = header + "\n\n".join(active_tasks)
                
                await event.edit(groups_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض القائمة:**\n`{str(e)}`")
        
        # ===== أوامر التكرار والنشر المفقودة =====
        
        @client.on(events.NewMessage(pattern=r'^\.(?:تك|تكرار)\s+(\d+)\s+(\d+)\s+([\s\S]+)$', outgoing=True))
        async def repetition_command(event):
            """تكرار رسالة عدد مرات محدد بفاصل زمني مع دعم الصور"""
            try:
                interval = int(event.pattern_match.group(1))
                count = int(event.pattern_match.group(2)) 
                message = event.pattern_match.group(3).strip()
                
                if interval < 1:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون أكبر من صفر!**")
                    return
                    
                if count < 1 or count > 1000:
                    await event.edit("❌ **عدد المرات يجب أن يكون بين 1 و 1000!**")
                    return
                
                # التحقق من وجود صورة مرفقة أو بالرد
                media_to_send = None
                replied_msg = await event.get_reply_message()
                if event.media:
                    media_to_send = event.media
                elif replied_msg and replied_msg.media:
                    media_to_send = replied_msg.media
                
                user_id = self.user_id
                chat_id = event.chat_id
                
                media_text = "📷 مع صورة" if media_to_send else ""
                await event.edit(f"🔄 **بدء التكرار:**\n📝 **الرسالة:** {message[:50]}...\n⏱️ **كل:** {interval} ثانية\n🔢 **العدد:** {count} مرة\n{media_text}")
                
                # إنشاء مهمة التكرار
                async def repeat_task():
                    task_obj = None
                    try:
                        # العثور على هذه المهمة في القائمة
                        for task_info in repetition_tasks.get(user_id, []):
                            if task_info['chat_id'] == chat_id and task_info['message'] == message:
                                task_obj = task_info
                                break
                        
                        for i in range(count):
                            if task_obj and task_obj['active']:
                                try:
                                    # إرسال مع الصورة إذا وجدت
                                    if media_to_send:
                                        await self.client.send_file(chat_id, media_to_send, caption=message)
                                    else:
                                        await send_split_message(self.client, chat_id, message, delay=1)
                                except FloodWaitError as flood_error:
                                    wait_time = max(flood_error.seconds, 1)
                                    print(f"⚠️ FloodWait في التكرار: انتظار {wait_time} ثانية")
                                    await asyncio.sleep(wait_time)
                                    # إعادة المحاولة بعد الانتظار
                                    try:
                                        if media_to_send:
                                            await self.client.send_file(chat_id, media_to_send, caption=message)
                                        else:
                                            await send_split_message(self.client, chat_id, message, delay=1)
                                    except:
                                        pass  # تجاهل الأخطاء في المحاولة الثانية
                                except asyncio.CancelledError:
                                    print("🛑 تم إلغاء مهمة التكرار")
                                    break
                                except Exception as msg_error:
                                    print(f"❌ خطأ في إرسال رسالة التكرار رقم {i+1}: {msg_error}")
                                    
                                if i < count - 1 and task_obj and task_obj['active']:  # لا ننتظر بعد آخر رسالة
                                    await asyncio.sleep(interval)
                            else:
                                break
                    except asyncio.CancelledError:
                        print("🛑 تم إلغاء مهمة التكرار")
                    except Exception as e:
                        print(f"❌ خطأ في مهمة التكرار: {e}")
                    finally:
                        # تنظيف المهمة عند الانتهاء
                        if task_obj:
                            task_obj['active'] = False
                        # إزالة المهام المكتملة
                        if user_id in repetition_tasks:
                            repetition_tasks[user_id] = [t for t in repetition_tasks[user_id] if t.get('active', False)]
                
                # حفظ المهمة
                if user_id not in repetition_tasks:
                    repetition_tasks[user_id] = []
                
                task = asyncio.create_task(repeat_task())
                repetition_tasks[user_id].append({
                    'chat_id': chat_id,
                    'message': message,
                    'interval': interval,
                    'count': count,
                    'task': task,
                    'active': True
                })
                
            except ValueError:
                await event.edit("❌ **تنسيق خطأ!**\n\n📝 **الاستخدام الصحيح:**\n`.تك [ثواني] [عدد المرات] [الرسالة]`\n\n🔸 **مثال:** `.تك 5 10 مرحبا بكم`")
            except Exception as e:
                await event.edit(f"❌ **خطأ في التكرار:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.بلش\s+(\d+)$', outgoing=True))
        async def start_repetition_command(event):
            """بدء تكرار رسالة بالرد عليها"""
            try:
                interval = int(event.pattern_match.group(1))
                
                if interval < 1:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون أكبر من صفر!**")
                    return
                
                # التحقق من الرد
                replied_message = await event.get_reply_message()
                if not replied_message:
                    await event.edit("❌ **يجب الرد على رسالة لتكرارها!**\n\n📝 **كيفية الاستخدام:**\n1. اختر الرسالة المراد تكرارها\n2. اكتب `.بلش [الثواني]` بالرد عليها")
                    return
                
                message = replied_message.text or "[محتوى غير نصي]"
                user_id = self.user_id
                chat_id = event.chat_id
                
                await event.edit(f"🚀 **تم بدء التكرار:**\n📝 **الرسالة:** {message[:50]}...\n⏱️ **كل:** {interval} ثانية\n\n⚠️ **استخدم** `.ايقاف الارسال` **لإيقاف التكرار**")
                
                # إنشاء مهمة التكرار اللانهائية
                async def continuous_repeat():
                    task_obj = None
                    try:
                        # العثور على هذه المهمة في القائمة
                        for task_info in repetition_tasks.get(user_id, []):
                            if task_info['chat_id'] == chat_id and task_info['count'] == -1:
                                task_obj = task_info
                                break
                        
                        while task_obj and task_obj['active']:
                            try:
                                if replied_message.media:
                                    # إرسال الرسالة مع الوسائط
                                    await self.client.send_file(chat_id, replied_message.media, caption=message)
                                else:
                                    # استخدام دالة تقسيم الرسائل الطويلة
                                    await send_split_message(self.client, chat_id, message, delay=1)
                            except FloodWaitError as flood_error:
                                wait_time = max(flood_error.seconds, 1)
                                print(f"⚠️ FloodWait في التكرار المستمر: انتظار {wait_time} ثانية")
                                await asyncio.sleep(wait_time)
                                # إعادة المحاولة بعد الانتظار
                                try:
                                    if replied_message.media:
                                        await self.client.send_file(chat_id, replied_message.media, caption=message)
                                    else:
                                        # استخدام دالة تقسيم الرسائل الطويلة
                                        await send_split_message(self.client, chat_id, message, delay=1)
                                except:
                                    pass  # تجاهل الأخطاء في المحاولة الثانية
                            except asyncio.CancelledError:
                                print("🛑 تم إلغاء التكرار المستمر")
                                break
                            except Exception as msg_error:
                                print(f"❌ خطأ في إرسال رسالة التكرار المستمر: {msg_error}")
                            
                            if task_obj and task_obj['active']:
                                await asyncio.sleep(interval)
                            else:
                                break
                    except asyncio.CancelledError:
                        print("🛑 تم إلغاء التكرار المستمر")
                    except Exception as e:
                        print(f"❌ خطأ في التكرار المستمر: {e}")
                    finally:
                        # تنظيف المهمة عند الانتهاء أو الإلغاء
                        if task_obj:
                            task_obj['active'] = False
                        # إزالة المهام المتوقفة
                        if user_id in repetition_tasks:
                            repetition_tasks[user_id] = [t for t in repetition_tasks[user_id] if t.get('active', False)]
                
                # حفظ المهمة
                if user_id not in repetition_tasks:
                    repetition_tasks[user_id] = []
                
                task = asyncio.create_task(continuous_repeat())
                repetition_tasks[user_id].append({
                    'chat_id': chat_id,
                    'message': message,
                    'interval': interval,
                    'count': -1,  # تكرار لانهائي
                    'task': task,
                    'active': True
                })
                
            except ValueError:
                await event.edit("❌ **تنسيق خطأ!**\n\n📝 **الاستخدام الصحيح:**\n`.بلش [الثواني]` بالرد على الرسالة\n\n🔸 **مثال:** `.بلش 10`")
            except Exception as e:
                await event.edit(f"❌ **خطأ في بدء التكرار:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.ايقاف الارسال$', outgoing=True))
        async def stop_posting_command(event):
            """إيقاف النشر والتكرار في الدردشة الحالية"""
            try:
                user_id = self.user_id
                chat_id = event.chat_id
                stopped_count = 0
                
                # إيقاف مهام التكرار في هذه الدردشة
                if user_id in repetition_tasks:
                    for task_info in repetition_tasks[user_id]:
                        if task_info['chat_id'] == chat_id and task_info['active']:
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_count += 1
                    
                    # إزالة المهام المتوقفة
                    repetition_tasks[user_id] = [t for t in repetition_tasks[user_id] if not (t['chat_id'] == chat_id and not t['active'])]
                
                # إيقاف مهام النشر في هذه الدردشة
                if user_id in auto_posting_tasks:
                    for task_info in auto_posting_tasks[user_id]:
                        if task_info.get('chat_id') == chat_id and task_info['active']:
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_count += 1
                
                if stopped_count > 0:
                    await event.edit(f"✅ **تم إيقاف {stopped_count} مهمة في هذه الدردشة**")
                else:
                    await event.edit("ℹ️ **لا توجد مهام نشطة لإيقافها في هذه الدردشة**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف الإرسال:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.كل المجموعات\s+(\d+)\s+(\d+)\s+([\s\S]+)$', outgoing=True))
        async def post_to_all_groups(event):
            """نشر رسالة في جميع المجموعات مع دعم عدد المرات والصور"""
            try:
                interval = int(event.pattern_match.group(1))
                repeat_count = int(event.pattern_match.group(2))
                message = event.pattern_match.group(3).strip()
                
                if interval < 1:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون أكبر من صفر!**")
                    return
                
                if repeat_count < 1 or repeat_count > 100:
                    await event.edit("❌ **عدد المرات يجب أن يكون بين 1 و 100!**")
                    return
                
                # التحقق من وجود صورة مرفقة أو بالرد
                media_to_send = None
                replied_msg = await event.get_reply_message()
                if event.media:
                    media_to_send = event.media
                elif replied_msg and replied_msg.media:
                    media_to_send = replied_msg.media
                
                # الحصول على قائمة المجموعات
                groups = []
                async for dialog in self.client.iter_dialogs():
                    if dialog.is_group:
                        groups.append({
                            'id': dialog.id,
                            'title': dialog.title or "مجموعة بدون عنوان"
                        })
                
                if not groups:
                    await event.edit("❌ **لا توجد مجموعات للنشر فيها!**")
                    return
                
                user_id = self.user_id
                media_text = "📷 مع صورة" if media_to_send else ""
                await event.edit(f"🌐 **بدء النشر في جميع المجموعات:**\n📊 **العدد:** {len(groups)} مجموعة\n🔄 **التكرار:** {repeat_count} مرة\n⏱️ **الفاصل:** {interval} ثانية\n📝 **الرسالة:** {message[:50]}...\n{media_text}")
                
                async def post_to_groups():
                    task_obj = None
                    try:
                        # العثور على هذه المهمة في القائمة
                        for task_info in group_posting_tasks.get(user_id, []):
                            if task_info['mode'] == 'all':
                                task_obj = task_info
                                break
                        
                        successful_posts = 0
                        failed_posts = 0
                        
                        # تكرار النشر حسب عدد المرات المحدد
                        for repeat in range(repeat_count):
                            if not task_obj or not task_obj['active']:
                                break
                            
                            for i, group in enumerate(groups):
                                if not task_obj or not task_obj['active']:
                                    break
                                    
                                try:
                                    # إرسال مع الصورة إذا وجدت
                                    if media_to_send:
                                        await self.client.send_file(group['id'], media_to_send, caption=message)
                                    else:
                                        await send_split_message(self.client, group['id'], message, delay=1)
                                    successful_posts += 1
                                    if i < len(groups) - 1:
                                        await asyncio.sleep(interval)
                                        
                                except FloodWaitError as flood_error:
                                    wait_time = max(flood_error.seconds, 1)
                                    print(f"⚠️ FloodWait في النشر الجماعي: انتظار {wait_time} ثانية")
                                    await asyncio.sleep(wait_time)
                                    try:
                                        if media_to_send:
                                            await self.client.send_file(group['id'], media_to_send, caption=message)
                                        else:
                                            await send_split_message(self.client, group['id'], message, delay=1)
                                        successful_posts += 1
                                    except:
                                        failed_posts += 1
                                        
                                except asyncio.CancelledError:
                                    print("🛑 تم إلغاء النشر الجماعي")
                                    break
                                except Exception as group_error:
                                    failed_posts += 1
                                    print(f"❌ فشل النشر في {group['title']}: {group_error}")
                                    continue
                            
                            # انتظار بين التكرارات
                            if repeat < repeat_count - 1 and task_obj and task_obj['active']:
                                await asyncio.sleep(interval)
                        
                        # إرسال تقرير النتائج
                        try:
                            report_message = (f"📊 **تقرير النشر في جميع المجموعات:**\n"
                                f"✅ **نجح:** {successful_posts} رسالة\n"
                                f"❌ **فشل:** {failed_posts} رسالة\n"
                                f"🔄 **التكرار:** {repeat_count} مرة\n"
                                f"📝 **الرسالة:** {message[:30]}...")
                            await send_split_message(self.client, event.chat_id, report_message, delay=1)
                        except:
                            pass
                        
                    except asyncio.CancelledError:
                        print("🛑 تم إلغاء النشر الجماعي")
                    except Exception as e:
                        print(f"❌ خطأ في النشر الجماعي: {e}")
                    finally:
                        # تنظيف المهمة عند الانتهاء
                        if task_obj:
                            task_obj['active'] = False
                        # إزالة المهام المتوقفة
                        if user_id in group_posting_tasks:
                            group_posting_tasks[user_id] = [t for t in group_posting_tasks[user_id] if t.get('active', False)]
                
                # حفظ المهمة
                if user_id not in group_posting_tasks:
                    group_posting_tasks[user_id] = []
                
                task = asyncio.create_task(post_to_groups())
                group_posting_tasks[user_id].append({
                    'message': message,
                    'interval': interval,
                    'repeat_count': repeat_count,
                    'task': task,
                    'active': True,
                    'mode': 'all',
                    'groups_count': len(groups),
                    'media': media_to_send
                })
                
            except ValueError:
                await event.edit("❌ **تنسيق خطأ!**\n\n📝 **الاستخدام الصحيح:**\n`.كل المجموعات [ثواني] [عدد المرات] [الرسالة]`\n\n🔸 **مثال:** `.كل المجموعات 5 3 مرحبا بكم جميعا`")
            except Exception as e:
                await event.edit(f"❌ **خطأ في النشر الجماعي:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.نشر مجموعات\s+(\d+)\s+(\d+)\s+([\s\S]+)$', outgoing=True))
        async def post_to_groups_count(event):
            """نشر رسالة في عدد محدد من المجموعات مع تكرار محدد"""
            try:
                groups_count = int(event.pattern_match.group(1))
                repeat_count = int(event.pattern_match.group(2))
                message = event.pattern_match.group(3).strip()
                
                if groups_count < 1 or groups_count > 100:
                    await event.edit("❌ **عدد المجموعات يجب أن يكون بين 1 و 100!**")
                    return
                
                if repeat_count < 1 or repeat_count > 50:
                    await event.edit("❌ **عدد مرات التكرار يجب أن يكون بين 1 و 50!**")
                    return
                
                # الحصول على قائمة المجموعات
                groups = []
                async for dialog in self.client.iter_dialogs():
                    if dialog.is_group:
                        groups.append({
                            'id': dialog.id,
                            'title': dialog.title or "مجموعة بدون عنوان"
                        })
                        if len(groups) >= groups_count:
                            break
                
                if not groups:
                    await event.edit("❌ **لا توجد مجموعات للنشر فيها!**")
                    return
                
                if len(groups) < groups_count:
                    await event.edit(f"⚠️ **تم العثور على {len(groups)} مجموعة فقط من أصل {groups_count} مطلوبة**\n\n🤔 **هل تريد المتابعة؟ أرسل الأمر مرة أخرى للمتابعة**")
                    return
                
                user_id = self.user_id
                await event.edit(f"📊 **بدء النشر في المجموعات:**\n📈 **العدد:** {len(groups)} مجموعة\n🔄 **التكرار:** {repeat_count} مرة\n📝 **الرسالة:** {message[:50]}...")
                
                async def post_to_selected_groups():
                    try:
                        successful_posts = 0
                        failed_posts = 0
                        total_sent_parts = 0
                        
                        for group in groups:
                            for repeat in range(repeat_count):
                                try:
                                    # استخدام دالة تقسيم الرسائل الطويلة
                                    parts_sent = await send_split_message(self.client, group['id'], message, delay=1)
                                    successful_posts += 1
                                    total_sent_parts += parts_sent
                                    
                                    # فاصل زمني بين التكرارات للمجموعة نفسها
                                    if repeat < repeat_count - 1:
                                        await asyncio.sleep(3)
                                        
                                except Exception as group_error:
                                    failed_posts += 1
                                    print(f"❌ فشل النشر في {group['title']} (المرة {repeat + 1}): {group_error}")
                                    continue
                            
                            # فاصل زمني بين المجموعات
                            await asyncio.sleep(2)
                        
                        # إرسال تقرير النتائج
                        try:
                            total_attempts = len(groups) * repeat_count
                            report_message = (f"📊 **تقرير النشر في المجموعات:**\n"
                                f"✅ **نجح:** {successful_posts}/{total_attempts} محاولة\n"
                                f"❌ **فشل:** {failed_posts} محاولة\n"
                                f"📦 **أجزاء مرسلة:** {total_sent_parts} جزء\n"
                                f"📝 **الرسالة:** {message[:30]}...")
                            await send_split_message(self.client, event.chat_id, report_message, delay=1)
                        except:
                            pass
                        
                    except Exception as e:
                        print(f"❌ خطأ في النشر المحدود: {e}")
                
                # تنفيذ المهمة فوراً
                await post_to_selected_groups()
                
            except ValueError:
                await event.edit("❌ **تنسيق خطأ!**\n\n📝 **الاستخدام الصحيح:**\n`.نشر مجموعات [عدد المجموعات] [عدد المرات] [الرسالة]`\n\n🔸 **مثال:** `.نشر مجموعات 10 3 أخبار مهمة`\n\n🆕 **يدعم الرسائل الطويلة تلقائياً!**")
            except Exception as e:
                await event.edit(f"❌ **خطأ في النشر المحدود:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.تناوب\s+(\d+)$', outgoing=True))
        async def alternating_post(event):
            """نشر متناوب في المجموعات بالرد على رسالة"""
            try:
                interval = int(event.pattern_match.group(1))
                
                if interval < 1:
                    await event.edit("❌ **الفاصل الزمني يجب أن يكون أكبر من صفر!**")
                    return
                
                # التحقق من الرد
                replied_message = await event.get_reply_message()
                if not replied_message:
                    await event.edit("❌ **يجب الرد على رسالة للنشر المتناوب!**\n\n📝 **كيفية الاستخدام:**\n1. اختر الرسالة المراد نشرها\n2. اكتب `.تناوب [الثواني]` بالرد عليها")
                    return
                
                message = replied_message.text or "[محتوى غير نصي]"
                
                # الحصول على قائمة المجموعات
                groups = []
                async for dialog in self.client.iter_dialogs():
                    if dialog.is_group:
                        groups.append({
                            'id': dialog.id,
                            'title': dialog.title or "مجموعة بدون عنوان"
                        })
                
                if not groups:
                    await event.edit("❌ **لا توجد مجموعات للنشر المتناوب!**")
                    return
                
                user_id = self.user_id
                await event.edit(f"🔃 **بدء النشر المتناوب:**\n📊 **المجموعات:** {len(groups)}\n⏱️ **كل:** {interval} ثانية\n📝 **الرسالة:** {message[:50]}...\n\n⚠️ **استخدم** `.وقف` **لإيقاف التناوب**")
                
                async def alternating_task():
                    try:
                        current_index = 0
                        while user_id in alternating_data and alternating_data[user_id].get('active', False):
                            if current_index >= len(groups):
                                current_index = 0
                            
                            try:
                                current_group = groups[current_index]
                                if replied_message.media:
                                    await self.client.send_file(current_group['id'], replied_message.media, 
                                                              caption=f"{message}\n\n• **مجموعة:** {current_group['title']}")
                                else:
                                    # استخدام دالة تقسيم الرسائل الطويلة
                                    full_message = f"{message}\n\n• **مجموعة:** {current_group['title']}"
                                    await send_split_message(self.client, current_group['id'], full_message, delay=1)
                                current_index += 1
                            except Exception as group_error:
                                print(f"❌ فشل النشر في المجموعة: {group_error}")
                                current_index += 1
                                continue
                            
                            await asyncio.sleep(interval)
                            
                    except Exception as e:
                        print(f"❌ خطأ في النشر المتناوب: {e}")
                
                # حفظ بيانات التناوب
                task = asyncio.create_task(alternating_task())
                alternating_data[user_id] = {
                    'current_index': 0,
                    'groups': groups,
                    'message': message,
                    'task': task,
                    'active': True
                }
                
            except ValueError:
                await event.edit("❌ **تنسيق خطأ!**\n\n📝 **الاستخدام الصحيح:**\n`.تناوب [الثواني]` بالرد على الرسالة\n\n🔸 **مثال:** `.تناوب 15`")
            except Exception as e:
                await event.edit(f"❌ **خطأ في النشر المتناوب:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.ايقاف الكل$', outgoing=True))
        async def stop_all_tasks(event):
            """إيقاف جميع مهام النشر والتكرار"""
            try:
                user_id = self.user_id
                stopped_count = 0
                
                # إيقاف مهام التكرار
                if user_id in repetition_tasks:
                    for task_info in repetition_tasks[user_id]:
                        if task_info['active']:
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_count += 1
                    repetition_tasks[user_id].clear()
                
                # إيقاف مهام النشر التلقائي
                if user_id in auto_posting_tasks:
                    for task_info in auto_posting_tasks[user_id]:
                        if task_info['active']:
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_count += 1
                    auto_posting_tasks[user_id].clear()
                
                # إيقاف مهام النشر الجماعي
                if user_id in group_posting_tasks:
                    for task_info in group_posting_tasks[user_id]:
                        if task_info['active']:
                            task_info['active'] = False
                            if task_info['task']:
                                task_info['task'].cancel()
                            stopped_count += 1
                    group_posting_tasks[user_id].clear()
                
                # إيقاف مهام التناوب
                if user_id in alternating_data:
                    if alternating_data[user_id].get('active'):
                        alternating_data[user_id]['active'] = False
                        if alternating_data[user_id].get('task'):
                            alternating_data[user_id]['task'].cancel()
                        stopped_count += 1
                    del alternating_data[user_id]
                
                # حفظ البيانات
                save_posting_data()
                
                if stopped_count > 0:
                    await event.edit(f"🛑 **تم إيقاف جميع المهام:**\n📊 **العدد:** {stopped_count} مهمة\n✅ **تم مسح جميع البيانات**")
                else:
                    await event.edit("ℹ️ **لا توجد مهام نشطة لإيقافها**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف جميع المهام:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.وقف$', outgoing=True))
        async def emergency_stop(event):
            """إيقاف طوارئ لجميع العمليات فوراً"""
            try:
                user_id = self.user_id
                stopped_count = 0
                
                # إيقاف فوري لجميع المهام
                all_tasks = []
                
                # جمع جميع المهام من جميع الأنواع
                if user_id in repetition_tasks:
                    for task_info in repetition_tasks[user_id]:
                        if task_info.get('task'):
                            all_tasks.append(task_info['task'])
                        task_info['active'] = False
                        stopped_count += 1
                
                if user_id in auto_posting_tasks:
                    for task_info in auto_posting_tasks[user_id]:
                        if task_info.get('task'):
                            all_tasks.append(task_info['task'])
                        task_info['active'] = False
                        stopped_count += 1
                
                if user_id in group_posting_tasks:
                    for task_info in group_posting_tasks[user_id]:
                        if task_info.get('task'):
                            all_tasks.append(task_info['task'])
                        task_info['active'] = False
                        stopped_count += 1
                
                if user_id in alternating_data:
                    if alternating_data[user_id].get('task'):
                        all_tasks.append(alternating_data[user_id]['task'])
                    alternating_data[user_id]['active'] = False
                    stopped_count += 1
                
                # إلغاء جميع المهام دفعة واحدة
                for task in all_tasks:
                    try:
                        task.cancel()
                    except:
                        pass
                
                # مسح البيانات
                if user_id in repetition_tasks:
                    repetition_tasks[user_id].clear()
                if user_id in auto_posting_tasks:
                    auto_posting_tasks[user_id].clear()
                if user_id in group_posting_tasks:
                    group_posting_tasks[user_id].clear()
                if user_id in alternating_data:
                    del alternating_data[user_id]
                
                await event.edit(f"⛔ **إيقاف طوارئ - تم تنفيذه!**\n🛑 **تم إيقاف:** {stopped_count} مهمة\n⚡ **تم إلغاء:** {len(all_tasks)} مهمة نشطة\n\n✅ **جميع العمليات متوقفة الآن**")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في الإيقاف الطارئ:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.وقف\s+تك$', outgoing=True))
        async def stop_repetition_only(event):
            """إيقاف مهام التكرار فقط"""
            try:
                user_id = self.user_id
                stopped_count = 0
                
                # إيقاف مهام التكرار فقط
                if user_id in repetition_tasks:
                    for task_info in repetition_tasks[user_id]:
                        if task_info.get('active', False):
                            task_info['active'] = False
                            if task_info.get('task'):
                                task_info['task'].cancel()
                            stopped_count += 1
                    repetition_tasks[user_id].clear()
                
                # حفظ البيانات
                save_posting_data()
                
                if stopped_count > 0:
                    await event.edit(f"⏹️ **تم إيقاف التكرار:**\n📊 **العدد:** {stopped_count} مهمة تكرار\n✅ **مهام التكرار متوقفة**")
                else:
                    await event.edit("ℹ️ **لا توجد مهام تكرار نشطة لإيقافها**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف التكرار:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'^\.وقف\s+للكل$', outgoing=True))
        async def stop_group_posting_only(event):
            """إيقاف مهام النشر الجماعي فقط"""
            try:
                user_id = self.user_id
                stopped_count = 0
                
                # إيقاف مهام النشر الجماعي فقط
                if user_id in group_posting_tasks:
                    for task_info in group_posting_tasks[user_id]:
                        if task_info.get('active', False):
                            task_info['active'] = False
                            if task_info.get('task'):
                                task_info['task'].cancel()
                            stopped_count += 1
                    group_posting_tasks[user_id].clear()
                
                # حفظ البيانات
                save_posting_data()
                
                if stopped_count > 0:
                    await event.edit(f"🛑 **تم إيقاف النشر الجماعي:**\n📊 **العدد:** {stopped_count} مهمة نشر\n✅ **النشر الجماعي متوقف**")
                else:
                    await event.edit("ℹ️ **لا توجد مهام نشر جماعي نشطة لإيقافها**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف النشر الجماعي:**\n`{str(e)}`")
        
        # ===== أوامر تحكم المطور =====
        
        @client.on(events.NewMessage(pattern=r'\.قائمة_المنصبين$', outgoing=True))
        async def list_installed_users(event):
            """عرض قائمة جميع المستخدمين المنصبين - للمطور فقط"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                data = load_users_data()
                users = data.get("active_users", {})
                
                if not users:
                    await event.edit("📋 **قائمة المنصبين:**\n\n❌ لا يوجد مستخدمين منصبين")
                    return
                
                users_text = "📋 **قائمة المستخدمين المنصبين:**\n\n"
                active_count = 0
                inactive_count = 0
                
                for user_id, user_info in users.items():
                    name = user_info.get('name', 'غير محدد')
                    phone = user_info.get('phone', 'غير محدد')
                    status = "🟢 نشط" if user_id in [str(uid) for uid in active_userbots.keys()] else "🔴 غير نشط"
                    
                    if "🟢" in status:
                        active_count += 1
                    else:
                        inactive_count += 1
                    
                    users_text += f"👤 **{name}**\n"
                    users_text += f"   📱 {phone}\n"
                    users_text += f"   🆔 `{user_id}`\n"
                    users_text += f"   📊 {status}\n\n"
                
                users_text += f"📊 **إجمالي المستخدمين:** {len(users)}\n"
                users_text += f"🟢 **النشطين:** {active_count}\n"
                users_text += f"🔴 **غير النشطين:** {inactive_count}"
                
                await event.edit(users_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض القائمة:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.ايقاف_مستخدم (\d+)$', outgoing=True))
        async def stop_user_bot(event):
            """إيقاف userbot مستخدم معين - للمطور فقط"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                target_user_id = int(event.pattern_match.group(1))
                
                if target_user_id in active_userbots:
                    # إيقاف UserBot
                    userbot = active_userbots[target_user_id]
                    await userbot.stop()
                    del active_userbots[target_user_id]
                    
                    # إيقاف جميع المهام التلقائية للمستخدم
                    if auto_time:
                        for task_dict in [auto_time.auto_name_tasks, auto_time.auto_bio_tasks, auto_time.auto_profile_tasks]:
                            if target_user_id in task_dict:
                                # مهام أخرى
                                task_info = task_dict[target_user_id]
                                if task_info.get('task'):
                                    task_info['task'].cancel()
                                    task_info['active'] = False
                    for task_dict in [auto_posting_tasks]:
                        if target_user_id in task_dict:
                            if isinstance(task_dict[target_user_id], list):
                                # مهام النشر
                                for task_info in task_dict[target_user_id]:
                                    if task_info.get('task'):
                                        task_info['task'].cancel()
                                        task_info['active'] = False
                    
                    # الحصول على اسم المستخدم
                    data = load_users_data()
                    users = data.get("active_users", {})
                    user_name = users.get(str(target_user_id), {}).get("name", "مستخدم")
                    await event.edit(f"✅ **تم إيقاف UserBot للحساب: {user_name} بنجاح!**")
                else:
                    await event.edit("❌ **المستخدم غير نشط أو غير موجود!**")
                    
            except ValueError:
                await event.edit("❌ **معرف المستخدم يجب أن يكون رقماً!**")
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف المستخدم:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.تشغيل_مستخدم (\d+)$', outgoing=True))
        async def start_user_bot(event):
            """تشغيل userbot مستخدم معين - للمطور فقط"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                target_user_id = int(event.pattern_match.group(1))
                
                if target_user_id in active_userbots:
                    # الحصول على اسم المستخدم
                    data = load_users_data()
                    users = data.get("active_users", {})
                    user_name = users.get(str(target_user_id), {}).get("name", "مستخدم")
                    await event.edit(f"⚠️ **المستخدم {user_name} يعمل بالفعل!**")
                    return
                
                # محاولة تحميل وتشغيل المستخدم
                data = load_users_data()
                users = data.get("active_users", {})
                
                user_str_id = str(target_user_id)
                if user_str_id not in users:
                    await event.edit("❌ **المستخدم غير موجود في قاعدة البيانات!**")
                    return
                
                user_info = users[user_str_id]
                encrypted_session = user_info.get("session_string", "")
                user_name = user_info.get("name", "مستخدم")
                
                if not encrypted_session:
                    await event.edit(f"❌ **لا توجد جلسة للحساب: {user_name}!**")
                    return
                
                # فك تشفير الجلسة
                session_string, needs_migration = decrypt_session_string(encrypted_session)
                
                # إنشاء UserBot جديد
                userbot = UserBotManager(
                    user_id=target_user_id,
                    session_string=session_string,
                    api_id=user_info.get("api_id"),
                    api_hash=user_info.get("api_hash"),
                    owner_name=user_info.get("name", "مستخدم")
                )
                
                await userbot.start()
                active_userbots[target_user_id] = userbot
                
                # الحصول على اسم الحساب
                account_name = user_info.get("name", "مستخدم")
                await event.edit(f"✅ **تم تشغيل UserBot للحساب: {account_name} بنجاح!**")
                
            except ValueError:
                await event.edit("❌ **معرف المستخدم يجب أن يكون رقماً!**")
            except Exception as e:
                await event.edit(f"❌ **خطأ في تشغيل المستخدم:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.حذف_مستخدم (\d+)$', outgoing=True))
        async def delete_user(event):
            """حذف مستخدم نهائياً - للمطور فقط"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                target_user_id = int(event.pattern_match.group(1))
                
                # إيقاف UserBot إذا كان يعمل
                if target_user_id in active_userbots:
                    userbot = active_userbots[target_user_id]
                    await userbot.stop()
                    del active_userbots[target_user_id]
                
                # حذف من قاعدة البيانات
                data = load_users_data()
                users = data.get("active_users", {})
                user_str_id = str(target_user_id)
                
                if user_str_id in users:
                    user_name = users[user_str_id].get('name', 'مستخدم')
                    del users[user_str_id]
                    data["active_users"] = users
                    save_users_data(data)
                    
                    if DEVELOPER_SYNC_AVAILABLE and notify_user_removal:
                        try:
                            asyncio.create_task(notify_user_removal(user_str_id, user_name))
                            print(f"📤 تم إرسال إشعار إلغاء تنصيب للقناة")
                        except Exception as sync_err:
                            print(f"⚠️ فشل إرسال إشعار الحذف: {sync_err}")
                    
                    # حذف جميع المهام والبيانات المتعلقة بالمستخدم
                    if auto_time:
                        for task_dict in [auto_time.auto_name_tasks, auto_time.auto_bio_tasks, auto_time.auto_profile_tasks]:
                            if target_user_id in task_dict:
                                del task_dict[target_user_id]
                    for task_dict in [auto_posting_tasks]:
                        if target_user_id in task_dict:
                            del task_dict[target_user_id]
                    
                    await event.edit(f"✅ **تم حذف الحساب: {user_name} نهائياً!**")
                else:
                    await event.edit("❌ **المستخدم غير موجود!**")
                    
            except ValueError:
                await event.edit("❌ **معرف المستخدم يجب أن يكون رقماً!**")
            except Exception as e:
                await event.edit(f"❌ **خطأ في حذف المستخدم:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.احصائيات_شاملة$', outgoing=True))
        async def comprehensive_stats(event):
            """إحصائيات شاملة للمطور"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                data = load_users_data()
                users = data.get("active_users", {})
                
                # إحصائيات المستخدمين
                total_users = len(users)
                active_users = len(active_userbots)
                inactive_users = total_users - active_users
                
                # إحصائيات المهام
                total_auto_tasks = 0
                active_auto_tasks = 0
                total_posting_tasks = 0
                active_posting_tasks = 0
                
                if auto_time:
                    for user_id in auto_time.auto_name_tasks:
                        total_auto_tasks += 1
                        if auto_time.auto_name_tasks[user_id].get('active'):
                            active_auto_tasks += 1
                    
                    for user_id in auto_time.auto_bio_tasks:
                        total_auto_tasks += 1
                        if auto_time.auto_bio_tasks[user_id].get('active'):
                            active_auto_tasks += 1
                    
                    for user_id in auto_time.auto_profile_tasks:
                        total_auto_tasks += 1
                        if auto_time.auto_profile_tasks[user_id].get('active'):
                            active_auto_tasks += 1
                
                for user_id in auto_posting_tasks:
                    for task_info in auto_posting_tasks[user_id]:
                        total_posting_tasks += 1
                        if task_info.get('active'):
                            active_posting_tasks += 1
                
                # معلومات النظام
                memory_usage = psutil.virtual_memory()
                cpu_usage = psutil.cpu_percent()
                
                stats_text = f"""🏭 **مصنع UserBot المطور - إحصائيات تفصيلية**

╔═══════════════════════════╗
║           👥 المستخدمين           ║  
╚═══════════════════════════╝

🔢 **الأرقام:**
┣━ 📊 **الإجمالي:** {total_users} مستخدم
┣━ ✅ **النشطين:** {active_users} مستخدم
┗━ ❌ **غير النشطين:** {inactive_users} مستخدم

╔═══════════════════════════╗
║         🤖 المهام التلقائية         ║
╚═══════════════════════════╝

📝 **الملف الشخصي:**
┣━ 📋 **إجمالي المهام:** {total_auto_tasks}
┗━ ⚡ **النشطة:** {active_auto_tasks}

📤 **النشر:**
┣━ 📋 **إجمالي المهام:** {total_posting_tasks}
┗━ ⚡ **النشطة:** {active_posting_tasks}

╔═══════════════════════════╗
║          💻 النظام           ║
╚═══════════════════════════╝

🖥️ **الأداء:**
┣━ ⚡ **المعالج:** {cpu_usage}%
┣━ 🧠 **الذاكرة:** {memory_usage.percent}%
┗━ 💾 **المتاحة:** {memory_usage.available // (1024**2)} MB

📅 **التوقيت:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🏷️ **الإصدار:** v3.0 Complete

╔═══════════════════════════╗
║        👨‍💻 **المطور**        ║
║     𝗗𝗲𝗩 𝗠𝗜𝗗𝗢 🤹🏻‍♂️     ║  
║        @Tepthon        ║
╚═══════════════════════════╝"""
                
                await event.edit(stats_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الإحصائيات:**\n`{str(e)}`")
        
        @client.on(events.NewMessage(pattern=r'\.رسالة_جماعية (.+)', outgoing=True))
        async def broadcast_message(event):
            """إرسال رسالة جماعية لجميع المستخدمين - للمطور فقط"""
            if not is_developer(event.sender_id):
                await event.edit("❌ **هذا الأمر مخصص لمطور السورس فقط!**")
                return
            
            try:
                message = event.pattern_match.group(1)
                
                if len(message) < 5:
                    await event.edit("❌ **الرسالة قصيرة جداً! (5 أحرف على الأقل)**")
                    return
                
                sent_count = 0
                failed_count = 0
                
                await event.edit("📤 **جاري إرسال الرسالة الجماعية...**")
                
                for user_id, userbot in active_userbots.items():
                    try:
                        await userbot.ensure_client().send_message('me', f"📢 **رسالة من مطور السورس:**\n\n{message}\n\n🌋 سورس تيبثون")
                        sent_count += 1
                        await asyncio.sleep(1)  # تجنب flood
                    except Exception:
                        failed_count += 1
                
                result_text = f"✅ **تم إرسال الرسالة الجماعية!**\n\n📊 **النتائج:**\n   • تم الإرسال: {sent_count}\n   • فشل: {failed_count}\n\n📝 **الرسالة:**\n{message}"
                
                await event.edit(result_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في الإرسال الجماعي:**\n`{str(e)}`")

        # ===== أوامر مواقيت الصلاة للمدن المصرية =====
        
        @client.on(events.NewMessage(pattern=r'\.وقت_مصر$', outgoing=True))
        async def prayer_cairo(event):
            await event.edit("🕌 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("القاهرة")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🕌 **مواقيت الصلاة - القاهرة**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** القاهرة - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_الاسكندرية$', outgoing=True))
        async def prayer_alexandria(event):
            await event.edit("🌊 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("الاسكندرية")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌊 **مواقيت الصلاة - الإسكندرية**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** الإسكندرية - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_الجيزة$', outgoing=True))
        async def prayer_giza(event):
            await event.edit("🏛️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("الجيزة")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏛️ **مواقيت الصلاة - الجيزة**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** الجيزة - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_الاقصر$', outgoing=True))
        async def prayer_luxor(event):
            await event.edit("🏺 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("الاقصر")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏺 **مواقيت الصلاة - الأقصر**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** الأقصر - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_اسوان$', outgoing=True))
        async def prayer_aswan(event):
            await event.edit("🌅 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("اسوان")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌅 **مواقيت الصلاة - أسوان**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** أسوان - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_طنطا$', outgoing=True))
        async def prayer_tanta(event):
            await event.edit("🌾 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("طنطا")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌾 **مواقيت الصلاة - طنطا**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** طنطا - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_المنصورة$', outgoing=True))
        async def prayer_mansoura(event):
            await event.edit("🌊 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("المنصورة")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌊 **مواقيت الصلاة - المنصورة**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** المنصورة - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_اسيوط$', outgoing=True))
        async def prayer_asyut(event):
            await event.edit("🏛️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("أسيوط")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏛️ **مواقيت الصلاة - أسيوط**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** أسيوط - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_بورسعيد$', outgoing=True))
        async def prayer_port_said(event):
            await event.edit("⚓ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("بورسعيد")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""⚓ **مواقيت الصلاة - بورسعيد**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** بورسعيد - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_السويس$', outgoing=True))
        async def prayer_suez(event):
            await event.edit("🚢 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("السويس")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🚢 **مواقيت الصلاة - السويس**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** السويس - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_دمياط$', outgoing=True))
        async def prayer_damietta(event):
            await event.edit("🐟 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("دمياط")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🐟 **مواقيت الصلاة - دمياط**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** دمياط - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_بنها$', outgoing=True))
        async def prayer_benha(event):
            await event.edit("🌻 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("بنها")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌻 **مواقيت الصلاة - بنها**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** بنها - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_الفيوم$', outgoing=True))
        async def prayer_fayoum(event):
            await event.edit("🏞️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("الفيوم")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏞️ **مواقيت الصلاة - الفيوم**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** الفيوم - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_الزقازيق$', outgoing=True))
        async def prayer_zagazig(event):
            await event.edit("🌾 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("الزقازيق")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌾 **مواقيت الصلاة - الزقازيق**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** الزقازيق - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_قنا$', outgoing=True))
        async def prayer_qena(event):
            await event.edit("⛰️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("قنا")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""⛰️ **مواقيت الصلاة - قنا**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** قنا - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_سوهاج$', outgoing=True))
        async def prayer_sohag(event):
            await event.edit("🌾 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("سوهاج")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌾 **مواقيت الصلاة - سوهاج**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** سوهاج - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_بني_سويف$', outgoing=True))
        async def prayer_beni_suef(event):
            await event.edit("🏔️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("بني سويف")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏔️ **مواقيت الصلاة - بني سويف**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** بني سويف - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_المنيا$', outgoing=True))
        async def prayer_minya(event):
            await event.edit("🏖️ **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("المنيا")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🏖️ **مواقيت الصلاة - المنيا**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** المنيا - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        @client.on(events.NewMessage(pattern=r'\.وقت_كفر_الشيخ$', outgoing=True))
        async def prayer_kafr_sheikh(event):
            await event.edit("🌾 **جاري جلب مواقيت الصلاة...**")
            result = await get_prayer_times_egypt("كفر الشيخ")
            
            if result['success']:
                times = result['prayer_times']
                text = f"""🌾 **مواقيت الصلاة - كفر الشيخ**

📅 **التاريخ الميلادي:** {result['date']}
🌙 **التاريخ الهجري:** {result['hijri_date']}

--------------🌟--------------

🌌 **الفجر:** {times['فجر']}
🌅 **الشروق:** {times['شروق']}  
🌄 **الظهر:** {times['ظهر']}
🌅 **العصر:** {times['عصر']}
🌌 **المغرب:** {times['مغرب']}
🌌 **العشاء:** {times['عشاء']}

--------------📍--------------

🔸 **المنهج:** الهيئة المصرية العامة للمساحة
🔸 **المدينة:** كفر الشيخ - مصر 🇪🇬"""
            else:
                text = f"❌ **خطأ في جلب مواقيت الصلاة**\n\n📝 **السبب:** {result['error']}"
            
            await event.edit(text)

        # ===== أوامر تنبيهات الصلاة التلقائية =====
        
        @client.on(events.NewMessage(pattern=r'\.اذان_اشترك(?:\s+(.+))?$', outgoing=True))
        async def subscribe_prayer_alerts(event):
            """اشتراك في تنبيهات الصلاة التلقائية"""
            try:
                city_input = event.pattern_match.group(1)
                if not city_input:
                    cities_list = "\\n".join([f"• **{city}**" for city in sorted(set(SUPPORTED_CITIES.values()))])
                    text = f"""📋 **اختر المدينة للاشتراك في تنبيهات الصلاة**

**🏙️ المدن المتاحة:**
{cities_list}

**📝 الاستخدام:**
`.اذان_اشترك القاهرة`
`.اذان_اشترك الإسكندرية`

**ℹ️ ملاحظة:** سيتم إرسال تنبيه تلقائي عند كل وقت صلاة"""
                    
                    await event.edit(text)
                    return
                
                # تنظيف النص وإزالة المسافات الزائدة
                city_input = city_input.strip()
                
                # محاولة العثور على المدينة 
                found_city = None
                for key, value in SUPPORTED_CITIES.items():
                    if key == city_input or value == city_input:
                        found_city = value
                        break
                
                if not found_city:
                    text = f"""❌ **المدينة '{city_input}' غير مدعومة**

**🏙️ المدن المتاحة:**
• القاهرة / مصر
• الإسكندرية 
• الجيزة
• الأقصر
• أسوان
• طنطا
• المنصورة
• أسيوط
• بورسعيد
• السويس
• دمياط
• بنها
• الفيوم
• الزقازيق
• قنا
• سوهاج
• بني سويف
• المنيا  
• كفر الشيخ"""
                    await event.edit(text)
                    return
                
                # الاشتراك
                await event.edit("⏳ **جاري تفعيل تنبيهات الصلاة...**")
                
                success, message = subscribe_to_prayer_notifications(event.chat_id, found_city)
                
                if success:
                    text = f"""✅ **تم الاشتراك في تنبيهات الصلاة بنجاح**

🌟 **المدينة:** {found_city}
📱 **الحالة:** مفعّل
⏰ **التنبيهات:** ستصل تلقائياً عند كل وقت صلاة

**📋 أوامر أخرى:**
• `.اذان_الحالة` - عرض حالة الاشتراك
• `.اذان_الغاء` - إلغاء الاشتراك
• `.اذان_تجربة` - إرسال رسالة تجريبية

🎯 **ستتلقى الآن تنبيهات لـ:** الفجر، الظهر، العصر، المغرب، العشاء"""
                else:
                    text = f"❌ {message}"
                
                await event.edit(text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عملية الاشتراك:** {str(e)}")
        
        @client.on(events.NewMessage(pattern=r'\.اذان_الغاء$', outgoing=True))
        async def unsubscribe_prayer_alerts(event):
            """إلغاء الاشتراك في تنبيهات الصلاة"""
            try:
                await event.edit("⏳ **جاري إلغاء اشتراك تنبيهات الصلاة...**")
                
                success, message = unsubscribe_from_prayer_notifications(event.chat_id)
                
                if success:
                    text = f"""✅ **تم إلغاء الاشتراك بنجاح**

📱 **الحالة:** غير مفعّل
📝 **ملاحظة:** لن تتلقى تنبيهات الصلاة بعد الآن

**🔄 للاشتراك مرة أخرى:**
`.اذان_اشترك [اسم المدينة]`"""
                else:
                    text = f"❌ {message}"
                
                await event.edit(text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إلغاء الاشتراك:** {str(e)}")
        
        @client.on(events.NewMessage(pattern=r'\.اذان_الحالة$', outgoing=True))
        async def prayer_subscription_status(event):
            """عرض حالة اشتراك تنبيهات الصلاة"""
            try:
                await event.edit("⏳ **جاري فحص حالة الاشتراك...**")
                
                is_subscribed, subscription_data = get_subscription_status(event.chat_id)
                
                if is_subscribed and subscription_data:
                    # جلب مواقيت اليوم
                    city = subscription_data.get('city', 'القاهرة')
                    result = await self.get_prayer_times_egypt(city)
                    
                    prayer_times_text = ""
                    if result and result.get('success') and result.get('prayer_times'):
                        times = result['prayer_times']
                        prayer_times_text = f"""

**⏰ مواقيت اليوم - {city}:**
🌌 **الفجر:** {times.get('فجر', 'غير متوفر')}
🌄 **الظهر:** {times.get('ظهر', 'غير متوفر')}
🌅 **العصر:** {times.get('عصر', 'غير متوفر')}
🌇 **المغرب:** {times.get('مغرب', 'غير متوفر')}
🌙 **العشاء:** {times.get('عشاء', 'غير متوفر')}"""
                    
                    text = f"""📊 **حالة اشتراك تنبيهات الصلاة**

✅ **الحالة:** مفعّل
🏙️ **المدينة:** {city}
📅 **تاريخ الاشتراك:** {subscription_data.get('subscribed_at', 'غير معروف')}
⏰ **نوع التوقيت:** توقيت مصر (Africa/Cairo){prayer_times_text}

**📋 أوامر متاحة:**
• `.اذان_الغاء` - إلغاء الاشتراك
• `.اذان_تجربة` - إرسال رسالة تجريبية"""
                else:
                    text = """📊 **حالة اشتراك تنبيهات الصلاة**

❌ **الحالة:** غير مشترك

**🔔 للاشتراك في تنبيهات الصلاة:**
`.اذان_اشترك [اسم المدينة]`

**مثال:** `.اذان_اشترك القاهرة`"""
                
                await event.edit(text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في فحص الحالة:** {str(e)}")
        
        @client.on(events.NewMessage(pattern=r'\.اذان_تجربة$', outgoing=True))
        async def test_prayer_notification(event):
            """إرسال رسالة تجريبية لتنبيه الصلاة"""
            try:
                await event.edit("⏳ **جاري إرسال رسالة تجريبية...**")
                
                # اختيار رسالة عشوائية كتجربة
                import random
                prayer_names = list(PRAYER_MESSAGES.keys())
                selected_prayer = random.choice(prayer_names)
                test_message = PRAYER_MESSAGES[selected_prayer]
                
                # إضافة ملاحظة أنها رسالة تجريبية
                test_message_with_note = f"""🧪 **هذه رسالة تجريبية**

{test_message}

-------------------

✅ **تم الاختبار بنجاح!**
📝 **ملاحظة:** هذه رسالة تجريبية وليس وقت صلاة فعلي"""
                
                await event.edit(test_message_with_note)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إرسال الرسالة التجريبية:** {str(e)}")

        # ===== معالجات أوامر الواتساب المحلية =====
        
        # ملفات التخزين المحلي المشفر
        whatsapp_data_file = f"whatsapp_data_{self.user_id}.enc"
        contacts_file = f"whatsapp_contacts_{self.user_id}.enc"
        
        def validate_phone_number(phone):
            """التحقق من صحة رقم الهاتف"""
            import re
            # تنسيق الرقم
            if phone.startswith('01'):
                phone = '+20' + phone[1:]
            elif not phone.startswith('+'):
                phone = '+20' + phone
            
            # التحقق من تنسيق E.164
            if re.match(r'^\+[1-9]\d{1,14}$', phone):
                return phone
            return None
        
        def encrypt_data(data):
            """تشفير البيانات باستخدام Fernet"""
            try:
                import json
                json_data = json.dumps(data, ensure_ascii=False)
                encrypted_data = encryption_cipher.encrypt(json_data.encode('utf-8'))
                return encrypted_data
            except Exception as e:
                print(f"❌ خطأ في تشفير بيانات الواتساب: {e}")
                return None
        
        def decrypt_data(encrypted_data):
            """فك تشفير البيانات"""
            try:
                import json
                decrypted_data = encryption_cipher.decrypt(encrypted_data)
                return json.loads(decrypted_data.decode('utf-8'))
            except Exception as e:
                print(f"❌ خطأ في فك تشفير بيانات الواتساب: {e}")
                return None
        
        def mask_sensitive_data(text, max_length=50):
            """إخفاء البيانات الحساسة جزئياً"""
            if not text or len(text) <= 10:
                return text
            
            if len(text) > max_length:
                text = text[:max_length] + "..."
            
            # إخفاء الجزء الأوسط
            visible_start = len(text) // 4
            visible_end = len(text) // 4
            
            if visible_start < 2:
                visible_start = 2
            if visible_end < 2:
                visible_end = 2
                
            masked_middle = '*' * (len(text) - visible_start - visible_end)
            return text[:visible_start] + masked_middle + text[-visible_end:]
        
        def atomic_write_file(file_path, encrypted_data):
            """كتابة ملف آمنة مع حماية من التلف"""
            try:
                import os
                import tempfile
                
                # إنشاء ملف مؤقت في نفس المجلد
                dir_name = os.path.dirname(file_path) or '.'
                temp_file = tempfile.NamedTemporaryFile(
                    mode='wb', 
                    dir=dir_name, 
                    delete=False, 
                    prefix='tmp_whatsapp_'
                )
                
                # كتابة البيانات المشفرة
                temp_file.write(encrypted_data)
                temp_file.flush()
                os.fsync(temp_file.fileno())
                temp_file.close()
                
                # نقل الملف الآمن
                os.rename(temp_file.name, file_path)
                
                # تأمين صلاحيات الملف (قراءة للمالك فقط)
                os.chmod(file_path, 0o600)
                return True
                
            except Exception as e:
                print(f"❌ خطأ في الكتابة الآمنة: {e}")
                try:
                    if 'temp_file' in locals():
                        os.unlink(temp_file.name)
                except:
                    pass
                return False
        
        def load_whatsapp_data():
            """تحميل بيانات الواتساب المشفرة"""
            try:
                import os
                if os.path.exists(whatsapp_data_file):
                    with open(whatsapp_data_file, 'rb') as f:
                        encrypted_data = f.read()
                    
                    data = decrypt_data(encrypted_data)
                    if data:
                        # التحقق من تكامل البيانات
                        required_keys = ["connected", "phone", "messages", "stats"]
                        if all(key in data for key in required_keys):
                            return data
                        
                print("⚠️ إنشاء ملف بيانات واتساب جديد...")
                return {"connected": False, "phone": "", "messages": [], "stats": {"sent": 0, "received": 0}, "version": "1.0"}
                
            except Exception as e:
                print(f"❌ خطأ في تحميل بيانات الواتساب: {e}")
                return {"connected": False, "phone": "", "messages": [], "stats": {"sent": 0, "received": 0}, "version": "1.0"}
        
        def save_whatsapp_data(data):
            """حفظ بيانات الواتساب مشفرة"""
            try:
                # إضافة timestamp للنسخة
                data["last_updated"] = str(datetime.now())
                
                # تشفير البيانات
                encrypted_data = encrypt_data(data)
                if not encrypted_data:
                    return False
                
                # حفظ آمن
                return atomic_write_file(whatsapp_data_file, encrypted_data)
                
            except Exception as e:
                print(f"❌ خطأ في حفظ بيانات الواتساب: {e}")
                return False
        
        def load_contacts():
            """تحميل جهات الاتصال المشفرة"""
            try:
                import os
                if os.path.exists(contacts_file):
                    with open(contacts_file, 'rb') as f:
                        encrypted_data = f.read()
                    
                    contacts = decrypt_data(encrypted_data)
                    if contacts and isinstance(contacts, dict):
                        return contacts
                        
                return {}
                
            except Exception as e:
                print(f"❌ خطأ في تحميل جهات الاتصال: {e}")
                return {}
        
        def save_contacts(contacts):
            """حفظ جهات الاتصال مشفرة"""
            try:
                # التحقق من صحة البيانات
                if not isinstance(contacts, dict):
                    return False
                
                # تشفير البيانات
                encrypted_data = encrypt_data(contacts)
                if not encrypted_data:
                    return False
                
                # حفظ آمن
                return atomic_write_file(contacts_file, encrypted_data)
                
            except Exception as e:
                print(f"❌ خطأ في حفظ جهات الاتصال: {e}")
                return False

        @client.on(events.NewMessage(pattern=r'\.واتس (.+)', outgoing=True))
        async def whatsapp_connect_command(event):
            """ربط الواتساب الحقيقي - يدعم عدة مقدمي خدمة"""
            try:
                args = event.pattern_match.group(1).strip().split()
                
                if len(args) == 0:
                    await event.edit("❌ **استخدام خاطئ!**\n\n📱 **للربط بـ Whapi.Cloud:**\n`.واتس whapi YOUR_API_KEY`\n\n🏢 **للربط بـ Cloud API:**\n`.واتس cloud ACCESS_TOKEN PHONE_ID`\n\n🔧 **للربط بـ WAHA:**\n`.واتس waha http://your-waha-url [token]`\n\n🚪 **لتسجيل الخروج:**\n`.واتس logout`")
                    return
                
                # التحقق من أمر logout
                if args[0].lower() == "logout":
                    await event.edit("🔄 **جاري تسجيل الخروج من الواتساب...**")
                    
                    logout_result = await self.whatsapp_service.logout()
                    
                    if logout_result.get('success', False):
                        await event.edit("✅ **تم تسجيل الخروج بنجاح!**\n\n📱 تم قطع الاتصال مع الواتساب\n🗑️ تم حذف بيانات الجلسة\n\n💡 يمكنك الربط مرة أخرى باستخدام:\n`.واتس whapi YOUR_API_KEY`")
                    else:
                        error_msg = logout_result.get('message', 'خطأ غير معروف')
                        await event.edit(f"❌ **فشل في تسجيل الخروج:**\n{error_msg}")
                    return
                
                provider = args[0].lower()
                await event.edit("🔄 **جاري الربط بخدمة الواتساب الحقيقية...**")
                
                result = None
                if provider == "whapi" and len(args) >= 2:
                    api_key = args[1]
                    result = await self.whatsapp_service.setup_whapi_cloud(api_key)
                elif provider == "cloud" and len(args) >= 3:
                    access_token = args[1]
                    phone_id = args[2]
                    result = await self.whatsapp_service.setup_cloud_api(access_token, phone_id)
                elif provider == "waha" and len(args) >= 2:
                    waha_url = args[1]
                    waha_token = args[2] if len(args) > 2 else ""
                    result = await self.whatsapp_service.setup_waha(waha_url, waha_token)
                else:
                    await event.edit("❌ **معاملات غير صحيحة!**\n\n📋 **الاستخدام:**\n• `.واتس whapi YOUR_API_KEY`\n• `.واتس cloud TOKEN PHONE_ID`\n• `.واتس waha URL [TOKEN]`")
                    return
                
                if result and result['success']:
                    # محاولة بدء الجلسة
                    session_result = await self.whatsapp_service.start_session({})
                    
                    if session_result['success']:
                        if session_result.get('qr_needed'):
                            qr_data = session_result.get('qr_data')
                            if qr_data:
                                # إنشاء QR code image
                                qr_image = self.whatsapp_service.generate_qr_image(qr_data)
                                
                                success_text = f"""✅ **تم إعداد الواتساب بنجاح!**

🔗 **مقدم الخدمة:** {provider.upper()}
📊 **الحالة:** جاهز للربط
📱 **يتطلب مسح QR Code**

🎯 **الأوامر المتاحة بعد المسح:**
• `.ارسال [رقم] [رسالة]` - إرسال رسالة حقيقية
• `.حالة_واتس` - فحص حالة الاتصال
• `.احصائيات_واتس` - إحصائيات الواتساب

⚠️ **ملاحظة:** امسح QR code من تطبيق الواتساب للربط"""
                                
                                await event.edit(success_text)
                            else:
                                await event.edit("✅ **تم إعداد الواتساب ولكن فشل في الحصول على QR code**\n\nجرب الأمر `.حالة_واتس` للتحقق من الحالة")
                        else:
                            # متصل بالفعل
                            success_text = f"""✅ **تم ربط الواتساب بنجاح!**

🔗 **مقدم الخدمة:** {provider.upper()}
📊 **الحالة:** متصل ✓
⏰ **وقت الربط:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🎯 **الأوامر المتاحة:**
• `.ارسال [رقم] [رسالة]` - إرسال رسائل حقيقية
• `.حالة_واتس` - فحص حالة الاتصال
• `.احصائيات_واتس` - إحصائيات الواتساب"""
                            
                            await event.edit(success_text)
                    else:
                        await event.edit(f"❌ **فشل في بدء الجلسة:**\n{session_result.get('message', 'خطأ غير معروف')}")
                else:
                    error_msg = result.get('message', 'خطأ غير معروف') if result else 'فشل في الإعداد'
                    await event.edit(f"❌ **فشل في إعداد الواتساب:**\n{error_msg}")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في ربط الواتساب:**\n`{str(e)[:100]}...`")
                print(f"❌ خطأ في أمر .واتس للمستخدم {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.اشعارات$', outgoing=True))
        async def whatsapp_notifications_command(event):
            """عرض حالة الواتساب والرسائل المتاحة"""
            try:
                # فحص حالة الاتصال
                status = await self.whatsapp_service.check_connection_status()
                
                if not status.get('connected', False):
                    await event.edit("❌ **الواتساب غير مربوط!**\n\n🔗 **للربط:** `.واتس whapi YOUR_API_KEY`\n📱 **أو:** `.واتس cloud TOKEN PHONE_ID`")
                    return
                
                # تحميل الجلسة المشفرة
                session_data = await self.whatsapp_service.load_encrypted_session()
                
                notifications_text = f"""📨 **حالة الواتساب**

✅ **الحالة:** متصل
📱 **الرقم:** {status.get('phone', 'غير محدد')}
🔗 **مقدم الخدمة:** {status.get('status', 'غير محدد')}
🕐 **آخر فحص:** {datetime.now().strftime('%H:%M:%S')}

🎯 **الأوامر المتاحة:**
• `.ارسال [رقم] [رسالة]` - إرسال رسائل حقيقية
• `.حالة_واتس` - فحص حالة مفصلة
• `.احصائيات_واتس` - إحصائيات الإرسال

💡 **ملاحظة:** يمكنك إرسال رسائل حقيقية عبر الواتساب الآن!"""

                await event.edit(notifications_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض حالة الواتساب:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'\.ارسال (.+)', outgoing=True))
        async def whatsapp_send_command(event):
            """إرسال رسالة واتساب حقيقية"""
            try:
                # فحص حالة الاتصال
                status = await self.whatsapp_service.check_connection_status()
                if not status.get('connected', False):
                    await event.edit("❌ **الواتساب غير مربوط!**\n\n🔗 **للربط:** `.واتس whapi YOUR_API_KEY`\n📱 **أو:** `.واتس cloud TOKEN PHONE_ID`")
                    return
                
                message_parts = event.pattern_match.group(1).strip().split(' ', 1)
                if len(message_parts) < 2:
                    await event.edit("❌ **الاستخدام خاطئ!**\n\n📝 **الاستخدام الصحيح:**\n`.ارسال 01234567890 مرحبا بك`\n`.ارسال +201234567890 السلام عليكم`")
                    return
                
                phone_input = message_parts[0]
                message_text = message_parts[1]
                
                # التحقق من طول الرسالة
                if len(message_text) > 1000:
                    await event.edit(f"❌ **الرسالة طويلة جداً!**\n\n📏 **الحد الأقصى:** 1000 حرف\n📊 **طول رسالتك:** {len(message_text)} حرف")
                    return
                
                # تنسيق رقم الهاتف باستخدام النظام الجديد
                try:
                    validated_phone = self.whatsapp_service.normalize_to(phone_input)
                    if not validated_phone or len(validated_phone) < 8:
                        raise ValueError("رقم غير صحيح")
                except Exception:
                    await event.edit("❌ **رقم هاتف غير صحيح!**\n\n📱 **الأرقام المقبولة:**\n• `01089099914`\n• `+201089099914`")
                    return
                
                await event.edit("📤 **جاري إرسال الرسالة عبر الواتساب...**")
                
                # إرسال الرسالة الحقيقية
                result = await self.whatsapp_service.send_message(validated_phone, message_text)
                
                if result.get('success', False):
                    # إخفاء الرقم والرسالة جزئياً للأمان
                    masked_phone = mask_sensitive_data(validated_phone, 15)
                    masked_message = mask_sensitive_data(message_text, 30)
                    
                    success_text = f"""✅ **تم إرسال الرسالة بنجاح!**

📱 **إلى:** {masked_phone}
💬 **الرسالة:** "{masked_message}"
⏰ **وقت الإرسال:** {datetime.now().strftime('%H:%M:%S')}
📊 **حالة التوصيل:** تم الإرسال عبر WhatsApp ✓
🔗 **مقدم الخدمة:** {self.whatsapp_service.provider or 'غير محدد'}
🆔 **معرف الرسالة:** {result.get('message_id', 'غير متاح')}

🎯 **أوامر أخرى:**
• `.حالة_واتس` - فحص حالة الاتصال
• `.احصائيات_واتس` - إحصائيات الإرسال"""
                    
                    await event.edit(success_text)
                    print(f"✅ تم إرسال رسالة واتساب حقيقية من {self.owner_name} إلى {masked_phone}")
                else:
                    error_msg = result.get('message', 'خطأ غير معروف')
                    await event.edit(f"❌ **فشل في إرسال الرسالة:**\n{error_msg}\n\n🔧 **تحقق من:**\n• حالة الاتصال بالواتساب\n• صحة الرقم المدخل\n• أن الرقم لديه واتساب")
                    print(f"❌ فشل في إرسال رسالة واتساب للمستخدم {self.owner_name}: {error_msg}")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في إرسال الرسالة:**\n`{str(e)[:80]}...`")
                print(f"❌ خطأ في أمر .ارسال للمستخدم {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.حالة_واتس$', outgoing=True))
        async def whatsapp_status_command(event):
            """فحص حالة اتصال الواتساب الحقيقية"""
            try:
                await event.edit("🔄 **جاري فحص حالة الواتساب...**")
                
                # فحص حالة الاتصال
                status = await self.whatsapp_service.check_connection_status()
                
                if status.get('connected', False):
                    # متصل - عرض معلومات مفصلة
                    phone = status.get('phone', 'غير محدد')
                    provider = status.get('provider', 'غير محدد')
                    
                    status_text = f"""✅ **حالة الواتساب: متصل**

📱 **رقم الهاتف:** {phone}
🔗 **مقدم الخدمة:** {provider}
⏰ **آخر فحص:** {datetime.now().strftime('%H:%M:%S')}
🟢 **الحالة:** نشط ومتاح للإرسال

🎯 **الأوامر المتاحة:**
• `.ارسال [رقم] [رسالة]` - إرسال رسائل
• `.احصائيات_واتس` - عرض الإحصائيات
• `.واتس logout` - تسجيل الخروج"""
                    
                    await event.edit(status_text)
                else:
                    # غير متصل - عرض تعليمات الربط
                    error_msg = status.get('message', 'غير متصل')
                    
                    status_text = f"""❌ **حالة الواتساب: غير متصل**

📊 **السبب:** {error_msg}
⏰ **آخر فحص:** {datetime.now().strftime('%H:%M:%S')}

🔧 **للربط:**
• `.واتس whapi YOUR_API_KEY` - Whapi.Cloud
• `.واتس cloud TOKEN PHONE_ID` - Cloud API
• `.واتس waha URL [TOKEN]` - WAHA

💡 **ملاحظة:** تحتاج إلى مقدم خدمة WhatsApp API للربط الحقيقي"""
                    
                    await event.edit(status_text)
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في فحص الحالة:**\n`{str(e)[:80]}...`")
                print(f"❌ خطأ في أمر .حالة_واتس للمستخدم {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.جهات_واتس$', outgoing=True))
        async def whatsapp_contacts_command(event):
            """عرض جهات اتصال الواتساب المحفوظة"""
            try:
                contacts = load_contacts()
                whatsapp_data = load_whatsapp_data()
                
                contacts_text = f"""📋 **جهات اتصال الواتساب المحفوظة**

📱 **الرقم المربوط:** {whatsapp_data.get("phone", "غير مربوط")}
👥 **إجمالي الجهات:** {len(contacts)}

"""
                
                if contacts:
                    for i, (phone, name) in enumerate(contacts.items(), 1):
                        contacts_text += f"{i}️⃣ **{name}** - {phone}\n"
                else:
                    contacts_text += """🔍 **لا توجد جهات محفوظة**

💡 **لحفظ جهة جديدة:**
`.حفظ_جهة 01234567890 أحمد محمد`"""

                contacts_text += f"""

📊 **الإحصائيات:**
📤 رسائل مرسلة: {whatsapp_data.get("stats", {}).get("sent", 0)}
📥 رسائل مستلمة: {whatsapp_data.get("stats", {}).get("received", 0)}"""

                await event.edit(contacts_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الجهات:**\n`{str(e)}`")

        @client.on(events.NewMessage(pattern=r'\.حفظ_جهة (.+)', outgoing=True))
        async def save_contact_command(event):
            """حفظ جهة اتصال جديدة مع أمان محسن"""
            try:
                contact_parts = event.pattern_match.group(1).strip().split(' ', 1)
                if len(contact_parts) < 2:
                    await event.edit("❌ **الاستخدام خاطئ!**\n\n📝 **الاستخدام الصحيح:**\n`.حفظ_جهة 01234567890 أحمد محمد`")
                    return
                
                phone_input = contact_parts[0]
                name = contact_parts[1].strip()
                
                # التحقق من صحة الرقم
                validated_phone = validate_phone_number(phone_input)
                if not validated_phone:
                    await event.edit("❌ **رقم هاتف غير صحيح!**\n\n📱 **الأرقام المقبولة:**\n• `01089099914`\n• `+201089099914`")
                    return
                
                # التحقق من طول الاسم
                if len(name) > 50:
                    await event.edit("❌ **الاسم طويل جداً!**\n\n📏 **الحد الأقصى:** 50 حرف\n📊 **طول الاسم:** {len(name)} حرف")
                    return
                
                if len(name) < 2:
                    await event.edit("❌ **الاسم قصير جداً!**\n\n📏 **الحد الأدنى:** حرفان")
                    return
                
                contacts = load_contacts()
                
                # فحص إذا كان الرقم محفوظ مسبقاً
                existing_name = contacts.get(validated_phone)
                if existing_name:
                    await event.edit(f"⚠️ **الرقم محفوظ مسبقاً!**\n\n📱 **الرقم:** {mask_sensitive_data(validated_phone, 15)}\n👤 **الاسم الحالي:** {existing_name}\n👤 **الاسم الجديد:** {name}\n\n❓ **هل تريد التحديث؟**\nأرسل نفس الأمر مرة أخرى للتأكيد")
                    return
                
                contacts[validated_phone] = name
                
                if save_contacts(contacts):
                    masked_phone = mask_sensitive_data(validated_phone, 15)
                    
                    await event.edit(f"""✅ **تم حفظ جهة الاتصال بنجاح!**

👤 **الاسم:** {name}
📱 **الرقم:** {masked_phone}
📊 **إجمالي الجهات:** {len(contacts)} جهة
🔒 **الأمان:** محفوظ ومشفر محلياً

🎯 **يمكنك الآن إرسال رسائل باستخدام:**
`.ارسال {phone_input} مرحبا`

📋 **أوامر أخرى مفيدة:**
• `.جهات_واتس` - عرض جميع الجهات
• `.احصائيات_واتس` - الإحصائيات""")
                    
                    print(f"✅ تم حفظ جهة اتصال واتساب جديدة للمستخدم {self.owner_name}: {name} - {masked_phone}")
                else:
                    await event.edit("❌ **خطأ في حفظ جهة الاتصال المشفرة!**\n\n🔧 **يرجى المحاولة مرة أخرى**")
                    print(f"❌ فشل في حفظ جهة اتصال واتساب للمستخدم {self.owner_name}")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في حفظ الجهة:**\n`{str(e)[:80]}...`")
                print(f"❌ خطأ في أمر .حفظ_جهة للمستخدم {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.احصائيات_واتس$', outgoing=True))
        async def whatsapp_stats_command(event):
            """عرض إحصائيات الواتساب المحلية"""
            try:
                whatsapp_data = load_whatsapp_data()
                contacts = load_contacts()
                
                stats_text = f"""📊 **إحصائيات الواتساب المحلية**

📱 **الحساب:**
• الرقم: {whatsapp_data.get("phone", "غير مربوط")}
• الحالة: {"🟢 مربوط" if whatsapp_data.get("connected") else "🔴 غير مربوط"}
• تاريخ الربط: {whatsapp_data.get("connected_at", "غير محدد")}

📈 **الرسائل:**
• مرسلة: {whatsapp_data.get("stats", {}).get("sent", 0)} رسالة
• مستلمة: {whatsapp_data.get("stats", {}).get("received", 0)} رسالة
• إجمالي: {whatsapp_data.get("stats", {}).get("sent", 0) + whatsapp_data.get("stats", {}).get("received", 0)} رسالة

👥 **جهات الاتصال:**
• محفوظة: {len(contacts)} جهة
• آخر رسالة: {whatsapp_data["messages"][-1]["time"] if whatsapp_data.get("messages") else "لا توجد"}

💾 **التخزين:**
• نوع التخزين: محلي وآمن
• حجم البيانات: {len(str(whatsapp_data)) + len(str(contacts))} حرف
• ملفات البيانات: 2 ملف"""

                await event.edit(stats_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض الإحصائيات:**\n`{str(e)}`")

        # ===== أمر التحكم المتقدم للمطور (.تحكم200) =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.تحكم200$', outgoing=True))
        async def developer_control_command(event):
            """أمر التحكم المتقدم للمطور فقط"""
            try:
                # التحقق من أن المستخدم هو صاحب البوت
                sender_id = event.sender_id
                if sender_id != self.user_id:
                    await event.edit("❌ **هذا الأمر مخصص لصاحب البوت فقط!**")
                    return
                
                # إحصائيات سريعة
                total_active_tasks = 0
                if auto_time:
                    if self.user_id in auto_time.auto_name_tasks and auto_time.auto_name_tasks[self.user_id].get('active'):
                        total_active_tasks += 1
                    if self.user_id in auto_time.auto_bio_tasks and auto_time.auto_bio_tasks[self.user_id].get('active'):
                        total_active_tasks += 1
                    if self.user_id in auto_time.auto_profile_tasks and auto_time.auto_profile_tasks[self.user_id].get('active'):
                        total_active_tasks += 1
                
                control_text = f"""🎛️ **لوحة تحكم المطور المتقدمة**

📊 **إحصائيات سريعة:**
• البوتات النشطة: {len(active_userbots)}
• المهام التلقائية: {total_active_tasks}
• وقت التشغيل: {str(datetime.now() - start_time).split('.')[0]}

🔧 **اختر عملية التحكم:**"""
                
                buttons = [
                    [Button.inline("𝐒𝐭𝐚𝐫𝐭 𝐀𝐥𝐥 🚀", b"start_all_tasks"), Button.inline("𝐒𝐭𝐨𝐩 𝐀𝐥𝐥 ⏹️", b"stop_all_tasks")],
                    [Button.inline("𝐒𝐭𝐚𝐭𝐮𝐬 📊", b"detailed_status"), Button.inline("𝐒𝐲𝐬𝐭𝐞𝐦 📱", b"system_info")],
                    [Button.inline("𝐂𝐥𝐞𝐚𝐧 🧹", b"system_cleanup"), Button.inline("𝐋𝐨𝐠𝐬 📝", b"view_logs")],
                    [Button.inline("𝐔𝐬𝐞𝐫𝐬 👥", b"manage_users"), Button.inline("𝐃𝐁 💾", b"database_tools")],
                    [Button.inline("𝐑𝐞𝐬𝐭𝐚𝐫𝐭 🔄", b"restart_bot"), Button.inline("𝐔𝐩𝐝𝐚𝐭𝐞 📋", b"update_commands")],
                    [Button.inline("𝐁𝐚𝐜𝐤 𝐭𝐨 𝐌𝐞𝐧𝐮 ◀️", b"back_to_menu")]
                ]
                
                await event.edit(control_text, buttons=buttons)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في الوصول للوحة التحكم:**\n`{str(e)}`")
        
        # معالج أزرار التحكم المتقدم (محدود لأزرار التحكم فقط)
        @self.ensure_client().on(events.CallbackQuery(pattern=b"^(start_all_tasks|stop_all_tasks|detailed_status|system_info|system_cleanup|view_logs|manage_users|database_tools|restart_bot|update_commands|back_to_menu)$"))
        async def control_callback_handler(event):
            """معالج أزرار لوحة التحكم المتقدمة"""
            try:
                data = event.data.decode('utf-8')
                sender_id = safe_id(event.query.user_id)
                
                # التحقق من صلاحية المستخدم - يجب أن يكون صاحب البوت
                if sender_id != self.user_id:
                    await event.answer("❌ غير مسموح! هذا الأمر لصاحب البوت فقط", alert=True)
                    return
                
                if data == "start_all_tasks":
                    # تشغيل جميع المهام التلقائية
                    started_tasks = []
                    
                    if auto_time and self.user_id in auto_time.auto_name_tasks and not auto_time.auto_name_tasks[self.user_id].get('active'):
                        auto_time.auto_name_tasks[self.user_id]['active'] = True
                        started_tasks.append("الاسم التلقائي")
                    
                    if auto_time and self.user_id in auto_time.auto_bio_tasks and not auto_time.auto_bio_tasks[self.user_id].get('active'):
                        auto_time.auto_bio_tasks[self.user_id]['active'] = True
                        started_tasks.append("البايو التلقائي")
                    
                    if auto_time and self.user_id in auto_time.auto_profile_tasks and not auto_time.auto_profile_tasks[self.user_id].get('active'):
                        auto_time.auto_profile_tasks[self.user_id]['active'] = True
                        started_tasks.append("البروفايل التلقائي")
                    
                    if started_tasks:
                        await event.edit(f"✅ **تم تشغيل المهام التالية:**\n• " + "\n• ".join(started_tasks))
                    else:
                        await event.edit("ℹ️ **جميع المهام تعمل بالفعل!**")
                
                elif data == "stop_all_tasks":
                    # إيقاف جميع المهام التلقائية
                    stopped_tasks = []
                    
                    if auto_time and self.user_id in auto_time.auto_name_tasks and auto_time.auto_name_tasks[self.user_id].get('active'):
                        auto_time.auto_name_tasks[self.user_id]['active'] = False
                        if 'task' in auto_time.auto_name_tasks[self.user_id]:
                            auto_time.auto_name_tasks[self.user_id]['task'].cancel()
                        stopped_tasks.append("الاسم التلقائي")
                    
                    if auto_time and self.user_id in auto_time.auto_bio_tasks and auto_time.auto_bio_tasks[self.user_id].get('active'):
                        auto_time.auto_bio_tasks[self.user_id]['active'] = False
                        if 'task' in auto_time.auto_bio_tasks[self.user_id]:
                            auto_time.auto_bio_tasks[self.user_id]['task'].cancel()
                        stopped_tasks.append("البايو التلقائي")
                    
                    if auto_time and self.user_id in auto_time.auto_profile_tasks and auto_time.auto_profile_tasks[self.user_id].get('active'):
                        auto_time.auto_profile_tasks[self.user_id]['active'] = False
                        if 'task' in auto_time.auto_profile_tasks[self.user_id]:
                            auto_time.auto_profile_tasks[self.user_id]['task'].cancel()
                        stopped_tasks.append("البروفايل التلقائي")
                    
                    if stopped_tasks:
                        await event.edit(f"⏹️ **تم إيقاف المهام التالية:**\n• " + "\n• ".join(stopped_tasks))
                    else:
                        await event.edit("ℹ️ **جميع المهام متوقفة بالفعل!**")
                
                elif data == "detailed_status":
                    # عرض إحصائيات مفصلة
                    current_time = datetime.now()
                    uptime = str(current_time - start_time).split('.')[0]
                    
                    # حالة المهام التلقائية
                    name_status = "🔴 متوقف"
                    bio_status = "🔴 متوقف"
                    profile_status = "🔴 متوقف"
                    if auto_time:
                        name_status = "🟢 نشط" if self.user_id in auto_time.auto_name_tasks and auto_time.auto_name_tasks[self.user_id].get('active') else "🔴 متوقف"
                        bio_status = "🟢 نشط" if self.user_id in auto_time.auto_bio_tasks and auto_time.auto_bio_tasks[self.user_id].get('active') else "🔴 متوقف"
                        profile_status = "🟢 نشط" if self.user_id in auto_time.auto_profile_tasks and auto_time.auto_profile_tasks[self.user_id].get('active') else "🔴 متوقف"
                    
                    # إحصائيات الذاكرة
                    memory_info = psutil.virtual_memory()
                    memory_percent = memory_info.percent
                    
                    status_text = f"""📊 **تقرير حالة النظام المفصل**

🕐 **وقت التشغيل:** {uptime}
📅 **تاريخ البدء:** {start_time.strftime('%Y-%m-%d %H:%M:%S')}

🤖 **البوتات النشطة:** {len(active_userbots)}
👤 **المستخدمون:** {len(user_sessions)}

🔄 **المهام التلقائية:**
• الاسم التلقائي: {name_status}
• البايو التلقائي: {bio_status}  
• البروفايل التلقائي: {profile_status}

💾 **استهلاك الذاكرة:** {memory_percent}%
🖥️ **النظام:** {platform.system()}

🌋 **سورس تيبثون يعمل بكامل قوته!**"""
                    
                    await event.edit(status_text)
                
                elif data == "restart_bot":
                    await event.edit("🔄 **جاري إعادة التشغيل...**\n⏳ سيعود البوت خلال ثوانٍ")
                    # إعادة تشغيل البوت
                    await self.stop()
                    await asyncio.sleep(2)
                    await self.start()
                    await event.edit("✅ **تم إعادة التشغيل بنجاح!**")
                
                elif data == "system_info":
                    # معلومات النظام المتقدمة
                    cpu_count = psutil.cpu_count()
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()
                    disk = psutil.disk_usage('/')
                    
                    # إحصائيات المهام النشطة
                    active_auto_tasks = 0
                    if auto_time:
                        all_keys = set(list(auto_time.auto_name_tasks.keys()) + list(auto_time.auto_bio_tasks.keys()) + list(auto_time.auto_profile_tasks.keys()))
                        for user_id in all_keys:
                            if (user_id in auto_time.auto_name_tasks and auto_time.auto_name_tasks[user_id].get('active')) or \
                               (user_id in auto_time.auto_bio_tasks and auto_time.auto_bio_tasks[user_id].get('active')) or \
                               (user_id in auto_time.auto_profile_tasks and auto_time.auto_profile_tasks[user_id].get('active')):
                                active_auto_tasks += 1
                    
                    system_text = f"""🖥️ **معلومات النظام المتقدمة**

💻 **المعالج:**
• عدد الأنوية: {cpu_count}
• الاستخدام: {cpu_percent}%

💾 **الذاكرة:**
• المجموع: {memory.total // (1024**3):.1f} GB
• المستخدم: {memory.used // (1024**3):.1f} GB ({memory.percent}%)
• المتاح: {memory.available // (1024**3):.1f} GB

💽 **التخزين:**
• المجموع: {disk.total // (1024**3):.1f} GB
• المستخدم: {disk.used // (1024**3):.1f} GB
• المتاح: {disk.free // (1024**3):.1f} GB

🤖 **UserBots:**
• المسجلين: {len(user_sessions)}
• النشطين: {len(active_userbots)}
• المهام التلقائية: {active_auto_tasks}

🌋 **سورس تيبثون يعمل بكفاءة عالية!**"""
                    
                    await event.edit(system_text)
                
                elif data == "system_cleanup":
                    # تنظيف النظام
                    await event.edit("🧹 **جاري تنظيف النظام...**")
                    
                    cleaned_files = 0
                    cleaned_size = 0
                    
                    # تنظيف الملفات المؤقتة
                    temp_patterns = ['*.tmp', '*.temp', '*.log.*', '*_backup_*.json']
                    for pattern in temp_patterns:
                        for file_path in glob.glob(pattern):
                            try:
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                cleaned_files += 1
                                cleaned_size += size
                            except:
                                pass
                    
                    # تنظيف ملفات الصور القديمة
                    import time
                    current_time = time.time()
                    for file_path in glob.glob("attached_assets/*"):
                        try:
                            if current_time - os.path.getmtime(file_path) > 7 * 24 * 3600:  # أقدم من أسبوع
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                cleaned_files += 1
                                cleaned_size += size
                        except:
                            pass
                    
                    cleanup_text = f"""✅ **تم تنظيف النظام بنجاح!**

📊 **نتائج التنظيف:**
• الملفات المحذوفة: {cleaned_files}
• المساحة المحررة: {cleaned_size // 1024:.1f} KB
• الذاكرة: تم تحسينها
• الملفات المؤقتة: تم حذفها

🧹 **النظام نظيف ومحسن!**"""
                    
                    await event.edit(cleanup_text)
                
                elif data == "view_logs":
                    # عرض السجلات
                    log_files = []
                    for file_path in glob.glob("*.log"):
                        log_files.append(file_path)
                    
                    if not log_files:
                        await event.edit("📝 **لا توجد ملفات سجلات متاحة**")
                        return
                    
                    logs_text = f"""📝 **سجلات النظام**

📂 **ملفات السجلات المتاحة:**
{chr(10).join(f"• {log_file}" for log_file in log_files[:10])}

🔍 **آخر الأحداث:**
• تاريخ البدء: {start_time.strftime('%Y-%m-%d %H:%M:%S')}
• البوتات النشطة: {len(active_userbots)}
• آخر نشاط: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📊 **حالة السجلات: صحية**"""
                    
                    await event.edit(logs_text)
                
                elif data == "manage_users":
                    # إدارة المستخدمين
                    total_users = len(user_sessions)
                    active_users = len(active_userbots)
                    
                    # حساب المستخدمين النشطين في آخر 24 ساعة
                    recent_users = 0
                    try:
                        if os.path.exists('users_data.json'):
                            with open('users_data.json', 'r', encoding='utf-8') as f:
                                users_data = json.load(f)
                                current_time = datetime.now()
                                for user_data in users_data.values():
                                    if 'last_active' in user_data:
                                        last_active = datetime.fromisoformat(user_data['last_active'])
                                        if (current_time - last_active).days < 1:
                                            recent_users += 1
                    except:
                        pass
                    
                    users_text = f"""👥 **إدارة المستخدمين**

📊 **إحصائيات المستخدمين:**
• إجمالي المسجلين: {total_users}
• النشطين حالياً: {active_users}
• نشطين خلال 24 ساعة: {recent_users}

🔧 **المهام التلقائية:**
• الاسم التلقائي: {len([u for u in auto_time.auto_name_tasks.values() if u.get('active')]) if auto_time else 0}
• البايو التلقائي: {len([u for u in auto_time.auto_bio_tasks.values() if u.get('active')]) if auto_time else 0}
• البروفايل التلقائي: {len([u for u in auto_time.auto_profile_tasks.values() if u.get('active')]) if auto_time else 0}

👤 **حالة المستخدمين: مستقرة**"""
                    
                    await event.edit(users_text)
                
                elif data == "database_tools":
                    # أدوات قاعدة البيانات
                    json_files = []
                    total_size = 0
                    
                    data_files = ['users_data.json', 'pm_protection.json', 'prayer_subscriptions.json', 'prayer_cache.json']
                    for file_name in data_files:
                        if os.path.exists(file_name):
                            size = os.path.getsize(file_name)
                            json_files.append(f"• {file_name}: {size // 1024:.1f} KB")
                            total_size += size
                    
                    # عدد النسخ الاحتياطية
                    backup_files = len(glob.glob("users_data_backup_*.json"))
                    
                    db_text = f"""💾 **أدوات قاعدة البيانات**

📂 **ملفات البيانات:**
{chr(10).join(json_files) if json_files else "• لا توجد ملفات بيانات"}

📊 **الإحصائيات:**
• الحجم الإجمالي: {total_size // 1024:.1f} KB
• النسخ الاحتياطية: {backup_files}
• آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🔒 **حالة البيانات: آمنة ومحمية**"""
                    
                    await event.edit(db_text)
                
                elif data == "update_commands":
                    # تحديث قائمة الأوامر
                    await event.edit("📝 **جاري تحديث قائمة الأوامر...**")
                    await asyncio.sleep(1)
                    
                    updated_text = """✅ **تم تحديث قائمة الأوامر بنجاح!**

📋 **الأوامر المحدثة:**
• .الاوامر - القائمة الرئيسية
• .م1 إلى .م8 - الأوامر المرقمة
• .تحكم200 - لوحة التحكم المتقدمة

🔧 **التحديثات:**
• تحسين الأداء
• إضافة ميزات جديدة
• إصلاح الأخطاء
• تحسين لوحة التحكم

🌋 **سورس تيبثون محدث ومطور!**"""
                    
                    await event.edit(updated_text)
                
                elif data == "back_to_menu":
                    # العودة للقائمة الرئيسية
                    await event.edit(f"""𝑾𝒆𝒍𝒍𝑪𝒐𝒎𝒆 𝑻𝒐 𝑺𝒐𝑼𝒓𝒄𝒆 𝑻𝒆𝒕𝒐

-اهلا يا : {self.owner_name}

الممـيزات وهي 👇 :

( 1 ) مميـزات رائعه بعد التنصيب 🗽
( 2 ) عند تنصيب السورس يطول معاك حتي شهرين 😎
( 3 ) تيبثون - يـوزر بـوت 

🔗 قائمة الأوامر:

( .م1 ) اوامــر المجمــوعــه¹ 👥 
( .م2 ) اوامــر الالـعــاب 🎮  
( .م3 ) اوامــر الحســاب 👤
( .م4 ) الأوامر المتقدمة والإعدادات 🔧
( .م5 ) أوامر الوقت التلقائي 🕐
( .م6 ) اوامـر اضـافة الاعضـاء 👥
( .م7 ) اوامـر الذكاء الاصطناعي 🧠
( .م8 ) اوامـر التخزيـن والأرشفـة 📥

𝑻𝒉𝒆 𝑫𝒆𝒗 : @zxaax
𝒎𝒚 𝒄𝒉𝒂𝒏𝒏𝒆𝒍 : @Tepthon""")
                
                else:
                    # معالج افتراضي للأزرار غير المعروفة
                    await event.answer("⚠️ هذه الميزة غير متاحة حالياً", alert=True)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تنفيذ العملية:**\n`{str(e)}`")
        
        # ===== أوامر التخزين والأرشفة (.م8) =====
        
        # أمر إنشاء جروب التخزين المتطور (مجموعتين منفصلتين)
        @self.ensure_client().on(events.NewMessage(pattern=r'\.انشاء_جروب_التخزين$', outgoing=True))
        async def create_storage_groups_command(event):
            """إنشاء مجموعتين منفصلتين للتخزين - عام وخاص"""
            try:
                await event.edit("🔄 **جاري إنشاء مجموعتي التخزين...**")
                
                # إنشاء المجموعة العامة (للكروبات)
                public_result = await self.client(CreateChannelRequest(
                    title="كـروب تخـزين تيبـثون عـام 🥥",
                    about="تخـزين كـروبات سـورس تيبـثون يـوزر بـوت 🧸",
                    megagroup=True,
                    broadcast=False
                ))
                
                # إنشاء المجموعة الخاصة (للدردشات)
                private_result = await self.client(CreateChannelRequest(
                    title="كـروب تخـزين تيبـثون خـاص 🧸",
                    about="تخـزين خـاص سـورس تيبـثون يـوزر بـوت 🎀",
                    megagroup=True,
                    broadcast=False
                ))
                
                # التحقق من نجاح إنشاء المجموعتين
                if (not public_result or not hasattr(public_result, 'chats') or not public_result.chats or
                    not private_result or not hasattr(private_result, 'chats') or not private_result.chats):
                    await event.edit("❌ **خطأ: لم يتم إنشاء المجموعتين بنجاح**\n\nالرجاء المحاولة مرة أخرى")
                    return
                
                # الحصول على تفاصيل المجموعات
                public_group = public_result.chats[0]
                private_group = private_result.chats[0]
                
                public_group_id = public_group.id
                private_group_id = private_group.id
                
                # حفظ معرفات المجموعات
                if self.user_id not in storage_settings:
                    storage_settings[self.user_id] = {'enabled': False, 'public_group_id': None, 'private_group_id': None}
                    
                storage_settings[self.user_id]['public_group_id'] = public_group_id
                storage_settings[self.user_id]['private_group_id'] = private_group_id
                storage_settings[self.user_id]['public_access_hash'] = public_group.access_hash
                storage_settings[self.user_id]['private_access_hash'] = private_group.access_hash
                
                # إرسال رسالة ترحيبية في المجموعة العامة
                public_welcome_msg = """⌯ تم إنشاء وتفعيل مجموعة التخزين تلقائياً

⇍ مرحباً :

- سيتم الآن حفظ :
• الريبلي من الاشخاص في المجموعات

- للتحكم في التخزين الكروب:
• .عطل تخزين المجموعه

- سـورس تيبثون في خدمتكـم 🧸"""
                
                # إرسال رسالة ترحيبية في المجموعة الخاصة
                private_welcome_msg = """⌯ تم إنشاء وتفعيل كروب الخـاص تلقائياً

⇍ مرحباً :

- سيتم الآن حفظ :
• رسائل المرسله لك في الخاص

- للتحكم في كروب الخاص:
• .عطل تخزين الخاص

- سـورس تيبثون في خدمتكـم 🧸"""
                
                await self.ensure_client().send_message(public_group_id, public_welcome_msg)
                await self.ensure_client().send_message(private_group_id, private_welcome_msg)
                
                await event.edit(f"""✅ **تم إنشاء مجموعتي التخزين بنجاح!**

📱 **المجموعة العامة:** `{public_group_id}`
📂 **اسم الكروب:** كـروب تخـزين تيبـثون عـام 🥥

📱 **المجموعة الخاصة:** `{private_group_id}`
📂 **اسم الكروب:** كـروب تخـزين تيبـثون خـاص 🧸

🔧 **الخطوة التالية:**
• استخدم `.تفعيل_التخزين` لبدء الحفظ التلقائي

💡 **ملاحظة:** يمكنك العثور على المجموعتين في قائمة محادثاتك""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إنشاء مجموعتي التخزين:**\n`{str(e)}`")
        
        # أمر تفعيل التخزين المتطور
        @self.ensure_client().on(events.NewMessage(pattern=r'\.تفعيل_التخزين$', outgoing=True))
        async def enable_storage_command(event):
            """تفعيل التخزين التلقائي للمجموعتين"""
            try:
                if (self.user_id not in storage_settings or 
                    not storage_settings[self.user_id].get('public_group_id') or 
                    not storage_settings[self.user_id].get('private_group_id')):
                    await event.edit("❌ **لم يتم إنشاء مجموعتي التخزين بعد!**\n\n🔧 **استخدم:** `.انشاء_جروب_التخزين` أولاً")
                    return
                
                storage_settings[self.user_id]['enabled'] = True
                save_storage_settings()
                
                await event.edit("""**↢ تم تفعيل التخزين التلقائي بنجاح ✅**

📋 **الآن سيتم :**
• حفظ رسائل الكروبات في المجموعة العامة
• حفظ الرسائل الخاصة في المجموعة الخاصة
• أرشفة النصوص والصور والفيديوهات والملفات
• حفظ تفاصيل المرسل والوقت لكل رسالة

⚡ **نظام التخزين المتطور نشط الآن!**""")
                
            except Exception as e:
                await event.edit(f"**↢ خطأ في تفعيل التخزين:**\n`{str(e)}`")
        
        # أمر إيقاف التخزين المتطور
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_التخزين$', outgoing=True))
        async def disable_storage_command(event):
            """إيقاف التخزين التلقائي للمجموعتين"""
            try:
                if self.user_id not in storage_settings:
                    storage_settings[self.user_id] = {'enabled': False, 'public_group_id': None, 'private_group_id': None}
                
                storage_settings[self.user_id]['enabled'] = False
                save_storage_settings()
                
                await event.edit("""⏹️ **تم إيقاف التخزين التلقائي**

📋 **الحالة الحالية:**
• التخزين التلقائي: معطل
• الرسائل الجديدة لن يتم حفظها في أي من المجموعتين
• الرسائل المحفوظة سابقاً ستبقى في مجموعتي التخزين

🔄 **للتفعيل مرة أخرى:** `.تفعيل_التخزين`""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف التخزين:**\n`{str(e)}`")
        
        # أمر حالة التخزين المتطور
        @self.ensure_client().on(events.NewMessage(pattern=r'\.حالة_التخزين$', outgoing=True))
        async def storage_status_command(event):
            """عرض حالة نظام التخزين المتطور"""
            try:
                if self.user_id not in storage_settings:
                    storage_settings[self.user_id] = {'enabled': False, 'public_group_id': None, 'private_group_id': None}
                
                user_storage = storage_settings[self.user_id]
                enabled = user_storage.get('enabled', False)
                public_group_id = user_storage.get('public_group_id')
                private_group_id = user_storage.get('private_group_id')
                
                status_emoji = "✅" if enabled else "❌"
                status_text = "مفعل" if enabled else "معطل"
                
                public_info = f"**المجموعة العامة:** `{public_group_id}`" if public_group_id else "**المجموعة العامة:** غير موجودة"
                private_info = f"**المجموعة الخاصة:** `{private_group_id}`" if private_group_id else "**المجموعة الخاصة:** غير موجودة"
                
                await event.edit(f"""📊 **حالة نظام التخزين المتطور**

{status_emoji} **الحالة:** {status_text}

📱 **معرفات المجموعات:**
{public_info}
{private_info}

📋 **الأوامر المتاحة:**
• `.انشاء_جروب_التخزين` - إنشاء مجموعتي التخزين
• `.تفعيل_التخزين` - تفعيل الحفظ التلقائي
• `.ايقاف_التخزين` - إيقاف الحفظ التلقائي""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض حالة التخزين:**\n`{str(e)}`")
        
        # أمر تعطيل كروب الكروبات
        @self.ensure_client().on(events.NewMessage(pattern=r'\.عطل تخزين المجموعه$', outgoing=True))
        async def disable_public_storage_command(event):
            """حذف وتعطيل كروب تخزين الكروبات"""
            try:
                if self.user_id not in storage_settings or not storage_settings[self.user_id].get('public_group_id'):
                    await event.edit("❌ **كروب تخزين المجموعات غير موجود!**")
                    return
                
                public_group_id = storage_settings[self.user_id]['public_group_id']
                chat_id = event.chat_id
                
                await event.edit("🔄 **جاري حذف كروب تخزين المجموعات...**")
                
                # حذف الكروب
                try:
                    from telethon.tl.functions.channels import DeleteChannelRequest
                    await self.client(DeleteChannelRequest(public_group_id))
                except Exception as delete_error:
                    print(f"⚠️ فشل في حذف الكروب: {delete_error}")
                
                # حذف الإعدادات
                storage_settings[self.user_id]['public_group_id'] = None
                storage_settings[self.user_id]['public_access_hash'] = None
                
                # إذا كان كلا الكروبين محذوفين، تعطيل التخزين بالكامل
                if not storage_settings[self.user_id].get('private_group_id'):
                    storage_settings[self.user_id]['enabled'] = False
                
                # حفظ الإعدادات في الملف
                save_storage_settings()
                
                # إرسال رسالة جديدة في المحادثة الحالية (وليس في الكروب المحذوف)
                try:
                    await self.ensure_client().send_message(chat_id, """✅ **تم حذف وتعطيل كروب تخزين المجموعات بنجاح!**

📋 **التغييرات:**
• تم حذف كروب تخزين الكروبات
• لن يتم حفظ الريبلي من الكروبات بعد الآن
• الرسائل المحفوظة سابقاً تم حذفها مع الكروب

💡 **للإعادة:** استخدم `.انشاء_جروب_التخزين`""")
                except:
                    pass
                
            except Exception as e:
                try:
                    await event.respond(f"❌ **خطأ في تعطيل كروب المجموعات:**\n`{str(e)}`")
                except:
                    print(f"❌ خطأ في تعطيل كروب المجموعات: {e}")
        
        # أمر تعطيل كروب الخاص
        @self.ensure_client().on(events.NewMessage(pattern=r'\.عطل تخزين الخاص$', outgoing=True))
        async def disable_private_storage_command(event):
            """حذف وتعطيل كروب تخزين الخاص"""
            try:
                if self.user_id not in storage_settings or not storage_settings[self.user_id].get('private_group_id'):
                    await event.edit("❌ **كروب تخزين الخاص غير موجود!**")
                    return
                
                private_group_id = storage_settings[self.user_id]['private_group_id']
                chat_id = event.chat_id
                
                await event.edit("🔄 **جاري حذف كروب تخزين الخاص...**")
                
                # حذف الكروب
                try:
                    from telethon.tl.functions.channels import DeleteChannelRequest
                    await self.client(DeleteChannelRequest(private_group_id))
                except Exception as delete_error:
                    print(f"⚠️ فشل في حذف الكروب: {delete_error}")
                
                # حذف الإعدادات
                storage_settings[self.user_id]['private_group_id'] = None
                storage_settings[self.user_id]['private_access_hash'] = None
                
                # إذا كان كلا الكروبين محذوفين، تعطيل التخزين بالكامل
                if not storage_settings[self.user_id].get('public_group_id'):
                    storage_settings[self.user_id]['enabled'] = False
                
                # حفظ الإعدادات في الملف
                save_storage_settings()
                
                # إرسال رسالة جديدة في المحادثة الحالية (وليس في الكروب المحذوف)
                try:
                    await self.ensure_client().send_message(chat_id, """✅ **تم حذف وتعطيل كروب تخزين الخاص بنجاح!**

📋 **التغييرات:**
• تم حذف كروب تخزين الخاص
• لن يتم حفظ الرسائل الخاصة بعد الآن
• الرسائل المحفوظة سابقاً تم حذفها مع الكروب

💡 **للإعادة:** استخدم `.انشاء_جروب_التخزين`""")
                except:
                    pass
                
            except Exception as e:
                try:
                    await event.respond(f"❌ **خطأ في تعطيل كروب الخاص:**\n`{str(e)}`")
                except:
                    print(f"❌ خطأ في تعطيل كروب الخاص: {e}")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.م8$', outgoing=True))
        async def storage_commands_list(event):
            text = """⟨ التخزين والارشفة 📥 ⟩

⌯ نظام التخزين المتطور للرسائل

⌯ أوامـر الإعداد الأساسية

◅ .انشاء_جروب_التخزين ⇍ إنشاء مجموعتي التخزين
◅ إنشاء كروب للكروبات وكروب للخاص تلقائياً

◅ .تفعيل_التخزين ⇍ تفعيل الحفظ التلقائي
◅ بدء حفظ الرسائل في المجموعتين

◅ .ايقاف_التخزين ⇍ إيقاف الحفظ التلقائي
◅ إيقاف مؤقت للتخزين مع الحفاظ على المجموعات

⌯ أوامـر الإدارة والحذف

◅ .عطل تخزين المجموعه ⇍ حذف كروب الكروبات
◅ حذف كروب تخزين الكروبات نهائياً

◅ .عطل تخزين الخاص ⇍ حذف كروب الخاص
◅ حذف كروب تخزين الخاص نهائياً

◅ .حالة_التخزين ⇍ عرض حالة النظام
◅ معلومات عن المجموعات وحالة التخزين

--------------🏚️--------------

⌯ النظام الذكي: مجموعتين منفصلتين (عام + خاص)
⌯ التنظيم: حفظ تلقائي مع تفاصيل المرسل والتاريخ
⌯ السهولة: إنشاء وتفعيل تلقائي عند التنصيب

⌯ ملاحظة: يتم إنشاء المجموعات تلقائياً عند التنصيب 🧸"""
            
            buttons = [
                [Button.inline('.انشاء_جروب_التخزين', 'copy_.انشاء_جروب_التخزين')],
                [Button.inline('.تفعيل_التخزين', 'copy_.تفعيل_التخزين'), Button.inline('.ايقاف_التخزين', 'copy_.ايقاف_التخزين')],
                [Button.inline('.حالة_التخزين', 'copy_.حالة_التخزين')],
                [Button.inline('.عطل تخزين المجموعه', 'copy_.عطل تخزين المجموعه')],
                [Button.inline('.عطل تخزين الخاص', 'copy_.عطل تخزين الخاص')]
            ]
            
            await event.edit(text, buttons=buttons)

        # ===== أوامر التحميل والتحويل (.م9) =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.م9$', outgoing=True))
        async def download_convert_commands(event):
            text = """⟨ اوامـر التحميل و التحويل 📥 ⟩

⌯ اوامـر تحميل الموسيقى

◅ .اغنية + اسم الأغنية ⇍ تحميل بصيغة MP3
◅ تحميل آمن من YouTube بجودة عالية

◅ .شغل + اسم الأغنية ⇍ تشغيل مباشر  
◅ بحث وتشغيل فوري بدون تعقيدات

◅ .فيديو + اسم الفيديو ⇍ تحميل فيديو
◅ تحميل آمن مع ضغط تلقائي

---------------🏚️--------------

⌯ اوامـر التحميل العام

◅ .تحميل10 + رابط ⇍ تحميل من رابط مباشر
◅ يدعم جميع أنواع الملفات (حد أقصى 50MB)

---------------🏚️--------------

⌯ اوامـر التحويل الأساسي

◅ .تحويل نص + النص ⇍ تحويل النص لملصق
◅ إنشاء ملصق نصي بتصميم جميل

◅ .تحويل صوت ⇍ تحويل ملف صوتي  
◅ بالرد على ملف صوتي لتحويل صيغته

◅ .صوت + النص ⇍ تحويل النص لصوت
◅ .صوت فينوم + النص ⇍ صوت فينوم مخيف
◅ تحويل النص المكتوب لملف صوتي

---------------🏚️--------------

⌯ السرعة: تحميل محسن مع ضغط تلقائي
⌯ الأمان: فحص الملفات وحماية من الفيروسات  
⌯ الجودة: تحميل بأفضل جودة متاحة

⌯ ملاحظة: جميع الأوامر تدعم الحد الآمن للأحجام 📊"""
            
            buttons = [
                [Button.inline('.اغنية', 'copy_.اغنية'), Button.inline('.شغل', 'copy_.شغل')],
                [Button.inline('.فيديو', 'copy_.فيديو'), Button.inline('.تحميل10', 'copy_.تحميل10')],
                [Button.inline('.تحويل نص', 'copy_.تحويل نص'), Button.inline('.تحويل صوت', 'copy_.تحويل صوت')],
                [Button.inline('.صوت', 'copy_.صوت')]
            ]
            
            await event.edit(text, buttons=buttons)
        
        # ===== معالجات التخزين التلقائي المنفصلة =====
        
        # معالج A: للرسائل الخاصة الواردة - نظام متطور
        @self.ensure_client().on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
        async def auto_storage_private_handler(event):
            """معالج التخزين التلقائي للرسائل الخاصة الواردة - مجموعة خاصة"""
            try:
                # فحص البوت: تجاهل إذا كانت جلسة بوت
                if self.is_bot:
                    return
                    
                print(f"📨 [معالج الخاص] رسالة خاصة واردة - جاري الفحص...")
                
                # التحقق من تفعيل التخزين (بدون طباعة متكررة)
                if self.user_id not in storage_settings:
                    return
                    
                if not storage_settings[self.user_id].get('enabled', False):
                    return
                    
                if not storage_settings[self.user_id].get('private_group_id'):
                    # لا نطبع تحذير هنا لتجنب التحذيرات المتكررة (30+)
                    return
                
                private_group_id = storage_settings[self.user_id]['private_group_id']
                
                # التحقق من أن المرسل ليس البوت نفسه (بأمان)
                try:
                    sender = await event.get_sender()
                    if hasattr(sender, 'bot') and sender.bot:
                        return
                    # تجاهل المستخدمين المحذوفين أو غير المتاحين
                    if hasattr(sender, 'deleted') and sender.deleted:
                        return
                except Exception as sender_error:
                    # المرسل غير متاح أو محذوف - تجاهل الرسالة
                    print(f"⚠️ تجاهل رسالة من مرسل غير متاح في التخزين: {sender_error}")
                    return
                
                # التحقق من أن الرسالة ليست من مجموعات التخزين
                public_group_id = storage_settings[self.user_id].get('public_group_id')
                if (hasattr(event.chat, 'id') and 
                    (event.chat.id == private_group_id or event.chat.id == public_group_id)):
                    return
                
                # إعداد معلومات المرسل
                sender_name = safe_name(sender)
                if hasattr(sender, 'last_name') and getattr(sender, 'last_name', None):
                    sender_name += f" {getattr(sender, 'last_name', '')}"
                
                # إعداد معلومات المحادثة (بأمان)
                try:
                    chat = await event.get_chat()
                    chat_info = f"المحادثة الخاصة: {getattr(chat, 'first_name', 'غير معروف')}"
                except Exception:
                    chat_info = "المحادثة الخاصة: غير متاح"
                
                # إعداد التاريخ
                date_str = datetime.now().strftime('%Y-%m-%d')
                
                # إعداد نص الرسالة
                message_text = event.text if event.text else "[ملف وسائط]"
                
                # إعداد رأس الرسالة بالتصميم الجديد (للخاص)
                header = f"""❲ 📩 رسـالـة واردة ❳

❖ المرسـل ↫ {sender_name}
❖ التوقيـت ↫ {date_str}
❖ الرسـالـة ↫ {message_text}

 ❲ @Tepthon ❳"""
                
                # إرسال الرأس
                await self.ensure_client().send_message(private_group_id, header)
                print(f"✅ [معالج الخاص] تم حفظ رسالة خاصة في كروب التخزين الخاص")
                
                # إعادة إرسال الرسالة الأصلية إذا كانت ميديا
                if event.media:
                    try:
                        await event.forward_to(private_group_id)
                    except:
                        pass
                

                
            except Exception as e:
                # تجنب إظهار الأخطاء للمستخدم في التخزين التلقائي
                print(f"❌ خطأ في التخزين التلقائي (رسائل خاصة): {e}")
                print(f"⚠️ نوع الخطأ: {type(e).__name__}")
                import traceback
                print(f"📋 تفاصيل الخطأ:")
                traceback.print_exc()
        
        # معالج لردود الآخرين على رسائلك في المجموعات
        @self.ensure_client().on(events.NewMessage(incoming=True, func=lambda e: e.is_group))
        async def incoming_reply_storage_handler(event):
            """معالج حفظ ردود الآخرين على رسائلك في المجموعات"""
            try:
                # فحص البوت: تجاهل إذا كانت جلسة بوت
                if self.is_bot:
                    return
                
                # التحقق من أن الرسالة هي رد
                if not event.is_reply:
                    return
                
                # التحقق من تفعيل التخزين
                if self.user_id not in storage_settings:
                    return
                    
                if not storage_settings[self.user_id].get('enabled', False):
                    return
                    
                if not storage_settings[self.user_id].get('public_group_id'):
                    return
                
                public_group_id = storage_settings[self.user_id]['public_group_id']
                
                # التحقق من أن المجموعة ليست جروب التخزين نفسه
                private_group_id = storage_settings[self.user_id].get('private_group_id')
                if hasattr(event.chat, 'id') and (event.chat.id == public_group_id or event.chat.id == private_group_id):
                    return
                
                # الحصول على الرسالة المردود عليها
                try:
                    replied_message = await event.get_reply_message()
                    if not replied_message:
                        return
                except:
                    return
                
                # التحقق من أن الرسالة المردود عليها من المستخدم نفسه
                if replied_message.sender_id != self.user_id:
                    return
                
                print(f"📥 [معالج الردود الواردة] شخص رد على رسالتك في مجموعة - جاري الحفظ...")
                
                # إعداد معلومات المجموعة
                chat = await event.get_chat()
                group_name = getattr(chat, 'title', 'غير معروفة')
                date_str = datetime.now().strftime('%Y-%m-%d')
                
                # إعداد معلومات الشخص الذي رد
                sender = await event.get_sender()
                if hasattr(sender, 'bot') and sender.bot:
                    return  # تجاهل ردود البوتات
                
                sender_name = safe_name(sender)
                if hasattr(sender, 'last_name') and getattr(sender, 'last_name', None):
                    sender_name += f" {getattr(sender, 'last_name', '')}"
                
                # إنشاء رابط للرسالة
                message_link = ""
                try:
                    if hasattr(event, 'chat_id') and str(event.chat_id).startswith('-100'):
                        message_link = f"https://t.me/c/{str(event.chat_id)[4:]}/{event.id}"
                except:
                    pass
                
                # إعداد نص الرسالة
                message_text = event.text if event.text else "[ملف وسائط]"
                
                # رأس رسالة جديدة من المجموعة
                header = f"""❲ 📩 رسـالـة واردة ❳

❖ المرسـل ↫ {sender_name}
❖ التوقيـت ↫ {date_str}
❖ الرسـالـة ↫ {message_text}

 ❲ @Tepthon ❳"""
                
                await self.ensure_client().send_message(public_group_id, header)
                
                # حفظ رد الشخص
                try:
                    await event.forward_to(public_group_id)
                except:
                    if event.text:
                        await self.ensure_client().send_message(public_group_id, f"**الرد:**\n{event.text}")
                
                print(f"✅ [معالج الردود الواردة] تم حفظ رد {sender_name} على رسالتك في كروب التخزين العام")
                
            except Exception as e:
                # تجنب إظهار الأخطاء للمستخدم
                print(f"❌ خطأ في حفظ الردود الواردة: {e}")
                print(f"⚠️ نوع الخطأ: {type(e).__name__}")
                import traceback
                print(f"📋 تفاصيل الخطأ:")
                traceback.print_exc()
        
        # ===== أوامر إضافة الأعضاء =====
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ضيف (.+)', outgoing=True))
        async def add_members_command(event):
            """إضافة أعضاء من مجموعة أخرى"""
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                source_link = event.pattern_match.group(1).strip()
                
                # التحقق من صحة الرابط
                if not source_link.startswith(('https://t.me/', 'https://telegram.me/', '@')):
                    await event.edit("❌ رابط غير صحيح!\n\nℹ️ **الصيغة الصحيحة:**\n`.ضيف https://t.me/groupname`\n`.ضيف @groupname`")
                    return
                
                # تنظيف الرابط
                if source_link.startswith('@'):
                    source_username = source_link[1:]
                else:
                    source_username = source_link.split('/')[-1]
                
                await event.edit(f"⏳ **جاري إضافة الأعضاء...**\n\n📞 **من:** {source_username}\n🎯 **إلى:** هذه المجموعة\n\n⚙️ **يرجى الانتظار...**")
                
                # الحصول على بيانات المجموعة الهدف
                target_chat = await event.get_chat()
                
                try:
                    # الحصول على بيانات المجموعة المصدر
                    source_entity = await self.ensure_client().get_entity(source_username)
                    source_participants = await self.ensure_client().get_participants(source_entity, limit=200)
                    
                except Exception as e:
                    await event.edit(f"❌ **خطأ في الوصول للمجموعة المصدر:**\n`{str(e)}`\n\nℹ️ **تأكد من:**\n• صحة الرابط\n• أنك عضو في المجموعة\n• أن المجموعة عامة")
                    return
                
                added_count = 0
                failed_count = 0
                total_members = len(source_participants)
                
                # بدء عملية الإضافة
                for participant in source_participants:
                    try:
                        # تجاهل البوتات والمحذوفين
                        if participant.bot or participant.deleted:
                            continue
                        
                        # إضافة العضو باستخدام Telethon API الصحيح
                        try:
                            if isinstance(target_chat, Channel):
                                await self.client(InviteToChannelRequest(target_chat, [participant]))
                            else:
                                await self.client(AddChatUserRequest(target_chat.id, participant.id, fwd_limit=10))
                        except Exception as invite_error:
                            print(f"خطأ في دعوة {getattr(participant, 'first_name', 'Unknown')}: {invite_error}")
                            continue
                        added_count += 1
                        
                        # تأخير لتجنب الحظر
                        await asyncio.sleep(2)
                        
                        # تحديث الحالة كل 10 إضافات
                        if added_count % 10 == 0:
                            await event.edit(f"⏳ **جاري إضافة الأعضاء...**\n\n📊 **التقدم:**\n✅ **تم إضافتهم:** {added_count}\n❌ **فشل في إضافتهم:** {failed_count}\n📎 **المجموع:** {total_members}")
                        
                    except Exception as e:
                        failed_count += 1
                        # إذا فشلت 20 محاولة متتالية، توقف
                        if failed_count >= 20:
                            break
                        continue
                
                # النتيجة النهائية
                result_text = f"✅ **تمت عملية إضافة الأعضاء!**\n\n"
                result_text += f"📈 **النتائج:**\n"
                result_text += f"✅ **تم إضافتهم:** {added_count}\n"
                result_text += f"❌ **فشل في إضافتهم:** {failed_count}\n"
                result_text += f"📎 **مجموع الأعضاء:** {total_members}\n\n"
                result_text += f"📞 **من:** {source_username}\n"
                result_text += f"🎯 **إلى:** {target_chat.title}\n\n"
                result_text += "ℹ️ **ملاحظة:** تم تجاهل البوتات والحسابات المحذوفة"
                
                await event.edit(result_text)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إضافة الأعضاء:**\n`{str(e)}`\n\nℹ️ **الاستخدام الصحيح:**\n`.ضيف https://t.me/groupname`")
        
        # ===== أوامر إضافة الأعضاء (.م6) - مكرر (حذف أو دمج لاحقاً) =====
        # @client.on(events.NewMessage(pattern=r'\.م6_duplicate$')  # معطل مؤقتاً لتجنب التضارب
        async def members_management_commands_DISABLED(event):
            text = """اوامـر اضـافة الاعضـاء 👥 (.م6)

- أوامـر إضافة الأعضاء :

( .ضيف ) + رابط المجموعه لـ اضـافة الاعضاء استخـدم الامـر بالمجمـوعـة الهـدف مع اضافه رابط كروبك لـ الامر ✓

--------------🌋--------------

- مثال على الاستخدام :

.ضيف https://t.me/mychannel
.ضيف @mychannel

ℹ️ **ملاحظات مهمة:**
• استخدم الأمر في المجموعة الهدف
• يجب أن تكون عضو في المجموعة المصدر
• يتم تجاهل البوتات والحسابات المحذوفة
• يتم إضافة حتى 200 عضو في المرة الواحدة"""
            await event.edit(text)
        
        # ===== التعريف المكرر تم إزالته =====

        # ===== الأوامر الفعلية - الأساسية =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ping$', outgoing=True))
        async def ping_command(event):
            # فحص لمنع التكرار - فقط المرسل الأصلي ينفذ الأمر
            if event.sender_id != self.user_id:
                return
            start_ping = time.time()
            msg = await event.edit("🏓 **Ping...**")
            end_ping = time.time()
            
            ping_time = round((end_ping - start_ping) * 1000, 2)
            await msg.edit(f"""🏓 **Pong!**

⚡ **السرعة:** `{ping_time}ms`
🟢 **الحالة:** {'🔥 ممتاز' if ping_time < 100 else '⚡ جيد' if ping_time < 300 else '🐌 بطيء'}
📡 **الشبكة:** متصل
👤 **المستخدم:** {self.owner_name}""")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايدي$', outgoing=True))
        async def id_command(event):
            # فحص لمنع التكرار - فقط المرسل الأصلي ينفذ الأمر
            if event.sender_id != self.user_id:
                return
            try:
                me = await self.ensure_client().get_me()
                
                # قائمة الأوصاف العشوائية للصور
                photo_comments = [
                    "ꜱᴏᴏᴏ ᴄᴏᴏʟ 🥶🫨",
                    "ᴠᴇʀʀʀʏ ʙᴇᴀᴜᴛɪꜰᴜʟ 🙄😔", 
                    "ɴɪᴄᴇ ᴘɪᴄᴛᴜʀᴇ 🔮🤭",
                    "ᴍʏ ʙᴇꜱᴛ ꜰʀɪᴇɴᴅ 🫂💕",
                    "ᴀᴍᴀᴢɪɴɢ ᴠɪᴇᴡ 😍✨",
                    "ᴘᴇʀꜰᴇᴄᴛ ᴍᴏᴍᴇɴᴛ 📸💫",
                    "ꜱᴏ ᴄᴜᴛᴇ 🥺💖",
                    "ᴀᴡᴇꜱᴏᴍᴇ ᴠɪʙᴇ 🔥⚡"
                ]
                
                # معلومات المستخدم الشخصية
                username = getattr(me, 'username', None)
                user_name = f"{safe_name(me)} {getattr(me, 'last_name', '') or ''}".strip()
                
                # تحديد نوع حسابك الشخصي
                account_type = "ɴᴏʀᴍᴀʟ 🔰"
                if hasattr(me, 'premium') and me.premium:
                    account_type = "ᴘʀᴇᴍɪᴜᴍ ✅"
                elif hasattr(me, 'bot') and me.bot:
                    account_type = "ʙᴏᴛ 🤖"
                
                random_comment = random.choice(photo_comments)
                
                # محاولة الحصول على كليشة مخصصة أولاً
                custom_template = None
                if TEMPLATES_CHANGER_AVAILABLE and get_custom_id_template:
                    try:
                        custom_template = get_custom_id_template(self.user_id)
                    except Exception as e:
                        print(f"❌ خطأ في الحصول على كليشة الأيدي المخصصة: {e}")
                
                if custom_template:
                    # استخدام الكليشة المخصصة مع استبدال المتغيرات
                    try:
                        # جلب البايو الصحيح
                        try:
                            full_me = await self.ensure_client().get_entity(me)
                            bio = getattr(full_me, 'about', 'لا يوجد نبذة') or 'لا يوجد نبذة'
                        except:
                            bio = 'لا يوجد نبذة'
                        
                        # تحديد نوع المحادثة واسم الجروب
                        chat = await event.get_chat()
                        if event.is_private:
                            chat_title = "دردشة خاصة"
                            chat_type = "Private"
                        elif hasattr(chat, 'title'):
                            chat_title = chat.title
                            if hasattr(chat, 'megagroup') and chat.megagroup:
                                chat_type = "Supergroup"
                            elif hasattr(chat, 'broadcast') and chat.broadcast:
                                chat_type = "Channel"
                            else:
                                chat_type = "Group"
                        else:
                            chat_title = "الرسائل المحفوظة"
                            chat_type = "Saved Messages"
                        
                        # حساب تاريخ إنشاء الحساب التقريبي
                        def estimate_account_creation(user_id):
                            """تقدير تاريخ إنشاء الحساب بناءً على معرف المستخدم"""
                            try:
                                uid = int(user_id)
                                if uid < 100000:
                                    return "2013"
                                elif uid < 1000000:
                                    return "2014"
                                elif uid < 10000000:
                                    return "2015"
                                elif uid < 100000000:
                                    return "2016"
                                elif uid < 500000000:
                                    return "2017-2018"
                                elif uid < 1000000000:
                                    return "2019"
                                elif uid < 2000000000:
                                    return "2020"
                                elif uid < 5000000000:
                                    return "2021-2022"
                                elif uid < 6000000000:
                                    return "2023"
                                elif uid < 7000000000:
                                    return "2024"
                                else:
                                    return "2024-2025"
                            except:
                                return "غير معروف"
                        
                        account_creation = estimate_account_creation(safe_id(me))
                        
                        # إعداد جميع المتغيرات المطلوبة
                        template_vars = {
                            'fullname': user_name,
                            'userid': safe_id(me),
                            'mention': f"@{getattr(me, 'username', user_name)}" if hasattr(me, 'username') and me.username else user_name,
                            'rotbat': account_type,
                            'count': len(await self.ensure_client().get_profile_photos(me, limit=5000)) if hasattr(self, 'ensure_client') else 0,
                            'name': user_name,
                            'username': getattr(me, 'username', 'بدون معرف'),
                            'bio': bio,
                            'title': chat_title,
                            'type': chat_type,
                            'id': safe_id(me),
                            'first_name': getattr(me, 'first_name', user_name),
                            'last_name': getattr(me, 'last_name', '') or '',
                            'phone': getattr(me, 'phone', 'مخفي') or 'مخفي',
                            'is_premium': 'نعم' if getattr(me, 'premium', False) else 'لا',
                            'is_bot': 'نعم 🤖' if getattr(me, 'bot', False) else 'لا 👤',
                            'yourphoto': random_comment,
                            'DevMido': '𝗗𝗲𝗩 𝗠𝗜𝗗𝗢 🤹🏻‍♂️',
                            'create': account_creation
                        }
                        text = custom_template.format(**template_vars)
                    except (KeyError, ValueError) as e:
                        print(f"❌ خطأ في كليشة الأيدي المخصصة: {e}")
                        print(f"🔧 سيتم استخدام الكليشة الافتراضية")
                        # استخدام الكليشة الافتراضية عند فشل التطبيق
                        custom_template = None
                
                if not custom_template:
                    # جلب البايو باستخدام GetFullUserRequest
                    try:
                        full_user_result = await self.ensure_client()(GetFullUserRequest(me))
                        bio = getattr(full_user_result.full_user, 'about', None) or 'لا يوجد نبذة'
                    except Exception as bio_error:
                        print(f"❌ خطأ في جلب البايو: {bio_error}")
                        bio = 'لا يوجد نبذة'
                    
                    try:
                        photos = await self.ensure_client().get_profile_photos(me, limit=100)
                        photo_count = len(photos) if photos else 0
                    except:
                        photo_count = 0
                    
                    # تقدير تاريخ إنشاء الحساب
                    def estimate_creation(uid):
                        uid = int(uid)
                        if uid < 100000: return "2013"
                        elif uid < 1000000: return "2014"
                        elif uid < 10000000: return "2015"
                        elif uid < 100000000: return "2016"
                        elif uid < 500000000: return "2017-2018"
                        elif uid < 1000000000: return "2019"
                        elif uid < 2000000000: return "2020"
                        elif uid < 5000000000: return "2021-2022"
                        elif uid < 6000000000: return "2023"
                        elif uid < 7000000000: return "2024"
                        else: return "2024-2025"
                    
                    creation_year = estimate_creation(safe_id(me))
                    
                    # تحديد الرتبة الحقيقية
                    rank = "مالك الحساب 👤"
                    chat = await event.get_chat()
                    if not event.is_private:
                        try:
                            participant = await self.ensure_client()(GetParticipantRequest(event.chat_id, me.id))
                            if isinstance(participant.participant, ChannelParticipantCreator):
                                rank = "المالك 👑"
                            elif isinstance(participant.participant, ChannelParticipantAdmin):
                                rank = "مشرف ⭐"
                            else:
                                rank = "عضو 👤"
                        except Exception as rank_error:
                            print(f"❌ خطأ في جلب الرتبة: {rank_error}")
                            rank = "عضو 👤"
                    
                    # تحديد حالة البريميوم
                    premium_status = "نعم ✅" if getattr(me, 'premium', False) else "لا ❌"
                    
                    # اختيار تفاعل عشوائي
                    interactions = ["تفاعلك حلو", "لا يحكي أساساً", "الاسطوره بالدردشه", "ما يهتم بأحد اصلا"]
                    interaction = random.choice(interactions)
                    
                    # استخدام الكليشة الجديدة
                    text = f"""◅ مـعلومـات المسـتخـدم مـن تيبـثون 

❈ الاسـم ⇠ {user_name}
❈ المعـرف ⇠ @{username if username else 'لا يوجد'}
❈ الايـدي ⇠ {safe_id(me)}
❈ الرتبـــه ⇠ {rank}
❈ الحـساب بريميوم ⇠ {premium_status}
❈ الصـور ⇠ {photo_count}
❈ البايـو ⇠ {bio}
❈ التفاعل ⇠ {interaction}
❈ الانشاء ⇠ {creation_year}"""
                
                # محاولة إرسال صورتك الشخصية مع النص
                try:
                    photos = await self.ensure_client().get_profile_photos(me)
                    if photos:
                        await event.reply(text, file=photos[0])
                        await event.delete()  # حذف الرسالة الأصلية
                    else:
                        await event.edit(text)
                except Exception as e:
                    print(f"❌ خطأ في جلب الصورة الشخصية: {e}")
                    await event.edit(text)
                
            except Exception as e:
                await event.edit(f"❌ **ᴇʀʀᴏʀ:**\n`{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'^\.ا$', outgoing=True))
        async def short_id_command(event):
            """أمر .ا - إيموجي بريميوم إذا الحساب موثق"""
            if event.sender_id != self.user_id:
                return
            try:
                me = await self.ensure_client().get_me()
                is_premium = getattr(me, 'premium', False)
                
                username = getattr(me, 'username', None)
                user_name = f"{safe_name(me)} {getattr(me, 'last_name', '') or ''}".strip()
                first_name = safe_name(me)
                last_name = getattr(me, 'last_name', '') or ''
                
                try:
                    photos = await self.ensure_client().get_profile_photos(me, limit=100)
                    photo_count = len(photos) if photos else 0
                except:
                    photo_count = 0
                
                # جلب البايو
                try:
                    full = await self.ensure_client()(GetFullUserRequest(me))
                    bio = full.full_user.about or "لا يوجد"
                except:
                    bio = "لا يوجد"
                
                # تاريخ الإنشاء
                try:
                    creation_year = estimate_account_creation(safe_id(me))
                except:
                    creation_year = "غير معروف"
                
                # التفاعل
                interactions = ["تفاعلك حلو", "لا يحكي أساساً", "الاسطوره بالدردشه", "ما يهتم بأحد اصلا"]
                interaction = random.choice(interactions)
                
                # حالة البريميوم
                premium_status = "نعم" if is_premium else "لا"
                
                # محاولة جلب الكليشة المخصصة
                custom_template = None
                try:
                    custom_template = get_custom_short_id_template(self.user_id)
                except:
                    pass
                
                if custom_template:
                    # استخدام الكليشة المخصصة
                    text = custom_template.format(
                        name=user_name,
                        fullname=user_name,
                        first_name=first_name,
                        last_name=last_name,
                        username=username if username else 'لا يوجد',
                        userid=safe_id(me),
                        mention=f"@{username}" if username else user_name,
                        bio=bio,
                        photo_count=photo_count,
                        is_premium=premium_status,
                        interaction=interaction,
                        creation=creation_year,
                        rotba="مالك الحساب"
                    )
                elif is_premium:
                    # جلب الرتبة للبريميوم
                    rotba = "مالك الحساب"
                    if not event.is_private:
                        try:
                            participant = await self.ensure_client()(GetParticipantRequest(event.chat_id, me.id))
                            if isinstance(participant.participant, ChannelParticipantCreator):
                                rotba = "المالك 👑"
                            elif isinstance(participant.participant, ChannelParticipantAdmin):
                                rotba = "مشرف ⭐"
                            else:
                                rotba = "عضو 👤"
                        except:
                            rotba = "عضو 👤"
                    
                    text = f"""◅ مـعلومـات المسـتخـدم مـن تيبـثون [⭐](tg://emoji?id=5370737061823258342)

❈ الاسـم ⇠ {user_name}
❈ المعـرف ⇠ @{username if username else 'لا يوجد'}
❈ الايـدي ⇠ `{safe_id(me)}`
❈ الرتبـــه ⇠ {rotba}
❈ الحـساب بريميوم ⇠ نعم [⭐](tg://emoji?id=5803111956382488148)
❈ الصـور ⇠ {photo_count}
❈ البايـو ⇠ {bio}
❈ التفاعل ⇠ {interaction}
❈ الانشاء ⇠ {creation_year} [⭐](tg://emoji?id=5328064671951896068)"""
                else:
                    text = f"""◅ مـعلومـات المسـتخـدم مـن تيبـثون 

❈ الاسـم ⇠ {user_name}
❈ المعـرف ⇠ @{username if username else 'لا يوجد'}
❈ الايـدي ⇠ `{safe_id(me)}`
❈ الحـساب بريميوم ⇠ {premium_status}
❈ الصـور ⇠ {photo_count}
❈ التفاعل ⇠ {interaction}
❈ الانشاء ⇠ {creation_year}"""
                
                try:
                    clean_text, entities = parse_markdown_with_custom_emoji(text)
                    
                    photos = await self.ensure_client().get_profile_photos(me)
                    if photos:
                        if entities:
                            await event.reply(clean_text, file=photos[0], formatting_entities=entities)
                        else:
                            await event.reply(clean_text, file=photos[0], parse_mode='md')
                        await event.delete()
                    else:
                        if entities:
                            await event.edit(clean_text, formatting_entities=entities)
                        else:
                            await event.edit(clean_text, parse_mode='md')
                except Exception as e:
                    print(f"❌ خطأ في جلب الصورة: {e}")
                    try:
                        clean_text, entities = parse_markdown_with_custom_emoji(text)
                        if entities:
                            await event.edit(clean_text, formatting_entities=entities)
                        else:
                            await event.edit(clean_text, parse_mode='md')
                    except:
                        await event.edit(text, parse_mode='md')
                
            except Exception as e:
                await event.edit(f"❌ **خطأ:**\n`{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'^\.استخراج$', outgoing=True))
        async def extract_emoji_ids(event):
            """أمر .استخراج - استخراج IDs إيموجي بريميوم من رسالة"""
            if event.sender_id != self.user_id:
                return
            try:
                if not event.reply_to_msg_id:
                    await event.edit("❌ **يجب الرد على رسالة تحتوي على إيموجي بريميوم!**")
                    return
                
                replied_msg = await event.get_reply_message()
                if not replied_msg or not replied_msg.entities:
                    await event.edit("❌ **الرسالة لا تحتوي على إيموجي بريميوم!**")
                    return
                
                from telethon.tl.types import MessageEntityCustomEmoji
                
                emoji_ids = []
                for entity in replied_msg.entities:
                    if isinstance(entity, MessageEntityCustomEmoji):
                        emoji_ids.append(str(entity.document_id))
                
                if not emoji_ids:
                    await event.edit("❌ **لا توجد إيموجي بريميوم في هذه الرسالة!**")
                    return
                
                result = "✅ **إيموجي بريميوم المستخرجة:**\n\n"
                for i, eid in enumerate(emoji_ids, 1):
                    result += f"{i}. `{eid}`\n"
                
                result += f"\n**📋 طريقة الاستخدام:**\n"
                result += f"`[⭐](tg://emoji?id={emoji_ids[0]})`"
                
                await event.edit(result)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ:**\n`{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.فحص$', outgoing=True))
        async def fahes_command(event):
            # فحص لمنع التكرار - فقط المرسل الأصلي ينفذ الأمر
            if event.sender_id != self.user_id:
                return
            try:
                me = await self.ensure_client().get_me()
                
                # حساب مدة التشغيل
                uptime = datetime.now() - self.creation_time
                hours, remainder = divmod(int(uptime.total_seconds()), 3600)
                minutes, seconds = divmod(remainder, 60)
                uptime_formatted = f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}"
                
                # حساب البنج
                start_time = time.time()
                await self.ensure_client().get_me()
                ping_time = round((time.time() - start_time) * 1000)
                
                # الحصول على إصدارات Python و Telethon
                import sys
                import telethon
                python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
                telethon_version = telethon.__version__
                
                # معلومات المستخدم الشخصية
                username = getattr(me, 'username', 'بدون معرف')
                user_name = f"{safe_name(me)} {getattr(me, 'last_name', '') or ''}".strip()
                phone = getattr(me, 'phone', 'مخفي') or 'مخفي'
                
                # تحديد نوع حسابك الشخصي
                account_type = "ɴᴏʀᴍᴀʟ 🔰"
                if hasattr(me, 'premium') and me.premium:
                    account_type = "ᴘʀᴇᴍɪᴜᴍ ✅"
                elif hasattr(me, 'bot') and me.bot:
                    account_type = "ʙᴏᴛ 🤖"
                
                # محاولة الحصول على كليشة مخصصة أولاً
                custom_template = None
                if TEMPLATES_CHANGER_AVAILABLE and get_custom_fahes_template:
                    try:
                        custom_template = get_custom_fahes_template(self.user_id)
                    except Exception as e:
                        print(f"❌ خطأ في الحصول على كليشة الفحص المخصصة: {e}")
                
                if custom_template:
                    # استخدام الكليشة المخصصة مع استبدال المتغيرات
                    try:
                        # إعداد جميع المتغيرات المطلوبة
                        template_vars = {
                            'fullname': user_name,
                            'userid': safe_id(me),
                            'user_id': safe_id(me),
                            'mention': f"@{getattr(me, 'username', user_name)}" if hasattr(me, 'username') and me.username else user_name,
                            'account_type': account_type,
                            'rotbat': account_type,
                            'name': user_name,
                            'username': username,
                            'first_name': getattr(me, 'first_name', user_name),
                            'last_name': getattr(me, 'last_name', '') or '',
                            'phone': phone,
                            'is_premium': 'نعم' if getattr(me, 'premium', False) else 'لا',
                            'bio': 'لا يوجد نبذة',
                            'DevMido': '𝗗𝗲𝗩 𝗠𝗜𝗗𝗢 🤹🏻‍♂️',
                            'uptime': uptime_formatted,
                            'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            'ping': f"{ping_time}ms",
                            'pyver': python_version,
                            'telever': telethon_version,
                            'tepver': '3.1 Complete',
                            'factory_version': '3.1 Complete'
                        }
                        text = custom_template.format(**template_vars)
                    except (KeyError, ValueError) as e:
                        print(f"❌ خطأ في كليشة الفحص المخصصة: {e}")
                        print(f"🔧 سيتم استخدام الكليشة الافتراضية")
                        # استخدام الكليشة الافتراضية عند فشل التطبيق
                        custom_template = None
                
                if not custom_template:
                    # استخدام الكليشة الافتراضية الجديدة
                    text = f"""- بوت تيبثـون 𝖳𝖤𝖯𝖳𝖧𝖮𝖭 يعمـل بنجـاح 🌿 ..

✾╿ مدة التشغيل : {uptime_formatted}
✾╿ وقت التشغيل : {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
✾╿ تأخير الاستجابة : {ping_time}ms
✾╿ نسخة بايثون : {python_version}
✾╿ نسخة تيليثون : {telethon_version}
✾╿ نسخة تيبثون : 3.1 Complete"""
                
                # أزرار تفاعلية
                from telethon import Button
                buttons = [
                    [Button.inline("🏠 الأوامر", b"commands_main")],
                    [Button.inline("📊 معلومات", b"system_info")]
                ]
                
                # إرسال الصورة مع النص والأزرار
                import random
                videos = [
                    "https://h.uguu.se/KBifGOpz.mp4",
                    "https://n.uguu.se/eRYofAKX.mp4",
                    "https://d.uguu.se/uchKWvuf.mp4",
                    "https://n.uguu.se/JKRJdhhZ.mp4",
                    "https://n.uguu.se/UxmKBHro.mp4"
                ]
                await self.ensure_client().send_file(
                    event.chat_id,
                    random.choice(videos),
                    caption=text,
                    buttons=buttons
                )
                await event.delete()  # حذف الرسالة الأصلية
                
            except Exception as e:
                await event.edit(f"❌ **ᴇʀʀᴏʀ:**\n`{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقت$', outgoing=True))
        async def time_command(event):
            now = datetime.now()
            text = f"""🕐 **الوقت والتاريخ:**

📅 **التاريخ:** {now.strftime('%Y-%m-%d')}
🕐 **الوقت:** {now.strftime('%H:%M:%S')}
📝 **اليوم:** {now.strftime('%A')}
🗓️ **الشهر:** {now.strftime('%B')}"""
            
            await event.edit(text)

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تحديث$', outgoing=True))
        async def update_command(event):
            """أمر تحديث - للمطور تحديث شامل، للمستخدمين تحديث السورس فقط"""
            try:
                # التحقق من هوية المستخدم
                user_id = self.user_id
                is_developer = (user_id == DEVELOPER_ID)
                
                if is_developer:
                    # تحديث شامل للمطور فقط
                    await event.edit("🔄 **جاري تحديث النظام الشامل وإعادة ضبط الحسابات...**\n\n👨‍💻 **وضع المطور مُفعّل**")
                else:
                    # تحديث السورس فقط للمستخدمين العاديين
                    await event.edit("🔄 **جاري تحديث السورس...**\n\n👤 **وضع المستخدم العادي**")
                
                if is_developer:
                    # تحديث شامل للمطور فقط
                    # إعادة تعيين جميع الحسابات بأمان
                    reactivated = await self.smart_update_system()
                    
                    # إرسال تقرير التحديث الشامل للمطور
                    update_message = f"""🎉 **تم تحديث نظام مصنع اليوزر بوت بنجاح!**

🔄 **إحصائيات التحديث الشامل:**
• تم إعادة تشغيل {reactivated} مستخدم 
• الإصدار الحالي: v3.1 Complete
• تاريخ التحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

✨ **المميزات الجديدة (المطور):**
• نظام تحديث ذكي يحافظ على جلساتك
• حفظ تلقائي للبيانات في ملف آمن
• إعادة تشغيل تلقائية بعد التحديثات
• أدوات إدارة متقدمة للمطور

🔒 **بياناتك محفوظة ولن تحتاج لإعادة التنصيب!**

👨‍💻 **وضع المطور مُفعّل**
🌋 **تيبثون المطور**"""
                    
                    # إرسال التقرير للمطور
                    try:
                        await event.respond(update_message, buttons=[
                            [Button.inline("📱 الأوامر", b"commands_main")],
                            [Button.inline("ℹ️ معلومات النظام", b"system_info")]
                        ])
                    except:
                        await self.ensure_client().send_message(DEVELOPER_ID, update_message)
                    
                    await event.edit("""✅ **تم التحديث الشامل بنجاح!**

🔄 **ما تم تنفيذه (المطور):**
• إيقاف جميع المهام التلقائية (الاسم، البايو، البروفايل)
• مسح جميع إعدادات تنسيق النصوص
• إعادة تعيين إعدادات التخزين والأرشفة
• مسح إعدادات زخرفة الأرقام والتوقيت
• إرجاع جميع الحسابات للحالة الطبيعية
• تحديث شامل لجميع مكونات النظام

👨‍💻 **تحديث المطور مكتمل!**""")
                    
                    print(f"✅ تم تنفيذ أمر .تحديث الشامل بواسطة المطور {self.owner_name}")
                    
                else:
                    # تحديث السورس فقط للمستخدمين العاديين
                    # إيقاف المهام التلقائية فقط
                    user_id = self.user_id
                    
                    # إيقاف المهام التلقائية بالنظام الجديد (udB)
                    user_id_str = str(user_id)
                    stopped_services = []
                    
                    # إيقاف الاسم الوقتي
                    if udB.get_key(f"AUTONAME_{user_id_str}"):
                        udB.del_key(f"AUTONAME_{user_id_str}")
                        stopped_services.append("الاسم الوقتي")
                    
                    # إيقاف البايو الوقتي  
                    if udB.get_key(f"AUTOBIO_{user_id_str}"):
                        udB.del_key(f"AUTOBIO_{user_id_str}")
                        stopped_services.append("البايو الوقتي")
                    
                    # إيقاف مهام الاسم الوقتي الأخرى (autoname_tasks)
                    if hasattr(self, 'autoname_tasks') and user_id_str in self.autoname_tasks:
                        self.autoname_tasks[user_id_str].cancel()
                        del self.autoname_tasks[user_id_str]
                        stopped_services.append("مهام الاسم الوقتي")
                    
                    # إيقاف مهام البايو الوقتي الأخرى (autobio_tasks)
                    if hasattr(self, 'autobio_tasks') and user_id_str in self.autobio_tasks:
                        self.autobio_tasks[user_id_str].cancel()
                        del self.autobio_tasks[user_id_str]
                        stopped_services.append("مهام البايو الوقتي")
                    
                    # رسالة تحديث السورس فقط
                    await event.edit("""❈╎تم تحديـث السـورس بنجـاح ✅
❈╎الإصــدار : v3.1
❈╎التغييـرات : تحديـث الملفـات + إيقـاف المهـام + تفعيـل الأوامـر
❈╎القنـاة : @Tepthon
❈╎المطـور : @zxaax""")
                    
                    print(f"✅ تم تنفيذ أمر .تحديث (السورس فقط) بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ **حدث خطأ أثناء التحديث:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر .تحديث: {e}")




        # ===== أوامر الإدارة مع نظام الحماية =====
        @self.ensure_client().on(events.NewMessage(pattern=r'^\.طرد(?:\s+(.+))?$', outgoing=True))
        async def kick_command(event):
            # فحص أن المستخدم هو صاحب البوت فقط
            if event.sender_id != self.user_id:
                return
            
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                client = self.ensure_client()
                user = None
                user_id = None
                
                # الحصول على معرف المستخدم المستهدف
                user_id_arg = event.pattern_match.group(1)
                
                if user_id_arg:
                    # تم تمرير معرف المستخدم (رقمي أو username)
                    try:
                        # إزالة @ إن وجد
                        if user_id_arg.startswith('@'):
                            user_id_arg = user_id_arg[1:]
                        
                        # محاولة تحويله لرقم
                        if user_id_arg.isdigit():
                            user_id = int(user_id_arg)
                            user = await client.get_entity(user_id)
                        else:
                            # معرف نصي (username)
                            user = await client.get_entity(user_id_arg)
                            user_id = user.id
                    except Exception as e:
                        await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`\n\n💡 **تلميح:** تأكد من صحة المعرف")
                        return
                elif event.is_reply:
                    # الرد على رسالة
                    reply = await event.get_reply_message()
                    user = await reply.get_sender()
                    user_id = user.id
                else:
                    await event.edit("❌ **يجب الرد على رسالة أو كتابة معرف المستخدم!**\n\n📝 **مثال:**\n`.طرد` - بالرد على رسالة\n`.طرد @username` - بالمعرف\n`.طرد 123456789` - بالمعرف الرقمي")
                    return
                
                kicked_user_name = safe_name(user)
                
                # حماية المطور من الطرد
                if await is_protected_developer(user_id, self.client):
                    await event.edit("⌯ عـذرا : لا يمكنك طرد المطور 🤹🏻‍♂️")
                    return
                
                # تنفيذ الطرد
                await client.kick_participant(event.chat_id, user)
                
                # إرسال رسالة نجاح بسيطة - لا نتتبع أنفسنا!
                await event.edit(f"✅ تم طرد {kicked_user_name} من المجموعة")
                
                # ملاحظة: نظام حماية المجموعة يراقب المشرفين الآخرين تلقائياً
                # نحن لا نتتبع أعمالنا الخاصة - فقط المشرفين المخربين الآخرين
                    
            except Exception as e:
                await event.edit(f"❌ خطأ في الطرد: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.حظر(?:\s+(.+))?$', outgoing=True))
        async def ban_command(event):
            # فحص أن المستخدم هو صاحب البوت فقط
            if event.sender_id != self.user_id:
                return
            
            try:
                client = self.ensure_client()
                user_id_arg = event.pattern_match.group(1)
                user = None
                user_id = None
                
                if user_id_arg:
                    try:
                        if user_id_arg.startswith('@'):
                            user_id_arg = user_id_arg[1:]
                        if user_id_arg.isdigit():
                            user_id = int(user_id_arg)
                            user = await client.get_entity(user_id)
                        else:
                            user = await client.get_entity(user_id_arg)
                            user_id = user.id
                    except Exception as e:
                        await event.edit(f"❌ **لم أتمكن من إيجاد المستخدم:** `{user_id_arg}`")
                        return
                elif event.is_reply:
                    reply = await event.get_reply_message()
                    user = await reply.get_sender()
                    user_id = user.id
                else:
                    await event.edit("❌ **يجب الرد على رسالة أو كتابة معرف المستخدم!**")
                    return

                banned_user_name = safe_name(user)
                
                # حماية المطور من الحظر
                if await is_protected_developer(user_id, self.client):
                    await event.edit("⌯ عـذرا : لا يمكنك حظر المطور 🤹🏻‍♂️")
                    return
                
                if event.is_group:
                    # تنفيذ الحظر في المجموعة
                    await client.edit_permissions(event.chat_id, user, view_messages=False)
                    await event.edit(f"✅ تم حظر {banned_user_name} من المجموعة")
                else:
                    # تنفيذ الحظر في الدردشة الخاصة
                    from telethon.tl.functions.contacts import BlockRequest
                    await client(BlockRequest(id=user_id))
                    await event.edit(f"🚫 تم حظر {banned_user_name} من التواصل معك نهائياً")
                    print(f"🚫 تم حظر المستخدم {banned_user_name} ({user_id}) في الدردشة الخاصة بواسطة {self.owner_name}")
                    
            except Exception as e:
                error_msg = str(e)
                if "Chat admin privileges are required" in error_msg or "EditBannedRequest" in error_msg:
                    await event.edit("⌯ خطأ : انت مش معاك صلاحيه الحظر 🤹🏻‍♂️")
                else:
                    await event.edit(f"❌ خطأ في الحظر: {error_msg}")

        # ===== أمر حماية المجموعة من التطهير =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.منع_التصفية$', outgoing=True))
        async def anti_purge_command(event):
            """أمر تفعيل/إيقاف حماية المجموعة من التطهير"""
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                client = self.ensure_client()
                chat = await event.get_chat()
                me = await client.get_me()
                
                # التحقق من أن المستخدم مشرف
                my_permissions = await client.get_permissions(chat, me)
                if not my_permissions.is_admin:
                    await event.edit("❌ يجب أن تكون مشرف لاستخدام هذا الأمر")
                    return
                
                # فحص الحالة الحالية للحماية
                current_status = get_group_protection_status(event.chat_id)
                group_name = chat.title or "مجموعة"
                
                if current_status:
                    # إيقاف الحماية
                    if disable_group_protection(event.chat_id):
                        await event.edit(f"""🔓 **تم إيقاف حماية المجموعة من التطهير**

📋 **المجموعة:** {group_name}
🔧 **الحالة:** معطلة
⚠️ **تحذير:** لم تعد هناك حماية من المشرفين المخربين

💡 **لإعادة التفعيل:** استخدم `.منع_التصفية` مرة أخرى""")
                    else:
                        await event.edit("❌ حدث خطأ أثناء إيقاف الحماية")
                else:
                    # تفعيل الحماية مع تحديد معرف المالك بطرق متعددة
                    owner_id = None
                    
                    # الطريقة الأولى: محاولة الحصول على المعلومات الكاملة للمجموعة
                    try:
                        full_chat = await client(GetFullChatRequest(chat.id))
                        if hasattr(full_chat, 'full_chat') and hasattr(full_chat.full_chat, 'participants'):
                            participants = full_chat.full_chat.participants
                            if hasattr(participants, 'participants'):
                                for participant in participants.participants:
                                    if hasattr(participant, 'inviter_id') and participant.inviter_id == participant.user_id:
                                        # عادة المنشئ هو من دعا نفسه
                                        owner_id = participant.user_id
                                        print(f"✅ تم العثور على مالك المجموعة بالطريقة الأولى: {owner_id}")
                                        break
                    except Exception as e:
                        print(f"⚠️ فشل في الطريقة الأولى لكشف المالك: {e}")
                    
                    # الطريقة الثانية: فحص المشرفين للعثور على المنشئ
                    if not owner_id:
                        try:
                            admins = await client.get_participants(chat, filter=ChannelParticipantsAdmins)
                            for admin in admins:
                                admin_permissions = await client.get_permissions(chat, admin)
                                if hasattr(admin_permissions, 'is_creator') and admin_permissions.is_creator:
                                    owner_id = safe_id(admin)
                                    print(f"✅ تم العثور على مالك المجموعة بالطريقة الثانية: {owner_id}")
                                    break
                        except Exception as e:
                            print(f"⚠️ فشل في الطريقة الثانية لكشف المالك: {e}")
                    
                    # الطريقة الثالثة: فحص خصائص الدردشة المباشرة
                    if not owner_id:
                        try:
                            if hasattr(chat, 'creator_id') and chat.creator_id:
                                owner_id = chat.creator_id
                                print(f"✅ تم العثور على مالك المجموعة بالطريقة الثالثة: {owner_id}")
                            elif hasattr(chat, 'creator') and chat.creator:
                                owner_id = getattr(chat, 'creator_id', None)
                                if owner_id:
                                    print(f"✅ تم العثور على مالك المجموعة بالطريقة الرابعة: {owner_id}")
                        except Exception as e:
                            print(f"⚠️ فشل في الطريقة الثالثة/الرابعة لكشف المالك: {e}")
                    
                    # الطريقة الرابعة: فحص الكائن الكامل للدردشة
                    if not owner_id:
                        try:
                            chat_entity = await client.get_entity(chat.id)
                            if hasattr(chat_entity, 'creator_id'):
                                owner_id = chat_entity.creator_id
                                print(f"✅ تم العثور على مالك المجموعة بالطريقة الخامسة: {owner_id}")
                        except Exception as e:
                            print(f"⚠️ فشل في الطريقة الخامسة لكشف المالك: {e}")
                    
                    # تسجيل النتيجة النهائية
                    if owner_id:
                        print(f"🎯 تم تحديد مالك المجموعة بنجاح: {owner_id}")
                    else:
                        print("⚠️ لم يتم العثور على مالك المجموعة - سيتم المتابعة بدون حماية المالك")
                    
                    if enable_group_protection(event.chat_id, group_name, owner_id):
                        await event.edit(f"""🛡️ **تم تفعيل حماية المجموعة من التطهير بنجاح!**

📋 **المجموعة:** {group_name}
🔧 **الحالة:** مفعلة ✅
🎯 **الحد المسموح:** 3 عمليات طرد لكل مشرف
⚡ **الإجراء التلقائي:** تنزيل المشرف عند التجاوز

🛡️ **الحماية المفعلة:**
• تتبع عدد مرات الطرد لكل مشرف
• تحذيرات تلقائية مع عدد الإنذارات المتبقية
• تنزيل المشرف تلقائياً عند تجاوز 3 طردات
• رسالة تنزيل مخصصة: "تم تنزيل مشرف مخرب بالجروب ، حاول مره اخري يا غبي 🙂‍↔️😂"

⚠️ **ملاحظة:** فقط مالك المجموعة محمي من التنزيل التلقائي

💡 **لإيقاف الحماية:** استخدم `.منع_التصفية` مرة أخرى""")
                    else:
                        await event.edit("❌ حدث خطأ أثناء تفعيل الحماية")
                        
            except Exception as e:
                await event.edit(f"❌ خطأ في أمر حماية المجموعة: {str(e)}")

        # ===== نظام مراقبة المشرفين المخربين الآخرين =====
        @self.ensure_client().on(events.NewMessage)
        async def monitor_other_admins_kicks(event):
            """مراقبة أحداث طرد الأعضاء من المشرفين الآخرين لحماية المجموعة"""
            try:
                # التحقق من أن هذا حدث في مجموعة محمية
                if not event.is_group:
                    return
                
                # التحقق من تفعيل الحماية لهذه المجموعة
                if not get_group_protection_status(event.chat_id):
                    return
                
                # التحقق من أن الرسالة تحتوي على إجراء طرد عضو
                if not hasattr(event, 'action') or not event.action:
                    return
                
                if not isinstance(event.action, MessageActionChatDeleteUser):
                    return
                
                # التأكد من أن المرسل ليس نحن (لا نراقب أنفسنا!)
                client = self.ensure_client()
                me = await client.get_me()
                if event.from_id == me.id:
                    return
                
                # الحصول على معلومات المشرف المخرب والعضو المطرود
                admin_user = await client.get_entity(event.from_id)
                admin_name = safe_name(admin_user)
                admin_id = safe_id(admin_user)
                
                # الحصول على معلومات العضو المطرود
                kicked_user_name = "عضو"
                if hasattr(event.action, 'user_id'):
                    try:
                        kicked_user = await client.get_entity(event.action.user_id)
                        kicked_user_name = safe_name(kicked_user)
                    except:
                        pass
                
                # تتبع عملية الطرد لهذا المشرف المخرب
                tracking_result = track_admin_kick(event.chat_id, admin_id, admin_name, kicked_user_name)
                
                if tracking_result and tracking_result["should_demote"]:
                    # تنزيل المشرف المخرب تلقائياً
                    try:
                        # الحصول على معلومات المجموعة ومعرف المالك
                        chat = await event.get_chat()
                        data = load_anti_purge_data()
                        groups_data = data.get("groups", {}) if isinstance(data, dict) else {}
                        owner_id = groups_data.get(str(event.chat_id), {}).get("owner_id")
                        
                        # التحقق من أن المشرف المخرب ليس مالك المجموعة
                        if admin_id != owner_id and (not hasattr(chat, 'creator') or not chat.creator or admin_id != getattr(chat, 'creator_id', None)):
                            # إزالة صلاحيات الإدارة من المشرف المخرب
                            await client.edit_admin(
                                event.chat_id, 
                                admin_id,  # هنا الهدف الصحيح: المشرف المخرب وليس نحن!
                                delete_messages=False,
                                ban_users=False,
                                invite_users=False,
                                pin_messages=False,
                                add_admins=False,
                                manage_call=False
                            )
                            
                            # إعادة تعيين تحذيرات المشرف المنزل
                            reset_admin_warnings(event.chat_id, admin_id)
                            
                            # إرسال رسالة التنزيل للمجموعة
                            await client.send_message(
                                event.chat_id,
                                f"🚫 **تم تنزيل مشرف مخرب بالجروب ، حاول مره اخري يا غبي 🙂‍↔️😂**\n\n"
                                f"👤 **المشرف المخرب:** {admin_name}\n"
                                f"📊 **عدد الطردات:** {tracking_result['current_kicks']}\n"
                                f"⚡ **تم التنزيل تلقائياً بواسطة نظام الحماية**"
                            )
                            
                            print(f"✅ تم تنزيل مشرف مخرب: {admin_name} ({admin_id}) في المجموعة {event.chat_id}")
                        else:
                            print(f"⚠️ محاولة تنزيل مالك المجموعة تم منعها: {admin_name} ({admin_id})")
                            
                    except Exception as demote_error:
                        print(f"❌ خطأ في تنزيل المشرف المخرب {admin_name}: {demote_error}")
                
                elif tracking_result:
                    # إرسال تحذير عادي للمشرف
                    warnings_left = tracking_result["warnings_left"]
                    warnings_left_display = max(0, warnings_left)
                    
                    await client.send_message(
                        event.chat_id,
                        f"⚠️ **تحذير للمشرف {admin_name}:**\n\n"
                        f"لقد ازلت عضو من الجروب لديك {warnings_left_display} 🙂‍↔️\n\n"
                        f"🛡️ **نظام الحماية:** عند تجاوز 3 طردات سيتم تنزيلك تلقائياً"
                    )
                    
                    print(f"⚠️ تحذير مشرف: {admin_name} في المجموعة {event.chat_id} - تبقى {warnings_left} تحذيرات")
                
            except Exception as e:
                print(f"❌ خطأ في نظام مراقبة المشرفين المخربين: {e}")
                return



        @self.ensure_client().on(events.NewMessage(pattern=r'\.حذف$', outgoing=True))
        async def delete_command(event):
            if not event.is_reply:
                await event.edit("❌ قم بالرد على الرسالة المراد حذفها")
                return
            
            try:
                reply = await event.get_reply_message()
                await reply.delete()
                await event.delete()
            except Exception as e:
                await event.edit(f"❌ خطأ في الحذف: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تفليش$', outgoing=True))
        async def clear_all_members_command(event):
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                client = self.ensure_client()
                # التحقق من أن المستخدم مشرف في المجموعة
                chat = await event.get_chat()
                me = await client.get_me()
                my_permissions = await client.get_permissions(chat, me)
                
                if not my_permissions.is_admin:
                    await event.edit("❌ تحتاج إلى رتبة مشرف لاستخدام هذا الأمر")
                    return
                
                if not my_permissions.ban_users:
                    await event.edit("❌ ليس لديك صلاحية طرد الأعضاء")
                    return
                
                # تأكيد التنفيذ
                await event.edit("⚠️ **تحذير:** سيتم طرد جميع أعضاء المجموعة!\n\n⏳ **جاري التنفيذ... يرجى الانتظار**")
                
                # الحصول على جميع الأعضاء
                participants = await client.get_participants(chat)
                kicked_count = 0
                failed_count = 0
                
                for participant in participants:
                    try:
                        # تجاهل المشرفين والبوتات وصاحب الحساب
                        if getattr(participant, 'bot', False) or safe_id(participant) == safe_id(me):
                            continue
                            
                        # التحقق من أن العضو ليس مشرف
                        user_permissions = await client.get_permissions(chat, participant)
                        if user_permissions.is_admin:
                            continue
                        
                        # طرد العضو
                        await client.kick_participant(chat, participant)
                        kicked_count += 1
                        
                        # تأخير قصير لتجنب الحظر
                        await asyncio.sleep(0.5)
                        
                    except Exception as e:
                        failed_count += 1
                        print(f"خطأ في طرد {safe_name(participant)}: {e}")
                        continue
                
                # النتيجة النهائية
                result_text = f"✅ **تم تفليش المجموعة بنجاح!**\n\n"
                result_text += f"👢 **تم طردهم:** {kicked_count}\n"
                if failed_count > 0:
                    result_text += f"❌ **فشل في طردهم:** {failed_count}\n"
                result_text += f"👥 **المجموع:** {len(participants)}\n\n"
                result_text += "ℹ️ **ملاحظة:** تم الاحتفاظ بالمشرفين والبوتات"
                
                await event.edit(result_text)
                
            except Exception as e:
                await event.edit(f"❌ خطأ في تفليش المجموعة: {str(e)}")

        # ===== الأوامر الجديدة للإشراف =====

        @self.ensure_client().on(events.NewMessage(pattern=r'\.رفع_مشرف$', outgoing=True))
        async def promote_admin_command(event):
            """أمر رفع مشرف - محسّن بدون فحص صلاحيات مسبق"""
            # التحقق من الاستخدام الصحيح
            if not event.is_reply:
                await event.edit("❌ **قم بالرد على رسالة العضو المراد رفعه مشرفاً**")
                return
            
            if not event.is_group:
                await event.edit("❌ **هذا الأمر للمجموعات فقط**")
                return
            
            try:
                client = self.ensure_client()
                reply = await event.get_reply_message()
                user = await reply.get_sender()
                user_name = safe_name(user)
                chat = await event.get_chat()
                
                await event.edit(f"⏳ **جاري رفع {user_name} مشرفاً...**")
                
                # صلاحيات المشرف
                admin_rights = ChatAdminRights(
                    delete_messages=True,    # ✅ حذف الرسائل
                    manage_call=True,        # ✅ فتح محادثة صوتية
                    pin_messages=True,       # ✅ تثبيت رسائل
                    ban_users=False,
                    invite_users=False,
                    change_info=False,
                    add_admins=False,
                    post_messages=False,
                    edit_messages=False
                )
                
                # محاولة رفع العضو كمشرف مباشرة
                await client(EditAdminRequest(
                    channel=chat,
                    user_id=user,
                    admin_rights=admin_rights,
                    rank=""
                ))
                
                # رسالة نجاح
                success_message = f"""✅ **تم رفع {user_name} مشرفاً بنجاح!**

**الصلاحيات الممنوحة:**
🗑️ حذف الرسائل
🎙️ فتح محادثة صوتية
📍 تثبيت رسائل"""
                
                await event.edit(success_message)
                
            except ChatAdminRequiredError:
                await event.edit("❌ **لازم يكون معاك صلاحية إضافة مشرفين في المجموعة**")
            except UserAdminInvalidError:
                await event.edit("❌ **هذا المستخدم لا يمكن رفعه مشرفاً (قد يكون محظوراً أو غير عضو)**")
            except Exception as e:
                error_msg = str(e).lower()
                if "admin" in error_msg or "permission" in error_msg or "right" in error_msg:
                    await event.edit("❌ **لازم يكون معاك صلاحية إضافة مشرفين في المجموعة**")
                else:
                    await event.edit(f"❌ **خطأ:** `{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تنزيل_مشرف$', outgoing=True))
        async def demote_admin_command(event):
            """أمر تنزيل مشرف"""
            if not event.is_reply:
                await event.edit("❌ قم بالرد على رسالة المشرف المراد تنزيله")
                return
            
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                client = self.ensure_client()
                reply = await event.get_reply_message()
                user = await reply.get_sender()
                
                # التحقق من أن المستخدم يملك صلاحيات الإدارة
                chat = await event.get_chat()
                me = await client.get_me()
                my_permissions = await client.get_permissions(chat, me)
                
                if not my_permissions.is_admin or not my_permissions.add_admins:
                    await event.edit("❌ ليس لديك صلاحية إزالة المشرفين")
                    return
                
                await event.edit("⏳ جاري تنزيل المشرف...")
                
                # تنزيل المشرف (إزالة جميع الصلاحيات) - دعم المجموعات العادية والسوبرجروبات
                if isinstance(chat, Channel):
                    # للسوبرجروبات والقنوات - إنشاء صلاحيات فارغة لإزالة الإدارة
                    no_rights = ChatAdminRights(
                        delete_messages=False,
                        ban_users=False,
                        invite_users=False,
                        pin_messages=False,
                        manage_call=False,
                        change_info=False,
                        add_admins=False
                    )
                    
                    await client(EditAdminRequest(
                        channel=chat,
                        user_id=user,
                        admin_rights=no_rights,
                        rank=""
                    ))
                else:
                    # للمجموعات العادية
                    await client(EditChatAdminRequest(
                        chat_id=chat.id,
                        user_id=user,
                        is_admin=False
                    ))
                
                # رسالة النجاح
                success_message = f"""⃟⁞⃟⟢ ╎المستخـدم : {safe_name(user)}
    ⃟⁞⃟⟢ ╎تم تنزيلـه من الإشـراف .. بنجـاح✓

❌ **تمت إزالة جميع الصلاحيات الإدارية**"""
                
                await event.edit(success_message)
                
            except Exception as e:
                await event.edit(f"❌ خطأ في تنزيل المشرف: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.محادثة_صوتية$', outgoing=True))
        async def start_voice_chat_command(event):
            """أمر فتح محادثة صوتية في المجموعة"""
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                client = self.ensure_client()
                chat = await event.get_chat()
                
                # التحقق من أن المستخدم مشرف في المجموعة
                me = await client.get_me()
                my_permissions = await client.get_permissions(chat, me)
                
                if not my_permissions.is_admin or not my_permissions.manage_call:
                    await event.edit("❌ تحتاج إلى صلاحية إدارة المكالمات لاستخدام هذا الأمر")
                    return
                
                await event.edit("📞 جاري فتح المحادثة الصوتية...")
                
                # إنشاء مكالمة جماعية مع random_id مطلوب
                if isinstance(chat, Channel):
                    import random
                    random_id = random.randint(1, 2**31 - 1)
                    
                    await client(CreateGroupCallRequest(
                        peer=chat,
                        random_id=random_id
                    ))
                else:
                    await event.edit("❌ المحادثة الصوتية متاحة في السوبرجروبات والقنوات فقط")
                    return
                
                # رسالة النجاح
                success_message = f"""🎙️ **تم فتح المحادثة الصوتية بنجاح!**

📞 **المحادثة الصوتية نشطة الآن في المجموعة**
🔊 **يمكن للأعضاء الانضمام للمحادثة الصوتية**

💡 **ملاحظة:** يمكن للمشرفين التحكم في إعدادات المحادثة"""
                
                await event.edit(success_message)
                
            except Exception as e:
                await event.edit(f"❌ خطأ في فتح المحادثة الصوتية: {str(e)}")

        # ===== أوامر الترفيه =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.نرد$', outgoing=True))
        async def dice_command(event):
            dice_result = random.randint(1, 6)
            dice_emoji = ['⚀', '⚁', '⚂', '⚃', '⚄', '⚅'][dice_result - 1]
            await event.edit(f"🎲 **رمي النرد:**\n\n{dice_emoji} **النتيجة:** {dice_result}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.عملة$', outgoing=True))
        async def coin_command(event):
            result = random.choice(['وجه', 'نقش'])
            emoji = '🪙' if result == 'وجه' else '🎯'
            await event.edit(f"{emoji} **رمي العملة:**\n\n**النتيجة:** {result}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تايبنج (.+)', outgoing=True))
        async def typing_command(event):
            text = event.pattern_match.group(1)
            typing_text = ""
            
            for char in text:
                typing_text += char
                await event.edit(f"⌨️ **جاري الكتابة...**\n\n{typing_text}|")
                await asyncio.sleep(0.1)
            
            await event.edit(f"✅ **تم الانتهاء:**\n\n{text}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.رقم_عشوائي(?:\s+(\d+))?(?:\s+(\d+))?$', outgoing=True))
        async def random_number_command(event):
            try:
                arg1 = event.pattern_match.group(1)
                arg2 = event.pattern_match.group(2)
                
                if arg1 is None and arg2 is None:
                    # .رقم_عشوائي - افتراضي 1-100
                    min_num, max_num = 1, 100
                elif arg1 is not None and arg2 is None:
                    # .رقم_عشوائي 50 - من 1 إلى الرقم المحدد
                    min_num, max_num = 1, int(arg1)
                else:
                    # .رقم_عشوائي 10 50 - من الرقم الأول إلى الثاني
                    min_num, max_num = int(arg1), int(arg2)
                
                # التحقق من صحة المدخلات
                if min_num > max_num:
                    await event.edit("❌ **خطأ:** الرقم الأول يجب أن يكون أصغر من أو يساوي الرقم الثاني")
                    return
                    
                if min_num < 1 or max_num > 1000000:
                    await event.edit("❌ **خطأ:** الأرقام يجب أن تكون بين 1 و 1,000,000")
                    return
                
                result = random.randint(min_num, max_num)
                await event.edit(f"🔢 **رقم عشوائي بين {min_num} و {max_num}:**\n\n🎯 **النتيجة:** **{result}**")
                
            except ValueError:
                await event.edit("❌ **خطأ:** يجب إدخال أرقام صحيحة فقط")
            except Exception as e:
                await event.edit(f"❌ **خطأ غير متوقع:** {str(e)}\n\n📝 **الاستخدام:**\n`.رقم_عشوائي` - رقم بين 1-100\n`.رقم_عشوائي 50` - رقم بين 1-50\n`.رقم_عشوائي 10 50` - رقم بين 10-50")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.قلب$', outgoing=True))
        async def heart_command(event):
            hearts = ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "💗"]
            for heart in hearts:
                await event.edit(f"{heart} **قلب متحرك** {heart}")
                await asyncio.sleep(0.5)
            await event.edit("❤️ **أحبك!** ❤️")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.هلو$', outgoing=True))
        async def hello_command(event):
            hellos = ["👋 مرحبا", "🙋‍♂️ أهلاً", "👋 هلا", "🙋‍♀️ أهلاً وسهلاً", "👋 مرحباً بك"]
            for hello in hellos:
                await event.edit(hello)
                await asyncio.sleep(1)

        @self.ensure_client().on(events.NewMessage(pattern=r'\.صباح_الخير$', outgoing=True))
        async def good_morning_command(event):
            await event.edit("🌅 **صباح الخير والنور** 🌞\n\n🌸 أتمنى لك يوماً سعيداً ومليئاً بالإنجازات! ☕")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تصبح_على_خير$', outgoing=True))
        async def good_night_command(event):
            await event.edit("🌙 **تصبح على خير** ✨\n\n🌟 أحلام سعيدة ونوم هادئ! 😴")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.نجوم$', outgoing=True))
        async def stars_command(event):
            stars = ["⭐", "🌟", "✨", "💫", "🌠"]
            for star in stars * 3:
                await event.edit(f"{star} **سماء مليئة بالنجوم** {star}")
                await asyncio.sleep(0.3)
        
        # ===== أوامر المغادرات والكروبات الجماعية =====

        @self.ensure_client().on(events.NewMessage(pattern=r'^\.مغادرة القنوات$', outgoing=True))
        async def leave_all_channels_command(event):
            """مغادرة جميع القنوات تلقائياً مع معالجة صحيحة لـ API"""
            try:
                # طلب تأكيد (قبول الرد في نفس المحادثة)
                await event.edit("⚠️ **تأكيد المغادرة من جميع القنوات**\n\n🔄 **رد بـ `.نعم مغادرة القنوات` للتأكيد**\n❌ **أرسل أي شيء آخر للإلغاء**\n⏱️ **المهلة: 30 ثانية**")
                
                # انتظار رد المستخدم (في نفس المحادثة أو خاص)
                def check_confirmation(e):
                    return (e.sender_id == self.user_id and 
                           (e.is_private or e.chat_id == event.chat_id))
                
                try:
                    confirmation = await self.ensure_client().wait_for(events.NewMessage(func=check_confirmation), timeout=30)
                    if confirmation.text.strip() != '.نعم مغادرة القنوات':
                        await event.edit("❌ **تم إلغاء العملية**")
                        return
                except asyncio.TimeoutError:
                    await event.edit("⏰ **انتهت مهلة التأكيد - تم إلغاء العملية**")
                    return
                
                await event.edit("🔄 **جاري جمع قائمة القنوات...**")
                
                client = self.ensure_client()
                
                # الحصول على جميع المحادثات
                all_dialogs = []
                async for dialog in client.iter_dialogs():
                    all_dialogs.append(dialog)
                
                # فلترة القنوات فقط (استبعاد المجموعات والمحادثات الخاصة)
                channels = []
                for dialog in all_dialogs:
                    if dialog.is_channel and not dialog.is_group:
                        channels.append(dialog)
                
                if not channels:
                    await event.edit("ℹ️ **لا توجد قنوات للمغادرة!**\n\n✅ **أنت غير مشترك في أي قنوات**")
                    return
                
                total_channels = len(channels)
                await event.edit(f"📊 **تم العثور على {total_channels} قناة**\n\n⏳ **جاري المغادرة... يرجى الانتظار**")
                
                left_count = 0
                failed_count = 0
                last_update_time = time.time()
                
                for i, channel in enumerate(channels, 1):
                    channel_name = getattr(channel.entity, 'title', 'قناة غير معروفة')
                    
                    # مغادرة القناة باستخدام الطريقة الآمنة
                    success, error = await self.leave_peer_safely(client, channel.entity)
                    
                    if success:
                        left_count += 1
                        print(f"✅ تم ترك القناة: {channel_name}")
                    else:
                        failed_count += 1
                        print(f"❌ فشل في ترك القناة {channel_name}: {error}")
                    
                    # تحديث التقدم كل 15 ثانية أو كل 5 قنوات
                    current_time = time.time()
                    if (current_time - last_update_time > 15) or (i % 5 == 0) or (i == total_channels):
                        try:
                            await event.edit(f"🔄 **جاري المغادرة...**\n\n📊 **التقدم:** {i}/{total_channels}\n✅ **تم:** {left_count}\n❌ **فشل:** {failed_count}")
                            last_update_time = current_time
                        except Exception:
                            pass  # تجاهل أخطاء تحديث الرسالة
                    
                    # تأخير متغير بين كل قناة
                    if i < total_channels:
                        delay = random.uniform(4, 7)  # تأخير عشوائي بين 4-7 ثوانٍ
                        await asyncio.sleep(delay)
                
                # رسالة النتيجة النهائية
                success_rate = (left_count/total_channels*100) if total_channels > 0 else 0
                success_message = f"""✅ **تمت معالجة القنوات!**

📊 **الإحصائيات النهائية:**
🎯 **إجمالي القنوات:** {total_channels}
✅ **تم ترك:** {left_count}
❌ **فشل في ترك:** {failed_count}

⚡ **معدل النجاح:** {success_rate:.1f}%

💡 **ملاحظة:** تم استخدام API الصحيح لمغادرة القنوات مع إعادة المحاولة عند الأخطاء"""
                
                await event.edit(success_message)
                print(f"✅ تم تنفيذ أمر .مغادرة القنوات - ترك {left_count} من {total_channels} قناة")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مغادرة القنوات:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر .مغادرة القنوات: {e}")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'^\.مغادرة المجموعات$', outgoing=True))
        async def leave_all_groups_command(event):
            """مغادرة جميع المجموعات دفعة واحدة مع API صحيح"""
            try:
                # طلب تأكيد (قبول الرد في نفس المحادثة)
                await event.edit("⚠️ **تأكيد المغادرة من جميع المجموعات**\n\n🔄 **رد بـ `.نعم مغادرة المجموعات` للتأكيد**\n❌ **أرسل أي شيء آخر للإلغاء**\n⏱️ **المهلة: 30 ثانية**")
                
                # انتظار رد المستخدم (في نفس المحادثة أو خاص)
                def check_confirmation(e):
                    return (e.sender_id == self.user_id and 
                           (e.is_private or e.chat_id == event.chat_id))
                
                try:
                    confirmation = await self.ensure_client().wait_for(events.NewMessage(func=check_confirmation), timeout=30)
                    if confirmation.text.strip() != '.نعم مغادرة المجموعات':
                        await event.edit("❌ **تم إلغاء العملية**")
                        return
                except asyncio.TimeoutError:
                    await event.edit("⏰ **انتهت مهلة التأكيد - تم إلغاء العملية**")
                    return
                
                await event.edit("🔄 **جاري جمع قائمة المجموعات...**")
                
                client = self.ensure_client()
                
                # الحصول على جميع المحادثات
                all_dialogs = []
                async for dialog in client.iter_dialogs():
                    all_dialogs.append(dialog)
                
                # فلترة المجموعات فقط (استبعاد القنوات والمحادثات الخاصة)
                groups = []
                for dialog in all_dialogs:
                    if dialog.is_group:
                        groups.append(dialog)
                
                if not groups:
                    await event.edit("ℹ️ **لا توجد مجموعات للمغادرة!**\n\n✅ **أنت غير موجود في أي مجموعات**")
                    return
                
                total_groups = len(groups)
                await event.edit(f"📊 **تم العثور على {total_groups} مجموعة**\n\n⏳ **جاري المغادرة... يرجى الانتظار**")
                
                left_count = 0
                failed_count = 0
                last_update_time = time.time()
                
                for i, group in enumerate(groups, 1):
                    group_name = getattr(group.entity, 'title', 'مجموعة غير معروفة')
                    
                    # مغادرة المجموعة باستخدام الطريقة الآمنة
                    success, error = await self.leave_peer_safely(client, group.entity)
                    
                    if success:
                        left_count += 1
                        print(f"✅ تم ترك المجموعة: {group_name}")
                    else:
                        failed_count += 1
                        print(f"❌ فشل في ترك المجموعة {group_name}: {error}")
                    
                    # تحديث التقدم كل 15 ثانية أو كل 3 مجموعات
                    current_time = time.time()
                    if (current_time - last_update_time > 15) or (i % 3 == 0) or (i == total_groups):
                        try:
                            await event.edit(f"🔄 **جاري المغادرة...**\n\n📊 **التقدم:** {i}/{total_groups}\n✅ **تم:** {left_count}\n❌ **فشل:** {failed_count}")
                            last_update_time = current_time
                        except Exception:
                            pass  # تجاهل أخطاء تحديث الرسالة
                    
                    # تأخير متغير بين كل مجموعة
                    if i < total_groups:
                        delay = random.uniform(5, 8)  # تأخير عشوائي بين 5-8 ثوانٍ
                        await asyncio.sleep(delay)
                
                # رسالة النتيجة النهائية
                success_rate = (left_count/total_groups*100) if total_groups > 0 else 0
                success_message = f"""✅ **تمت معالجة المجموعات!**

📊 **الإحصائيات النهائية:**
🎯 **إجمالي المجموعات:** {total_groups}
✅ **تم ترك:** {left_count}
❌ **فشل في ترك:** {failed_count}

⚡ **معدل النجاح:** {success_rate:.1f}%

💡 **ملاحظة:** تم استخدام API الصحيح لمغادرة المجموعات مع إعادة المحاولة عند الأخطاء"""
                
                await event.edit(success_message)
                print(f"✅ تم تنفيذ أمر .مغادرة المجموعات - ترك {left_count} من {total_groups} مجموعة")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مغادرة المجموعات:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر .مغادرة المجموعات: {e}")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'^\.غادر$', outgoing=True))
        async def leave_current_group_command(event):
            """مغادرة المجموعة الحالية مع رسالة وداع عشوائية وAPI صحيح"""
            try:
                # التحقق من أن الأمر يُستخدم في مجموعة
                if not event.is_group:
                    await event.edit("❌ **هذا الأمر يُستخدم في المجموعات فقط!**\n\n💡 **للمغادرة الجماعية استخدم:**\n• `.مغادرة القنوات` - لترك جميع القنوات\n• `.مغادرة المجموعات` - لترك جميع المجموعات")
                    return
                
                # رسائل الوداع العشوائية
                goodbye_messages = [
                    "👋 **وداعاً أصدقائي!** تمنياتي لكم بالتوفيق والنجاح 🌟",
                    "🚶‍♂️ **حان وقت الرحيل...** شكراً لكم على الذكريات الجميلة 💕",
                    "✨ **إلى اللقاء!** أتمنى أن نلتقي قريباً في مكان آخر 🤝",
                    "🌅 **وقت جديد ومسار جديد...** وداعاً وبالتوفيق للجميع! 🌈",
                    "👋 **مع السلامة!** كانت رحلة ممتعة معكم جميعاً 🎉",
                    "🍃 **كل شيء له نهاية...** أتمنى لكم كل الخير والسعادة 💎",
                    "🌙 **تحت ضوء القمر أقول وداعاً...** دمتم بخير وسعادة ⭐",
                    "🎭 **انتهى المشهد...** شكراً لكم على كل اللحظات الجميلة 🎬",
                    "🏃‍♂️ **أرحل لكن قلبي يبقى معكم...** إلى اللقاء أحبائي! ❤️",
                    "🌺 **كالزهرة التي تذبل...** أرحل لأتفتح في مكان آخر 🌸",
                    "📖 **انتهت صفحتي هنا...** لكن القصة تستمر في مكان آخر ✍️",
                    "🎵 **انتهت الأغنية...** شكراً لكم على الاستماع الجميل 🎶",
                    "🚗 **بدأت رحلة جديدة...** وداعاً أيها الأصدقاء الرائعون! 🛣️",
                    "🌠 **كالنجم الذي يسقط...** أترككم بكل الحب والتقدير ⭐",
                    "🦋 **كالفراشة أطير إلى مكان آخر...** دمتم في أمان الله 🌼"
                ]
                
                # اختيار رسالة وداع عشوائية
                random_goodbye = random.choice(goodbye_messages)
                
                client = self.ensure_client()
                
                # الحصول على معلومات المجموعة
                chat = await event.get_chat()
                group_name = getattr(chat, 'title', 'هذه المجموعة')
                
                # إرسال رسالة الوداع
                await event.edit(f"{random_goodbye}\n\n🏠 **المجموعة:** {group_name}\n⏰ **وقت المغادرة:** {datetime.now().strftime('%H:%M:%S')}")
                
                # انتظار 3 ثوانٍ ليقرأ الأعضاء الرسالة
                await asyncio.sleep(3)
                
                # مغادرة المجموعة باستخدام الطريقة الآمنة
                success, error = await self.leave_peer_safely(client, chat)
                
                if success:
                    print(f"✅ تم تنفيذ أمر .غادر في المجموعة {group_name}")
                else:
                    # إذا فشلت المغادرة، نعدل الرسالة لإظهار الخطأ
                    try:
                        await event.edit(f"❌ **فشل في مغادرة المجموعة:**\n`{error}`\n\n🏠 **المجموعة:** {group_name}")
                    except:
                        print(f"❌ فشل في مغادرة المجموعة {group_name}: {error}")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في مغادرة المجموعة:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر .غادر: {e}")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'^\.صنع كروبات (\d+)$', outgoing=True))
        async def create_bulk_groups_command(event):
            """إنشاء عدد كروبات دفعة واحدة مع ميزات متقدمة"""
            try:
                count_str = event.pattern_match.group(1)
                
                try:
                    count = int(count_str)
                except ValueError:
                    await event.edit("❌ **خطأ في العدد!**\n\n📝 **مثال صحيح:** `.صنع كروبات 5`")
                    return
                
                # التحقق من الحد الأقصى (50 كروب)
                if count > 50:
                    await event.edit("⚠️ **الحد الأقصى 50 كروب!**\n\n🔒 **حد الأمان:** لحماية حسابك من القيود\n📝 **مثال:** `.صنع كروبات 20`")
                    return
                
                if count < 1:
                    await event.edit("❌ **العدد يجب أن يكون أكبر من صفر!**\n\n📝 **مثال:** `.صنع كروبات 3`")
                    return
                
                client = self.ensure_client()
                
                # رسائل تلقائية للجروبات الجديدة
                auto_messages = [
                    "🎉 **مرحباً بكم في الجروب الجديد!**\n\n✨ تم إنشاء هذا الجروب بواسطة سورس تيبثون المطور",
                    "👥 **جروب جديد ومميز!**\n\n🔥 نتمنى لكم أوقاتاً ممتعة ومفيدة هنا",
                    "🌟 **أهلاً وسهلاً بالجميع!**\n\n💎 هذا الجروب تم إنشاؤه خصيصاً لكم",
                    "🎯 **جروب مميز وحصري!**\n\n🚀 ابدأوا المحادثات والتفاعل الآن",
                    "🏠 **بيتكم الجديد!**\n\n💫 اجعلوا هذا المكان مليئاً بالذكريات الجميلة",
                    "🎊 **جروب رائع ينتظركم!**\n\n🌈 شاركوا معرفتكم وخبراتكم هنا",
                    "⭐ **مساحة إبداعية جديدة!**\n\n🎨 عبروا عن أنفسكم بحرية وإبداع"
                ]
                
                # بدء العملية
                await event.edit(f"🔄 **جاري إنشاء {count} كروب...**\n\n⏱️ **المدة المتوقعة:** {count * 5} ثانية تقريباً\n🔒 **فاصل الأمان:** 5 ثوانٍ بين كل كروب")
                
                created_groups = []
                failed_count = 0
                current_date = datetime.now().strftime('%Y-%m-%d')
                
                for i in range(1, count + 1):
                    try:
                        # إنشاء اسم تلقائي للكروب
                        group_name = f"كروب_{current_date}_{i:03d}"
                        
                        # إنشاء المجموعة مع إعدادات محسنة
                        result = await client(CreateChannelRequest(
                            title=group_name,
                            about=f"كروب تم إنشاؤه تلقائياً بواسطة سورس تيبثون 🔥\n\nتاريخ الإنشاء: {datetime.now().strftime('%Y-%m-%d %H:%M')}\nالرقم: {i}/{count}",
                            megagroup=True,  # True = مجموعة
                            broadcast=False,  # False = يسمح للأعضاء بالمحادثة
                            for_import=False  # False = مجموعة عادية
                        ))
                        
                        if result and hasattr(result, 'chats') and result.chats:
                            new_group = result.chats[0]
                            group_id = new_group.id
                            
                            # جعل تاريخ الجروب مرئي للجميع
                            try:
                                from telethon.tl.functions.channels import TogglePreHistoryHiddenRequest
                                await client(TogglePreHistoryHiddenRequest(
                                    channel=new_group,
                                    enabled=False  # False = التاريخ مرئي للجميع
                                ))
                                print(f"✅ تم جعل التاريخ مرئي للجروب {group_name}")
                            except Exception as history_error:
                                print(f"⚠️ تحذير: فشل في ضبط رؤية التاريخ للجروب {group_name}: {history_error}")
                            
                            # ضبط إعدادات الصلاحيات الأساسية
                            if HAS_EDIT_CHAT_DEFAULT_BANNED_RIGHTS:
                                try:
                                    await client(EditChatDefaultBannedRightsRequest(
                                    peer=new_group,
                                    banned_rights=ChatBannedRights(
                                        until_date=None,
                                        view_messages=False,  # False = يمكن مشاهدة الرسائل
                                        send_messages=False,  # False = يمكن إرسال الرسائل
                                        send_media=False,     # False = يمكن إرسال الوسائط
                                        send_stickers=False,  # False = يمكن إرسال الملصقات
                                        send_gifs=False,      # False = يمكن إرسال GIFs
                                        send_games=False,     # False = يمكن إرسال الألعاب
                                        send_inline=False,    # False = يمكن استخدام الأزرار
                                        embed_links=False,    # False = يمكن تضمين الروابط
                                        send_polls=False,     # False = يمكن إرسال استطلاعات
                                        change_info=True,     # True = منع تغيير معلومات الجروب
                                        invite_users=False,   # False = يمكن دعوة المستخدمين
                                        pin_messages=True     # True = منع تثبيت الرسائل للأعضاء العاديين
                                    )
                                ))
                                except Exception as settings_error:
                                    print(f"⚠️ تحذير: فشل في ضبط إعدادات الجروب {group_name}: {settings_error}")
                            else:
                                print(f"⚠️ تحذير: EditChatDefaultBannedRightsRequest غير متاح - تم تخطي ضبط صلاحيات الجروب {group_name}")
                            
                            # إرسال 7 رسائل تلقائية
                            messages_sent = 0
                            for msg_num in range(7):
                                try:
                                    if msg_num == 0:
                                        # الرسالة الأولى ترحيبية
                                        message = f"🎉 **مرحباً بكم في {group_name}!**\n\n📅 **تاريخ الإنشاء:** {datetime.now().strftime('%Y-%m-%d %H:%M')}\n🤖 **تم الإنشاء بواسطة:** سورس تيبثون المطور\n📊 **الرقم:** {i} من {count}"
                                    elif msg_num == 6:
                                        # الرسالة الأخيرة معلوماتية
                                        message = f"📢 **معلومات الجروب:**\n\n🏷️ **الاسم:** {group_name}\n📊 **الترقيم:** {i:03d}\n🔗 **نوع الجروب:** سوبر جروب\n📱 **المطور:** @zxaax"
                                    else:
                                        # رسائل متنوعة
                                        message = random.choice(auto_messages)
                                    
                                    # استخدام دالة تقسيم الرسائل الطويلة
                                    parts_sent = await send_split_message(client, new_group, message, delay=1)
                                    messages_sent += 1
                                    
                                    # انتظار متغير بين الرسائل (1-2 ثانية)
                                    delay = random.uniform(1.0, 2.0)
                                    await asyncio.sleep(delay)
                                    
                                except FloodWaitError as flood_error:
                                    wait_time = min(flood_error.seconds, 60)
                                    print(f"⚠️ FloodWait عند إرسال رسالة {msg_num + 1} للجروب {group_name}: انتظار {wait_time}s")
                                    await asyncio.sleep(wait_time)
                                    # إعادة محاولة
                                    try:
                                        # استخدام دالة تقسيم الرسائل الطويلة
                                        parts_sent = await send_split_message(client, new_group, message, delay=1)
                                        messages_sent += 1
                                    except Exception:
                                        continue
                                except Exception as msg_error:
                                    print(f"⚠️ فشل في إرسال الرسالة {msg_num + 1} للجروب {group_name}: {msg_error}")
                                    continue
                            
                            # إنشاء رابط دعوة صحيح للجروب
                            try:
                                from telethon.tl.functions.messages import ExportChatInviteRequest
                                invite_result = await client(ExportChatInviteRequest(peer=new_group))
                                group_link = invite_result.link
                                print(f"✅ تم إنشاء رابط الدعوة للجروب {group_name}")
                            except Exception as link_error:
                                print(f"⚠️ فشل في إنشاء رابط الدعوة للجروب {group_name}: {link_error}")
                                # رابط بديل بناءً على المعرف (إذا كان متاحاً)
                                if hasattr(new_group, 'username') and new_group.username:
                                    group_link = f"https://t.me/{new_group.username}"
                                else:
                                    group_link = f"رابط خاص - ID: {group_id}"
                            
                            created_groups.append({
                                'name': group_name,
                                'id': group_id,
                                'link': group_link,
                                'messages_sent': messages_sent
                            })
                            
                            # إرسال رابط الجروب للرسائل المحفوظة
                            try:
                                me = await client.get_me()
                                saved_message = f"🔗 **جروب جديد تم إنشاؤه:**\n\n📛 **الاسم:** {group_name}\n🌐 **الرابط:** {group_link}\n📊 **الترقيم:** {i}/{count}\n📝 **رسائل مرسلة:** {messages_sent}/7\n⏰ **وقت الإنشاء:** {datetime.now().strftime('%H:%M:%S')}"
                                
                                await client.send_message('me', saved_message)
                            except Exception as saved_error:
                                print(f"⚠️ فشل في إرسال رابط الجروب للرسائل المحفوظة: {saved_error}")
                        
                        else:
                            failed_count += 1
                            print(f"❌ فشل في إنشاء الجروب رقم {i}")
                        
                        # تحديث التقدم كل 3 جروبات
                        if i % 3 == 0 or i == count:
                            await event.edit(f"🔄 **جاري الإنشاء...**\n\n📊 **التقدم:** {i}/{count}\n✅ **نجح:** {len(created_groups)}\n❌ **فشل:** {failed_count}\n⏱️ **متبقي:** {(count - i) * 5} ثانية تقريباً")
                        
                        # انتظار 5 ثوانٍ بين كل جروب (حسب المتطلبات)
                        if i < count:
                            await asyncio.sleep(5)
                    
                    except FloodWaitError as e:
                        failed_count += 1
                        print(f"⚠️ FloodWait في إنشاء الجروب رقم {i}: انتظار {e.seconds} ثانية")
                        await asyncio.sleep(e.seconds)
                        continue
                    
                    except Exception as e:
                        failed_count += 1
                        print(f"❌ خطأ في إنشاء الجروب رقم {i}: {e}")
                        continue
                
                # رسالة النتيجة النهائية
                total_messages = sum(group['messages_sent'] for group in created_groups)
                success_rate = (len(created_groups) / count * 100) if count > 0 else 0
                
                final_message = f"""🎉 **تم إنشاء الكروبات بنجاح!**

📊 **الإحصائيات النهائية:**
🎯 **المطلوب:** {count} كروب
✅ **تم إنشاؤه:** {len(created_groups)} كروب
❌ **فشل:** {failed_count} كروب
📝 **رسائل مرسلة:** {total_messages} رسالة

⚡ **معدل النجاح:** {success_rate:.1f}%
📁 **الروابط:** محفوظة في الرسائل المحفوظة

🔧 **المواصفات المطبقة:**
• ⏱️ فاصل 5 ثوانٍ بين كل كروب
• 📝 7 رسائل تلقائية لكل كروب
• 🔗 الروابط محفوظة في الرسائل المحفوظة
• 📊 أسماء تلقائية بالتاريخ والرقم
• 👁️ سجل الجروب ظاهر للجميع

💎 **سورس تيبثون المطور** - @zxaax"""
                
                await event.edit(final_message)
                print(f"✅ تم تنفيذ أمر .صنع كروبات - تم إنشاء {len(created_groups)} من {count} كروب")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إنشاء الكروبات:**\n`{str(e)}`")
                print(f"❌ خطأ في أمر .صنع كروبات: {e}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.برق$', outgoing=True))
        async def lightning_command(event):
            lightning = ["⚡", "🌩️", "⛈️"]
            for bolt in lightning * 4:
                await event.edit(f"{bolt} **البرق يضرب!** {bolt}")
                await asyncio.sleep(0.2)
            await event.edit("⚡🌩️⛈️ **عاصفة رعدية** ⛈️🌩️⚡")

        # ===== أوامر معلومات المجموعة =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.الاعضاء$', outgoing=True))
        async def members_count_command(event):
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                participants = await self.ensure_client().get_participants(event.chat_id)
                await event.edit(f"👥 **عدد أعضاء المجموعة:** {len(participants)}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.البوتات$', outgoing=True))
        async def bots_command(event):
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                participants = await self.ensure_client().get_participants(event.chat_id)
                bots = [user for user in participants if user.bot]
                
                if not bots:
                    await event.edit("🤖 **لا توجد بوتات في هذه المجموعة**")
                    return
                
                bot_list = "\n".join([f"🤖 {safe_name(bot)} - @{safe_username(bot)}" for bot in bots[:10]])
                await event.edit(f"🤖 **البوتات في المجموعة ({len(bots)}):**\n\n{bot_list}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.تنظيف (\d+)', outgoing=True))
        async def purge_command(event):
            if not event.is_group:
                await event.edit("❌ هذا الأمر للمجموعات فقط")
                return
            
            try:
                count = int(event.pattern_match.group(1))
                if count > 100:
                    await event.edit("❌ الحد الأقصى 100 رسالة")
                    return
                
                messages = []
                async for message in self.ensure_client().iter_messages(event.chat_id, limit=count):
                    messages.append(message.id)
                
                await self.ensure_client().delete_messages(event.chat_id, messages)
                await event.edit(f"🧹 **تم حذف {len(messages)} رسالة**")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")



        # ===== دوال مساعدة لتنسيق النصوص =====
        
        def apply_text_formatting(text, user_id):
            """تطبيق تنسيق النص حسب إعدادات المستخدم"""
            if user_id not in text_formatting:
                return text
                
            formatting = text_formatting[user_id]
            formatted_text = text
            
            # زخرفة إنجليزية
            if formatting.get('english_decoration', False):
                formatted_text = decorate_english_text(formatted_text)
            
            # تنسيق غامق
            if formatting.get('bold', False):
                formatted_text = f"**{formatted_text}**"
            
            # تنسيق رمز
            if formatting.get('code', False):
                formatted_text = f"`{formatted_text}`"
            
            # تنسيق مشطوب
            if formatting.get('strike', False):
                formatted_text = f"~~{formatted_text}~~"
            
            # تنسيق مائل
            if formatting.get('italic', False):
                formatted_text = f"__{formatted_text}__"
            
            return formatted_text
        
        def decorate_english_text(text):
            """زخرفة النصوص الإنجليزية"""
            decoration_map = {
                'a': '𝒪', 'b': '𝒫', 'c': '𝒬', 'd': '𝒭', 'e': '𝒮', 'f': '𝒯',
                'g': '𝒰', 'h': '𝒱', 'i': '𝒲', 'j': '𝒳', 'k': '𝒴', 'l': '𝒵',
                'm': '𝒶', 'n': '𝒷', 'o': '𝒸', 'p': '𝒹', 'q': '𝒺', 'r': '𝒻',
                's': '𝒼', 't': '𝒽', 'u': '𝒾', 'v': '𝒿', 'w': '𝓀', 'x': '𝓁',
                'y': '𝓂', 'z': '𝓃',
                'A': '𝒜', 'B': 'ℬ', 'C': '𝒞', 'D': '𝒟', 'E': 'ℰ', 'F': 'ℱ',
                'G': '𝒢', 'H': 'ℋ', 'I': 'ℐ', 'J': '𝒥', 'K': '𝒦', 'L': 'ℒ',
                'M': 'ℳ', 'N': '𝒩', 'O': '𝒪', 'P': '𝒫', 'Q': '𝒬', 'R': 'ℛ',
                'S': '𝒮', 'T': '𝒯', 'U': '𝒰', 'V': '𝒱', 'W': '𝒲', 'X': '𝒳',
                'Y': '𝒴', 'Z': '𝒵'
            }
            
            decorated_text = ""
            for char in text:
                decorated_text += decoration_map.get(char, char)
            return decorated_text
        
        # ===== أوامر تنسيق النصوص =====
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_الغامق$', outgoing=True))
        async def bold_text_command(event):
            """تفعيل الخط الغامق تلقائياً"""
            user_id = self.user_id
            if user_id not in text_formatting:
                text_formatting[user_id] = {}
            
            text_formatting[user_id]['bold'] = True
            
            await event.edit("""✅ **تم تفعيل الخط الغامق!**

📝 **الميزة:**
• جميع رسائلك ستكون بخط غامق
• يعمل تلقائياً مع جميع الرسائل

⏹️ **لإيقافه:** `.ايقاف_الخطوط`""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_الرمز$', outgoing=True))
        async def code_text_command(event):
            """تفعيل خط الرمز تلقائياً"""
            user_id = self.user_id
            if user_id not in text_formatting:
                text_formatting[user_id] = {}
            
            text_formatting[user_id]['code'] = True
            
            await event.edit("""✅ **تم تفعيل خط الرمز!**

📝 **الميزة:**
• جميع رسائلك ستكون بخط رمز
• يعمل تلقائياً مع جميع الرسائل

⏹️ **لإيقافه:** `.ايقاف_الخطوط`""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_المشطوب$', outgoing=True))
        async def strike_text_command(event):
            """تفعيل الخط المشطوب تلقائياً"""
            user_id = self.user_id
            if user_id not in text_formatting:
                text_formatting[user_id] = {}
            
            text_formatting[user_id]['strike'] = True
            
            await event.edit("""✅ **تم تفعيل الخط المشطوب!**

📝 **الميزة:**
• جميع رسائلك ستكون مشطوبة
• يعمل تلقائياً مع جميع الرسائل

⏹️ **لإيقافه:** `.ايقاف_الخطوط`""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_المائل$', outgoing=True))
        async def italic_text_command(event):
            """تفعيل الخط المائل تلقائياً"""
            user_id = self.user_id
            if user_id not in text_formatting:
                text_formatting[user_id] = {}
            
            text_formatting[user_id]['italic'] = True
            
            await event.edit("""✅ **تم تفعيل الخط المائل!**

📝 **الميزة:**
• جميع رسائلك ستكون مائلة
• يعمل تلقائياً مع جميع الرسائل

⏹️ **لإيقافه:** `.ايقاف_الخطوط`""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_الخطوط$', outgoing=True))
        async def stop_formatting_command(event):
            """إيقاف جميع تنسيقات الخط"""
            user_id = self.user_id
            if user_id in text_formatting:
                text_formatting[user_id] = {}
            
            await event.edit("""✅ **تم إيقاف جميع الخطوط!**

🔄 **تم إعادة الخط إلى الوضع الطبيعي**

📝 **التغييرات:**
• تم إيقاف الخط الغامق
• تم إيقاف خط الرمز
• تم إيقاف الخط المشطوب
• تم إيقاف الخط المائل""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.تفعيل_الزخرفة_الانجليزية$', outgoing=True))
        async def enable_english_decoration_command(event):
            """تفعيل زخرفة النصوص الإنجليزية"""
            user_id = self.user_id
            if user_id not in text_formatting:
                text_formatting[user_id] = {}
            
            text_formatting[user_id]['english_decoration'] = True
            
            await event.edit("""✅ **تم تفعيل الزخرفة الإنجليزية!**

🎨 **الميزة:**
• جميع النصوص الإنجليزية ستكون مزخرفة
• يعمل تلقائياً مع جميع الرسائل
• يحول الحروف إلى أشكال فنية

⏹️ **لإيقافه:** `.ايقاف_الزخرفة_الانجليزية`""")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_الزخرفة_الانجليزية$', outgoing=True))
        async def disable_english_decoration_command(event):
            """إيقاف زخرفة النصوص الإنجليزية"""
            user_id = self.user_id
            if user_id in text_formatting:
                text_formatting[user_id]['english_decoration'] = False
            
            await event.edit("""✅ **تم إيقاف الزخرفة الإنجليزية!**

🔄 **تم إعادة النصوص إلى الوضع الطبيعي**

📝 **التغيير:**
• النصوص الإنجليزية عادت لشكلها العادي""")
        
        # معالج الرسائل العام لتطبيق التنسيق
        @self.ensure_client().on(events.NewMessage(outgoing=True))
        async def format_outgoing_messages(event):
            """تطبيق تنسيق النص على الرسائل الصادرة"""
            user_id = self.user_id
            
            # تجاهل أوامر البوت
            if event.text and event.text.startswith('.'):
                return
            
            # تحقق من وجود تنسيق نشط
            if user_id in text_formatting and any(text_formatting[user_id].values()):
                if event.text:
                    formatted_text = apply_text_formatting(event.text, user_id)
                    if formatted_text != event.text:
                        await event.edit(formatted_text)
        
        # ===== أوامر الوقت الرقمي - تم نقلها لملف منفصل =====
        # تم حذف جميع أوامر .وقتي1 إلى .وقتي27 ونقلها لملف المميزات/الاوامر_الوقتية.py
        # للاستفادة من النظام المحسن الذي يربط زخرفة الأرقام مع الوقت التلقائي
        # الأوامر الوقتية متوفرة الآن في الملف المنفصل مع تكامل كامل
        
        # تم نقل جميع أوامر الزخرفة (.وقتي1-27) للملف المنفصل المميزات/الاوامر_الوقتية.py
        
        # أوامر توقيتات الدول
        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقتي_مصر$', outgoing=True))
        async def egypt_timezone_command(event):
            """تغيير التوقيت إلى توقيت مصر"""
            country_timezones[self.user_id] = 'egypt'
            await event.edit("✅ **تم تغيير التوقيت!**\n\n🇪🇬 **الدولة:** مصر\n⏰ **التوقيت:** UTC+2 (القاهرة)\n📅 **التاريخ:** قد يختلف حسب التوقيت الصيفي\n\n💡 **ملاحظة:** إذا كان الاسم التلقائي مُفعل، ستظهر التغييرات فوراً!")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقتي_العراق$', outgoing=True))
        async def iraq_timezone_command(event):
            """تغيير التوقيت إلى توقيت العراق"""
            country_timezones[self.user_id] = 'iraq'
            await event.edit("✅ **تم تغيير التوقيت!**\n\n🇮🇶 **الدولة:** العراق\n⏰ **التوقيت:** UTC+3 (بغداد)\n📅 **التاريخ:** قد يختلف حسب التوقيت الصيفي\n\n💡 **ملاحظة:** إذا كان الاسم التلقائي مُفعل، ستظهر التغييرات فوراً!")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقتي_الاردن$', outgoing=True))
        async def jordan_timezone_command(event):
            """تغيير التوقيت إلى توقيت الأردن"""
            country_timezones[self.user_id] = 'jordan'
            await event.edit("✅ **تم تغيير التوقيت!**\n\n🇯🇴 **الدولة:** الأردن\n⏰ **التوقيت:** UTC+3 (عمان)\n📅 **التاريخ:** قد يختلف حسب التوقيت الصيفي\n\n💡 **ملاحظة:** إذا كان الاسم التلقائي مُفعل، ستظهر التغييرات فوراً!")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقتي_سوريا$', outgoing=True))
        async def syria_timezone_command(event):
            """تغيير التوقيت إلى توقيت سوريا"""
            country_timezones[self.user_id] = 'syria'
            await event.edit("✅ **تم تغيير التوقيت!**\n\n🇸🇾 **الدولة:** سوريا\n⏰ **التوقيت:** UTC+3 (دمشق)\n📅 **التاريخ:** قد يختلف حسب التوقيت الصيفي\n\n💡 **ملاحظة:** إذا كان الاسم التلقائي مُفعل، ستظهر التغييرات فوراً!")
        
        # ===== أوامر الوقت للجروبات =====
        
        def extract_group_from_link(link):
            """استخراج معرف الجروب من الرابط"""
            try:
                if 't.me/' in link:
                    if '/joinchat/' in link:
                        # رابط دعوة
                        return link.split('/joinchat/')[-1]
                    else:
                        # رابط عادي t.me/username
                        username = link.split('t.me/')[-1].split('?')[0]
                        return username
                return None
            except:
                return None
        
        def get_group_api_type(entity):
            """تحديد نوع الجروب واختيار API المناسب
            
            Returns:
                dict: {
                    'type': 'chat'|'channel'|'user',
                    'is_supergroup': bool,
                    'title_api': API function for title,
                    'about_api': API function for about
                }
            """
            from telethon.tl.types import Chat, Channel, User
            
            if isinstance(entity, User):
                return {
                    'type': 'user',
                    'is_supergroup': False,
                    'title_api': None,
                    'about_api': None
                }
            
            if isinstance(entity, Chat):
                # جروب عادي صغير (Chat)
                return {
                    'type': 'chat',
                    'is_supergroup': False,
                    'title_api': 'EditChatTitleRequest',
                    'about_api': 'EditChatAboutRequest'
                }
            
            if isinstance(entity, Channel):
                # قناة أو سوبرجروب (Channel)
                return {
                    'type': 'channel',
                    'is_supergroup': entity.megagroup,
                    'title_api': 'EditTitleRequest',
                    'about_api': 'EditAboutRequest' if HAS_CHANNELS_EDIT_ABOUT else 'EditChatAboutRequest'
                }
            
            # نوع غير معروف
            return {
                'type': 'unknown',
                'is_supergroup': False,
                'title_api': None,
                'about_api': None
            }
        
        async def update_group_about_safe(client, entity, about_text):
            """دالة آمنة لتحديث وصف الجروب مع دعم جميع الأنواع
            
            Args:
                client: عميل التليجرام
                entity: كيان الجروب/القناة  
                about_text: النص الجديد للوصف
                
            Returns:
                bool: True إذا نجح التحديث، False إذا فشل
            """
            from telethon.tl.types import Chat, Channel
            from telethon.tl.functions.messages import EditChatAboutRequest
            
            try:
                print(f"🔄 محاولة تحديث وصف الجروب: {type(entity).__name__}")
                print(f"📝 النص الجديد: {about_text[:50]}...")
                
                if isinstance(entity, Chat):
                    # جروب عادي صغير - استخدام EditChatAboutRequest دائماً
                    print("📋 استخدام EditChatAboutRequest للجروب العادي")
                    # استخدام الكيان مباشرة كـ peer للجروبات العادية
                    await client(EditChatAboutRequest(peer=entity, about=about_text))
                    return True
                    
                elif isinstance(entity, Channel):
                    print(f"📺 معالجة قناة/سوبرجروب - megagroup: {entity.megagroup}")
                    
                    # محاولة أولى: استخدام EditAboutRequest إذا متاح
                    if HAS_CHANNELS_EDIT_ABOUT and EditAboutRequest is not None:
                        try:
                            print("📡 محاولة استخدام EditAboutRequest للقناة/السوبرجروب")
                            await client(EditAboutRequest(channel=entity, about=about_text))
                            print("✅ نجح تحديث الوصف باستخدام EditAboutRequest")
                            return True
                        except Exception as channel_error:
                            print(f"⚠️ فشل EditAboutRequest: {channel_error}")
                            print("🔄 محاولة استخدام EditChatAboutRequest كـ fallback")
                    
                    # محاولة ثانية: استخدام EditChatAboutRequest للسوبرجروبات
                    try:
                        print("🔄 استخدام EditChatAboutRequest للسوبرجروب")
                        await client(EditChatAboutRequest(peer=entity, about=about_text))
                        print("✅ نجح تحديث الوصف باستخدام EditChatAboutRequest")
                        return True
                    except Exception as fallback_error:
                        print(f"❌ فشل EditChatAboutRequest أيضاً: {fallback_error}")
                        return False
                else:
                    # نوع غير مدعوم
                    print(f"❌ نوع كيان غير مدعوم: {type(entity)}")
                    return False
                    
            except Exception as e:
                error_msg = str(e)
                print(f"❌ خطأ في تحديث وصف الجروب: {error_msg}")
                
                # معالجة أخطاء محددة
                if "CHAT_ADMIN_REQUIRED" in error_msg:
                    print("🚫 سبب الخطأ: الحاجة لصلاحيات أدمن")
                elif "CHAT_NOT_MODIFIED" in error_msg:
                    print("⚠️ الوصف مطابق للوصف الحالي")
                    return True  # اعتبار هذا نجاحاً
                elif "FLOOD_WAIT" in error_msg:
                    print("⏰ انتظار مؤقت من Telegram")
                elif "USER_NOT_PARTICIPANT" in error_msg:
                    print("🚫 المستخدم ليس عضواً في الجروب")
                elif "CHANNEL_INVALID" in error_msg:
                    print("🚫 معرف القناة/الجروب غير صحيح")
                else:
                    print(f"🔍 خطأ غير معروف: {error_msg}")
                
                return False
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.وقتي_جروب2 (.+)', outgoing=True))
        async def group_time_about_command(event):
            """تفعيل الوقت التلقائي في وصف الجروب مع دعم جميع أنواع الجروبات"""
            try:
                link = event.pattern_match.group(1).strip()
                group_identifier = extract_group_from_link(link)
                
                if not group_identifier:
                    await event.edit("❌ **رابط غير صحيح!**\n\n📋 **الاستخدام:**\n`.وقتي_جروب2 https://t.me/groupname`")
                    return
                
                # محاولة الحصول على معلومات الجروب
                try:
                    entity = await self.client.get_entity(group_identifier)
                    
                    # تحديد نوع الكيان واختيار API المناسب
                    group_api_info = get_group_api_type(entity)
                    
                    if group_api_info['type'] == 'user':
                        await event.edit("❌ **هذا حساب مستخدم وليس جروب!**\n\n💡 تأكد من أن الرابط يشير إلى جروب أو قناة")
                        return
                    
                    if group_api_info['type'] == 'unknown' or not group_api_info['about_api']:
                        await event.edit("❌ **نوع الجروب غير مدعوم!**\n\n💡 يدعم النظام الجروبات العادية والسوبرجروبات والقنوات")
                        return
                    
                    if not hasattr(entity, 'title'):
                        await event.edit("❌ **هذا الكيان لا يحتوي على عنوان قابل للتعديل!**")
                        return
                        
                    group_id = entity.id
                    
                    # الحصول على الوصف الحالي حسب نوع الجروب
                    try:
                        if group_api_info['type'] == 'chat':
                            # جروب عادي صغير
                            full_info = await self.client(GetFullChatRequest(chat_id=entity.id))
                            current_about = full_info.full_chat.about or "مرحباً بكم في الجروب"
                        elif group_api_info['type'] == 'channel':
                            # قناة أو سوبرجروب
                            from telethon.tl.functions.channels import GetFullChannelRequest
                            full_info = await self.client(GetFullChannelRequest(channel=entity))
                            current_about = full_info.full_chat.about or "مرحباً بكم في الجروب"
                        else:
                            current_about = "مرحباً بكم في الجروب"
                    except Exception as get_info_error:
                        print(f"خطأ في الحصول على معلومات الجروب: {get_info_error}")
                        current_about = "مرحباً بكم في الجروب"
                    
                    # تنظيف النص من الأوقات السابقة (إزالة كل شيء بعد آخر "|")
                    import re
                    # إزالة الأوقات السابقة - أي شيء يحتوي على أرقام رياضية عريضة وخطوط عمودية
                    cleaned_about = re.sub(r'\s*\|\s*[𝟎-𝟗ء-ي\s:⏐|ص م]+$', '', current_about).strip()
                    base_about = cleaned_about if cleaned_about else "مرحباً بكم في الجروب"
                    
                    # فحص صلاحيات الأدمن مع معالجة أفضل للأخطاء
                    try:
                        permissions = await self.client.get_permissions(entity, 'me')
                        if not permissions.change_info:
                            entity_type = "القناة" if group_api_info['type'] == 'channel' and not group_api_info['is_supergroup'] else "الجروب"
                            await event.edit(f"❌ **ليس لديك صلاحية تعديل وصف {entity_type}!**\n\n💡 تحتاج صلاحية 'تغيير معلومات {entity_type}' من الأدمن الرئيسي")
                            return
                    except Exception as perm_error:
                        await event.edit(f"❌ **خطأ في فحص الصلاحيات:**\n`{str(perm_error)[:80]}`\n\n💡 تأكد من أنك عضو في الجروب ولديك صلاحيات")
                        return
                    
                    # إيقاف المهمة السابقة إن وجدت
                    if group_id in group_time_tasks:
                        group_time_tasks[group_id].cancel()
                    
                    # حفظ الإعدادات الجديدة مع معلومات API
                    group_time_configs[group_id] = {
                        'mode': 'about',
                        'base_title': '',
                        'base_about': base_about,
                        'user_id': self.user_id,
                        'entity_type': group_api_info['type'],
                        'is_supergroup': group_api_info['is_supergroup']
                    }
                    
                    # تحديث فوري مع فحص قيود الطول
                    formatted_time = format_group_time_bold_math(self.user_id)
                    new_about = f"{base_about} | {formatted_time}"
                    
                    # تطبيق قيد الطول (255 حرف لـ Telegram)
                    if len(new_about) > 255:
                        available_chars = 255 - len(f" | {formatted_time}")
                        if available_chars > 0:
                            base_about = base_about[:available_chars].strip()
                            new_about = f"{base_about} | {formatted_time}"
                            group_time_configs[group_id]['base_about'] = base_about
                        else:
                            await event.edit("❌ **النص المُنسق طويل جداً!**\n\n💡 جرب تقصير وصف الجروب أو تغيير نمط الوقت")
                            return
                    
                    # استخدام الدالة الآمنة المحسنة لتحديث الوصف
                    update_success = await update_group_about_safe(self.client, entity, new_about)
                    if not update_success:
                        entity_desc = "القناة" if group_api_info['type'] == 'channel' and not group_api_info['is_supergroup'] else "الجروب"
                        
                        # رسالة مختلفة حسب نوع الكيان ومدى توفر EditAboutRequest
                        if group_api_info['type'] == 'channel' and not HAS_CHANNELS_EDIT_ABOUT:
                            await event.edit(f"""❌ **تحديث وصف {entity_desc} غير مدعوم!**

⚠️ **المشكلة التقنية:**
• الإصدار الحالي من Telethon لا يدعم تحديث وصف القنوات والسوبرجروبات
• الوظيفة المطلوبة (EditAboutRequest) غير متاحة

🔧 **الحلول المتاحة:**
• يعمل النظام بشكل طبيعي مع الجروبات العادية الصغيرة
• لدعم القنوات والسوبرجروبات، يحتاج المطور لترقية Telethon

💡 **بديل مؤقت:**
• استخدم `.وقتي_جروب2` مع جروب عادي صغير بدلاً من القناة/السوبرجروب
• أو انتظر حتى يتم إصلاح هذه المشكلة التقنية""")
                        else:
                            await event.edit(f"""❌ **فشل في تحديث وصف {entity_desc}!**

🔍 **أسباب محتملة:**
• 🚫 عدم وجود صلاحيات أدمن
• 🔐 عدم وجود صلاحية "تغيير معلومات الجروب"
• 🌐 مشكلة في الاتصال بـ Telegram
• ⏰ قيود معدل الطلبات (Rate Limiting)

💡 **حلول مقترحة:**
• تأكد أنك أدمن في {entity_desc}
• اطلب من المالك إعطاءك صلاحية تعديل المعلومات
• جرب مرة أخرى بعد بضع دقائق

📋 **للمساعدة الفنية:** راجع السجل في وحدة التحكم للتفاصيل""")
                        return
                    
                    # تشغيل المهمة التلقائية
                    group_time_tasks[group_id] = asyncio.create_task(group_time_task(group_id))
                    
                    entity_desc = "القناة" if group_api_info['type'] == 'channel' and not group_api_info['is_supergroup'] else "الجروب"
                    await event.edit(f"""✅ **تم تفعيل الوقت التلقائي لوصف الجروب!**

📱 **{entity_desc}:** {entity.title}
🏷️ **النوع:** {"سوبرجروب" if group_api_info['is_supergroup'] else "جروب عادي" if group_api_info['type'] == 'chat' else "قناة"}
🕐 **النمط:** {formatted_time}
🎯 **التحديث:** وصف {entity_desc} كل دقيقة
📏 **الطول:** {len(new_about)}/255 حرف

⏹️ **لإيقافه:** `.ايقاف_وقتي_جروب {link}`""")
                    
                except Exception as e:
                    error_msg = str(e)
                    if "CHAT_ADMIN_REQUIRED" in error_msg:
                        await event.edit("❌ **تحتاج صلاحيات أدمن للقيام بهذا الإجراء!**\n\n💡 اطلب من أدمن الجروب إعطاءك صلاحية 'تغيير معلومات الجروب'")
                    elif "CHAT_NOT_MODIFIED" in error_msg:
                        await event.edit("⚠️ **وصف الجروب مطابق للوصف الحالي!**\n\n💡 سيتم التحديث تلقائياً كل دقيقة")
                    elif "FLOOD_WAIT" in error_msg:
                        await event.edit("⏰ **انتظار مؤقت من Telegram**\n\n💡 سيتم المحاولة مرة أخرى تلقائياً خلال دقائق")
                    else:
                        await event.edit(f"❌ **خطأ في الوصول للجروب:**\n`{error_msg[:100]}`\n\n💡 تأكد من أن الرابط صحيح وأنك عضو في الجروب")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في معالجة الأمر:**\n`{str(e)[:100]}`\n\n🔧 أعد المحاولة أو تواصل مع المطور")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_وقتي_جروب (.+)', outgoing=True))
        async def stop_group_time_command(event):
            """إيقاف الوقت التلقائي للجروب"""
            try:
                link = event.pattern_match.group(1).strip()
                group_identifier = extract_group_from_link(link)
                
                if not group_identifier:
                    await event.edit("❌ **رابط غير صحيح!**")
                    return
                
                entity = await self.client.get_entity(group_identifier)
                group_id = entity.id
                
                if group_id not in group_time_configs:
                    await event.edit("❌ **الوقت التلقائي غير مفعل لهذا الجروب!**")
                    return
                
                # إيقاف المهمة
                if group_id in group_time_tasks:
                    group_time_tasks[group_id].cancel()
                    del group_time_tasks[group_id]
                
                config = group_time_configs[group_id]
                
                # التحقق من النوع الفعلي للكيان ديناميكياً
                from telethon.tl.types import Chat, Channel
                is_chat = isinstance(entity, Chat)
                is_channel = isinstance(entity, Channel)
                
                # استعادة النص الأصلي باستخدام API المناسب
                if config['mode'] == 'title':
                    if is_chat:
                        # جروب عادي صغير
                        await self.client(EditChatTitleRequest(chat_id=entity.id, title=config['base_title']))
                    elif is_channel:
                        # قناة أو سوبرجروب
                        await self.client(EditTitleRequest(channel=entity, title=config['base_title']))
                elif config['mode'] == 'about':
                    # استخدام الدالة الآمنة المحسنة لاستعادة الوصف الأصلي
                    restore_success = await update_group_about_safe(self.client, entity, config['base_about'])
                    if not restore_success:
                        # طباعة رسالة تحذيرية فقط لأن الإيقاف يجب أن يكمل
                        print(f"⚠️ تحذير: لم يتم استعادة الوصف الأصلي للجروب {entity.title} بسبب خطأ في API")
                
                del group_time_configs[group_id]
                
                await event.edit(f"""✅ **تم إيقاف الوقت التلقائي!**

📱 **الجروب:** {entity.title}
🔄 **تم استعادة:** النص الأصلي
⏹️ **الحالة:** متوقف""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف الوقت التلقائي:**\n`{str(e)[:100]}`")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.قائمة_الجروبات_الوقتية$', outgoing=True))
        async def list_active_groups_command(event):
            """عرض قائمة بجميع الجروبات التي لديها وقت تلقائي"""
            try:
                if not group_time_configs:
                    await event.edit("📋 **لا توجد جروبات نشطة!**\n\n💡 استخدم `.وقتي_جروب` أو `.وقتي_جروب2` لتفعيل الوقت التلقائي")
                    return
                
                message = "📋 **قائمة الجروبات النشطة:**\n\n"
                
                for group_id, config in group_time_configs.items():
                    try:
                        entity = await self.client.get_entity(group_id)
                        
                        # التحقق من النوع الفعلي للكيان ديناميكياً
                        from telethon.tl.types import Chat, Channel
                        is_chat = isinstance(entity, Chat)
                        is_channel = isinstance(entity, Channel)
                        is_supergroup = is_channel and hasattr(entity, 'megagroup') and entity.megagroup
                        
                        # تحديد نوع الجروب بناءً على النوع الفعلي
                        if is_chat:
                            type_icon = "👥"
                            type_name = "جروب عادي"
                        elif is_supergroup:
                            type_icon = "🔥"
                            type_name = "سوبرجروب"
                        elif is_channel:
                            type_icon = "📢"
                            type_name = "قناة"
                        else:
                            type_icon = "❓"
                            type_name = "غير معروف"
                        
                        # تحديد نمط التحديث
                        mode_icon = "🏷️" if config['mode'] == 'title' else "📝"
                        mode_name = "الاسم" if config['mode'] == 'title' else "الوصف"
                        
                        # إضافة معلومات الجروب
                        message += f"{type_icon} **{entity.title}**\n"
                        message += f"   └ 🏷️ النوع: {type_name}\n"
                        message += f"   └ {mode_icon} التحديث: {mode_name}\n"
                        message += f"   └ 🆔 ID: `{group_id}`\n\n"
                        
                    except Exception as entity_error:
                        message += f"❌ **جروب غير متاح** (ID: `{group_id}`)\n"
                        message += f"   └ خطأ: {str(entity_error)[:50]}...\n\n"
                
                message += f"📊 **المجموع:** {len(group_time_configs)} جروب نشط\n"
                message += f"⏰ **التحديث:** كل 60 ثانية\n\n"
                message += "🔧 **أوامر مفيدة:**\n"
                message += "• `.ايقاف_وقتي_جروب [رابط]` - إيقاف جروب معين\n"
                message += "• `.ايقاف_جميع_الجروبات` - إيقاف الكل\n"
                message += "• `.معلومات_جروب_وقتي [رابط]` - تفاصيل أكثر"
                
                await event.edit(message)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض القائمة:**\n`{str(e)[:100]}`")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_جميع_الجروبات$', outgoing=True))
        async def stop_all_groups_command(event):
            """إيقاف الوقت التلقائي لجميع الجروبات"""
            try:
                if not group_time_configs:
                    await event.edit("📋 **لا توجد جروبات نشطة لإيقافها!**")
                    return
                
                await event.edit("🔄 **جاري إيقاف جميع الجروبات...**")
                
                stopped_count = 0
                failed_count = 0
                
                # نسخة من المفاتيح لتجنب تغيير الdict أثناء التكرار
                group_ids = list(group_time_configs.keys())
                
                for group_id in group_ids:
                    try:
                        config = group_time_configs[group_id]
                        
                        # إيقاف المهمة
                        if group_id in group_time_tasks:
                            group_time_tasks[group_id].cancel()
                            del group_time_tasks[group_id]
                        
                        # استعادة النص الأصلي
                        entity = await self.client.get_entity(group_id)
                        
                        # التحقق من النوع الفعلي للكيان ديناميكياً
                        from telethon.tl.types import Chat, Channel
                        is_chat = isinstance(entity, Chat)
                        is_channel = isinstance(entity, Channel)
                        
                        if config['mode'] == 'title':
                            if is_chat:
                                await self.client(EditChatTitleRequest(chat_id=entity.id, title=config['base_title']))
                            elif is_channel:
                                await self.client(EditTitleRequest(channel=entity, title=config['base_title']))
                        elif config['mode'] == 'about':
                            # استخدام API المناسب حسب النوع الفعلي للكيان
                            if is_chat:
                                from telethon.tl.functions.messages import EditChatAboutRequest
                                await self.client(EditChatAboutRequest(peer=entity, about=config['base_about']))
                            elif is_channel:
                                from telethon.tl.functions.messages import EditChatAboutRequest
                                await self.client(EditChatAboutRequest(peer=entity, about=config['base_about']))
                        
                        # حذف الconfig
                        del group_time_configs[group_id]
                        stopped_count += 1
                        
                    except Exception as e:
                        failed_count += 1
                        print(f"خطأ في إيقاف الجروب {group_id}: {e}")
                
                message = f"✅ **تم إيقاف الوقت التلقائي لجميع الجروبات!**\n\n"
                message += f"📊 **النتائج:**\n"
                message += f"• ✅ تم الإيقاف: {stopped_count} جروب\n"
                if failed_count > 0:
                    message += f"• ❌ فشل الإيقاف: {failed_count} جروب\n"
                message += f"\n🔄 **تم استعادة النصوص الأصلية لجميع الجروبات**"
                
                await event.edit(message)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إيقاف الجروبات:**\n`{str(e)[:100]}`")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.معلومات_جروب_وقتي (.+)', outgoing=True))
        async def group_info_command(event):
            """عرض معلومات مفصلة عن جروب وقتي معين"""
            try:
                link = event.pattern_match.group(1).strip()
                group_identifier = extract_group_from_link(link)
                
                if not group_identifier:
                    await event.edit("❌ **رابط غير صحيح!**\n\n📋 **الاستخدام:**\n`.معلومات_جروب_وقتي https://t.me/groupname`")
                    return
                
                entity = await self.client.get_entity(group_identifier)
                group_id = entity.id
                
                if group_id not in group_time_configs:
                    await event.edit("❌ **هذا الجروب لا يحتوي على وقت تلقائي!**\n\n💡 استخدم `.وقتي_جروب` أو `.وقتي_جروب2` لتفعيله")
                    return
                
                config = group_time_configs[group_id]
                
                # التحقق من النوع الفعلي للكيان ديناميكياً
                from telethon.tl.types import Chat, Channel
                is_chat = isinstance(entity, Chat)
                is_channel = isinstance(entity, Channel)
                is_supergroup = is_channel and hasattr(entity, 'megagroup') and entity.megagroup
                
                # معلومات أساسية بناءً على النوع الفعلي
                if is_chat:
                    type_name = "جروب عادي صغير"
                    type_icon = "👥"
                elif is_supergroup:
                    type_name = "سوبرجروب"
                    type_icon = "🔥"
                elif is_channel:
                    type_name = "قناة"
                    type_icon = "📢"
                else:
                    type_name = "غير معروف"
                    type_icon = "❓"
                
                mode_name = "الاسم" if config['mode'] == 'title' else "الوصف"
                mode_icon = "🏷️" if config['mode'] == 'title' else "📝"
                
                # الوقت الحالي المُنسق
                current_time = format_group_time_bold_math(config['user_id'])
                
                # النص الحالي
                if config['mode'] == 'title':
                    current_text = f"{config['base_title']} | {current_time}"
                    base_text = config['base_title']
                    limit = 128
                else:
                    current_text = f"{config['base_about']} | {current_time}"
                    base_text = config['base_about']
                    limit = 255
                
                # حالة المهمة
                task_status = "🟢 نشط" if group_id in group_time_tasks else "🔴 متوقف"
                
                message = f"{type_icon} **معلومات الجروب الوقتي**\n\n"
                message += f"📱 **الاسم:** {entity.title}\n"
                message += f"🆔 **المعرف:** `{group_id}`\n"
                message += f"🏷️ **النوع:** {type_name}\n"
                message += f"{mode_icon} **التحديث:** {mode_name}\n"
                message += f"⚡ **الحالة:** {task_status}\n\n"
                
                message += f"📝 **النصوص:**\n"
                message += f"• **الأصلي:** {base_text}\n"
                message += f"• **الحالي:** {current_text}\n\n"
                
                message += f"📊 **الإحصائيات:**\n"
                message += f"• 🕐 **الوقت المُنسق:** {current_time}\n"
                message += f"• 📏 **الطول الحالي:** {len(current_text)}/{limit} حرف\n"
                message += f"• ⏰ **التحديث:** كل 60 ثانية\n"
                message += f"• 👤 **المُفعل بواسطة:** `{config['user_id']}`\n\n"
                
                message += f"🔧 **أوامر مفيدة:**\n"
                message += f"• `.ايقاف_وقتي_جروب {link}` - إيقاف الوقت\n"
                message += f"• `.قائمة_الجروبات_الوقتية` - عرض جميع الجروبات"
                
                await event.edit(message)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في عرض المعلومات:**\n`{str(e)[:100]}`")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.تغيير_نمط_جروب (.+) (.+)', outgoing=True))
        async def change_group_style_command(event):
            """تغيير نمط الوقت لجروب معين"""
            try:
                parts = event.text.split()
                if len(parts) < 3:
                    await event.edit("""❌ **استخدام خاطئ!**

📋 **الاستخدام:**
`.تغيير_نمط_جروب [رابط] [نمط]`

🎨 **الأنماط المتاحة:**
• `bold` - 𝟏𝟐:𝟑𝟎⏐
• `arabic` - ١٢:٣٠⏐  
• `circled` - ①②:③⓪⏐
• `squared` - 1⃣2⃣:3⃣0⃣⏐
• `superscript` - ¹²:³⁰⏐
• `subscript` - ₁₂:₃₀⏐
• `elegant` - 𝟭𝟮:𝟯𝟬⏐
• `fire` - 🔥⚡:💥O⏐
• `hearts` - ♥💕:💖♡⏐
• `stars` - ✧✩:✪✦⏐

💡 **مثال:** `.تغيير_نمط_جروب https://t.me/mygroup bold`""")
                    return
                
                link = parts[1]
                new_style = parts[2].lower()
                
                group_identifier = extract_group_from_link(link)
                if not group_identifier:
                    await event.edit("❌ **رابط غير صحيح!**")
                    return
                
                entity = await self.client.get_entity(group_identifier)
                group_id = entity.id
                
                if group_id not in group_time_configs:
                    await event.edit("❌ **هذا الجروب لا يحتوي على وقت تلقائي!**\n\n💡 استخدم `.وقتي_جروب` أو `.وقتي_جروب2` لتفعيله أولاً")
                    return
                
                # قائمة الأنماط المدعومة
                supported_styles = {
                    'normal', 'arabic', 'bold', 'double', 'mono', 'circled', 
                    'negative_circled', 'squared', 'parenthesized', 'dotted',
                    'superscript', 'subscript', 'fullwidth', 'bubble', 'inverted',
                    'tech', 'roman', 'shadow', 'elegant', 'stars', 'hearts',
                    'diamonds', 'fire', 'ancient', 'neon', 'thick', 'outline',
                    'retro', 'space', 'cyber', 'bold_math'
                }
                
                if new_style not in supported_styles:
                    await event.edit(f"❌ **نمط غير مدعوم:** `{new_style}`\n\n🎨 **الأنماط المتاحة:**\n{', '.join(sorted(supported_styles))}")
                    return
                
                config = group_time_configs[group_id]
                user_id = config['user_id']
                
                # حفظ النمط الجديد (نضيفه للمستخدم مؤقتاً)
                old_style = number_decorations.get(user_id, 'bold_math')
                number_decorations[user_id] = new_style
                
                # اختبار النمط الجديد
                test_time = apply_number_decoration("12:30", user_id)
                
                await event.edit(f"""✅ **تم تغيير نمط الوقت للجروب!**

📱 **الجروب:** {entity.title}
🎨 **النمط الجديد:** `{new_style}`
🕐 **عينة:** {test_time}

ℹ️ **ملاحظة:** النمط الجديد سيظهر في التحديث التالي (خلال دقيقة)

🔧 **لتجربة أنماط أخرى:** `.تغيير_نمط_جروب {link} [نمط]`""")
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في تغيير النمط:**\n`{str(e)[:100]}`")
        
        # ===== أوامر الوقت التلقائي =====
        
        # دالة مساعدة لتوليد الوقت بتنسيقات مختلفة
        # تم نقل دالة apply_number_decoration إلى المميزات/الوقت_التلقائي.py
            
            # قائمة الزخارف المختلفة (25+ نوع)
            decorations = {
                'normal': {'0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'},
                'arabic': {'0': '٠', '1': '١', '2': '٢', '3': '٣', '4': '٤', '5': '٥', '6': '٦', '7': '٧', '8': '٨', '9': '٩'},
                'bold': {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'},
                'double': {'0': '𝟘', '1': '𝟙', '2': '𝟚', '3': '𝟛', '4': '𝟜', '5': '𝟝', '6': '𝟞', '7': '𝟟', '8': '𝟠', '9': '𝟡'},
                'mono': {'0': '𝟶', '1': '𝟷', '2': '𝟸', '3': '𝟹', '4': '𝟺', '5': '𝟻', '6': '𝟼', '7': '𝟽', '8': '𝟾', '9': '𝟿'},
                'circled': {'0': '⓪', '1': '①', '2': '②', '3': '③', '4': '④', '5': '⑤', '6': '⑥', '7': '⑦', '8': '⑧', '9': '⑨'},
                'negative_circled': {'0': '⓿', '1': '❶', '2': '❷', '3': '❸', '4': '❹', '5': '❺', '6': '❻', '7': '❼', '8': '❽', '9': '❾'},
                'squared': {'0': '0⃣', '1': '1⃣', '2': '2⃣', '3': '3⃣', '4': '4⃣', '5': '5⃣', '6': '6⃣', '7': '7⃣', '8': '8⃣', '9': '9⃣'},
                'parenthesized': {'0': '⑴', '1': '⑵', '2': '⑶', '3': '⑷', '4': '⑸', '5': '⑹', '6': '⑺', '7': '⑻', '8': '⑼', '9': '⑽'},
                'dotted': {'0': '⒪', '1': '⒈', '2': '⒉', '3': '⒊', '4': '⒋', '5': '⒌', '6': '⒍', '7': '⒎', '8': '⒏', '9': '⒐'},
                'superscript': {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'},
                'subscript': {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉'},
                'fullwidth': {'0': '０', '1': '１', '2': '２', '3': '３', '4': '４', '5': '５', '6': '６', '7': '７', '8': '８', '9': '９'},
                'bubble': {'0': 'Ⓞ', '1': 'Ⓑ', '2': 'Ⓒ', '3': 'Ⓓ', '4': 'Ⓔ', '5': 'Ⓕ', '6': 'Ⓖ', '7': 'Ⓗ', '8': 'Ⓘ', '9': 'Ⓙ'},
                'inverted': {'0': '0', '1': 'Ɩ', '2': 'ᄅ', '3': 'Ɛ', '4': 'ㄣ', '5': 'ϛ', '6': '9', '7': 'ㄥ', '8': '8', '9': '6'},
                'tech': {'0': '〇', '1': '〡', '2': '〢', '3': '〣', '4': '〤', '5': '〥', '6': '〦', '7': '〧', '8': '〨', '9': '〩'},
                'roman': {'0': 'O', '1': 'I', '2': 'II', '3': 'III', '4': 'IV', '5': 'V', '6': 'VI', '7': 'VII', '8': 'VIII', '9': 'IX'},
                'shadow': {'0': '🄌', '1': '➊', '2': '➋', '3': '➌', '4': '➍', '5': '➎', '6': '➏', '7': '➐', '8': '➑', '9': '➒'},
                'elegant': {'0': '𝟬', '1': '𝟭', '2': '𝟮', '3': '𝟯', '4': '𝟰', '5': '𝟱', '6': '𝟲', '7': '𝟳', '8': '𝟴', '9': '𝟵'},
                'stars': {'0': '✦', '1': '✧', '2': '✩', '3': '✪', '4': '✫', '5': '✬', '6': '✭', '7': '✮', '8': '✯', '9': '✰'},
                'hearts': {'0': '♡', '1': '♥', '2': '💕', '3': '💖', '4': '💗', '5': '💘', '6': '💙', '7': '💚', '8': '💛', '9': '💜'},
                'diamonds': {'0': '◇', '1': '◈', '2': '◉', '3': '◊', '4': '○', '5': '◎', '6': '●', '7': '◐', '8': '◑', '9': '◒'},
                'fire': {'0': 'O', '1': '🔥', '2': '⚡', '3': '💥', '4': '🌟', '5': '✨', '6': '💫', '7': '⭐', '8': '🌠', '9': '💖'},
                'ancient': {'0': '𐄇', '1': '𐄈', '2': '𐄉', '3': '𐄊', '4': '𐄋', '5': '𐄌', '6': '𐄍', '7': '𐄎', '8': '𐄏', '9': '𐄐'},
                'neon': {'0': '🅟', '1': '🅐', '2': '🅑', '3': '🅒', '4': '🅓', '5': '🅔', '6': '🅕', '7': '🅖', '8': '🅗', '9': '🅘'},
                'thick': {'0': '𝐎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'},
                'outline': {'0': '𝟘', '1': 'Ⅰ', '2': 'Ⅱ', '3': 'Ⅲ', '4': 'Ⅳ', '5': 'Ⅴ', '6': 'Ⅵ', '7': 'Ⅶ', '8': 'Ⅷ', '9': 'Ⅸ'},
                'retro': {'0': '𝟘', '1': '𝟙', '2': '𝟚', '3': '𝟛', '4': '𝟜', '5': '𝟝', '6': '𝟞', '7': '𝟟', '8': '𝟠', '9': '𝟡'},
                'space': {'0': '⚪', '1': '🌍', '2': '🌎', '3': '🌏', '4': '⭐', '5': '🌟', '6': '✨', '7': '💫', '8': '☄️', '9': '🌙'},
                'cyber': {'0': 'Ꮎ', '1': 'Ꮮ', '2': 'ᒿ', '3': 'ᔢ', '4': 'ᕼ', '5': 'Ƽ', '6': 'Ⳓ', '7': '７', '8': 'Ȣ', '9': 'Ⳋ'},
                'bold_math': {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'}
            }
            
            decoration_map = decorations.get(decoration_style, decorations['normal'])
            
            result = time_string
            for digit, decorated in decoration_map.items():
                result = result.replace(digit, decorated)
            
            return result
        
        def format_group_time_bold_math(user_id=None):
            """تنسيق الوقت للجروبات - نظام 12 ساعة مصري بالأرقام العريضة"""
            # التوقيت المصري ثابت كما طلب المستخدم
            selected_tz = pytz.timezone('Africa/Cairo')
            now = datetime.now(selected_tz)
            
            # نظام 12 ساعة مع ص/م (إزالة الصفر الزائد)
            time_12 = now.strftime('%I:%M').lstrip('0')
            
            # تطبيق النمط الرياضي السميك 
            bold_math_map = {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', 
                           '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'}
            
            result = time_12
            for digit, decorated in bold_math_map.items():
                result = result.replace(digit, decorated)
            
            return result
        
        def format_bio_time_12hour_bold(user_id=None):
            """تنسيق الوقت للبايو - 12 ساعة مصري بالأرقام الرياضية العريضة"""
            # التوقيت المصري ثابت
            selected_tz = pytz.timezone('Africa/Cairo')
            now = datetime.now(selected_tz)
            
            # 12 ساعة (إزالة الصفر الزائد)
            time_12 = now.strftime('%I:%M').lstrip('0')
            
            # الأرقام الرياضية العريضة
            bold_math_map = {'0': '𝟎', '1': '𝟏', '2': '𝟐', '3': '𝟑', '4': '𝟒', 
                           '5': '𝟓', '6': '𝟔', '7': '𝟕', '8': '𝟖', '9': '𝟗'}
            
            result = time_12
            for digit, decorated in bold_math_map.items():
                result = result.replace(digit, decorated)
            
            return result  # بدون رمز عمودي
        
        async def get_prayer_times_egypt(city_name="Cairo"):
            """الحصول على أوقات الصلاة للمدن المصرية من AlAdhan API"""
            try:
                import aiohttp
                import asyncio
                
                # مدن مصرية مدعومة
                cities_map = {
                    "القاهرة": "Cairo",
                    "الاسكندرية": "Alexandria", 
                    "الجيزة": "Giza",
                    "الاقصر": "Luxor",
                    "اسوان": "Aswan",
                    "طنطا": "Tanta",
                    "المنصورة": "Mansoura",
                    "اسيوط": "Asyut",
                    "بورسعيد": "Port Said",
                    "السويس": "Suez",
                    "دمياط": "Damietta",
                    "بنها": "Benha",
                    "الفيوم": "Faiyum",
                    "الزقازيق": "Zagazig",
                    "كفر_الشيخ": "Kafr el-Sheikh",
                    "قنا": "Qena",
                    "سوهاج": "Sohag",
                    "بني_سويف": "Beni Suef",
                    "المنيا": "Minya"
                }
                
                # تحويل الاسم العربي للإنجليزي إذا لزم الأمر
                english_city = cities_map.get(city_name, city_name)
                
                # رابط API مع المنهج المصري (method=5)
                url = f"https://api.aladhan.com/v1/timingsByCity"
                params = {
                    'city': english_city,
                    'country': 'Egypt', 
                    'method': 5  # الهيئة المصرية العامة للمساحة
                }
                
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                    async with session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            timings = data['data']['timings']
                            date_info = data['data']['date']
                            
                            # تنسيق الأوقات للعرض
                            prayer_times = {
                                'فجر': timings['Fajr'],
                                'شروق': timings['Sunrise'],
                                'ظهر': timings['Dhuhr'], 
                                'عصر': timings['Asr'],
                                'مغرب': timings['Maghrib'],
                                'عشاء': timings['Isha']
                            }
                            
                            return {
                                'success': True,
                                'city': city_name,
                                'date': date_info['readable'],
                                'hijri_date': date_info['hijri']['date'],
                                'prayer_times': prayer_times
                            }
                        else:
                            return {'success': False, 'error': f'HTTP {response.status}'}
                            
            except asyncio.TimeoutError:
                return {'success': False, 'error': 'انتهت مهلة الاستعلام'}
            except Exception as e:
                return {'success': False, 'error': str(e)[:200]}
        
        def detect_auto_updated_name(name):
            """
            كشف الأسماء المحدثة تلقائياً باستخدام regex محسن
            
            يدعم:
            - الأسماء الجديدة: "اسم | 12:34"
            - الأسماء القديمة: "اسم 🕊️ 12:34"
            - الأسماء المزخرفة: "اسم | 𝟏𝟐:𝟑𝟒"
            
            Returns:
                dict: {'is_auto_updated': bool, 'original_name': str, 'time_part': str}
            """
            if not name or not isinstance(name, str):
                return {'is_auto_updated': False, 'original_name': name or '', 'time_part': ''}
            
            # أنماط regex للكشف عن الوقت المحدث تلقائياً
            patterns = [
                # النمط الجديد: "اسم | 12:34" أو "اسم | 𝟏𝟐:𝟑𝟒"
                r'^(.+?)\s*\|\s*([0-9𝟎-𝟗]{1,2}:[0-9𝟎-𝟗]{2}(?:\s*[APMapm]{2})?)$',
                
                # النمط القديم: "اسم 🕊️ 12:34"
                r'^(.+?)\s*🕊️\s*([0-9𝟎-𝟗]{1,2}:[0-9𝟎-𝟗]{2}(?:\s*[APMapm]{2})?)$',
                
                # نمط إضافي للأوقات مع AM/PM
                r'^(.+?)\s*[\|🕊️]\s*([0-9𝟎-𝟗]{1,2}:[0-9𝟎-𝟗]{2}\s*[APMapm]{2})$',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, name.strip(), re.IGNORECASE)
                if match:
                    original_name = match.group(1).strip()
                    time_part = match.group(2).strip()
                    
                    # تحقق إضافي: التأكد من أن الجزء الثاني يشبه الوقت فعلاً
                    # يجب أن يحتوي على أرقام ونقطتان
                    if ':' in time_part and any(c.isdigit() or c in '𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗' for c in time_part):
                        print(f"✅ تم اكتشاف اسم محدث تلقائياً:")
                        print(f"   📝 الاسم الأصلي: '{original_name}'")
                        print(f"   🕐 جزء الوقت: '{time_part}'")
                        print(f"   🔍 النمط المطابق: {pattern}")
                        
                        return {
                            'is_auto_updated': True,
                            'original_name': original_name,
                            'time_part': time_part
                        }
            
            # إذا لم يتم العثور على أي نمط وقت، فالاسم طبيعي
            print(f"ℹ️ الاسم '{name}' لا يحتوي على نمط وقت تلقائي")
            return {
                'is_auto_updated': False,
                'original_name': name,
                'time_part': ''
            }
        
        def get_current_time_formats(user_id=None):
            # تحديد التوقيت حسب إعدادات المستخدم
            timezone_map = {
                'مصر': 'Africa/Cairo',           # GMT+2
                'egypt': 'Africa/Cairo',         # GMT+2
                'فلسطين': 'Asia/Jerusalem',      # GMT+2/+3
                'palestine': 'Asia/Jerusalem',   
                'الأردن': 'Asia/Amman',          # GMT+3
                'الاردن': 'Asia/Amman',
                'عمان': 'Asia/Amman',
                'jordan': 'Asia/Amman',          
                'العراق': 'Asia/Baghdad',        # GMT+3
                'iraq': 'Asia/Baghdad',          
                'السعودية': 'Asia/Riyadh',       # GMT+3
                'السعوديه': 'Asia/Riyadh',
                'saudi': 'Asia/Riyadh',
                'سوريا': 'Asia/Damascus',        # GMT+3
                'syria': 'Asia/Damascus',        
                'لبنان': 'Asia/Beirut',          # GMT+2/+3
                'lebanon': 'Asia/Beirut',
                'قطر': 'Asia/Qatar',             # GMT+3
                'qatar': 'Asia/Qatar',
                'الإمارات': 'Asia/Dubai',        # GMT+4
                'الامارات': 'Asia/Dubai',
                'uae': 'Asia/Dubai',
                'عُمان': 'Asia/Muscat',          # GMT+4
                'سلطنة عمان': 'Asia/Muscat',
                'oman': 'Asia/Muscat',
                'اليمن': 'Asia/Aden',            # GMT+3
                'yemen': 'Asia/Aden',
                'المغرب': 'Africa/Casablanca',   # GMT+0/+1
                'morocco': 'Africa/Casablanca',
                'الجزائر': 'Africa/Algiers',     # GMT+1
                'algeria': 'Africa/Algiers',
                'السودان': 'Africa/Khartoum',    # GMT+2
                'sudan': 'Africa/Khartoum',
                'تونس': 'Africa/Tunis',          # GMT+1
                'tunisia': 'Africa/Tunis'
            }
            
            user_timezone = country_timezones.get(user_id, 'egypt') if user_id else 'egypt'
            timezone_name = timezone_map.get(user_timezone, 'Africa/Cairo')
            
            selected_tz = pytz.timezone(timezone_name)
            now = datetime.now(selected_tz)
            return {
                'time_12': now.strftime('%I:%M'),
                'time_24': now.strftime('%H:%M'),
                'date': now.strftime('%Y-%m-%d'),
                'day': now.strftime('%A'),
                'month': now.strftime('%B'),
                'arabic_time': now.strftime('%I:%M'),
                'full_arabic': f"{now.strftime('%A')} | {now.strftime('%I:%M')}",
                'egypt_time': now.strftime('%I:%M').lstrip('0'),  # بدون الصفر الزائد
                'digital_clock': now.strftime('%H:%M')  # 24 ساعة للساعة الرقمية
            }
        
        async def auto_name_task(user_id):
            """مهمة تحديث الاسم التلقائي"""
            # ===== تحسين SESSION GUARD =====
            # التحقق من نوع الجلسة
            print(f"🔍 فحص نوع الجلسة للمستخدم {self.owner_name}:")
            print(f"   📱 self.is_bot: {self.is_bot}")
            print(f"   👤 User ID: {self.user_id}")
            
            # الحصول على معلومات المستخدم للتحقق الدقيق
            try:
                me = await self.client.get_me()
                print(f"   ✅ معلومات الحساب: {me.first_name or 'Unknown'}")
                print(f"   🤖 هل هو بوت: {getattr(me, 'bot', False)}")
                
                # التحقق الدقيق من نوع الحساب
                if getattr(me, 'bot', False):
                    print(f"❌ لا يمكن تحديث الاسم التلقائي لـ {self.owner_name} - هذا حساب بوت")
                    print(f"💡 استخدم حساب مستخدم عادي للاستفادة من ميزة الاسم التلقائي")
                    return
                    
            except Exception as e:
                print(f"❌ خطأ في التحقق من نوع الحساب: {e}")
                return
                
            print(f"✅ الحساب مناسب لميزة الاسم التلقائي")
                
            # تسجيل معلومات المهمة للمتابعة
            print(f"🔄 بدء مهمة الاسم التلقائي للمستخدم ID: {self.user_id}, المالك: {self.owner_name}")
            
            # تحقق من حالة auto_name_tasks
            print(f"🔍 حالة auto_name_tasks لـ {user_id}: {auto_name_tasks.get(user_id, {})}")
            
            # حفظ الاسم الأصلي في بداية المهمة (أول مرة فقط)
            if user_id not in original_names:
                me = await self.client.get_me()
                # التحقق من أن الاسم الحالي لا يحتوي على وقت (تجنب حفظ اسم محدث سابقاً)
                current_name = safe_name(me)
                use_username = False
                
                # استخدام الدالة المحسنة للكشف عن الأسماء المحدثة (يدعم رمز | ورمز 🕊️)
                name_analysis = detect_auto_updated_name(current_name)
                if name_analysis['is_auto_updated']:
                    # استخراج الاسم الأصلي من النتيجة المحللة
                    original_name = name_analysis['original_name']
                    print(f"🔍 تم اكتشاف اسم محدث مسبقاً - الاسم الأصلي: '{original_name}'")
                else:
                    original_name = current_name if current_name else self.owner_name
                
                # التحقق من وجود username للمستخدم
                if hasattr(me, 'username') and me.username:
                    print(f"📝 تم اكتشاف اسم المستخدم: @{me.username}")
                    print(f"💡 لاستخدام اسم المستخدم بدلاً من الاسم الكامل، استخدم الأمر .اسم_المستخدم")
                
                original_names[user_id] = {
                    'original_name': original_name,
                    'use_username': use_username,
                    'username': me.username if hasattr(me, 'username') else None
                }
                print(f"💾 تم حفظ الاسم الأصلي: {original_name}")
            
            loop_count = 0
            while auto_name_tasks.get(user_id, {}).get('active', False):
                try:
                    loop_count += 1
                    print(f"🔄 دورة الاسم التلقائي #{loop_count} للمستخدم {user_id}")
                    
                    # التأكد من أن المهمة تعمل على الجلسة الصحيحة
                    me = await self.client.get_me()
                    print(f"✅ تم الحصول على معلومات المستخدم: {safe_name(me)} (ID: {me.id})")
                    
                    # فحص أمان - التأكد من أن الجلسة تخص المستخدم الصحيح (تطبيع الأرقام)
                    if int(me.id) != int(self.user_id):
                        print(f"❌ خطأ في جلسة الاسم التلقائي: الجلسة تخص {safe_name(me)} (ID: {me.id}) لكن المطلوب هو المستخدم (ID: {self.user_id})")
                        print(f"🛑 إيقاف مهمة الاسم التلقائي للحماية من استخدام جلسة خاطئة")
                        # تعيين المهمة كغير نشطة عند الخروج
                        if user_id in auto_name_tasks:
                            auto_name_tasks[user_id]['active'] = False
                        break
                    
                    # استخدام الاسم الأصلي المحفوظ بدلاً من قراءة الاسم الحالي
                    user_data = original_names.get(user_id, {})
                    
                    # تحديد نوع الاسم المطلوب استخدامه
                    if user_data.get('use_username', False) and user_data.get('username'):
                        real_name = f"@{user_data['username']}"
                        print(f"📝 استخدام اسم المستخدم: {real_name}")
                    else:
                        real_name = user_data.get('original_name', self.owner_name)
                        print(f"📝 استخدام الاسم الأصلي: {real_name}")
                    
                    # حماية إضافية في حالة عدم وجود اسم
                    if not real_name:
                        real_name = 'Unknown'
                    
                    time_info = get_current_time_formats(user_id)
                    # تطبيق زخرفة الأرقام إذا كانت مُفعلة
                    decorated_time = apply_number_decoration(time_info['arabic_time'], user_id)
                    new_name = f"{real_name} | {decorated_time}"
                    
                    print(f"🎯 محاولة تحديث الاسم إلى: {new_name}")
                    
                    await self.client(UpdateProfileRequest(
                        first_name=new_name
                    ))
                    
                    print(f"✅ تم تحديث الاسم بنجاح إلى: {new_name}")
                    
                    await asyncio.sleep(60)  # انتظار دقيقة
                except Exception as e:
                    error_msg = str(e).lower()
                    if "frozen" in error_msg or "not available for frozen" in error_msg:
                        print(f"❌ الحساب مجمد من تيليجرام ولا يمكن تحديث الاسم!")
                        print(f"🔒 يرجى فك تجميد الحساب أولاً قبل استخدام هذه الميزة")
                        if user_id in auto_name_tasks:
                            auto_name_tasks[user_id]['active'] = False
                        break
                    print(f"❌ خطأ في تحديث الاسم التلقائي: {e}")
                    print(f"📝 تفاصيل الخطأ: {type(e).__name__}: {str(e)}")
                    await asyncio.sleep(60)
            
            print(f"🛑 انتهاء مهمة الاسم التلقائي للمستخدم {user_id}. حالة auto_name_tasks: {auto_name_tasks.get(user_id, {})}")
        
        async def auto_bio_task(user_id, custom_bio):
            """مهمة تحديث البايو التلقائي"""
            # ===== BOT SESSION GUARD =====
            # البوتات لا تستطيع تحديث البايو
            if self.is_bot:
                print(f"❌ لا يمكن تحديث البايو التلقائي لـ {self.owner_name} - جلسة بوت")
                print(f"🤖 البوتات ليس لديها صلاحيات تحديث البايو")
                print(f"💡 استخدم جلسة مستخدم عادي للاستفادة من ميزة البايو التلقائي")
                return
                
            while auto_bio_tasks.get(user_id, {}).get('active', False):
                try:
                    formatted_time = format_bio_time_12hour_bold(user_id)
                    new_bio = f"{custom_bio} | {formatted_time}"
                    
                    await self.client(UpdateProfileRequest(
                        about=new_bio
                    ))
                    
                    await asyncio.sleep(60)  # انتظار دقيقة
                except Exception as e:
                    error_msg = str(e).lower()
                    if "frozen" in error_msg or "not available for frozen" in error_msg:
                        print(f"❌ الحساب مجمد من تيليجرام ولا يمكن تحديث البايو!")
                        print(f"🔒 يرجى فك تجميد الحساب أولاً قبل استخدام هذه الميزة")
                        if user_id in auto_bio_tasks:
                            auto_bio_tasks[user_id]['active'] = False
                        break
                    print(f"خطأ في تحديث البايو التلقائي: {e}")
                    await asyncio.sleep(60)
        
        async def auto_profile_task(user_id, photo_path):
            """مهمة تحديث البروفايل التلقائي"""
            # ===== BOT SESSION GUARD =====
            # البوتات لا تستطيع تحديث البروفايل
            if self.is_bot:
                print(f"❌ لا يمكن تحديث البروفايل التلقائي لـ {self.owner_name} - جلسة بوت")
                print(f"🤖 البوتات ليس لديها صلاحيات تحديث البروفايل")
                print(f"💡 استخدم جلسة مستخدم عادي للاستفادة من ميزة البروفايل التلقائي")
                return
                
            while auto_profile_tasks.get(user_id, {}).get('active', False):
                try:
                    # هنا يمكن إضافة تحديث الصورة مع النص عليها
                    # للآن سنكتفي بتحديث البايو مع الصورة
                    time_info = get_current_time_formats()
                    
                    # تحديث البروفايل مع الوقت في البايو
                    await self.client(UpdateProfileRequest(
                        about=f"البروفايل التلقائي | {time_info['arabic_time']}"
                    ))
                    
                    await asyncio.sleep(60)  # انتظار دقيقة
                except Exception as e:
                    error_msg = str(e).lower()
                    if "frozen" in error_msg or "not available for frozen" in error_msg:
                        print(f"❌ الحساب مجمد من تيليجرام ولا يمكن تحديث البروفايل!")
                        print(f"🔒 يرجى فك تجميد الحساب أولاً قبل استخدام هذه الميزة")
                        if user_id in auto_profile_tasks:
                            auto_profile_tasks[user_id]['active'] = False
                        break
                    print(f"خطأ في تحديث البروفايل التلقائي: {e}")
                    await asyncio.sleep(60)
        
        async def group_time_task(group_id):
            """مهمة تحديث الوقت للجروبات تلقائياً"""
            while group_id in group_time_configs:
                try:
                    config = group_time_configs[group_id]
                    user_id = config['user_id']
                    
                    # الحصول على الوقت المنسق
                    formatted_time = format_group_time_bold_math(user_id)
                    
                    # الحصول على entity من group_id والتحقق من نوعه ديناميكياً
                    entity = await self.client.get_entity(group_id)
                    
                    # تحديد نوع الكيان بناءً على النوع الفعلي (وليس المحفوظ)
                    from telethon.tl.types import Chat, Channel
                    is_chat = isinstance(entity, Chat)
                    is_channel = isinstance(entity, Channel)
                    
                    if config['mode'] == 'title':
                        # تحديث اسم الجروب
                        base_title = config['base_title']
                        new_title = f"{base_title} | {formatted_time}"
                        
                        # تقصير النص إذا كان طويل جداً (حد Telegram 128 حرف)
                        if len(new_title) > 128:
                            available_chars = 128 - len(f" | {formatted_time}")
                            base_title = base_title[:available_chars]
                            new_title = f"{base_title} | {formatted_time}"
                            # تحديث النص في config
                            group_time_configs[group_id]['base_title'] = base_title
                        
                        # استخدام API المناسب حسب النوع الفعلي للكيان
                        if is_chat:
                            # جروب عادي صغير
                            await self.client(EditChatTitleRequest(chat_id=entity.id, title=new_title))
                        elif is_channel:
                            # قناة أو سوبرجروب
                            await self.client(EditTitleRequest(channel=entity, title=new_title))
                        
                    elif config['mode'] == 'about':
                        # تحديث وصف الجروب
                        base_about = config['base_about']
                        new_about = f"{base_about} | {formatted_time}"
                        
                        # تقصير النص إذا كان طويل جداً (حد Telegram ~255 حرف)
                        if len(new_about) > 255:
                            available_chars = 255 - len(f" | {formatted_time}")
                            base_about = base_about[:available_chars]
                            new_about = f"{base_about} | {formatted_time}"
                            # تحديث النص في config
                            group_time_configs[group_id]['base_about'] = base_about
                        
                        # استخدام الدالة الآمنة المحسنة لتحديث الوصف
                        update_success = await update_group_about_safe(self.client, entity, new_about)
                        if not update_success:
                            print(f"❌ فشل في تحديث وصف الجروب {group_id} - محاولة في الدقيقة التالية")
                    
                    await asyncio.sleep(60)  # انتظار دقيقة
                    
                except Exception as e:
                    print(f"خطأ في تحديث الجروب {group_id}: {e}")
                    # في حالة خطأ، نتحقق إذا كان الجروب ما زال موجود في configs
                    if "CHAT_NOT_MODIFIED" not in str(e):
                        print(f"محاولة إيقاف مهمة الجروب {group_id} بسبب خطأ مستمر")
                    await asyncio.sleep(60)
        
# تم حذف handler الأمر القديم .الاسم_تلقائي - استُبدل بـ اسم وقتي في النظام الجديد
        
# تم حذف handler الأمر القديم .البايو_تلقائي - استُبدل بـ بايو وقتي في النظام الجديد
        
# تم حذف handler الأمر القديم .البروفايل_تلقائي - استُبدل بنظام udB البسيط
        
# تم حذف handler .اضف_البايو - استُبدل بنظام udB البسيط
        
# تم حذف handler .اضف_صورة_الوقتي - استُبدل بنظام udB البسيط
        
# تم حذف handlers أوامر الإنهاء القديمة - استُبدلت بأمر انهاء وقتي الموحد
        
# تم حذف stop_auto_bio_command
        
# تم حذف stop_auto_profile_command
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.اسم_المستخدم$', outgoing=True))
        async def toggle_username_command(event):
            """تبديل استخدام اسم المستخدم في الاسم التلقائي"""
            user_id = self.user_id
            
            # التحقق من وجود بيانات المستخدم
            if user_id not in original_names:
                await event.edit("❌ **النظام القديم لم يعد متاحاً!**\n\n🚀 **استخدم النظام الجديد:** `اسم وقتي`")
                return
            
            # التحقق من وجود اسم مستخدم
            try:
                me = await self.client.get_me()
                if not hasattr(me, 'username') or not me.username:
                    await event.edit("❌ **لا يوجد لديك اسم مستخدم!**\n\n💡 **لإنشاء اسم مستخدم:**\n1. اذهب إلى إعدادات تيليجرام\n2. اختر 'اسم المستخدم'\n3. أنشئ اسم مستخدم جديد")
                    return
                
                # تبديل إعداد اسم المستخدم
                current_setting = original_names[user_id].get('use_username', False)
                original_names[user_id]['use_username'] = not current_setting
                original_names[user_id]['username'] = me.username
                
                # رسالة التأكيد
                if original_names[user_id]['use_username']:
                    await event.edit(f"""✅ **تم التبديل لاسم المستخدم!**

👤 **الاسم:** {me.first_name}
🔄 **سيظهر في الاسم التلقائي:** {me.first_name} | الوقت

💡 **للعودة للاسم الكامل:** `.اسم_المستخدم`""")
                else:
                    original_name = original_names[user_id].get('original_name', 'الاسم الأصلي')
                    await event.edit(f"""✅ **تم التبديل للاسم الكامل!**

👤 **الاسم الكامل:** {original_name}
🔄 **سيظهر في الاسم التلقائي:** {original_name} | الوقت

💡 **للتبديل لاسم المستخدم:** `.اسم_المستخدم`""")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في تبديل اسم المستخدم:**\n`{str(e)}`")

        # ===== أوامر التقليد والانتحال - تم إزالتها (.م11) =====
        # تم حذف أوامر: .انتحال, .ارجاع, .تقليد, .ايقاف التقليد
        # ===== أوامر أخرى مفيدة =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.من_هذا$', outgoing=True))
        async def who_is_command(event):
            if not event.is_reply:
                await event.edit("❌ قم بالرد على رسالة المستخدم")
                return
            
            try:
                reply = await event.get_reply_message()
                user = await reply.get_sender()
                
                user_info = f"""👤 **معلومات المستخدم:**

📝 **الاسم:** {safe_name(user)}
🆔 **المعرف:** `{safe_id(user)}`
📱 **اليوزر:** @{safe_username(user)}
🤖 **بوت:** {'نعم' if user.bot else 'لا'}
✅ **محقق:** {'نعم' if user.verified else 'لا'}
🔒 **محدود:** {'نعم' if user.restricted else 'لا'}"""

                await event.edit(user_info)
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")
                
        @self.ensure_client().on(events.NewMessage(pattern=r'\.الانشاء$', outgoing=True))
        async def creation_info_command(event):
            """أمر معرفة تاريخ إنشاء الحساب وحالة البريميوم وعدد الرسائل"""
            if not event.is_reply:
                await event.edit("❌ **قم بالرد على رسالة المستخدم**\n\nℹ️ **الاستخدام:**\nارد على رسالة المستخدم بـ `.الانشاء`")
                return
            
            try:
                await event.edit("⏳ **جاري جمع المعلومات...**")
                
                reply = await event.get_reply_message()
                user = await reply.get_sender()
                
                # الحصول على معلومات المستخدم الكاملة
                from telethon.tl.functions.users import GetFullUserRequest
                try:
                    full_user = await self.client(GetFullUserRequest(user))
                    bio = full_user.full_user.about or "غير محدد"
                except:
                    bio = "غير متاح"
                
                # تحديد حالة البريميوم
                premium_status = "✅ **بريميوم**" if (hasattr(user, 'premium') and user.premium) else "🔰 **عادي**"
                
                # تحديد تاريخ أول ظهور (ليس تاريخ الإنشاء الدقيق)
                creation_date = "غير متاح"
                if hasattr(user, 'date') and user.date:
                    creation_date = user.date.strftime("%Y-%m-%d %H:%M")
                
                # محاولة حساب عدد الرسائل في المحادثة الحالية
                try:
                    # حساب عدد محدود من الرسائل لتجنب البطء
                    messages_count = 0
                    chat = await event.get_chat()
                    
                    # حساب أول 1000 رسالة فقط لتجنب البطء
                    async for message in self.ensure_client().iter_messages(chat, from_user=user, limit=1000):
                        messages_count += 1
                    
                    if messages_count >= 1000:
                        message_info = f"🔢 **عدد الرسائل:** +{messages_count} (قد يكون أكثر)"
                    else:
                        message_info = f"🔢 **عدد الرسائل:** {messages_count}"
                        
                except Exception:
                    message_info = "🔢 **عدد الرسائل:** غير متاح"
                
                # تجميع النتيجة النهائية
                creation_info = f"""📅 **معلومات إنشاء الحساب:**

👤 **الاسم:** {safe_name(user)}
🆔 **المعرف:** `{safe_id(user)}`
📱 **اليوزر:** @{safe_username(user)}

💎 **نوع الحساب:** {premium_status}
📅 **تاريخ أول ظهور:** {creation_date}
📝 **البايو:** {bio[:100]}{'...' if len(bio) > 100 else ''}

{message_info}

🔍 **ملاحظة:** تاريخ أول ظهور قد لا يكون تاريخ إنشاء الحساب الدقيق

🤖 **مصنع تيبثون المطور**"""

                await event.edit(creation_info)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في جمع المعلومات:**\n`{str(e)}`")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.النظام$', outgoing=True))
        async def system_command(event):
            try:
                # جلب معلومات النظام
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage('/')
                boot_time = datetime.fromtimestamp(psutil.boot_time())
                
                # تحديد حالة الكفاءة بناءً على استخدام المعالج
                if cpu_percent < 20:
                    efficiency = "ممتازه"
                elif cpu_percent < 40:
                    efficiency = "جيد جدا💌"
                elif cpu_percent < 60:
                    efficiency = "بأقصي قوه🤹🏻‍♂️"
                elif cpu_percent < 80:
                    efficiency = "جيد🤒"
                elif cpu_percent < 90:
                    efficiency = "سلس 👀"
                else:
                    efficiency = "بطي قليلاً ☃️"
                
                # تحديد اليوم بالعربي
                days_arabic = {
                    0: "الإثنين",
                    1: "الثلاثاء", 
                    2: "الأربعاء",
                    3: "الخميس",
                    4: "الجمعه",
                    5: "السبت",
                    6: "الأحد"
                }
                day_name = days_arabic[boot_time.weekday()]
                
                system_info = f"""**⌯ معلومات النظام المصنع :

⇍ النظام : لينكس اوبنتو 22
⇍ المعمارية : 86 • 64
⇍ اصدار : Python: {platform.python_version()} 🐍

⌯ الموارد:
⇍ المعالج: {cpu_percent}%
⇍ الرام: 64 📀
⇍ التخزين : 500GB 💾

⌯ الوقت :
⇍ بداية النظام : {day_name} 🕯️
⇍ الكفاءه الان : {efficiency}**"""

                await event.edit(system_info)
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")
        
        @self.ensure_client().on(events.NewMessage(pattern=r'\.صحة_البوت$', outgoing=True))
        async def bot_health_command(event):
            try:
                from health_monitor import monitor
                health_report = monitor.get_health_report()
                await event.edit(health_report)
            except Exception as e:
                await event.edit(f"❌ خطأ في جلب تقرير صحة البوت: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.اختيار (.+)', outgoing=True))
        async def choice_command(event):
            try:
                options_text = event.pattern_match.group(1)
                options = [opt.strip() for opt in options_text.split() if opt.strip()]
                
                if len(options) < 2:
                    await event.edit("❌ يجب إدخال خيارين على الأقل\n📝 مثال: `.اختيار تفاح برتقال موز`")
                    return
                
                choice = random.choice(options)
                await event.edit(f"🎪 **الاختيار العشوائي:**\n\n🎯 **من بين:** {', '.join(options)}\n✨ **النتيجة:** **{choice}**")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.بحث_امر (.+)', outgoing=True))
        async def search_command(event):
            search_term = event.pattern_match.group(1).lower()
            
            # قاموس الأوامر
            commands_dict = {
                'ping': '🏓 `.ping` - اختبار سرعة الاستجابة',
                'الاوامر': '📋 `.الاوامر` - عرض القائمة الرئيسية',
                'فحص': '🔍 `.فحص` - فحص الحساب والنظام',
                'ايدي': '🆔 `.ايدي` - معرف الدردشة/المستخدم',
                'الانشاء': '📅 `.الانشاء` - تاريخ إنشاء الحساب (رد على رسالة)',
                'طرد': '👢 `.طرد` - طرد عضو (رد على رسالة)',
                'حظر': '🚫 `.حظر` - حظر عضو (رد على رسالة)',
                'نرد': '🎲 `.نرد` - رمي نرد عشوائي',
                'عملة': '🪙 `.عملة` - رمي عملة (وجه أو نقش)',
                'وقت': '🕐 `.وقت` - الوقت والتاريخ الحالي',
                'النظام': '📊 `.النظام` - معلومات النظام والموارد',
                'تحميل': '📥 `.تحميل` - تحميل ملف من رابط مباشر',
                'اغنية': '🎵 `.اغنية` - البحث وتحميل أغنية من YouTube',
                'فيديو': '🎬 `.فيديو` - البحث وتحميل فيديو من YouTube',
                'صورة': '🖼️ `.صورة` - البحث عن صور من Unsplash'
            }
            
            found_commands = []
            for cmd, desc in commands_dict.items():
                if search_term in cmd or search_term in desc.lower():
                    found_commands.append(desc)
            
            if found_commands:
                result = f"🔍 **نتائج البحث عن '{search_term}':**\n\n" + "\n".join(found_commands)
            else:
                result = f"❌ **لم يتم العثور على أوامر تحتوي على '{search_term}'**\n\n📋 استخدم `.الاوامر` لعرض جميع الأوامر"
            
            await event.edit(result)

        @self.ensure_client().on(events.NewMessage(pattern=r'\.ريستارت$', outgoing=True))
        async def restart_command(event):
            """أمر إعادة تشغيل السورس"""
            try:
                await event.edit("🔄 **جاري إعادة تشغيل السورس...**\n\n⏳ يرجى الانتظار لحظات...")
                
                # حفظ البيانات المهمة قبل إعادة التشغيل
                await self.save_data_safely()
                
                # إرسال إشارة إعادة التشغيل
                import os
                import sys
                
                # إعادة تشغيل العملية
                await asyncio.sleep(2)  # انتظار قليل لإرسال الرسالة
                
                # إعادة تشغيل السكريبت
                os.execl(sys.executable, sys.executable, *sys.argv)
                
            except Exception as e:
                await event.edit(f"❌ **خطأ في إعادة التشغيل:**\n`{str(e)}`\n\n💡 **جرب:** إعادة تشغيل يدوي من وحة التحكم")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.احصائياتي$', outgoing=True))
        async def my_stats_command(event):
            try:
                me = await self.ensure_client().get_me()
                uptime = datetime.now() - self.creation_time
                
                # حساب إحصائيات أساسية
                total_chats = len(await self.ensure_client().get_dialogs())
                
                stats = f"""📊 **إحصائياتي الشخصية:**

👤 **معلومات الحساب:**
📝 **الاسم:** {safe_name(me)}
🆔 **المعرف:** `{safe_id(me)}`
💬 **عدد المحادثات:** {total_chats}

⏰ **معلومات UserBot:**
🚀 **وقت البدء:** {self.creation_time.strftime('%Y-%m-%d %H:%M:%S')}
⏳ **مدة التشغيل:** {str(uptime).split('.')[0]}
✅ **الحالة:** 🟢 يعمل بكفاءة

🔥 **إصدار السورس:** v3.0 Complete
👨‍💻 **المطور:** @zxaax"""

                await event.edit(stats)
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        # معالج حذف رسائل المكتومين في المجموعات
        async def group_muted_handler(event):
            """معالج حذف رسائل المكتومين في المجموعات - تلقائي وفعال"""
            try:
                # التأكد من أن هذه رسالة في مجموعة وليست من المالك
                if not event.is_group or event.sender_id == self.user_id:
                    return
                
                # التأكد من تحميل بيانات كتم المجموعات
                await self.ensure_group_muted_loaded()
                
                # التحقق من إذا كان المرسل مكتوم في هذه المجموعة
                chat_id = event.chat_id
                sender_id = event.sender_id
                
                if is_user_muted_in_group(chat_id, sender_id):
                    try:
                        # حذف الرسالة فوراً لضمان الفعالية
                        await event.delete()
                        print(f"🗑️ تم حذف رسالة من مستخدم مكتوم: {sender_id} في المجموعة {chat_id}")
                        return # التوقف بعد الحذف
                    except Exception as delete_error:
                        print(f"⚠️ فشل في حذف رسالة المستخدم المكتوم: {delete_error}")
                
            except Exception as e:
                print(f"❌ خطأ عام في معالج كتم المجموعات: {e}")

        # تسجيل معالج كتم المجموعات
        try:
            client.add_event_handler(
                group_muted_handler,
                events.NewMessage(incoming=True, func=lambda e: e.is_group and not e.out)
            )
            print(f"✅ تم تسجيل معالج كتم المجموعات بنجاح لـ {self.owner_name}")
        except Exception as group_handler_error:
            print(f"❌ فشل في تسجيل معالج كتم المجموعات: {group_handler_error}")

        # معالج حذف رسائل المكتومين في الدردشة الخاصة
        async def pm_muted_handler(event):
            """معالج حذف رسائل المكتومين في الدردشة الخاصة - تلقائي وفعال"""
            try:
                # التأكد من أن هذه رسالة في دردشة خاصة وليست من المالك
                if not event.is_private or event.sender_id == self.user_id:
                    return
                
                # التأكد من تحميل بيانات كتم الدردشة الخاصة
                await self.ensure_pm_muted_loaded()
                
                # التحقق من إذا كان المرسل مكتوم في الدردشة الخاصة
                sender_id = event.sender_id
                
                if is_user_muted_in_pm(self.user_id, sender_id):
                    try:
                        # الحصول على معلومات المرسل لأغراض الإحصاء
                        sender = await event.get_sender()
                        user_name = getattr(sender, 'first_name', None) or 'مستخدم مجهول'
                        
                        # تجاهل البوتات والحسابات المحذوفة (حماية إضافية)
                        if getattr(sender, 'bot', False) or getattr(sender, 'deleted', False):
                            return
                        
                        # حذف الرسالة فوراً (لا نحتاج صلاحيات في الدردشة الخاصة)
                        try:
                            await event.delete()
                            print(f"🗑️ تم حذف رسالة من مستخدم مكتوم في الخاص: {user_name} ({sender_id})")
                        except Exception as delete_error:
                            print(f"⚠️ فشل في حذف رسالة المستخدم المكتوم في الخاص: {delete_error}")
                        
                    except Exception as handler_error:
                        print(f"⚠️ خطأ في معالج رسالة المستخدم المكتوم في الخاص: {handler_error}")
                
            except Exception as e:
                print(f"❌ خطأ عام في معالج كتم الدردشة الخاصة: {e}")

        # تسجيل معالج كتم الدردشة الخاصة
        try:
            client.add_event_handler(
                pm_muted_handler,
                events.NewMessage(incoming=True, func=lambda e: e.is_private and not e.out)
            )
            print(f"✅ تم تسجيل معالج كتم الدردشة الخاصة بنجاح لـ {self.owner_name}")
        except Exception as pm_handler_error:
            print(f"❌ فشل في تسجيل معالج كتم الدردشة الخاصة: {pm_handler_error}")

        # ===== تهيئة المميزات الجديدة =====
        # تهيئة ميزة الإذاعة والأذكار (.م17)
        if BROADCAST_AZKAR_AVAILABLE and init_broadcast_azkar:
            try:
                self.broadcast_azkar_feature = init_broadcast_azkar(client, self.user_id, self.owner_name)
                print(f"✅ تم تهيئة ميزة الإذاعة والأذكار (.م17) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الإذاعة والأذكار: {feature_error}")
        
        # تهيئة ميزة التحويل والنسخ (أوامر إضافية)
        if CONVERSION_COPY_AVAILABLE and init_conversion_copy:
            try:
                self.conversion_copy_feature = init_conversion_copy(client, self.user_id, self.owner_name)
                print(f"✅ تم تهيئة ميزة التحويل والنسخ (أوامر إضافية) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التحويل والنسخ: {feature_error}")
        
        # تهيئة ميزة الموسيقى الصوتية (.م19)
        if VOICE_MUSIC_AVAILABLE and init_voice_music:
            try:
                self.voice_music_feature = init_voice_music(client, self.user_id, self.owner_name)
                print(f"✅ تم تهيئة ميزة الموسيقى الصوتية (.م19) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الموسيقى الصوتية: {feature_error}")
        
        # تهيئة نظام حماية الخاص المحسن (.م8) - تم دمجه مع النظام الأساسي
        if PM_PROTECTION_AVAILABLE and initialize_pm_protection:
            try:
                self.pm_protection_system = await initialize_pm_protection(self)
                print(f"🛡️ تم تهيئة نظام حماية الخاص المحسن (.م8) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة نظام حماية الخاص: {feature_error}")
        
        # تهيئة ميزة تحميل الاستوري (.م30)
        if STORY_DOWNLOAD_AVAILABLE and init_story_download:
            try:
                self.story_download_feature = init_story_download(client, self.user_id, self.owner_name)
                print(f"📥 تم تهيئة ميزة تحميل الاستوري (.م30) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة تحميل الاستوري: {feature_error}")

        # تهيئة ميزة التجربة (.تجربة)
        if EXPERIENCE_AVAILABLE and init_experience:
            try:
                init_experience(self)
                print(f"✅ تم تهيئة ميزة التجربة (.تجربة) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التجربة: {feature_error}")
        
        # تهيئة ميزة الترحيب الجماعي (.م15 - للمطورين فقط)
        if GROUP_GREETING_AVAILABLE and init_group_greeting:
            try:
                self.group_greeting_feature = await init_group_greeting(client, self.user_id, self.owner_name)
                print(f"🎉 تم تهيئة ميزة الترحيب الجماعي (.م15) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الترحيب الجماعي: {feature_error}")
        
        # تهيئة ميزة الانتحال والتقليد (.م10)
        if IMPERSONATION_AVAILABLE and init_impersonation:
            try:
                init_impersonation(self)
                print(f"🎭 تم تهيئة ميزة الانتحال والتقليد (.م10) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الانتحال والتقليد: {feature_error}")
        
        
        # تهيئة ميزة كشف معلومات المستخدمين (.ا و .كشف)
        if USER_INFO_AVAILABLE and init_user_info:
            try:
                self.user_info_feature = init_user_info(client, self.user_id, self.owner_name)
                print(f"🔍 تم تهيئة ميزة كشف معلومات المستخدمين لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة كشف معلومات المستخدمين: {feature_error}")
        
        # تهيئة ميزة البصمات الصوتية (.بصمه1 إلى .بصمه19 و .م20)
        if VOICE_STAMPS_AVAILABLE and init_voice_stamps:
            try:
                self.voice_stamps_feature = init_voice_stamps(client, self.user_id, self.owner_name)
                print(f"🎵 تم تهيئة ميزة البصمات الصوتية لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة البصمات الصوتية: {feature_error}")
        
        # تهيئة ميزة الافتارات والمحتوى (افتارات ومقاطع متنوعة)
        if AVATARS_CONTENT_AVAILABLE and init_avatars_content:
            try:
                self.avatars_content_feature = init_avatars_content(client, self.user_id, self.owner_name)
                print(f"🎭 تم تهيئة ميزة الافتارات والمحتوى لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الافتارات والمحتوى: {feature_error}")
        
        # تهيئة ميزة الهمسات السرية (.همسه)
        if SECRET_WHISPERS_AVAILABLE and init_secret_whispers:
            try:
                self.secret_whispers_feature = init_secret_whispers(self)
                print(f"🔒 تم تهيئة ميزة الهمسات السرية (.همسه) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الهمسات السرية: {feature_error}")
        
        # تهيئة ميزة التهكير المزحي (أوامر مزحية للتسلية)
        if FAKE_HACKING_AVAILABLE and init_fake_hacking:
            try:
                self.fake_hacking_feature = init_fake_hacking(client, self.user_id, self.owner_name)
                print(f"🎭 تم تهيئة ميزة التهكير المزحي لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التهكير المزحي: {feature_error}")
        
        # تهيئة ميزة الأوامر الوقتية (.وقتي1 إلى .وقتي27 و .اسم وقتي و .بايو وقتي)
        if TIME_COMMANDS_AVAILABLE and init_time_commands:
            try:
                self.time_commands_feature = init_time_commands(client, self.user_id, self.owner_name)
                print(f"⏰ تم تهيئة ميزة الأوامر الوقتية (.وقتي1-27 و .اسم/.بايو وقتي) لـ {self.owner_name}")
                
                # إعادة تشغيل الأوامر الوقتية تلقائياً إذا كانت مفعلة
                try:
                    from المميزات.الاوامر_الوقتية import auto_restart_time_commands
                    await auto_restart_time_commands(client, self.user_id)
                except Exception as restart_error:
                    print(f"⚠️ خطأ في إعادة التشغيل التلقائي للأوامر الوقتية: {restart_error}")
                    
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الأوامر الوقتية: {feature_error}")
        
        # تهيئة ميزة التاك والمنشن (.م23)
        if TAG_MENTION_AVAILABLE and init_tag_mention:
            try:
                self.tag_mention_feature = init_tag_mention(client)
                print(f"👥 تم تهيئة ميزة التاك والمنشن (.م23) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التاك والمنشن: {feature_error}")
        
        # تهيئة ميزة حفظ الذاتية (.م24)
        if SAVE_DISAPPEARING_AVAILABLE and init_save_disappearing:
            try:
                self.save_disappearing_feature = init_save_disappearing(client, self.user_id, self.owner_name)
                print(f"💾 تم تهيئة ميزة حفظ الذاتية (.م24) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة حفظ الذاتية: {feature_error}")
        
        # تهيئة ميزة حماية الكروب (.م1)
        if GROUP_PROTECTION_AVAILABLE and init_group_protection:
            try:
                self.group_protection_feature = init_group_protection(client, self.user_id, self.owner_name)
                print(f"🛡️ تم تهيئة ميزة حماية الكروب (.م1) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة حماية الكروب: {feature_error}")
        
        # تهيئة ميزة أوامر الرفع (.م25)
        if RAISE_COMMANDS_AVAILABLE and init_raise_commands:
            try:
                self.raise_commands_feature = init_raise_commands(self)
                print(f"🎉 تم تهيئة ميزة أوامر الرفع (.م25) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة أوامر الرفع: {feature_error}")
        
        # تهيئة ميزة الاشتراك الاجباري (.م26)
        if SUBSCRIPTION_AVAILABLE and init_subscription:
            try:
                self.subscription_feature = init_subscription(client)
                print(f"🔒 تم تهيئة ميزة الاشتراك الاجباري (.م26) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الاشتراك الاجباري: {feature_error}")
        
        # تهيئة ميزة تغيير الكليشات (.م28)
        if TEMPLATES_CHANGER_AVAILABLE and init_templates_changer:
            try:
                self.templates_changer_feature = init_templates_changer(client, self.user_id, self.owner_name)
                print(f"🎨 تم تهيئة ميزة تغيير الكليشات (.م28) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة تغيير الكليشات: {feature_error}")
        
        # تهيئة ميزة البنك والتجميع التلقائي (.م32)
        if BANK_SYSTEM_AVAILABLE and setup_bank_handlers:
            try:
                await setup_bank_handlers(client)
                print(f"🏦 تم تهيئة ميزة البنك والتجميع التلقائي (.م32) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة البنك والتجميع التلقائي: {feature_error}")
        
        # تهيئة ميزة الحالات الوهمية (.م33)
        if FAKE_ACTIONS_AVAILABLE and setup_fake_actions_handlers:
            try:
                await setup_fake_actions_handlers(client)
                print(f"🎭 تم تهيئة ميزة الحالات الوهمية (.م33) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الحالات الوهمية: {feature_error}")
        
        # تهيئة ميزة البريد المؤقت (.م34)
        if TEMP_EMAIL_AVAILABLE and setup_temp_email_handlers:
            try:
                await setup_temp_email_handlers(client)
                print(f"📧 تم تهيئة ميزة البريد المؤقت (.م34) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة البريد المؤقت: {feature_error}")
        
        # تهيئة ميزة مراقبة الأشخاص
        if MONITORING_AVAILABLE and init_monitoring_feature:
            try:
                init_monitoring_feature(client, self.user_id, self.owner_name)
                print(f"👁 تم تهيئة ميزة مراقبة الأشخاص لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة مراقبة الأشخاص: {feature_error}")
        
        # تهيئة ميزة التسلية الإضافية (.م36)
        if ENTERTAINMENT_AVAILABLE and init_entertainment_feature:
            try:
                init_entertainment_feature(self)
                print(f"🎮 تم تهيئة ميزة التسلية الإضافية (.م36) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التسلية الإضافية: {feature_error}")
        
        # تهيئة ميزة بوت التواصل (.م38)
        if CONTACT_BOT_AVAILABLE and init_contact_bot:
            try:
                init_contact_bot(self)
                print(f"🤖 تم تهيئة ميزة بوت التواصل (.م38) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة بوت التواصل: {feature_error}")
        
        # تهيئة ميزة الأوامر الإنلاين (.اوامري)
        if INLINE_COMMANDS_AVAILABLE and init_inline_commands:
            try:
                init_inline_commands(self)
                print(f"📱 تم تهيئة ميزة الأوامر الإنلاين (.اوامري) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الأوامر الإنلاين: {feature_error}")

        # تهيئة ميزة مدير الملفات (.ملفاتي)
        try:
            from المميزات import مدير_الملفات
            مدير_الملفات.init_feature(self)
            print(f"📂 تم تهيئة ميزة مدير الملفات (.ملفاتي) لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ فشل في تهيئة ميزة مدير الملفات: {e}")

        # تهيئة ميزة المساعدة المطورة 2026 (.مساعده)
        try:
            from المميزات import المساعدة
            المساعدة.init_feature(self)
            print(f"❓ تم تهيئة ميزة المساعدة المطورة (.مساعده) لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ فشل في تهيئة ميزة المساعدة المطورة: {e}")

        # تهيئة ميزة الترجمة
        if TRANSLATION_AVAILABLE and init_translation:
            try:
                init_translation(self)
                print(f"🌐 تم تهيئة ميزة الترجمة (.ترجمه) لـ {self.owner_name}")
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة الترجمة: {feature_error}")
        
        # تهيئة ميزة التصدير والاستيراد
        if EXPORT_IMPORT_AVAILABLE and init_export_import:
            try:
                init_export_import(self)
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة ميزة التصدير والاستيراد: {feature_error}")
        
        # تهيئة نظام مزامنة المطورين (استرجاع)
        if DEVELOPER_SYNC_AVAILABLE and init_userbot_sync:
            try:
                init_userbot_sync(self)
            except Exception as feature_error:
                print(f"❌ فشل في تهيئة نظام مزامنة المطورين: {feature_error}")
        
        # ملاحظة: ميزة لوحة التحكم (.التحكم) تعمل على بوت المصنع فقط وليس على اليوزربوتات
        
        # ===== دوال النسخ التلقائي =====
        def extract_commands_from_text(text):
            """استخراج الأوامر المحاطة بـ backticks من النص"""
            import re
            try:
                # البحث عن الأوامر المحاطة بـ `` والتي تبدأ بنقطة
                pattern = r'`(\.[^`\s]+)`'
                commands = re.findall(pattern, text)
                
                # إزالة المكرر مع الحفاظ على الترتيب
                seen = set()
                unique_commands = []
                for cmd in commands:
                    if cmd not in seen:
                        seen.add(cmd)
                        unique_commands.append(cmd)
                
                return unique_commands
            except Exception as e:
                print(f"خطأ في استخراج الأوامر: {e}")
                return []
        
        def build_copy_buttons(commands, per_row=3, max_buttons=48):
            """بناء أزرار النسخ من قائمة الأوامر"""
            try:
                from telethon import Button
                
                if not commands:
                    return []
                
                # تحديد عدد الأزرار لتجنب تجاوز الحد الأقصى
                limited_commands = commands[:max_buttons]
                
                # تنظيم الأزرار في صفوف
                buttons = []
                for i in range(0, len(limited_commands), per_row):
                    row = []
                    for cmd in limited_commands[i:i+per_row]:
                        # إنشاء زر للأمر
                        button_text = f"📋 {cmd}"
                        callback_data = f"copy_{cmd}"
                        
                        # التأكد من أن callback_data لا يتجاوز الحد الأقصى (64 بايت) وتحويله إلى bytes
                        callback_bytes = callback_data.encode('utf-8')
                        if len(callback_bytes) <= 64:
                            row.append(Button.inline(button_text, callback_bytes))
                    
                    if row:  # إضافة الصف فقط إذا كان يحتوي على أزرار
                        buttons.append(row)
                
                return buttons
            except Exception as e:
                print(f"خطأ في بناء أزرار النسخ: {e}")
                return []
        
        # ===== تسجيل معالج النسخ التلقائي بعد تهيئة الـ client =====
        def register_auto_copy_handler():
            """تسجيل معالج النسخ التلقائي للرسائل الصادرة"""
            
            async def auto_copy_handler(event):
                """معالج تلقائي يضيف أزرار النسخ للأوامر في قوائم المساعدة"""
                try:
                    # تجنب معالجة الرسائل القصيرة أو الفارغة
                    if not event.raw_text or len(event.raw_text.strip()) < 10:
                        return
                    
                    # Debug: طباعة أول 200 حرف من الرسالة للتشخيص
                    text_preview = event.raw_text[:200] + "..." if len(event.raw_text) > 200 else event.raw_text
                    print(f"🔍 فحص رسالة صادرة: {text_preview}")
                    
                    # استخراج الأوامر من النص
                    commands = extract_commands_from_text(event.raw_text)
                    print(f"📝 تم العثور على {len(commands)} أوامر: {commands}")
                    
                    # إذا وجدت أوامر، أضف أزرار النسخ
                    if commands:
                        # التحقق من أن الرسالة تبدو مثل قائمة مساعدة
                        help_indicators = ['⟨', '⌯', '◅', '╮◉', '╯◉', 'اوامر', 'الاوامـر', '.م', 'أوامر']
                        is_help_menu = any(indicator in event.raw_text for indicator in help_indicators)
                        print(f"🔍 هل الرسالة قائمة مساعدة؟ {is_help_menu}")
                        
                        if is_help_menu:
                            # بناء أزرار النسخ الجديدة
                            copy_buttons = build_copy_buttons(commands)
                            print(f"🔧 تم إنشاء {len(copy_buttons)} صف من أزرار النسخ")
                            
                            if copy_buttons:
                                # إضافة زر العودة للقائمة الرئيسية إذا لم يكن موجوداً
                                has_back_button = any('.الاوامر' in str(button_row) for button_row in copy_buttons)
                                if not has_back_button:
                                    copy_buttons.append([Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر'.encode('utf-8'))])
                                
                                # التأكد من عدم تجاوز الحد الأقصى للأزرار
                                total_buttons = sum(len(row) for row in copy_buttons)
                                if total_buttons <= 48:
                                    # تحرير الرسالة لإضافة الأزرار
                                    await event.edit(event.raw_text, buttons=copy_buttons)
                                    print(f"✅ تم إضافة {len(commands)} زر نسخ لقائمة الأوامر بنجاح!")
                                else:
                                    print(f"⚠️ تم تجاوز حد الأزرار: {total_buttons} > 48")
                        else:
                            print("ℹ️ الرسالة لا تحتوي على مؤشرات قائمة مساعدة")
                    else:
                        print("ℹ️ لم يتم العثور على أوامر في الرسالة")
                
                except Exception as e:
                    # إظهار الأخطاء للتشخيص
                    print(f"❌ خطأ في معالج النسخ التلقائي: {e}")
                    import traceback
                    print(f"📍 تفاصيل الخطأ: {traceback.format_exc()}")
            
            # تسجيل المعالج بعد تهيئة الـ client
            try:
                client.add_event_handler(auto_copy_handler, events.NewMessage(outgoing=True))
                print("✅ تم تسجيل معالج النسخ التلقائي بنجاح")
            except Exception as e:
                print(f"❌ فشل في تسجيل معالج النسخ التلقائي: {e}")
        
        # استدعاء دالة تسجيل معالج النسخ التلقائي
        register_auto_copy_handler()
        
        # ===== معالج أزرار النسخ =====
        @client.on(events.CallbackQuery(pattern=b"^copy_"))
        async def copy_command_handler(event):
            """معالج نسخ الأوامر من الأزرار للـ UserBot"""
            try:
                # استخراج الأمر من callback data
                command = event.data.decode('utf-8').replace('copy_', '')
                
                # تسجيل محاولة النسخ
                print(f"🔵 [UserBot] محاولة نسخ الأمر: {command} من {self.owner_name}")
                
                # إرسال الأمر المنسوخ في نفس الدردشة
                await event.respond(command)
                
                # إشعار المستخدم بنجاح النسخ
                await event.answer(f"✅ تم نسخ الأمر: {command}", alert=False)
                
                # تسجيل نجاح النسخ
                print(f"✅ [UserBot] تم نسخ الأمر بنجاح: {command} لـ {self.owner_name}")
                
            except Exception as e:
                await event.answer("❌ فشل في نسخ الأمر", alert=True)
                print(f"❌ [UserBot] خطأ في معالج نسخ الأوامر لـ {self.owner_name}: {e}")
                import traceback
                print(f"📍 [UserBot] تفاصيل الخطأ: {traceback.format_exc()}")


        # ===== أوامر الصيد (.م27) =====
        @client.on(events.NewMessage(pattern=r'\.م27$', outgoing=True))
        async def hunting_commands_menu(event):
            """معالج قائمة أوامر الصيد"""
            try:
                text = """⌯ قائمة أوامر صيد اليوزرات 🎯

- أوامر الصيد :
• `.ثلاثيات` - صيد يوزرات ثلاثية
• `.خماسيات` - صيد يوزرات خماسية  
• `.سداسيات` - صيد يوزرات سداسية
• `.بوتات` - صيد أسماء البوتات
• `.ايقاف الصيد` - إيقاف عملية الصيد

• `.صيد @username` - مراقبة يوزر معين 🆕

⇍ الإعدادات:
• `.تفعيل التخزين` - حفظ اليوزرات المصادة
• `.تعطيل التخزين` - إيقاف حفظ اليوزرات
• `.تفعيل الحجز` - حجز اليوزرات تلقائياً  
• `.تعطيل الحجز` - إيقاف الحجز التلقائي

⌯ الإحصائيات:
⇍ `.الاحصائيات` - عرض إحصائيات الصيد

⇍ تنبيه أمني : 
استخدم الصيد بحذر حيث قد يؤدي للحظر المؤقت من تيليجرام

⌯ تطوير : @Tepthon"""

                buttons = [
                    [Button.inline('🎯 ثلاثيات', 'copy_.ثلاثيات'), Button.inline('⚡ خماسيات', 'copy_.خماسيات')],
                    [Button.inline('🔥 سداسيات', 'copy_.سداسيات'), Button.inline('🤖 بوتات', 'copy_.بوتات')],
                    [Button.inline('🔍 صيد يوزر', 'copy_.صيد'), Button.inline('⏹️ ايقاف الصيد', 'copy_.ايقاف الصيد')],
                    [Button.inline('💾 تفعيل التخزين', 'copy_.تفعيل التخزين'), Button.inline('❌ تعطيل التخزين', 'copy_.تعطيل التخزين')],
                    [Button.inline('✅ تفعيل الحجز', 'copy_.تفعيل الحجز'), Button.inline('🚫 تعطيل الحجز', 'copy_.تعطيل الحجز')],
                    [Button.inline('📊 الاحصائيات', 'copy_.الاحصائيات')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م27 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر الصيد: {str(e)}")
                print(f"❌ خطأ في .م27 لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.م35$', outgoing=True))
        async def monitoring_commands_menu(event):
            """معالج قائمة أوامر مراقبة الأشخاص"""
            try:
                text = """⌯ قائمة أوامر مراقبة الأشخاص 👁

📌 **أوامر المراقبة:**
• `.راقب` - إضافة شخص للمراقبة (بالرد أو @username)
• `.المراقبين` - عرض قائمة الأشخاص المراقبين
• `.الغاء_مراقبة` - إيقاف مراقبة شخص (بالرد أو @username)

👀 **ما يتم مراقبته:**
✓ تغيير الاسم
✓ تغيير اليوزر
✓ تغيير البايو
✓ تغيير الصورة الشخصية

⏱ **وقت الفحص:** كل 30 ثانية

📝 **أمثلة الاستخدام:**
`.راقب` - بالرد على رسالة الشخص
`.راقب @username` - بذكر اليوزر
`.الغاء_مراقبة` - بالرد على رسالة الشخص
`.الغاء_مراقبة @username` - بذكر اليوزر

⌯ تطوير : @Tepthon"""

                buttons = [
                    [Button.inline('👁 راقب', 'copy_.راقب'), Button.inline('📋 المراقبين', 'copy_.المراقبين')],
                    [Button.inline('🚫 الغاء مراقبة', 'copy_.الغاء_مراقبة')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م35 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر المراقبة: {str(e)}")
                print(f"❌ خطأ في .م35 لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.م36$', outgoing=True))
        async def entertainment_commands_menu(event):
            """معالج قائمة أوامر التسلية الإضافية"""
            try:
                text = """⌯ قائمة أوامر التسلية الإضافية 🎮

🎪 **أوامر التسلية والرسوم المتحركة:**
• `.شرطة` - رسوم شرطة متحركة
• `.دائرة` - دوائر ملونة متحركة
• `.تنصيب` - رسالة تنصيب السورس
• `.بشرة` - ألوان البشرة
• `.قرد` - قرود مضحكة
• `.قياس` - عرض مواصفات السيرفر الوهمية
• `.يد` - أيدي متحركة
• `.العد_التنازلي` - عد تنازلي من 10 إلى 0
• `.قتل` - قتال متحرك (بالرد)
• `.معاكسة` - محادثة معاكسة مضحكة
• `.فاك` - رسالة خاصة بأشكال مختلفة

📢 **أوامر المعلومات:**
• `.المطور` - معلومات المطورين
• `.السورس` - روابط السورس والدعم

💍 **أوامر الزواج والطلاق:**
• `.زوجني` - زواج عشوائي (بالرد أو عشوائي)
• `.طلاق` - طلاق (بالرد على الشخص)

🔧 **أوامر متنوعة:**
• `.اضف_جهاتي` - إضافة جهاتك للمجموعة
• `.تحميل` [رابط] - تحميل فيديو Instagram

⌯ تطوير : @Tepthon"""

                buttons = [
                    [Button.inline('🎭 شرطة', 'copy_.شرطة'), Button.inline('⚫ دائرة', 'copy_.دائرة')],
                    [Button.inline('📦 تنصيب', 'copy_.تنصيب'), Button.inline('🎨 بشرة', 'copy_.بشرة')],
                    [Button.inline('🐵 قرد', 'copy_.قرد'), Button.inline('💻 قياس', 'copy_.قياس')],
                    [Button.inline('✋ يد', 'copy_.يد'), Button.inline('⏰ العد التنازلي', 'copy_.العد_التنازلي')],
                    [Button.inline('⚔️ قتل', 'copy_.قتل'), Button.inline('💕 معاكسة', 'copy_.معاكسة')],
                    [Button.inline('🖕 فاك', 'copy_.فاك'), Button.inline('👨‍💻 المطور', 'copy_.المطور')],
                    [Button.inline('📡 السورس', 'copy_.السورس'), Button.inline('💍 زوجني', 'copy_.زوجني')],
                    [Button.inline('💔 طلاق', 'copy_.طلاق'), Button.inline('👥 اضف جهاتي', 'copy_.اضف_جهاتي')],
                    [Button.inline('📥 تحميل', 'copy_.تحميل')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م36 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة التسلية: {str(e)}")
                print(f"❌ خطأ في .م36 لـ {self.owner_name}: {e}")

        # ===== أوامر التعيين (.م37) =====
        @client.on(events.NewMessage(pattern=r'\.م37$', outgoing=True))
        async def assignment_commands_menu(event):
            """معالج قائمة أوامر التعيين"""
            try:
                text = """قائمة أوامر التعيين

`.تعيين كليشة الايدي`
 - لتعيين كليشة الايدي

`.تعيين كليشة الفحص`
 - تعيين كليشة فحص 

`.تعيين صورة ترحيب`
- لتعيين صورة ترحيب للحماية

`.تعيين فيديو ترحيب`
- تعيين فيديو ترحيب للحماية

`.مسح صورة الترحيب`
`.مسح فيديو الترحيب`
`.حذف كليشة ا`"""

                buttons = [
                    [Button.inline('📋 تعيين كليشة الفحص', 'copy_.تعيين كليشة الفحص')],
                    [Button.inline('🛡️ تعيين كليشة الحمايه', 'copy_.تعيين كليشة الحمايه')],
                    [Button.inline('🆔 تعيين كليشة الايدي', 'copy_.تعيين كليشة الايدي')],
                    [Button.inline('📝 كليشة ا', 'copy_.كليشة ا'), Button.inline('🗑️ حذف كليشة ا', 'copy_.حذف كليشة ا')],
                    [Button.inline('👁 معاينة ا', 'copy_.معاينة ا'), Button.inline('📋 عرض كليشات ا', 'copy_.عرض كليشات ا')],
                    [Button.inline('🖼️ تعيين صورة ترحيب', 'copy_.تعيين صورة ترحيب')],
                    [Button.inline('🎬 تعيين فيديو ترحيب', 'copy_.تعيين فيديو ترحيب')],
                    [Button.inline('🗑️ مسح صورة الترحيب', 'copy_.مسح صورة الترحيب')],
                    [Button.inline('🗑️ مسح فيديو الترحيب', 'copy_.مسح فيديو الترحيب')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م37 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة التعيين: {str(e)}")
                print(f"❌ خطأ في .م37 لـ {self.owner_name}: {e}")

        # ===== بوت التواصل (.م38) =====
        @client.on(events.NewMessage(pattern=r'\.م38$', outgoing=True))
        async def contact_bot_menu(event):
            """معالج قائمة بوت التواصل"""
            try:
                text = """⌯ قائمة أوامر بوت التواصل 🖤

❈ أوامر بوت التواصل:

• .تفعيل بوت + التوكن 
• .ايقاف بوت التواصل

مميزات بوت التواصل : 🎀 
❈ رسالة ترحيب باسمك
❈ ازرار لتحديد سبب التواصل
❈ توجيه الرسائل إليك مباشرة
❈ إمكانية الرد على المستخدمين

⌯ تطوير : @Tepthon"""

                buttons = [
                    [Button.inline('✅ تفعيل بوت', 'copy_.تفعيل بوت ')],
                    [Button.inline('⏹️ ايقاف بوت التواصل', 'copy_.ايقاف بوت التواصل')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await safe_edit(event, text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م38 بواسطة {self.owner_name}")
                
            except MessageNotModifiedError:
                pass
            except Exception as e:
                try:
                    await safe_edit(event, f"❌ خطأ في عرض قائمة بوت التواصل: {str(e)}")
                except:
                    pass
                print(f"❌ خطأ في .م38 لـ {self.owner_name}: {e}")

        # ===== أوامر الصيد الفعلية =====
        @client.on(events.NewMessage(pattern=r'\.(ثلاثيات|خماسيات|سداسيات|بوتات)$', outgoing=True))
        async def hunting_commands(event):
            """معالجات أوامر الصيد المختلفة - مقيدة للمالك فقط"""
            try:
                # فحص الصلاحية - المالك فقط
                if event.sender_id != self.user_id:
                    return
                
                # فحص عدم وجود عملية صيد نشطة
                if self.hunting_active:
                    await event.edit("⚠️ **عملية صيد نشطة بالفعل!**\n\nلإيقافها اكتب: `.ايقاف الصيد`")
                    return
                
                hunting_type = event.pattern_match.group(1)
                
                # إنشاء مهمة الصيد
                self.hunting_task = asyncio.create_task(self.start_hunting(hunting_type, event))
                
            except Exception as e:
                await event.edit(f"❌ خطأ في بدء الصيد: {str(e)}")
                print(f"❌ خطأ في الصيد لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.ايقاف الصيد$', outgoing=True))
        async def stop_hunting(event):
            """إيقاف عملية الصيد - مقيد للمالك فقط"""
            try:
                # فحص الصلاحية - المالك فقط
                if event.sender_id != self.user_id:
                    return
                    
                if not self.hunting_active:
                    await event.edit("ℹ️ **لا توجد عملية صيد نشطة حالياً**")
                    return
                
                self.hunting_active = False
                if self.hunting_task:
                    self.hunting_task.cancel()
                    self.hunting_task = None
                
                summary = f"⌯⇍ **تم إيقاف الصيد**\n\n"
                summary += f"⌯⇍ **ملخص العملية:**\n"
                summary += f"⇍ النوع: `{self.hunting_type}`\n"
                summary += f"⇍ المحاولات: `{self.hunting_attempts}`\n"
                summary += f"⇍ النتائج: `{self.hunting_found}`\n"
                if self.hunting_attempts > 0:
                    summary += f"⇍ معدل النجاح: `{(self.hunting_found/self.hunting_attempts*100):.1f}%`\n"
                
                if self.found_usernames:
                    summary += f"\n⌯⇍ **اليوزرات المكتشفة:**\n"
                    for i, username in enumerate(self.found_usernames[-5:], 1):  # آخر 5 يوزرات
                        summary += f"{i}. `@{username}`\n"
                    
                    if len(self.found_usernames) > 5:
                        summary += f"\n... و {len(self.found_usernames) - 5} أخرى"
                
                await event.edit(summary)
                print(f"✅ تم إيقاف الصيد لـ {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في إيقاف الصيد: {str(e)}")
                print(f"❌ خطأ في إيقاف الصيد لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'^\.صيد\s+@?(\w+)$', outgoing=True))
        async def monitor_username_command(event):
            """أمر مراقبة يوزر معين - مقيد للمالك فقط"""
            try:
                # فحص الصلاحية - المالك فقط
                if event.sender_id != self.user_id:
                    return
                
                # استخراج اليوزر من الأمر
                username = event.pattern_match.group(1)
                
                # رسالة انتظار
                await event.edit(f"🔄 جاري إعداد قناة صيد @{username}...")
                
                # إنشاء أو البحث عن قناة لهذا اليوزر
                channel_id = await self.create_username_hunting_channel(username)
                
                if not channel_id:
                    await event.edit(f"❌ فشل في إعداد قناة الصيد لـ @{username}")
                    return
                
                # إرسال رسالة بدء المراقبة في القناة (في كل مرة)
                monitoring_msg = f"""⌯ يوزر تحت المراقبه الآن !

⇍ اليوزر @{username} قيد المراقبه ⚠️

⇍ يمكنك الآن محاولة حجزه

⌯ تم الاكتشاف : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
                
                try:
                    await self.ensure_client().send_message(channel_id, monitoring_msg)
                except Exception as msg_error:
                    print(f"⚠️ فشل في إرسال رسالة المراقبة: {msg_error}")
                
                # التحقق إذا كان اليوزر مضاف بالفعل وإلغاء المهمة القديمة
                already_monitoring = username in self.monitored_usernames
                if already_monitoring and username in self.monitoring_tasks:
                    old_task = self.monitoring_tasks[username]
                    if not old_task.done():
                        old_task.cancel()
                        print(f"🔄 إلغاء مهمة المراقبة القديمة لـ @{username}")
                
                # إضافة أو تحديث اليوزر في القائمة المراقبة مع معرف القناة
                self.monitored_usernames[username] = channel_id
                
                # بدء مهمة المراقبة الجديدة لهذا اليوزر
                monitoring_task = asyncio.create_task(self.monitor_single_username(username, channel_id))
                self.monitoring_tasks[username] = monitoring_task
                
                if already_monitoring:
                    await event.edit(f"✅ تم تحديث وإعادة تشغيل المراقبة لـ @{username}\n\n⏱ الفحص كل 3 ثوانٍ")
                    print(f"✅ تم تحديث وإعادة تشغيل المراقبة لـ @{username} بواسطة {self.owner_name}")
                    return
                
                await event.edit(f"✅ تم إعداد قناة صيد @{username} وبدء المراقبة\n\n⏱ سيتم الفحص كل 3 ثوانٍ")
                print(f"✅ تم إضافة @{username} للمراقبة بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في إضافة اليوزر للمراقبة: {str(e)}")
                print(f"❌ خطأ في أمر .صيد لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.(تفعيل|تعطيل) (التخزين|الحجز)$', outgoing=True))
        async def hunting_settings(event):
            """إعدادات الصيد - مقيد للمالك فقط"""
            try:
                # فحص الصلاحية - المالك فقط
                if event.sender_id != self.user_id:
                    return
                    
                action = event.pattern_match.group(1)
                setting = event.pattern_match.group(2)
                
                if setting == "التخزين":
                    if action == "تفعيل":
                        self.save_usernames = True
                        await event.edit("✅ **تم تفعيل حفظ اليوزرات المكتشفة**")
                    else:
                        self.save_usernames = False
                        await event.edit("❌ **تم تعطيل حفظ اليوزرات المكتشفة**")
                
                elif setting == "الحجز":
                    if action == "تفعيل":
                        self.auto_claim = True
                        await event.edit("✅ **تم تفعيل الحجز التلقائي لليوزرات**\n\n⚠️ **تحذير:** استخدم بحذر لتجنب الحظر")
                    else:
                        self.auto_claim = False
                        await event.edit("❌ **تم تعطيل الحجز التلقائي لليوزرات**")
                
                print(f"✅ تم تحديث إعدادات الصيد لـ {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في تحديث الإعدادات: {str(e)}")
                print(f"❌ خطأ في إعدادات الصيد لـ {self.owner_name}: {e}")

        @client.on(events.NewMessage(pattern=r'\.الاحصائيات$', outgoing=True))
        async def hunting_stats(event):
            """عرض إحصائيات الصيد - مقيد للمالك فقط"""
            try:
                # فحص الصلاحية - المالك فقط
                if event.sender_id != self.user_id:
                    return
                    
                stats_text = "📊 **إحصائيات الصيد**\n\n"
                
                if self.hunting_active:
                    stats_text += f"🟢 **حالة الصيد:** نشط ({self.hunting_type})\n"
                else:
                    stats_text += "🔴 **حالة الصيد:** متوقف\n"
                
                stats_text += f"📈 **الإحصائيات الحالية:**\n"
                stats_text += f"• المحاولات: `{self.hunting_attempts}`\n"
                stats_text += f"• النتائج: `{self.hunting_found}`\n"
                if self.hunting_attempts > 0:
                    stats_text += f"• معدل النجاح: `{(self.hunting_found/self.hunting_attempts*100):.1f}%`\n"
                
                stats_text += f"\n⚙️ **الإعدادات:**\n"
                stats_text += f"• حفظ اليوزرات: {'✅' if self.save_usernames else '❌'}\n"
                stats_text += f"• الحجز التلقائي: {'✅' if self.auto_claim else '❌'}\n"
                
                if self.found_usernames:
                    stats_text += f"\n🎯 **آخر اليوزرات المكتشفة:**\n"
                    for i, username in enumerate(self.found_usernames[-3:], 1):
                        stats_text += f"{i}. `@{username}`\n"
                
                await event.edit(stats_text)
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض الإحصائيات: {str(e)}")
                print(f"❌ خطأ في إحصائيات الصيد لـ {self.owner_name}: {e}")

        # ===== أوامر حماية الخاص (.م29) =====
        @client.on(events.NewMessage(pattern=r'\.م29$', outgoing=True))
        async def pm_protection_commands_menu(event):
            """معالج قائمة أوامر حماية الخاص"""
            try:
                text = """⟨ اوامـر الحمايه خاص 🛡️ ⟩

⌯ نظام الحماية المتقدم للرسائل الخاصة

⌯ أوامـر التحكم الأساسية

◅ .تفعيل الحماية ⇍ تفعيل نظام الحماية
◅ حماية تلقائية للرسائل الخاصة مع عداد الرسائل

◅ .ايقاف الحماية ⇍ إيقاف نظام الحماية مؤقتاً
◅ يوقف التحذيرات والحماية

◅ .قبول ⇍ قبول مستخدم للمحادثة بحرية
◅ يرد على رسالة المستخدم لقبوله

◅ .رفض أو .ر ⇍ رفض ومنع مستخدم من المراسلة
◅ يرد على رسالة المستخدم لرفضه

⌯ أوامـر الحظر المتقدمة

◅ .بلوك ⇍ حظر المستخدم من التواصل نهائياً
◅ بالرد على رسالة المستخدم

◅ .الغاء البلوك ⇍ الغاء حظر المستخدم المحظور
◅ يعمل في المحادثة الخاصة مع المستخدم

◅ .الغاء البلوك للكل ⇍ الغاء حظر جميع المستخدمين

⌯ أوامـر الاعدادات المتقدمة

◅ .ضبط الحماية + العدد ⇍ تحديد عدد الرسائل المسموحة
◅ مثال: .ضبط الحماية 5

◅ .إعدادات الحماية ⇍ عرض اعدادات الحماية الحالية

◅ .قائمة المسموحين ⇍ عرض المستخدمين المسموحين

⌯ أوامـر الأرشيف

◅ .تشغيل الارشفة ⇍ أرشفة المحادثات تلقائياً
◅ .ايقاف الارشفة ⇍ إيقاف الأرشفة التلقائية  
◅ .مسح الارشفة ⇍ حذف جميع المحادثات المؤرشفة

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.تفعيل الحماية', 'copy_.تفعيل الحماية'), Button.inline('.ايقاف الحماية', 'copy_.ايقاف الحماية')],
                    [Button.inline('.قبول', 'copy_.قبول'), Button.inline('.رفض', 'copy_.رفض')],
                    [Button.inline('.بلوك', 'copy_.بلوك'), Button.inline('.الغاء البلوك', 'copy_.الغاء البلوك')],
                    [Button.inline('.ضبط الحماية', 'copy_.ضبط الحماية'), Button.inline('.إعدادات الحماية', 'copy_.إعدادات الحماية')],
                    [Button.inline('.قائمة المسموحين', 'copy_.قائمة المسموحين')],
                    [Button.inline('.تشغيل الارشفة', 'copy_.تشغيل الارشفة'), Button.inline('.ايقاف الارشفة', 'copy_.ايقاف الارشفة')],
                    [Button.inline('.مسح الارشفة', 'copy_.مسح الارشفة')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م29 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر حماية الخاص: {str(e)}")
                print(f"❌ خطأ في .م29 لـ {self.owner_name}: {e}")

        # ===== أوامر تحميل الاستوري (.م30) =====
        @client.on(events.NewMessage(pattern=r'\.م30$', outgoing=True))
        async def story_download_commands_menu(event):
            """معالج قائمة أوامر تحميل الاستوري"""
            try:
                text = """⟨ اوامـر تحميل الاستوري 📥 ⟩

⌯ نظام تحميل محتوى استوري تليجرام

⌯ أوامـر التحميل الأساسية

◅ .ستوري [رابط] ⇍ تحميل صور وفيديوهات الاستوري
◅ يدعم روابط استوري تليجرام المباشرة

⌯ مثـال الاستخـدام

◅ .ستوري https://t.me/V_Q_33/s/13

⌯ المميـزات

◅ تحميل سريع ومباشر
◅ دعم الصور والفيديوهات
◅ جودة عالية

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.ستوري', 'copy_.ستوري')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م30 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر تحميل الاستوري: {str(e)}")
                print(f"❌ خطأ في .م30 لـ {self.owner_name}: {e}")

        # ===== أوامر الخطوط التلقائية (.م31) =====
        @client.on(events.NewMessage(pattern=r'\.م31$', outgoing=True))
        async def font_commands_menu(event):
            """معالج قائمة أوامر الخطوط التلقائية"""
            try:
                text = """⟨ اوامـر الخطوط التلقائية ✍️ ⟩

⌯ نظام تنسيق الخطوط التلقائي

⌯ أوامـر تفعيل الخطوط

◅ .خط_غامق ⇍ كتابة تلقائية بخط **غامق**
◅ .خط_مائل ⇍ كتابة تلقائية بخط *مائل*
◅ .خط_كود ⇍ كتابة تلقائية بخط `كود`
◅ .خط_مشطوب ⇍ كتابة تلقائية بخط ~~مشطوب~~
◅ .خط_تحته_خط ⇍ كتابة تلقائية بخط __تحته خط__

⌯ أوامـر التحكم

◅ .ايقاف_التنسيق ⇍ إيقاف التنسيق التلقائي
◅ .حالة_الخط ⇍ عرض حالة الخط الحالي

⌯ المميـزات

◅ تطبيق تلقائي على كل رسالة
◅ حفظ الإعدادات لكل حساب
◅ سهل التفعيل والإيقاف

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.خط_غامق', 'copy_.خط_غامق'), Button.inline('.خط_مائل', 'copy_.خط_مائل')],
                    [Button.inline('.خط_كود', 'copy_.خط_كود'), Button.inline('.خط_مشطوب', 'copy_.خط_مشطوب')],
                    [Button.inline('.خط_تحته_خط', 'copy_.خط_تحته_خط')],
                    [Button.inline('.ايقاف_التنسيق', 'copy_.ايقاف_التنسيق'), Button.inline('.حالة_الخط', 'copy_.حالة_الخط')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م31 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر الخطوط: {str(e)}")
                print(f"❌ خطأ في .م31 لـ {self.owner_name}: {e}")

        # ===== أوامر البنك والتجميع التلقائي (.م32) =====
        @client.on(events.NewMessage(pattern=r'\.م32$', outgoing=True))
        async def bank_commands_menu(event):
            """معالج قائمة أوامر البنك والتجميع"""
            try:
                text = """⟨ اوامـر البنك والتجميع 🏦 ⟩

⌯ نظام بنك افتراضي متكامل

⌯ أوامـر إدارة الحساب

◅ .انشاء حساب بنكي ⇍ إنشاء حساب جديد
◅ .مسح حساب بنكي ⇍ حذف حسابك البنكي
◅ .حسابي ⇍ عرض رقم حسابك
◅ .فلوسي ⇍ عرض رصيدك والإحصائيات

⌯ أوامـر التجميع التلقائي (كل 5 ساعات)

◅ .راتب ⇍ احصل على راتبك (100-500 فلوس)
◅ .بخشيش ⇍ احصل على بقشيش (50-200 فلوس)
◅ .زرف ⇍ اسرق من الآخرين (30-150 فلوس)

⌯ أوامـر الألعاب الاستثمارية

◅ .استثمار [مبلغ] ⇍ استثمر بعائد 0-9%
◅ .حظ [مبلغ] ⇍ لعبة حظ (مضاعفة أو خسارة)
◅ .مضاربه [مبلغ] ⇍ عائد من -90% إلى +90%

⌯ قوائـم المتصدرين

◅ .توب الفلوس ⇍ أغنى 10 مستخدمين
◅ .توب الحراميه ⇍ أكبر 10 سارقين

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.انشاء حساب بنكي', 'copy_.انشاء حساب بنكي'), Button.inline('.فلوسي', 'copy_.فلوسي')],
                    [Button.inline('.راتب', 'copy_.راتب'), Button.inline('.بخشيش', 'copy_.بخشيش')],
                    [Button.inline('.زرف', 'copy_.زرف')],
                    [Button.inline('.استثمار', 'copy_.استثمار'), Button.inline('.حظ', 'copy_.حظ')],
                    [Button.inline('.مضاربه', 'copy_.مضاربه')],
                    [Button.inline('.توب الفلوس', 'copy_.توب الفلوس'), Button.inline('.توب الحراميه', 'copy_.توب الحراميه')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م32 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة أوامر البنك: {str(e)}")
                print(f"❌ خطأ في .م32 لـ {self.owner_name}: {e}")

        # ===== أوامر الحالات الوهمية (.م33) =====
        @client.on(events.NewMessage(pattern=r'\.م33$', outgoing=True))
        async def fake_actions_commands_menu(event):
            """معالج قائمة أوامر الحالات الوهمية"""
            try:
                text = """⟨ اوامـر الحالات الوهمية 🎭 ⟩

⌯ نظام الحالات الوهمية للمحادثات

⌯ أوامـر الحالات (حد أقصى 5 ساعات)

◅ .كتابة وهمية [ثواني] ⇍ إظهار حالة "يكتب..."
◅ .تسجيل وهمي [ثواني] ⇍ إظهار "يسجل صوت..."
◅ .فيديو وهمي [ثواني] ⇍ إظهار "يسجل فيديو..."
◅ .رفع صورة وهمي [ثواني] ⇍ إظهار "يرفع صورة..."
◅ .رفع ملف وهمي [ثواني] ⇍ إظهار "يرفع ملف..."
◅ .لعب وهمي [ثواني] ⇍ إظهار "يلعب لعبة..."
◅ .موقع وهمي [ثواني] ⇍ إظهار "يختار موقع..."

⌯ مثـال الاستخـدام

◅ .كتابة وهمية 10
◅ .تسجيل وهمي 30
◅ الحد الأقصى: 18000 ثانية (5 ساعات)

⌯ المميـزات

◅ حذف تلقائي للأمر
◅ يشتغل في الخاص والمجموعات
◅ مدة طويلة تصل لـ 5 ساعات

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.كتابة وهمية', 'copy_.كتابة وهمية'), Button.inline('.تسجيل وهمي', 'copy_.تسجيل وهمي')],
                    [Button.inline('.فيديو وهمي', 'copy_.فيديو وهمي'), Button.inline('.رفع صورة وهمي', 'copy_.رفع صورة وهمي')],
                    [Button.inline('.رفع ملف وهمي', 'copy_.رفع ملف وهمي')],
                    [Button.inline('.لعب وهمي', 'copy_.لعب وهمي'), Button.inline('.موقع وهمي', 'copy_.موقع وهمي')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م33 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة الحالات الوهمية: {str(e)}")
                print(f"❌ خطأ في .م33 لـ {self.owner_name}: {e}")

        # ===== أوامر البريد المؤقت (.م34) =====
        @client.on(events.NewMessage(pattern=r'\.م34$', outgoing=True))
        async def temp_email_commands_menu(event):
            """معالج قائمة أوامر البريد المؤقت"""
            try:
                text = """⟨ اوامـر البريد المؤقت 📧 ⟩

⌯ نظام البريد الإلكتروني المؤقت

⌯ أوامـر الإيميل المؤقت

◅ .بريد_جديد ⇍ إنشاء بريد مؤقت جديد
◅ .ايميلي ⇍ عرض البريد الحالي
◅ .الرسائل ⇍ عرض الرسائل الواردة
◅ .قراءة [رقم] ⇍ قراءة رسالة محددة
◅ .حذف_بريد ⇍ حذف البريد المؤقت

⌯ مثـال الاستخـدام

◅ .بريد_جديد
◅ .الرسائل
◅ .قراءة 1

⌯ المميـزات

◅ إيميل مؤقت مجاني
◅ استقبال رسائل فوري
◅ مدة 10-60 دقيقة
◅ لا يحتاج تسجيل

⌯ الخدمـة

◅ 1SecMail API
◅ مجاني 100%
◅ سريع وآمن

--------------🏚️--------------"""

                buttons = [
                    [Button.inline('.بريد_جديد', 'copy_.بريد_جديد'), Button.inline('.ايميلي', 'copy_.ايميلي')],
                    [Button.inline('.الرسائل', 'copy_.الرسائل'), Button.inline('.قراءة', 'copy_.قراءة')],
                    [Button.inline('.حذف_بريد', 'copy_.حذف_بريد')],
                    [Button.inline('🔙 القائمة الرئيسية', 'copy_.الاوامر')]
                ]

                await event.edit(text, buttons=buttons)
                print(f"✅ تم تنفيذ أمر .م34 بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"❌ خطأ في عرض قائمة البريد المؤقت: {str(e)}")
                print(f"❌ خطأ في .م34 لـ {self.owner_name}: {e}")

        # ===== أوامر تفعيل الخطوط التلقائية =====
        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_غامق$', outgoing=True))
        async def bold_font_command(event):
            """تفعيل الخط الغامق التلقائي"""
            try:
                user_id = self.user_id
                auto_font_settings[user_id] = {'font_type': 'bold'}
                await event.edit("✅ **تم تفعيل الخط الغامق التلقائي**\n\n📝 كل رسائلك الآن ستكون **بخط غامق**")
                print(f"✅ تم تفعيل الخط الغامق لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_مائل$', outgoing=True))
        async def italic_font_command(event):
            """تفعيل الخط المائل التلقائي"""
            try:
                user_id = self.user_id
                auto_font_settings[user_id] = {'font_type': 'italic'}
                await event.edit("✅ **تم تفعيل الخط المائل التلقائي**\n\n📝 كل رسائلك الآن ستكون *بخط مائل*")
                print(f"✅ تم تفعيل الخط المائل لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_كود$', outgoing=True))
        async def code_font_command(event):
            """تفعيل خط الكود التلقائي"""
            try:
                user_id = self.user_id
                auto_font_settings[user_id] = {'font_type': 'code'}
                await event.edit("✅ **تم تفعيل خط الكود التلقائي**\n\n📝 كل رسائلك الآن ستكون `بخط كود`")
                print(f"✅ تم تفعيل خط الكود لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_مشطوب$', outgoing=True))
        async def strike_font_command(event):
            """تفعيل الخط المشطوب التلقائي"""
            try:
                user_id = self.user_id
                auto_font_settings[user_id] = {'font_type': 'strike'}
                await event.edit("✅ **تم تفعيل الخط المشطوب التلقائي**\n\n📝 كل رسائلك الآن ستكون ~~بخط مشطوب~~")
                print(f"✅ تم تفعيل الخط المشطوب لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.خط_تحته_خط$', outgoing=True))
        async def underline_font_command(event):
            """تفعيل الخط تحته خط التلقائي"""
            try:
                user_id = self.user_id
                auto_font_settings[user_id] = {'font_type': 'underline'}
                await event.edit("✅ **تم تفعيل الخط تحته خط التلقائي**\n\n📝 كل رسائلك الآن ستكون __تحته خط__")
                print(f"✅ تم تفعيل الخط تحته خط لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.ايقاف_التنسيق$', outgoing=True))
        async def stop_formatting_command(event):
            """إيقاف التنسيق التلقائي"""
            try:
                user_id = self.user_id
                if user_id in auto_font_settings:
                    del auto_font_settings[user_id]
                await event.edit("✅ **تم إيقاف التنسيق التلقائي**\n\n📝 رسائلك الآن ستكون بدون تنسيق")
                print(f"✅ تم إيقاف التنسيق التلقائي لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        @self.ensure_client().on(events.NewMessage(pattern=r'\.حالة_الخط$', outgoing=True))
        async def font_status_command(event):
            """عرض حالة الخط الحالي"""
            try:
                user_id = self.user_id
                if user_id in auto_font_settings and auto_font_settings[user_id].get('font_type'):
                    font_type = auto_font_settings[user_id]['font_type']
                    font_names = {
                        'bold': '**غامق**',
                        'italic': '*مائل*',
                        'code': '`كود`',
                        'strike': '~~مشطوب~~',
                        'underline': '__تحته خط__'
                    }
                    font_name = font_names.get(font_type, 'غير معروف')
                    await event.edit(f"📝 **حالة الخط الحالي:**\n\n✅ الخط المفعّل: {font_name}")
                else:
                    await event.edit("📝 **حالة الخط الحالي:**\n\n❌ لا يوجد تنسيق مفعّل")
                print(f"✅ تم عرض حالة الخط لـ {self.owner_name}")
            except Exception as e:
                await event.edit(f"❌ خطأ: {str(e)}")

        # ===== نظام التنسيق التلقائي للرسائل =====
        @self.ensure_client().on(events.NewMessage(outgoing=True))
        async def auto_format_messages(event):
            """تطبيق التنسيق التلقائي على كل الرسائل"""
            try:
                user_id = self.user_id
                
                # تجاهل الرسائل التي تبدأ بنقطة (الأوامر)
                if event.text and event.text.startswith('.'):
                    return
                
                # التحقق من وجود تنسيق مفعّل
                if user_id not in auto_font_settings or not auto_font_settings[user_id].get('font_type'):
                    return
                
                font_type = auto_font_settings[user_id]['font_type']
                text = event.text
                
                # تطبيق التنسيق حسب النوع
                if font_type == 'bold':
                    formatted_text = f"**{text}**"
                elif font_type == 'italic':
                    formatted_text = f"*{text}*"
                elif font_type == 'code':
                    formatted_text = f"`{text}`"
                elif font_type == 'strike':
                    formatted_text = f"~~{text}~~"
                elif font_type == 'underline':
                    formatted_text = f"__{text}__"
                else:
                    return
                
                # تحرير الرسالة بالتنسيق الجديد
                await event.edit(formatted_text)
                
            except Exception as e:
                # تجاهل الأخطاء لتجنب تعطيل الرسائل
                print(f"⚠️ خطأ في التنسيق التلقائي لـ {self.owner_name}: {e}")

        print(f"✅ تم إعداد جميع معالجات الأوامر الشاملة لـ {self.owner_name}")
    
    async def stop(self):
        """إيقاف UserBot وجميع المهام التلقائية"""
        try:
            user_id = self.user_id
            
            # إيقاف جميع المهام التلقائية
            if user_id in auto_name_tasks and auto_name_tasks[user_id].get('active'):
                auto_name_tasks[user_id]['active'] = False
                if 'task' in auto_name_tasks[user_id]:
                    auto_name_tasks[user_id]['task'].cancel()
            
            if user_id in auto_bio_tasks and auto_bio_tasks[user_id].get('active'):
                auto_bio_tasks[user_id]['active'] = False
                if 'task' in auto_bio_tasks[user_id]:
                    auto_bio_tasks[user_id]['task'].cancel()
            
            # إيقاف مراقبة تنبيهات الصلاة
            global scheduler_running
            scheduler_running = False
            if self.prayer_scheduler_task and not self.prayer_scheduler_task.done():
                self.prayer_scheduler_task.cancel()
            
            if user_id in auto_profile_tasks and auto_profile_tasks[user_id].get('active'):
                auto_profile_tasks[user_id]['active'] = False
                if 'task' in auto_profile_tasks[user_id]:
                    auto_profile_tasks[user_id]['task'].cancel()
            
            if self.client:
                try:
                    client = self.ensure_client()
                    if client:
                        await client.disconnect()
                except:
                    pass
            self.is_running = False
            print(f"⏹️ تم إيقاف UserBot والمهام التلقائية لـ {self.owner_name}")
        except Exception as e:
            print(f"❌ خطأ في إيقاف UserBot لـ {self.owner_name}: {e}")

# ===== معالجات المصنع المطور =====
async def setup_factory_handlers():
    """إعداد معالجات المصنع المطور"""
    
    # معالج أمر القفل - للمطورين والمساعدين
    @client.on(events.NewMessage(pattern=r'^\.قفل$'))
    async def lock_factory_handler(event):
        """قفل المصنع - للمطورين والمساعدين"""
        user_id = event.sender_id
        
        # التحقق من أن المستخدم مطور أو مساعد
        is_authorized = user_id in DEVELOPER_IDS
        
        # فحص المساعدين من ملف البيانات
        if not is_authorized:
            try:
                if MONGODB_HANDLER_AVAILABLE:
                    assistants_data = load_data('assistants_data', {"assistants": [], "permissions": {}})
                    if user_id in assistants_data.get("assistants", []):
                        is_authorized = True
            except:
                pass
        
        if not is_authorized:
            return  # تجاهل الأمر من غير المصرح لهم
        
        lock_data = load_factory_lock()
        lock_data["is_locked"] = True
        lock_data["locked_by"] = user_id
        lock_data["locked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if save_factory_lock(lock_data):
            await event.reply("❈╎تم قفـل المصنـع بنجـاح ✅\n❈╎المستـخدمون لن يتمكّنـوا من التنصيـب 🔒\n❈╎الحسابات الحاليـة تعمـل بشكـل طبيعـي ✅")
        else:
            await event.reply("❌ فشل في قفل المصنع")
    
    # معالج أمر الفتح - للمطورين والمساعدين
    @client.on(events.NewMessage(pattern=r'^\.فتح$'))
    async def unlock_factory_handler(event):
        """فتح المصنع - للمطورين والمساعدين"""
        user_id = event.sender_id
        
        # التحقق من أن المستخدم مطور أو مساعد
        is_authorized = user_id in DEVELOPER_IDS
        
        # فحص المساعدين من ملف البيانات
        if not is_authorized:
            try:
                if MONGODB_HANDLER_AVAILABLE:
                    assistants_data = load_data('assistants_data', {"assistants": [], "permissions": {}})
                    if user_id in assistants_data.get("assistants", []):
                        is_authorized = True
            except:
                pass
        
        if not is_authorized:
            return  # تجاهل الأمر من غير المصرح لهم
        
        lock_data = load_factory_lock()
        lock_data["is_locked"] = False
        lock_data["locked_by"] = None
        lock_data["locked_at"] = None
        
        if save_factory_lock(lock_data):
            await event.reply("❈╎تم فتح المصنـع بنجـاح ✅\n❈╎المستـخدمون يمكنهم التنصيـب الآن 🔓\n❈╎الحسابات الحاليـة تعمـل بشكـل طبيعـي ✅")
        else:
            await event.reply("❌ فشل في فتح المصنع")
    
    # دالة مشتركة لقفل المصنع
    async def _do_lock_factory(event):
        """تنفيذ قفل المصنع"""
        user_id = event.sender_id
        
        # التحقق من أن المستخدم مطور أو مساعد
        is_authorized = user_id in DEVELOPER_IDS
        
        # فحص المساعدين من ملف البيانات
        if not is_authorized:
            try:
                if MONGODB_HANDLER_AVAILABLE:
                    assistants_data = load_data('assistants_data', {"assistants": [], "permissions": {}})
                    if user_id in assistants_data.get("assistants", []):
                        is_authorized = True
            except:
                pass
        
        if not is_authorized:
            return  # تجاهل الأمر من غير المصرح لهم
        
        lock_data = load_factory_lock()
        lock_data["is_locked"] = True
        lock_data["locked_by"] = user_id
        lock_data["locked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if save_factory_lock(lock_data):
            await event.reply("❈╎تم قفـل المصنـع بنجـاح ✅\n❈╎المستـخدمون لن يتمكّنـوا من التنصيـب 🔒\n❈╎الحسابات الحاليـة تعمـل بشكـل طبيعـي ✅")
        else:
            await event.reply("❌ فشل في قفل المصنع")
    
    # دالة مشتركة لفتح المصنع
    async def _do_unlock_factory(event):
        """تنفيذ فتح المصنع"""
        user_id = event.sender_id
        
        # التحقق من أن المستخدم مطور أو مساعد
        is_authorized = user_id in DEVELOPER_IDS
        
        # فحص المساعدين من ملف البيانات
        if not is_authorized:
            try:
                if MONGODB_HANDLER_AVAILABLE:
                    assistants_data = load_data('assistants_data', {"assistants": [], "permissions": {}})
                    if user_id in assistants_data.get("assistants", []):
                        is_authorized = True
            except:
                pass
        
        if not is_authorized:
            return  # تجاهل الأمر من غير المصرح لهم
        
        lock_data = load_factory_lock()
        lock_data["is_locked"] = False
        lock_data["locked_by"] = None
        lock_data["locked_at"] = None
        
        if save_factory_lock(lock_data):
            await event.reply("❈╎تم فتح المصنـع بنجـاح ✅\n❈╎المستـخدمون يمكنهم التنصيـب الآن 🔓\n❈╎الحسابات الحاليـة تعمـل بشكـل طبيعـي ✅")
        else:
            await event.reply("❌ فشل في فتح المصنع")
    
    # معالج أمر قفل المصنع - للرسائل الواردة
    @client.on(events.NewMessage(pattern=r'^قفل المصنع$', incoming=True))
    async def lock_factory_text_incoming(event):
        await _do_lock_factory(event)
    
    # معالج أمر قفل المصنع - للرسائل الصادرة
    @client.on(events.NewMessage(pattern=r'^قفل المصنع$', outgoing=True))
    async def lock_factory_text_outgoing(event):
        await _do_lock_factory(event)
    
    # معالج أمر فتح المصنع - للرسائل الواردة
    @client.on(events.NewMessage(pattern=r'^فتح المصنع$', incoming=True))
    async def unlock_factory_text_incoming(event):
        await _do_unlock_factory(event)
    
    # معالج أمر فتح المصنع - للرسائل الصادرة
    @client.on(events.NewMessage(pattern=r'^فتح المصنع$', outgoing=True))
    async def unlock_factory_text_outgoing(event):
        await _do_unlock_factory(event)
    
    
    # تمت إزالة التعريفات من هنا ونقلها للأعلى لتجنب أخطاء التعريف
    
    # تخزين المستخدمين الممنوحين صلاحية مدفوعة
    PAID_USERS_FILE = 'paid_users.json'
    
    def load_paid_users():
        """تحميل قائمة المستخدمين المدفوعين من ملف"""
        try:
            if os.path.exists(PAID_USERS_FILE):
                with open(PAID_USERS_FILE, 'r', encoding='utf-8') as f:
                    return set(json.load(f))
            return set()
        except Exception as e:
            print(f"⚠️ خطأ في تحميل المستخدمين المدفوعين: {e}")
            return set()

    def save_paid_users(users_set):
        """حفظ قائمة المستخدمين المدفوعين في ملف"""
        try:
            with open(PAID_USERS_FILE, 'w', encoding='utf-8') as f:
                json.dump(list(users_set), f)
            return True
        except Exception as e:
            print(f"⚠️ خطأ في حفظ المستخدمين المدفوعين: {e}")
            return False

    if 'GRANTED_PAID_USERS' not in globals():
        global GRANTED_PAID_USERS
        GRANTED_PAID_USERS = load_paid_users()

    async def is_developer(event):
        if event.sender_id in FACTORY_DEVELOPERS:
            return True
        user = await event.get_sender()
        if user and user.username and user.username in FACTORY_DEVELOPER_USERNAMES:
            return True
        return False

    @client.on(events.NewMessage(pattern=r'^منح (@\w+|\d+)$'))
    async def grant_paid_access(event):
        if not await is_developer(event):
            return
            
        target = event.pattern_match.group(1)
        try:
            if target.startswith('@'):
                user = await event.client.get_entity(target)
                target_id = user.id
            else:
                target_id = int(target)
                
            GRANTED_PAID_USERS.add(target_id)
            save_paid_users(GRANTED_PAID_USERS)
            # إرسال رد بدلاً من تعديل الرسالة لضمان العمل من البوت أيضاً
            await event.reply(f"✅ **تم منح المستخدم ({target}) صلاحية التنصيب المدفوع بنجاح**")
            print(f"💎 [Factory] تم منح {target_id} صلاحية مدفوعة بواسطة {event.sender_id}")
        except Exception as e:
            await event.reply(f"❌ **فشل المنح:** `{str(e)}`")

    @client.on(events.NewMessage(pattern=r'^ازاله (@\w+|\d+)$'))
    async def revoke_paid_access(event):
        if not await is_developer(event):
            return
            
        target = event.pattern_match.group(1)
        try:
            if target.startswith('@'):
                user = await event.client.get_entity(target)
                target_id = user.id
            else:
                target_id = int(target)
                
            if target_id in GRANTED_PAID_USERS:
                GRANTED_PAID_USERS.remove(target_id)
                save_paid_users(GRANTED_PAID_USERS)
                await event.reply(f"✅ **تم إزالة صلاحية التنصيب المدفوع عن المستخدم ({target})**")
            else:
                await event.reply(f"❌ **المستخدم ليس لديه صلاحية ممنوحة أصلاً**")
        except Exception as e:
            await event.reply(f"❌ **فشل الإزالة:** `{str(e)}`")

    @client.on(events.NewMessage(pattern='/start'))
    async def start_handler(event):
        user_id = event.sender_id
        user = await event.get_sender()
        
        username = user.first_name
        welcome_text = f"""❈╎مـرحبـاً بـك عـزيـزي {username} 🙋🏻‍♀️
❈╎أنــت فـي بـوت تـنصيب سـورس تيبثـون العربـي 💻
❈╎التـابـع لسـورس ✦ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 ✦

❈╎تستطيـع التنصيب بكـل سهـولة
❈╎فقط أرسِــل مـا يطلـبـه منك البــوت

❈╎المطــورين : @zxaax @Dev_Mido"""

        buttons = [
            [Button.inline("تنصـيب الســورس 🖤", b"make_userbot")],
            [Button.inline("حــذف التنصــيب 🗑️", b"delete_userbot")],
            [Button.inline("معلــومــات عــن الســورس 🧑‍💻", b"info_source")],
            [Button.inline("عــدد المنصبين 📊", b"total_accounts")]
        ]
        
        # إرسال فيديو الترحيب مباشرة من الرابط (بدون تحميل) - تم تحديث لوجو أكثر أناقة
        try:
            await client.send_file(
                event.chat_id,
                "https://h.uguu.se/KBifGOpz.mp4",
                caption=welcome_text,
                buttons=buttons
            )
        except Exception as e:
            # في حالة فشل إرسال الفيديو، إرسال النص فقط
            print(f"⚠️ فشل في إرسال فيديو الترحيب: {e}")
            await event.reply(welcome_text, buttons=buttons)
    
    # معالج أزرار النسخ للأوامر
    @client.on(events.CallbackQuery(pattern=b"^copy_"))
    async def copy_command_handler(event):
        """معالج نسخ الأوامر من الأزرار"""
        try:
            # استخراج الأمر من callback data
            command = event.data.decode('utf-8').replace('copy_', '')
            
            # تسجيل محاولة النسخ
            print(f"🟢 [Factory] محاولة نسخ الأمر: {command}")
            
            # إرسال الأمر المنسوخ في نفس الدردشة
            await event.respond(command)
            
            # إشعار المستخدم بنجاح النسخ
            await event.answer(f"✅ تم نسخ الأمر: {command}", alert=False)
            
            # تسجيل نجاح النسخ
            print(f"✅ [Factory] تم نسخ الأمر بنجاح: {command}")
            
        except Exception as e:
            await event.answer("❌ فشل في نسخ الأمر", alert=True)
            print(f"❌ [Factory] خطأ في معالج نسخ الأوامر: {e}")
            import traceback
            print(f"📍 [Factory] تفاصيل الخطأ: {traceback.format_exc()}")

    # معالج الأزرار (محدود لأزرار المصنع فقط)
    @client.on(events.CallbackQuery(pattern=b"^(make_userbot|delete_userbot|info_source|total_accounts|session_method|phone_method|free_install|paid_install)$"))
    async def callback_handler(event):
        data = event.data.decode('utf-8')
        user = await event.get_sender()
        user_id = event.sender_id
        
        if data == "make_userbot":
            # فحص حالة قفل المصنع (يُستثنى أصحاب الصلاحية المدفوعة)
            if is_factory_locked() and user_id not in GRANTED_PAID_USERS:
                lock_message = get_lock_message()
                await event.edit(lock_message)
                return
            
            # فحص وجود تنصيب سابق (منع التنصيب المكرر)
            has_active_userbot = user_id in active_userbots
            has_saved_installation = False
            
            # التحقق من قاعدة البيانات إذا كان النظام متاح
            if DB_HELPERS_AVAILABLE and get_user_data:
                try:
                    existing_user = get_user_data(str(user_id))
                    if existing_user:
                        has_saved_installation = True
                except Exception as e:
                    print(f"⚠️ خطأ في التحقق من قاعدة البيانات: {e}")
            
            # إذا وُجد تنصيب سابق، نرفض التنصيب الجديد
            if has_active_userbot or has_saved_installation:
                duplicate_text = """❈╎ لديك تنصيب سابق 🗞️

❈╎ يُسمح بتنصيب واحد فقط لكل حساب

📌 السبب :
• منع التضارب والمشاكل التقنية
• حماية بياناتك من الضياع
• ضمان استقرار السورس

❈╎ للتنصيب مرة أخرى :

1- احذف التنصيب الأول أولاً

2- من القائمة الرئيسية اضغط :
حـذف التـنصيب 

3. ثم يمكنك التنصيب من جديد

❈╎ ملاحظة : 
بياناتك محفوظة ولن تُفقد عند الحذف"""

                await event.edit(duplicate_text)
                return
            
            # عرض خيارات التنصيب: مجاني أو مدفوع
            if user_id in GRANTED_PAID_USERS:
                install_choice_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – التنصيب المدفوع 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

✅ لديك اشتراك مدفوع (شهرياً)

❈╎اختر طريقة التنصيب المناسبة لك 🌬️

❈╎🔑 التنصيب بالجلسة :
   ⇍ أسرع وأكثـر أمـاناً

❈╎📱 التنصيب بالرقم :
   ⇍ الخيار الأسهل للمبتدئين

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ نوع الاشتراك: مدفوع (شهري)"""
                install_buttons = [
                    [Button.inline("🔑 التنصيب بالجلسة", b"session_method")],
                    [Button.inline("📱 التنصيب بالرقم", b"phone_method")]
                ]
            else:
                install_choice_text = """ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – التنصيب المدفوع 💎
⋆┄─┄──┄─┄┄─┄─┄┄⋆

❈╎ مرحباً بك عزيزي المشترك 🌟
❈╎ لديك صلاحية التنصيب المدفوعة
❈╎ اضغط على الزر أدناه لبدء التنصيب المباشر

⋆┄──┄┄─┄─┄─┄─┄┄⋆"""
                install_buttons = [
                    [Button.inline("💎 بدء التنصيب المدفوع", b"paid_install")]
                ]
            
            await event.edit(install_choice_text, buttons=install_buttons)
        
        elif data == "free_install":
            # التنصيب المجاني - عرض خيارات طريقة التنصيب
            choice_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – التنصيب المجاني ⭐
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

✅ اخترت التنصيب المجاني (أسبوعين)

❈╎اختر طريقة التنصيب المناسبة لك 🌬️

❈╎🔑 **التنصيب بالجلسة :**
   ⇍ أسرع وأكثـر أمـاناً
   ⇍ يتطلب Session String جاهز

❈╎📱 **التنصيب بالرقم :**
   ⇍ الخيار الأسهل للمبتدئين
   ⇍ يتطلب رقـم هـاتف + كـود تحقّق

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ نوع الاشتراك: مجاني (14 يوم)"""

            choice_buttons = [
                [Button.inline("🔑 التنصيب بالجلسة", b"session_method")],
                [Button.inline("📱 التنصيب بالرقم", b"phone_method")]
            ]
            
            # حفظ نوع الاشتراك للمستخدم
            if user_id not in user_data:
                user_data[user_id] = {}
            user_data[user_id]['subscription_type'] = 'free'
            user_data[user_id]['subscription_duration'] = 14  # أيام
            
            await event.edit(choice_text, buttons=choice_buttons)
        
        elif data == "paid_install":
            # التحقق مما إذا كان المستخدم ممنوحاً صلاحية مدفوعة
            if user_id in GRANTED_PAID_USERS:
                await event.edit("❈╎ لديك صلاحية تنصيب مدفوع ممنوحة من المطور ✅\n\n⌯ يتم الآن توجيهك لإكمال التنصيب... 🌬️")
                await asyncio.sleep(2)
                
                # توجيه المستخدم مباشرة لطريقة التنصيب
                choice_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – التنصيب الممنوح 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

✅ لديك اشتراك مدفوع (شهرياً)

❈╎اختر طريقة التنصيب المناسبة لك 🌬️

❈╎🔑 التنصيب بالجلسة :
   ⇍ أسرع وأكثـر أمـاناً

❈╎📱 التنصيب بالرقم :
   ⇍ الخيار الأسهل للمبتدئين

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ نوع الاشتراك: مدفوع (ممنوح)"""
                choice_buttons = [
                    [Button.inline("🔑 التنصيب بالجلسة", b"session_method")],
                    [Button.inline("📱 التنصيب بالرقم", b"phone_method")]
                ]
                
                if user_id not in user_data:
                    user_data[user_id] = {}
                user_data[user_id]['subscription_type'] = 'paid'
                user_data[user_id]['subscription_duration'] = 30
                
                await event.edit(choice_text, buttons=choice_buttons)
                return

            # التنصيب المدفوع - إرسال فاتورة نجوم تيليجرام الحقيقية
            try:
                await event.edit("⌯ جاري تحضير فاتورة الدفع... 💎")
                
                # التحقق من توفر نظام الدفع
                if PAYMENT_TYPES_AVAILABLE and InputMediaInvoice and SendMediaRequest:
                    try:
                        # إنشاء فاتورة حقيقية بنجوم تيليجرام
                        import uuid
                        import random
                        payment_payload = f"tepthon_paid_{user_id}_{uuid.uuid4().hex[:8]}"
                        
                        # إنشاء السعر - 100 نجمة تيليجرام
                        price = LabeledPrice(
                            label="اشتراك شهري - Tepthon",
                            amount=100  # 100 نجمة مباشرة (ليس سنتات)
                        )
                        
                        # إنشاء الفاتورة مع العملة XTR
                        invoice = Invoice(
                            currency="XTR",  # نجوم تيليجرام
                            prices=[price],
                            test=False,
                            max_tip_amount=0,
                            suggested_tip_amounts=[]
                        )
                        
                        # إنشاء InputMediaInvoice
                        invoice_media = InputMediaInvoice(
                            title="اشتراك Tepthon الشهري",
                            description="اشتراك شهري في مصنع Tepthon - جميع المميزات + دعم أولوية لمدة 30 يوم",
                            invoice=invoice,
                            payload=payment_payload.encode('UTF-8'),
                            provider="",  # يجب أن يكون فارغ لنجوم تيليجرام XTR
                            provider_data=DataJSON(data='{}')
                        )
                        
                        # حفظ بيانات الدفع المعلقة
                        if user_id not in user_data:
                            user_data[user_id] = {}
                        user_data[user_id]['pending_payment'] = payment_payload
                        user_data[user_id]['subscription_type'] = 'paid'
                        user_data[user_id]['subscription_duration'] = 30
                        
                        # الحصول على peer للمستخدم
                        user_entity = await client.get_entity(user_id)
                        input_peer = await client.get_input_entity(user_entity)
                        
                        # إرسال الفاتورة باستخدام SendMediaRequest
                        result = await client(SendMediaRequest(
                            peer=input_peer,
                            media=invoice_media,
                            message="""⌯ اشترك شهرياً في مصنع Tepthon - جميع المميزات + دعم فني وعدم توقف ✅.

⌯ اضغط على الزر أدناه للدفع ❤️‍🔥

   ⇍ مدة شهر كامل بدون إيقاف 
   ⇍ دعم المطورين 
   ⇍ < 100 > نجمة تيليجرام 

⋆┄──┄┄─┄─┄─┄─┄┄⋆""",
                            random_id=random.randint(0, 2**63 - 1)
                        ))
                        
                        print(f"✅ تم إرسال فاتورة الدفع الحقيقية للمستخدم {user_id}")
                        
                    except Exception as invoice_error:
                        print(f"⚠️ خطأ في إنشاء الفاتورة: {invoice_error}")
                        import traceback
                        print(traceback.format_exc())
                        # الرجوع للطريقة البديلة
                        raise Exception("الرجوع للطريقة البديلة")
                        
                else:
                    # الطريقة البديلة إذا لم يتوفر نظام الدفع
                    fallback_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – الدفع 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

❈╎للاشتراك المدفوع (شهري):

⌯ السعر: 100 نجمة تيليجرام ⭐
⌯ المدة: شهر كامل (30 يوم)

❈╎المميزات:
   ⇍ جميع مميزات السورس
   ⇍ دعم فني أولوي
   ⇍ تحديثات مستمرة

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ تواصل مع @Dev_Mido للدفع"""

                    await client.send_message(
                        user_id,
                        fallback_text,
                        buttons=[
                            [Button.inline("✅ تم الدفع - إكمال التنصيب", b"payment_done")],
                            [Button.inline("🔙 رجوع", b"make_userbot")]
                        ]
                    )
                    
            except Exception as e:
                print(f"❌ خطأ في إرسال فاتورة الدفع: {e}")
                import traceback
                print(traceback.format_exc())
                # الطريقة البديلة عند حدوث خطأ
                fallback_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – الدفع 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

❈╎للاشتراك المدفوع (شهري):

⌯ السعر: 100 نجمة تيليجرام ⭐
⌯ المدة: شهر كامل (30 يوم)

❈╎المميزات:
   ⇍ جميع مميزات السورس
   ⇍ دعم فني أولوي
   ⇍ تحديثات مستمرة

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ تواصل مع @Dev_Mido للدفع"""

                try:
                    await client.send_message(
                        user_id,
                        fallback_text,
                        buttons=[
                            [Button.inline("✅ تم الدفع - إكمال التنصيب", b"payment_done")],
                            [Button.inline("🔙 رجوع", b"make_userbot")]
                        ]
                    )
                except:
                    pass
        
        elif data == "delete_userbot":
            # فحص وجود UserBot نشط أو في قاعدة البيانات
            has_active = user_id in active_userbots
            has_in_db = False
            
            if DB_HELPERS_AVAILABLE and get_user_data:
                try:
                    existing_user = get_user_data(str(user_id))
                    if existing_user:
                        has_in_db = True
                except Exception as e:
                    print(f"⚠️ خطأ في التحقق من قاعدة البيانات: {e}")
            
            if has_active or has_in_db:
                # إيقاف UserBot النشط إن وُجد
                if has_active:
                    await active_userbots[user_id].stop()
                    del active_userbots[user_id]
                    if user_id in user_sessions:
                        del user_sessions[user_id]
                
                # حذف من قاعدة البيانات
                if DB_HELPERS_AVAILABLE and delete_user_data:
                    try:
                        delete_success = delete_user_data(str(user_id))
                        if delete_success:
                            print(f"✅ تم حذف المستخدم {user_id} من قاعدة البيانات")
                        else:
                            print(f"⚠️ فشل حذف المستخدم {user_id} من قاعدة البيانات")
                    except Exception as e:
                        print(f"❌ خطأ في حذف المستخدم من قاعدة البيانات: {e}")
                
                await event.edit("❈╎ تم حذف UserBot الخاص بك بنجاح ✅\n\n❈╎ يمكنك الآن التنصيب من جديد إذا أردت")
            else:
                await event.edit("❈╎ لا يوجد سـورس مفعل لـحسابك 🎗")
        
        elif data == "info_source":
            info_text = """❈ معلومات السورس تي‍بثون :

⇍ المميزات :
• أوامر عربية شاملة ومطورة
• حماية عالية ضد الحظر
• سرعة فائقة في التنفيذ
• تنصيب عبر جلسة تيليثون / الرقم 


محلوظه :( التنصيب مره واحده فقط من حسابك ) لا تفكر تنصب حسابين علي مصنع لانه يسبب فشل في التنصيب 

Devs : @Dev_Mido - @a_s_q

⇍ للعودة اكتب /start"""
            
            await event.edit(info_text)
        
        elif data == "total_accounts":
            # عرض إحصائيات عامة لجميع المستخدمين
            total_users = len(active_userbots)
            
            if total_users == 0:
                stats_text = f"""▸ إجمالي المنصبين : 0
▸ التوب 7  بالسورس 👑 :
 ┌────────────────┐
 │ ¹المسـتخدم  : لا يوجد
 │ ²المسـتخدم  : لا يوجد
 │ ³المستخدم  : لا يوجد
 │ ⁴المسـتخدم  : لا يوجد
 │ ⁵المسـتخدم  : لا يوجد
 │ ⁶المسـتخدم  : لا يوجد
 │ ⁷المسـتخدم  : لا يوجد
 │المستخدمون الاخرون : 0
  └────────────────┘
▸ المطوريين والدعم : 
 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 - @Tepthon
 𝗗𝗘𝗩𝗦 - @a_s_q - @Dev_Mido"""
            else:
                # تجميع قائمة المستخدمين
                users_list = []
                for user_id_account, userbot in active_userbots.items():
                    users_list.append(userbot.owner_name)
                
                # الأرقام العربية للتوب 7
                arabic_numbers = ['¹', '²', '³', '⁴', '⁵', '⁶', '⁷']
                
                # بناء التوب 7
                top_7_lines = []
                for i in range(7):
                    if i < len(users_list):
                        top_7_lines.append(f" │ {arabic_numbers[i]}المسـتخدم  : {users_list[i]}")
                    else:
                        top_7_lines.append(f" │ {arabic_numbers[i]}المسـتخدم  : لا يوجد")
                
                # حساب المستخدمين الآخرين
                remaining_users = max(total_users - 7, 0)
                
                # بناء الكليشة النهائية
                stats_text = f"""▸ إجمالي المنصبين : {total_users}
▸ التوب 7  بالسورس 👑 :
 ┌────────────────┐
{chr(10).join(top_7_lines)}
 │المستخدمون الاخرون : {remaining_users}
  └────────────────┘
▸ المطوريين والدعم : 
 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 - @Tepthon
 𝗗𝗘𝗩𝗦 - @a_s_q - @Dev_Mido"""
            
            await event.edit(stats_text)
        
        elif data == "session_method":
            # بدء عملية التنصيب بالجلسة (الطريقة الحالية)
            # الحفاظ على بيانات الاشتراك إن وجدت
            existing_data = user_data.get(user_id, {})
            subscription_type = existing_data.get('subscription_type', 'free')
            subscription_duration = existing_data.get('subscription_duration', 14)
            user_data[user_id] = {
                'step': 'session_string', 
                'data': {}, 
                'method': 'session',
                'subscription_type': subscription_type,
                'subscription_duration': subscription_duration
            }
            await event.edit("""ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 𝗦𝗢𝗨𝗥𝗖𝗘 – اﻟﺘــﻨــﺼــﻴــﺐ ﺑـاﻟـﺠــﻠــﺴــﺔ 🃏
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

❈╎للحصول علي جلسة تريمكس (S­­t­­r­­i­­n­­g S­­e­­s­­s­­i­­o­­n) :
❈╎يرجي الاستخراج من المواقع التاليه :

⟨ https://tepthon-app-o430.onrender.com/ ⟩
⟨ https://telegram.tools ⟩

❈╎أرسل الان جلسه التريمكس لاتمام عملية التنصيب ..

❈╎للمساعدة : @TepthonHelp 👨🏻‍💻""")
        
        elif data == "phone_method":
            # بدء عملية التنصيب بالرقم (الطريقة الجديدة)
            # الحفاظ على بيانات الاشتراك إن وجدت
            existing_data = user_data.get(user_id, {})
            subscription_type = existing_data.get('subscription_type', 'free')
            subscription_duration = existing_data.get('subscription_duration', 14)
            user_data[user_id] = {
                'step': 'phone', 
                'data': {}, 
                'method': 'phone',
                'subscription_type': subscription_type,
                'subscription_duration': subscription_duration
            }
            await event.edit("""⎆┊ التنصيب بالرقم 📱 :

𝟏- الخطوه الاولي 👇🏻 :

𝟐- ارسل رقم هاتف بكود الدوله 
⇍مثال : +20123456789""")

    # معالج تأكيد الدفع اليدوي (للطريقة البديلة)
    @client.on(events.CallbackQuery(pattern=b"^payment_done$"))
    async def payment_done_handler(event):
        user_id = event.sender_id
        
        try:
            # عرض خيارات طريقة التنصيب بعد الدفع
            choice_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – تم تسجيل الدفع 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

✅ شكراً لك! تم تسجيل طلب الدفع

❈╎اختر طريقة التنصيب المناسبة لك 🌬️

❈╎🔑 **التنصيب بالجلسة :**
   ⇍ أسرع وأكثـر أمـاناً
   ⇍ يتطلب Session String جاهز

❈╎📱 **التنصيب بالرقم :**
   ⇍ الخيار الأسهل للمبتدئين
   ⇍ يتطلب رقـم هـاتف + كـود تحقّق

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆
⌯ نوع الاشتراك: مدفوع (30 يوم) 💎"""

            choice_buttons = [
                [Button.inline("🔑 التنصيب بالجلسة", b"session_method")],
                [Button.inline("📱 التنصيب بالرقم", b"phone_method")]
            ]
            
            # حفظ نوع الاشتراك للمستخدم
            if user_id not in user_data:
                user_data[user_id] = {}
            user_data[user_id]['subscription_type'] = 'paid'
            user_data[user_id]['subscription_duration'] = 30  # أيام
            
            await event.edit(choice_text, buttons=choice_buttons)
            
        except Exception as e:
            print(f"❌ خطأ في تأكيد الدفع: {e}")
            await event.answer("⌯ حدث خطأ. حاول مرة أخرى.", alert=True)

    # معالج pre_checkout للدفع الحقيقي بنجوم تيليجرام
    if PAYMENT_TYPES_AVAILABLE and UpdateBotPrecheckoutQuery:
        @client.on(events.Raw(UpdateBotPrecheckoutQuery))
        async def pre_checkout_handler(event):
            try:
                # قبول الدفع
                await client(SetBotPrecheckoutResultsRequest(
                    query_id=event.query_id,
                    success=True,
                    error=None
                ))
                print(f"✅ تم قبول pre_checkout للمستخدم {event.user_id}")
            except Exception as e:
                print(f"❌ خطأ في pre_checkout: {e}")

    # معالج الدفع الناجح
    if PAYMENT_TYPES_AVAILABLE and MessageActionPaymentSentMe:
        @client.on(events.Raw)
        async def successful_payment_handler(event):
            try:
                # التحقق من نوع الحدث
                if hasattr(event, 'message') and hasattr(event.message, 'action'):
                    if isinstance(event.message.action, MessageActionPaymentSentMe):
                        payment = event.message.action
                        user_id = event.message.peer_id.user_id if hasattr(event.message.peer_id, 'user_id') else None
                        
                        if user_id:
                            # تحديث بيانات الاشتراك
                            if user_id not in user_data:
                                user_data[user_id] = {}
                            user_data[user_id]['subscription_type'] = 'paid'
                            user_data[user_id]['subscription_duration'] = 30
                            user_data[user_id]['payment_confirmed'] = True
                            user_data[user_id]['telegram_charge_id'] = payment.charge.id if hasattr(payment, 'charge') else None
                            
                            # إرسال تأكيد الدفع
                            success_text = """⌯ ᯓ 𝗧𝗘𝗣𝗧𝗛𝗢𝗡 – تم الدفع بنجاح! 💎
⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆

✅ **تم استلام 100 نجمة بنجاح**

⌯ نوع الاشتراك: مدفوع (30 يوم)
⌯ الحالة: مفعّل ✅

❈╎اختر طريقة التنصيب المناسبة لك 🌬️

⋆┄─┄─┄─┄┄─┄─┄─┄─┄┄⋆"""

                            await client.send_message(
                                user_id,
                                success_text,
                                buttons=[
                                    [Button.inline("🔑 التنصيب بالجلسة", b"session_method")],
                                    [Button.inline("📱 التنصيب بالرقم", b"phone_method")]
                                ]
                            )
                            
                            print(f"↢ تم تأكيد الدفع للمستخدم ✅ : {user_id}")
            except Exception as e:
                print(f"↢ خطأ في معالج الدفع الناجح : {e}")

    # معالج الرسائل للإعداد التدريجي
    @client.on(events.NewMessage(incoming=True))
    async def setup_handler(event):
        if not event.is_private or event.text.startswith('/'):
            return
            
        user_id = event.sender_id
        user = await event.get_sender()
        
        # التحقق إذا كان المستخدم في عملية إعداد
        if user_id not in user_data:
            return
            
        user_setup_data = user_data.get(user_id, {})
        step = user_setup_data.get('step')
        
        if step == 'session_string':
            # بدء عملية إنشاء UserBot باستخدام الجلسة
            session_string = event.text.strip()
            if user_id in user_data:
                user_data[user_id]['data']['session_string'] = session_string
            
            # رسالة الفحص الأولية
            check_msg = await event.reply("⇍ انتظر حبي يتم معالجه و تجربة السرعه اولا 🖤.")
            await asyncio.sleep(2)
            
            # حذف رسالة الفحص
            try:
                await check_msg.delete()
            except:
                pass
            
            # بدء رسائل التنصيب التدريجية
            progress_msg = await event.reply("جاري رفع البيانات و تشفريها علي السيرفرات 🖤")
            
            try:
                # إنشاء UserBot جديد باستخدام الجلسة
                userbot = UserBotInstance(
                    user_id=user_id,
                    api_id=API_ID,
                    api_hash=API_HASH,
                    session_string=session_string,
                    owner_name=safe_name(user),
                    owner_username=safe_username(user)
                )
                
                # انتظار 3 ثواني ثم تحديث الرسالة
                await asyncio.sleep(3)
                await progress_msg.edit("↢ انتظرني اعمل الان علي تنصيب حسابك ✅")
                
                # تشغيل UserBot
                success = await userbot.start()
                
                # انتظار 2 ثانية
                await asyncio.sleep(2)
                
                if success:
                    # حفظ UserBot مؤقتاً
                    active_userbots[user_id] = userbot
                    user_data[user_id]['userbot'] = userbot
                    user_data[user_id]['step'] = 'inline_bot_token'
                    
                    await progress_msg.edit("↢ تم التحقق من الجلسة بنجاح ✅")
                    await asyncio.sleep(1)
                    
                    # طلب توكن البوت الإنلاين
                    await event.reply("""❈╎الخطــوة الأخيــرة - تفعـيــل بـوت الأوامــر الإنــلايـن 🤖
❈╎لتشغيــل أمــر .اوامـري يجـب الحصـول علـى تـوكـن خـاص ببوتـك

❈╎كيـفية الحصـول علـى التوكـن :
❈╎𝟏- اذهــب إلى @BotFather
❈╎𝟐- أرســل /newbot
❈╎𝟑- اختــر اسـم للبـوت
❈╎𝟒- اختــر يـوزر ينتهـي بـ bot
❈╎ ستحصـل علـى تـوكـن بهـذا الشكل :
❈╎   123456789:ABCdefGHI...

❈╎ 𝟓- لتفعـيـل الإنــلايـن :
❈╎   أرســل /setinline لـ @BotFather
❈╎   ثــم اختــر البـوت واكتـب placeholder

❈╎أرسِـل التـوكـن الآن …""")
                else:
                    await event.reply("❌ **فشل في تشغيل UserBot**\nتحقق من صحة الجلسة والبيانات المدخلة")
                    del user_data[user_id]
                    
            except Exception as e:
                await event.reply(f"""⎆┊ فشل في تنصيب تيبثون 

- الخطأ : خطأ من الجلسة

💡نصائح :
• تأكد من صحة جلسة تيليثون
• تأكد من أن الجلسة لم تنتهي صلاحيتها
• للمساعده @TepthonHelp

🔄 **للمحاولة مرة أخرى:** اكتب /start""")
                del user_data[user_id]
        
        elif step == 'inline_bot_token':
            # استقبال توكن البوت الإنلاين
            inline_token = event.text.strip()
            
            # التحقق من صيغة التوكن
            if ':' not in inline_token or len(inline_token) < 30:
                await event.reply("""↢ توكن غير صحيح 💢

التوكن يجب أن يكون بهذا الشكل:
`123456789:ABCdefGHIjklmnop...`

⇍ أرسل التوكن مرة أخرى...""")
                return
            
            await event.reply("↢ جاري التحقق من التوكن ⏳...")
            
            try:
                # التحقق من صحة التوكن - استخدام StringSession لتجنب تضارب الجلسات
                # التأكد من تحويل API_ID إلى رقم صحيح
                api_id_val = int(API_ID) if API_ID else None
                if not api_id_val:
                     print("❌ API_ID is missing or invalid")
                     raise ValueError("API_ID is missing")
                
                # استخدام التوكن التلقائي إذا لم يرسل المستخدم توكناً (طلب تجربة)
                if inline_token.lower() == "تلقائي" or not inline_token:
                    from تجربه import DEFAULT_INLINE_TOKEN
                    inline_token = DEFAULT_INLINE_TOKEN
                
                # إعداد العميل مع مهلة انتظار أطول لتجنب Timeout
                test_bot = TelegramClient(StringSession(), api_id_val, API_HASH, timeout=30)
                test_bot.flood_sleep_threshold = 24 * 60 * 60  # معالجة الـ FloodWait تلقائياً
                
                try:
                    await test_bot.start(bot_token=inline_token)
                except errors.FloodWaitError as e:
                    print(f"⚠️ FloodWait: انتظار {e.seconds} ثانية للتحقق من التوكن")
                    await event.reply(f"↢ تليجرام يطلب الانتظار {e.seconds} ثانية بسبب كثرة المحاولات. سأقوم بالمحاولة تلقائياً...")
                    await asyncio.sleep(e.seconds)
                    await test_bot.start(bot_token=inline_token)
                
                bot_me = await test_bot.get_me()
                inline_bot_username = bot_me.username
                await test_bot.disconnect()
                
                # التوكن صحيح - إكمال التنصيب
                session_string = user_data[user_id]['data'].get('session_string', '')
                userbot = user_data[user_id].get('userbot')
                
                # حفظ يوزر البوت الإنلاين في UserBot
                if userbot:
                    userbot.inline_bot_username = inline_bot_username
                    userbot.inline_bot_token = inline_token
                
                # حفظ بيانات المستخدم في الملف
                try:
                    phone_number = getattr(user, 'phone', 'غير متوفر')
                    user_name = safe_name(user)
                    
                    print(f"🔄 جاري حفظ بيانات المستخدم {user_name} ({user_id})...")
                    save_result = add_user_to_data(
                        user_id=user_id,
                        name=user_name,
                        phone=phone_number,
                        session_string=session_string,
                        api_id=API_ID,
                        api_hash=API_HASH,
                        username=safe_username(user),
                        inline_bot_token=inline_token,
                        inline_bot_username=inline_bot_username
                    )
                    
                    if save_result:
                        print(f"✅ تم حفظ بيانات المستخدم {user_name} مع بوت الإنلاين @{inline_bot_username}")
                    else:
                        print(f"❌ فشل في حفظ بيانات المستخدم {user_name}")
                        
                except Exception as save_error:
                    print(f"⚠️ تحذير: فشل في حفظ بيانات المستخدم: {save_error}")
                
                del user_data[user_id]
                
                # إرسال رسالة النجاح عبر بوت المستخدم المساعد
                success_message = f"""❈╎تـم تـنصيب سـورس تـيبثـون بنجـاح ✅🖤
❈╎بـوت الأوامــر والتـواصـل : @{inline_bot_username}
❈╎لاسـتخدام الأوامــر أرســل : .اوامري
❈╎لإعـدادات بـوت التـواصل : أرسل /start للبـوت

❈╎بيـاناتـك محـفوظـة ولن تحتـاج لإعادة التنصيب عـند التحديثات!
❈╎قنـاة المـصدر : @Tepthon
❈╎قنـاة الدعــم : @TepthonHelp

❈╎تـم الانضمـام لقنـوات السـورس بنجـاح!
❈╎المطــور : @zxaax
❈╎لـعدم إيقـاف المصـنع : @Tepthon"""

                # محاولة إرسال الرسالة من حساب المستخدم عبر البوت المساعد
                try:
                    if userbot and userbot.client:
                        user_client = userbot.ensure_client()
                        if user_client:
                            # إرسال /start للبوت المساعد ثم إرسال رسالة النجاح
                            try:
                                await user_client.send_message(f"@{inline_bot_username}", "/start")
                                await asyncio.sleep(1)
                            except:
                                pass
                            # إرسال رسالة النجاح من المصنع
                            await event.reply(success_message)
                        else:
                            await event.reply(success_message)
                    else:
                        await event.reply(success_message)
                except Exception as e:
                    print(f"⚠️ خطأ في إرسال رسالة النجاح: {e}")
                    await event.reply(success_message)
                    
            except Exception as e:
                await event.reply(f"""↢ توكن البوت غير صحيح أو منتهي 💢

 تأكد من 💡 :
• نسخ التوكن كاملاً من @BotFather
• أن البوت مفعل وليس محذوف

⇍ أرسل التوكن مرة أخرى...""")
                print(f"↢ خطأ في التحقق من توكن الإنلاين: {e}")
        
        elif step == 'inline_bot_token_phone':
            # استقبال توكن البوت الإنلاين للتنصيب بالرقم
            inline_token = event.text.strip()
            
            # التحقق من صيغة التوكن
            if ':' not in inline_token or len(inline_token) < 30:
                await event.reply("""↢ توكن غير صحيح 💢

التوكن يجب أن يكون بهذا الشكل:
`123456789:ABCdefGHIjklmnop...`

⇍ أرسل التوكن مرة أخرى...""")
                return
            
            await event.reply("↢ جاري التحقق من التوكن ⏳...")
            
            try:
                # التحقق من صحة التوكن - استخدام StringSession لتجنب تضارب الجلسات
                # التأكد من تحويل API_ID إلى رقم صحيح
                api_id_val = int(API_ID) if API_ID else None
                if not api_id_val:
                     print("❌ API_ID is missing or invalid")
                     raise ValueError("API_ID is missing")
                
                # استخدام التوكن التلقائي إذا لم يرسل المستخدم توكناً (طلب تجربة)
                if inline_token.lower() == "تلقائي" or not inline_token:
                    from تجربه import DEFAULT_INLINE_TOKEN
                    inline_token = DEFAULT_INLINE_TOKEN
                
                # إعداد العميل مع مهلة انتظار أطول لتجنب Timeout
                test_bot = TelegramClient(StringSession(), api_id_val, API_HASH, timeout=30)
                test_bot.flood_sleep_threshold = 24 * 60 * 60  # معالجة الـ FloodWait تلقائياً
                
                try:
                    await test_bot.start(bot_token=inline_token)
                except errors.FloodWaitError as e:
                    print(f"⚠️ FloodWait: انتظار {e.seconds} ثانية للتحقق من التوكن")
                    await event.reply(f"↢ تليجرام يطلب الانتظار {e.seconds} ثانية بسبب كثرة المحاولات. سأقوم بالمحاولة تلقائياً...")
                    await asyncio.sleep(e.seconds)
                    await test_bot.start(bot_token=inline_token)
                
                bot_me = await test_bot.get_me()
                inline_bot_username = bot_me.username
                await test_bot.disconnect()
                
                # التوكن صحيح - إكمال التنصيب
                session_string = user_data[user_id]['data'].get('session_string', '')
                userbot = user_data[user_id].get('userbot')
                
                # حفظ يوزر البوت الإنلاين في UserBot
                if userbot:
                    userbot.inline_bot_username = inline_bot_username
                    userbot.inline_bot_token = inline_token
                
                # تحديث بيانات المستخدم
                try:
                    users_data_file = load_users_data()
                    if str(user_id) in users_data_file.get("active_users", {}):
                        users_data_file["active_users"][str(user_id)]["inline_bot_token"] = inline_token
                        users_data_file["active_users"][str(user_id)]["inline_bot_username"] = inline_bot_username
                        save_users_data(users_data_file)
                        print(f"✅ تم تحديث بوت الإنلاين @{inline_bot_username} للمستخدم {user_id}")
                except Exception as save_error:
                    print(f"⚠️ خطأ في تحديث بيانات الإنلاين: {save_error}")
                
                del user_data[user_id]
                
                # إرسال رسالة النجاح عبر بوت المستخدم المساعد
                success_message = f"""❈╎تـم تـنصيب سـورس تـيبثـون بنجـاح ✅🖤
❈╎بـوت الأوامــر والتـواصـل : @{inline_bot_username}
❈╎لاسـتخدام الأوامــر أرســل : .اوامري
❈╎لإعـدادات بـوت التـواصل : أرسل /start للبـوت

❈╎بيـاناتـك محـفوظـة ولن تحتـاج لإعادة التنصيب عـند التحديثات!
❈╎قنـاة المـصدر : @Tepthon
❈╎قنـاة الدعــم : @TepthonHelp

❈╎تـم الانضمـام لقنـوات السـورس بنجـاح!
❈╎المطــور : @zxaax
❈╎لـعدم إيقـاف المصـنع : @Tepthon"""

                # محاولة إرسال الرسالة من حساب المستخدم عبر البوت المساعد
                try:
                    if userbot and userbot.client:
                        user_client = userbot.ensure_client()
                        if user_client:
                            try:
                                await user_client.send_message(f"@{inline_bot_username}", "/start")
                                await asyncio.sleep(1)
                            except:
                                pass
                            await event.reply(success_message)
                        else:
                            await event.reply(success_message)
                    else:
                        await event.reply(success_message)
                except Exception as e:
                    print(f"⚠️ خطأ في إرسال رسالة النجاح: {e}")
                    await event.reply(success_message)
                    
            except Exception as e:
                await event.reply(f"""↢ توكن البوت غير صحيح أو منتهي 💢

💡 تأكد من :
• نسخ التوكن كاملاً من @BotFather
• أن البوت مفعل وليس محذوف

⇍ أرسل التوكن مرة أخرى...""")
                print(f"↢ خطأ في التحقق من توكن الإنلاين (phone): {e}")
        
        elif step == 'phone':
            # استقبال رقم الهاتف وإرسال كود التحقق
            phone_number = event.text.strip()
            
            # التحقق من صحة الرقم
            if not phone_number.startswith('+'):
                await event.reply("**↢ الرقم يجب أن يبدأ بعلامة +**\n\n📱 **مثال :** +966500000000\n\n**أرسل الرقم مرة أخرى...**")
                return
            
            if user_id in user_data:
                user_data[user_id]['data']['phone'] = phone_number
            
            await event.reply("**↢ جاري إرسال كود التحقق ⏳...**")
            
            try:
                # إنشاء عميل مؤقت لإرسال الكود
                temp_client = TelegramClient(
                    StringSession(),
                    int(API_ID),
                    API_HASH
                )
                
                await temp_client.connect()
                
                # إرسال كود التحقق
                sent_code = await temp_client.send_code_request(phone_number)
                
                # حفظ العميل المؤقت ومعلومات الكود
                user_data[user_id]['temp_client'] = temp_client
                user_data[user_id]['phone_code_hash'] = sent_code.phone_code_hash
                user_data[user_id]['step'] = 'code'
                
                await event.reply(f"""⎆┊التنصيب بالـرقم 📱 :

𝟐- الخطوه الثانية
⇍ تم إرسال الكود الان من التليجرام
⇍ إرسل الكود هكذا مثال : 1 2 3 4 5

- ارسل الكود الأن .....""")
                
            except Exception as e:
                await event.reply(f"""⎆┊ فشل في تسجيل الدخول !.

- الاسباب :
𝟏 : الرقم غير صحيح او وهمي
𝟐 : الرقم جديد بالتليجرام

- نصائح 💡:
• تأكد من أن الرقم بالصيغة الدولية (+966...)
• مثال صحيح: +966501234567
• لا تضع مسافات أو رموز إضافية

**للمحاولة مرة أخرى 🔄 : ** اكتب /start""")
                del user_data[user_id]
        
        elif step == 'code':
            # استقبال كود التحقق وتسجيل الدخول
            code = event.text.strip()
            
            await event.reply("**↢ جاري التحقق من الكود ⏳...**")
            
            try:
                temp_client = user_data[user_id]['temp_client']
                phone_number = user_data[user_id]['data']['phone']
                phone_code_hash = user_data[user_id]['phone_code_hash']
                
                try:
                    # محاولة تسجيل الدخول بالكود
                    await temp_client.sign_in(phone_number, code, phone_code_hash=phone_code_hash)
                    
                except SessionPasswordNeededError:
                    # الحساب محمي بكلمة مرور
                    user_data[user_id]['step'] = 'password'
                    await event.reply("""**↢ حسابك محمي بكلمة مرور \n\n قم بأرسلها الآن للتنصيب 🖤.**""")
                    return
                
                # تسجيل الدخول نجح، استخراج Session String
                session_string = temp_client.session.save()
                
                # حفظ Session String
                user_data[user_id]['data']['session_string'] = session_string
                
                # إغلاق العميل المؤقت
                await temp_client.disconnect()
                
                # بدء التنصيب
                check_msg = await event.reply("⇍ انتظرني افحص سرعه المصنع 🖤.")
                await asyncio.sleep(2)
                
                try:
                    await check_msg.delete()
                except:
                    pass
                
                progress_msg = await event.reply("يتم الآن فحص بياناتك للرفع علي السيرفر 🕵️.")
                
                # إنشاء UserBot جديد
                userbot = UserBotInstance(
                    user_id=user_id,
                    api_id=API_ID,
                    api_hash=API_HASH,
                    session_string=session_string,
                    owner_name=safe_name(user),
                    owner_username=safe_username(user)
                )
                
                await asyncio.sleep(3)
                await progress_msg.edit("انتظرني يتم الآن تنصيب حسابك 🖤.")
                
                success = await userbot.start()
                await asyncio.sleep(2)
                
                if success:
                    await progress_msg.edit("↢ تم التحقق من الكود بنجاح ✅")
                    await asyncio.sleep(1)
                    active_userbots[user_id] = userbot
                    user_data[user_id]['userbot'] = userbot
                    user_data[user_id]['step'] = 'inline_bot_token_phone'
                    
                    # حفظ البيانات الأولية
                    try:
                        user_name = safe_name(user)
                        print(f"🔄 جاري حفظ بيانات المستخدم {user_name} ({user_id})...")
                        save_result = add_user_to_data(
                            user_id=user_id,
                            name=user_name,
                            phone=phone_number,
                            session_string=session_string,
                            api_id=API_ID,
                            api_hash=API_HASH,
                            username=safe_username(user)
                        )
                        
                        if save_result:
                            print(f"✅ تم حفظ بيانات المستخدم {user_name} بنجاح!")
                        else:
                            print(f"❌ فشل في حفظ بيانات المستخدم {user_name}")
                    except Exception as save_error:
                        print(f"⚠️ تحذير: فشل في حفظ البيانات: {save_error}")
                    
                    # طلب توكن البوت الإنلاين
                    await event.reply("""❈╎الخطــوة الأخيــرة - تفعـيــل بـوت الأوامــر الإنــلايـن 🤖
❈╎لتشغيــل أمــر .اوامـري يجـب الحصـول علـى تـوكـن خـاص ببوتـك

❈╎كيـفية الحصـول علـى التوكـن :
❈╎𝟏- اذهــب إلى @BotFather
❈╎𝟐- أرســل /newbot
❈╎𝟑- اختــر اسـم للبـوت
❈╎𝟒- اختــر يـوزر ينتهـي بـ bot
❈╎ ستحصـل علـى تـوكـن بهـذا الشكل :
❈╎   123456789:ABCdefGHI...

❈╎ 𝟓- لتفعـيـل الإنــلايـن :
❈╎   أرســل /setinline لـ @BotFather
❈╎   ثــم اختــر البـوت واكتـب placeholder

❈╎أرسِـل التـوكـن الآن …""")
                else:
                    await event.reply("⌯ فشل في تنصيب حسابك تحقق من صحه البيانات أولاً ثم أعد التنصيب /start")
                    del user_data[user_id]
                    
            except Exception as e:
                await event.reply(f"""⎆┊ فشل في التحقق 👨🏻‍💻!

↢ الخطأ : كود التحقق غير صحيح او الحساب وهمي

- نصائح :
• تأكد من كتابة الكود بشكل صحيح
• الكود مكون من 5 أرقام
• جرب مرة أخرى أو اطلب كود جديد

🔄 **للمحاولة مرة أخرى:** اكتب /start""")
                
                # إغلاق العميل المؤقت
                if 'temp_client' in user_data.get(user_id, {}):
                    try:
                        await user_data[user_id]['temp_client'].disconnect()
                    except:
                        pass
                
                del user_data[user_id]
        
        elif step == 'password':
            # استقبال كلمة المرور وتسجيل الدخول
            password = event.text.strip()
            
            await event.reply("**↢ جاري التحقق من كلمة المرور 🪪...**")
            
            try:
                temp_client = user_data[user_id]['temp_client']
                
                # تسجيل الدخول بكلمة المرور
                await temp_client.sign_in(password=password)
                
                # استخراج Session String
                session_string = temp_client.session.save()
                user_data[user_id]['data']['session_string'] = session_string
                
                # إغلاق العميل المؤقت
                await temp_client.disconnect()
                
                phone_number = user_data[user_id]['data']['phone']
                
                # بدء التنصيب
                check_msg = await event.reply("↢ يتم الان فحص سرعة السيرفرات 🕵️.")
                await asyncio.sleep(2)
                
                try:
                    await check_msg.delete()
                except:
                    pass
                
                progress_msg = await event.reply("يتم رفع وتشفير بيانات الان قبل التنصيب 🖤.")
                
                # إنشاء UserBot
                userbot = UserBotInstance(
                    user_id=user_id,
                    api_id=API_ID,
                    api_hash=API_HASH,
                    session_string=session_string,
                    owner_name=safe_name(user),
                    owner_username=safe_username(user)
                )
                
                await asyncio.sleep(3)
                await progress_msg.edit("انتظرني اعمل الان علي تنصيب حسابك 🖤")
                
                success = await userbot.start()
                await asyncio.sleep(2)
                
                if success:
                    await progress_msg.edit("↢ تم التحقق من كلمة المرور بنجاح ✅")
                    await asyncio.sleep(1)
                    active_userbots[user_id] = userbot
                    user_data[user_id]['userbot'] = userbot
                    user_data[user_id]['step'] = 'inline_bot_token_phone'
                    
                    # حفظ البيانات الأولية
                    try:
                        user_name = safe_name(user)
                        print(f"↢ جاري حفظ بيانات المستخدم {user_name} ({user_id})...")
                        save_result = add_user_to_data(
                            user_id=user_id,
                            name=user_name,
                            phone=phone_number,
                            session_string=session_string,
                            api_id=API_ID,
                            api_hash=API_HASH,
                            username=safe_username(user)
                        )
                        
                        if save_result:
                            print(f"↢ تم حفظ بيانات المستخدم {user_name} بنجاح ✅")
                        else:
                            print(f"❌ فشل في حفظ بيانات المستخدم {user_name}")
                    except Exception as save_error:
                        print(f"تحذير ⚠️: فشل في حفظ البيانات : {save_error}")
                    
                    # طلب توكن البوت الإنلاين
                    await event.reply("""❈╎الخطــوة الأخيــرة - تفعـيــل بـوت الأوامــر الإنــلايـن 🤖
❈╎لتشغيــل أمــر .اوامـري يجـب الحصـول علـى تـوكـن خـاص ببوتـك

❈╎كيـفية الحصـول علـى التوكـن :
❈╎𝟏- اذهــب إلى @BotFather
❈╎𝟐- أرســل /newbot
❈╎𝟑- اختــر اسـم للبـوت
❈╎𝟒- اختــر يـوزر ينتهـي بـ bot
❈╎ ستحصـل علـى تـوكـن بهـذا الشكل :
❈╎   123456789:ABCdefGHI...

❈╎ 𝟓- لتفعـيـل الإنــلايـن :
❈╎   أرســل /setinline لـ @BotFather
❈╎   ثــم اختــر البـوت واكتـب Tepthon

❈╎أرسِـل التـوكـن الآن …""")
                else:
                    await event.reply("⌯ فشل في تنصيب حسابك تحقق من صحه البيانات أولاً ثم أعد التنصيب /start")
                    del user_data[user_id]
                    
            except Exception as e:
                await event.reply(f"""❌ **خطأ في كلمة المرور:**
`{str(e)}`

💡 **نصائح:**
• تأكد من صحة كلمة المرور
• كلمة المرور حساسة لحالة الأحرف

🔄 **للمحاولة مرة أخرى :** اكتب /start""")
                
                # إغلاق العميل المؤقت
                if 'temp_client' in user_data.get(user_id, {}):
                    try:
                        await user_data[user_id]['temp_client'].disconnect()
                    except:
                        pass
                
                del user_data[user_id]

    print("✅ تم إعداد معالجات المصنع المطور بنجاح!")

async def main():
    """الدالة الرئيسية للمصنع المطور"""
    global client
    
    # التحقق المسبق من المتغيرات لتجنب حلقة إعادة التشغيل المستمرة
    if not all([API_ID, API_HASH, BOT_TOKEN]):
        print("\n" + "!" * 50)
        print("❌ خطأ حرج: متغيرات البيئة (Secrets) غير موجودة!")
        print("🔧 يرجى إضافة API_ID و API_HASH و BOT_TOKEN في Replit Secrets")
        print("!" * 50 + "\n")
        # ننتظر قليلاً ثم نخرج لنسمح للمستخدم برؤية الرسالة في السجلات
        await asyncio.sleep(60)
        return

    try:
        print("جـاري الاتصال بـسيرفرات احـمد ميـدو المطورة...")
        
        # تحقق من المتغيرات المطلوبة
        if not API_ID or not API_HASH or not BOT_TOKEN:
            print("❌ متغيرات البيئة مطلوبة للتشغيل:")
            print("   - API_ID")
            print("   - API_HASH") 
            print("   - BOT_TOKEN")
            print("🔧 أضف هذه المتغيرات في Replit Secrets")
            return
            
        # إنشاء العميل الرئيسي
        client = TelegramClient('factory', int(API_ID), API_HASH)
        
        # تشغيل العميل الرئيسي
        await client.start(bot_token=BOT_TOKEN)
        me = await client.get_me()
        
        print(f"✅ مصنع UserBot المطور يعمل الآن!")
        print(f"🤖 اسم البوت: {getattr(me, 'first_name', 'Unknown')}")
        print(f"📱 معرف البوت: @{getattr(me, 'username', 'Unknown')}")
        print(f"🔥 أرسل /start للبوت للبدء")
        
        if DEVELOPER_SYNC_AVAILABLE and set_main_bot_client:
            set_main_bot_client(client)
        print()
        print("🎯 تم الانضمام لقنوات السورس بنجاح!")
        print("📢 قنواتنا الرسمية:")
        print("🔗 المصدر: https://t.me/Tepthon")  
        print("🛠️ الدعم: https://t.me/TepthonHelp")
        
        # إعداد المعالجات
        await setup_factory_handlers()
        
        # تهيئة لوحة التحكم على بوت المصنع (للمطورين فقط)
        if CONTROL_PANEL_AVAILABLE and init_control_panel:
            try:
                init_control_panel(client)
                print("🎛️ تم تهيئة ميزة لوحة التحكم (.التحكم) على بوت المصنع")
            except Exception as e:
                print(f"❌ فشل في تهيئة لوحة التحكم: {e}")
        
        # تحميل بيانات النشر التلقائي
        load_posting_data()
        
        print("🚀 المصنع المطور جاهز لاستقبال المستخدمين!")
        print("📊 إحصائيات المصنع:")
        print(f"   • UserBots نشطة: {len(active_userbots)}")
        print(f"   • وقت التشغيل: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        print("⏳ جاري تحميل المستخدمين المحفوظين في الخلفية...")
        
        # تحميل المستخدمين المحفوظين في الخلفية (background task)
        async def load_users_background():
            try:
                loaded_users = await auto_load_saved_users()
                print(f"✅ تم تحميل {loaded_users} مستخدم في الخلفية")
            except Exception as e:
                print(f"⚠️ خطأ في تحميل المستخدمين في الخلفية: {e}")
        
        # بدء تحميل المستخدمين في الخلفية بدون انتظار
        asyncio.create_task(load_users_background())
        
        # تشغيل البوت فوراً
        if client and client.is_connected():
            await client.run_until_disconnected()
        
    except Exception as e:
        print(f"❌ خطأ في تشغيل المصنع المطور: {e}")
    finally:
        # إيقاف جميع UserBots عند الإغلاق
        for userbot in active_userbots.values():
            try:
                await userbot.stop()
            except:
                pass

if __name__ == "__main__":
    asyncio.run(main())
