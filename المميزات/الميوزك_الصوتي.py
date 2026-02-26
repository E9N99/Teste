#!/usr/bin/env python3
"""
ميزة الميوزك الصوتي - تشغيل الأغاني في المحادثات الصوتية
نظام متقدم لتشغيل الموسيقى في المحادثات الصوتية لتليجرام
"""

import asyncio
import os
import tempfile
from typing import Optional, Dict, Any
import json
import time
from telethon import events
from telethon.tl import types

# تأجيل استيراد yt-dlp لتجنب فشل تحميل الوحدة

# المتغيرات العامة لإدارة الميوزك
voice_music_active = {}  # {chat_id: {'playing': bool, 'current_song': str, 'pytgcalls_app': obj}}
music_queue = {}  # {chat_id: [{'title': str, 'file_path': str, 'duration': int}]}
download_cache = {}  # {song_query: {'file_path': str, 'title': str, 'cached_at': int}}

# نظام Singleton للـ PyTgCalls
global_voice_clients = {}  # {client_id: PyTgCalls_instance}

# إعدادات النظام
CACHE_DURATION = 60  # مدة بقاء الأغاني في الكاش (بالثواني) - محسّن للأداء
MAX_SONG_DURATION = 900  # حد أقصى لمدة الأغنية (15 دقيقة)
MAX_FILE_SIZE = 50 * 1024 * 1024  # حد أقصى لحجم الملف (50MB)

# استيراد مكتبة py-tgcalls الحديثة
VOICE_LIBRARY = None
VOICE_LIBRARY_NAME = ""

try:
    # محاولة استيراد pytgcalls أولاً (الاسم الحديث والمثبت)
    import pytgcalls
    from pytgcalls import PyTgCalls, StreamType
    from pytgcalls.types import (
        Update,
        StreamAudioEnded,
        StreamVideoEnded,
        JoinedGroupCall,
        LeftGroupCall,
        UpdatedGroupCallMember,
        AudioPiped
    )
    VOICE_LIBRARY = pytgcalls
    VOICE_LIBRARY_NAME = "py-tgcalls"
except ImportError:
    try:
        # محاولة الاستيراد بالاسم القديم كخيار بديل
        import py_tgcalls
        from py_tgcalls import PyTgCalls, StreamType
        from py_tgcalls.types import (
            Update,
            StreamAudioEnded,
            StreamVideoEnded,
            JoinedGroupCall,
            LeftGroupCall,
            UpdatedGroupCallMember,
            AudioPiped
        )
        VOICE_LIBRARY = py_tgcalls
        VOICE_LIBRARY_NAME = "py-tgcalls"
    except ImportError:
        VOICE_LIBRARY = None
        VOICE_LIBRARY_NAME = ""

def is_voice_system_ready():
    """فحص شامل لجاهزية نظام الموسيقى الصوتية"""
    if VOICE_LIBRARY is None:
        return False, "مكتبة py-tgcalls غير مثبتة"
    
    try:
        # اختبار استيراد yt-dlp
        import yt_dlp
    except ImportError:
        return False, "مكتبة yt-dlp غير متاحة"
    
    try:
        # فحص إمكانية إنشاء كائن PyTgCalls
        return True, f"النظام جاهز - {VOICE_LIBRARY_NAME}"
    except Exception as e:
        return False, f"خطأ في تهيئة {VOICE_LIBRARY_NAME}: {str(e)[:100]}"

def safe_file_size_check(file_path, max_size_mb=50):
    """فحص آمن لحجم الملف"""
    try:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            return size <= (max_size_mb * 1024 * 1024)
        return False
    except:
        return False

async def download_audio_safe(query: str, max_duration: int = MAX_SONG_DURATION) -> Optional[Dict[str, Any]]:
    """تحميل آمن للصوت من يوتيوب مع تحويل لتنسيق مناسب"""
    try:
        # استيراد yt-dlp داخلياً لتجنب فشل تحميل الوحدة
        try:
            import yt_dlp
        except ImportError:
            return {'error': 'مكتبة yt-dlp غير مثبتة. قم بتثبيتها: pip install yt-dlp'}
        # فحص الكاش أولاً
        if query in download_cache:
            cached_item = download_cache[query]
            if time.time() - cached_item['cached_at'] < CACHE_DURATION:
                if os.path.exists(cached_item['file_path']):
                    return cached_item
                else:
                    # حذف من الكاش إذا كان الملف غير موجود
                    del download_cache[query]

        print(f"🎵 بدء تحميل الأغنية: {query}")
        
        # فحص وجود ملف الكوكيز
        cookies_path = 'youtube_cookies.txt' if os.path.exists('youtube_cookies.txt') else None
        
        # إعدادات التحميل الآمن
        with tempfile.TemporaryDirectory() as temp_dir:
            output_template = os.path.join(temp_dir, '%(title)s.%(ext)s')
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'max_filesize': MAX_FILE_SIZE,
                'socket_timeout': 60,
                'retries': 5,
                'fragment_retries': 10,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'prefer_ffmpeg': True,
                'geo_bypass': True,
                'source_address': '0.0.0.0',
                'cookiefile': cookies_path,
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
                'extractor_args': {
                    'youtube': {
                        'player_client': ['web', 'mweb', 'android', 'ios'],
                        'skip': ['hls', 'dash']
                    }
                },
                'nocheckcertificate': True,
            }

            # تحميل الأغنية
            async def download_with_timeout():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    # البحث عن الفيديو
                    search_results = ydl.extract_info(f"ytsearch1:{query}", download=False)
                    
                    if not search_results or 'entries' not in search_results or not search_results['entries']:
                        return None
                    
                    video = search_results['entries'][0]
                    title = video.get('title', 'Unknown Title')
                    duration = video.get('duration', 0)
                    webpage_url = video.get('webpage_url')
                    
                    if not webpage_url:
                        return None
                    
                    # فحص مدة الأغنية
                    if duration > max_duration:
                        return {'error': f'الأغنية طويلة جداً ({duration//60} دقيقة). الحد الأقصى {max_duration//60} دقيقة'}
                    
                    # تحميل الأغنية
                    ydl.download([webpage_url])
                    
                    # البحث عن الملف المحمل
                    downloaded_files = []
                    for file in os.listdir(temp_dir):
                        if file.endswith('.mp3'):
                            downloaded_files.append(os.path.join(temp_dir, file))
                    
                    if not downloaded_files:
                        return None
                    
                    downloaded_file = downloaded_files[0]
                    
                    # فحص حجم الملف
                    if not safe_file_size_check(downloaded_file):
                        return {'error': 'حجم الملف كبير جداً'}
                    
                    # نقل الملف إلى مجلد دائم
                    permanent_dir = "music_cache"
                    os.makedirs(permanent_dir, exist_ok=True)
                    
                    # إنشاء اسم ملف آمن
                    safe_filename = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                    safe_filename = safe_filename[:50] + ".mp3"  # تقليل الطول
                    permanent_file = os.path.join(permanent_dir, safe_filename)
                    
                    # نسخ الملف
                    import shutil
                    shutil.copy2(downloaded_file, permanent_file)
                    
                    result = {
                        'title': title,
                        'file_path': permanent_file,
                        'duration': duration,
                        'cached_at': time.time()
                    }
                    
                    # حفظ في الكاش
                    download_cache[query] = result
                    
                    return result

            # تطبيق timeout
            try:
                result = await asyncio.wait_for(download_with_timeout(), timeout=180.0)
                return result
            except asyncio.TimeoutError:
                return {'error': 'انتهت مهلة التحميل'}

    except Exception as e:
        print(f"❌ خطأ في تحميل الأغنية: {e}")
        return {'error': f'خطأ في التحميل: {str(e)}'}

async def start_voice_chat_in_group(client, chat_id: int):
    """بدء محادثة صوتية في المجموعة تلقائياً"""
    try:
        from telethon.tl.functions.phone import CreateGroupCallRequest
        from telethon.tl.functions.messages import GetFullChatRequest
        from telethon.tl.functions.channels import GetFullChannelRequest
        from telethon.errors import ChatAdminRequiredError, UserNotParticipantError
        import random
        
        # الحصول على entity أولاً خارج كتل try الفرعية
        try:
            entity = await client.get_entity(chat_id)
        except Exception as entity_error:
            print(f"❌ فشل في الحصول على معلومات المجموعة: {entity_error}")
            return False, f"فشل في الوصول للمجموعة: {str(entity_error)[:100]}"
        
        # التحقق من وجود محادثة صوتية نشطة أولاً
        try:
            # فحص نوع الدردشة واستدعاء الدالة المناسبة
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                # قناة أو مجموعة كبيرة
                full_chat = await client(GetFullChannelRequest(channel=entity))
                full = full_chat.full_chat
            else:
                # مجموعة عادية
                full_chat = await client(GetFullChatRequest(chat_id=entity.id))
                full = full_chat.full_chat
            
            # التحقق من وجود محادثة صوتية
            if hasattr(full, 'call') and full.call:
                print(f"✅ محادثة صوتية موجودة بالفعل في المجموعة: {chat_id}")
                return True, "محادثة صوتية موجودة بالفعل"
                
        except Exception as check_error:
            print(f"⚠️ خطأ في فحص المحادثة الصوتية: {check_error}")
        
        # محاولة إنشاء محادثة صوتية جديدة
        try:
            random_id = random.getrandbits(64)
            result = await client(CreateGroupCallRequest(
                peer=entity, 
                random_id=random_id
            ))
            print(f"✅ تم إنشاء محادثة صوتية جديدة في المجموعة: {chat_id}")
            await asyncio.sleep(3)  # انتظار أطول للتأكد من إنشاء المحادثة
            return True, "تم إنشاء محادثة صوتية جديدة"
            
        except ChatAdminRequiredError:
            return False, "تحتاج صلاحيات إدارة لإنشاء محادثة صوتية"
        except UserNotParticipantError:
            return False, "يجب أن تكون عضواً في المجموعة لإنشاء محادثة صوتية"
        except Exception as e:
            error_msg = str(e)
            if "GROUPCALL_ALREADY_STARTED" in error_msg:
                return True, "محادثة صوتية موجودة بالفعل"
            print(f"⚠️ لا يمكن إنشاء محادثة صوتية: {error_msg}")
            return False, f"فشل في إنشاء المحادثة الصوتية: {error_msg[:100]}"
            
    except Exception as e:
        return False, f"خطأ في بدء المحادثة الصوتية: {str(e)[:100]}"

def get_or_create_voice_client(client):
    """الحصول على عميل صوتي موجود أو إنشاء واحد جديد (Singleton pattern)"""
    global global_voice_clients
    
    client_id = id(client)  # استخدام معرف فريد للعميل
    
    if client_id not in global_voice_clients:
        if VOICE_LIBRARY_NAME == "py-tgcalls":
            from pytgcalls import PyTgCalls
            voice_client = PyTgCalls(client)
            global_voice_clients[client_id] = voice_client
            print(f"✅ تم إنشاء عميل صوتي جديد: {client_id}")
        else:
            return None
    
    return global_voice_clients[client_id]

async def init_voice_client(client, chat_id: int):
    """إنشاء وتهيئة عميل الصوت للمحادثة مع فتح الكول التلقائي"""
    try:
        if VOICE_LIBRARY is None:
            return None, "❌ لا توجد مكتبة صوتية متاحة"

        # فتح المحادثة الصوتية تلقائياً قبل الانضمام
        voice_started, voice_msg = await start_voice_chat_in_group(client, chat_id)
        if not voice_started and "موجودة بالفعل" not in voice_msg:
            print(f"⚠️ تحذير: {voice_msg}")
            # نواصل المحاولة حتى لو فشل فتح الكول - قد تكون موجودة بالفعل

        if VOICE_LIBRARY_NAME == "py-tgcalls":
            # استخدام نظام Singleton للحصول على العميل الصوتي
            voice_client = get_or_create_voice_client(client)
            if voice_client is None:
                return None, "❌ فشل في إنشاء العميل الصوتي"
            
            # تشغيل العميل مع معالجة آمنة للحالة
            try:
                # محاولة تشغيل العميل (تجاهل الخطأ إذا كان يعمل بالفعل)
                await voice_client.start()
                print(f"✅ تم تشغيل العميل الصوتي للمجموعة: {chat_id}")
            except Exception as start_error:
                start_error_msg = str(start_error)
                if "already" in start_error_msg.lower() or "running" in start_error_msg.lower():
                    print(f"✅ العميل الصوتي يعمل بالفعل للمجموعة: {chat_id}")
                else:
                    print(f"⚠️ خطأ في تشغيل العميل الصوتي: {start_error}")
                    # محاولة إعادة إنشاء العميل
                    if id(client) in global_voice_clients:
                        del global_voice_clients[id(client)]
                    voice_client = get_or_create_voice_client(client)
                    if voice_client:
                        await voice_client.start()
            
            return voice_client, None
        else:
            return None, f"❌ مكتبة {VOICE_LIBRARY_NAME} غير مدعومة حالياً"

    except Exception as e:
        return None, f"❌ خطأ في تهيئة العميل الصوتي: {str(e)}"

async def play_audio_in_voice_chat(client, chat_id: int, audio_file: str, title: str):
    """تشغيل الصوت في المحادثة الصوتية مع فتح الكول التلقائي"""
    try:
        from pytgcalls.types import AudioPiped
        from pytgcalls import StreamType
        
        print(f"🎵 بدء تشغيل الصوت في المجموعة: {chat_id}")
        
        # إنشاء عميل الصوت (يتضمن فتح الكول التلقائي)
        voice_client, error = await init_voice_client(client, chat_id)
        if error:
            return False, error

        if VOICE_LIBRARY_NAME == "py-tgcalls":
            # انتظار قصير للتأكد من جاهزية المحادثة الصوتية
            await asyncio.sleep(2)
            
            # محاولة التشغيل مع معالجة محسنة للأخطاء
            max_retries = 2
            for attempt in range(max_retries + 1):
                try:
                    await voice_client.join_group_call(
                        chat_id,
                        AudioPiped(audio_file),  # استخدام AudioPiped للملف الصوتي
                        stream_type=StreamType.local_stream
                    )
                    print(f"✅ تم الانضمام وبدء التشغيل في المجموعة: {chat_id} (المحاولة {attempt + 1})")
                    break  # نجح التشغيل، اخرج من الحلقة
                    
                except Exception as join_error:
                    error_msg = str(join_error)
                    print(f"❌ فشل في الانضمام للمحادثة الصوتية (المحاولة {attempt + 1}): {join_error}")
                    
                    # معالجة خاصة لحالة عدم وجود محادثة صوتية
                    if "GROUPCALL_NOT_FOUND" in error_msg or "GROUP_CALL_NOT_FOUND" in error_msg:
                        print("🔄 محاولة إنشاء محادثة صوتية جديدة...")
                        voice_started, voice_msg = await start_voice_chat_in_group(client, chat_id)
                        if voice_started:
                            await asyncio.sleep(3)  # انتظار إضافي لإنشاء المحادثة
                            continue  # كرر المحاولة
                        else:
                            return False, f"فشل في إنشاء محادثة صوتية: {voice_msg}"
                    
                    # إذا كانت هذه المحاولة الأخيرة
                    if attempt == max_retries:
                        return False, f"فشل في الانضمام للمحادثة الصوتية بعد {max_retries + 1} محمحاولات: {error_msg[:100]}"
                    
                    # انتظار قبل المحاولة التالية
                    await asyncio.sleep(3)
            else:
                # إذا خرجنا من الحلقة بدون break (فشل جميع المحاولات)
                return False, "فشل في جميع محاولات الانضمام للمحادثة الصوتية"

        # حفظ معلومات التشغيل
        voice_music_active[chat_id] = {
            'playing': True,
            'current_song': title,
            'pytgcalls_app': voice_client,
            'file_path': audio_file,
            'start_time': time.time()
        }

        print(f"🎵 تم حفظ معلومات التشغيل للمجموعة: {chat_id}")
        
        # حذف الملف فوراً بعد بدء التشغيل لتوفير المساحة (محسّن للأداء)
        # الملف محمّل بالفعل في الذاكرة ولا حاجة للاحتفاظ به على الديسك
        try:
            if os.path.exists(audio_file):
                # إزالة من الكاش أولاً
                for query, data in list(download_cache.items()):
                    if data.get('file_path') == audio_file:
                        del download_cache[query]
                        print(f"🗑️ تم حذف من الكاش: {query}")
                        break
                # حذف الملف من الديسك
                os.remove(audio_file)
                print(f"🗑️ تم حذف الملف فوراً بعد التشغيل: {audio_file}")
        except Exception as e:
            print(f"⚠️ خطأ في حذف الملف: {e}")
        
        return True, None

    except Exception as e:
        print(f"❌ خطأ عام في تشغيل الصوت: {e}")
        return False, f"❌ خطأ في تشغيل الصوت: {str(e)[:150]}"

async def end_voice_chat_in_group(client, chat_id: int):
    """إنهاء المحادثة الصوتية في المجموعة تلقائياً"""
    try:
        from telethon.tl.functions.phone import DiscardGroupCallRequest
        from telethon.tl.functions.messages import GetFullChatRequest
        from telethon.tl.functions.channels import GetFullChannelRequest
        from telethon.errors import ChatAdminRequiredError
        
        # الحصول على معلومات المحادثة الصوتية
        try:
            entity = await client.get_entity(chat_id)
            
            # فحص نوع الدردشة واستدعاء الدالة المناسبة
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                # قناة أو مجموعة كبيرة
                full_chat = await client(GetFullChannelRequest(channel=entity))
                full = full_chat.full_chat
            else:
                # مجموعة عادية
                full_chat = await client(GetFullChatRequest(chat_id=entity.id))
                full = full_chat.full_chat
            
            # التحقق من وجود محادثة صوتية
            if not hasattr(full, 'call') or not full.call:
                return False, "لا توجد محادثة صوتية نشطة لإنهائها"
            
            # إنهاء المحادثة الصوتية
            await client(DiscardGroupCallRequest(call=full.call))
            print(f"✅ تم إنهاء المحادثة الصوتية في المجموعة: {chat_id}")
            return True, "تم إنهاء المحادثة الصوتية"
            
        except ChatAdminRequiredError:
            return False, "تحتاج صلاحيات إدارة لإنهاء المحادثة الصوتية"
        except Exception as e:
            error_msg = str(e)
            if "GROUPCALL_NOT_FOUND" in error_msg:
                return False, "لا توجد محادثة صوتية نشطة"
            print(f"⚠️ لا يمكن إنهاء المحادثة الصوتية: {error_msg}")
            return False, f"فشل في إنهاء المحادثة الصوتية: {error_msg[:100]}"
            
    except Exception as e:
        return False, f"خطأ في إنهاء المحادثة الصوتية: {str(e)[:100]}"

async def stop_audio_in_voice_chat(client, chat_id: int, end_call: bool = False):
    """إيقاف الصوت في المحادثة الصوتية مع خيار إنهاء الكول"""
    try:
        if chat_id not in voice_music_active:
            return False, "❌ لا يوجد صوت قيد التشغيل"

        current_song = voice_music_active[chat_id].get('current_song', 'أغنية غير معروفة')
        voice_client = voice_music_active[chat_id]['pytgcalls_app']
        
        if VOICE_LIBRARY_NAME == "py-tgcalls":
            try:
                await voice_client.leave_group_call(chat_id)
                print(f"✅ تم الخروج من المحادثة الصوتية للمجموعة: {chat_id}")
            except Exception as e:
                print(f"⚠️ خطأ في الخروج من المحادثة الصوتية: {e}")

        # إنهاء المحادثة الصوتية تماماً إذا طُلب ذلك
        if end_call:
            end_success, end_msg = await end_voice_chat_in_group(client, chat_id)
            if end_success:
                print(f"✅ تم إنهاء المحادثة الصوتية تماماً للمجموعة: {chat_id}")

        # تنظيف البيانات
        if chat_id in voice_music_active:
            del voice_music_active[chat_id]
        
        print(f"🎵 تم إيقاف تشغيل: {current_song[:50]} في المجموعة: {chat_id}")
        return True, current_song

    except Exception as e:
        print(f"❌ خطأ في إيقاف الصوت: {e}")
        return False, str(e)

def init_feature(client, user_id=None, owner_name=None):
    """تهيئة ميزة الميوزك الصوتي وإضافة المعالجات"""
    
    # متغيرات لتتبع وضع الكتم العام في المكالمات الصوتية
    active_mute_all_chats = set()
    call_id_to_chat_id = {}

    @client.on(events.NewMessage(pattern=r'^\.تشغيل(?:\s+(.+))?$'))
    async def play_music_handler(event):
        query = event.pattern_match.group(1)
        if not query:
            if event.is_reply:
                reply = await event.get_reply_message()
                if reply.text:
                    query = reply.text
                else:
                    return await event.edit("❌ يرجى كتابة اسم الأغنية أو الرد على نص.")
            else:
                return await event.edit("❌ يرجى كتابة اسم الأغنية بعد الأمر (مثال: .تشغيل أغنية).")

        await event.edit(f"🔍 جاري البحث عن: `{query}`...")
        
        # تحميل الصوت
        music_data = await download_audio_safe(query)
        if not music_data or 'error' in music_data:
            return await event.edit(f"❌ فشل في تحميل الأغنية: {music_data.get('error', 'خطأ غير معروف')}")
        
        # تشغيل الصوت
        success, error = await play_audio_in_voice_chat(
            client, 
            event.chat_id, 
            music_data['file_path'], 
            music_data['title']
        )
        
        if success:
            await event.edit(f"🎵 تم بدء تشغيل: `{music_data['title']}`\n⏱️ المدة: {music_data['duration']//60}:{music_data['duration']%60:02d}")
        else:
            await event.edit(f"❌ فشل في التشغيل: {error}")

    @client.on(events.NewMessage(pattern=r'^\.ايقاف_الميوزك$'))
    async def stop_music_handler(event):
        await event.edit("🔄 جاري إيقاف التشغيل...")
        success, result = await stop_audio_in_voice_chat(client, event.chat_id)
        if success:
            await event.edit(f"✅ تم إيقاف تشغيل: `{result}`")
        else:
            await event.edit(f"❌ {result}")

    @client.on(events.NewMessage(pattern=r'^\.انهاء_الميوزك$'))
    async def end_call_handler(event):
        await event.edit("🔄 جاري إيقاف التشغيل وإنهاء المحادثة الصوتية...")
        success, result = await stop_audio_in_voice_chat(client, event.chat_id, end_call=True)
        if success:
            await event.edit(f"✅ تم إيقاف الميوزك وإنهاء المحادثة الصوتية.")
        else:
            # محاولة إنهاء المحادثة حتى لو لم يكن هناك ميوزك شغال
            end_success, end_msg = await end_voice_chat_in_group(client, event.chat_id)
            if end_success:
                await event.edit(f"✅ تم إنهاء المحادثة الصوتية.")
            else:
                await event.edit(f"❌ {end_msg}")

    @client.on(events.NewMessage(pattern=r'^\.ميوت_الكل$|^\.ميوت الكل$|^\.كتم_الكل$|^\.كتم الكل$'))
    async def mute_all_handler(event):
        """كتم جميع المشاركين في المحادثة الصوتية ومنعهم من التحدث"""
        try:
            from telethon.tl.functions.phone import EditGroupCallParticipantRequest
            from telethon.tl.functions.messages import GetFullChatRequest
            from telethon.tl.functions.channels import GetFullChannelRequest
            
            if not event.out:
                return
                
            await event.edit("🔇 جاري كتم جميع المشاركين في المحادثة الصوتية...")
            
            entity = await client.get_entity(event.chat_id)
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                full = await client(GetFullChannelRequest(channel=entity))
            else:
                full = await client(GetFullChatRequest(chat_id=entity.id))
            
            if not hasattr(full.full_chat, 'call') or not full.full_chat.call:
                return await event.edit("❌ لا توجد محادثة صوتية نشطة.")

            # كتم جميع المشاركين الجدد
            from telethon.tl.functions.phone import ToggleGroupCallSettingsRequest, EditGroupCallParticipantRequest
            
            try:
                await client(ToggleGroupCallSettingsRequest(
                    call=full.full_chat.call,
                    join_muted=True  # كتم أي شخص ينضم جديداً
                ))
            except Exception as e:
                if "SETTINGS_NOT_MODIFIED" not in str(e):
                    raise e
            
            active_mute_all_chats.add(event.chat_id)
            call_id_to_chat_id[full.full_chat.call.id] = event.chat_id
            
            await event.edit("🔇 جاري كتم المشاركين الحاليين...")
            
            # محاولة كتم المشاركين المتواجدين حالياً
            try:
                from telethon.tl.functions.phone import GetGroupCallParticipantsRequest
                participants_info = await client(GetGroupCallParticipantsRequest(
                    call=full.full_chat.call,
                    limit=200
                ))
                
                muted_count = 0
                for p in participants_info.participants:
                    # التحقق مما إذا كان المشارك هو البوت نفسه أو ليس مكتوماً
                    if not p.muted:
                        try:
                            await client(EditGroupCallParticipantRequest(
                                call=full.full_chat.call,
                                participant=p.peer,
                                muted=True
                            ))
                            muted_count += 1
                        except Exception as p_err:
                            print(f"⚠️ فشل كتم مشارك: {p_err}")
                
                print(f"✅ تم كتم {muted_count} مشارك في المكالمة.")
            except Exception as e:
                print(f"⚠️ خطأ في جلب المشاركين: {e}")

            await event.edit("✅ تم تفعيل كتم الكل بنجاح. سيتم كتم أي شخص يحاول فتح المايك تلقائياً.")
            
        except Exception as e:
            await event.edit(f"❌ فشل في كتم الكل: {str(e)[:100]}")

    @client.on(events.NewMessage(pattern=r'^\.الغاء_ميوت_الكل$|^\.الغاء ميوت الكل$|^\.الغاء_كتم_الكل$|^\.الغاء كتم الكل$'))
    async def unmute_all_handler(event):
        """إلغاء كتم جميع المشاركين في المحادثة الصوتية"""
        try:
            from telethon.tl.functions.phone import ToggleGroupCallSettingsRequest
            from telethon.tl.functions.messages import GetFullChatRequest
            from telethon.tl.functions.channels import GetFullChannelRequest
            
            if not event.out:
                return
                
            await event.edit("🔊 جاري إلغاء كتم جميع المشاركين...")
            
            active_mute_all_chats.discard(event.chat_id)
            
            entity = await client.get_entity(event.chat_id)
            if hasattr(entity, 'megagroup') or hasattr(entity, 'broadcast'):
                full = await client(GetFullChannelRequest(channel=entity))
            else:
                full = await client(GetFullChatRequest(chat_id=entity.id))
            
            if not hasattr(full.full_chat, 'call') or not full.full_chat.call:
                return await event.edit("❌ لا توجد محادثة صوتية نشطة.")

            try:
                await client(ToggleGroupCallSettingsRequest(
                    call=full.full_chat.call,
                    join_muted=False
                ))
            except Exception as e:
                if "SETTINGS_NOT_MODIFIED" not in str(e):
                    raise e
            
            await event.edit("✅ تم إلغاء كتم المشاركين بنجاح. (يمكن للجميع التحدث الآن)")
            
        except Exception as e:
            await event.edit(f"❌ فشل في إلغاء الكتم: {str(e)[:100]}")

    # معالج لإعادة كتم أي شخص يفتح المايك أثناء وضع "كتم الكل"
    @client.on(events.Raw(types.UpdateGroupCallParticipants))
    async def on_group_call_update(update):
        if not isinstance(update, types.UpdateGroupCallParticipants):
            return
            
        chat_id = call_id_to_chat_id.get(update.call.id)
        if chat_id and chat_id in active_mute_all_chats:
            from telethon.tl.functions.phone import EditGroupCallParticipantRequest
            for participant in update.participants:
                # إذا قام شخص بفتح المايك ولم يغادر المكالمة
                # نتحقق من الخاصية 'muted' بشكل دقيق
                if hasattr(participant, 'muted') and participant.muted == False and not getattr(participant, 'left', False):
                    try:
                        # جلب معلومات المكالمة للتأكد من الصلاحيات والكيان
                        await client(EditGroupCallParticipantRequest(
                            call=update.call,
                            participant=participant.peer,
                            muted=True
                        ))
                        print(f"🛡️ [MuteAll] تم إعادة كتم مستخدم حاول التحدث في الدردشة: {chat_id}")
                    except Exception as e:
                        print(f"⚠️ [MuteAll] فشل إعادة كتم مستخدم: {e}")

    @client.on(events.NewMessage(pattern=r'^\.اوامر_الميوزك$'))
    async def music_help_handler(event):
        if not event.out:
            return
        help_text = (
            "**🎵 أوامر الميوزك الصوتي المطور:**\n\n"
            "• `.تشغيل` + اسم الأغنية: لتشغيل أغنية من يوتيوب.\n"
            "• `.ايقاف_الميوزك`: لإيقاف الأغنية الحالية.\n"
            "• `.انهاء_الميوزك`: للخروج من المكالمة الصوتية.\n"
            "• `.ميوت_الكل`: لكتم جميع المتواجدين في المكالمة.\n"
            "• `.الغاء_ميوت_الكل`: للسماح للجميع بالتحدث.\n"
            "• `.اوامر_الميوزك`: لعرض هذه القائمة."
        )
        await event.edit(help_text)

    print(f"✅ تم تهيئة ميزة الميوزك الصوتي لـ {id(client)}")

def get_voice_music_commands():
    """إرجاع قائمة بالأوامر المتوفرة في هذه الميزة"""
    return [
        ".تشغيل",
        ".ايقاف_الميوزك",
        ".انهاء_الميوزك",
        ".ميوت_الكل"
    ]
