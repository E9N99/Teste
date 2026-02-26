#!/usr/bin/env python3
"""
نظام التحميل المتوازي للمميزات
يسرع تحميل المميزات من 5-7 ثواني إلى 0.5-1 ثانية
"""

import asyncio
import importlib
import time
from typing import Dict, List, Tuple, Optional, Callable
from concurrent.futures import ThreadPoolExecutor
import threading

class FeatureLoader:
    """محمل المميزات المتوازي مع Lazy Loading"""
    
    def __init__(self):
        self.loaded_features = {}
        self.loading_times = {}
        self.lock = threading.Lock()
        self.executor = ThreadPoolExecutor(max_workers=10)
        
        self.core_features = [
            'المميزات.handler_registry',
        ]
        
        self.optional_features = {
            'broadcast_azkar': 'المميزات.الاذاعة_والاذكار',
            'conversion_copy': 'المميزات.التحويل_والنسخ',
            'voice_music': 'المميزات.الميوزك_الصوتي',
            'pm_protection': 'المميزات.حماية_الخاص',
            'story_download': 'المميزات.تحميل_الاستوري',
            'group_greeting': 'المميزات.الترحيب_الجماعي',
            'impersonation': 'المميزات.الانتحال',
            'user_info': 'المميزات.امر_كشف',
            'voice_stamps': 'المميزات.البصمات_الصوتية',
            'avatars_content': 'المميزات.الافتارات_والمحتوى',
            'secret_whispers': 'المميزات.الهمسات_السرية',
            'fake_hacking': 'المميزات.التهكير_المزحي',
            'time_commands': 'المميزات.الاوامر_الوقتية',
            'tag_mention': 'المميزات.التاك_والمنشن',
            'save_disappearing': 'المميزات.حفظ_الذاتية',
            'group_protection': 'المميزات.حماية_الكروب',
            'raise_commands': 'المميزات.اوامر_الرفع',
            'subscription': 'المميزات.الاشتراك_الاجباري',
            'templates_changer': 'المميزات.تغيير_الكليشات',
            'bank_system': 'المميزات.م32',
        }
    
    def _load_feature_sync(self, name: str, module_path: str) -> Tuple[str, bool, Optional[any], float]:
        """تحميل ميزة واحدة بشكل متزامن"""
        start_time = time.time()
        
        try:
            module = importlib.import_module(module_path)
            
            init_func = None
            if hasattr(module, 'init_feature'):
                init_func = module.init_feature
            elif hasattr(module, 'initialize_pm_protection'):
                init_func = module.initialize_pm_protection
            elif hasattr(module, 'setup_handlers'):
                init_func = module.setup_handlers
            
            load_time = time.time() - start_time
            
            return (name, True, {'module': module, 'init': init_func}, load_time)
        
        except ImportError as e:
            load_time = time.time() - start_time
            return (name, False, str(e), load_time)
    
    async def load_core_features_parallel(self) -> Dict[str, bool]:
        """تحميل المميزات الأساسية بشكل متوازي"""
        loop = asyncio.get_event_loop()
        
        tasks = []
        for module_path in self.core_features:
            name = module_path.split('.')[-1]
            task = loop.run_in_executor(
                self.executor,
                self._load_feature_sync,
                name, module_path
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        loaded = {}
        for result in results:
            if isinstance(result, Exception):
                continue
            
            name, success, data, load_time = result
            loaded[name] = success
            
            if success:
                self.loaded_features[name] = data
                self.loading_times[name] = load_time
                print(f"✅ تم تحميل {name} ({load_time:.3f}s)")
            else:
                print(f"⚠️ فشل تحميل {name}: {data}")
        
        return loaded
    
    async def load_optional_features_parallel(self, features_to_load: Optional[List[str]] = None) -> Dict[str, bool]:
        """تحميل المميزات الاختيارية بشكل متوازي"""
        loop = asyncio.get_event_loop()
        
        if features_to_load is None:
            features_to_load = list(self.optional_features.keys())
        
        tasks = []
        for name in features_to_load:
            if name in self.loaded_features:
                continue
            
            module_path = self.optional_features.get(name)
            if module_path:
                task = loop.run_in_executor(
                    self.executor,
                    self._load_feature_sync,
                    name, module_path
                )
                tasks.append(task)
        
        if not tasks:
            return {}
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        loaded = {}
        for result in results:
            if isinstance(result, Exception):
                continue
            
            name, success, data, load_time = result
            loaded[name] = success
            
            if success:
                self.loaded_features[name] = data
                self.loading_times[name] = load_time
                print(f"✅ تم تحميل {name} ({load_time:.3f}s)")
            else:
                print(f"⚠️ فشل تحميل {name}: {data}")
        
        return loaded
    
    def load_feature_lazy(self, name: str) -> Optional[Dict]:
        """تحميل ميزة واحدة عند الطلب (Lazy Loading)"""
        if name in self.loaded_features:
            return self.loaded_features[name]
        
        module_path = self.optional_features.get(name)
        if not module_path:
            return None
        
        _, success, data, load_time = self._load_feature_sync(name, module_path)
        
        if success:
            self.loaded_features[name] = data
            self.loading_times[name] = load_time
            print(f"⚡ تحميل تلقائي: {name} ({load_time:.3f}s)")
            return data
        else:
            print(f"⚠️ فشل التحميل التلقائي لـ {name}: {data}")
            return None
    
    def get_feature(self, name: str) -> Optional[Dict]:
        """الحصول على ميزة (مع تحميل تلقائي إذا لم تكن محملة)"""
        if name in self.loaded_features:
            return self.loaded_features[name]
        
        return self.load_feature_lazy(name)
    
    def is_feature_loaded(self, name: str) -> bool:
        """التحقق من تحميل ميزة"""
        return name in self.loaded_features
    
    def get_loading_stats(self) -> Dict:
        """إحصائيات التحميل"""
        total_time = sum(self.loading_times.values())
        loaded_count = len(self.loaded_features)
        
        return {
            'loaded_features': loaded_count,
            'total_features': len(self.core_features) + len(self.optional_features),
            'total_loading_time': f"{total_time:.3f}s",
            'average_loading_time': f"{total_time/loaded_count if loaded_count > 0 else 0:.3f}s",
            'features': list(self.loaded_features.keys())
        }
    
    def shutdown(self):
        """إغلاق المحمل"""
        self.executor.shutdown(wait=True)

feature_loader = FeatureLoader()

async def init_all_features_fast():
    """تهيئة جميع المميزات بأقصى سرعة"""
    start_time = time.time()
    
    print("🚀 بدء التحميل المتوازي للمميزات...")
    
    core_loaded = await feature_loader.load_core_features_parallel()
    print(f"✅ تم تحميل {len(core_loaded)} ميزة أساسية")
    
    optional_loaded = await feature_loader.load_optional_features_parallel()
    print(f"✅ تم تحميل {len(optional_loaded)} ميزة اختيارية")
    
    total_time = time.time() - start_time
    
    stats = feature_loader.get_loading_stats()
    print(f"\n📊 إحصائيات التحميل:")
    print(f"   • المميزات المحملة: {stats['loaded_features']}/{stats['total_features']}")
    print(f"   • الوقت الإجمالي: {total_time:.3f}s")
    print(f"   • متوسط وقت التحميل: {stats['average_loading_time']}")
    
    return stats

if __name__ == "__main__":
    asyncio.run(init_all_features_fast())
