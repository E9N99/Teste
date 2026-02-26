#!/usr/bin/env python3
"""
نظام مراقبة صحة واستقرار البوت
Health & Stability Monitoring System
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List

class BotHealthMonitor:
    """مراقبة صحة واستقرار البوت"""
    
    def __init__(self):
        self.health_file = "bot_health.json"
        self.stats = self.load_stats()
        self.current_session_start = datetime.now()
        
    def load_stats(self) -> Dict:
        """تحميل إحصائيات البوت"""
        try:
            if os.path.exists(self.health_file):
                with open(self.health_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"⚠️ خطأ في تحميل إحصائيات البوت: {e}")
        
        return {
            'total_restarts': 0,
            'total_crashes': 0,
            'auth_errors': 0,
            'connection_errors': 0,
            'last_crash': None,
            'longest_uptime': 0,
            'sessions': [],
            'error_history': []
        }
    
    def save_stats(self):
        """حفظ إحصائيات البوت"""
        try:
            with open(self.health_file, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ خطأ في حفظ إحصائيات البوت: {e}")
    
    def record_start(self):
        """تسجيل بدء البوت"""
        self.current_session_start = datetime.now()
        print(f"✅ بدء جلسة جديدة: {self.current_session_start.strftime('%Y-%m-%d %H:%M:%S')}")
    
    def record_crash(self, error_type: str, error_message: str):
        """تسجيل توقف البوت"""
        now = datetime.now()
        uptime_seconds = (now - self.current_session_start).total_seconds()
        
        self.stats['total_crashes'] += 1
        self.stats['last_crash'] = now.strftime('%Y-%m-%d %H:%M:%S')
        
        if uptime_seconds > self.stats['longest_uptime']:
            self.stats['longest_uptime'] = uptime_seconds
        
        session_data = {
            'start': self.current_session_start.strftime('%Y-%m-%d %H:%M:%S'),
            'end': now.strftime('%Y-%m-%d %H:%M:%S'),
            'uptime_seconds': int(uptime_seconds),
            'uptime_formatted': self.format_uptime(uptime_seconds),
            'crash_reason': error_type
        }
        
        self.stats['sessions'].append(session_data)
        
        if len(self.stats['sessions']) > 100:
            self.stats['sessions'] = self.stats['sessions'][-100:]
        
        error_record = {
            'timestamp': now.strftime('%Y-%m-%d %H:%M:%S'),
            'type': error_type,
            'message': str(error_message)[:200]
        }
        
        self.stats['error_history'].append(error_record)
        
        if len(self.stats['error_history']) > 50:
            self.stats['error_history'] = self.stats['error_history'][-50:]
        
        self.save_stats()
        
        print(f"📊 جلسة انتهت - المدة: {session_data['uptime_formatted']}")
        print(f"📉 إجمالي التوقفات: {self.stats['total_crashes']}")
    
    def record_restart(self):
        """تسجيل إعادة تشغيل"""
        self.stats['total_restarts'] += 1
        self.save_stats()
    
    def record_auth_error(self):
        """تسجيل خطأ في المصادقة"""
        self.stats['auth_errors'] += 1
        self.save_stats()
    
    def record_connection_error(self):
        """تسجيل خطأ في الاتصال"""
        self.stats['connection_errors'] += 1
        self.save_stats()
    
    def get_current_uptime(self) -> float:
        """الحصول على وقت التشغيل الحالي"""
        return (datetime.now() - self.current_session_start).total_seconds()
    
    def format_uptime(self, seconds: float) -> str:
        """تنسيق وقت التشغيل"""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        parts = []
        if days > 0:
            parts.append(f"{days} يوم")
        if hours > 0:
            parts.append(f"{hours} ساعة")
        if minutes > 0:
            parts.append(f"{minutes} دقيقة")
        if secs > 0 or not parts:
            parts.append(f"{secs} ثانية")
        
        return " و ".join(parts)
    
    def get_health_report(self) -> str:
        """تقرير صحة البوت"""
        current_uptime = self.get_current_uptime()
        
        report = f"""
📊 **تقرير صحة البوت**
{'='*40}

⏱️ **الجلسة الحالية:**
• وقت التشغيل: {self.format_uptime(current_uptime)}
• بدأت في: {self.current_session_start.strftime('%Y-%m-%d %H:%M:%S')}

📈 **إحصائيات شاملة:**
• إجمالي التوقفات: {self.stats['total_crashes']}
• إجمالي إعادات التشغيل: {self.stats['total_restarts']}
• أخطاء المصادقة: {self.stats['auth_errors']}
• أخطاء الاتصال: {self.stats['connection_errors']}

🏆 **أطول وقت تشغيل:**
• {self.format_uptime(self.stats['longest_uptime'])}

📅 **آخر توقف:**
• {self.stats['last_crash'] if self.stats['last_crash'] else 'لا يوجد'}
"""
        
        if self.stats['sessions']:
            recent_sessions = self.stats['sessions'][-5:]
            report += "\n🕐 **آخر 5 جلسات:**\n"
            for i, session in enumerate(reversed(recent_sessions), 1):
                report += f"{i}. {session['uptime_formatted']} - انتهت بـ: {session['crash_reason']}\n"
        
        return report
    
    def print_health_summary(self):
        """طباعة ملخص صحة البوت"""
        print(self.get_health_report())

monitor = BotHealthMonitor()
