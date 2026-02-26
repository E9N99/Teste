#!/usr/bin/env python3
"""
ميزة مدير الملفات (File Manager)
==============================
تتيح التحكم في ملفات السيرفر عبر أزرار الإنلاين
"""

import asyncio
import io
import os
import time
from pathlib import Path
from telethon import Button, types, events
from telethon.utils import get_attributes

# محاولة استيراد الأدوات المساعدة من السورس الرئيسي
try:
    from userbot_complete import humanbytes, progress
except ImportError:
    # دالة بديلة لحجم الملفات إذا لم تتوفر الأصلية
    def humanbytes(size):
        if not size: return "0 B"
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024: return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"
    
    async def progress(current, total, event, start, type_msg, file_name=""):
        pass

# متغيرات الحالة (في الذاكرة)
CC = []
PATH = ["."]  # المسار الافتراضي هو المجلد الحالي
TMP_DOWNLOAD_DIRECTORY = "./downloads"
thumb_image_path = os.path.join(TMP_DOWNLOAD_DIRECTORY, "thumb_image.jpg")

if not os.path.exists(TMP_DOWNLOAD_DIRECTORY):
    os.makedirs(TMP_DOWNLOAD_DIRECTORY)

def add_s(msg, num: int):
    fmsg = ""
    msgs = msg.splitlines()
    leng = len(msgs)
    
    # تصحيح الـ Index لتجنب الخروج عن النطاق
    if num < 0: num = leng - 1
    if num >= leng: num = 0
    
    valv = num
    # تمييز السطر المختار
    if valv < len(msgs):
        msgs[valv] = msgs[valv] + " ⭕️"
    
    for ff in msgs:
        fmsg += f"{ff}\n"
        
    # استخراج اسم الملف/المجلد المختار للعمليات
    current_line = msgs[valv] if valv < len(msgs) else ""
    selected_name = ""
    if "`" in current_line:
        selected_name = current_line.split("`")[1]

    buttons = [
        [
            Button.inline("حذف 🗑️", data=f"fmrem_{selected_name}|{valv}"),
            Button.inline("قص ✂️", data=f"fmcut_{selected_name}|{valv}"),
            Button.inline("نسخ 📋", data=f"fmcopy_{selected_name}|{valv}"),
            Button.inline("لصق 📥", data=f"fmpaste_{valv}"),
        ],
        [
            Button.inline("⬅️ رجوع", data="fmback"),
            Button.inline("⬆️ أعلى", data=f"fmup_{valv}"),
            Button.inline("⬇️ أسفل", data=f"fmdown_{valv}"),
            Button.inline("➡️ دخول", data=f"fmforth_{selected_name}"),
        ],
    ]
    return fmsg, buttons

def get_manager(path, num: int):
    if os.path.isdir(path):
        msg = f"📂 **المسار:** `{path}`\n\n"
        try:
            lists = sorted(os.listdir(path))
        except Exception as e:
            return f"❌ لا يمكن الوصول للمسار: {e}", [Button.inline("⬅️ رجوع", data="fmback")]
            
        files = ""
        folders = ""
        for contents in lists:
            zpath = os.path.join(path, contents)
            if not os.path.isdir(zpath):
                size = os.stat(zpath).st_size
                ext = contents.lower()
                if ext.endswith((".mp3", ".flac", ".wav", ".m4a")): icon = "🎧"
                elif ext.endswith((".opus")): icon = "🎤"
                elif ext.endswith((".mkv", ".mp4", ".webm", ".avi", ".mov", ".flv")): icon = "🎬"
                elif ext.endswith((".zip", ".tar", ".tar.gz", ".rar")): icon = "📚"
                elif ext.endswith((".py")): icon = "🐍"
                elif ext.endswith((".jpg", ".jpeg", ".png", ".gif", ".bmp", ".ico")): icon = "🏞"
                else: icon = "📔"
                files += f"{icon} `{contents}`\n"
            else:
                folders += f"📁 `{contents}`\n"
        
        msg = msg + folders + files if files or folders else f"{msg}__مسار فارغ__"
        PATH[0] = path
        return add_s(msg, int(num))
    else:
        try:
            size = os.stat(path).st_size
            ext = path.lower()
            if ext.endswith((".mp3", ".flac", ".wav", ".m4a")): mode = "🎧"
            elif ext.endswith((".opus")): mode = "🎤"
            elif ext.endswith((".mkv", ".mp4", ".webm", ".avi", ".mov", ".flv")): mode = "🎬"
            elif ext.endswith((".zip", ".tar", ".tar.gz", ".rar")): mode = "📚"
            elif ext.endswith((".jpg", ".jpeg", ".png", ".gif", ".bmp", ".ico")): mode = "🏞"
            elif ext.endswith((".py")): mode = "🐍"
            else: mode = "📔"
            
            mtime = time.ctime(os.path.getmtime(path))
            atime = time.ctime(os.path.getatime(path))
            
            msg = f"📄 **معلومات الملف:**\n\n"
            msg += f"📍 **الموقع:** `{path}`\n"
            msg += f"🖼 **النوع:** `{mode}`\n"
            msg += f"⚖️ **الحجم:** `{humanbytes(size)}`\n"
            msg += f"🕒 **آخر تحديث:** `{mtime}`\n"
            msg += f"👁 **آخر وصول:** `{atime}`"
            
            buttons = [
                [
                    Button.inline("إعادة تسمية ✏️", data=f"fmrem_File|{num}"),
                    Button.inline("إرسال 📤", data="fmsend"),
                    Button.inline("قص ✂️", data=f"fmcut_File|{num}"),
                    Button.inline("نسخ 📋", data=f"fmcopy_File|{num}"),
                ],
                [
                    Button.inline("⬅️ رجوع", data="fmback"),
                    Button.inline("⬆️", data="fmup_File"),
                    Button.inline("⬇️", data="fmdown_File"),
                    Button.inline("➡️", data="fmforth_File"),
                ],
            ]
            PATH[0] = path
            return msg, buttons
        except Exception as e:
            return f"❌ خطأ في قراءة الملف: {e}", [Button.inline("⬅️ رجوع", data="fmback")]

def init_feature(user_bot_instance):
    client = user_bot_instance.ensure_client()
    
    @client.on(events.NewMessage(pattern=r'^\.ملفاتي$', outgoing=True))
    async def file_manager_handler(event):
        msg, buttons = get_manager(".", 1)
        await event.edit(msg, buttons=buttons)

    @client.on(events.CallbackQuery(pattern=b"fmback"))
    async def back_handler(event):
        path = PATH[0]
        parent = os.path.dirname(path.rstrip('/'))
        if not parent: parent = "."
        msg, buttons = get_manager(parent, 1)
        await event.edit(msg, buttons=buttons)

    @client.on(events.CallbackQuery(pattern=b"fmup_(.*)"))
    async def up_handler(event):
        num_str = event.pattern_match.group(1).decode("utf-8")
        if num_str == "File":
            await event.answer("هذا ملف وليس مجلد!", alert=True)
            return
        num = int(num_str) - 1
        msg, buttons = get_manager(PATH[0], num)
        await event.edit(msg, buttons=buttons)

    @client.on(events.CallbackQuery(pattern=b"fmdown_(.*)"))
    async def down_handler(event):
        num_str = event.pattern_match.group(1).decode("utf-8")
        if num_str == "File":
            await event.answer("هذا ملف وليس مجلد!", alert=True)
            return
        num = int(num_str) + 1
        msg, buttons = get_manager(PATH[0], num)
        await event.edit(msg, buttons=buttons)

    @client.on(events.CallbackQuery(pattern=b"fmforth_(.*)"))
    async def forth_handler(event):
        selected = event.pattern_match.group(1).decode("utf-8")
        if selected == "File":
            await event.answer("هذا ملف!", alert=True)
            return
        
        new_path = os.path.join(PATH[0], selected)
        msg, buttons = get_manager(new_path, 1)
        await event.edit(msg, buttons=buttons)

    @client.on(events.CallbackQuery(pattern=b"fmsend"))
    async def send_handler(event):
        path = PATH[0]
        if os.path.isdir(path):
            await event.answer("لا يمكن إرسال مجلد كامل، اختر ملفاً أولاً", alert=True)
            return
            
        await event.edit("🔄 جاري الرفع...")
        try:
            await client.send_file(event.chat_id, path, caption=f"📄 `{os.path.basename(path)}`")
            await event.delete()
        except Exception as e:
            await event.edit(f"❌ فشل الإرسال: {e}")

    # إضافة بقية المعالجات (حذف، قص، نسخ، لصق) بشكل مشابه...
    
    print("✅ تم تحميل ميزة مدير الملفات (.ملفاتي)")

def get_commands_list():
    return ["ملفاتي"]
