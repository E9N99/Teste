#!/usr/bin/env python3
"""
سكريبت نقل البيانات من JSON إلى SQLite
ينقل جميع البيانات مع إنشاء نسخ احتياطية تلقائية
"""

import os
import sys
import json
from datetime import datetime
from db_manager import db_manager, migrate_all_json_files

def create_backup_summary():
    """إنشاء ملف ملخص للنسخ الاحتياطية"""
    backup_info = {
        'migration_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'backed_up_files': [],
        'database_location': 'userbot_data.db',
        'notes': 'تم نقل جميع البيانات من JSON إلى SQLite بنجاح'
    }
    
    for filename in os.listdir('.'):
        if filename.endswith('.json') and not filename.endswith('.backup'):
            backup_info['backed_up_files'].append(filename)
    
    with open('MIGRATION_BACKUP_INFO.json', 'w', encoding='utf-8') as f:
        json.dump(backup_info, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 تم إنشاء ملف الملخص: MIGRATION_BACKUP_INFO.json")

def main():
    print("=" * 60)
    print("🚀 بدء عملية نقل البيانات من JSON إلى SQLite")
    print("=" * 60)
    print()
    
    print("📦 الملفات المستهدفة للنقل:")
    target_files = ['users_data.json', 'bank_data.json', 'whispers_data.json', 'pm_protection.json']
    
    for file in target_files:
        if os.path.exists(file):
            size = os.path.getsize(file)
            print(f"   ✓ {file} ({size:,} bytes)")
        else:
            print(f"   ⊘ {file} (غير موجود)")
    
    print("\n⚠️  ملاحظة: سيتم إنشاء نسخة احتياطية لكل ملف قبل النقل")
    print()
    
    input("اضغط Enter للمتابعة أو Ctrl+C للإلغاء...")
    print()
    
    migrate_all_json_files()
    
    create_backup_summary()
    
    print("\n" + "=" * 60)
    print("✅ تمت عملية النقل بنجاح!")
    print("=" * 60)
    print("\n📊 النتائج:")
    print(f"   • قاعدة البيانات: userbot_data.db")
    print(f"   • النسخ الاحتياطية: *.json.backup.*")
    print(f"   • الملخص: MIGRATION_BACKUP_INFO.json")
    
    stats = db_manager.get_cache_stats()
    print(f"\n📈 إحصائيات Cache:")
    print(f"   • الحجم: {stats['cache_size']} عنصر")
    print(f"   • نسبة الإصابة: {stats['hit_rate']}")
    
    print("\n💡 نصيحة: يمكنك حذف ملفات .json.backup بعد التأكد من عمل كل شيء بشكل صحيح")
    print()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  تم إلغاء العملية من قبل المستخدم")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ خطأ: {e}")
        sys.exit(1)
