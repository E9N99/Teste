#!/usr/bin/env python3
"""
نظام قاعدة بيانات JSON المركزي
يستخدم ملفات JSON للتخزين المحلي مع كاش ذكي
"""

import os
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, List
import threading
import uuid

_cache = {}
_cache_ttl = {}
_cache_lock = threading.Lock()
CACHE_DEFAULT_TTL = 300

DATA_DIR = "data_storage"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

COLLECTIONS = {
    'users_data': 'users_data',
    'assistants_data': 'assistants_data',
    'factory_lock': 'settings_store',
    'pm_protection': 'pm_protection',
    'bank_data': 'bank_data',
    'posting_data': 'settings_store',
    'prayer_subscriptions': 'prayer_subscriptions',
    'prayer_cache': 'prayer_cache',
    'subscription_settings': 'subscription_settings',
    'monitoring_data': 'monitoring_data',
    'locks_data': 'locks_data',
    'group_muted': 'settings_store',
    'pm_muted': 'settings_store',
    'auto_save_settings': 'settings_store',
    'simple_time_db': 'settings_store',
    'custom_templates': 'settings_store',
    'whispers_data': 'whispers_data',
    'pending_whispers': 'settings_store',
    'anti_purge_data': 'settings_store',
    'storage_settings': 'settings_store',
    'contact_bots': 'contact_bots',
    'deployed_bots': 'deployed_bots',
    'custom_settings': 'settings_store',
    'pending_deployments': 'pending_deployments',
}


def _get_file_path(collection_name: str) -> str:
    """الحصول على مسار ملف JSON للـ collection"""
    return os.path.join(DATA_DIR, f"{collection_name}.json")


def _get_cache(key: str) -> Optional[Any]:
    """الحصول على قيمة من الكاش"""
    with _cache_lock:
        if key in _cache:
            if key in _cache_ttl and datetime.now() > _cache_ttl[key]:
                del _cache[key]
                del _cache_ttl[key]
                return None
            return _cache[key]
    return None


def _set_cache(key: str, value: Any, ttl: int = CACHE_DEFAULT_TTL):
    """تخزين قيمة في الكاش"""
    with _cache_lock:
        _cache[key] = value
        _cache_ttl[key] = datetime.now() + timedelta(seconds=ttl)


def _delete_cache(key: str):
    """حذف قيمة من الكاش"""
    with _cache_lock:
        if key in _cache:
            del _cache[key]
        if key in _cache_ttl:
            del _cache_ttl[key]


def _clear_collection_cache(collection_name: str):
    """مسح كاش collection معين"""
    with _cache_lock:
        keys_to_delete = [k for k in _cache.keys() if k.startswith(f"{collection_name}:")]
        for key in keys_to_delete:
            del _cache[key]
            if key in _cache_ttl:
                del _cache_ttl[key]


def is_postgres_active():
    """التحقق من حالة PostgreSQL - دائماً False (نستخدم JSON)"""
    return False


def init_postgres():
    """تهيئة - غير مطلوبة (نستخدم JSON)"""
    return False


def load_data(collection_name: str, default: Any = None) -> Any:
    """تحميل البيانات من ملف JSON"""
    if default is None:
        default = {}
    
    cache_key = f"{collection_name}:all"
    cached = _get_cache(cache_key)
    if cached is not None:
        return cached
    
    file_path = _get_file_path(collection_name)
    
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            _set_cache(cache_key, data)
            return data
        else:
            return default
    except Exception as e:
        print(f"⚠️ خطأ في تحميل {collection_name}: {e}")
        return default


def save_data(collection_name: str, data: Any) -> bool:
    """حفظ البيانات في ملف JSON"""
    file_path = _get_file_path(collection_name)
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        
        _clear_collection_cache(collection_name)
        return True
    except Exception as e:
        print(f"❌ خطأ في حفظ {collection_name}: {e}")
        return False


def get_value(collection_name: str, key: str, default: Any = None) -> Any:
    """الحصول على قيمة محددة من collection"""
    cache_key = f"{collection_name}:{key}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return cached
    
    data = load_data(collection_name, {})
    value = data.get(str(key), default)
    _set_cache(cache_key, value)
    return value


def set_value(collection_name: str, key: str, value: Any) -> bool:
    """تعيين قيمة محددة في collection"""
    data = load_data(collection_name, {})
    data[str(key)] = value
    result = save_data(collection_name, data)
    if result:
        _delete_cache(f"{collection_name}:{key}")
    return result


def delete_value(collection_name: str, key: str) -> bool:
    """حذف قيمة من collection"""
    data = load_data(collection_name, {})
    if str(key) in data:
        del data[str(key)]
        result = save_data(collection_name, data)
        if result:
            _delete_cache(f"{collection_name}:{key}")
        return result
    return True


def append_to_list(collection_name: str, key: str, value: Any) -> bool:
    """إضافة عنصر لقائمة"""
    data = load_data(collection_name, {})
    if str(key) not in data:
        data[str(key)] = []
    if not isinstance(data[str(key)], list):
        data[str(key)] = [data[str(key)]]
    if value not in data[str(key)]:
        data[str(key)].append(value)
    return save_data(collection_name, data)


def remove_from_list(collection_name: str, key: str, value: Any) -> bool:
    """إزالة عنصر من قائمة"""
    data = load_data(collection_name, {})
    if str(key) in data and isinstance(data[str(key)], list):
        if value in data[str(key)]:
            data[str(key)].remove(value)
            return save_data(collection_name, data)
    return True


def get_all_keys(collection_name: str) -> List[str]:
    """الحصول على جميع المفاتيح"""
    data = load_data(collection_name, {})
    return list(data.keys())


def clear_collection(collection_name: str) -> bool:
    """مسح collection"""
    _clear_collection_cache(collection_name)
    return save_data(collection_name, {})


def get_stats() -> Dict[str, Any]:
    """إحصائيات قاعدة البيانات"""
    stats = {
        'storage_type': 'JSON',
        'data_directory': DATA_DIR,
        'cache_size': len(_cache),
        'collections': {}
    }
    
    for name in COLLECTIONS.keys():
        data = load_data(name, {})
        stats['collections'][name] = len(data) if isinstance(data, dict) else 0
    
    return stats


def add_deployed_bot(bot_name: str, session_string: str, bot_token: str = None, process_id: int = 0) -> Optional[str]:
    """إضافة بوت منصب جديد"""
    data = load_data('deployed_bots', {})
    
    bot_id = str(uuid.uuid4())[:8]
    data[bot_id] = {
        'id': bot_id,
        'bot_name': bot_name,
        'session_string': session_string,
        'bot_token': bot_token,
        'process_id': process_id,
        'status': 'running',
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    if save_data('deployed_bots', data):
        return bot_id
    return None


def get_deployed_bot(bot_id: str) -> Optional[Dict[str, Any]]:
    """الحصول على بيانات بوت منصب"""
    data = load_data('deployed_bots', {})
    return data.get(bot_id)


def update_deployed_bot(bot_id: str, updates: Dict[str, Any]) -> bool:
    """تحديث بيانات بوت منصب"""
    data = load_data('deployed_bots', {})
    if bot_id in data:
        data[bot_id].update(updates)
        data[bot_id]['updated_at'] = datetime.now().isoformat()
        return save_data('deployed_bots', data)
    return False


def delete_deployed_bot(bot_id: str) -> bool:
    """حذف بوت منصب"""
    data = load_data('deployed_bots', {})
    if bot_id in data:
        del data[bot_id]
        return save_data('deployed_bots', data)
    return False


def get_all_deployed_bots() -> List[Dict[str, Any]]:
    """الحصول على جميع البوتات المنصبة"""
    data = load_data('deployed_bots', {})
    return list(data.values())


def get_deployed_bots_count() -> Dict[str, int]:
    """الحصول على إحصائيات البوتات المنصبة"""
    data = load_data('deployed_bots', {})
    total = len(data)
    running = sum(1 for bot in data.values() if bot.get('status') == 'running')
    return {'total': total, 'running': running}


def add_pending_deployment(session_enc: str, bot_name: str, user_info: dict) -> Optional[str]:
    """إنشاء تنصيب معلق جديد"""
    data = load_data('pending_deployments', {})
    
    deployment_id = str(uuid.uuid4())[:8]
    now = datetime.now()
    expires = now + timedelta(hours=24)
    
    data[deployment_id] = {
        'id': deployment_id,
        'session_enc': session_enc,
        'bot_name': bot_name,
        'user_id': user_info.get('user_id'),
        'user_username': user_info.get('user_username', ''),
        'status': 'pending_token',
        'created_at': now.isoformat(),
        'expires_at': expires.isoformat()
    }
    
    if save_data('pending_deployments', data):
        return deployment_id
    return None


def get_pending_deployment(deployment_id: str) -> Optional[Dict]:
    """الحصول على تنصيب معلق"""
    data = load_data('pending_deployments', {})
    return data.get(deployment_id)


def update_pending_deployment(deployment_id: str, updates: dict) -> bool:
    """تحديث تنصيب معلق"""
    data = load_data('pending_deployments', {})
    if deployment_id in data:
        data[deployment_id].update(updates)
        return save_data('pending_deployments', data)
    return False


def delete_pending_deployment(deployment_id: str) -> bool:
    """حذف تنصيب معلق"""
    data = load_data('pending_deployments', {})
    if deployment_id in data:
        del data[deployment_id]
        return save_data('pending_deployments', data)
    return False


def complete_deployment(deployment_id: str, bot_token_enc: str) -> Optional[str]:
    """إكمال التنصيب"""
    pending = get_pending_deployment(deployment_id)
    if not pending:
        return None
    
    bot_id = add_deployed_bot(
        bot_name=pending['bot_name'],
        session_string=pending['session_enc'],
        bot_token=bot_token_enc,
        process_id=0
    )
    
    if bot_id:
        delete_pending_deployment(deployment_id)
        return bot_id
    
    return None


def cleanup_expired_deployments() -> int:
    """حذف التنصيبات المنتهية الصلاحية"""
    data = load_data('pending_deployments', {})
    now = datetime.now()
    
    expired = []
    for dep_id, dep in data.items():
        try:
            expires_at = datetime.fromisoformat(dep.get('expires_at', ''))
            if now > expires_at:
                expired.append(dep_id)
        except:
            pass
    
    for dep_id in expired:
        del data[dep_id]
    
    if expired:
        save_data('pending_deployments', data)
        print(f"🗑️ تم حذف {len(expired)} تنصيب منتهي الصلاحية")
    
    return len(expired)


def get_all_pending_deployments() -> List[Dict[str, Any]]:
    """الحصول على جميع التنصيبات المعلقة"""
    data = load_data('pending_deployments', {})
    return list(data.values())


def get_pending_deployments_count() -> Dict[str, int]:
    """الحصول على إحصائيات التنصيبات المعلقة"""
    data = load_data('pending_deployments', {})
    total = len(data)
    pending_token = sum(1 for d in data.values() if d.get('status') == 'pending_token')
    processing = sum(1 for d in data.values() if d.get('status') == 'processing')
    return {'total': total, 'pending_token': pending_token, 'processing': processing}


print("✅ نظام التخزين JSON جاهز للعمل")
