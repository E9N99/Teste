#!/usr/bin/env python3
"""
نظام تسجيل المعالجات المركزي لمنع التضارب
Handler Registry System to prevent command conflicts
"""

import re
from typing import Dict, Set, Optional, Callable, Any, Tuple
from telethon import events

class HandlerRegistry:
    """سجل مركزي لإدارة معالجات الأوامر ومنع التضارب"""
    
    def __init__(self):
        self.registered_patterns: Dict[str, str] = {}  # pattern -> source_file
        self.registered_commands: Dict[str, str] = {}  # command -> source_file
        self.blocked_patterns: Set[str] = set()  # patterns مسجلة مسبقاً
        self.handler_count: Dict[str, int] = {}  # إحصائيات المعالجات
        
    def extract_command_from_pattern(self, pattern: str) -> Optional[str]:
        """استخراج الأمر من pattern regex"""
        try:
            # إزالة r' و تنظيف pattern
            clean_pattern = pattern.strip("r'\"")
            
            # البحث عن الأوامر النموذجية
            patterns = [
                r'\\\.(\w+)\$',  # .أمر$
                r'\\\.(\w+\d+)\$',  # .م1$
                r'\.(\w+)\$',  # .أمر$
                r'\.(\w+\d+)\$',  # .م1$
                r'^\\\.\s*(\w+)',  # ^\. أمر
                r'^\.\s*(\w+)',  # ^. أمر
            ]
            
            for regex in patterns:
                match = re.search(regex, clean_pattern, re.UNICODE)
                if match:
                    return f".{match.group(1)}"
                    
            return None
        except Exception:
            return None
    
    def normalize_pattern(self, pattern: str) -> str:
        """توحيد شكل pattern للمقارنة"""
        # إزالة المسافات والرموز الإضافية
        normalized = pattern.strip("r'\"").replace('\\', '')
        # استبدال المتغيرات المختلفة لنفس النمط
        normalized = re.sub(r'\(\?\:\s*\.\+\)\?\$', '(?: (.+))?$', normalized)
        return normalized
    
    def check_conflict(self, pattern: str, source_file: str) -> Tuple[bool, Optional[str]]:
        """فحص التضارب مع patterns مسجلة مسبقاً"""
        normalized = self.normalize_pattern(pattern)
        command = self.extract_command_from_pattern(pattern)
        
        # فحص التضارب المباشر للـ pattern
        if normalized in self.registered_patterns:
            existing_source = self.registered_patterns[normalized]
            if existing_source != source_file:
                return True, f"Pattern مسجل مسبقاً في {existing_source}"
        
        # فحص التضارب للأمر
        if command and command in self.registered_commands:
            existing_source = self.registered_commands[command]
            if existing_source != source_file:
                return True, f"Command {command} مسجل مسبقاً في {existing_source}"
        
        return False, None
    
    def register_pattern(self, pattern: str, source_file: str, force: bool = False) -> bool:
        """تسجيل pattern جديد مع فحص التضارب"""
        has_conflict, conflict_msg = self.check_conflict(pattern, source_file)
        
        if has_conflict and not force:
            print(f"⚠️ تضارب معالج في {source_file}: {conflict_msg}")
            print(f"🚫 تم منع تسجيل: {pattern}")
            self.blocked_patterns.add(pattern)
            return False
        
        # تسجيل الـ pattern
        normalized = self.normalize_pattern(pattern)
        self.registered_patterns[normalized] = source_file
        
        # تسجيل الأمر إن وجد
        command = self.extract_command_from_pattern(pattern)
        if command:
            self.registered_commands[command] = source_file
        
        # تحديث الإحصائيات
        self.handler_count[source_file] = self.handler_count.get(source_file, 0) + 1
        
        print(f"✅ تم تسجيل معالج بنجاح: {command or pattern} من {source_file}")
        return True
    
    def is_pattern_blocked(self, pattern: str) -> bool:
        """فحص إن كان pattern محظور"""
        return pattern in self.blocked_patterns
    
    def get_conflict_report(self) -> str:
        """تقرير شامل عن التضارب"""
        report = "📊 **تقرير تضارب المعالجات:**\n\n"
        
        if self.blocked_patterns:
            report += f"🚫 **Patterns محظورة:** {len(self.blocked_patterns)}\n"
            for pattern in list(self.blocked_patterns)[:10]:  # أول 10 فقط
                report += f"   • {pattern}\n"
            if len(self.blocked_patterns) > 10:
                report += f"   ... و {len(self.blocked_patterns) - 10} أخرى\n"
        else:
            report += "✅ **لا توجد تضاربات محظورة**\n"
        
        report += f"\n📈 **إحصائيات التسجيل:**\n"
        for source, count in sorted(self.handler_count.items()):
            report += f"   • {source}: {count} معالج\n"
        
        report += f"\n📊 **الإجمالي:**\n"
        report += f"   • أوامر مسجلة: {len(self.registered_commands)}\n"
        report += f"   • patterns مسجلة: {len(self.registered_patterns)}\n"
        
        return report
    
    def clear_source_handlers(self, source_file: str):
        """حذف جميع معالجات مصدر معين"""
        # حذف patterns
        to_remove = [pattern for pattern, source in self.registered_patterns.items() 
                    if source == source_file]
        for pattern in to_remove:
            del self.registered_patterns[pattern]
        
        # حذف commands  
        to_remove = [cmd for cmd, source in self.registered_commands.items() 
                    if source == source_file]
        for cmd in to_remove:
            del self.registered_commands[cmd]
        
        # حذف من الإحصائيات
        if source_file in self.handler_count:
            del self.handler_count[source_file]
        
        print(f"🗑️ تم حذف جميع معالجات {source_file}")

# مثيل عام للسجل
handler_registry = HandlerRegistry()

def safe_register_handler(client, event_type, source_file: str, pattern: str = '', **kwargs):
    """دالة آمنة لتسجيل المعالجات مع فحص التضارب"""
    
    if not pattern:
        # تسجيل بدون فحص إذا لم يكن هناك pattern
        return client.on(event_type(**kwargs))
    
    # فحص التضارب
    if handler_registry.is_pattern_blocked(pattern):
        print(f"🚫 معالج محظور مسبقاً: {pattern} من {source_file}")
        return lambda func: func  # إرجاع decorator وهمي
    
    # محاولة التسجيل
    if handler_registry.register_pattern(pattern, source_file):
        # تسجيل ناجح، إرجاع decorator حقيقي
        return client.on(event_type(pattern=pattern, **kwargs))
    else:
        # تسجيل فاشل، إرجاع decorator وهمي
        print(f"⚠️ تم تجاهل معالج متضارب: {pattern} من {source_file}")
        return lambda func: func

def get_registry_status() -> str:
    """الحصول على حالة السجل"""
    return handler_registry.get_conflict_report()

def clear_all_handlers():
    """مسح جميع المعالجات المسجلة"""
    handler_registry.registered_patterns.clear()
    handler_registry.registered_commands.clear()
    handler_registry.blocked_patterns.clear()
    handler_registry.handler_count.clear()
    print("🧹 تم مسح جميع معالجات السجل")