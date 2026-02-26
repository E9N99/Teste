#!/usr/bin/env python3
"""
ميزة أوامر الافتارات والمحتوى المتنوع
مدمجة من ملف الافتارات الخارجي
"""

import asyncio
import random
from typing import Dict, List, Optional
from telethon import events
from telethon.errors import FloodWaitError
from telethon.tl.types import InputMessagesFilterVideo, InputMessagesFilterVoice, InputMessagesFilterPhotos

class AvatarsContentFeature:
    """ميزة الافتارات والمحتوى المتنوع - نظام منفصل"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
    async def send_random_content(self, event, channel_username: str, content_filter, caption: str):
        """دالة مساعدة لإرسال محتوى عشوائي من قناة"""
        try:
            # استخدام حد أقصى لتحسين الأداء ومنع استهلاك الموارد
            content_list = [
                item async for item in self.client.iter_messages(
                    channel_username, filter=content_filter, limit=100
                )
            ]
            if content_list:
                await self.client.send_file(
                    event.chat_id,
                    file=random.choice(content_list),
                    caption=caption,
                )
                return True
            return False
        except FloodWaitError as e:
            print(f"FloodWait من {channel_username}: {e.seconds} ثانية")
            await asyncio.sleep(e.seconds)
            return False
        except Exception as e:
            print(f"خطأ في تحميل المحتوى من {channel_username}: {e}")
            return False

    def init_feature(self):
        """تسجيل جميع أوامر الافتارات والمحتوى"""
        
        @self.client.on(events.NewMessage(pattern=r'^\.حالات$', outgoing=True))
        async def whatsapp_status_cmd(event):
            """أمر حالات واتس"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل حـالات واتـس ...**")
            try:
                success = await self.send_random_content(
                    event, "@RSHDO5", InputMessagesFilterVideo,
                    "**🎆┊حـالات واتـس قصيـرة 🧸♥️**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.ستوري انمي$', outgoing=True))
        async def anime_story_cmd(event):
            """أمر ستوري انمي"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الستـوري ...**")
            try:
                success = await self.send_random_content(
                    event, "@AA_Zll", InputMessagesFilterVideo,
                    "**🎆┊ستـوريات آنمـي قصيـرة 🖤🧧**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.رقيه$', outgoing=True))
        async def ruqyah_cmd(event):
            """أمر رقية شرعية"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الرقيـه ...**")
            try:
                success = await self.send_random_content(
                    event, "@Rqy_1", InputMessagesFilterVoice,
                    "**◞مقاطـع رقيـه شرعيـة ➧🕋🌸◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.رمادي$', outgoing=True))
        async def gray_boys_avatars_cmd(event):
            """أمر افتارات شباب رمادية"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الافتـار ...**")
            try:
                success = await self.send_random_content(
                    event, "@shababbbbR", InputMessagesFilterPhotos,
                    "**◞افتـارات شبـاب ࢪمـاديه ➧🎆🖤◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.رماديه$', outgoing=True))
        async def gray_girls_avatars_cmd(event):
            """أمر افتارات بنات رمادية"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الافتـار ...**")
            try:
                success = await self.send_random_content(
                    event, "@banatttR", InputMessagesFilterPhotos,
                    "**◞افتـارات بنـات ࢪمـاديه ➧🎆🤎◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.بيست$', outgoing=True))
        async def best_avatars_cmd(event):
            """أمر افتارات بيست تطقيم"""
            loading_msg = await event.edit("**╮ - جـارِ تحميـل الآفتـار ...🧚🏻‍♀🧚🏻‍♀╰**")
            try:
                success = await self.send_random_content(
                    event, "@Tatkkkkkim", InputMessagesFilterPhotos,
                    "**◞افتـارات بيست تطقيـم بنـات ➧🎆🧚🏻‍♀🧚🏻‍♀◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.حب$', outgoing=True))
        async def love_avatars_cmd(event):
            """أمر افتارات حب"""
            loading_msg = await event.edit("**╮ - جـارِ تحميـل الآفتـار ...♥️╰**")
            try:
                success = await self.send_random_content(
                    event, "@tatkkkkkimh", InputMessagesFilterPhotos,
                    "**◞افتـارات حـب تمبلـرࢪ ➧🎆♥️◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.رياكشن$', outgoing=True))
        async def reaction_video_cmd(event):
            """أمر رياكشن فيديو"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الرياكشـن ...**")
            try:
                success = await self.send_random_content(
                    event, "@reagshn", InputMessagesFilterVideo,
                    "** 🎬┊رياكشـن تحشيـش ➧🎃😹◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.ادت$', outgoing=True))
        async def edit_video_cmd(event):
            """أمر مقاطع ايدت"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل مقطـع ادت ...**")
            try:
                success = await self.send_random_content(
                    event, "@snje1", InputMessagesFilterVideo,
                    "**🎬┊مقاطـع ايـدت منوعـه ➧ 🖤🎭◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.غنيلي$', outgoing=True))
        async def sing_for_me_cmd(event):
            """أمر غنيلي"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الاغنيـه ...𓅫╰**")
            try:
                success = await self.send_random_content(
                    event, "@TEAMSUL", InputMessagesFilterVoice,
                    "**✦┊تم اختياࢪ الاغنيـه لك 💞🎶**\nٴ▁ ▂ ▉ ▄ ▅ ▆ ▇ ▅ ▆ ▇ █ ▉ ▂ ▁"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.شعر$', outgoing=True))
        async def poetry_cmd(event):
            """أمر شعر"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الشعـر ...**")
            try:
                success = await self.send_random_content(
                    event, "@L1BBBL", InputMessagesFilterVoice,
                    "**✦┊تم اختيـار مقطـع الشعـر هـذا لك**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.ميمز$', outgoing=True))
        async def memes_cmd(event):
            """أمر ميمز"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الميمـز ...**")
            try:
                success = await self.send_random_content(
                    event, "@MemzWaTaN", InputMessagesFilterVoice,
                    "**✦┊تم اختيـار مقطـع الميمـز هـذا لك**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.ري اكشن$', outgoing=True))
        async def reaction_image_cmd(event):
            """أمر ري اكشن صور"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل الرياكشـن ...**")
            try:
                success = await self.send_random_content(
                    event, "@gafffg", InputMessagesFilterPhotos,
                    "**🎆┊رياكشـن تحشيـش ➧🎃😹◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.معلومه$', outgoing=True))
        async def info_image_cmd(event):
            """أمر صورة ومعلومة"""
            loading_msg = await event.edit("**╮•⎚ جـارِ تحميـل صـورة ومعلومـة ...**")
            try:
                success = await self.send_random_content(
                    event, "@A_l3l", InputMessagesFilterPhotos,
                    "**🎆┊صـورة ومعلومـة ➧ 🛤💡◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.تويت$', outgoing=True))
        async def tweet_question_cmd(event):
            """أمر كت تويت بالصور"""
            loading_msg = await event.edit("**╮•⎚ كـت تـويت بالصـور ...**")
            try:
                success = await self.send_random_content(
                    event, "@twit_selva", InputMessagesFilterPhotos,
                    "**✦┊كـت تـويت بالصـور ➧⁉️🌉◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.خيرني$', outgoing=True))
        async def choose_me_cmd(event):
            """أمر لو خيروك"""
            loading_msg = await event.edit("**╮•⎚ لـو خيـروك بالصـور ...**")
            try:
                success = await self.send_random_content(
                    event, "@SourceSaidi", InputMessagesFilterPhotos,
                    "**✦┊لـو خيـروك  ➧⁉️🌉◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.ولد انمي$', outgoing=True))
        async def anime_boy_cmd(event):
            """أمر افتارات انمي شباب"""
            loading_msg = await event.edit("**╮ - جـارِ تحميـل الآفتـار ...𓅫╰**")
            try:
                success = await self.send_random_content(
                    event, "@dnndxn", InputMessagesFilterPhotos,
                    "**◞افتـارات آنمي شبـاب ➧🎆🙋🏻‍♂◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.بنت انمي$', outgoing=True))
        async def anime_girl_cmd(event):
            """أمر افتارات انمي بنات"""
            loading_msg = await event.edit("**╮ - جـارِ تحميـل الآفتـار ...𓅫╰**")
            try:
                success = await self.send_random_content(
                    event, "@shhdhn", InputMessagesFilterPhotos,
                    "**◞افتـارات آنمي بنـات ➧🎆🧚🏻‍♀◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

        @self.client.on(events.NewMessage(pattern=r'^\.بنات$', outgoing=True))
        async def girls_avatars_cmd(event):
            """أمر افتارات بنات تمبلر"""
            loading_msg = await event.edit("**╮ - جـارِ تحميـل الآفتـار ...𓅫╰**")
            try:
                success = await self.send_random_content(
                    event, "@banaaaat1", InputMessagesFilterPhotos,
                    "**◞افتـارات بنـات تمبلـرࢪ ➧🎆🧚🏻‍♀◟**"
                )
                if success:
                    await loading_msg.delete()
                else:
                    await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")
            except Exception:
                await loading_msg.edit("**╮•⎚ عـذراً .. لـم استطـع ايجـاد المطلـوب ☹️💔**")

# دالة الإعداد والتسجيل
def init_feature(client, user_id: int, owner_name: str) -> AvatarsContentFeature:
    """إعداد وتسجيل ميزة الافتارات والمحتوى"""
    feature = AvatarsContentFeature(client, user_id, owner_name)
    feature.init_feature()
    return feature

# الأوامر المتاحة
def get_avatars_commands() -> str:
    """الحصول على قائمة أوامر الافتارات والمحتوى"""
    return """
**🎭 أوامر الافتارات والمحتوى:**
━━━━━━━━━━━━━━━━━━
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
━━━━━━━━━━━━━━━━━━
"""