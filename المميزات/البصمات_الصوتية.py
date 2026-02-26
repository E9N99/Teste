#!/usr/bin/env python3
"""
ميزة البصمات الصوتية - إرسال البصمات الصوتية
نظام متقدم لإرسال البصمات الصوتية المحفوظة
"""

import os
import asyncio
from telethon import events

# قاموس البصمات الصوتية مرتبة حسب الفئات
VOICE_STAMPS = {
    # بصمات الأنمي (1-5)
    1: {"file": "انمي_1759176681566.mp3", "name": "انمي", "category": "🎭 أنمي"},
    2: {"file": "انمي2_1758659826407.mp3", "name": "انمي2", "category": "🎭 أنمي"},
    3: {"file": "انمي2_1759176681567.mp3", "name": "انمي2_جديد", "category": "🎭 أنمي"},
    4: {"file": "انمي3_1758659826407.mp3", "name": "انمي3", "category": "🎭 أنمي"},
    5: {"file": "انمي4_1758659826409.mp3", "name": "انمي4", "category": "🎭 أنمي"},
    
    # بصمات الضحك (6-15)
    6: {"file": "ضحك_1758659826410.mp3", "name": "ضحك_قديم", "category": "😂 ضحك"},
    7: {"file": "ضحك_1759176681568.mp3", "name": "ضحك", "category": "😂 ضحك"},
    8: {"file": "ضحك1_1759176681569.mp3", "name": "ضحك1", "category": "😂 ضحك"},
    9: {"file": "ضحك2_1758659826410.mp3", "name": "ضحك2", "category": "😂 ضحك"},
    10: {"file": "ضحك3_1758659826410.mp3", "name": "ضحك3_قديم", "category": "😂 ضحك"},
    11: {"file": "ضحك3_1759176681560.mp3", "name": "ضحك3", "category": "😂 ضحك"},
    12: {"file": "ضحك4_1758659826411.mp3", "name": "ضحك4", "category": "😂 ضحك"},
    13: {"file": "ضحك5_1759176681562.mp3", "name": "ضحك5", "category": "😂 ضحك"},
    14: {"file": "ضحك6_1758659826411.mp3", "name": "ضحك6", "category": "😂 ضحك"},
    15: {"file": "ضحك7_1759176681564.mp3", "name": "ضحك7", "category": "😂 ضحك"},
    
    # بصمات فخمة (16-24)
    16: {"file": "فخم1_1758659826412.mp3", "name": "فخم1_قديم", "category": "👑 فخم"},
    17: {"file": "فخم1_1759176681565.mp3", "name": "فخم1", "category": "👑 فخم"},
    18: {"file": "فخم3_1758659826413.mp3", "name": "فخم3", "category": "👑 فخم"},
    19: {"file": "فخم4_1758659826413.mp3", "name": "فخم4", "category": "👑 فخم"},
    20: {"file": "فخم7_1758659826414.mp3", "name": "فخم7", "category": "👑 فخم"},
    21: {"file": "فخم8_1758659826414.mp3", "name": "فخم8", "category": "👑 فخم"},
    22: {"file": "فخم10_1758659826412.mp3", "name": "فخم10", "category": "👑 فخم"},
    23: {"file": "فخم11_1758659826413.mp3", "name": "فخم11", "category": "👑 فخم"},
    
    # بصمات مؤثرة (24-26)
    24: {"file": "موثر_1758659826414.mp3", "name": "موثر", "category": "💫 مؤثر"},
    25: {"file": "موثر2_1758659826415.mp3", "name": "موثر2", "category": "💫 مؤثر"},
    26: {"file": "موثر3_1758659826415.mp3", "name": "موثر3", "category": "💫 مؤثر"},
    
    # بصمات عربية (27)
    27: {"file": "عربيه_1758659826412.mp3", "name": "عربيه", "category": "🎵 عربية"}
}

# مسار مجلد البصمات
VOICES_FOLDER = "اصوات"

class VoiceStampsFeature:
    """ميزة البصمات الصوتية"""
    
    def __init__(self, client, user_id, owner_name):
        self.client = client
        self.user_id = user_id
        self.owner_name = owner_name
        
        # التحقق من وجود مجلد البصمات
        if not os.path.exists(VOICES_FOLDER):
            os.makedirs(VOICES_FOLDER, exist_ok=True)
            print(f"✅ تم إنشاء مجلد البصمات: {VOICES_FOLDER}")
        
        # تسجيل معالجات الأحداث
        self.register_handlers()
        print(f"🎵 تم تحميل ميزة البصمات الصوتية لـ {owner_name}")
    
    def register_handlers(self):
        """تسجيل معالجات الأحداث للميزة"""
        
        # أمر عرض قائمة البصمات (.م20)
        @self.client.on(events.NewMessage(pattern=r'\.م20$', outgoing=True))
        async def voice_stamps_commands(event):
            text = """🎵 أوامر البصمات الصوتية (.م20) 🎵

⋖⊶◎⊷⌯❪ بصمـات الأنمـي ❫⌯⊶◎⊷⋗

🎭 بصمات الأنمي:
• .بصمه1 -  🎌
• .بصمه2 -  🎌  
• .بصمه3 -  🎌
• .بصمه4 -  🎌
• .بصمه5 -  🎌

⋖⊶◎⊷⌯❪ بصمـات الضحـك ❫⌯⊶◎⊷⋗

😂 بصمات الضحك:
• .بصمه6 -  😂
• .بصمه7 -  😂
• .بصمه8 -  😂
• .بصمه9 -  😂
• .بصمه10 -  😂
• .بصمه11 -  😂
• .بصمه12 -  😂
• .بصمه13 -  😂
• .بصمه14 -  😂
• .بصمه15 -  😂

⋖⊶◎⊷⌯❪ بصمـات فخمـه ❫⌯⊶◎⊷⋗

👑 بصمات فخمة:
• .بصمه16 -  👑
• .بصمه17 -  👑
• .بصمه18 -  👑
• .بصمه19 -  👑
• .بصمه20 -  👑
• .بصمه21 -  👑
• .بصمه22 -  👑
• .بصمه23 -  👑

⋖⊶◎⊷⌯❪ بصمـات مؤثـره ❫⌯⊶◎⊷⋗

💫 بصمات مؤثرة:
• .بصمه24 -  💫
• .بصمه25 -  💫
• .بصمه26 -  💫

⋖⊶◎⊷⌯❪ بصمـات عربيـه ❫⌯⊶◎⊷⋗

🎵 بصمات عربية:
• .بصمه27 - عربيه 🎵

✦ ملاحظة: تأكد من وضع نقطة ( . ) قبل كل أمر  
تحديثات السورس: @Tepthon"""
            
            await event.edit(text)
        
        # إنشاء أوامر البصمات الصوتية (.بصمه1 إلى .بصمه19)
        for stamp_id in range(1, 20):
            self.create_voice_stamp_handler(stamp_id)
    
    def create_voice_stamp_handler(self, stamp_id):
        """إنشاء معالج لبصمة صوتية محددة"""
        
        @self.client.on(events.NewMessage(pattern=f'\\.بصمه{stamp_id}$', outgoing=True))
        async def voice_stamp_handler(event):
            try:
                # التحقق من وجود البصمة
                if stamp_id not in VOICE_STAMPS:
                    await event.edit(f"↢ **البصمة رقم {stamp_id} غير موجود 💢**")
                    return
                
                stamp_info = VOICE_STAMPS[stamp_id]
                file_path = os.path.join(VOICES_FOLDER, stamp_info["file"])
                
                # التحقق من وجود الملف
                if not os.path.exists(file_path):
                    await event.edit(f"**↢ ملف البصمة غير موجود 💢:** `{stamp_info['name']}`")
                    return
                
                # إرسال البصمة الصوتية
                await event.edit(f"**↢ جاري إرسال البصمة 🎵: ** {stamp_info['name']} {stamp_info['category'].split()[0]}")
                
                await self.client.send_file(
                    event.chat_id,
                    file_path,
                    caption=f"**- البصمة 🎵: ** {stamp_info['name']}\n**الفئة 📂ء'** {stamp_info['category']}",
                    voice_note=True,
                    reply_to=event.reply_to_msg_id
                )
                
                # حذف رسالة التحميل
                await event.delete()
                
                print(f"↢ تم إرسال البصمة {stamp_id}: {stamp_info['name']} بواسطة {self.owner_name}")
                
            except Exception as e:
                await event.edit(f"**↢ خطأ في إرسال البصمة {stamp_id}:**\n`{str(e)}`")
                print(f"↢ خطأ في البصمة {stamp_id}: {e}")

def init_feature(client, user_id, owner_name):
    """تهيئة ميزة البصمات الصوتية"""
    try:
        feature = VoiceStampsFeature(client, user_id, owner_name)
        return True
    except Exception as e:
        print(f"❌ فشل في تحميل ميزة البصمات الصوتية لـ {owner_name}: {e}")
        return False

# معلومات الميزة للتصدير
def get_feature_info():
    """معلومات الميزة"""
    return {
        "name": "البصمات الصوتية",
        "description": "إرسال البصمات الصوتية المحفوظة",
        "commands": [f".بصمه{i}" for i in range(1, 20)] + [".م20"],
        "version": "1.0.0",
        "author": "Tepthon"
    }
