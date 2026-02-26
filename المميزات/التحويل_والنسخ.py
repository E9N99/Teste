#!/usr/bin/env python3
"""
ميزة أوامر التحويل والنسخ (.م18)
تحويل الوسائط والنصوص + نسخ منشورات القنوات
"""

import asyncio
import os
import tempfile
import io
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
    print("⚠️ PIL غير متاح - أوامر تحويل الصور معطلة")

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    print("⚠️ pydub غير متاح - أوامر تحويل الصوت معطلة")

try:
    import gtts
    GTTS_AVAILABLE = True
except ImportError:
    try:
        # بديل محلي بسيط لتحويل النص لصوت
        import subprocess
        GTTS_AVAILABLE = False
        TTS_FALLBACK = True
    except:
        GTTS_AVAILABLE = False
        TTS_FALLBACK = False
        print("⚠️ مكتبة TTS غير متاحة - أمر الصوت معطل")

def create_secure_temp_file(suffix='.tmp', prefix='tepthon_'):
    """إنشاء ملف مؤقت آمن مع فحص الصلاحيات"""
    try:
        # قائمة مجلدات مؤقتة بديلة
        temp_dirs = [
            tempfile.gettempdir(),
            './temp',
            '/tmp',
            '.'
        ]
        
        for temp_dir_path in temp_dirs:
            try:
                temp_dir = Path(temp_dir_path)
                
                # إنشاء المجلد إذا لم يكن موجود
                if not temp_dir.exists():
                    temp_dir.mkdir(parents=True, exist_ok=True)
                
                # فحص الصلاحيات
                if os.access(temp_dir, os.W_OK | os.R_OK):
                    # إنشاء الملف المؤقت
                    temp_file = tempfile.NamedTemporaryFile(
                        delete=False, 
                        suffix=suffix, 
                        prefix=prefix,
                        dir=temp_dir
                    )
                    
                    print(f"✅ تم إنشاء ملف مؤقت في: {temp_dir}")
                    return temp_file
                    
            except Exception as e:
                print(f"⚠️ فشل في استخدام مجلد: {temp_dir_path} - {e}")
                continue
        
        # إذا فشلت جميع المحاولات، استخدم ملف في الذاكرة
        print("⚠️ استخدام ملف مؤقت في الذاكرة")
        return io.BytesIO()
        
    except Exception as e:
        print(f"❌ خطأ عام في إنشاء ملف مؤقت: {e}")
        return None

def validate_temp_file(file_path, min_size=1):
    """التحقق من صحة الملف المؤقت"""
    try:
        # إذا كان ملف BytesIO (في الذاكرة)
        if isinstance(file_path, io.BytesIO):
            size = file_path.getbuffer().nbytes
            if size >= min_size:
                return True, f"ملف الذاكرة صالح: {size} بايت"
            else:
                return False, f"ملف الذاكرة صغير: {size} بايت"
        
        # إذا كان مسار ملف عادي
        if not file_path or not os.path.exists(file_path):
            return False, "الملف غير موجود"
            
        file_size = os.path.getsize(file_path)
        if file_size < min_size:
            return False, f"حجم الملف صغير جداً: {file_size} بايت"
            
        # فحص صلاحية القراءة
        if not os.access(file_path, os.R_OK):
            return False, "لا توجد صلاحية لقراءة الملف"
            
        return True, f"الملف صالح: {file_size} بايت"
        
    except Exception as e:
        return False, f"خطأ في فحص الملف: {e}"

def safe_cleanup(file_path):
    """حذف آمن للملف المؤقت"""
    try:
        # إذا كان ملف BytesIO، ببساطة أغلقه
        if isinstance(file_path, io.BytesIO):
            file_path.close()
            return True
            
        # إذا كان مسار ملف عادي
        if file_path and os.path.exists(file_path):
            os.unlink(file_path)
            return True
    except Exception as e:
        print(f"تحذير: فشل في حذف الملف المؤقت {file_path}: {e}")
        return False

class ConversionCopyFeature:
    """ميزة التحويل والنسخ - نظام منفصل"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
    async def convert_text_to_sticker(self, text: str, event) -> Optional[str]:
        """تحويل النص إلى ملصق"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة لتحويل النصوص")
            return None
            
        try:
            # إنشاء صورة للنص
            width, height = 512, 512
            img = Image.new('RGB', (width, height), color='white')
            draw = ImageDraw.Draw(img)
            
            # محاولة استخدام خط عربي
            try:
                font_size = 40
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # تقسيم النص للأسطر
            lines = []
            words = text.split()
            current_line = ""
            
            for word in words:
                test_line = current_line + word + " "
                bbox = draw.textbbox((0, 0), test_line, font=font)
                if bbox[2] - bbox[0] < width - 40:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line.strip())
                    current_line = word + " "
            if current_line:
                lines.append(current_line.strip())
            
            # رسم النص
            y_offset = (height - len(lines) * 50) // 2
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                x_offset = (width - (bbox[2] - bbox[0])) // 2
                draw.text((x_offset, y_offset), line, fill='black', font=font)
                y_offset += 50
            
            # حفظ الصورة بطريقة محسنة
            temp_file = create_secure_temp_file(suffix='.webp', prefix='text_sticker_')
            if not temp_file:
                await event.edit("❌ **خطأ:** فشل في إنشاء ملف مؤقت")
                return None
                
            try:
                # دعم كل من الملفات العادية و BytesIO
                if isinstance(temp_file, io.BytesIO):
                    # حفظ في ملف الذاكرة
                    img.save(temp_file, format='WEBP', optimize=True, quality=95)
                    temp_file.seek(0)  # العودة لبداية الملف
                    
                    # التحقق من صحة الملف
                    is_valid, message = validate_temp_file(temp_file, min_size=100)
                    if not is_valid:
                        safe_cleanup(temp_file)
                        await event.edit(f"❌ **خطأ في حفظ الصورة:** {message}")
                        return None
                    
                    # تعيين اسم للـ BytesIO لضمان التعرف على النوع
                    temp_file.name = 'text_sticker.webp'
                    return temp_file  # إرجاع BytesIO object مباشرة
                else:
                    # حفظ في ملف عادي
                    img.save(temp_file.name, 'WEBP', optimize=True, quality=95)
                    temp_file.close()
                    
                    # التحقق من صحة الملف
                    is_valid, message = validate_temp_file(temp_file.name, min_size=100)
                    if not is_valid:
                        safe_cleanup(temp_file.name)
                        await event.edit(f"❌ **خطأ في حفظ الصورة:** {message}")
                        return None
                        
                    return temp_file.name
                
            except Exception as save_error:
                safe_cleanup(temp_file if isinstance(temp_file, io.BytesIO) else temp_file.name)
                await event.edit(f"❌ **خطأ في حفظ الصورة:** `{str(save_error)}`")
                return None
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في تحويل النص:** `{str(e)}`")
            return None
    
    async def convert_photo_to_sticker(self, photo_path: str, event) -> Optional[str]:
        """تحويل الصورة إلى ملصق ثابت"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة لتحويل الصور")
            return None
            
        try:
            # فتح وتحويل الصورة
            img = Image.open(photo_path)
            
            # تحويل لـ RGBA إذا لزم الأمر
            if img.mode != 'RGBA':
                img = img.convert('RGBA')
            
            # تغيير الحجم للملصق (512x512 max)
            img.thumbnail((512, 512), Image.Resampling.LANCZOS)
            
            # حفظ كـ WebP بطريقة محسنة
            temp_file = create_secure_temp_file(suffix='.webp', prefix='photo_sticker_')
            if not temp_file:
                await event.edit("❌ **خطأ:** فشل في إنشاء ملف مؤقت")
                return None
            
            try:
                if isinstance(temp_file, io.BytesIO):
                    img.save(temp_file, format='WEBP')
                    temp_file.seek(0)
                    # تعيين اسم للـ BytesIO لضمان التعرف على النوع
                    temp_file.name = 'photo_sticker.webp'
                    return temp_file
                else:
                    img.save(temp_file.name, 'WEBP')
                    temp_file.close()
                    return temp_file.name
            except Exception as save_error:
                safe_cleanup(temp_file if isinstance(temp_file, io.BytesIO) else temp_file.name)
                await event.edit(f"❌ **خطأ في حفظ الصورة:** `{str(save_error)}`")
                return None
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في تحويل الصورة:** `{str(e)}`")
            return None
    
    async def convert_video_to_sticker(self, video_path: str, event) -> Optional[str]:
        """تحويل الفيديو إلى ملصق متحرك"""
        try:
            # استخدام ffmpeg لتحويل الفيديو
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.webm')
            temp_file.close()
            
            # أمر ffmpeg للتحويل مع إعدادات محسنة للملصقات المتحركة
            cmd = [
                'ffmpeg', '-i', video_path,
                '-vf', 'scale=512:512:force_original_aspect_ratio=decrease',
                '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p',
                '-an',  # إزالة الصوت للملصقات
                '-r', '30',  # تحديد معدل الإطارات
                '-t', '3', '-loop', '0',
                '-b:v', '500k',  # جودة الفيديو المناسبة
                '-y', temp_file.name
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                return temp_file.name
            else:
                await event.edit(f"❌ **خطأ في تحويل الفيديو:** `{stderr.decode()}`")
                return None
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في تحويل الفيديو:** `{str(e)}`")
            return None
    
    async def convert_audio_to_sticker(self, audio_path: str, event) -> Optional[str]:
        """تحويل البصمة الصوتية إلى ملصق"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة لتحويل الصوت")
            return None
            
        try:
            # إنشاء صورة تمثل الموجة الصوتية
            width, height = 512, 512
            img = Image.new('RGB', (width, height), color='black')
            draw = ImageDraw.Draw(img)
            
            if PYDUB_AVAILABLE:
                # تحليل الصوت وإنشاء موجة صوتية
                audio = AudioSegment.from_file(audio_path)
                samples = audio.get_array_of_samples()
                
                # رسم الموجة الصوتية
                step = len(samples) // width
                for i in range(width):
                    if i * step < len(samples):
                        sample = abs(samples[i * step])
                        sample_height = int((sample / 32768) * height // 2)
                        y1 = height // 2 - sample_height
                        y2 = height // 2 + sample_height
                        draw.line([(i, y1), (i, y2)], fill='cyan', width=2)
            else:
                # رسم موجة افتراضية
                draw.text((width//4, height//2), "🎵 ملف صوتي 🎵", fill='white')
            
            # حفظ كـ WebP
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.webp')
            img.save(temp_file.name, 'WEBP')
            temp_file.close()
            
            return temp_file.name
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في تحويل الصوت:** `{str(e)}`")
            return None
    
    async def apply_venom_effect(self, audio_path: str) -> str:
        """تطبيق تأثير صوت فينوم الأصلي الطبيعي من الأفلام"""
        try:
            if not PYDUB_AVAILABLE:
                return audio_path
                
            audio = AudioSegment.from_file(audio_path)
            
            # 🎭 صوت فينوم الأصلي المرعب الطبيعي 🎭
            
            # 1. تقليل الطبقة بشكل طبيعي (عميق ولكن مفهوم)
            deep_voice = audio._spawn(audio.raw_data, overrides={
                "frame_rate": int(audio.frame_rate * 0.65)  # عميق ولكن طبيعي
            }).set_frame_rate(audio.frame_rate)
            
            # 2. إضافة طبقة ثانية خفيفة (تأثير الطبقات المتعددة)
            # هذا يحاكي صوت السيمبايوت المتعدد الطبقات
            second_layer = audio._spawn(audio.raw_data, overrides={
                "frame_rate": int(audio.frame_rate * 0.62)  # طبقة أعمق قليلاً
            }).set_frame_rate(audio.frame_rate)
            second_layer = second_layer - 15  # أضعف من الطبقة الأساسية
            
            # دمج الطبقتين لإعطاء تأثير فينوم الطبيعي
            venom_base = deep_voice.overlay(second_layer)
            
            # 3. إضافة خشونة طبيعية خفيفة (ليس تشويه قوي)
            # تضخيم خفيف ثم ضغط للحصول على خشونة طبيعية
            venom_rough = venom_base.apply_gain(6)  # تضخيم معتدل
            venom_rough = venom_rough.compress_dynamic_range(threshold=-15.0, ratio=2.5)
            
            # 4. صدى خفيف طبيعي (ليس مبالغ فيه)
            echo = venom_rough - 18  # صدى خفيف جداً
            venom_audio = venom_rough.overlay(echo, position=120)  # صدى واحد خفيف
            
            # 5. تأثير الغرغرة الخفيفة المميزة لفينوم
            # إضافة اهتزاز خفيف للصوت
            tremolo_layer = venom_audio - 20  # طبقة اهتزاز خفيفة
            venom_audio = venom_audio.overlay(tremolo_layer, position=40)
            
            # 6. تنظيم نهائي للحصول على وضوح الكلمات
            venom_audio = venom_audio.normalize()  # تنظيم مستوى الصوت
            venom_audio = venom_audio.apply_gain(2)  # زيادة خفيفة للوضوح
            
            # 7. ضغط نهائي لتحسين الوضوح والطبيعية
            venom_audio = venom_audio.compress_dynamic_range(threshold=-12.0, ratio=2.0, attack=5.0, release=50.0)
            
            # حفظ الملف المعدل بجودة عالية
            venom_file = tempfile.NamedTemporaryFile(delete=False, suffix='.ogg')
            venom_audio.export(
                venom_file.name,
                format="ogg",
                codec="libopus",
                parameters=["-ar", "48000", "-ac", "1", "-b:a", "128k"]
            )
            venom_file.close()
            
            return venom_file.name
            
        except Exception as e:
            print(f"خطأ في تطبيق تأثير فينوم الطبيعي: {e}")
            return audio_path
    
    async def text_to_speech(self, text: str, event, voice_effect: str = "عادي") -> Optional[str]:
        """تحويل النص إلى رسالة صوتية"""
        try:
            if GTTS_AVAILABLE:
                # استخدام Google TTS
                from gtts import gTTS
                
                # تحديد اللغة تلقائياً
                lang = 'ar' if any('\u0600' <= char <= '\u06FF' for char in text) else 'en'
                
                tts = gTTS(text=text, lang=lang, slow=False)
                
                # حفظ كملف مؤقت
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                tts.save(temp_file.name)
                temp_file.close()
                
                # تحويل لـ OGG للـ voice messages مع إعدادات محسنة
                if PYDUB_AVAILABLE:
                    audio = AudioSegment.from_mp3(temp_file.name)
                    
                    # تحويل للإعدادات المطلوبة للرسائل الصوتية
                    audio = audio.set_frame_rate(48000)  # 48 kHz للجودة العالية
                    audio = audio.set_channels(1)        # Mono للرسائل الصوتية
                    
                    ogg_file = tempfile.NamedTemporaryFile(delete=False, suffix='.ogg')
                    audio.export(
                        ogg_file.name, 
                        format="ogg", 
                        codec="libopus",
                        parameters=["-ar", "48000", "-ac", "1"]  # تأكيد الإعدادات
                    )
                    ogg_file.close()
                    
                    # حذف الملف المؤقت
                    os.unlink(temp_file.name)
                    
                    # تطبيق تأثير الصوت إذا كان مطلوباً
                    if voice_effect == "فينوم":
                        final_file = await self.apply_venom_effect(ogg_file.name)
                        if final_file != ogg_file.name:
                            os.unlink(ogg_file.name)  # حذف الملف الأصلي
                            return final_file
                    
                    return ogg_file.name
                else:
                    return temp_file.name
                    
            else:
                await event.edit("❌ **مكتبة TTS غير متاحة للتحويل الصوتي**")
                return None
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في تحويل النص لصوت:** `{str(e)}`")
            return None
    
    async def copy_channel_posts(self, channel_username: str, event, limit: int = 50) -> int:
        """نسخ منشورات القناة"""
        try:
            copied_count = 0
            failed_count = 0
            
            # التحقق من صحة رابط القناة
            if channel_username.startswith('https://t.me/'):
                channel_username = channel_username.replace('https://t.me/', '')
            elif channel_username.startswith('@'):
                channel_username = channel_username[1:]
            
            progress_msg = await event.edit(
                f"🔄 **بدء نسخ منشورات القناة...**\n"
                f"📢 القناة: `{channel_username}`\n"
                f"📊 المطلوب: {limit} منشور"
            )
            
            # الحصول على القناة
            try:
                channel = await self.client.get_entity(channel_username)
            except Exception as e:
                await event.edit(f"❌ **خطأ في الوصول للقناة:** `{str(e)}`")
                return 0
            
            # نسخ المنشورات
            async for message in self.client.iter_messages(channel, limit=limit):
                try:
                    if message.text or message.media:
                        # إرسال المنشور لنفس المحادثة
                        await self.client.send_message(
                            event.chat_id,
                            message.text or "",
                            file=message.media if message.media else None,
                            reply_to=event.id
                        )
                        copied_count += 1
                        
                        # تحديث التقدم كل 10 منشورات
                        if copied_count % 10 == 0:
                            try:
                                await progress_msg.edit(
                                    f"🔄 **جاري النسخ...**\n"
                                    f"📢 القناة: `{channel_username}`\n"
                                    f"✅ تم نسخ: {copied_count}\n"
                                    f"❌ فشل: {failed_count}"
                                )
                            except:
                                pass
                        
                        # تأخير بسيط لتجنب الفلود
                        await asyncio.sleep(1)
                        
                except FloodWaitError as flood:
                    await asyncio.sleep(flood.seconds)
                    failed_count += 1
                except Exception as e:
                    failed_count += 1
                    print(f"❌ فشل نسخ منشور: {e}")
            
            # النتيجة النهائية
            await progress_msg.edit(
                f"✅ **تم نسخ المنشورات بنجاح!**\n\n"
                f"📢 **القناة:** `{channel_username}`\n"
                f"✅ **تم النسخ:** `{copied_count}`\n"
                f"❌ **فشل:** `{failed_count}`\n"
                f"📊 **المعدل:** `{round((copied_count/(copied_count+failed_count))*100, 1) if (copied_count+failed_count) > 0 else 0}%`"
            )
            
            return copied_count
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في نسخ منشورات القناة:** `{str(e)}`")
            return 0
    
    async def apply_anime_filter(self, image_path: str, event) -> Optional[str]:
        """تطبيق فلتر الأنمي على الصورة"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة")
            return None
        
        try:
            from PIL import ImageFilter, ImageEnhance
            
            # فتح الصورة
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # تصغير الصورة إذا كانت كبيرة لتسريع المعالجة
            max_size = 1024
            if max(img.size) > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # فلتر الأنمي - تطبيق تأثيرات متعددة
            # 1. تحسين الألوان وزيادة التشبع
            enhancer = ImageEnhance.Color(img)
            anime_img = enhancer.enhance(1.4)  # زيادة التشبع
            
            # 2. تحسين السطوع قليلاً
            enhancer = ImageEnhance.Brightness(anime_img)
            anime_img = enhancer.enhance(1.1)
            
            # 3. زيادة الحدة للحصول على مظهر أنمي واضح
            enhancer = ImageEnhance.Sharpness(anime_img)
            anime_img = enhancer.enhance(1.5)
            
            # 4. تطبيق فلتر ناعم لإزالة التفاصيل الدقيقة
            anime_img = anime_img.filter(ImageFilter.SMOOTH_MORE)
            
            # 5. إضافة تأثير الكرتون بتقليل الألوان
            anime_img = anime_img.quantize(colors=128).convert('RGB')
            
            # حفظ الصورة المفلترة
            temp_file = create_secure_temp_file(suffix='.jpg', prefix='anime_')
            if not temp_file:
                return None
            
            if isinstance(temp_file, io.BytesIO):
                anime_img.save(temp_file, format='JPEG', quality=95)
                temp_file.seek(0)
                return temp_file
            else:
                anime_img.save(temp_file, format='JPEG', quality=95)
                return temp_file
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في تطبيق فلتر الأنمي:** `{str(e)}`")
            return None
    
    async def apply_cartoon_filter(self, image_path: str, event) -> Optional[str]:
        """تطبيق فلتر الكرتون على الصورة"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة")
            return None
        
        try:
            from PIL import ImageFilter, ImageEnhance
            
            # فتح الصورة
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # تصغير الصورة إذا كانت كبيرة
            max_size = 1024
            if max(img.size) > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # فلتر الكرتون - تأثيرات أقوى من الأنمي
            # 1. تحسين الألوان بشكل أكبر
            enhancer = ImageEnhance.Color(img)
            cartoon_img = enhancer.enhance(1.6)
            
            # 2. زيادة الحدة بشكل كبير
            enhancer = ImageEnhance.Sharpness(cartoon_img)
            cartoon_img = enhancer.enhance(2.0)
            
            # 3. زيادة السطوع
            enhancer = ImageEnhance.Brightness(cartoon_img)
            cartoon_img = enhancer.enhance(1.2)
            
            # 4. تطبيق فلتر ناعم قوي
            cartoon_img = cartoon_img.filter(ImageFilter.SMOOTH_MORE)
            cartoon_img = cartoon_img.filter(ImageFilter.SMOOTH)
            
            # 5. تقليل الألوان بشكل أكبر لمظهر كرتوني
            cartoon_img = cartoon_img.quantize(colors=64).convert('RGB')
            
            # 6. زيادة التباين للحصول على خطوط واضحة
            enhancer = ImageEnhance.Contrast(cartoon_img)
            cartoon_img = enhancer.enhance(1.3)
            
            # حفظ الصورة المفلترة
            temp_file = create_secure_temp_file(suffix='.jpg', prefix='cartoon_')
            if not temp_file:
                return None
            
            if isinstance(temp_file, io.BytesIO):
                cartoon_img.save(temp_file, format='JPEG', quality=95)
                temp_file.seek(0)
                return temp_file
            else:
                cartoon_img.save(temp_file, format='JPEG', quality=95)
                return temp_file
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في تطبيق فلتر الكرتون:** `{str(e)}`")
            return None
    
    async def apply_venom_filter(self, image_path: str, event) -> Optional[str]:
        """تطبيق فلتر فينوم على الصورة"""
        if not PIL_AVAILABLE:
            await event.edit("❌ **خطأ:** مكتبة PIL غير متاحة")
            return None
        
        try:
            from PIL import ImageFilter, ImageEnhance
            
            # فتح الصورة
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # تصغير الصورة إذا كانت كبيرة
            max_size = 1024
            if max(img.size) > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # فلتر فينوم - مظهر مظلم وخطير
            # 1. تقليل السطوع لمظهر مظلم
            enhancer = ImageEnhance.Brightness(img)
            venom_img = enhancer.enhance(0.7)
            
            # 2. زيادة التباين للحصول على مظهر درامي
            enhancer = ImageEnhance.Contrast(venom_img)
            venom_img = enhancer.enhance(1.8)
            
            # 3. تقليل التشبع لمظهر قاتم
            enhancer = ImageEnhance.Color(venom_img)
            venom_img = enhancer.enhance(0.6)
            
            # 4. زيادة الحدة لمظهر خطير
            enhancer = ImageEnhance.Sharpness(venom_img)
            venom_img = enhancer.enhance(2.5)
            
            # 5. إضافة تأثير مظلم بتحويل الألوان
            pixels = venom_img.load()
            width, height = venom_img.size
            
            # تطبيق تأثير اللون الأخضر الداكن (مثل فينوم)
            for i in range(width):
                for j in range(height):
                    r, g, b = pixels[i, j]
                    # تقوية اللون الأخضر وتقليل الأحمر والأزرق
                    new_r = min(255, int(r * 0.6 + g * 0.1))
                    new_g = min(255, int(g * 1.2 + r * 0.1))
                    new_b = min(255, int(b * 0.5 + g * 0.1))
                    pixels[i, j] = (new_r, new_g, new_b)
            
            # حفظ الصورة المفلترة
            temp_file = create_secure_temp_file(suffix='.jpg', prefix='venom_')
            if not temp_file:
                return None
            
            if isinstance(temp_file, io.BytesIO):
                venom_img.save(temp_file, format='JPEG', quality=95)
                temp_file.seek(0)
                return temp_file
            else:
                venom_img.save(temp_file, format='JPEG', quality=95)
                return temp_file
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في تطبيق فلتر فينوم:** `{str(e)}`")
            return None
    
    def register_handlers(self):
        """تسجيل معالجات الأحداث للميزة"""
        
        # أمر عرض أوامر التحويل والنسخ (.م18)
        @self.client.on(events.NewMessage(pattern=r'\.م18$', outgoing=True))
        async def conversion_copy_commands(event):
            text = """🔄 **أوامر التحويل والنسخ (.م18)** 🔄

⋖⊶◎⊷⌯❪ أوامـر التحـويل ❫⌯⊶◎⊷⋗

🎭 **تحويل الوسائط إلى ملصقات:**
• `.تحويل` **(بالرد على نص)** - لتحويل النص إلى ملصق
• `.تحويل` **(بالرد على صورة)** - لتحويل الصورة إلى ملصق ثابت  
• `.تحويل` **(بالرد على فيديو)** - لتحويل الفيديو إلى ملصق متحرك
• `.تحويل` **(بالرد على بصمة صوتية)** - لتحويل البصمة إلى ملصق

🎵 **تحويل النص إلى صوت:**
• `.صوت` **+ النص** - لتحويل النص إلى رسالة صوتية (TTS)
• `.صوت` **(بالرد على نص)** - لتحويل النص المرد عليه إلى صوت

⋖⊶◎⊷⌯❪ أوامـر النسـخ ❫⌯⊶◎⊷⋗

📋 **نسخ منشورات القنوات:**
• `.نسخ` **+ رابط القناة** - لنسخ آخر 50 منشور من قناة عامة

✦ **ملاحظة:** تأكد من وضع نقطة ( . ) قبل كل أمر  
✦ **جميع الأوامر تعمل فقط عند الرد على الوسائط أو النصوص**

🔄 **تحديثات السورس:** @Tepthon

📝 **الأوامر للنسخ:**
`.تحويل` | `.صوت النص المراد تحويله` | `.نسخ https://t.me/channel`"""
            
            await event.edit(text)
        
        # أمر التحويل
        @self.client.on(events.NewMessage(pattern=r'\.تحويل$', outgoing=True))
        async def convert_command(event):
            if not event.is_reply:
                await event.edit(
                    "❌ **يجب الرد على وسائط أو نص لتحويلها!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• `.تحويل` بالرد على نص\n"
                    "• `.تحويل` بالرد على صورة\n"
                    "• `.تحويل` بالرد على فيديو\n"
                    "• `.تحويل` بالرد على بصمة صوتية"
                )
                return
            
            reply_msg = await event.get_reply_message()
            await event.edit("🔄 **جاري التحويل...**")
            
            try:
                sticker_path = None
                
                if reply_msg.text:
                    # تحويل النص إلى ملصق
                    sticker_path = await self.convert_text_to_sticker(reply_msg.text, event)
                    
                elif reply_msg.photo:
                    # تحويل الصورة إلى ملصق
                    photo_path = await reply_msg.download_media()
                    sticker_path = await self.convert_photo_to_sticker(photo_path, event)
                    # حذف الملف المؤقت
                    if photo_path and os.path.exists(photo_path):
                        os.unlink(photo_path)
                        
                elif reply_msg.video:
                    # تحويل الفيديو إلى ملصق متحرك
                    video_path = await reply_msg.download_media()
                    sticker_path = await self.convert_video_to_sticker(video_path, event)
                    # حذف الملف المؤقت
                    if video_path and os.path.exists(video_path):
                        os.unlink(video_path)
                        
                elif reply_msg.voice:
                    # تحويل البصمة الصوتية إلى ملصق
                    voice_path = await reply_msg.download_media()
                    sticker_path = await self.convert_audio_to_sticker(voice_path, event)
                    # حذف الملف المؤقت
                    if voice_path and os.path.exists(voice_path):
                        os.unlink(voice_path)
                        
                else:
                    await event.edit("❌ **نوع الوسائط غير مدعوم للتحويل!**")
                    return
                
                if sticker_path and os.path.exists(sticker_path):
                    try:
                        # تحديد نوع الملصق بناءً على الامتداد
                        if sticker_path.endswith('.webm'):
                            # ملصق متحرك
                            await self.client.send_file(
                                event.chat_id,
                                sticker_path,
                                reply_to=event.reply_to_msg_id,
                                force_document=False  # للتأكد من إرساله كملصق
                            )
                        else:
                            # ملصق ثابت
                            await self.client.send_file(
                                event.chat_id,
                                sticker_path,
                                reply_to=event.reply_to_msg_id,
                                force_document=False
                            )
                        
                        await event.delete()
                        
                        # حذف الملف المؤقت
                        os.unlink(sticker_path)
                        
                    except Exception as send_error:
                        await event.edit(f"❌ **فشل في إرسال الملصق:** `{str(send_error)}`")
                        # حذف الملف المؤقت حتى لو فشل الإرسال
                        if os.path.exists(sticker_path):
                            os.unlink(sticker_path)
                else:
                    await event.edit("❌ **فشل في التحويل!**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في التحويل:** `{str(e)}`")
        
        # أمر تحويل النص إلى صوت
        @self.client.on(events.NewMessage(pattern=r'\.صوت(?:\s+(فينوم|عادي)\s+(.+)|\s+(.+))?$', outgoing=True))
        async def tts_command(event):
            # تحديد نوع الصوت والنص
            voice_effect = "عادي"
            text_to_convert = None
            
            if event.pattern_match.group(1):  # إذا كان هناك نوع صوت محدد
                voice_effect = event.pattern_match.group(1)
                text_to_convert = event.pattern_match.group(2)
            elif event.pattern_match.group(3):  # إذا كان نص عادي فقط
                text_to_convert = event.pattern_match.group(3)
            
            if not text_to_convert and event.is_reply:
                reply_msg = await event.get_reply_message()
                text_to_convert = reply_msg.text
            
            if not text_to_convert:
                await event.edit(
                    "❌ **يجب كتابة النص أو الرد على نص!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• `.صوت النص المراد تحويله`\n"
                    "• `.صوت فينوم النص المراد تحويله`\n"
                    "• `.صوت` بالرد على نص"
                )
                return
            
            if voice_effect == "فينوم":
                await event.edit("🔄 **جاري تحويل النص إلى صوت فينوم...**")
            else:
                await event.edit("🔄 **جاري تحويل النص إلى صوت...**")
            
            try:
                voice_path = await self.text_to_speech(text_to_convert, event, voice_effect)
                
                if voice_path and os.path.exists(voice_path):
                    # إرسال كرسالة صوتية مع إعدادات محددة
                    from telethon.tl.types import DocumentAttributeAudio
                    
                    # إنشاء خصائص الرسالة الصوتية
                    attributes = [DocumentAttributeAudio(
                        duration=10,  # المدة التقريبية
                        voice=True,   # تحديد أنها رسالة صوتية
                    )]
                    
                    await self.client.send_file(
                        event.chat_id,
                        voice_path,
                        voice_note=True,  # مهم: لجعلها رسالة صوتية
                        attributes=attributes,  # خصائص الرسالة الصوتية
                        reply_to=event.reply_to_msg_id
                    )
                    await event.delete()
                    
                    # حذف الملف المؤقت
                    os.unlink(voice_path)
                else:
                    await event.edit("❌ **فشل في تحويل النص إلى صوت!**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل النص إلى صوت:** `{str(e)}`")
        
        # أمر نسخ منشورات القناة
        @self.client.on(events.NewMessage(pattern=r'\.نسخ(?:\s+(.+))?$', outgoing=True))
        async def copy_command(event):
            channel_link = event.pattern_match.group(1)
            
            if not channel_link:
                await event.edit(
                    "❌ **يجب إدخال رابط القناة!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• `.نسخ https://t.me/channel_name`\n"
                    "• `.نسخ @channel_name`\n"
                    "• `.نسخ channel_name`\n\n"
                    "📋 **سيتم نسخ آخر 50 منشور من القناة**"
                )
                return
            
            try:
                copied_count = await self.copy_channel_posts(channel_link, event)
                
                if copied_count == 0:
                    await event.edit("❌ **فشل في نسخ أي منشور من القناة!**")
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في نسخ القناة:** `{str(e)}`")
        
        # أمر عرض أوامر تحويل الصور (.م28)
        @self.client.on(events.NewMessage(pattern=r'\.م28$', outgoing=True))
        async def anime_conversion_commands(event):
            text = """🎨 **أوامر تحويل الصور (.م28)** 🎨

⋖⊶◎⊷⌯❪ أوامـر تحويل الصـور للفلاتـر ❫⌯⊶◎⊷⋗

🌸 **تحويل للأنمي:**
• `.انمي` **(بالرد على صورة)** - لتحويل الصورة لأسلوب أنمي ياباني
📝 **التأثيرات:** تحسين الألوان، زيادة الحدة، مظهر كرتوني ناعم

🎭 **تحويل للكرتون:**
• `.كرتون` **(بالرد على صورة)** - لتحويل الصورة لأسلوب كرتوني
📝 **التأثيرات:** ألوان زاهية، خطوط واضحة، مظهر كرتوني كلاسيكي

🕷️ **تحويل لفينوم:**
• `.فينوم` **(بالرد على صورة)** - لتحويل الصورة لأسلوب فينوم مظلم
📝 **التأثيرات:** ألوان قاتمة، تباين عالي، اللون الأخضر الداكن

⋖⊶◎⊷⌯❪ طـريقة الاستخـدام ❫⌯⊶◎⊷⋗

1️⃣ **قم بالرد على أي صورة**
2️⃣ **اكتب الأمر المطلوب:** `.انمي` أو `.كرتون` أو `.فينوم`
3️⃣ **انتظر المعالجة وستحصل على النتيجة!**

⚠️ **ملاحظات مهمة:**
• يجب الرد على صورة لتعمل الأوامر
• الصور الكبيرة يتم تصغيرها تلقائياً لتسريع المعالجة
• جودة عالية مضمونة مع كل تحويل

🔄 **تحديثات السورس:** @Tepthon
👨‍💻 **المطورين:** @Dev_Mido | @a_s_q | @zxaax

📝 **الأوامر للنسخ:**
`.انمي` | `.كرتون` | `.فينوم`"""
            
            await event.edit(text)
        
        # أمر تحويل الصور للأنمي
        @self.client.on(events.NewMessage(pattern=r'\.انمي$', outgoing=True))
        async def anime_filter_command(event):
            if not event.is_reply:
                await event.edit(
                    "❌ **يجب الرد على صورة لتحويلها لأنمي!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• ارد على أي صورة واكتب `.انمي`\n\n"
                    "🎨 **النتيجة:** صورة بأسلوب أنمي ياباني جميل"
                )
                return
            
            reply_msg = await event.get_reply_message()
            if not reply_msg.photo:
                await event.edit("❌ **يجب الرد على صورة وليس نص أو وسائط أخرى!**")
                return
            
            await event.edit("🌸 **جاري تحويل الصورة لأسلوب أنمي...**\n⏳ **قد تستغرق العملية دقيقة...**")
            
            try:
                # تحميل الصورة
                photo_path = await reply_msg.download_media()
                if not photo_path:
                    await event.edit("❌ **فشل في تحميل الصورة!**")
                    return
                
                # تطبيق فلتر الأنمي
                anime_image = await self.apply_anime_filter(photo_path, event)
                
                if anime_image:
                    # إرسال الصورة المحولة
                    await self.client.send_file(
                        event.chat_id,
                        anime_image,
                        caption="🌸 **تم التحويل لأسلوب الأنمي بنجاح!**\n📸 **بواسطة:** تيبثون المطور",
                        reply_to=event.reply_to_msg_id
                    )
                    await event.delete()
                    
                    # تنظيف الملفات المؤقتة
                    if isinstance(anime_image, str) and os.path.exists(anime_image):
                        os.unlink(anime_image)
                else:
                    await event.edit("❌ **فشل في تحويل الصورة لأنمي!**")
                
                # حذف الصورة الأصلية المؤقتة
                if photo_path and os.path.exists(photo_path):
                    os.unlink(photo_path)
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الصورة:** `{str(e)}`")
        
        # أمر تحويل الصور للكرتون
        @self.client.on(events.NewMessage(pattern=r'\.كرتون$', outgoing=True))
        async def cartoon_filter_command(event):
            if not event.is_reply:
                await event.edit(
                    "❌ **يجب الرد على صورة لتحويلها لكرتون!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• ارد على أي صورة واكتب `.كرتون`\n\n"
                    "🎭 **النتيجة:** صورة بأسلوب كرتوني كلاسيكي"
                )
                return
            
            reply_msg = await event.get_reply_message()
            if not reply_msg.photo:
                await event.edit("❌ **يجب الرد على صورة وليس نص أو وسائط أخرى!**")
                return
            
            await event.edit("🎭 **جاري تحويل الصورة لأسلوب كرتوني...**\n⏳ **قد تستغرق العملية دقيقة...**")
            
            try:
                # تحميل الصورة
                photo_path = await reply_msg.download_media()
                if not photo_path:
                    await event.edit("❌ **فشل في تحميل الصورة!**")
                    return
                
                # تطبيق فلتر الكرتون
                cartoon_image = await self.apply_cartoon_filter(photo_path, event)
                
                if cartoon_image:
                    # إرسال الصورة المحولة
                    await self.client.send_file(
                        event.chat_id,
                        cartoon_image,
                        caption="🎭 **تم التحويل لأسلوب الكرتون بنجاح!**\n📸 **بواسطة:** تيبثون المطور",
                        reply_to=event.reply_to_msg_id
                    )
                    await event.delete()
                    
                    # تنظيف الملفات المؤقتة
                    if isinstance(cartoon_image, str) and os.path.exists(cartoon_image):
                        os.unlink(cartoon_image)
                else:
                    await event.edit("❌ **فشل في تحويل الصورة لكرتون!**")
                
                # حذف الصورة الأصلية المؤقتة
                if photo_path and os.path.exists(photo_path):
                    os.unlink(photo_path)
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الصورة:** `{str(e)}`")
        
        # أمر تحويل الصور لفينوم
        @self.client.on(events.NewMessage(pattern=r'\.فينوم$', outgoing=True))
        async def venom_filter_command(event):
            if not event.is_reply:
                await event.edit(
                    "❌ **يجب الرد على صورة لتحويلها لفينوم!**\n\n"
                    "📝 **الاستخدام:**\n"
                    "• ارد على أي صورة واكتب `.فينوم`\n\n"
                    "🕷️ **النتيجة:** صورة بأسلوب فينوم المظلم والخطير"
                )
                return
            
            reply_msg = await event.get_reply_message()
            if not reply_msg.photo:
                await event.edit("❌ **يجب الرد على صورة وليس نص أو وسائط أخرى!**")
                return
            
            await event.edit("🕷️ **جاري تحويل الصورة لأسلوب فينوم المظلم...**\n⏳ **قد تستغرق العملية دقيقة...**")
            
            try:
                # تحميل الصورة
                photo_path = await reply_msg.download_media()
                if not photo_path:
                    await event.edit("❌ **فشل في تحميل الصورة!**")
                    return
                
                # تطبيق فلتر فينوم
                venom_image = await self.apply_venom_filter(photo_path, event)
                
                if venom_image:
                    # إرسال الصورة المحولة
                    await self.client.send_file(
                        event.chat_id,
                        venom_image,
                        caption="🕷️ **تم التحويل لأسلوب فينوم بنجاح!**\n📸 **بواسطة:** تيبثون المطور",
                        reply_to=event.reply_to_msg_id
                    )
                    await event.delete()
                    
                    # تنظيف الملفات المؤقتة
                    if isinstance(venom_image, str) and os.path.exists(venom_image):
                        os.unlink(venom_image)
                else:
                    await event.edit("❌ **فشل في تحويل الصورة لفينوم!**")
                
                # حذف الصورة الأصلية المؤقتة
                if photo_path and os.path.exists(photo_path):
                    os.unlink(photo_path)
                    
            except Exception as e:
                await event.edit(f"❌ **خطأ في تحويل الصورة:** `{str(e)}`")

# دالة لتهيئة الميزة
def init_feature(client, user_id: int, owner_name: str):
    """تهيئة ميزة التحويل والنسخ"""
    feature = ConversionCopyFeature(client, user_id, owner_name)
    feature.register_handlers()
    return feature