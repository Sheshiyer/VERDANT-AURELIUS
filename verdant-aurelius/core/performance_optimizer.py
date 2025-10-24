"""
Performance Optimization System for Content Manufacturing Pipeline
Implements caching, async operations, resource management, and performance monitoring
"""

import asyncio
import time
import threading
import weakref
from typing import Dict, Any, Optional, List, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json
import pickle
import hashlib
import psutil
import gc
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import functools
import logging
from datetime import datetime, timedelta


class CacheStrategy(Enum):
    """Cache eviction strategies"""
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    TTL = "ttl"  # Time To Live
    FIFO = "fifo"  # First In, First Out


class ResourceType(Enum):
    """System resource types"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"


class OptimizationLevel(Enum):
    """Performance optimization levels"""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    value: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    ttl_seconds: Optional[int] = None
    size_bytes: int = 0
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        if self.ttl_seconds is None:
            return False
        return datetime.now() > self.created_at + timedelta(seconds=self.ttl_seconds)
    
    def touch(self):
        """Update access metadata"""
        self.last_accessed = datetime.now()
        self.access_count += 1


@dataclass
class ResourceMetrics:
    """System resource usage metrics"""
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    disk_usage_percent: float
    available_memory_mb: float
    load_average: Tuple[float, float, float]
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class PerformanceProfile:
    """Performance optimization profile"""
    name: str
    cache_size_mb: int
    max_concurrent_tasks: int
    thread_pool_size: int
    process_pool_size: int
    cache_strategy: CacheStrategy
    optimization_level: OptimizationLevel
    enable_compression: bool = True
    enable_prefetching: bool = True
    gc_threshold: int = 1000


class IntelligentCache:
    """Intelligent caching system with multiple eviction strategies"""
    
    def __init__(
        self,
        max_size_mb: int = 100,
        strategy: CacheStrategy = CacheStrategy.LRU,
        default_ttl: Optional[int] = None
    ):
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.strategy = strategy
        self.default_ttl = default_ttl
        self._cache: Dict[str, CacheEntry] = {}
        self._current_size = 0
        self._lock = threading.RLock()
        self._stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'size_bytes': 0
        }
    
    def _calculate_size(self, obj: Any) -> int:
        """Calculate object size in bytes"""
        try:
            return len(pickle.dumps(obj))
        except:
            # Fallback for non-serializable objects
            return len(str(obj).encode('utf-8'))
    
    def _generate_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments"""
        key_data = str(args) + str(sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _evict_entries(self, required_space: int):
        """Evict entries based on strategy"""
        with self._lock:
            if self.strategy == CacheStrategy.LRU:
                # Remove least recently used
                sorted_entries = sorted(
                    self._cache.items(),
                    key=lambda x: x[1].last_accessed
                )
            elif self.strategy == CacheStrategy.LFU:
                # Remove least frequently used
                sorted_entries = sorted(
                    self._cache.items(),
                    key=lambda x: x[1].access_count
                )
            elif self.strategy == CacheStrategy.FIFO:
                # Remove oldest entries
                sorted_entries = sorted(
                    self._cache.items(),
                    key=lambda x: x[1].created_at
                )
            else:  # TTL
                # Remove expired entries first, then oldest
                expired = [(k, v) for k, v in self._cache.items() if v.is_expired()]
                if expired:
                    sorted_entries = expired
                else:
                    sorted_entries = sorted(
                        self._cache.items(),
                        key=lambda x: x[1].created_at
                    )
            
            freed_space = 0
            for key, entry in sorted_entries:
                if freed_space >= required_space:
                    break
                
                freed_space += entry.size_bytes
                self._current_size -= entry.size_bytes
                del self._cache[key]
                self._stats['evictions'] += 1
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                
                # Check if expired
                if entry.is_expired():
                    del self._cache[key]
                    self._current_size -= entry.size_bytes
                    self._stats['misses'] += 1
                    return None
                
                entry.touch()
                self._stats['hits'] += 1
                return entry.value
            
            self._stats['misses'] += 1
            return None
    
    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Put value in cache"""
        with self._lock:
            size = self._calculate_size(value)
            
            # Check if value is too large
            if size > self.max_size_bytes:
                return False
            
            # Evict if necessary
            available_space = self.max_size_bytes - self._current_size
            if size > available_space:
                self._evict_entries(size - available_space)
            
            # Remove existing entry if present
            if key in self._cache:
                old_entry = self._cache[key]
                self._current_size -= old_entry.size_bytes
            
            # Create new entry
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                ttl_seconds=ttl or self.default_ttl,
                size_bytes=size
            )
            
            self._cache[key] = entry
            self._current_size += size
            self._stats['size_bytes'] = self._current_size
            
            return True
    
    def invalidate(self, key: str) -> bool:
        """Remove entry from cache"""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                self._current_size -= entry.size_bytes
                del self._cache[key]
                return True
            return False
    
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()
            self._current_size = 0
            self._stats['size_bytes'] = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_requests = self._stats['hits'] + self._stats['misses']
            hit_rate = self._stats['hits'] / total_requests if total_requests > 0 else 0
            
            return {
                **self._stats,
                'entries': len(self._cache),
                'hit_rate': hit_rate,
                'size_mb': self._current_size / 1024 / 1024
            }


class AsyncTaskManager:
    """Manages async task execution with concurrency limits"""
    
    def __init__(self, max_concurrent_tasks: int = 50):
        self.max_concurrent_tasks = max_concurrent_tasks
        self._semaphore = asyncio.Semaphore(max_concurrent_tasks)
        self._active_tasks: Dict[str, asyncio.Task] = {}
        self._task_results: Dict[str, Any] = {}
        self._lock = asyncio.Lock()
    
    async def execute_task(
        self,
        task_id: str,
        coro: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async task with concurrency control"""
        async with self._semaphore:
            async with self._lock:
                if task_id in self._active_tasks:
                    # Task already running, wait for it
                    return await self._active_tasks[task_id]
            
            try:
                # Create and execute task
                task = asyncio.create_task(coro(*args, **kwargs))
                
                async with self._lock:
                    self._active_tasks[task_id] = task
                
                result = await task
                
                async with self._lock:
                    self._task_results[task_id] = result
                    if task_id in self._active_tasks:
                        del self._active_tasks[task_id]
                
                return result
                
            except Exception as e:
                async with self._lock:
                    if task_id in self._active_tasks:
                        del self._active_tasks[task_id]
                raise e
    
    async def execute_batch(
        self,
        tasks: List[Tuple[str, Callable, tuple, dict]],
        return_exceptions: bool = True
    ) -> List[Any]:
        """Execute batch of tasks concurrently"""
        coroutines = []
        
        for task_id, coro, args, kwargs in tasks:
            coroutines.append(
                self.execute_task(task_id, coro, *args, **kwargs)
            )
        
        return await asyncio.gather(*coroutines, return_exceptions=return_exceptions)
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get status of a specific task"""
        async with self._lock:
            if task_id in self._active_tasks:
                task = self._active_tasks[task_id]
                return {
                    'status': 'running',
                    'done': task.done(),
                    'cancelled': task.cancelled()
                }
            elif task_id in self._task_results:
                return {
                    'status': 'completed',
                    'result': self._task_results[task_id]
                }
            else:
                return {'status': 'not_found'}
    
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task"""
        async with self._lock:
            if task_id in self._active_tasks:
                task = self._active_tasks[task_id]
                task.cancel()
                del self._active_tasks[task_id]
                return True
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get task manager statistics"""
        return {
            'active_tasks': len(self._active_tasks),
            'completed_tasks': len(self._task_results),
            'max_concurrent': self.max_concurrent_tasks,
            'available_slots': self._semaphore._value
        }


class ResourceMonitor:
    """Monitors system resource usage"""
    
    def __init__(self, monitoring_interval: float = 1.0):
        self.monitoring_interval = monitoring_interval
        self._monitoring = False
        self._metrics_history: List[ResourceMetrics] = []
        self._max_history = 1000
        self._monitor_task: Optional[asyncio.Task] = None
        self._callbacks: List[Callable[[ResourceMetrics], None]] = []
    
    def add_callback(self, callback: Callable[[ResourceMetrics], None]):
        """Add callback for resource metrics updates"""
        self._callbacks.append(callback)
    
    def get_current_metrics(self) -> ResourceMetrics:
        """Get current system resource metrics"""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        try:
            load_avg = psutil.getloadavg()
        except AttributeError:
            # Windows doesn't have getloadavg
            load_avg = (0.0, 0.0, 0.0)
        
        return ResourceMetrics(
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_used_mb=memory.used / 1024 / 1024,
            disk_usage_percent=disk.percent,
            available_memory_mb=memory.available / 1024 / 1024,
            load_average=load_avg
        )
    
    async def start_monitoring(self):
        """Start resource monitoring"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
    
    async def stop_monitoring(self):
        """Stop resource monitoring"""
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
    
    async def _monitor_loop(self):
        """Main monitoring loop"""
        while self._monitoring:
            try:
                metrics = self.get_current_metrics()
                
                # Store metrics
                self._metrics_history.append(metrics)
                if len(self._metrics_history) > self._max_history:
                    self._metrics_history.pop(0)
                
                # Notify callbacks
                for callback in self._callbacks:
                    try:
                        callback(metrics)
                    except Exception as e:
                        logging.warning(f"Resource monitor callback error: {e}")
                
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                logging.error(f"Resource monitoring error: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    def get_metrics_history(self, duration_minutes: int = 10) -> List[ResourceMetrics]:
        """Get metrics history for specified duration"""
        cutoff_time = datetime.now() - timedelta(minutes=duration_minutes)
        return [m for m in self._metrics_history if m.timestamp >= cutoff_time]
    
    def get_average_metrics(self, duration_minutes: int = 5) -> Optional[ResourceMetrics]:
        """Get average metrics over specified duration"""
        history = self.get_metrics_history(duration_minutes)
        if not history:
            return None
        
        avg_cpu = sum(m.cpu_percent for m in history) / len(history)
        avg_memory = sum(m.memory_percent for m in history) / len(history)
        avg_memory_used = sum(m.memory_used_mb for m in history) / len(history)
        avg_disk = sum(m.disk_usage_percent for m in history) / len(history)
        avg_available_memory = sum(m.available_memory_mb for m in history) / len(history)
        
        return ResourceMetrics(
            cpu_percent=avg_cpu,
            memory_percent=avg_memory,
            memory_used_mb=avg_memory_used,
            disk_usage_percent=avg_disk,
            available_memory_mb=avg_available_memory,
            load_average=(0.0, 0.0, 0.0)  # Load average doesn't make sense as average
        )


class PerformanceOptimizer:
    """Main performance optimization system"""
    
    def __init__(self, profile: Optional[PerformanceProfile] = None):
        self.profile = profile or self._get_default_profile()
        
        # Initialize components
        self.cache = IntelligentCache(
            max_size_mb=self.profile.cache_size_mb,
            strategy=self.profile.cache_strategy
        )
        
        self.task_manager = AsyncTaskManager(
            max_concurrent_tasks=self.profile.max_concurrent_tasks
        )
        
        self.resource_monitor = ResourceMonitor()
        
        # Thread and process pools
        self.thread_pool = ThreadPoolExecutor(
            max_workers=self.profile.thread_pool_size
        )
        self.process_pool = ProcessPoolExecutor(
            max_workers=self.profile.process_pool_size
        )
        
        # Performance tracking
        self._operation_times: Dict[str, List[float]] = {}
        self._gc_counter = 0
        
        # Setup resource monitoring callbacks
        self.resource_monitor.add_callback(self._handle_resource_metrics)
    
    def _get_default_profile(self) -> PerformanceProfile:
        """Get default performance profile based on system resources"""
        memory_gb = psutil.virtual_memory().total / 1024 / 1024 / 1024
        cpu_count = psutil.cpu_count()
        
        if memory_gb >= 16 and cpu_count >= 8:
            optimization_level = OptimizationLevel.AGGRESSIVE
            cache_size = 500
            max_tasks = 100
        elif memory_gb >= 8 and cpu_count >= 4:
            optimization_level = OptimizationLevel.BALANCED
            cache_size = 200
            max_tasks = 50
        else:
            optimization_level = OptimizationLevel.CONSERVATIVE
            cache_size = 100
            max_tasks = 25
        
        return PerformanceProfile(
            name="auto_detected",
            cache_size_mb=cache_size,
            max_concurrent_tasks=max_tasks,
            thread_pool_size=min(cpu_count * 2, 16),
            process_pool_size=min(cpu_count, 8),
            cache_strategy=CacheStrategy.LRU,
            optimization_level=optimization_level
        )
    
    def _handle_resource_metrics(self, metrics: ResourceMetrics):
        """Handle resource metrics updates"""
        # Adjust performance based on resource usage
        if metrics.memory_percent > 85:
            # High memory usage - trigger garbage collection
            gc.collect()
            
            # Reduce cache size temporarily
            if hasattr(self.cache, '_current_size'):
                target_size = self.cache.max_size_bytes * 0.7
                if self.cache._current_size > target_size:
                    self.cache._evict_entries(
                        self.cache._current_size - target_size
                    )
        
        if metrics.cpu_percent > 90:
            # High CPU usage - reduce concurrent tasks
            if self.task_manager.max_concurrent_tasks > 10:
                self.task_manager.max_concurrent_tasks = max(
                    10, self.task_manager.max_concurrent_tasks - 5
                )
    
    def cached(
        self,
        ttl: Optional[int] = None,
        key_func: Optional[Callable] = None
    ):
        """Decorator for caching function results"""
        def decorator(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = self.cache._generate_key(func.__name__, *args, **kwargs)
                
                # Try to get from cache
                result = self.cache.get(cache_key)
                if result is not None:
                    return result
                
                # Execute function
                start_time = time.perf_counter()
                result = await func(*args, **kwargs)
                execution_time = time.perf_counter() - start_time
                
                # Store in cache
                self.cache.put(cache_key, result, ttl)
                
                # Track performance
                self._track_operation_time(func.__name__, execution_time)
                
                return result
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    cache_key = self.cache._generate_key(func.__name__, *args, **kwargs)
                
                # Try to get from cache
                result = self.cache.get(cache_key)
                if result is not None:
                    return result
                
                # Execute function
                start_time = time.perf_counter()
                result = func(*args, **kwargs)
                execution_time = time.perf_counter() - start_time
                
                # Store in cache
                self.cache.put(cache_key, result, ttl)
                
                # Track performance
                self._track_operation_time(func.__name__, execution_time)
                
                return result
            
            return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        
        return decorator
    
    def _track_operation_time(self, operation: str, execution_time: float):
        """Track operation execution time"""
        if operation not in self._operation_times:
            self._operation_times[operation] = []
        
        self._operation_times[operation].append(execution_time)
        
        # Keep only recent measurements
        if len(self._operation_times[operation]) > 100:
            self._operation_times[operation] = self._operation_times[operation][-50:]
        
        # Trigger garbage collection periodically
        self._gc_counter += 1
        if self._gc_counter >= self.profile.gc_threshold:
            gc.collect()
            self._gc_counter = 0
    
    async def execute_optimized(
        self,
        task_id: str,
        coro: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute task with optimization"""
        return await self.task_manager.execute_task(task_id, coro, *args, **kwargs)
    
    async def execute_in_thread(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute CPU-bound function in thread pool"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.thread_pool, func, *args, **kwargs)
    
    async def execute_in_process(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute CPU-intensive function in process pool"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.process_pool, func, *args, **kwargs)
    
    async def start_monitoring(self):
        """Start performance monitoring"""
        await self.resource_monitor.start_monitoring()
    
    async def stop_monitoring(self):
        """Stop performance monitoring"""
        await self.resource_monitor.stop_monitoring()
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        cache_stats = self.cache.get_stats()
        task_stats = self.task_manager.get_stats()
        current_metrics = self.resource_monitor.get_current_metrics()
        
        # Calculate operation statistics
        operation_stats = {}
        for operation, times in self._operation_times.items():
            if times:
                operation_stats[operation] = {
                    'count': len(times),
                    'avg_time': sum(times) / len(times),
                    'min_time': min(times),
                    'max_time': max(times),
                    'total_time': sum(times)
                }
        
        return {
            'cache': cache_stats,
            'tasks': task_stats,
            'resources': {
                'cpu_percent': current_metrics.cpu_percent,
                'memory_percent': current_metrics.memory_percent,
                'memory_used_mb': current_metrics.memory_used_mb,
                'available_memory_mb': current_metrics.available_memory_mb
            },
            'operations': operation_stats,
            'profile': {
                'name': self.profile.name,
                'optimization_level': self.profile.optimization_level.value,
                'cache_size_mb': self.profile.cache_size_mb,
                'max_concurrent_tasks': self.profile.max_concurrent_tasks
            }
        }
    
    async def optimize_system(self):
        """Perform system optimization"""
        # Clear expired cache entries
        expired_keys = []
        for key, entry in self.cache._cache.items():
            if entry.is_expired():
                expired_keys.append(key)
        
        for key in expired_keys:
            self.cache.invalidate(key)
        
        # Force garbage collection
        gc.collect()
        
        # Adjust performance based on current metrics
        current_metrics = self.resource_monitor.get_current_metrics()
        
        if current_metrics.memory_percent > 80:
            # Reduce cache size
            new_size = int(self.profile.cache_size_mb * 0.8)
            self.cache.max_size_bytes = new_size * 1024 * 1024
        
        if current_metrics.cpu_percent > 85:
            # Reduce concurrent tasks
            self.task_manager.max_concurrent_tasks = max(
                10, int(self.task_manager.max_concurrent_tasks * 0.8)
            )
    
    async def cleanup(self):
        """Cleanup resources"""
        await self.stop_monitoring()
        self.thread_pool.shutdown(wait=True)
        self.process_pool.shutdown(wait=True)
        self.cache.clear()


# Global performance optimizer instance
_global_optimizer: Optional[PerformanceOptimizer] = None


def get_optimizer() -> PerformanceOptimizer:
    """Get global performance optimizer instance"""
    global _global_optimizer
    if _global_optimizer is None:
        _global_optimizer = PerformanceOptimizer()
    return _global_optimizer


def cached(ttl: Optional[int] = None, key_func: Optional[Callable] = None):
    """Global caching decorator"""
    return get_optimizer().cached(ttl=ttl, key_func=key_func)


async def execute_optimized(task_id: str, coro: Callable, *args, **kwargs) -> Any:
    """Execute task with global optimizer"""
    return await get_optimizer().execute_optimized(task_id, coro, *args, **kwargs)


if __name__ == "__main__":
    # Example usage
    async def main():
        optimizer = PerformanceOptimizer()
        await optimizer.start_monitoring()
        
        # Example cached function
        @optimizer.cached(ttl=300)
        async def expensive_operation(data: str) -> str:
            await asyncio.sleep(1)  # Simulate expensive operation
            return f"Processed: {data}"
        
        # Test caching
        start_time = time.perf_counter()
        result1 = await expensive_operation("test_data")
        first_call_time = time.perf_counter() - start_time
        
        start_time = time.perf_counter()
        result2 = await expensive_operation("test_data")  # Should be cached
        second_call_time = time.perf_counter() - start_time
        
        print(f"First call: {first_call_time:.3f}s")
        print(f"Second call (cached): {second_call_time:.3f}s")
        print(f"Performance stats: {optimizer.get_performance_stats()}")
        
        await optimizer.cleanup()
    
    asyncio.run(main())