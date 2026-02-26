#!/usr/bin/env python3
"""
نظام Speed Boost - دمج جميع التحسينات
يوفر واجهة موحدة لجميع التحسينات
"""

import asyncio
import time
from typing import Dict, Any, Optional
from datetime import datetime

try:
    from .db_manager import db_manager
except ImportError:
    db_manager = None
try:
    from .parallel_loader import feature_loader, init_all_features_fast
except ImportError:
    feature_loader = None
    init_all_features_fast = None
try:
    from .query_optimizer import optimizer, batch_processor, get_optimization_stats
except ImportError:
    optimizer = None
    batch_processor = None
    get_optimization_stats = None

class SpeedBoost:
    """نظام التسريع الشامل"""
    
    def __init__(self):
        self.start_time = None
        self.db_ready = False
        self.features_ready = False
        self.stats = {
            'startup_time': 0,
            'total_queries': 0,
            'cache_hits': 0,
            'features_loaded': 0
        }
    
    async def initialize(self, migrate_json: bool = True):
        """تهيئة جميع أنظمة التسريع"""
        self.start_time = time.time()
        
        print("🚀 بدء تهيئة نظام Speed Boost...")
        print()
        
        if migrate_json:
            print("📦 التحقق من البيانات...")
            await self._check_and_migrate()
        
        print("\n⚡ تحميل المميزات بالتوازي...")
        features_stats = await init_all_features_fast()
        self.features_ready = True
        self.stats['features_loaded'] = features_stats['loaded_features']
        
        startup_time = time.time() - self.start_time
        self.stats['startup_time'] = startup_time
        
        print(f"\n✅ نظام Speed Boost جاهز! ({startup_time:.2f}s)")
        print()
        self._print_summary()
    
    async def _check_and_migrate(self):
        """التحقق من البيانات ونقلها إن لزم"""
        import os
        
        json_files = ['users_data.json', 'bank_data.json', 'whispers_data.json', 'pm_protection.json']
        needs_migration = any(os.path.exists(f) for f in json_files)
        
        if needs_migration:
            print("⚠️  وُجدت ملفات JSON - سيتم النقل إلى SQLite")
            from .migrate_to_db import migrate_all_json_files
            
            def migrate_sync():
                migrate_all_json_files()
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, migrate_sync)
        else:
            print("✓ قاعدة البيانات جاهزة")
        
        self.db_ready = True
    
    def _print_summary(self):
        """طباعة ملخص الأداء"""
        print("=" * 60)
        print("📊 ملخص الأداء")
        print("=" * 60)
        
        db_stats = db_manager.get_cache_stats()
        feature_stats = feature_loader.get_loading_stats()
        
        print(f"\n⏱️  وقت التشغيل: {self.stats['startup_time']:.2f}s")
        print(f"\n💾 قاعدة البيانات:")
        print(f"   • Cache: {db_stats['cache_size']} عنصر")
        print(f"   • نسبة النجاح: {db_stats['hit_rate']}")
        
        print(f"\n🔌 المميزات:")
        print(f"   • المحملة: {feature_stats['loaded_features']}/{feature_stats['total_features']}")
        print(f"   • وقت التحميل: {feature_stats['total_loading_time']}")
        
        print("\n" + "=" * 60)
    
    def get_user_fast(self, user_id: str) -> Optional[Dict]:
        """قراءة بيانات مستخدم بأقصى سرعة"""
        return db_manager.get_user(user_id)
    
    async def update_user_fast(self, user_id: str, **kwargs):
        """تحديث بيانات مستخدم بأقصى سرعة"""
        from .query_optimizer import optimized_user_update
        await optimized_user_update(user_id, **kwargs)
    
    def get_bank_account_fast(self, user_id: str) -> Optional[Dict]:
        """قراءة حساب بنكي بأقصى سرعة"""
        return db_manager.get_bank_account(user_id)
    
    async def update_bank_fast(self, user_id: str, **kwargs):
        """تحديث حساب بنكي بأقصى سرعة"""
        from .query_optimizer import optimized_bank_update
        await optimized_bank_update(user_id, **kwargs)
    
    def get_feature(self, name: str) -> Optional[Dict]:
        """الحصول على ميزة (مع تحميل تلقائي)"""
        return feature_loader.get_feature(name)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """تقرير الأداء الشامل"""
        return {
            'startup': self.stats,
            'database': db_manager.get_cache_stats(),
            'features': feature_loader.get_loading_stats(),
            'optimization': get_optimization_stats()
        }
    
    async def cleanup(self):
        """تنظيف الموارد"""
        print("\n🧹 تنظيف الموارد...")
        
        await batch_processor.flush_all({
            'user_updates': lambda items: asyncio.gather(*[
                asyncio.create_task(asyncio.sleep(0)) for _ in items
            ]),
            'bank_updates': lambda items: asyncio.gather(*[
                asyncio.create_task(asyncio.sleep(0)) for _ in items
            ])
        })
        
        feature_loader.shutdown()
        db_manager.close()
        
        print("✅ تم التنظيف بنجاح")

speed_boost = SpeedBoost()

async def quick_benchmark():
    """اختبار سريع للأداء"""
    print("\n" + "=" * 60)
    print("🏃 اختبار الأداء السريع")
    print("=" * 60)
    
    await speed_boost.initialize(migrate_json=False)
    
    print("\n🧪 اختبار قراءة البيانات...")
    start = time.time()
    for _ in range(100):
        speed_boost.get_user_fast("8087077168")
    read_time = (time.time() - start) * 1000
    print(f"   • 100 قراءة: {read_time:.2f}ms (متوسط: {read_time/100:.2f}ms)")
    
    print("\n🧪 اختبار الكتابة...")
    start = time.time()
    for i in range(50):
        await speed_boost.update_user_fast("8087077168", last_active=datetime.now().isoformat())
    write_time = (time.time() - start) * 1000
    print(f"   • 50 كتابة: {write_time:.2f}ms (متوسط: {write_time/50:.2f}ms)")
    
    print("\n📊 التقرير النهائي:")
    report = speed_boost.get_performance_report()
    
    db_stats = report['database']
    print(f"\n💾 Cache:")
    print(f"   • Hits: {db_stats['hits']}")
    print(f"   • Misses: {db_stats['misses']}")
    print(f"   • نسبة النجاح: {db_stats['hit_rate']}")
    
    await speed_boost.cleanup()
    
    print("\n" + "=" * 60)
    print("✅ اكتمل الاختبار!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        asyncio.run(quick_benchmark())
    except KeyboardInterrupt:
        print("\n⚠️  تم إيقاف الاختبار")
