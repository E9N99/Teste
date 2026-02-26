#!/usr/bin/env python3
"""
أوامر التسلية الإضافية
====================================
مجموعة أوامر ترفيهية وتسلية للمستخدمين

الأوامر:
- .شرطة - رسوم متحركة
- .دائرة - دوائر متحركة  
- .تنصيب - رسالة التنصيب
- .بشرة - ألوان البشرة
- .قرد - قرود متحركة
- .قياس - مواصفات السيرفر
- .يد - أيدي متحركة
- .العد_التنازلي - عد تنازلي
- .قتل - قتال متحرك (بالرد)
- .معاكسة - محادثة مضحكة
- .فاك - رسالة خاصة
- .المطور - معلومات المطورين
- .السورس - روابط السورس
- .زوجني - زواج عشوائي (بالرد أو عشوائي)
- .طلاق - طلاق (بالرد)
- .اضف_جهاتي - إضافة جهات المجموعة
- .تحميل - تحميل فيديوهات Instagram
"""

import asyncio
import random
import os
from telethon import events
from telethon.tl.functions.contacts import GetContactsRequest
from telethon.tl.functions.channels import InviteToChannelRequest

def init_feature(user_bot_instance):
    """تهيئة ميزة التسلية الإضافية"""
    client = user_bot_instance.ensure_client()
    user_id = user_bot_instance.user_id
    
    # ===== أمر .شرطة =====
    @client.on(events.NewMessage(pattern=r'\.شرطة$', outgoing=True))
    async def police_animation(event):
        """رسوم متحركة شرطة"""
        try:
            animation_chars = ["╹", "╻", "╹", "╻", "‎"]
            for i in range(20):
                await asyncio.sleep(0.3)
                await event.edit(animation_chars[i % 4])
        except Exception as e:
            print(f"❌ خطأ في .شرطة: {e}")
    
    # ===== أمر .دائرة =====
    @client.on(events.NewMessage(pattern=r'\.دائرة$', outgoing=True))
    async def circle_animation(event):
        """دوائر متحركة"""
        try:
            await event.edit("دائرة...")
            animation_chars = ["⚫", "⬤", "●", "∘", "‎"]
            for i in range(20):
                await asyncio.sleep(0.3)
                await event.edit(animation_chars[i % 4])
        except Exception as e:
            print(f"❌ خطأ في .دائرة: {e}")
    
    # ===== أمر .تنصيب =====
    @client.on(events.NewMessage(pattern=r'\.تنصيب$', outgoing=True))
    async def installation_animation(event):
        """رسالة التنصيب المتحركة"""
        try:
            animation_chars = [
                "😁",
                "😧",
                "😡",
                "😢",
                "‎**تنصيب سورس تيبثون**",
                "??",
                "😧",
                "😡",
                "😢",
                "__**[قناه تنصيب حسابات تيليثون - ✅]**__(t.me/Tepthon)",
            ]
            for i in range(20):
                await asyncio.sleep(1)
                await event.edit(animation_chars[i % 10])
        except Exception as e:
            print(f"❌ خطأ في .تنصيب: {e}")
    
    # ===== أمر .بشرة =====
    @client.on(events.NewMessage(pattern=r'\.بشرة$', outgoing=True))
    async def skin_animation(event):
        """ألوان البشرة المتحركة"""
        try:
            await event.edit("جميع ألوان البشره يرحقلبي - ❤.")
            animation_chars = ["😁🏿", "😁🏾", "😁🏽", "😁🏼", "‎😁", "**#بباي....**"]
            for i in range(12):
                await asyncio.sleep(2)
                await event.edit(animation_chars[i % 6])
        except Exception as e:
            print(f"❌ خطأ في .بشرة: {e}")
    
    # ===== أمر .قرد =====
    @client.on(events.NewMessage(pattern=r'\.قرد$', outgoing=True))
    async def monkey_animation(event):
        """قرود متحركة"""
        try:
            await event.edit("خد قرود يرحقلبي 🤗😂")
            animation_chars = ["🐵", "🙉", "🙈", "🙊", "🖕‎🐵🖕", "**بباي...**"]
            for i in range(12):
                await asyncio.sleep(2)
                await event.edit(animation_chars[i % 6])
        except Exception as e:
            print(f"❌ خطأ في .قرد: {e}")
    
    # ===== أمر .قياس =====
    @client.on(events.NewMessage(pattern=r'\.قياس$', outgoing=True))
    async def server_specs_animation(event):
        """عرض مواصفات السيرفر الوهمية"""
        try:
            await event.edit("Power On......")
            animation_chars = [
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 10%\n\n    ●○○○○○○○○○\n\n    **🔹cpu core**\n\n        **🔹core_الاستخدام:** 5.9%\n        **🔹current_freq:** 2500.09MHz\n        |██████████▉  |\n       \n**=>>>   RAM   <<<=**\n\n    **🔹free:** 8.13GB\n    **🔹used:** 33.77GB\n    **🔹total:** 60.0GB\n    \n    ●●●●●●●○○○\n\n\n**=>>>   DISK   <<<=**\n\n   **🔹free:** 224.12GB\n    **🔹used:** 131.84GB\n    **🔹total:** 375.02GB\n    **🔹الاستخدام:** 37.0%",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 30%\n\n    ●●●○○○○○○○\n\n    **🔹cpu core**\n\n        **🔹core_الاستخدام:** 20.4%\n        **🔹current_freq:** 2500.09MHz\n        |██████████▉  |\n       \n**=>>>   RAM   <<<=**\n\n    **🔹free:** 7.18GB\n    **🔹used:** 28.26GB\n    **🔹total:** 60.0GB\n    \n    ●●●●●●●●●●",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 60%\n\n    ●●●●●●○○○○\n\n    **🔹cpu core**\n\n        **🔹core_الاستخدام:** 60.9%\n        **🔹current_freq:** 2500.09MHz\n        |██████████▉  |\n       \n**=>>>   RAM   <<<=**\n\n    **🔹free:** 6.52GB\n    **🔹used:** 35.78GB\n    **🔹total:** 60.0GB",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 100%\n\n    ●●●●●●●●●●\n\n    **🔹cpu core**\n\n        **🔹core_الاستخدام:** 100.0%\n        **🔹current_freq:** 2500.09MHz\n        |██████████▉  |\n       \n**=>>>   RAM   <<<=**\n\n    **🔹free:** 9.81GB\n    **🔹used:** 30.11GB\n    **🔹total:** 60.0GB",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 70%\n\n    ●●●●●●●○○○\n\n    **🔹cpu core**\n\n        **🔹core_الاستخدام:** 80.4%\n        **🔹current_freq:** 2500.09MHz\n        |██████████▉  |\n       \n**=>>>   RAM   <<<=**\n\n    **🔹free:** 5.76GB\n    **🔹used:** 29.35GB\n    **🔹total:** 60.0GB",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 60%\n\n    ●●●●●●○○○○",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 30%\n\n    ●●●○○○○○○○",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 10%\n\n    ●○○○○○○○○○",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 100%\n\n    ●●●●●●●●●●",
                "**===================**\n      **Server Details**  \n**===================**\n\n\n**=>>>   CPU   <<<=**\n\n    **🔹current_freq:** 2500.09MHz\n    **🔹total_الاستخدام:** 70%\n\n    ●●●●●●●○○○",
            ]
            for i in range(10):
                await asyncio.sleep(2)
                await event.edit(animation_chars[i % 10])
        except Exception as e:
            print(f"❌ خطأ في .قياس: {e}")
    
    # ===== أمر .يد =====
    @client.on(events.NewMessage(pattern=r'\.يد$', outgoing=True))
    async def hand_animation(event):
        """أيدي متحركة"""
        try:
            animation_chars = [
                "👈", "👉", "☝️", "👆", "🖕",
                "👇", "✌️", "🤞", "🖖", "🤘",
                "🤙", "🖐️", "👌",
            ]
            for i in range(13):
                await asyncio.sleep(1)
                await event.edit(animation_chars[i % 13])
        except Exception as e:
            print(f"❌ خطأ في .يد: {e}")
    
    # ===== أمر .العد_التنازلي =====
    @client.on(events.NewMessage(pattern=r'\.العد_التنازلي$', outgoing=True))
    async def countdown_animation(event):
        """عد تنازلي"""
        try:
            animation_chars = [
                "🔟", "9️⃣", "8️⃣", "7️⃣", "6️⃣", "5️⃣",
                "4️⃣", "3️⃣", "2️⃣", "1️⃣", "0️⃣", "🆘",
            ]
            for i in range(12):
                await asyncio.sleep(1)
                await event.edit(animation_chars[i % 12])
        except Exception as e:
            print(f"❌ خطأ في .العد_التنازلي: {e}")
    
    # ===== أمر .قتل =====
    @client.on(events.NewMessage(pattern=r'\.قتل$', outgoing=True))
    async def kill_animation(event):
        """قتال متحرك"""
        try:
            me = await client.get_me()
            my_name = me.first_name or "المقاتل"
            
            target_name = "مات"
            if event.is_reply:
                reply_msg = await event.get_reply_message()
                target = await reply_msg.get_sender()
                target_name = target.first_name or "المستهدف"
            
            await event.edit(f"**استعد ايها القائد **__{my_name}....")
            animation_chars = [
                "Ｆｉｉｉｉｉｒｅ",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n <,︻╦╤─ ҉ - \n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n  <,︻╦╤─ ҉ - -\n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n <,︻╦╤─ ҉ - - -\n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n<,︻╦╤─ ҉ - -\n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n <,︻╦╤─ ҉ - \n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}         \n\n_/﹋\\_\n (҂`_´)\n  <,︻╦╤─ ҉ - -\n _/﹋\\_\n",
                f"__**المقاتل **__{my_name}          \n\n_/﹋\\_\n (҂`_´)\n <,︻╦╤─ ҉ - - - {target_name}\n _/﹋\\_\n",
            ]
            for i in range(8):
                await asyncio.sleep(0.7)
                await event.edit(animation_chars[i % 8])
        except Exception as e:
            print(f"❌ خطأ في .قتل: {e}")
    
    # ===== أمر .معاكسة =====
    @client.on(events.NewMessage(pattern=r'\.معاكسة$', outgoing=True))
    async def flirt_animation(event):
        """محادثة معاكسة مضحكة"""
        try:
            me = await client.get_me()
            my_name = me.first_name or "المستخدم"
            
            await event.edit(f"**جآري المعاكسه يا **__{my_name}....")
            animation_chars = [
                "Ｆｉｉｉｉｉｒｅ",
                "👁👁\n  👱🏻‍♂️  =====>اي يا مزه عمله اي ؟",
                "👁👁\n  👱🏻‍♀️  =====> انا تمام",
                "👁👁\n  👱🏻‍♂️  =====> اي القمر ده🤤",
                "👁👁\n  👱🏻‍♀️  =====> اي مالك",
                "👁👁\n  👱🏻‍♂️  =====> مستغرب جمالك 🤤",
                "👁👁\n  👱🏻‍♀️  =====> بسسس ",
                "👁👁\n  👱🏻‍♂️  =====> متت 😹",
                "👁👁\n  👱🏻‍♀️  =====> لا تضحك",
                "👁👁\n  👱🏻‍♂️  =====> والله مستغرب بس 😹🤤",
                "👁👁\n  👱🏻‍♀️  =====> بس لتضحك😭😒",
                "👁👁\n  👱🏻‍♂️  =====> مححح🤤",
                "👁👁\n  👱🏻‍♀️  =====> متبوصش بس",
                "👁👁\n  👱🏻‍♂️  =====> دولي",
                "👁👁\n  👱🏻‍♂️  =====> ماشي بايي",
            ]
            for i in range(15):
                await asyncio.sleep(0.7)
                await event.edit(animation_chars[i % 15])
        except Exception as e:
            print(f"❌ خطأ في .معاكسة: {e}")
    
    # ===== أمر .فاك =====
    @client.on(events.NewMessage(pattern=r'\.فاك$', outgoing=True))
    async def fuck_you_animation(event):
        """عرض Fuck You بأشكال مختلفة"""
        try:
            animation_chars = [
                "𝐅𝐮𝐜𝐤 𝐘𝐨𝐮",
                "𝔽𝕦𝕔𝕜 𝕐𝕠𝕦",
                "🄵🅄🄲🄺 🅈🄾🅄",
                "F͟u͟c͟k͟ Y͟o͟u͟",
                "🅕🅤🅒🅚 🅨🅞🅤",
                "ℱ𝓊𝒸𝓀 𝒴𝑜𝓊",
                "𝙵𝚞𝚌𝚔 𝚈𝚘𝚞",
                "F̶u̶c̶k̶ Y̶o̶u̶",
                "𝗙𝘂𝗰𝗸 𝗬𝗼𝘂",
                "Ｆｕｃｋ Ｙｏｕ",
                "🖕 FUCK YOU 🖕",
                "**🚫 FUCK YOU 🚫**",
            ]
            for i in range(24):
                await asyncio.sleep(0.8)
                await event.edit(animation_chars[i % 12])
        except Exception as e:
            print(f"❌ خطأ في .فاك: {e}")
    
    # ===== أمر .المطور =====
    @client.on(events.NewMessage(pattern=r'\.المطور$', outgoing=True))
    async def developer_info(event):
        """عرض معلومات المطورين"""
        try:
            text = """قـائمه مطـورين تيبثون 👨🏻‍💻

- حمد @A_S_Q ✓
- احـمد @dev_mido ✓

[قناه تنصيب حسابات تيليثون - ✅](t.me/Tepthon)"""
            await event.edit(text)
        except Exception as e:
            print(f"❌ خطأ في .المطور: {e}")
    
    # ===== أمر .السورس =====
    @client.on(events.NewMessage(pattern=r'\.السورس$', outgoing=True))
    async def source_info(event):
        """عرض روابط السورس"""
        try:
            text = """جروب الدعم • @TepthonHelp
قناه السورس • @Tepthon"""
            await event.edit(text)
        except Exception as e:
            print(f"❌ خطأ في .السورس: {e}")
    
    # ===== أمر .زوجني =====
    @client.on(events.NewMessage(pattern=r'\.زوجني$', outgoing=True))
    async def marry_command(event):
        """زواج عشوائي أو محدد"""
        try:
            target_name = None
            target_id = None
            
            # إذا كان رد على رسالة
            if event.is_reply:
                reply_msg = await event.get_reply_message()
                target = await reply_msg.get_sender()
                target_name = target.first_name or "مستخدم"
                target_id = target.id
            # إذا كان في مجموعة، اختر عشوائياً
            elif event.is_group:
                await event.edit("⏳ جاري اختيار شخص عشوائي...")
                participants = []
                async for user in client.iter_participants(event.chat_id, limit=100):
                    if not user.bot and user.id != user_id:
                        participants.append(user)
                
                if participants:
                    target = random.choice(participants)
                    target_name = target.first_name or "مستخدم"
                    target_id = target.id
                else:
                    await event.edit("❌ لا يوجد أعضاء متاحين للاختيار")
                    return
            else:
                await event.edit("❌ استخدم الأمر بالرد على شخص أو في مجموعة")
                return
            
            # إرسال رسالة الزواج
            text = f"""⇍ تم زواجك من العسل 🥺🩷 
العسل : [{target_name}](tg://user?id={target_id})"""
            
            # إرسال GIF الزواج
            gif_path = "attached_assets/جواز_1761184059349.gif"
            if os.path.exists(gif_path):
                await client.send_file(
                    event.chat_id,
                    gif_path,
                    caption=text
                )
                await event.delete()
            else:
                await event.edit(text)
        except Exception as e:
            await event.edit(f"❌ خطأ في الزواج: `{str(e)}`")
            print(f"❌ خطأ في .زوجني: {e}")
    
    # ===== أمر .طلاق =====
    @client.on(events.NewMessage(pattern=r'\.طلاق$', outgoing=True))
    async def divorce_command(event):
        """طلاق بالرد على المستخدم"""
        try:
            if not event.is_reply:
                await event.edit("❌ **استخدم الأمر بالرد على رسالة الشخص المراد طلاقه**")
                return
            
            reply_msg = await event.get_reply_message()
            target = await reply_msg.get_sender()
            target_name = target.first_name or "مستخدم"
            
            # إرسال رسالة الطلاق
            text = f"""⇍تم اتمام عملية الطلاق بنجاح الان انت سجل بائس 💔😸

تم طلاق [{target_name}](tg://user?id={target.id})"""
            
            # إرسال GIF الطلاق
            gif_path = "attached_assets/طلاق_1761184058077.gif"
            if os.path.exists(gif_path):
                await client.send_file(
                    event.chat_id,
                    gif_path,
                    caption=text
                )
                await event.delete()
            else:
                await event.edit(text)
        except Exception as e:
            await event.edit(f"❌ خطأ في الطلاق: `{str(e)}`")
            print(f"❌ خطأ في .طلاق: {e}")
    
    # ===== أمر .اضف_جهاتي =====
    @client.on(events.NewMessage(pattern=r'\.اضف_جهاتي$', outgoing=True))
    async def add_contacts_command(event):
        """إضافة جهات المستخدم للمجموعة"""
        try:
            if not event.is_group:
                await event.edit("❌ **هذا الأمر يعمل فقط في المجموعات**")
                return
            
            await event.edit("⏳ **جاري الحصول على جهاتك وإضافتهم للمجموعة...**")
            
            # الحصول على جهات المستخدم
            result = await client(GetContactsRequest(hash=0))
            contacts = result.users
            
            if not contacts:
                await event.edit("❌ **لا توجد جهات في حسابك**")
                return
            
            # إضافة الجهات للمجموعة
            added_count = 0
            failed_count = 0
            
            for contact in contacts:
                try:
                    await client(InviteToChannelRequest(
                        event.chat_id,
                        [contact]
                    ))
                    added_count += 1
                    await asyncio.sleep(2)  # تأخير لتجنب الحظر
                except Exception as add_error:
                    failed_count += 1
                    print(f"⚠️ فشل إضافة {contact.first_name}: {add_error}")
            
            await event.edit(f"""✅ **تم الانتهاء من الإضافة!**

👥 **المضافين:** {added_count}
❌ **الفاشلين:** {failed_count}
📊 **الإجمالي:** {len(contacts)}""")
            
        except Exception as e:
            await event.edit(f"❌ **خطأ في إضافة الجهات:**\n`{str(e)}`")
            print(f"❌ خطأ في .اضف_جهاتي: {e}")
    
    # ===== أمر .تحميل (Instagram Downloader) =====
    @client.on(events.NewMessage(pattern=r'\.تحميل (.+)', outgoing=True))
    async def download_instagram(event):
        """تحميل فيديوهات Instagram عبر بوت Yi1"""
        try:
            url = event.pattern_match.group(1).strip()
            
            if not url:
                await event.edit("❌ **الاستخدام:** `.تحميل [رابط]`")
                return
            
            await event.edit("⏳ **جاري إرسال الرابط للبوت...**")
            
            # إرسال الرابط لبوت Yi1
            bot_username = "Yi1bot"
            async with client.conversation(bot_username) as conv:
                # إرسال الرابط
                await conv.send_message(url)
                
                # انتظار الرد (أقصى 60 ثانية)
                try:
                    response = await conv.get_response(timeout=60)
                    
                    # إذا كان الرد فيديو، أعد توجيهه
                    if response.video or response.file:
                        await event.edit("✅ **تم الاستلام! جاري إعادة التوجيه...**")
                        await client.send_file(
                            event.chat_id,
                            response.media,
                            caption="✅ **تم التحميل بنجاح**"
                        )
                        await event.delete()
                    else:
                        await event.edit(f"ℹ️ **رد البوت:**\n{response.text}")
                
                except asyncio.TimeoutError:
                    await event.edit("❌ **انتهت مهلة الانتظار. حاول مرة أخرى.**")
                
        except Exception as e:
            await event.edit(f"❌ **خطأ في التحميل:**\n`{str(e)}`")
            print(f"❌ خطأ في .تحميل: {e}")
    
    print("✅ تم تحميل أوامر التسلية الإضافية بنجاح!")
