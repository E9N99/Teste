#!/usr/bin/env python3
"""
ميزة تغيير الكليشات - UserBot Factory
نظام شامل لتخصيص كليشات الفحص والحماية والأيدي
Author: Tepthon Source
"""

import os
import json
import asyncio
import logging
import tempfile
import shutil
import glob
import re
from datetime import datetime
from telethon import events
import time

try:
    from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active
    MONGODB_HANDLER_AVAILABLE = True
except ImportError:
    MONGODB_HANDLER_AVAILABLE = False
    def load_data(collection, default):
        return default
    def save_data(collection, data):
        return False
    def is_mongodb_active():
        return False

try:
    from .handler_registry import safe_register_handler
except ImportError:
    try:
        from handler_registry import safe_register_handler
    except ImportError:
        import sys
        sys.path.append('.')
        from المميزات.handler_registry import safe_register_handler

# إعدادات الميزة
DATA_DIR = os.getenv('DATA_DIR', '.')
FILE_PATH = os.path.join(DATA_DIR, 'custom_templates.json')
BACKUP_COUNT = 10  # عدد النسخ الاحتياطية المحفوظة
MAX_TEMPLATE_LENGTH = 4000  # الحد الأقصى لطول الكليشة

# نظام التسجيل
logger = logging.getLogger(__name__)

# نظام الحماية والتخزين المؤقت
_TEMPLATES_LOCK = asyncio.Lock()
_templates_cache = None
_cache_mtime = None

# أنواع الكليشات المسموحة
ALLOWED_TYPES = {'alive', 'pm', 'id', 'fahes', 'short_id', 'commands'}

# المتغيرات المسموحة لكل نوع
ALLOWED_PLACEHOLDERS = {
    'alive': {'database', 'tepver', 'telever', 'pyver', 'uptime', 'ping', 'mention', 'name', 'date', 'factory_version', 'ALIVE_TEXT'},
    'pm': {'mention', 'fullname', 'warns', 'totalwarns'},
    'id': {'fullname', 'rotbat', 'userid', 'username', 'count', 'title', 'mention', 'name', 'bio', 'type', 'id', 'first_name', 'last_name', 'phone', 'is_premium', 'is_bot', 'yourphoto', 'DevMido', 'create'},
    'fahes': {'name', 'fullname', 'user_id', 'userid', 'username', 'mention', 'phone', 'bio', 'is_premium', 'account_type', 'rotbat', 'first_name', 'last_name', 'DevMido', 'tepver', 'uptime', 'telever', 'ping', 'date', 'pyver', 'factory_version'},
    'short_id': {'name', 'fullname', 'userid', 'username', 'mention', 'bio', 'is_premium', 'photo_count', 'interaction', 'creation', 'rotba', 'first_name', 'last_name'},
    'commands': {'display_name', 'account_name', 'account_username', 'tepver', 'factory_version'}
}

async def create_backup(data):
    """إنشاء نسخة احتياطية من البيانات"""
    try:
        # لا إنشاء نسخة احتياطية إذا لم تكن هناك بيانات
        if not data:
            return None
            
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = f"{FILE_PATH}.backup.{timestamp}"
        
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # تنظيف النسخ القديمة
        backup_pattern = f"{FILE_PATH}.backup.*"
        backups = sorted(glob.glob(backup_pattern))
        if len(backups) > BACKUP_COUNT:
            for old_backup in backups[:-BACKUP_COUNT]:
                try:
                    os.remove(old_backup)
                except Exception as e:
                    logger.warning(f"Failed to remove old backup {old_backup}: {e}")
                    
        logger.info(f"Created backup: {backup_path}")
        return backup_path
    except Exception as e:
        logger.error(f"Failed to create backup: {e}")
        return None

async def restore_latest_backup():
    """استعادة أحدث نسخة احتياطية"""
    try:
        backup_pattern = f"{FILE_PATH}.backup.*"
        backups = sorted(glob.glob(backup_pattern), reverse=True)
        
        if backups:
            latest_backup = backups[0]
            with open(latest_backup, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"Restored from backup: {latest_backup}")
            return data
        else:
            logger.warning("No backups found")
            return {}
    except Exception as e:
        logger.error(f"Failed to restore backup: {e}")
        return {}

async def read_data():
    """قراءة البيانات بشكل آمن مع التخزين المؤقت"""
    global _templates_cache, _cache_mtime
    
    async with _TEMPLATES_LOCK:
        try:
            if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
                data = load_data('custom_templates', {})
                _templates_cache = data.copy() if data else {}
                logger.info(f"Templates data loaded from MongoDB, {len(_templates_cache)} users")
                return _templates_cache.copy()
            
            if os.path.exists(FILE_PATH):
                current_mtime = os.path.getmtime(FILE_PATH)
                if _templates_cache is not None and _cache_mtime == current_mtime:
                    return _templates_cache.copy()
                
                with open(FILE_PATH, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                _templates_cache = data.copy()
                _cache_mtime = current_mtime
                
                logger.info(f"Templates data loaded successfully, {len(data)} users")
                return data
            else:
                _templates_cache = {}
                _cache_mtime = None
                return {}
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in templates file: {e}")
            
            # إنشاء نسخة من الملف التالف
            corrupt_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            corrupt_path = f"{FILE_PATH}.corrupt.{corrupt_timestamp}"
            try:
                shutil.move(FILE_PATH, corrupt_path)
                logger.warning(f"Moved corrupt file to: {corrupt_path}")
            except Exception as move_e:
                logger.error(f"Failed to move corrupt file: {move_e}")
            
            # محاولة استعادة من النسخة الاحتياطية
            restored_data = await restore_latest_backup()
            if restored_data:
                # تخزين البيانات المستعادة في الكاش وترك write_data_atomic للعملية التالية
                _templates_cache = restored_data.copy()
                _cache_mtime = None  # إشارة لإعادة تحميل الملف
                
                # كتابة البيانات المستعادة بدون استخدام القفل (نحن داخله بالفعل)
                try:
                    dir_path = os.path.dirname(FILE_PATH)
                    if not os.path.exists(dir_path):
                        os.makedirs(dir_path)
                    
                    with tempfile.NamedTemporaryFile(
                        mode='w', 
                        encoding='utf-8', 
                        dir=dir_path, 
                        prefix='.temp_templates_',
                        suffix='.json',
                        delete=False
                    ) as temp_file:
                        json.dump(restored_data, temp_file, ensure_ascii=False, indent=2)
                        temp_file.flush()
                        os.fsync(temp_file.fileno())
                        temp_path = temp_file.name
                    
                    # نقل ذري للملف النهائي
                    if os.name == 'nt':  # Windows
                        if os.path.exists(FILE_PATH):
                            os.remove(FILE_PATH)
                    shutil.move(temp_path, FILE_PATH)
                    
                    _cache_mtime = os.path.getmtime(FILE_PATH)
                    logger.info("Successfully restored data from backup after corruption")
                    
                except Exception as restore_e:
                    logger.error(f"Failed to write restored data: {restore_e}")
                    # تنظيف الملف المؤقت إن وجد
                    try:
                        if 'temp_path' in locals() and os.path.exists(temp_path):
                            os.remove(temp_path)
                    except:
                        pass
                
                return restored_data
            else:
                # البدء بملف جديد
                _templates_cache = {}
                _cache_mtime = None
                return {}
                
        except Exception as e:
            logger.error(f"Unexpected error reading templates: {e}")
            _templates_cache = {}
            _cache_mtime = None
            return {}

async def write_data_atomic(data):
    """كتابة البيانات بشكل ذري وآمن"""
    global _templates_cache, _cache_mtime
    
    if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
        async with _TEMPLATES_LOCK:
            try:
                success = save_data('custom_templates', data)
                if success:
                    _templates_cache = data.copy()
                    logger.info(f"Templates data saved to MongoDB, {len(data)} users")
                return success
            except Exception as e:
                logger.error(f"Failed to save templates to MongoDB: {e}")
                return False
    
    backup_data = None
    if os.path.exists(FILE_PATH):
        try:
            with open(FILE_PATH, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
        except Exception as e:
            logger.warning(f"Failed to read current data for backup: {e}")
    
    async with _TEMPLATES_LOCK:
        try:
            if backup_data is not None:
                await create_backup(backup_data)
            
            dir_path = os.path.dirname(FILE_PATH)
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
            
            with tempfile.NamedTemporaryFile(
                mode='w', 
                encoding='utf-8', 
                dir=dir_path, 
                prefix='.temp_templates_',
                suffix='.json',
                delete=False
            ) as temp_file:
                json.dump(data, temp_file, ensure_ascii=False, indent=2)
                temp_file.flush()
                os.fsync(temp_file.fileno())
                temp_path = temp_file.name
            
            if os.name == 'nt':
                if os.path.exists(FILE_PATH):
                    os.remove(FILE_PATH)
            shutil.move(temp_path, FILE_PATH)
            
            _templates_cache = data.copy()
            _cache_mtime = os.path.getmtime(FILE_PATH)
            
            logger.info(f"Templates data saved successfully, {len(data)} users")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save templates data: {e}")
            try:
                if 'temp_path' in locals() and os.path.exists(temp_path):
                    os.remove(temp_path)
            except:
                pass
            return False

def validate_template(template_type, text):
    """التحقق من صحة الكليشة"""
    errors = []
    
    # فحص النوع
    if template_type not in ALLOWED_TYPES:
        errors.append(f"نوع الكليشة غير مدعوم: {template_type}")
    
    # فحص النص
    if not isinstance(text, str):
        errors.append("النص يجب أن يكون نصاً")
        return errors
    
    if not text.strip():
        errors.append("النص لا يمكن أن يكون فارغاً")
    
    if len(text) > MAX_TEMPLATE_LENGTH:
        errors.append(f"النص طويل جداً (الحد الأقصى {MAX_TEMPLATE_LENGTH} حرف)")
    
    # فحص المتغيرات المسموحة
    if template_type in ALLOWED_PLACEHOLDERS:
        allowed = ALLOWED_PLACEHOLDERS[template_type]
        placeholders_in_text = set(re.findall(r'\{(\w+)\}', text))
        invalid_placeholders = placeholders_in_text - allowed
        
        if invalid_placeholders:
            errors.append(
                f"متغيرات غير مدعومة لهذا النوع: {', '.join(invalid_placeholders)}\n"
                f"المتغيرات المسموحة: {', '.join(sorted(allowed))}"
            )
    
    return errors

async def get_user_template(user_id, template_type):
    """الحصول على كليشة مخصصة للمستخدم"""
    try:
        data = await read_data()
        user_templates = data.get(str(user_id), {})
        return user_templates.get(template_type)
    except Exception as e:
        logger.error(f"Failed to get template for user {user_id}, type {template_type}: {e}")
        return None

async def set_user_template(user_id, template_type, template_text):
    """تعيين كليشة مخصصة للمستخدم"""
    try:
        # التحقق من صحة البيانات
        validation_errors = validate_template(template_type, template_text)
        if validation_errors:
            return False, "\n".join(validation_errors)
        
        data = await read_data()
        if str(user_id) not in data:
            data[str(user_id)] = {}
        
        data[str(user_id)][template_type] = template_text
        success = await write_data_atomic(data)
        
        if success:
            logger.info(f"Template set for user {user_id}, type {template_type}")
            return True, "تم حفظ الكليشة بنجاح"
        else:
            return False, "فشل في حفظ الكليشة"
            
    except Exception as e:
        logger.error(f"Failed to set template for user {user_id}, type {template_type}: {e}")
        return False, f"خطأ في حفظ الكليشة: {str(e)}"

async def delete_user_template(user_id, template_type):
    """حذف كليشة مخصصة للمستخدم"""
    try:
        data = await read_data()
        
        if str(user_id) not in data:
            return False, "لا توجد كليشات محفوظة لهذا المستخدم"
        
        if template_type not in data[str(user_id)]:
            return False, f"لا توجد كليشة محفوظة من النوع {template_type}"
        
        del data[str(user_id)][template_type]
        
        # حذف المستخدم إذا لم تعد له كليشات
        if not data[str(user_id)]:
            del data[str(user_id)]
        
        success = await write_data_atomic(data)
        
        if success:
            logger.info(f"Template deleted for user {user_id}, type {template_type}")
            return True, "تم حذف الكليشة بنجاح"
        else:
            return False, "فشل في حذف الكليشة"
            
    except Exception as e:
        logger.error(f"Failed to delete template for user {user_id}, type {template_type}: {e}")
        return False, f"خطأ في حذف الكليشة: {str(e)}"

# كليشات الفحص الافتراضية
DEFAULT_ALIVE_TEMPLATES = [
    """ᯎَ   {ALIVE_TEXT} ، 🕸.

🪐 ‹ 𝖣𝖺T𝖺𝖡𝗎َ𝖲𝖾 :  {database}
🪐 ‹ Teptɦօռ 𝖵𝖾𝗋𝗌ْ𝗂𝗈َ𝗇 : {tepver} .
🪐 ‹ ƚᥱᥣƚᥱᏂ᥆ꪀ 𝖵𝖾𝗋𝗌ْ𝗂𝗈َ𝖭 : {telever} .
🪐‹ ٰ𝖯𝗒𝖳𝗁𝗈𝖭 𝖵𝖾𝗋𝗌𝗂𝗈َ𝖭 : {pyver} .
🪐 ‹ ٰ𝖴𝗉 𝖳ْ𝗂𝖬𝖾 : {uptime} .""",
    
    """↻ ‌‌| 𝐌𝐄 ‌‌‏⚚ {mention} .
↻ | 𝐔𝐏𝐓𝐈𝐌𝐄 ‌‌‏⚚ {uptime} .
↻ | 𝐏𝐘𝐓𝐇𝐎𝐍 ‌‌‏⚚ {pyver} .
↻ | 𝐓𝐄𝐋𝐄𝐓𝐇𝐎𝐍 ‌‌‏⚚ {telever} .
↻ | 𝐏𝐈𝐍𝐆 ‌‌‏⚚  {ping} .
↻ | 𝐓𝐄𝐏𝐓𝐇𝐎𝐍 ‌‌‏⚚ {tepver} .""",
    
    """☼ TEᑭTᕼOᑎ ‌‌‏𓅓 . 
——————⛥ ——————
☼ ⤶ TEᒪETᕼOᑎ 𓋪 {telever}
☼ ⤶ ᑭYTᕼOᑎ 𓋪 {pyver}
☼ ⤶ ᑌᑭTIᗰE 𓋪 {uptime}
☼ ⤶ ᑭIᑎG 𓋪 {ping}
☼ ⤶ OᗯᑎEᖇ 𓋪 {mention}
——————⛥——————""",
    
    """تيـبثون يـورز بـوت 🪽

اصـدار التـيبثون : {tepver}
اصـدار الـبايثون : {pyver}
مـده الـتشغيل : {uptime}
البـنج : {ping}
اسم حسـابك : {mention}""",
    
    """✦━───━✦✦━───━✦  
⚝ 𝓞𝔀𝓷𝓮𝓻 ⤠ {mention}ㅤ  
⚝ 𝓟𝔂𝓽𝓱𝓸𝓷 ⤠ {pyver} 
⚝ 𝓣𝓮𝓵𝓮𝓽𝓱𝓸𝓷 ⤠ {telever}  
⚝ 𝓤𝓹𝓽𝓲𝓶𝓮 ⤠ {uptime}  
⚝ 𝓟𝓲𝓷𝓰 ⤠ {ping}%  
⚝ 𝓓𝓪𝓽𝓮 ⤠ {date}  
✦━───━✦✦━───━✦""",
    
    """سُـورس تيـبثون قـيد العمـل 🕷️

اصـدار التـيبثون : {tepver}
اصـدار الـبايثون : {pyver}
مـده الـتشغيل : {uptime}
البـنج : {ping}
اصـدار المصنع : {factory_version}
اسم حسـابك : {mention}"""
]

# كليشات الحماية الافتراضية
DEFAULT_PM_TEMPLATES = [
    """╔═══✦༺🏜️༻✦═══╗
⌯مرحباً بك {mention}، أسعدني تواصلك 
⌯ حالياً لا أستطيع الرد، ربما أكون في وقت خاص.
⌯ رجاءً اترك رسالتك، وسأرد بكل ود عند التفرغ.

⇍ عدد التحذيرات: {warns}/{totalwarns}
╚═══✦༺🏜️༻✦═══╝""",
    
    """╭──── 𓆩🕊️𓆪 ────╮
⇍ اهـلا يـا : {mention} 

حالياً أنا مو متواجد ، يمكن مزاجي معزول أو مشغول شوي.

اكتب اللي تحب توصله، وراح أرجع لك 
وقت الفراغ . ✍️ 

- تحذيرات النظام: {warns}/{totalwarns}
╰────𓆩🕊️𓆪────╯""",
    
    """ᯓ 𝗦𝗼𝗨𝗿𝗰𝗲 𝗧𝗲𝗽𝘁𝗵𝗼𝗻  - الـرد التلقـائي 〽️
•──────────────•

❞ مرحبًـا - {fullname} </> ❝

⤶ قد اكـون مشغـول او غيـر موجـود حاليـًا ؟!
⤶ لا تقـم بـ إزعاجـي والا سـوف يتم حظـرك تلقائــيًا . . .

⤶ عدد رسائلك {warns} اذا تم ارسال اكثر من {totalwarns} رسائل ، سيتم حظرك

⤶ فقط قل سبب مجيئك وانتظـر الـرد ⏳""",
    
    """مـرحبـا يا ⟨ {mention} ⟩

⇍ يمكن تعبان اليوم 🤧
⇍ اكتب رسالتك واستني الرد 
⇍ لا تخالف عدد التحذيزات

❨  {warns}/{totalwarns} ❩""",
    
    """ههلا يروحـي : {mention}  ♡. 

✦━───━✦
صـاحب الحـساب مشـغول آلان لا تبعت رسآيل 🧫  . 

سيتـم حـظرك فـقط قـول 🧫  . 

سبـب مجـيئك آو مشڪلتـك 🧫  . 

عنـد مـآ يعود سـوف يوافق عليـك 🧫  . 
 
 ⤻ ❨  {warns}/{totalwarns} ❩""",
    
    """◟ 𝗁𝗂 𝗉𝗋𝗈 ? {mention} 
━─━─━─━─━─━─━
◟𝖨 ِ𝗆ِ𝖺𝗒 ِ𝖻ِ𝖾 ِ𝖻𝗎َ𝗌𝗒 ِ𝗈ِ𝗋 ِ𝗌ِ𝗅ِ𝖾ِ𝖾ِ𝗉𝗂𝗇ِ𝗀 🪔.
◟ِ𝗃𝗎َِ!𝗌𝗍 َِ𝗅𝖾ِ𝖺𝗏ِ𝖾 𝗒َِ𝗈𝗎ِ𝗋 𝗆𝖾𝗌ِ𝗌ِ𝖺𝗀𝖾 🪔.
◟ِِ𝖺ِ𝗇𝖽 𝗅𝖾ِ𝖺ِ𝗏𝖾 ِ𝗌َِ!𝖾ِ𝗇𝗍𝗅𝗒 🪔.
_ _ _ 
⟨ {warns}/{totalwarns} ⟩""",
    
    """ᯎ ٰ𝖧ْ𝗂 ِ𝖯ِ𝗋ِ𝗈 - {mention} 🤹🏻‍♂️.
ᯎ ِ𝖶ِ𝖺ْ𝗂ِ𝗍 ٰ𝖥ِ𝗈ِ𝗋 ِ𝖺ٍ𝖭ِ𝗌ِ𝗐ِ𝖾ِ𝗋 😲.

ꔹ┉ ┉ ┉ ┉ ┉ ┉ ┉ ┉ ┉ ┉ꔹ 

• ٰ𝖸ِ𝗈ِ𝗎 ٍ𝖧ِ𝖺ٰ𝖵ِ𝖾 {warns}/{totalwarns} ٍ𝖮ِ𝗉ِ𝗍𝗂𝗈ٍ𝖭ِ𝗌 ❕.
~ Hello - {mention} 🤴🏻."""
]

# كليشات الأيدي الافتراضية
DEFAULT_ID_TEMPLATES = [
    """‎🫀┊Yor NaMe 𖠄 {fullname}
‌‎🫀┊‌‎StAts 𖠄 {rotbat}
‎🫀┊Yor iD 𖠄 {userid} 
‌‎🫀┊UsEr 𖠄 {username} 
‌‎🫀┊CoUnt 𖠄 {count} 
‌‎🫀┊‌‎GrOup 𖠄 {title}""",
    
    """- اسمِـك ⁞ {fullname} 🙈 . 
- ايديَك  ⁞ {userid} 🙈 . 
- يـوزركَ الجـميل ⁞ {mention}  🩵. 
- رتبـتك الحـلوة ⁞ {rotbat}  🩵.""",
    
    """⌯ اسـمك : ⟨ {fullname} ⟩
⇍ ايـديك : ⟨ {userid} ⟩
⇍ يوزر حسابك : ⟨ {mention} ⟩
⇍ عـدد صـورك : ⟨ {count} ⟩
⇍ تـفاعلك : ⟨ {rotbat} ⟩""",
    
    """🔰 معلومات المستخدم:
╔═══════════════╗
║ الاسم: {fullname}
║ المعرف: {mention}
║ الأيدي: {userid}
║ الرتبة: {rotbat}
║ المجموعة: {title}
╚═══════════════╝"""
]

# كليشات الفحص الافتراضية
DEFAULT_FAHES_TEMPLATES = [
    """🔍 فحص حسابك

━━━━━━━━━━━━━━━
👤 الاسم: {fullname}
🆔 الآيدي: {userid}
📱 اليوزر: {mention}
📞 الهاتف: {phone}
━━━━━━━━━━━━━━━
✅ حسابك يعمل بشكل صحيح

╭◉ᚐ 𝗗𝗲𝗩 𝗠𝗜𝗗𝗢 🤹🏻‍♂️
╰⬣ᚐ @Tepthon""",

    """⚡ ᴀᴄᴄᴏᴜɴᴛ ᴄʜᴇᴄᴋ ⚡

╭◉ᚐ ɴᴀᴍᴇ : {fullname}
╰⬣ᚐ ɪᴅ : {userid}
╭⊚ᚐ ᴜsᴇʀ : {mention}  
╰◉ᚐ ᴀᴄᴄᴏᴜɴᴛ : {account_type}

✓ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ ɪs ᴡᴏʀᴋɪɴɢ

{DevMido}""",

    """╔═══✦༺🔍༻✦═══╗
⌯ الاسم الكامل: {fullname}
⌯ معرف الحساب: {userid}
⌯ اليوزر: {username}
⌯ الحالة: {account_type}

✅ جميع الأنظمة تعمل بشكل طبيعي
╚═══✦༺🔍༻✦═══╝""",

    """🌟 فـحص الحـساب 🌟

⇍ اسمك : {fullname}
⇍ ايديك : {userid}
⇍ يوزرك : {mention}
⇍ رتبتك : {rotbat}

━━━━━━━━━━━━━
✨ الحساب نشط ويعمل بكفاءة"""
]

# كليشات .ا الافتراضية (short_id)
DEFAULT_SHORT_ID_TEMPLATES = [
    """◅ مـعلومـات المسـتخـدم مـن تيبـثون 

❈ الاسـم ⇠ {name}
❈ المعـرف ⇠ @{username}
❈ الايـدي ⇠ `{userid}`
❈ الرتبـــه ⇠ مالك الحساب
❈ الحـساب بريميوم ⇠ {is_premium}
❈ الصـور ⇠ {photo_count}
❈ البايـو ⇠ {bio}
❈ التفاعل ⇠ {interaction}
❈ الانشاء ⇠ {creation}""",

    """[⭐](tg://emoji?id=5368324170671202286) ❰ 𝗣𝗥𝗘𝗠𝗜𝗨𝗠 ❱ [⭐](tg://emoji?id=5368324170671202286)

[✦](tg://emoji?id=5371621786988920596) 𝗡𝗮𝗺𝗲 ⇠ {name}
[✦](tg://emoji?id=5371621786988920596) 𝗨𝘀𝗲𝗿 ⇠ @{username}
[✦](tg://emoji?id=5371621786988920596) 𝗜𝗗 ⇠ `{userid}`
[✦](tg://emoji?id=5371621786988920596) 𝗦𝘁𝗮𝘁𝘂𝘀 ⇠ {is_premium}
[✦](tg://emoji?id=5371621786988920596) 𝗣𝗵𝗼𝘁𝗼𝘀 ⇠ {photo_count}""",

    """━━━━━━━━━━━━━━━━━
❈ الاسم : {name}
❈ المعرف : @{username}
❈ الايدي : `{userid}`
❈ البريميوم : {is_premium}
❈ الصور : {photo_count}
❈ البايو : {bio}
━━━━━━━━━━━━━━━━━"""
]

def get_template_by_type(template_type, index=0):
    """الحصول على كليشة افتراضية حسب النوع والفهرس"""
    templates_map = {
        'alive': DEFAULT_ALIVE_TEMPLATES,
        'pm': DEFAULT_PM_TEMPLATES,
        'id': DEFAULT_ID_TEMPLATES,
        'fahes': DEFAULT_FAHES_TEMPLATES,
        'short_id': DEFAULT_SHORT_ID_TEMPLATES
    }
    templates = templates_map.get(template_type, [])
    if 0 <= index < len(templates):
        return templates[index]
    return templates[0] if templates else None

def init_feature(client, user_id, owner_name):
    """تسجيل أوامر تغيير الكليشات"""
    
    # أمر عرض قائمة أوامر تغيير الكليشات
    @safe_register_handler(client, events.NewMessage, "المميزات/تغيير_الكليشات.py", pattern=r'^\.م28$', outgoing=True)
    async def show_templates_commands(event):
        """عرض قائمة أوامر تغيير الكليشات"""
        text = """**🎨 اوامـر تغـيير الكـليشات**

**📋 الأوامـر المتاحـة:**

**🤹🏻‍♂️ كليشات الفحص:**
⌯ `.تعيين كليشة الفحص` - لتعيين كليشة فحص مخصصة
⌯ `.حذف كليشة الفحص` - لحذف الكليشة المخصصة
⌯ `.عرض كليشات الفحص` - لعرض القوالب المتاحة

**🕊️ كليشات الحماية:**  
⌯ `.تعيين كليشة الحمايه` - لتعيين كليشة حماية مخصصة
⌯ `.حذف كليشة الحمايه` - لحذف الكليشة المخصصة
⌯ `.عرض كليشات الحمايه` - لعرض القوالب المتاحة

**🙈 كليشات الأيدي:**
⌯ `.تعيين كليشة الايدي` - لتعيين كليشة أيدي مخصصة
⌯ `.حذف كليشة الايدي` - لحذف الكليشة المخصصة  
⌯ `.عرض كليشات الايدي` - لعرض القوالب المتاحة

**⭐ كليشات .ا (الايدي المختصر):**
⌯ `.كليشة ا` - لتعيين كليشة .ا مخصصة مع إيموجي بريميوم
⌯ `.حذف كليشة ا` - لحذف الكليشة المخصصة
⌯ `.معاينة ا` - لمعاينة الكليشة الحالية
⌯ `.عرض كليشات ا` - لعرض القوالب المتاحة

**📝 ملاحظات مهمة:**
⇍ جميع الأوامر أعلاه تستخدم بالرد على الكليشة المراد تعيينها
⇍ استخدم (.) قبل كل أمر
⇍ يمكنك استخدام المتغيرات الديناميكية مثل {mention}, {uptime}, إلخ
⇍ **لإضافة إيموجي بريميوم:** `[🔥](tg://emoji?id=EMOJI_ID)`

**[𓏺 𝗦𝗼𝗨𝗿𝗰𝗲 𝗧𝗲𝗽𝘁𝗵𝗼𝗻 - سـورس تـيبثون](t.me/TepthonHelp)**"""
        
        await event.edit(text)
        logger.info(f"Displayed templates commands menu for {owner_name}")

    # أوامر كليشات الفحص
    @client.on(events.NewMessage(pattern=r'^\.تعيين كليشة الفحص$', outgoing=True))
    async def set_alive_template(event):
        """تعيين كليشة فحص مخصصة"""
        if not event.is_reply:
            await event.edit("❌ **استخدم الأمر بالرد على الكليشة المراد تعيينها**")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            template_text = reply_msg.text or reply_msg.caption
            
            if not template_text:
                await event.edit("❌ **الرسالة المرد عليها فارغة**")
                return
            
            success, message = await set_user_template(user_id, 'alive', template_text)
            if success:
                await event.edit("✅ **تم تعيين كليشة الفحص بنجاح!**\n\n"
                               "🔄 **ستظهر الكليشة الجديدة عند استخدام أمر** `.فحص`")
            else:
                await event.edit(f"❌ **خطأ في حفظ الكليشة:**\n\n{message}")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع في تعيين كليشة الفحص:** `{str(e)}`")
            logger.error(f"Unexpected error in set_alive_template for user {user_id}: {e}")
        
        logger.info(f"Custom alive template set by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.حذف كليشة الفحص$', outgoing=True))
    async def delete_alive_template(event):
        """حذف كليشة الفحص المخصصة"""
        success, message = await delete_user_template(user_id, 'alive')
        if success:
            await event.edit("✅ **تم حذف كليشة الفحص المخصصة**\n\n"
                           "🔄 **سيتم استخدام الكليشة الافتراضية**")
        else:
            await event.edit(f"❌ **خطأ في حذف الكليشة:**\n\n{message}")
        
        logger.info(f"Custom alive template deleted by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.عرض كليشات الفحص$', outgoing=True))
    async def show_alive_templates(event):
        """عرض قوالب كليشات الفحص المتاحة"""
        text = "**🤹🏻‍♂️ قوالب كليشات الفحص المتاحة:**\n\n"
        
        for i, template in enumerate(DEFAULT_ALIVE_TEMPLATES, 1):
            preview = template[:100] + "..." if len(template) > 100 else template
            text += f"**{i}.** `{preview}`\n\n"
        
        text += "**📋 للاستخدام:** انسخ القالب المناسب وارد عليه بأمر `.تعيين كليشة الفحص`"
        
        await event.edit(text)
        logger.info(f"Alive templates list shown by {owner_name}")

    # أوامر كليشات الحماية
    @client.on(events.NewMessage(pattern=r'^\.تعيين كليشة الحمايه$', outgoing=True))
    async def set_pm_template(event):
        """تعيين كليشة حماية مخصصة"""
        if not event.is_reply:
            await event.edit("❌ **استخدم الأمر بالرد على الكليشة المراد تعيينها**")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            template_text = reply_msg.text or reply_msg.caption
            
            if not template_text:
                await event.edit("❌ **الرسالة المرد عليها فارغة**")
                return
            
            success, message = await set_user_template(user_id, 'pm', template_text)
            if success:
                await event.edit("✅ **تم تعيين كليشة الحماية بنجاح!**\n\n"
                               "🔄 **ستظهر الكليشة الجديدة في الرد التلقائي**")
            else:
                await event.edit(f"❌ **خطأ في حفظ الكليشة:**\n\n{message}")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع في تعيين كليشة الحماية:** `{str(e)}`")
            logger.error(f"Unexpected error in set_pm_template for user {user_id}: {e}")
        
        logger.info(f"Custom PM template set by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.حذف كليشة الحمايه$', outgoing=True))
    async def delete_pm_template(event):
        """حذف كليشة الحماية المخصصة"""
        success, message = await delete_user_template(user_id, 'pm')
        if success:
            await event.edit("✅ **تم حذف كليشة الحماية المخصصة**\n\n"
                           "🔄 **سيتم استخدام الكليشة الافتراضية**")
        else:
            await event.edit(f"❌ **خطأ في حذف الكليشة:**\n\n{message}")
        
        logger.info(f"Custom PM template deleted by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.عرض كليشات الحمايه$', outgoing=True))
    async def show_pm_templates(event):
        """عرض قوالب كليشات الحماية المتاحة"""
        text = "**🕊️ قوالب كليشات الحماية المتاحة:**\n\n"
        
        for i, template in enumerate(DEFAULT_PM_TEMPLATES, 1):
            preview = template[:100] + "..." if len(template) > 100 else template
            text += f"**{i}.** `{preview}`\n\n"
        
        text += "**📋 للاستخدام:** انسخ القالب المناسب وارد عليه بأمر `.تعيين كليشة الحمايه`"
        
        await event.edit(text)
        logger.info(f"PM templates list shown by {owner_name}")

    # أوامر كليشات الأيدي
    @client.on(events.NewMessage(pattern=r'^\.تعيين كليشة الايدي$', outgoing=True))
    async def set_id_template(event):
        """تعيين كليشة أيدي مخصصة"""
        if not event.is_reply:
            await event.edit("❌ **استخدم الأمر بالرد على الكليشة المراد تعيينها**")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            template_text = reply_msg.text or reply_msg.caption
            
            if not template_text:
                await event.edit("❌ **الرسالة المرد عليها فارغة**")
                return
            
            success, message = await set_user_template(user_id, 'id', template_text)
            if success:
                await event.edit("✅ **تم تعيين كليشة الأيدي بنجاح!**\n\n"
                               "🔄 **ستظهر الكليشة الجديدة عند استخدام أمر** `.ايدي`")
            else:
                await event.edit(f"❌ **خطأ في حفظ الكليشة:**\n\n{message}")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع في تعيين كليشة الأيدي:** `{str(e)}`")
            logger.error(f"Unexpected error in set_id_template for user {user_id}: {e}")
        
        logger.info(f"Custom ID template set by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.حذف كليشة الايدي$', outgoing=True))
    async def delete_id_template(event):
        """حذف كليشة الأيدي المخصصة"""
        success, message = await delete_user_template(user_id, 'id')
        if success:
            await event.edit("✅ **تم حذف كليشة الأيدي المخصصة**\n\n"
                           "🔄 **سيتم استخدام الكليشة الافتراضية**")
        else:
            await event.edit(f"❌ **خطأ في حذف الكليشة:**\n\n{message}")
        
        logger.info(f"Custom ID template deleted by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.عرض كليشات الايدي$', outgoing=True))
    async def show_id_templates(event):
        """عرض قوالب كليشات الأيدي المتاحة"""
        text = "**🙈 قوالب كليشات الأيدي المتاحة:**\n\n"
        
        for i, template in enumerate(DEFAULT_ID_TEMPLATES, 1):
            preview = template[:100] + "..." if len(template) > 100 else template
            text += f"**{i}.** `{preview}`\n\n"
        
        text += "**📋 للاستخدام:** انسخ القالب المناسب وارد عليه بأمر `.تعيين كليشة الايدي`"
        
        await event.edit(text)
        logger.info(f"ID templates list shown by {owner_name}")

    # أوامر كليشات الفحص
    @client.on(events.NewMessage(pattern=r'^\.تعيين كليشة فحص$', outgoing=True))
    async def set_fahes_template(event):
        """تعيين كليشة فحص مخصصة"""
        if not event.is_reply:
            await event.edit("❌ **استخدم الأمر بالرد على الكليشة المراد تعيينها**")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            template_text = reply_msg.text or reply_msg.caption
            
            if not template_text:
                await event.edit("❌ **الرسالة المرد عليها فارغة**")
                return
            
            success, message = await set_user_template(user_id, 'fahes', template_text)
            if success:
                await event.edit("✅ **تم تعيين كليشة الفحص بنجاح!**\n\n"
                               "🔄 **ستظهر الكليشة الجديدة عند استخدام أمر** `.فحص`")
            else:
                await event.edit(f"❌ **خطأ في حفظ الكليشة:**\n\n{message}")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع في تعيين كليشة الفحص:** `{str(e)}`")
            logger.error(f"Unexpected error in set_fahes_template for user {user_id}: {e}")
        
        logger.info(f"Custom fahes template set by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.حذف كليشة فحص$', outgoing=True))
    async def delete_fahes_template(event):
        """حذف كليشة الفحص المخصصة"""
        success, message = await delete_user_template(user_id, 'fahes')
        if success:
            await event.edit("✅ **تم حذف كليشة الفحص المخصصة**\n\n"
                           "🔄 **سيتم استخدام الكليشة الافتراضية**")
        else:
            await event.edit(f"❌ **خطأ في حذف الكليشة:**\n\n{message}")
        
        logger.info(f"Custom fahes template deleted by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.عرض كليشات فحص$', outgoing=True))
    async def show_fahes_templates(event):
        """عرض قوالب كليشات الفحص المتاحة"""
        text = "**🔍 قوالب كليشات الفحص المتاحة:**\n\n"
        
        for i, template in enumerate(DEFAULT_FAHES_TEMPLATES, 1):
            preview = template[:100] + "..." if len(template) > 100 else template
            text += f"**{i}.** `{preview}`\n\n"
        
        text += "**📋 للاستخدام:** انسخ القالب المناسب وارد عليه بأمر `.تعيين كليشة فحص`"
        
        await event.edit(text)
        logger.info(f"Fahes templates list shown by {owner_name}")

    # أوامر كليشة .ا (short_id)
    @client.on(events.NewMessage(pattern=r'^\.كليشة ا$', outgoing=True))
    async def set_short_id_template(event):
        """تعيين كليشة .ا مخصصة"""
        if not event.is_reply:
            await event.edit("""❌ **استخدم الأمر بالرد على الكليشة المراد تعيينها**

**📋 المتغيرات المتاحة:**
• `{name}` - الاسم
• `{username}` - المعرف
• `{userid}` - الآيدي
• `{bio}` - البايو
• `{photo_count}` - عدد الصور
• `{is_premium}` - حالة البريميوم
• `{interaction}` - التفاعل
• `{creation}` - تاريخ الإنشاء

**💡 مثال للإيموجي المميز:**
`[🔥](tg://emoji?id=5449692618151695997)`""")
            return
        
        try:
            reply_msg = await event.get_reply_message()
            template_text = reply_msg.text or reply_msg.caption
            
            if not template_text:
                await event.edit("❌ **الرسالة المرد عليها فارغة**")
                return
            
            success, message = await set_user_template(user_id, 'short_id', template_text)
            if success:
                await event.edit("✅ **تم تعيين كليشة .ا بنجاح!**\n\n"
                               "🔄 **ستظهر الكليشة الجديدة عند استخدام أمر** `.ا`")
            else:
                await event.edit(f"❌ **خطأ في حفظ الكليشة:**\n\n{message}")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ غير متوقع:** `{str(e)}`")
            logger.error(f"Unexpected error in set_short_id_template for user {user_id}: {e}")
        
        logger.info(f"Custom short_id template set by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.حذف كليشة ا$', outgoing=True))
    async def delete_short_id_template(event):
        """حذف كليشة .ا المخصصة"""
        success, message = await delete_user_template(user_id, 'short_id')
        if success:
            await event.edit("✅ **تم حذف كليشة .ا المخصصة**\n\n"
                           "🔄 **سيتم استخدام الكليشة الافتراضية**")
        else:
            await event.edit(f"❌ **خطأ في حذف الكليشة:**\n\n{message}")
        
        logger.info(f"Custom short_id template deleted by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.معاينة ا$', outgoing=True))
    async def preview_short_id_template(event):
        """معاينة كليشة .ا الحالية"""
        try:
            custom_template = get_custom_short_id_template(user_id)
            
            if custom_template:
                await event.edit(f"**👁 معاينة كليشة .ا المخصصة:**\n\n{custom_template}\n\n"
                               "━━━━━━━━━━━━━\n"
                               "💡 **لتغييرها:** `.كليشة ا`\n"
                               "🗑 **لحذفها:** `.حذف كليشة ا`")
            else:
                default_template = DEFAULT_SHORT_ID_TEMPLATES[0] if DEFAULT_SHORT_ID_TEMPLATES else "لا توجد كليشة افتراضية"
                await event.edit(f"**👁 كليشة .ا الافتراضية:**\n\n{default_template}\n\n"
                               "━━━━━━━━━━━━━\n"
                               "💡 **لتخصيصها:** `.كليشة ا` بالرد على كليشتك")
        except Exception as e:
            await event.edit(f"❌ **خطأ:** `{str(e)}`")
        
        logger.info(f"Short_id template preview shown by {owner_name}")

    @client.on(events.NewMessage(pattern=r'^\.عرض كليشات ا$', outgoing=True))
    async def show_short_id_templates(event):
        """عرض قوالب كليشات .ا المتاحة"""
        text = "**📋 قوالب كليشات .ا المتاحة:**\n\n"
        
        for i, template in enumerate(DEFAULT_SHORT_ID_TEMPLATES, 1):
            preview = template[:100] + "..." if len(template) > 100 else template
            text += f"**{i}.** `{preview}`\n\n"
        
        text += "**📋 للاستخدام:** انسخ القالب المناسب وارد عليه بأمر `.كليشة ا`"
        
        await event.edit(text)
        logger.info(f"Short_id templates list shown by {owner_name}")

    logger.info(f"Templates feature (.م28) initialized for {owner_name}")
    return True

# دوال مباشرة للوصول المتزامن للكليشات المخصصة
def read_templates_sync():
    """قراءة البيانات بشكل متزامن للاستخدام الخارجي - يدعم MongoDB و JSON"""
    try:
        # أولاً: محاولة القراءة من MongoDB إذا كان متاحاً
        if MONGODB_HANDLER_AVAILABLE and is_mongodb_active():
            try:
                data = load_data('custom_templates', {})
                if data:
                    logger.debug(f"Templates loaded from MongoDB: {len(data)} users")
                    return data
            except Exception as mongo_e:
                logger.warning(f"Failed to read from MongoDB, falling back to JSON: {mongo_e}")
        
        # ثانياً: القراءة من ملف JSON كـ fallback
        if os.path.exists(FILE_PATH):
            with open(FILE_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.debug(f"Templates loaded from JSON: {len(data)} users")
                return data
        return {}
    except Exception as e:
        logger.error(f"Failed to read templates sync: {e}")
        return {}

# دوال مساعدة للاستخدام من الأوامر الأخرى (متزامنة للتوافق مع الاستدعاءات الخارجية)
def get_custom_alive_template(user_id):
    """الحصول على كليشة الفحص المخصصة"""
    try:
        data = read_templates_sync()
        user_templates = data.get(str(user_id), {})
        return user_templates.get('alive')
    except Exception as e:
        logger.error(f"Failed to get custom alive template for user {user_id}: {e}")
        return None

def get_custom_pm_template(user_id):
    """الحصول على كليشة الحماية المخصصة"""
    try:
        data = read_templates_sync()
        user_templates = data.get(str(user_id), {})
        return user_templates.get('pm')
    except Exception as e:
        logger.error(f"Failed to get custom pm template for user {user_id}: {e}")
        return None

def get_custom_id_template(user_id):
    """الحصول على كليشة الأيدي المخصصة"""
    try:
        data = read_templates_sync()
        user_templates = data.get(str(user_id), {})
        return user_templates.get('id')
    except Exception as e:
        logger.error(f"Failed to get custom id template for user {user_id}: {e}")
        return None

def get_custom_fahes_template(user_id):
    """الحصول على كليشة الفحص المخصصة"""
    try:
        data = read_templates_sync()
        user_templates = data.get(str(user_id), {})
        return user_templates.get('fahes')
    except Exception as e:
        logger.error(f"Failed to get custom fahes template for user {user_id}: {e}")
        return None

def get_custom_short_id_template(user_id):
    """الحصول على كليشة .ا المخصصة"""
    try:
        data = read_templates_sync()
        user_templates = data.get(str(user_id), {})
        return user_templates.get('short_id')
    except Exception as e:
        logger.error(f"Failed to get custom short_id template for user {user_id}: {e}")
        return None