#!/usr/bin/env python3
"""
ميزة وش يقول في قائمة (.م18)
"""

import asyncio
import os
import tempfile
import io
import re
from typing import Optional, List
from pathlib import Path
from telethon import events
from telethon.errors import FloodWaitError, ChannelPrivateError
from telethon.tl.types import InputChannel, MessageMediaDocument, MessageMediaPhoto
import base64

# محاولة استيراد المكتبات المطلوبة
try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False

try:
    import gtts
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

def create_secure_temp_file(suffix='.tmp', prefix='Sudanese_56_'):
    """إنشاء ملف مؤقت آمن مع فحص الصلاحيات"""
    try:
        temp_dirs = [tempfile.gettempdir(), './temp', '/tmp', '.']
        for temp_dir_path in temp_dirs:
            try:
                temp_dir = Path(temp_dir_path)
                if not temp_dir.exists(): temp_dir.mkdir(parents=True, exist_ok=True)
                if os.access(temp_dir, os.W_OK | os.R_OK):
                    return tempfile.NamedTemporaryFile(delete=False, suffix=suffix, prefix=prefix, dir=temp_dir)
            except Exception: continue
        return io.BytesIO()
    except Exception: return None

def validate_temp_file(file_path, min_size=1):
    try:
        if isinstance(file_path, io.BytesIO):
            size = file_path.getbuffer().nbytes
            return (True, f"صالح: {size}") if size >= min_size else (False, "صغير")
        if not file_path or not os.path.exists(file_path): return False, "غير موجود"
        file_size = os.path.getsize(file_path)
        return (True, f"صالح: {file_size}") if file_size >= min_size else (False, "صغير")
    except Exception: return False, "خطأ"

def safe_cleanup(file_path):
    try:
        if isinstance(file_path, io.BytesIO): file_path.close()
        elif file_path and os.path.exists(file_path): os.unlink(file_path)
        return True
    except Exception: return False

class ConversionCopyFeature:
    """ميزة هبوو والنسخ - نظام منفصل"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
    async def convert_text_to_sticker(self, text: str, event) -> Optional[str]:
        if not PIL_AVAILABLE: return None
        try:
            width, height = 512, 512
            img = Image.new('RGB', (width, height), color='white')
            draw = ImageDraw.Draw(img)
            font = ImageFont.load_default()
            draw.text((10, height//2), text, fill='black', font=font)
            temp_file = create_secure_temp_file(suffix='.webp', prefix='text_sticker_')
            if not temp_file: return None
            if isinstance(temp_file, io.BytesIO):
                img.save(temp_file, format='WEBP')
                temp_file.seek(0)
                temp_file.name = 'sticker.webp'
                return temp_file
            else:
                img.save(temp_file.name, 'WEBP')
                temp_file.close()
                return temp_file.name
        except Exception: return None

    async def voice_to_text(self, event):
        """تحويل الرسالة الصوتية إلى نص مكتوب"""
        if not SR_AVAILABLE or not PYDUB_AVAILABLE:
            return await event.edit("❌ **عذراً:** لازم تثبت مكتبات `SpeechRecognition` و `pydub`.")

        reply = await event.get_reply_message()
        # تعديل للتحقق من وجود بصمة صوتية أو ملف صوتي
        if not reply or not (reply.voice or reply.audio):
            return await event.edit("⚠️ ارجع رد على بصمة صوتية.")

        await event.edit("🔄 **جاري السمع...**")

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                voice_path = await reply.download_media(file=os.path.join(temp_dir, "voice.ogg"))
                wav_path = os.path.join(temp_dir, "voice.wav")

                audio = AudioSegment.from_file(voice_path)
                audio.export(wav_path, format="wav")

                recognizer = sr.Recognizer()
                with sr.AudioFile(wav_path) as source:
                    audio_data = recognizer.record(source)
                    text = recognizer.recognize_google(audio_data, language='ar-SA')

                if text:
                    await event.edit(f"🗣️ **يقول:**\n\n`{text}`")
                else:
                    await event.edit("🤔 ما فهمت وش يقول.")
        except Exception as e:
            await event.edit(f"❌ خطأ: {str(e)}")

    async def copy_channel_posts(self, channel_username: str, event, limit: int = 50):
        try:
            copied = 0
            channel = await self.client.get_entity(channel_username)
            async for message in self.client.iter_messages(channel, limit=limit):
                await self.client.send_message(event.chat_id, message.text or "", file=message.media)
                copied += 1
                await asyncio.sleep(1)
            return copied
        except Exception: return 0

def init_feature(user_bot_instance):
    """تفعيل ميزة هبوو والنسخ والتعرف على الكلام"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    owner_name = "User" # افتراضي

    feature = ConversionCopyFeature(client, user_id, owner_name)

    @client.on(events.NewMessage(pattern=re.compile(r'^\.وش يقول', re.UNICODE)))
    async def voice_handler(event):
        if event.sender_id != user_id:
            return
        await feature.voice_to_text(event)

    @client.on(events.NewMessage(pattern=re.compile(r'^\.هبوو', re.UNICODE)))
    async def help_handler(event):
        if event.sender_id != user_id:
            return
        help_text = "• `.وش يقول` : رد على بصمة وأحولها لنص •"
        await event.edit(help_text)

    print("✅ تم تحميل ميزة وش يقول")
