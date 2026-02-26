#!/usr/bin/env python3
"""
ميزة الحالات الوهمية - م33
نظام الحالات الوهمية (Fake Actions) لإظهار حالات مختلفة في المحادثات
Author: Tepthon Source
"""

import asyncio
from telethon import events
from المميزات.handler_registry import safe_register_handler

# الحد الأقصى للمدة بالثواني (5 ساعات = 18000 ثانية)
MAX_DURATION = 18000

async def setup_handlers(client):
    """إعداد معالجات أوامر الحالات الوهمية"""
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.كتابة وهمية(?: (.+))?$', outgoing=True)
    async def fake_typing(event):
        """إظهار حالة الكتابة الوهمية"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.كتابة وهمية [الثواني]`\n**مثال:** `.كتابة وهمية 10`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة الكتابة
        async with event.client.action(event.chat_id, 'typing'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.تسجيل وهمي(?: (.+))?$', outgoing=True)
    async def fake_recording(event):
        """إظهار حالة التسجيل الصوتي الوهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.تسجيل وهمي [الثواني]`\n**مثال:** `.تسجيل وهمي 15`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة التسجيل الصوتي
        async with event.client.action(event.chat_id, 'record-audio'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.فيديو وهمي(?: (.+))?$', outgoing=True)
    async def fake_video(event):
        """إظهار حالة تسجيل فيديو وهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.فيديو وهمي [الثواني]`\n**مثال:** `.فيديو وهمي 20`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة تسجيل الفيديو
        async with event.client.action(event.chat_id, 'record-video'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.رفع صورة وهمي(?: (.+))?$', outgoing=True)
    async def fake_photo(event):
        """إظهار حالة رفع صورة وهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.رفع صورة وهمي [الثواني]`\n**مثال:** `.رفع صورة وهمي 10`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة رفع صورة
        async with event.client.action(event.chat_id, 'photo'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.رفع ملف وهمي(?: (.+))?$', outgoing=True)
    async def fake_document(event):
        """إظهار حالة رفع ملف وهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.رفع ملف وهمي [الثواني]`\n**مثال:** `.رفع ملف وهمي 12`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة رفع ملف
        async with event.client.action(event.chat_id, 'document'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.لعب وهمي(?: (.+))?$', outgoing=True)
    async def fake_game(event):
        """إظهار حالة لعب وهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.لعب وهمي [الثواني]`\n**مثال:** `.لعب وهمي 30`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة اللعب
        async with event.client.action(event.chat_id, 'game'):
            await asyncio.sleep(duration)
    
    @safe_register_handler(client, events.NewMessage, 'المميزات/م33.py', pattern=r'^\.موقع وهمي(?: (.+))?$', outgoing=True)
    async def fake_location(event):
        """إظهار حالة اختيار موقع وهمي"""
        duration_text = event.pattern_match.group(1)
        
        if not duration_text or not duration_text.isdigit():
            await event.edit("❌ **الاستخدام:** `.موقع وهمي [الثواني]`\n**مثال:** `.موقع وهمي 8`\n\n⏰ **الحد الأقصى:** 5 ساعات (18000 ثانية)")
            return
        
        duration = int(duration_text)
        if duration <= 0:
            await event.edit("❌ **المدة يجب أن تكون أكبر من صفر!**")
            return
        
        if duration > MAX_DURATION:
            await event.edit(f"❌ **الحد الأقصى للمدة هو 5 ساعات (18000 ثانية)!**\n\n⏰ **المدة المطلوبة:** {duration} ثانية")
            return
        
        await event.delete()
        
        # بدء حالة اختيار الموقع
        async with event.client.action(event.chat_id, 'location'):
            await asyncio.sleep(duration)
    
    print("✅ [م33] تم تحميل أوامر الحالات الوهمية بنجاح")
