import contextlib
from asyncio import sleep

from telethon import events, functions, types
from telethon.errors import ChatAdminRequiredError, UserAdminInvalidError
from telethon.errors.rpcerrorlist import UserAdminInvalidError
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ChatBannedRights

from sql_handler import load_data, save_data, is_postgres_active as is_mongodb_active

# اسم collection في MongoDB
LOCKS_DATA_COLLECTION = 'locks_data'

ANTI_DDDD_JMTHON_MODE = ChatBannedRights(
    until_date=None,
    view_messages=None,
    send_media=True,
    send_stickers=True,
    send_gifs=True,
)

def load_locks_data():
    """تحميل بيانات الأقفال من MongoDB"""
    try:
        return load_data(LOCKS_DATA_COLLECTION, {})
    except Exception as e:
        print(f"❌ خطأ في تحميل بيانات الأقفال: {e}")
        return {}

def save_locks_data(data):
    """حفظ بيانات الأقفال في MongoDB"""
    try:
        return save_data(LOCKS_DATA_COLLECTION, data)
    except Exception as e:
        print(f"❌ خطأ في حفظ بيانات الأقفال: {e}")
        return False

def update_lock(chat_id, lock_type, status, user_id):
    """تحديث حالة القفل للمجموعة - معزول لكل مستخدم"""
    data = load_locks_data()
    key = f"{user_id}_{chat_id}"
    if key not in data:
        data[key] = {}
    data[key][lock_type] = status
    save_locks_data(data)

def is_locked(chat_id, lock_type, user_id):
    """فحص حالة القفل للمجموعة - معزول لكل مستخدم"""
    data = load_locks_data()
    key = f"{user_id}_{chat_id}"
    return data.get(key, {}).get(lock_type, False)

def get_locks(chat_id, user_id):
    """الحصول على جميع الأقفال للمجموعة - معزول لكل مستخدم"""
    data = load_locks_data()
    key = f"{user_id}_{chat_id}"
    group_data = data.get(key, {})

    class LockData:
        def __init__(self, data):
            self.bots = data.get('bots', False)
            self.button = data.get('button', False)
            self.location = data.get('location', False)
            self.egame = data.get('egame', False)
            self.contact = data.get('contact', False)
            self.forward = data.get('forward', False)
            self.game = data.get('game', False)
            self.inline = data.get('inline', False)
            self.rtl = data.get('rtl', False)
            self.url = data.get('url', False)
            self.video = data.get('video', False)
            self.sticker = data.get('sticker', False)
            self.voice = data.get('voice', False)

    return LockData(group_data) if group_data else None

async def is_admin(event, user):
    """فحص صلاحيات المشرف"""
    try:
        sed = await event.client.get_permissions(event.chat_id, user)
        if sed.is_admin:
            is_mod = True
        else:
            is_mod = False
    except Exception as e:
            # تجاهل أخطاء الصلاحيات والـ Entity وعدم إظهارها في السجل
            error_msg = str(e).lower()
            if ("chat admin privileges" not in error_msg and 
                "admin" not in error_msg and 
                "permission" not in error_msg and
                "could not find the input entity" not in error_msg and
                "peeruser" not in error_msg):
                print(f"⚠️ خطأ غير متوقع في فحص المجموعة: {e}")
            # في حالة أي خطأ، نسمح بالمرور بدون فحص
            is_mod = False
    return is_mod

def init_feature(client, owner_id, owner_name):
    """تهيئة ميزة حماية الكروب"""

    print(f"✅ تم تحميل ميزة حماية الكروب للمستخدم {owner_name}")

    @client.on(events.NewMessage(pattern=r'\.قفل (.+)', outgoing=True))
    async def lock_command(event):
        """أمر قفل العناصر"""
        if not event.is_group:
            return await event.edit("**• يستخدم الامر في المجموعات فقط**")

        input_str = event.pattern_match.group(1)
        chat_id = event.chat_id

        # فحص صلاحيات المستخدم المرسل
        try:
            permissions = await event.client.get_permissions(event.chat_id, event.sender_id)
            if not permissions.is_admin:
                # لا ترسل أي رد للمستخدمين غير المشرفين
                return
        except Exception as e:
            # تجاهل أخطاء الصلاحيات والـ Entity وعدم إظهارها في السجل
            error_msg = str(e).lower()
            if ("chat admin privileges" not in error_msg and 
                "admin" not in error_msg and 
                "permission" not in error_msg and
                "could not find the input entity" not in error_msg and
                "peeruser" not in error_msg):
                print(f"⚠️ خطأ غير متوقع في فحص المجموعة: {e}")
            # في حالة أي خطأ، نسمح بالمرور بدون فحص
            return

        if input_str == "البوتات":
            update_lock(chat_id, "bots", True, owner_id)
            return await event.edit("**• تم قفل البوتات بنجاح ✅**\n\n**• خاصية الطرد والتحذير**")
        elif input_str == "المعرفات":
            update_lock(chat_id, "button", True, owner_id)
            return await event.edit("**• تم قفل المعرفات بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str == "الدخول":
            update_lock(chat_id, "location", True, owner_id)
            return await event.edit("**• تم قفل الدخول بنجاح ✅**\n\n**• خاصية الطرد والتحذير**")
        elif input_str in ["الفارسيه", "الفارسية"]:
            update_lock(chat_id, "egame", True, owner_id)
            return await event.edit("**• تم قفل الفارسية بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str in ["الاضافه", "الاضافة"]:
            update_lock(chat_id, "contact", True, owner_id)
            return await event.edit("**• تم قفل الاضافة بنجاح ✅**\n\n**• خاصية الطرد والتحذير**")
        elif input_str == "التوجيه":
            update_lock(chat_id, "forward", True, owner_id)
            return await event.edit("**• تم قفل التوجيه بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str == "الميديا":
            update_lock(chat_id, "game", True, owner_id)
            return await event.edit("**• تم قفل الميديا بنجاح ✅**\n\n**• خاصية المسح بالتقييد والتحذير**")
        elif input_str == "الانلاين":
            update_lock(chat_id, "inline", True, owner_id)
            return await event.edit("**• تم قفل الانلاين بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str in ["الفشار", "السب"]:
            update_lock(chat_id, "rtl", True, owner_id)
            return await event.edit("**• تم قفل الفشار بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str == "الروابط":
            update_lock(chat_id, "url", True, owner_id)
            return await event.edit("**• تم قفل الروابط بنجاح ✅**\n\n**• خاصية المسح والتحذير**")
        elif input_str == "الكل":
            for lock_type in ["bots", "game", "forward", "egame", "rtl", "url", "contact", "location", "button", "inline", "video", "sticker", "voice"]:
                update_lock(chat_id, lock_type, True, owner_id)
            return await event.edit("**• تم قفل الكل بنجاح ✅**\n\n**• خاصية المسح - الطرد - التقييد - التحذير**")
        else:
            return await event.edit(f"**• عذراً لايوجد امر ب اسم :** `{input_str}`")

    @client.on(events.NewMessage(pattern=r'\.فتح (.+)', outgoing=True))
    async def unlock_command(event):
        """أمر فتح العناصر"""
        if not event.is_group:
            return await event.edit("**• يستخدم الامر في المجموعات فقط**")

        if event.text[1:].startswith("فتح تعديل الميديا"):
            return

        input_str = event.pattern_match.group(1)
        chat_id = event.chat_id

        # فحص صلاحيات المستخدم المرسل
        try:
            permissions = await event.client.get_permissions(event.chat_id, event.sender_id)
            if not permissions.is_admin:
                # لا ترسل أي رد للمستخدمين غير المشرفين
                return
        except Exception as e:
            # تجاهل أخطاء الصلاحيات والـ Entity وعدم إظهارها في السجل
            error_msg = str(e).lower()
            if ("chat admin privileges" not in error_msg and 
                "admin" not in error_msg and 
                "permission" not in error_msg and
                "could not find the input entity" not in error_msg and
                "peeruser" not in error_msg):
                print(f"⚠️ خطأ غير متوقع في فحص المجموعة: {e}")
            # في حالة أي خطأ، نسمح بالمرور بدون فحص
            return

        if input_str == "البوتات":
            update_lock(chat_id, "bots", False, owner_id)
            return await event.edit("**• تم فتح** البوتات **بنجاح ✅**")
        elif input_str == "الدخول":
            update_lock(chat_id, "location", False, owner_id)
            return await event.edit("**• تم فتح** الدخول **بنجاح ✅**")
        elif input_str in ["الاضافه", "الاضافة"]:
            update_lock(chat_id, "contact", False, owner_id)
            return await event.edit("**• تم فتح** الاضافة **بنجاح ✅**")
        elif input_str == "التوجيه":
            update_lock(chat_id, "forward", False, owner_id)
            return await event.edit("**• تم فتح** التوجيه **بنجاح ✅**")
        elif input_str in ["الفارسيه", "الفارسية"]:
            update_lock(chat_id, "egame", False, owner_id)
            return await event.edit("**• تم فتح** الفارسية **بنجاح ✅**")
        elif input_str in ["الفشار", "السب"]:
            update_lock(chat_id, "rtl", False, owner_id)
            return await event.edit("**• تم فتح** السب والفشار **بنجاح ✅**")
        elif input_str == "الروابط":
            update_lock(chat_id, "url", False, owner_id)
            return await event.edit("**• تم فتح** الروابط **بنجاح ✅**")
        elif input_str == "الميديا":
            update_lock(chat_id, "game", False, owner_id)
            return await event.edit("**• تم فتح** الميديا **بنجاح ✅**")
        elif input_str == "المعرفات":
            update_lock(chat_id, "button", False, owner_id)
            return await event.edit("**• تم فتح** المعرفات **بنجاح ✅**")
        elif input_str == "الانلاين":
            update_lock(chat_id, "inline", False, owner_id)
            return await event.edit("**• تم فتح** الانلاين **بنجاح ✅**")
        elif input_str == "الكل":
            for lock_type in ["bots", "game", "forward", "egame", "rtl", "url", "contact", "location", "button", "inline", "video", "sticker", "voice"]:
                update_lock(chat_id, lock_type, False, owner_id)
            return await event.edit("**• تم فتح** الكل **بنجاح ✅**")
        else:
            return await event.edit(f"**• عذراً لايوجد امر ب اسم :** `{input_str}`")

    @client.on(events.NewMessage(pattern=r'\.الاعدادات$', outgoing=True))
    async def settings_command(event):
        """عرض إعدادات الحماية"""
        if not event.is_group:
            return

        current_locks = get_locks(event.chat_id, owner_id)
        if not current_locks:
            res = "**• اعدادات اوامر الحماية في المجموعة:**"
        else:
            res = "**• اعدادات اوامر الحماية في المجموعة:**\n"
            ubots = "❌" if current_locks.bots else "✅"
            uegame = "❌" if current_locks.egame else "✅"
            urtl = "❌" if current_locks.rtl else "✅"
            uforward = "❌" if current_locks.forward else "✅"
            ubutton = "❌" if current_locks.button else "✅"
            uurl = "❌" if current_locks.url else "✅"
            ugame = "❌" if current_locks.game else "✅"
            ulocation = "❌" if current_locks.location else "✅"
            ucontact = "❌" if current_locks.contact else "✅"
            uinline = "❌" if current_locks.inline else "✅"

            res += f"**• البوتات:** {ubots}\n"
            res += f"**• الدخول:** {ulocation}\n"
            res += f"**• الاضافه:** {ucontact}\n"
            res += f"**• التوجيه:** {uforward}\n"
            res += f"**• الميديا:** {ugame}\n"
            res += f"**• المعرفات:** {ubutton}\n"
            res += f"**• الفارسية:** {uegame}\n"
            res += f"**• الفشار:** {urtl}\n"
            res += f"**• الروابط:** {uurl}\n"
            res += f"**• الانلاين:** {uinline}\n"

        await event.edit(res)

    @client.on(events.NewMessage(incoming=True))
    async def check_incoming_messages(event):
        """فحص الرسائل الواردة وتطبيق الحماية"""
        if not event.is_group:
            return

        if event.is_group:
            chat = await event.get_chat()
            admin = chat.admin_rights
            creator = chat.creator
            if not admin and not creator:
                return

        devs = (owner_id,)  # استخدام معرف المالك
        user_id = event.sender_id
        bad = event.message.text or ""
        chat_id = event.chat_id

        # فحص الكلمات السيئة
        if is_locked(chat_id, "rtl", owner_id) and any(word in bad for word in [
            "خرا", "كسها", "كسمك", "كسختك", "عيري", "كسخالتك", "خرا بالله", "عير بالله", 
            "كسخواتكم", "اختك", "بڪسسخخت", "كحاب", "مناويج", "كحبه", " كواد ", "كواده", 
            "تبياته", "تبياتة", "فرخ", "كحبة", "فروخ", "طيز", "آإيري", "اختج", "سالب", 
            "موجب", "فحل", "كسي", "كسك", "كسج", "مكوم", "نيج", "نتنايج", "مقاطع", "ديوث", 
            "دياث", "اديث", "محارم", "سكس", "مصي", "اعرب", "أعرب", "قحب", "قحاب", "عراب", 
            "مكود", "عربك", "مخنث", "مخنوث", "فتال", "زاني", "زنا", "لقيط", "بنات شوارع", 
            "بنت شوارع", "نيك", "منيوك", "منيوج", "نايك", "قواد", "زب", "اير", "ممحو", 
            "بنت شارع", " است ", "اسات", "زوب", "عيير", "املس", "مربرب", " خول ", "عرص", 
            "اهلاتك", "جلخ", "ورع", "شرمو", "فرك", "رهط"
        ]):
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**• يمنع السب واستخدام الالفاظ البذيئه**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "rtl", False, owner_id)

        # فحص الميديا
        if is_locked(chat_id, "game", owner_id) and event.message.media:
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يُمنع ارسال الوسائط لـ هذه المجموعة •**\n\n**• تم تقييدك تلقائياً من ارسال الوسائط**")
                    await client(EditBannedRequest(event.chat_id, event.sender_id, ANTI_DDDD_JMTHON_MODE))
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "game", False, owner_id)

        # فحص التوجيه
        if is_locked(chat_id, "forward", owner_id) and event.fwd_from:
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يمنع التوجيه لهذه المجموعة**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "forward", False, owner_id)

        # فحص المعرفات
        if is_locked(chat_id, "button", owner_id) and "@" in bad:
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يمنع إرسال المعرفات ل هذه المجموعة**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "button", False, owner_id)

        # فحص الفارسية
        if is_locked(chat_id, "egame", owner_id) and any(word in bad for word in [
            "فارسى", "خوببی", "میخوام", "کی", "پی", "گ", "خسته", "صكص", "راحتی", "بیام", 
            "بپوشم", "گرمه", "چ", "چه", "ڬ", "ٺ", "ڿ", "ڇ", "ڀ", "ڎ", "ݫ", "ژ", "ڟ", 
            "۴", "زدن", "دخترا", "كسى", "مک", "خالى", "ݜ", "ڸ", "پ", "بند", "عزيزم", 
            "برادر", "باشى", "ميخوام", "خوبى", "ميدم", "كى اومدى", "خوابيدين"
        ]):
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يُمنع الكلام الفارسي في هذه المجموعة**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "egame", False, owner_id)

        # فحص الروابط
        if is_locked(chat_id, "url", owner_id) and "http" in bad:
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يُمنع ارسال الروابط لهذه المجموعة**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "url", False, owner_id)

        # فحص الانلاين
        if is_locked(chat_id, "inline", owner_id) and event.message.via_bot:
            if user_id == owner_id or await is_admin(event, user_id) or user_id in devs:
                return
            else:
                try:
                    await event.delete()
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={user_id})\n**يُمنع استخدام الانلاين في هذه المجموعة**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(chat_id, "inline", False, owner_id)

    @client.on(events.ChatAction())
    async def handle_chat_actions(event):
        """معالجة أحداث المجموعة"""
        if not event.is_group:
            return

        chat = await event.get_chat()
        admin = chat.admin_rights
        creator = chat.creator
        if not admin and not creator:
            return

        devs = (owner_id,)

        # حماية من إضافة الأعضاء
        if is_locked(event.chat_id, "contact", owner_id) and event.user_added:
            jasem = event.action_message.sender_id
            jmthon = await event.client.get_permissions(event.chat_id, jasem)
            rights = types.ChatBannedRights(until_date=None, view_messages=True)
            added_users = event.action_message.action.users

            for user_id in added_users:
                user_obj = await event.client.get_entity(user_id)
                if jasem == owner_id or jmthon.is_admin or jasem in devs:
                    return
                else:
                    try:
                        await client(functions.channels.EditBannedRequest(event.chat_id, user_obj, rights))
                        await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={jasem})\n**يُمنع اضافة الاعضاء ل هذه المجموعة •**\n\n**• تم حظر العضو المضاف .. بنجاح 🛂**")
                    except Exception as e:
                        await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                        update_lock(event.chat_id, "contact", False, owner_id)
                        break

        # حماية من دخول أعضاء جدد
        if is_locked(event.chat_id, "location", owner_id) and event.user_joined:
            thejmthon = await event.client.get_entity(event.user_id)
            rights = types.ChatBannedRights(until_date=None, view_messages=True)

            if thejmthon.id in devs or thejmthon.id == owner_id:
                return
            else:
                try:
                    await client(functions.channels.EditBannedRequest(event.chat_id, thejmthon.id, rights))
                    await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={thejmthon.id})\n**يُمنع الانضمام لـ هذه المجموعة •**\n\n**• تم حظرك .. بنجاح 🛂**")
                except Exception as e:
                    await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                    update_lock(event.chat_id, "location", False, owner_id)

        # حماية من البوتات
        if is_locked(event.chat_id, "bots", owner_id) and event.user_added:
            jasem = event.action_message.sender_id
            rights = types.ChatBannedRights(until_date=None, view_messages=True)
            added_users = event.action_message.action.users

            for user_id in added_users:
                user_obj = await event.client.get_entity(user_id)
                if user_obj.bot:
                    if jasem == owner_id or jasem in devs:
                        return
                    else:
                        try:
                            await client(functions.channels.EditBannedRequest(event.chat_id, user_obj, rights))
                            await event.respond(f"**• عذراً** [عزيزي ⚠️](tg://user?id={jasem})\n**يُمنع اضافة البوتات ل هذه المجموعة**")
                        except Exception as e:
                            await event.respond(f"**• يجب أن امتلك صلاحيات الاشراف هنا** \n`{str(e)}`")
                            update_lock(event.chat_id, "bots", False, owner_id)
                            break

    @client.on(events.NewMessage(pattern=r'\.البوتات ?(.*)$', outgoing=True))
    async def bots_command(event):
        """أمر البحث عن البوتات وطردها"""
        if not event.is_group:
            return

        con = event.pattern_match.group(1).lower()
        del_u = 0
        del_status = "**• مجموعتك/قناتك في أمان ✅ لاتوجد بوتات في هذه المجموعة**"

        if con != "طرد":
            event_msg = await event.edit("**• جاري البحث عن بوتات في هذه المجموعة**")
            async for user in client.iter_participants(event.chat_id):
                if user.bot:
                    del_u += 1
                    await sleep(0.5)
            if del_u > 0:
                del_status = f"**نظام كاشف البوتات**\n\n**• تم العثور على** **{del_u}** **بوت**\n**• لطرد البوتات استخدم الامر التالي** `.البوتات طرد`"
            await event_msg.edit(del_status)
            return

        chat = await event.get_chat()
        admin = chat.admin_rights
        creator = chat.creator
        if not admin and not creator:
            await event.edit("**• عذرا يجب أن اكون مشرف في هذه المجموعة اولا**")
            return

        event_msg = await event.edit("**• جارِ طرد البوتات من هنا أنتظر قليلا**")
        del_u = 0
        del_a = 0

        async for user in client.iter_participants(event.chat_id):
            if user.bot:
                try:
                    await client.kick_participant(event.chat_id, user.id)
                    await sleep(0.5)
                    del_u += 1
                except ChatAdminRequiredError:
                    await event_msg.edit("**• اووبس .. ليس لدي صلاحيات حظر هنا**")
                    return
                except UserAdminInvalidError:
                    del_a += 1

        if del_u > 0:
            del_status = f"**• تم طرد {del_u} بوت .. بنجاح**"
        if del_a > 0:
            del_status = f"**نظام كاشف البوتات**\n\n**• تم طرد {del_u} بوت بنجاح**\n**• لم يتم طرد {del_a} بوت لانها اشراف ..⅏**\n\n**• الان لـ الحفاظ على كروبك/قناتك من التصفير ارسل** `.قفل البوتات`"

        await event_msg.edit(del_status)

def get_group_protection_commands():
    """إرجاع قائمة أوامر حماية الكروب"""
    return [
        "قفل البوتات", "فتح البوتات", "قفل المعرفات", "فتح المعرفات",
        "قفل الدخول", "فتح الدخول", "قفل الفارسية", "فتح الفارسية", 
        "قفل الاضافة", "فتح الاضافة", "قفل التوجيه", "فتح التوجيه",
        "قفل الميديا", "فتح الميديا", "قفل الانلاين", "فتح الانلاين",
        "قفل الفشار", "فتح الفشار", "قفل الروابط", "فتح الروابط", 
        "قفل الكل", "فتح الكل", "الاعدادات", "البوتات"
    ]