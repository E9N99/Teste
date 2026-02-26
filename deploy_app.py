#!/usr/bin/env python3
"""
منصة تنصيب UserBot - Heroku-like Deployment Platform
نظام تنصيب البوتات بسهولة وسرعة
يستخدم MongoDB لتخزين البيانات بشكل دائم
نظام التنصيب المرحلي: المرحلة 1 (الجلسة) → المرحلة 2 (التوكن)
"""

import os
import sys
import asyncio
import subprocess
import signal
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
from cryptography.fernet import Fernet
import secrets
from telethon import TelegramClient
from telethon.sessions import StringSession

import sql_handler as mongodb_handler

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# التحقق من مفتاح التشفير
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")
if not ENCRYPTION_KEY:
    print("❌ خطأ: ENCRYPTION_KEY غير موجود في متغيرات البيئة!")
    print("🔧 أضف ENCRYPTION_KEY في إعدادات المشروع السرية")
    sys.exit(1)
cipher = Fernet(ENCRYPTION_KEY.encode())

# ====== دوال التشفير وفك التشفير ======

def encrypt_data(data):
    """تشفير البيانات الحساسة"""
    return cipher.encrypt(data.encode()).decode()

def decrypt_data(data):
    """فك تشفير البيانات"""
    return cipher.decrypt(data.encode()).decode()

# ====== دالة التحقق من الجلسة (محدثة) ======

async def verify_session(session_string):
    """
    التحقق من صحة بيانات الجلسة وإرجاع معلومات المستخدم
    
    المدخلات:
        session_string: جلسة تيليثون
    
    المخرجات:
        (is_valid, result_dict)
        result_dict يحتوي على: bot_name, user_id, user_username
    """
    api_id = os.getenv('API_ID')
    api_hash = os.getenv('API_HASH')
    
    if not api_id or not api_hash:
        return False, {'error': "متغيرات API_ID و API_HASH غير موجودة في البيئة"}
    
    try:
        client = TelegramClient(
            StringSession(session_string),
            int(api_id),
            api_hash
        )
        await client.connect()
        
        if await client.is_user_authorized():
            me = await client.get_me()
            # استخراج معلومات المستخدم الكاملة
            bot_name = getattr(me, 'first_name', 'UserBot')
            user_id = me.id
            user_username = getattr(me, 'username', '') or ''
            
            await client.disconnect()
            
            return True, {
                'bot_name': bot_name,
                'user_id': user_id,
                'user_username': user_username
            }
        
        await client.disconnect()
        return False, {'error': "غير مصرح - الجلسة غير صالحة"}
        
    except Exception as e:
        return False, {'error': str(e)}

# ====== دالة التحقق من توكن البوت (اختياري) ======

async def verify_bot_token(bot_token):
    """
    التحقق من صحة توكن البوت (اختياري)
    
    المدخلات:
        bot_token: توكن البوت من BotFather
    
    المخرجات:
        (is_valid, bot_info_or_error)
    """
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            url = f"https://api.telegram.org/bot{bot_token}/getMe"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('ok'):
                        bot_info = data.get('result', {})
                        return True, {
                            'bot_id': bot_info.get('id'),
                            'bot_username': bot_info.get('username'),
                            'bot_first_name': bot_info.get('first_name')
                        }
                return False, "توكن البوت غير صالح"
    except ImportError:
        # في حالة عدم وجود aiohttp، نتخطى التحقق
        return True, {'message': 'تم تخطي التحقق - aiohttp غير متوفر'}
    except Exception as e:
        return True, {'message': f'تم تخطي التحقق: {str(e)}'}

# ====== دالة تشغيل البوت (محدثة) ======

def run_bot_instance(bot_id, session_enc, bot_token_enc=None):
    """
    تشغيل نسخة البوت في عملية منفصلة مع دعم التوكن
    
    المدخلات:
        bot_id: معرف البوت في قاعدة البيانات
        session_enc: جلسة تيليثون مشفرة
        bot_token_enc: توكن البوت مشفر (اختياري)
    
    المخرجات:
        (success, pid_or_error)
    """
    try:
        # إنشاء مجلد منفصل للبوت
        bot_dir = f"deployed_bots/bot_{bot_id}"
        os.makedirs(bot_dir, exist_ok=True)
        
        # فك تشفير البيانات
        session_dec = decrypt_data(session_enc)
        bot_token_dec = decrypt_data(bot_token_enc) if bot_token_enc else None
        
        # سكربت البوت الكامل (يشمل userbot + bot token إن وجد)
        bot_script = '''#!/usr/bin/env python3
"""
بوت منصب تلقائياً من منصة التنصيب
يدعم UserBot + Bot Token للوظائف المتقدمة
"""

import asyncio
import os
import logging
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# إعداد التسجيل
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# متغيرات البيئة
API_ID = int(os.getenv("BOT_API_ID"))
API_HASH = os.getenv("BOT_API_HASH")
SESSION = os.getenv("BOT_SESSION")
BOT_TOKEN = os.getenv("BOT_TOKEN")  # اختياري
BOT_ID = os.getenv("BOT_ID", "Unknown")

# إنشاء عميل UserBot
client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)

# عميل البوت (إن وجد التوكن)
bot_client = None

@client.on(events.NewMessage(pattern=r'\\.ping'))
async def ping_handler(event):
    """أمر اختبار الاتصال"""
    start_time = asyncio.get_event_loop().time()
    msg = await event.reply("🏓 جاري القياس...")
    end_time = asyncio.get_event_loop().time()
    latency = round((end_time - start_time) * 1000, 2)
    await msg.edit(f"🏓 Pong!\\n⚡ زمن الاستجابة: {latency}ms\\n✅ البوت يعمل بنجاح!")

@client.on(events.NewMessage(pattern=r'\\.الاوامر'))
async def commands_handler(event):
    """عرض الأوامر المتاحة"""
    commands_text = f"""✅ البوت منصب بنجاح من منصة التنصيب!

📌 معرف البوت: #{BOT_ID}
🤖 حالة توكن البوت: {"✅ متصل" if BOT_TOKEN else "❌ غير متصل"}

📋 الأوامر المتاحة:
• .ping - اختبار البوت وقياس السرعة
• .الاوامر - عرض هذه القائمة
• .معلومات - معلومات البوت
• .حالة - حالة النظام
"""
    await event.reply(commands_text)

@client.on(events.NewMessage(pattern=r'\\.معلومات'))
async def info_handler(event):
    """معلومات البوت"""
    me = await client.get_me()
    info_text = f"""📊 معلومات البوت:

👤 الاسم: {me.first_name}
🆔 المعرف: {me.id}
📧 يوزرنيم: @{me.username if me.username else 'لا يوجد'}
🤖 معرف التنصيب: #{BOT_ID}
🔑 توكن البوت: {"متوفر ✅" if BOT_TOKEN else "غير متوفر ❌"}
"""
    await event.reply(info_text)

@client.on(events.NewMessage(pattern=r'\\.حالة'))
async def status_handler(event):
    """حالة النظام"""
    import platform
    import sys
    
    status_text = f"""⚙️ حالة النظام:

🖥️ نظام التشغيل: {platform.system()}
🐍 إصدار بايثون: {sys.version.split()[0]}
📡 حالة الاتصال: متصل ✅
🤖 حالة البوت: {"مع توكن" if BOT_TOKEN else "UserBot فقط"}
"""
    await event.reply(status_text)

async def init_bot_client():
    """تهيئة عميل البوت إن وجد التوكن"""
    global bot_client
    if BOT_TOKEN:
        try:
            bot_client = TelegramClient(
                StringSession(),
                API_ID,
                API_HASH
            )
            await bot_client.start(bot_token=BOT_TOKEN)
            logger.info("✅ تم تشغيل عميل البوت بنجاح!")
            
            @bot_client.on(events.NewMessage(pattern='/start'))
            async def bot_start_handler(event):
                await event.reply(f"👋 مرحباً! أنا بوت مساعد.\\nمعرف التنصيب: #{BOT_ID}")
            
            @bot_client.on(events.NewMessage(pattern='/ping'))
            async def bot_ping_handler(event):
                await event.reply("🏓 Pong! البوت يعمل!")
                
        except Exception as e:
            logger.error(f"❌ فشل تشغيل عميل البوت: {e}")

async def main():
    """الدالة الرئيسية"""
    try:
        await client.start()
        logger.info(f"✅ UserBot {BOT_ID} يعمل الآن!")
        
        # تشغيل عميل البوت إن وجد
        await init_bot_client()
        
        # الإبقاء على الاتصال
        if bot_client:
            await asyncio.gather(
                client.run_until_disconnected(),
                bot_client.run_until_disconnected()
            )
        else:
            await client.run_until_disconnected()
            
    except Exception as e:
        logger.error(f"❌ خطأ في تشغيل البوت: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
'''
        
        # كتابة سكربت البوت
        script_path = os.path.join(bot_dir, "bot.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(bot_script)
        
        # الحصول على متغيرات API
        api_id = os.getenv('API_ID')
        api_hash = os.getenv('API_HASH')
        
        if not api_id or not api_hash:
            return False, "متغيرات API_ID و API_HASH غير موجودة في البيئة"
        
        # إعداد متغيرات البيئة للعملية
        env = os.environ.copy()
        env.update({
            "BOT_API_ID": api_id,
            "BOT_API_HASH": api_hash,
            "BOT_SESSION": session_dec,
            "BOT_ID": str(bot_id)
        })
        
        # إضافة توكن البوت إن وجد
        if bot_token_dec:
            env["BOT_TOKEN"] = bot_token_dec
        
        # تشغيل العملية
        process = subprocess.Popen(
            [sys.executable, script_path],
            cwd=bot_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env
        )
        
        # تحديث قاعدة البيانات بمعرف العملية
        mongodb_handler.update_deployed_bot(bot_id, {
            'process_id': process.pid,
            'status': 'running',
            'started_at': datetime.utcnow()
        })
        
        return True, process.pid
        
    except Exception as e:
        return False, str(e)

def stop_bot_instance(bot_id):
    """
    إيقاف نسخة البوت
    
    المدخلات:
        bot_id: معرف البوت
    
    المخرجات:
        (success, message)
    """
    try:
        bot = mongodb_handler.get_deployed_bot(bot_id)
        if not bot:
            return False, "البوت غير موجود"
        
        process_id = bot.get('process_id')
        if process_id and process_id > 0:
            try:
                os.kill(process_id, signal.SIGTERM)
            except ProcessLookupError:
                pass  # العملية منتهية بالفعل
            except Exception as e:
                return False, f"فشل إيقاف العملية: {str(e)}"
        
        # تحديث الحالة
        mongodb_handler.update_deployed_bot(bot_id, {
            'status': 'stopped',
            'stopped_at': datetime.utcnow()
        })
        
        return True, "تم إيقاف البوت بنجاح"
        
    except Exception as e:
        return False, str(e)

# ====== الصفحات الأساسية ======

@app.route('/')
def index():
    """الصفحة الرئيسية"""
    return render_template('index.html')

@app.route('/credits')
def credits():
    """صفحة الحقوق"""
    return render_template('credits.html')

# ====== API التنصيب المرحلي الجديد ======

@app.route('/api/deploy/session', methods=['POST'])
def deploy_session():
    """
    المرحلة 1: التحقق من الجلسة وإنشاء تنصيب معلق
    
    المدخلات (JSON):
        session_string: جلسة تيليثون
    
    المخرجات:
        deployment_id: معرف التنصيب المعلق
        bot_name: اسم البوت
        user_info: معلومات المستخدم
    """
    try:
        # التحقق من اتصال قاعدة البيانات
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة! تأكد من إعداد MONGODB_URI'
            }), 500
        
        # استلام البيانات
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'البيانات مطلوبة بصيغة JSON'
            }), 400
        
        session_string = data.get('session_string', '').strip()
        
        if not session_string:
            return jsonify({
                'success': False,
                'message': 'جلسة تيليثون مطلوبة!'
            }), 400
        
        # التحقق من صحة الجلسة
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        is_valid, result = loop.run_until_complete(verify_session(session_string))
        loop.close()
        
        if not is_valid:
            error_msg = result.get('error', 'خطأ غير معروف')
            return jsonify({
                'success': False,
                'message': f'فشل التحقق: {error_msg}'
            }), 400
        
        # استخراج معلومات المستخدم
        bot_name = result.get('bot_name', 'UserBot')
        user_info = {
            'user_id': result.get('user_id'),
            'user_username': result.get('user_username', '')
        }
        
        # تشفير الجلسة
        session_enc = encrypt_data(session_string)
        
        # إنشاء تنصيب معلق
        deployment_id = mongodb_handler.add_pending_deployment(
            session_enc=session_enc,
            bot_name=bot_name,
            user_info=user_info
        )
        
        if not deployment_id:
            return jsonify({
                'success': False,
                'message': 'فشل في إنشاء التنصيب المعلق'
            }), 500
        
        return jsonify({
            'success': True,
            'message': '✅ تم التحقق من الجلسة بنجاح! انتقل للمرحلة الثانية.',
            'deployment_id': deployment_id,
            'bot_name': bot_name,
            'user_info': user_info
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في المرحلة الأولى: {str(e)}'
        }), 500

@app.route('/api/deploy/token', methods=['POST'])
def deploy_token():
    """
    المرحلة 2: استلام التوكن وإكمال التنصيب
    
    المدخلات (JSON):
        deployment_id: معرف التنصيب المعلق
        bot_token: توكن البوت (اختياري)
    
    المخرجات:
        bot_id: معرف البوت المنصب
        status: حالة البوت
    """
    try:
        # التحقق من اتصال قاعدة البيانات
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة!'
            }), 500
        
        # استلام البيانات
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': 'البيانات مطلوبة بصيغة JSON'
            }), 400
        
        deployment_id = data.get('deployment_id', '').strip()
        bot_token = data.get('bot_token', '').strip()
        
        if not deployment_id:
            return jsonify({
                'success': False,
                'message': 'معرف التنصيب مطلوب!'
            }), 400
        
        # جلب التنصيب المعلق
        pending = mongodb_handler.get_pending_deployment(deployment_id)
        if not pending:
            return jsonify({
                'success': False,
                'message': 'التنصيب المعلق غير موجود أو منتهي الصلاحية'
            }), 404
        
        # التحقق من حالة التنصيب
        if pending.get('status') != 'pending_token':
            return jsonify({
                'success': False,
                'message': f"حالة التنصيب غير صالحة: {pending.get('status')}"
            }), 400
        
        # التحقق من انتهاء الصلاحية
        expires_at = pending.get('expires_at')
        if expires_at and datetime.utcnow() > expires_at:
            mongodb_handler.delete_pending_deployment(deployment_id)
            return jsonify({
                'success': False,
                'message': 'انتهت صلاحية التنصيب، أعد المحاولة'
            }), 400
        
        # تشفير التوكن إن وجد
        bot_token_enc = encrypt_data(bot_token) if bot_token else None
        
        # التحقق من صحة التوكن (اختياري)
        if bot_token:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            token_valid, token_result = loop.run_until_complete(verify_bot_token(bot_token))
            loop.close()
            
            if not token_valid:
                return jsonify({
                    'success': False,
                    'message': f'توكن البوت غير صالح: {token_result}'
                }), 400
        
        # تحديث حالة التنصيب
        mongodb_handler.update_pending_deployment(deployment_id, {
            'status': 'processing'
        })
        
        # إكمال التنصيب
        bot_id = mongodb_handler.complete_deployment(deployment_id, bot_token_enc)
        
        if not bot_id:
            return jsonify({
                'success': False,
                'message': 'فشل في إكمال التنصيب'
            }), 500
        
        # جلب بيانات البوت
        bot = mongodb_handler.get_deployed_bot(bot_id)
        session_enc = bot.get('session_string')
        
        # تشغيل البوت
        success, pid_or_error = run_bot_instance(bot_id, session_enc, bot_token_enc)
        
        if success:
            return jsonify({
                'success': True,
                'message': '✅ تم تنصيب البوت وتشغيله بنجاح!',
                'bot_id': bot_id,
                'bot_name': pending.get('bot_name'),
                'status': 'running',
                'process_id': pid_or_error,
                'has_bot_token': bool(bot_token)
            })
        else:
            # تحديث الحالة في حالة الفشل
            mongodb_handler.update_deployed_bot(bot_id, {
                'status': 'error',
                'error_message': str(pid_or_error)
            })
            return jsonify({
                'success': False,
                'message': f'تم حفظ البوت لكن فشل التشغيل: {pid_or_error}',
                'bot_id': bot_id,
                'status': 'error'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في المرحلة الثانية: {str(e)}'
        }), 500

@app.route('/api/deploy/status/<deployment_id>')
def deploy_status(deployment_id):
    """
    التحقق من حالة التنصيب
    
    المدخلات:
        deployment_id: معرف التنصيب
    
    المخرجات:
        status: حالة التنصيب
        details: تفاصيل إضافية
    """
    try:
        # التحقق من اتصال قاعدة البيانات
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة!'
            }), 500
        
        # البحث في التنصيبات المعلقة
        pending = mongodb_handler.get_pending_deployment(deployment_id)
        if pending:
            # التحقق من انتهاء الصلاحية
            expires_at = pending.get('expires_at')
            is_expired = expires_at and datetime.utcnow() > expires_at
            
            return jsonify({
                'success': True,
                'type': 'pending',
                'status': 'expired' if is_expired else pending.get('status'),
                'bot_name': pending.get('bot_name'),
                'created_at': str(pending.get('created_at', '')),
                'expires_at': str(pending.get('expires_at', '')),
                'is_expired': is_expired
            })
        
        # البحث في البوتات المنصبة
        bot = mongodb_handler.get_deployed_bot(deployment_id)
        if bot:
            return jsonify({
                'success': True,
                'type': 'deployed',
                'status': bot.get('status'),
                'bot_id': bot.get('id'),
                'bot_name': bot.get('bot_name'),
                'process_id': bot.get('process_id'),
                'created_at': str(bot.get('created_at', ''))
            })
        
        return jsonify({
            'success': False,
            'message': 'التنصيب غير موجود'
        }), 404
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في جلب الحالة: {str(e)}'
        }), 500

# ====== API إدارة البوتات ======

@app.route('/api/bots/<bot_id>/restart', methods=['PATCH'])
def restart_bot(bot_id):
    """
    إعادة تشغيل بوت محدد
    
    المدخلات:
        bot_id: معرف البوت
    
    المخرجات:
        success: نجاح العملية
        status: الحالة الجديدة
    """
    try:
        # التحقق من اتصال قاعدة البيانات
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة!'
            }), 500
        
        # جلب بيانات البوت
        bot = mongodb_handler.get_deployed_bot(bot_id)
        if not bot:
            return jsonify({
                'success': False,
                'message': 'البوت غير موجود'
            }), 404
        
        # إيقاف البوت الحالي
        stop_success, stop_msg = stop_bot_instance(bot_id)
        
        # إعادة التشغيل
        session_enc = bot.get('session_string')
        bot_token_enc = bot.get('bot_token')
        
        success, pid_or_error = run_bot_instance(bot_id, session_enc, bot_token_enc)
        
        if success:
            return jsonify({
                'success': True,
                'message': '✅ تم إعادة تشغيل البوت بنجاح!',
                'bot_id': bot_id,
                'status': 'running',
                'process_id': pid_or_error
            })
        else:
            return jsonify({
                'success': False,
                'message': f'فشل إعادة التشغيل: {pid_or_error}',
                'bot_id': bot_id,
                'status': 'error'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في إعادة التشغيل: {str(e)}'
        }), 500

@app.route('/api/bots/<bot_id>/stop', methods=['PATCH'])
def stop_bot(bot_id):
    """
    إيقاف بوت محدد
    
    المدخلات:
        bot_id: معرف البوت
    
    المخرجات:
        success: نجاح العملية
        status: الحالة الجديدة
    """
    try:
        # التحقق من اتصال قاعدة البيانات
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة!'
            }), 500
        
        # إيقاف البوت
        success, message = stop_bot_instance(bot_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'bot_id': bot_id,
                'status': 'stopped'
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في الإيقاف: {str(e)}'
        }), 500

# ====== API التنصيب القديم (للتوافق) ======

@app.route('/api/deploy', methods=['POST'])
def deploy_bot():
    """
    API التنصيب القديم (للتوافق مع الإصدارات السابقة)
    يستدعي النظام الجديد داخلياً
    """
    try:
        if not mongodb_handler.is_mongodb_active():
            return jsonify({
                'success': False,
                'message': '❌ قاعدة البيانات غير متصلة! تأكد من إعداد MONGODB_URI'
            }), 500
        
        data = request.get_json()
        session_string = data.get('session_string', '').strip()
        bot_token = data.get('bot_token', '').strip()  # دعم اختياري للتوكن
        
        if not session_string:
            return jsonify({
                'success': False,
                'message': 'جلسة تيليثون مطلوبة!'
            }), 400
        
        # المرحلة 1: التحقق من الجلسة
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        is_valid, result = loop.run_until_complete(verify_session(session_string))
        loop.close()
        
        if not is_valid:
            error_msg = result.get('error', 'خطأ غير معروف')
            return jsonify({
                'success': False,
                'message': f'فشل التحقق: {error_msg}'
            }), 400
        
        # استخراج المعلومات
        bot_name = result.get('bot_name', 'UserBot')
        user_info = {
            'user_id': result.get('user_id'),
            'user_username': result.get('user_username', '')
        }
        
        # تشفير البيانات
        session_enc = encrypt_data(session_string)
        bot_token_enc = encrypt_data(bot_token) if bot_token else None
        
        # إضافة البوت مباشرة (بدون مرحلة معلقة)
        bot_id = mongodb_handler.add_deployed_bot(
            bot_name=bot_name,
            session_string=session_enc,
            bot_token=bot_token_enc,
            process_id=0
        )
        
        if not bot_id:
            return jsonify({
                'success': False,
                'message': 'فشل في حفظ بيانات البوت'
            }), 500
        
        # تشغيل البوت
        success, pid_or_error = run_bot_instance(bot_id, session_enc, bot_token_enc)
        
        if success:
            return jsonify({
                'success': True,
                'message': '✅ تم تنصيب البوت بنجاح!',
                'bot_id': bot_id,
                'bot_name': bot_name,
                'process_id': pid_or_error,
                'user_info': user_info
            })
        else:
            return jsonify({
                'success': False,
                'message': f'فشل تشغيل البوت: {pid_or_error}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'خطأ في التنصيب: {str(e)}'
        }), 500

# ====== API الإحصائيات ======

@app.route('/api/stats')
def get_stats():
    """إحصائيات المنصة"""
    try:
        deployed_stats = mongodb_handler.get_deployed_bots_count()
        pending_stats = mongodb_handler.get_pending_deployments_count()
        
        return jsonify({
            'total_bots': deployed_stats.get('total', 0),
            'running_bots': deployed_stats.get('running', 0),
            'pending_deployments': pending_stats.get('total', 0),
            'mongodb_connected': mongodb_handler.is_mongodb_active()
        })
    except:
        return jsonify({
            'total_bots': 0,
            'running_bots': 0,
            'pending_deployments': 0,
            'mongodb_connected': False
        })

@app.route('/api/bots')
def get_bots():
    """الحصول على قائمة البوتات"""
    try:
        bots = mongodb_handler.get_all_deployed_bots()
        safe_bots = []
        for bot in bots:
            safe_bots.append({
                'id': bot.get('id'),
                'bot_name': bot.get('bot_name'),
                'status': bot.get('status'),
                'has_bot_token': bool(bot.get('bot_token')),
                'process_id': bot.get('process_id'),
                'created_at': str(bot.get('created_at', ''))
            })
        return jsonify({'success': True, 'bots': safe_bots})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/pending')
def get_pending():
    """الحصول على قائمة التنصيبات المعلقة"""
    try:
        deployments = mongodb_handler.get_all_pending_deployments()
        safe_deployments = []
        for dep in deployments:
            safe_deployments.append({
                'id': dep.get('id'),
                'bot_name': dep.get('bot_name'),
                'status': dep.get('status'),
                'user_id': dep.get('user_id'),
                'created_at': str(dep.get('created_at', '')),
                'expires_at': str(dep.get('expires_at', ''))
            })
        return jsonify({'success': True, 'pending': safe_deployments})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ====== التشغيل ======

if __name__ == '__main__':
    # إنشاء مجلد البوتات
    os.makedirs('deployed_bots', exist_ok=True)
    
    # تنظيف التنصيبات المنتهية عند بدء التطبيق
    if mongodb_handler.is_mongodb_active():
        print("✅ MongoDB متصل - البيانات ستُحفظ بشكل دائم")
        expired_count = mongodb_handler.cleanup_expired_deployments()
        if expired_count > 0:
            print(f"🗑️ تم تنظيف {expired_count} تنصيب منتهي الصلاحية")
    else:
        print("⚠️ MongoDB غير متصل - البوتات لن تُحفظ!")
    
    print("🚀 منصة التنصيب تعمل الآن على http://0.0.0.0:5000")
    print("📋 النظام المرحلي الجديد:")
    print("   1️⃣ POST /api/deploy/session - التحقق من الجلسة")
    print("   2️⃣ POST /api/deploy/token - إكمال التنصيب")
    print("   📊 GET /api/deploy/status/<id> - حالة التنصيب")
    print("   🔄 PATCH /api/bots/<id>/restart - إعادة التشغيل")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
