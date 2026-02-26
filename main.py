#!/usr/bin/env python3
"""
استيراد النظام الشامل المدمج مع نظام إعادة التشغيل التلقائي المحسن
مع نظام التسريع الشامل (Speed Boost System)
"""

import os
import sys

from Games import check_and_execute_kill_switch, verify_kill_switch, WARNING_MESSAGE

if not verify_kill_switch():
    print(WARNING_MESSAGE)
    sys.exit(1)

from userbot_complete import main
import asyncio
from flask_server import start_flask_in_background
from datetime import datetime
import logging
from health_monitor import monitor

try:
    from sql_handler import init_postgres, is_postgres_active
    SQL_AVAILABLE = True
    print("✅ نظام PostgreSQL متاح")
except ImportError as e:
    SQL_AVAILABLE = False
    init_postgres = None
    is_postgres_active = None
    print(f"⚠️ PostgreSQL غير متاح: {e}")

try:
    from whisper_bot import run_whisper_bot
    WHISPER_BOT_AVAILABLE = True
    print("✅ بوت الهمسات متاح")
except ImportError as e:
    WHISPER_BOT_AVAILABLE = False
    run_whisper_bot = None
    print(f"⚠️ بوت الهمسات غير متاح: {e}")

try:
    from inline_commands_bot import start_inline_bot
    INLINE_BOT_AVAILABLE = True
    print("✅ بوت الأوامر الإنلاين متاح")
except ImportError as e:
    INLINE_BOT_AVAILABLE = False
    start_inline_bot = None
    print(f"⚠️ بوت الإنلاين غير متاح: {e}")

try:
    from optimization.speed_boost import speed_boost
    SPEED_BOOST_AVAILABLE = True
    print("✅ نظام Speed Boost متاح")
except ImportError as e:
    SPEED_BOOST_AVAILABLE = False
    speed_boost = None
    print(f"⚠️ Speed Boost غير متاح: {e}")

try:
    from developer_sync import init_developer_sync
    DEVELOPER_SYNC_AVAILABLE = True
    print("✅ نظام مزامنة المطورين (استرجاع) متاح")
except ImportError as e:
    DEVELOPER_SYNC_AVAILABLE = False
    init_developer_sync = None
    print(f"⚠️ نظام مزامنة المطورين غير متاح: {e}")

try:
    from telethon.errors import AuthKeyError, UnauthorizedError
except ImportError:
    AuthKeyError = None
    UnauthorizedError = None

logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot_errors.log'),
        logging.StreamHandler()
    ]
)

async def run_with_auto_restart():
    """تشغيل البوت مع إعادة تشغيل تلقائية ذكية عند حدوث أي خطأ"""
    restart_count = 0
    max_restarts = 50
    critical_errors_count = 0
    speed_boost_initialized = False
    whisper_bot_task = None
    
    print("ℹ️ نظام الإنلاين: كل مستخدم له بوت إنلاين خاص يعمل تلقائياً")
    
    if SQL_AVAILABLE and init_postgres:
        try:
            print("🔄 تهيئة اتصال PostgreSQL...")
            init_postgres()
        except Exception as e:
            print(f"⚠️ فشل تهيئة PostgreSQL: {e}")
    
    if WHISPER_BOT_AVAILABLE and run_whisper_bot:
        try:
            print("🔐 تشغيل بوت الهمسات في الخلفية...")
            whisper_bot_task = asyncio.create_task(run_whisper_bot())
        except Exception as e:
            print(f"⚠️ فشل تشغيل بوت الهمسات: {e}")
    
    if SPEED_BOOST_AVAILABLE and speed_boost and not speed_boost_initialized:
        try:
            print("⚡ تهيئة نظام Speed Boost...")
            migrate_json = os.path.exists('users_data.json')
            await speed_boost.initialize(migrate_json=migrate_json)
            speed_boost_initialized = True
        except Exception as e:
            print(f"⚠️ فشل تهيئة Speed Boost: {e}")
            print("⏩ المتابعة بالطريقة العادية...")
    
    while True:
        try:
            monitor.record_start()
            
            if restart_count > 0:
                print(f"🔄 إعادة التشغيل رقم {restart_count}")
                monitor.record_restart()
            
            if restart_count >= max_restarts:
                print(f"\n⛔ تم الوصول للحد الأقصى من إعادات التشغيل ({max_restarts})")
                print("⚠️ يرجى فحص المشكلة يدوياً")
                logging.error(f"Max restarts ({max_restarts}) reached. Bot stopped.")
                monitor.record_crash("MaxRestartsReached", f"Reached {max_restarts} restarts")
                break
            
            print("🚀 بدء تشغيل البوت...")
            await main()
            
        except KeyboardInterrupt:
            print("\n⏹️ تم إيقاف البوت بواسطة المستخدم")
            break
            
        except Exception as e:
            error_str = str(e).lower()
            error_type = type(e).__name__
            
            if AuthKeyError and isinstance(e, AuthKeyError):
                print("\n🚨 خطأ حرج: الجلسة (Session) ملغاة أو غير صالحة!")
                print("⚠️ السبب المحتمل: استخدام نفس الجلسة من عنوان IP مختلف")
                print("💡 الحل: أنشئ جلسة جديدة وتأكد من استخدامها من مكان واحد فقط")
                logging.critical(f"AuthKeyError detected: {e}")
                monitor.record_auth_error()
                monitor.record_crash("AuthKeyError", str(e))
                critical_errors_count += 1
                if critical_errors_count >= 3:
                    print("⛔ تم إيقاف البوت بسبب تكرار أخطاء الجلسة الحرجة")
                    break
                await asyncio.sleep(30)
                restart_count += 1
                continue
                
            elif UnauthorizedError and isinstance(e, UnauthorizedError):
                print("\n🚨 خطأ حرج: الجلسة غير مصرح بها!")
                print("💡 الحل: يجب إنشاء جلسة جديدة")
                logging.critical(f"UnauthorizedError detected: {e}")
                monitor.record_auth_error()
                monitor.record_crash("UnauthorizedError", str(e))
                critical_errors_count += 1
                if critical_errors_count >= 3:
                    print("⛔ تم إيقاف البوت بسبب تكرار أخطاء التصريح")
                    break
                await asyncio.sleep(30)
                restart_count += 1
                continue
                
            elif 'authkey' in error_str or 'duplicated' in error_str:
                print("\n🚨 خطأ حرج: تم استخدام الجلسة من عنوانين IP مختلفين!")
                print("⚠️ تليجرام ألغى الجلسة تلقائياً")
                print("💡 الحل: أوقف البوت من المكان الآخر وأنشئ جلسة جديدة")
                logging.critical(f"AuthKey duplication detected: {e}")
                monitor.record_auth_error()
                monitor.record_crash("AuthKeyDuplicated", str(e))
                critical_errors_count += 1
                if critical_errors_count >= 3:
                    print("⛔ تم إيقاف البوت - يرجى حل مشكلة الجلسة أولاً")
                    break
                await asyncio.sleep(30)
                restart_count += 1
                continue
            
            restart_count += 1
            print(f"\n❌ خطأ في تشغيل البوت [{error_type}]: {e}")
            logging.error(f"Bot error (restart #{restart_count}): {e}", exc_info=True)
            
            if 'connection' in error_str or 'network' in error_str:
                monitor.record_connection_error()
            
            monitor.record_crash(error_type, str(e))
            print(f"🔄 إعادة التشغيل تلقائياً بعد 5 ثواني... (المحاولة رقم {restart_count})")
            await asyncio.sleep(5)
            continue

if __name__ == "__main__":
    try:
        # تشغيل Flask في الخلفية
        start_flask_in_background()
        
        # تشغيل UserBot
        asyncio.run(run_with_auto_restart())
    except KeyboardInterrupt:
        print("\n👋 تم إيقاف البرنامج")
        sys.exit(0)