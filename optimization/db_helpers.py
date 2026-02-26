#!/usr/bin/env python3
"""
دوال مساعدة للتوافق مع الكود القديم
توفر واجهة بسيطة لاستخدام SQLite بدلاً من JSON
نظام Hybrid: يستخدم SQLite إن وُجد، وJSON كـ fallback
"""

import json
import os
from typing import Dict, Any, Optional

try:
    from db_manager import db_manager
    DB_AVAILABLE = True
except:
    DB_AVAILABLE = False
    db_manager = None

def load_users_data() -> Dict[str, Any]:
    """تحميل بيانات المستخدمين (متوافق مع الكود القديم)"""
    users = db_manager.get_all_active_users()
    
    result = {
        'active_users': {}
    }
    
    for user in users:
        user_id = user['user_id']
        result['active_users'][user_id] = user
    
    return result

def save_users_data(data: Dict[str, Any]):
    """حفظ بيانات المستخدمين (متوافق مع الكود القديم)"""
    if 'active_users' in data:
        for user_id, user_data in data['active_users'].items():
            db_manager.update_user(user_id, **user_data)

def get_user_data(user_id: str) -> Optional[Dict]:
    """الحصول على بيانات مستخدم واحد"""
    return db_manager.get_user(str(user_id))

def update_user_activity(user_id: str, last_active: str = None):
    """تحديث آخر نشاط للمستخدم"""
    if last_active is None:
        from datetime import datetime
        last_active = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    db_manager.update_user(str(user_id), last_active=last_active)

def load_bank_data() -> Dict[str, Any]:
    """تحميل بيانات البنك (متوافق مع الكود القديم)"""
    import sqlite3
    
    result = {
        'accounts': {},
        'last_salary': {},
        'last_tip': {},
        'last_steal': {}
    }
    
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM bank_accounts')
        rows = cursor.fetchall()
        
        for row in rows:
            user_id = row['user_id']
            result['accounts'][user_id] = {
                'account_number': row['account_number'],
                'balance': row['balance'],
                'total_stolen': row['total_stolen'],
                'total_earned': row['total_earned']
            }
            
            if row['last_salary']:
                result['last_salary'][user_id] = row['last_salary']
            if row['last_tip']:
                result['last_tip'][user_id] = row['last_tip']
            if row['last_steal']:
                result['last_steal'][user_id] = row['last_steal']
    
    return result

def save_bank_data(data: Dict[str, Any]):
    """حفظ بيانات البنك (متوافق مع الكود القديم)"""
    accounts = data.get('accounts', {})
    last_salary = data.get('last_salary', {})
    last_tip = data.get('last_tip', {})
    last_steal = data.get('last_steal', {})
    
    for user_id, account in accounts.items():
        update_data = {
            'account_number': account.get('account_number'),
            'balance': account.get('balance', 0),
            'total_stolen': account.get('total_stolen', 0),
            'total_earned': account.get('total_earned', 0),
            'last_salary': last_salary.get(user_id),
            'last_tip': last_tip.get(user_id),
            'last_steal': last_steal.get(user_id)
        }
        
        db_manager.update_bank_account(user_id, **{k: v for k, v in update_data.items() if v is not None})

def delete_user_data(user_id: str) -> bool:
    """حذف مستخدم من قاعدة البيانات بالكامل"""
    return db_manager.delete_user(str(user_id))

def migrate_json_to_sqlite_if_needed():
    """نقل ملفات JSON إلى SQLite إذا كانت موجودة"""
    json_files = ['users_data.json', 'bank_data.json', 'whispers_data.json', 'pm_protection.json']
    needs_migration = any(os.path.exists(f) for f in json_files)
    
    if needs_migration:
        print("📦 وُجدت ملفات JSON - بدء النقل إلى SQLite...")
        from migrate_to_db import migrate_all_json_files
        migrate_all_json_files()
        return True
    
    return False

__all__ = [
    'load_users_data',
    'save_users_data', 
    'get_user_data',
    'delete_user_data',
    'update_user_activity',
    'load_bank_data',
    'save_bank_data',
    'migrate_json_to_sqlite_if_needed'
]
