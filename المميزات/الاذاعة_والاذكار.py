#!/usr/bin/env python3
"""
ميزة أوامر الإذاعة والأذكار (.م17)
إضافة بواسطة نظام المميزات المنفصلة
"""

import asyncio
import random
from typing import Dict, List, Optional
from telethon import events
from telethon.errors import FloodWaitError
from telethon.tl.types import User, Chat, Channel

# قائمة الأذكار الإسلامية
AZKAR_LIST = [
    "سُبْحَانَ اللهِ وَبِحَمْدِهِ سُبْحَانَ اللهِ الْعَظِيمِ",
    "لَا إِلَهَ إِلَّا اللهُ وَحْدَهُ لَا شَرِيكَ لَهُ لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ",
    "اللَّهُمَّ صَلِّ وَسَلِّمْ عَلَى نَبِيِّنَا مُحَمَّدٍ",
    "أَسْتَغْفِرُ اللهَ الْعَظِيمَ الَّذِي لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ",
    "سُبْحَانَ اللهِ وَالْحَمْدُ للهِ وَلَا إِلَهَ إِلَّا اللهُ وَاللهُ أَكْبَرُ",
    "رَبِّ اغْفِرْ لِي ذَنْبِي وَخَطَئِي وَجَهْلِي",
    "اللَّهُمَّ أَعِنِّي عَلَى ذِكْرِكَ وَشُكْرِكَ وَحُسْنِ عِبَادَتِكَ",
    "لَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِاللهِ الْعَلِيِّ الْعَظِيمِ",
    "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ",
    "اللَّهُمَّ بَارِكْ لَنَا فِيمَا رَزَقْتَنَا وَقِنَا عَذَابَ النَّارِ",
    "يَا حَيُّ يَا قَيُّومُ بِرَحْمَتِكَ أَسْتَغِيثُ",
    "حَسْبُنَا اللهُ وَنِعْمَ الْوَكِيلُ",
    "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَافِيَةَ فِي الدُّنْيَا وَالآخِرَةِ",
    "رَبِّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي",
    "اللَّهُمَّ اهْدِنِي فِيمَنْ هَدَيْتَ وَعَافِنِي فِيمَنْ عَافَيْتَ"
]

# متغيرات عامة لتتبع حالة الإذاعة والأذكار
broadcast_tasks: Dict[str, bool] = {}  # تتبع حالة الإذاعة لكل مستخدم
azkar_tasks: Dict[str, asyncio.Task] = {}  # تتبع مهام الأذكار لكل مستخدم

class BroadcastAzkarFeature:
    """ميزة الإذاعة والأذكار - نظام منفصل"""
    
    def __init__(self, client, user_id: int, owner_name: str):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
    async def get_private_chats(self) -> List[int]:
        """الحصول على قائمة المحادثات الخاصة"""
        private_chats = []
        try:
            async for dialog in self.client.iter_dialogs():
                if dialog.is_user and not dialog.entity.bot:
                    private_chats.append(dialog.id)
        except Exception as e:
            print(f"❌ خطأ في الحصول على المحادثات الخاصة: {e}")
        return private_chats
    
    async def get_group_chats(self) -> List[int]:
        """الحصول على قائمة المجموعات الحقيقية (تجنب التكرار مع المجموعات الكبيرة)"""
        group_chats = []
        try:
            async for dialog in self.client.iter_dialogs():
                # مجموعات حقيقية - تتضمن المجموعات الكبيرة (megagroups)
                if dialog.is_group or (dialog.is_channel and getattr(dialog.entity, 'megagroup', False)):
                    group_chats.append(dialog.id)
        except Exception as e:
            print(f"❌ خطأ في الحصول على المجموعات: {e}")
        return group_chats
    
    async def get_channel_chats(self) -> List[int]:
        """الحصول على قائمة القنوات البث فقط (تجنب المجموعات الكبيرة)"""
        channel_chats = []
        try:
            async for dialog in self.client.iter_dialogs():
                # قنوات البث فقط (ليس مجموعات كبيرة)
                if dialog.is_channel and getattr(dialog.entity, 'broadcast', False):
                    channel_chats.append(dialog.id)
        except Exception as e:
            print(f"❌ خطأ في الحصول على القنوات: {e}")
        return channel_chats
    
    async def broadcast_to_chats(self, chat_ids: List[int], message: str, event):
        """إرسال إذاعة للمحادثات المحددة"""
        user_key = str(self.user_id)
        broadcast_tasks[user_key] = True
        
        sent_count = 0
        failed_count = 0
        
        progress_message = await event.edit(
            f"↢ **تم بدء الاذاعة بنجاح ✅.**\n"
            f"- العدد المستهدف : {len(chat_ids)}\n"
            f"- النجاح : {sent_count}\n"
            f"- الفشل : {failed_count}"
        )
        
        for i, chat_id in enumerate(chat_ids):
            if not broadcast_tasks.get(user_key, False):
                break
                
            try:
                await self.client.send_message(chat_id, message)
                sent_count += 1
                
                # تحديث التقدم كل 5 رسائل
                if (i + 1) % 5 == 0:
                    try:
                        await progress_message.edit(
                            f"↢ جاري الان الاذاعه ✅.\n"
                            f"- العدد المستهدف :{len(chat_ids)}\n"
                            f"- ارسلت لـ : {sent_count}\n"
                            f"- الفشل: {failed_count}\n"
                            f"- التقدم : {i+1}/{len(chat_ids)}"
                        )
                    except:
                        pass
                
                # تأخير بسيط لتجنب الفلود
                await asyncio.sleep(0.5)
                
            except FloodWaitError as flood_error:
                # معالجة خاصة لأخطاء الفلود
                wait_time = flood_error.seconds
                print(f"⏰ Flood wait: انتظار {wait_time} ثانية...")
                try:
                    await progress_message.edit(
                        f"⏰ **انتظار مؤقت لتجنب الحظر**\n"
                        f"🕐 الانتظار: {wait_time} ثانية\n"
                        f"📊 تم الإرسال حتى الآن: {sent_count}/{len(chat_ids)}"
                    )
                except:
                    pass
                await asyncio.sleep(wait_time)
                failed_count += 1
                
            except Exception as e:
                failed_count += 1
                print(f"❌ فشل إرسال إذاعة إلى {chat_id}: {e}")
        
        # رسالة النتيجة النهائية
# رسالة النتيجة النهائية
        final_message = f"""
**↢ تمت الإذاعة بنجاح 🕵️.**

° الاحصائيات 📊 :
° العدد المستهدف : `{len(chat_ids)}`
° الإرسال بنجاح : `{sent_count}`
° فشل الإرسال : `{failed_count}`
° النجاح: `{round((sent_count/len(chat_ids))*100, 1) if chat_ids else 0}%`
"""

        await progress_message.edit(final_message)
        broadcast_tasks[user_key] = False
    
    async def start_azkar_task(self, chat_id: int, interval: int):
        """بدء مهمة إرسال الأذكار"""
        user_key = f"{self.user_id}_{chat_id}"
        
        while user_key in azkar_tasks:
            try:
                # اختيار ذكر عشوائي
                zikr = random.choice(AZKAR_LIST)
                
                # إضافة ديكوريشن للذكر
                formatted_zikr = (
                    f"**سـورس تـيبثون - اذكـار 📿.**\n\n"
                    f"🤍 {zikr}\n\n"
                    f"."
                )
                
                await self.client.send_message(chat_id, formatted_zikr)
                
                # انتظار الفترة المحددة
                await asyncio.sleep(interval)
                
            except Exception as e:
                print(f"↢ خطأ في إرسال الذكر: {e}")
                await asyncio.sleep(10)  # انتظار أقصر في حالة الخطأ
    
    def register_handlers(self):
        """تسجيل معالجات الأحداث للميزة"""
        
        # أمر عرض أوامر الإذاعة والأذكار (.م17)
        @self.client.on(events.NewMessage(pattern=r'\.م17$', outgoing=True))
        async def broadcast_azkar_commands(event):
            text = """🌟 **أوامر الإذاعة والأذكار (.م17)** 🌟

⋖⊶◎⊷⌯❪ أوامـر الإذاعـة ❫⌯⊶◎⊷⋗

📢 **أوامر الإذاعة:**
• `.اذاعه_خاص` - إرسال إذاعة للخاص (نص أو بالرد)  
• `.اذاعه_كروبات` - إرسال إذاعة لجميع الكروبات  
• `.اذاعه_قنوات` - إرسال إذاعة للقنوات المرتبطة  
• `.اذاعه_للكل` - إرسال إذاعة للخاص والكروبات والقنوات معًا  
• `.ايقاف_اذاعه` - لإيقاف الإذاعة الحالية  

⋖⊶◎⊷⌯❪ أوامـر الأذكـار ❫⌯⊶◎⊷⋗

🤲 **أوامر الأذكار:**
• `.اذكار [ثواني]` - إرسال أذكار عشوائية كل مدة معينة
  ⤷ مثال: `.اذكار 30` لإرسال كل 30 ثانية  
• `.تعطيل_الاذكار` - لإيقاف إرسال الأذكار نهائيًا

✦ **ملاحظة:** تأكد من وضع نقطة ( . ) قبل كل أمر  
🔄 **تحديثات السورس:** @Tepthon

📝 **الأوامر للنسخ:**
`.اذاعه_خاص` | `.اذاعه_كروبات` | `.اذاعه_قنوات`
`.اذاعه_للكل` | `.ايقاف_اذاعه` | `.اذكار 30`
`.تعطيل_الاذكار` | `.الاوامر`"""
            
            await event.edit(text)
        
        # أمر الإذاعة للخاص
        @self.client.on(events.NewMessage(pattern=r'\.اذاعه_خاص(?:\s+(.+))?$', outgoing=True))
        async def broadcast_private(event):
            # الحصول على النص
            message_text = event.pattern_match.group(1)
            
            if not message_text and event.is_reply:
                reply_msg = await event.get_reply_message()
                message_text = reply_msg.text or reply_msg.caption or "رسالة بدون نص"
            
            if not message_text:
                await event.edit(
                    "↢ يجب كتابة النص أو الرد على رسالة لـعمل إذاعة ✅.**\n\n"
                    "**مثال 📝 :**\n"
                    "`.اذاعه_خاص اهلا بالجميع .`\n"
                    "أو استخدم الأمر بالرد على رسالة"
                )
                return
            
            # الحصول على المحادثات الخاصة
            private_chats = await self.get_private_chats()
            
            if not private_chats:
                await event.edit("↢ خطا لا يوجد محادثات خاصه يمكنني ارسال الاذاعه لهـا 🖤.")
                return
            
            await event.edit(f"🔄 **بدء الإذاعة للمحادثات الخاصة...**\nالعدد: {len(private_chats)}")
            await self.broadcast_to_chats(private_chats, message_text, event)
        
        # أمر الإذاعة للمجموعات
        @self.client.on(events.NewMessage(pattern=r'\.اذاعه_كروبات(?:\s+(.+))?$', outgoing=True))
        async def broadcast_groups(event):
            # الحصول على النص
            message_text = event.pattern_match.group(1)
            
            if not message_text and event.is_reply:
                reply_msg = await event.get_reply_message()
                message_text = reply_msg.text or reply_msg.caption or "رسالة بدون نص"
            
            if not message_text:
                await event.edit(
                    "**↢ خطا يجب كتابة النص أو الرد على رسالة 💢.**\n\n"
                    "**مثال 📊 :**\n"
                    "`.اذاعه_كروبات إعلان مهم لجميع المجموعات`\n"
                    "أو استخدم الأمر بالرد على رسالة"
                )
                return
            
            # الحصول على المجموعات
            group_chats = await self.get_group_chats()
            
            if not group_chats:
                await event.edit("**↢ خطا لا توجد مجموعات للإذاعة إليها 💢**")
                return
            
            await event.edit(f"🔄 **بدء الإذاعة للمجموعات...**\nالعدد: {len(group_chats)}")
            await self.broadcast_to_chats(group_chats, message_text, event)
        
        # أمر الإذاعة للقنوات
        @self.client.on(events.NewMessage(pattern=r'\.اذاعه_قنوات(?:\s+(.+))?$', outgoing=True))
        async def broadcast_channels(event):
            # الحصول على النص
            message_text = event.pattern_match.group(1)
            
            if not message_text and event.is_reply:
                reply_msg = await event.get_reply_message()
                message_text = reply_msg.text or reply_msg.caption or "رسالة بدون نص"
            
            if not message_text:
                await event.edit(
                    "**↢ خطا يجب كتابة النص أو الرد على رساله 💢**\n\n"
                    "**مثال 📊 :**\n"
                    "`.اذاعه_قنوات إعلان مهم لجميع القنوات`\n"
                    "أو استخدم الأمر بالرد على رسالة"
                )
                return
            
            # الحصول على القنوات
            channel_chats = await self.get_channel_chats()
            
            if not channel_chats:
                await event.edit("**↢ خطا لا توجد قنوات للإذاعة إليها!**")
                return
            
            await event.edit(f"🔄 **بدء الإذاعة للقنوات...**\nالعدد: {len(channel_chats)}")
            await self.broadcast_to_chats(channel_chats, message_text, event)
        
        # أمر الإذاعة للجميع
        @self.client.on(events.NewMessage(pattern=r'\.اذاعه_للكل(?:\s+(.+))?$', outgoing=True))
        async def broadcast_all(event):
            # الحصول على النص
            message_text = event.pattern_match.group(1)
            
            if not message_text and event.is_reply:
                reply_msg = await event.get_reply_message()
                message_text = reply_msg.text or reply_msg.caption or "رسالة بدون نص"
            
            if not message_text:
                await event.edit(
                    "**↢ خطا يجب كتابة النص أو الرد على رسالة 💢**\n\n"
                    "**مثال 📊 :**\n"
                    "`.اذاعه_للكل إعلان عام لجميع المحادثات`\n"
                    "أو استخدم الأمر بالرد على رسالة"
                )
                return
            
            # الحصول على جميع المحادثات مع تجنب التكرار
            private_chats = await self.get_private_chats()
            group_chats = await self.get_group_chats()
            channel_chats = await self.get_channel_chats()
            
            # إزالة التكرارات (في حالة المجموعات الكبيرة)
            all_chats = list(set(private_chats + group_chats + channel_chats))
            
            if not all_chats:
                await event.edit("**↢ لا توجد محادثات للإذاعة إليها 💢**")
                return
            
            await event.edit(
                f"**↢ بدء الإذاعة الشاملة ✅.**\n"
                f"للخاص 🕵️: {len(private_chats)}\n"
                f"المجموعات 👨‍👩‍👧‍👦: {len(group_chats)}\n"
                f"القنوات 📺: {len(channel_chats)}\n"
                f"المجموع 📊: {len(all_chats)}"
            )
            await self.broadcast_to_chats(all_chats, message_text, event)
        
        # أمر إيقاف الإذاعة
        @self.client.on(events.NewMessage(pattern=r'\.ايقاف_اذاعه$', outgoing=True))
        async def stop_broadcast(event):
            user_key = str(self.user_id)
            
            if user_key in broadcast_tasks and broadcast_tasks[user_key]:
                broadcast_tasks[user_key] = False
                await event.edit("***↢ تم إيقاف الإذاعة الحالية بنجاح ✅**")
            else:
                await event.edit("**↢ لا توجد إذاعة جارية لإيقافها 💢**")
        
        # أمر الأذكار
        @self.client.on(events.NewMessage(pattern=r'\.اذكار(?:\s+(\d+))?$', outgoing=True))
        async def azkar_command(event):
            interval_str = event.pattern_match.group(1)
            interval = int(interval_str) if interval_str else 60  # افتراضي 60 ثانية
            
            if interval < 10:
                await event.edit("**↢ الحد الأدنى للفترة الزمنية هو 10 ثواني 💢**")
                return
            
            if interval > 3600:
                await event.edit("**↢ الحد الأقصى للفترة الزمنية هو 3600 ثانية (ساعة) 💢**")
                return
            
            chat_id = event.chat_id
            user_key = f"{self.user_id}_{chat_id}"
            
            # إيقاف المهمة السابقة إن وجدت
            if user_key in azkar_tasks:
                old_task = azkar_tasks[user_key]
                if not old_task.done():
                    old_task.cancel()
                del azkar_tasks[user_key]
            
            # بدء مهمة جديدة
            task = asyncio.create_task(self.start_azkar_task(chat_id, interval))
            azkar_tasks[user_key] = task
            
            await event.edit(
                f"**↢ تم بدء إرسال الأذكار بنجاح 📿**\n\n"
                f"**الفترة الزمنية ⏰  :** {interval} ثانية\n"
                f"**للإيقاف :** `.تعطيل_الاذكار`\n\n 💢"
            )
        
        # أمر تعطيل الأذكار
        @self.client.on(events.NewMessage(pattern=r'\.تعطيل_الاذكار$', outgoing=True))
        async def disable_azkar(event):
            chat_id = event.chat_id
            user_key = f"{self.user_id}_{chat_id}"
            
            if user_key in azkar_tasks:
                task = azkar_tasks[user_key]
                if not task.done():
                    task.cancel()
                del azkar_tasks[user_key]
                await event.edit("**↢ تم تعطيل الأذكار في هذه المحادثة بنجاح** ✅")
            else:
                await event.edit("**↢ لا توجد أذكار مفعلة في هذه المحادثة 💢**")

# دالة لتهيئة الميزة
def init_feature(client, user_id: int, owner_name: str):
    """تهيئة ميزة الإذاعة والأذكار"""
    feature = BroadcastAzkarFeature(client, user_id, owner_name)
    feature.register_handlers()
    return feature
