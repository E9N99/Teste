"""
ميزة تحميل استوري تليجرام - UserBot Tepthon
تتيح تحميل محتوى الاستوري (صور وفيديوهات) من تليجرام
مع دعم الاستوريات القديمة/المؤرشفة
"""

from telethon import events, functions, types
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
from telethon.tl.functions.stories import GetStoriesArchiveRequest, GetPeerStoriesRequest, GetStoriesByIDRequest
import re
import asyncio
import os

def init_feature(client, user_id, owner_name):
    """تهيئة ميزة تحميل الاستوري"""
    
    async def get_archived_stories(client, entity, story_id=None, limit=100):
        """جلب الاستوريات المؤرشفة"""
        try:
            result = await client(GetStoriesArchiveRequest(
                peer=entity,
                offset_id=0,
                limit=limit
            ))
            
            if result and hasattr(result, 'stories') and result.stories:
                if story_id:
                    for story in result.stories:
                        if story.id == story_id:
                            return [story]
                    return []
                return result.stories
            return []
        except Exception as e:
            print(f"خطأ في جلب الأرشيف: {e}")
            return []
    
    async def get_story_by_id(client, entity, story_id):
        """جلب استوري محدد بالمعرف مباشرة"""
        try:
            result = await client(GetStoriesByIDRequest(
                peer=entity,
                id=[story_id]
            ))
            
            if result and hasattr(result, 'stories') and result.stories:
                return result.stories
            return []
        except Exception as e:
            print(f"خطأ في جلب الاستوري بالمعرف: {e}")
            return []
    
    async def get_active_stories(client, entity):
        """جلب الاستوريات النشطة"""
        try:
            result = await client(GetPeerStoriesRequest(
                peer=entity
            ))
            
            if result and hasattr(result, 'stories') and result.stories:
                if hasattr(result.stories, 'stories') and result.stories.stories:
                    return result.stories.stories
            return []
        except Exception as e:
            print(f"خطأ في جلب الاستوريات النشطة: {e}")
            return []
    
    @client.on(events.NewMessage(pattern=r'\.ستوري(?:\s+(.+))?', outgoing=True))
    async def download_story_handler(event):
        """معالج أمر تحميل الاستوري"""
        try:
            argument = event.pattern_match.group(1)
            
            if not argument:
                await event.edit("""⟨ تحميل الاستوري 📥 ⟩

⇍ **الاستخدام:**
◅ `.ستوري [اسم المستخدم]`
◅ `.ستوري [رابط الاستوري]`
◅ `.ستوري -ارشيف [اسم المستخدم]`

⌯ **أمثلة:**
◅ `.ستوري username` - تحميل الاستوريات الحالية
◅ `.ستوري https://t.me/username/s/13` - تحميل استوري محدد
◅ `.ستوري -ارشيف username` - تحميل الاستوريات المؤرشفة

⌯ **ملاحظة:**
◅ يمكنك تحميل الاستوري من الأشخاص الذين تتابعهم
◅ الاستوريات المؤرشفة متاحة فقط من حسابك الشخصي""")
                return
            
            argument = argument.strip()
            username = None
            story_id = None
            archive_mode = False
            
            if argument.startswith('-ارشيف') or argument.startswith('-archive'):
                archive_mode = True
                argument = argument.replace('-ارشيف', '').replace('-archive', '').strip()
            
            if not argument:
                await event.edit("⟨ خطأ ⟩\n\n⇍ يرجى تحديد اسم المستخدم بعد -ارشيف")
                return
            
            if 't.me/' in argument:
                if '/s/' in argument:
                    pattern = r't\.me/([^/]+)/s/(\d+)'
                    match = re.search(pattern, argument)
                    if match:
                        username = match.group(1)
                        story_id = int(match.group(2))
                    else:
                        await event.edit("⟨ خطأ ⟩\n\n⇍ تنسيق رابط الاستوري غير صحيح!\n⌯ المثال الصحيح: `https://t.me/username/s/13`")
                        return
                else:
                    pattern = r't\.me/([^/]+)'
                    match = re.search(pattern, argument)
                    if match:
                        username = match.group(1)
                    else:
                        await event.edit("⟨ خطأ ⟩\n\n⇍ تنسيق الرابط غير صحيح!")
                        return
            else:
                username = argument.lstrip('@')
            
            if not username:
                await event.edit("⟨ خطأ ⟩\n\n⇍ لم أتمكن من استخراج اسم المستخدم")
                return
            
            loading_msg = f"⌯ جاري تحميل الاستوري من @{username}... ⏳"
            if story_id:
                loading_msg = f"⌯ جاري تحميل الاستوري #{story_id} من @{username}... ⏳"
            if archive_mode:
                loading_msg = f"⌯ جاري تحميل الاستوريات المؤرشفة من @{username}... ⏳"
            await event.edit(loading_msg)
            
            try:
                try:
                    entity = await client.get_entity(username)
                except Exception as e:
                    await event.edit(f"⟨ خطأ ⟩\n\n⇍ فشل في الوصول للحساب @{username}\n⌯ تأكد من أن الحساب موجود وأنت تتابعه")
                    return
                
                try:
                    stories = []
                    source_label = "نشطة"
                    
                    if story_id:
                        stories = await get_story_by_id(client, entity, story_id)
                        source_label = "محدد"
                        
                        if not stories:
                            await event.edit(f"⌯ لم يوجد في النشطة، جاري البحث في الأرشيف... 🔍")
                            stories = await get_archived_stories(client, entity, story_id)
                            source_label = "مؤرشف"
                        
                        if not stories:
                            stories = await get_active_stories(client, entity)
                            if stories:
                                available_ids = ', '.join([f'#{s.id}' for s in stories[:10]])
                                await event.edit(f"⟨ خطأ ⟩\n\n⇍ لم أجد الاستوري #{story_id}\n⌯ الاستوريات المتاحة حالياً: {available_ids}\n\n💡 جرب البحث في الأرشيف: `.ستوري -ارشيف {username}`")
                            else:
                                await event.edit(f"⟨ خطأ ⟩\n\n⇍ لم أجد الاستوري #{story_id}\n⌯ لا توجد استوريات متاحة لهذا الحساب")
                            return
                    
                    elif archive_mode:
                        stories = await get_archived_stories(client, entity, limit=50)
                        source_label = "مؤرشفة"
                        
                        if not stories:
                            await event.edit(f"⟨ معلومة ⟩\n\n⇍ لا توجد استوريات مؤرشفة لـ @{username}\n⌯ الأرشيف متاح فقط لحسابك الشخصي\n\n💡 جرب الاستوريات الحالية: `.ستوري {username}`")
                            return
                    
                    else:
                        stories = await get_active_stories(client, entity)
                        source_label = "نشطة"
                        
                        if not stories:
                            await event.edit(f"⌯ لا توجد استوريات نشطة، جاري البحث في الأرشيف... 🔍")
                            stories = await get_archived_stories(client, entity, limit=10)
                            source_label = "مؤرشفة"
                            
                            if not stories:
                                await event.edit(f"⟨ معلومة ⟩\n\n⇍ لا توجد استوريات لـ @{username}\n⌯ لا نشطة ولا مؤرشفة متاحة")
                                return
                    
                    await event.edit(f"⌯ تم العثور على {len(stories)} استوري ({source_label})\n⇍ جاري التحميل... 📥")
                    
                    downloaded_count = 0
                    for idx, story in enumerate(stories, 1):
                        if not hasattr(story, 'media') or not story.media:
                            continue
                        
                        try:
                            if len(stories) > 1:
                                await event.edit(f"⌯ جاري تحميل الاستوري {idx}/{len(stories)}... 📥")
                            
                            media = story.media
                            filename = None
                            
                            if isinstance(media, MessageMediaPhoto):
                                filename = f'story_{story.id}.jpg'
                                file_path = await client.download_media(media.photo, file=filename)
                            elif isinstance(media, MessageMediaDocument):
                                ext = media.document.mime_type.split('/')[1] if hasattr(media.document, 'mime_type') else 'mp4'
                                filename = f'story_{story.id}.{ext}'
                                file_path = await client.download_media(media.document, file=filename)
                            else:
                                print(f"⚠️ نوع ميديا غير مدعوم للاستوري #{story.id}")
                                continue
                            
                            if file_path and filename:
                                caption = f"⟨ استوري @{username} ⟩\n\n⇍ معرف الاستوري: #{story.id}\n⌯ النوع: {source_label}"
                                
                                await client.send_file(
                                    event.chat_id,
                                    file_path,
                                    caption=caption
                                )
                                
                                try:
                                    os.remove(file_path)
                                except:
                                    pass
                                
                                downloaded_count += 1
                            
                        except Exception as download_error:
                            print(f"⚠️ فشل تحميل الاستوري #{story.id}: {download_error}")
                            continue
                    
                    if downloaded_count > 0:
                        await event.edit(f"⟨ تم التحميل ✅ ⟩\n\n⇍ تم تحميل {downloaded_count} استوري ({source_label}) من @{username}\n⌯ تم إرسال الملفات أعلاه\n\n--------------🏚️--------------")
                    else:
                        await event.edit(f"⟨ معلومة ⟩\n\n⇍ لم أتمكن من تحميل أي ميديا\n⌯ قد تكون الاستوريات نصية فقط")
                    
                except Exception as stories_error:
                    error_msg = str(stories_error)
                    
                    if "PEER_ID_INVALID" in error_msg or "USERNAME_INVALID" in error_msg:
                        await event.edit(f"⟨ خطأ ⟩\n\n⇍ الحساب @{username} غير صالح أو محظور")
                    elif "STORIES_NOT_AVAILABLE" in error_msg:
                        await event.edit(f"⟨ معلومة ⟩\n\n⇍ الاستوريات غير متاحة لهذا الحساب\n⌯ قد يكون الحساب خاصاً أو لا يسمح بمشاهدة الاستوريات")
                    elif "FLOOD" in error_msg:
                        await event.edit("⟨ خطأ ⟩\n\n⇍ حاولت كثيراً، انتظر قليلاً ثم حاول مجدداً")
                    elif "STORY_NOT_MODIFIED" in error_msg or "STORIES_TOO_MUCH" in error_msg:
                        await event.edit("⟨ خطأ ⟩\n\n⇍ تم تجاوز الحد المسموح للطلبات")
                    else:
                        await event.edit(f"⟨ خطأ ⟩\n\n⇍ فشل في الحصول على الاستوريات\n⌯ قد يكون الحساب خاصاً أو ليس لديك صلاحية لمشاهدة استورياته\n\n💡 **نصيحة:** يمكنك فقط تحميل الاستوريات من الأشخاص الذين تتابعهم ويسمحون لك بمشاهدة استورياتهم")
                    print(f"❌ خطأ في الحصول على الاستوريات: {stories_error}")
                    
            except Exception as process_error:
                await event.edit(f"⟨ خطأ ⟩\n\n⇍ حدث خطأ في المعالجة\n⌯ التفاصيل: {str(process_error)[:100]}")
                print(f"❌ خطأ في معالجة الاستوري: {process_error}")
                
        except Exception as e:
            await event.edit(f"⟨ خطأ ⟩\n\n⇍ حدث خطأ غير متوقع\n⌯ التفاصيل: {str(e)[:100]}")
            print(f"❌ خطأ في تحميل الاستوري لـ {owner_name}: {e}")
    
    print(f"✅ تم تهيئة ميزة تحميل الاستوري (.ستوري) لـ {owner_name}")
    
    return True
