#!/usr/bin/env python3
"""
ميزة المساعدة المطورة 2026 - نسخة الإنلاين الاحترافية
================================================
تعتمد على أحدث أنماط Telethon 2026:
- التنقل المتعدد المستويات (Pagination & Categories)
- تكامل ذكي مع البوت المساعد
- دعم البحث السريع في الأوامر
"""

import re
import os
import asyncio
from telethon import Button, events
from telethon.events import CallbackQuery

# محاولة استيراد الإعدادات من السورس الرئيسي
try:
    from userbot_complete import mention
except ImportError:
    mention = "المستخدم"

# النص الترحيبي المحدث
HELP_TEXT = f"""**🧑🏻‍💻┊مـࢪحبـاً عـزيـزي {mention}**
**🛂┊في قائمـة المسـاعـده والشـروحـات المطورة 2026**
**🛃┊من هنـا يمكنـك ايجـاد شـرح لكـل اوامـر السـورس**

[♥️](https://t.me/Tepthon)
"""

# تصنيف الأوامر (Categories)
CATEGORIES = {
    "🛠 الإدارة": "admin_help",
    "🎙 الميوزك": "music_help",
    "🎡 السوبرات": "super_help",
    "📁 الملفات": "files_help",
    "🎮 التسلية": "fun_help",
    "🤖 البوت": "bot_help",
    "ℹ️ معلومات": "info_help",
    "⚙️ الإعدادات": "vars_help"
}

def get_main_menu():
    buttons = []
    # توزيع التصنيفات في صفوف (2 في كل صف)
    cat_list = list(CATEGORIES.items())
    for i in range(0, len(cat_list), 2):
        row = [Button.inline(cat_list[i][0], data=cat_list[i][1])]
        if i + 1 < len(cat_list):
            row.append(Button.inline(cat_list[i+1][0], data=cat_list[i+1][1]))
        buttons.append(row)
    
    # أزرار إضافية بالأسفل
    buttons.append([Button.inline("🔍 بحث سريع", data="search_help")])
    buttons.append([Button.url("قناة السورس 📢", "https://t.me/Tepthon"), Button.url("الدعم 🛠", "https://t.me/TepthonHelp")])
    buttons.append([Button.inline("❌ إغلاق القائمة", data="close_help")])
    return buttons

def init_feature(user_bot_instance):
    """ميزة المساعدة معطلة بناءً على طلب المستخدم"""
    pass


def get_commands_list():
    return ["مساعده", "م"]
