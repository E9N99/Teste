#!/usr/bin/env python3
"""
نظام تحسين الاستعلامات والعمليات
يزيل التكرار ويحسن الأداء بشكل ذكي
"""

import functools
import hashlib
import time
from typing import Any, Callable, Dict, Optional
import asyncio
from collections import defaultdict

class QueryOptimizer:
    """محسن الاستعلامات مع منع التكرار"""
    
    def __init__(self):
        self.query_cache = {}
        self.query_stats = defaultdict(lambda: {'count': 0, 'total_time': 0})
        self.dedup_cache = {}
        self.pending_queries = {}
    
    def cache_query(self, ttl: int = 60):
        """decorator لتخزين نتائج الاستعلامات مؤقتاً"""
        def decorator(func: Callable):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                if cache_key in self.query_cache:
                    cached_data, cached_time = self.query_cache[cache_key]
                    if time.time() - cached_time < ttl:
                        return cached_data
                
                result = await func(*args, **kwargs)
                self.query_cache[cache_key] = (result, time.time())
                return result
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                if cache_key in self.query_cache:
                    cached_data, cached_time = self.query_cache[cache_key]
                    if time.time() - cached_time < ttl:
                        return cached_data
                
                result = func(*args, **kwargs)
                self.query_cache[cache_key] = (result, time.time())
                return result
            
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        
        return decorator
    
    def deduplicate_request(self):
        """منع تنفيذ نفس الطلب أكثر من مرة في نفس الوقت"""
        def decorator(func: Callable):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                request_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                if request_key in self.pending_queries:
                    return await self.pending_queries[request_key]
                
                task = asyncio.create_task(func(*args, **kwargs))
                self.pending_queries[request_key] = task
                
                try:
                    result = await task
                    return result
                finally:
                    if request_key in self.pending_queries:
                        del self.pending_queries[request_key]
            
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return func
        
        return decorator
    
    def track_performance(self):
        """تتبع أداء الدوال"""
        def decorator(func: Callable):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                start_time = time.time()
                result = await func(*args, **kwargs)
                elapsed = time.time() - start_time
                
                self.query_stats[func.__name__]['count'] += 1
                self.query_stats[func.__name__]['total_time'] += elapsed
                
                return result
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                start_time = time.time()
                result = func(*args, **kwargs)
                elapsed = time.time() - start_time
                
                self.query_stats[func.__name__]['count'] += 1
                self.query_stats[func.__name__]['total_time'] += elapsed
                
                return result
            
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        
        return decorator
    
    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """توليد مفتاح فريد للـ cache"""
        key_data = f"{func_name}:{str(args)}:{str(sorted(kwargs.items()))}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get_performance_report(self) -> Dict:
        """تقرير الأداء"""
        report = {}
        
        for func_name, stats in self.query_stats.items():
            count = stats['count']
            total_time = stats['total_time']
            avg_time = total_time / count if count > 0 else 0
            
            report[func_name] = {
                'calls': count,
                'total_time': f"{total_time:.3f}s",
                'avg_time': f"{avg_time:.3f}s"
            }
        
        return report
    
    def clear_cache(self):
        """مسح الـ cache"""
        self.query_cache.clear()
        self.dedup_cache.clear()

class BatchProcessor:
    """معالج الدفعات لتجميع العمليات المتشابهة"""
    
    def __init__(self, batch_size: int = 50, batch_timeout: float = 0.1):
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        self.batches = defaultdict(list)
        self.batch_tasks = {}
    
    async def add_to_batch(self, batch_name: str, item: Any, processor: Callable):
        """إضافة عنصر لدفعة المعالجة"""
        self.batches[batch_name].append(item)
        
        if batch_name not in self.batch_tasks:
            self.batch_tasks[batch_name] = asyncio.create_task(
                self._process_batch_delayed(batch_name, processor)
            )
        
        if len(self.batches[batch_name]) >= self.batch_size:
            await self._process_batch_now(batch_name, processor)
    
    async def _process_batch_delayed(self, batch_name: str, processor: Callable):
        """معالجة الدفعة بعد فترة انتظار"""
        await asyncio.sleep(self.batch_timeout)
        await self._process_batch_now(batch_name, processor)
    
    async def _process_batch_now(self, batch_name: str, processor: Callable):
        """معالجة الدفعة فوراً"""
        if batch_name in self.batch_tasks:
            self.batch_tasks[batch_name].cancel()
            del self.batch_tasks[batch_name]
        
        if self.batches[batch_name]:
            items = self.batches[batch_name].copy()
            self.batches[batch_name].clear()
            
            await processor(items)
    
    async def flush_all(self, processors: Dict[str, Callable]):
        """تفريغ جميع الدفعات"""
        for batch_name, processor in processors.items():
            if self.batches[batch_name]:
                await self._process_batch_now(batch_name, processor)

optimizer = QueryOptimizer()
batch_processor = BatchProcessor()

async def optimized_user_update(user_id: str, **kwargs):
    """تحديث بيانات المستخدم بشكل محسّن"""
    from db_manager import db_manager
    
    async def process_updates(updates):
        for user_id, data in updates:
            db_manager.update_user(user_id, **data)
    
    await batch_processor.add_to_batch('user_updates', (user_id, kwargs), process_updates)

async def optimized_bank_update(user_id: str, **kwargs):
    """تحديث بيانات البنك بشكل محسّن"""
    from db_manager import db_manager
    
    async def process_updates(updates):
        for user_id, data in updates:
            db_manager.update_bank_account(user_id, **data)
    
    await batch_processor.add_to_batch('bank_updates', (user_id, kwargs), process_updates)

def get_optimization_stats() -> Dict:
    """الحصول على إحصائيات التحسين"""
    return {
        'query_performance': optimizer.get_performance_report(),
        'cache_size': len(optimizer.query_cache),
        'pending_batches': {k: len(v) for k, v in batch_processor.batches.items()}
    }
