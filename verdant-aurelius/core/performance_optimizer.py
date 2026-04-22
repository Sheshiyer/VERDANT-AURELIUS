"""
Performance Optimization System for Verdant Aurelius Content Manufacturing Pipeline

This module provides comprehensive performance optimization including:
- Intelligent caching with multiple strategies
- Resource monitoring and management
- Asynchronous task optimization
- Adaptive performance profiling
- Memory and CPU optimization
- Integration with external monitoring systems
"""

import asyncio
import gc
import logging
import psutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable, Union, Tuple
from collections import defaultdict, deque

# External integrations (with fallbacks)
try:
    from .performance_monitor import PerformanceMonitor
except ImportError:
    PerformanceMonitor = None

try:
    from .async_task_manager import AsyncTaskManager as ExternalAsyncTaskManager
except ImportError:
    ExternalAsyncTaskManager = None

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache optimization strategies"""
    CONSERVATIVE = "conservative"  # Minimal caching, low memory usage
    BALANCED = "balanced"         # Balanced caching strategy
    AGGRESSIVE = "aggressive"     # Maximum caching for performance
    SMART = "smart"              # AI-driven adaptive caching


class ResourceType(Enum):
    """System resource types"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"


class OptimizationLevel(Enum):
    """Performance optimization levels"""
    MINIMAL = "minimal"
    STANDARD = "standard"
    AGGRESSIVE = "aggressive"
    MAXIMUM = "maximum"


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    value: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    size_bytes: int = 0
    ttl: Optional[float] = None
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        if self.ttl is None:
            return False
        return (datetime.now() - self.created_at).total_seconds() > self.ttl
    
    def update_access(self):
        """Update access metadata"""
        self.last_accessed = datetime.now()
        self.access_count += 1


@dataclass
class ResourceMetrics:
    """System resource metrics"""
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    memory_available_mb: float
    disk_io_rate: float
    network_io_rate: float
    load_average: Tuple[float, float, float]
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class PerformanceProfile:
    """Performance optimization profile"""
    name: str
    cache_strategy: CacheStrategy
    max_concurrent_tasks: int
    resource_limits: Dict[ResourceType, float]
    optimization_interval: float
    adaptive_scaling: bool
    cache_size_mb: int = 100
    thread_pool_size: int = 4
    process_pool_size: int = 2


class IntelligentCache:
    """Intelligent caching system with multiple strategies"""
    
    def __init__(self, max_size: int = 1000, ttl: float = 3600, 
                 strategy: CacheStrategy = CacheStrategy.BALANCED):
        self.max_size = max_size
        self.default_ttl = ttl
        self.strategy = strategy
        
        self._cache: Dict[str, CacheEntry] = {}
        self._access_order = deque()  # For LRU
        self._lock = threading.RLock()
        
        # Statistics
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                self._misses += 1
                return None
                
            if entry.is_expired():
                del self._cache[key]
                self._misses += 1
                return None
                
            # Update access metadata
            entry.update_access()
            self._hits += 1
            
            # Update LRU order
            if key in self._access_order:
                self._access_order.remove(key)
            self._access_order.append(key)
            
            return entry.value
    
    async def set(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        """Set value in cache"""
        with self._lock:
            # Calculate size (rough estimate)
            size_bytes = self._estimate_size(value)
            
            # Check if we need to evict
            if len(self._cache) >= self.max_size and key not in self._cache:
                await self._evict_entries()
            
            # Create cache entry
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                size_bytes=size_bytes,
                ttl=ttl or self.default_ttl
            )
            
            self._cache[key] = entry
            
            # Update access order
            if key in self._access_order:
                self._access_order.remove(key)
            self._access_order.append(key)
            
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                if key in self._access_order:
                    self._access_order.remove(key)
                return True
            return False
    
    async def clear(self) -> int:
        """Clear all cache entries"""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            self._access_order.clear()
            return count
    
    async def clear_expired(self) -> int:
        """Clear expired entries"""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                del self._cache[key]
                if key in self._access_order:
                    self._access_order.remove(key)
            
            return len(expired_keys)
    
    async def cleanup_expired(self):
        """Cleanup expired entries (alias for clear_expired)"""
        return await self.clear_expired()
    
    async def _evict_entries(self):
        """Evict entries based on strategy"""
        if not self._cache:
            return
            
        if self.strategy == CacheStrategy.CONSERVATIVE:
            # Evict oldest entries
            keys_to_evict = list(self._access_order)[:len(self._cache) // 4]
        elif self.strategy == CacheStrategy.AGGRESSIVE:
            # Evict least recently used
            keys_to_evict = list(self._access_order)[:1]
        else:  # BALANCED or SMART
            # Evict based on access frequency and age
            entries_by_score = sorted(
                self._cache.items(),
                key=lambda x: (x[1].access_count, x[1].last_accessed)
            )
            keys_to_evict = [entry[0] for entry in entries_by_score[:len(self._cache) // 8]]
        
        for key in keys_to_evict:
            if key in self._cache:
                del self._cache[key]
                if key in self._access_order:
                    self._access_order.remove(key)
                self._evictions += 1
    
    def _estimate_size(self, value: Any) -> int:
        """Estimate size of value in bytes"""
        try:
            import sys
            return sys.getsizeof(value)
        except:
            return 1024  # Default estimate
    
    def resize(self, new_size: int):
        """Resize cache"""
        with self._lock:
            self.max_size = new_size
            
            # Evict if necessary
            if len(self._cache) > new_size:
                excess = len(self._cache) - new_size
                keys_to_remove = list(self._access_order)[:excess]
                for key in keys_to_remove:
                    if key in self._cache:
                        del self._cache[key]
                        self._access_order.remove(key)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = self._hits / total_requests if total_requests > 0 else 0
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": hit_rate,
                "evictions": self._evictions,
                "strategy": self.strategy.value
            }


class AsyncTaskManager:
    """Asynchronous task management system"""
    
    def __init__(self, max_workers: int = 10, queue_size: int = 1000):
        self.max_workers = max_workers
        self.queue_size = queue_size
        
        self._task_queue = asyncio.Queue(maxsize=queue_size)
        self._workers: List[asyncio.Task] = []
        self._running = False
        
        # Statistics
        self._completed_tasks = 0
        self._failed_tasks = 0
        self._active_tasks = 0
    
    async def start(self):
        """Start task manager"""
        if self._running:
            return
            
        self._running = True
        
        # Start worker tasks
        for i in range(self.max_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self._workers.append(worker)
        
        logger.info(f"Started AsyncTaskManager with {self.max_workers} workers")
    
    async def stop(self):
        """Stop task manager"""
        self._running = False
        
        # Cancel all workers
        for worker in self._workers:
            worker.cancel()
        
        # Wait for workers to finish
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()
        
        logger.info("Stopped AsyncTaskManager")
    
    async def submit_task(self, coro, priority: int = 0) -> bool:
        """Submit task to queue"""
        try:
            await self._task_queue.put((priority, coro))
            return True
        except asyncio.QueueFull:
            logger.warning("Task queue is full, rejecting task")
            return False
    
    async def _worker(self, worker_name: str):
        """Worker coroutine"""
        while self._running:
            try:
                # Get task from queue
                priority, coro = await asyncio.wait_for(
                    self._task_queue.get(), timeout=1.0
                )
                
                self._active_tasks += 1
                
                try:
                    # Execute task
                    await coro
                    self._completed_tasks += 1
                except Exception as e:
                    logger.error(f"Task failed in {worker_name}: {e}")
                    self._failed_tasks += 1
                finally:
                    self._active_tasks -= 1
                    self._task_queue.task_done()
                    
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Worker {worker_name} error: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get task manager statistics"""
        return {
            "max_workers": self.max_workers,
            "active_tasks": self._active_tasks,
            "completed_tasks": self._completed_tasks,
            "failed_tasks": self._failed_tasks,
            "queue_size": self._task_queue.qsize(),
            "max_queue_size": self.queue_size
        }


class ResourceMonitor:
    """System resource monitoring"""
    
    def __init__(self, update_interval: float = 1.0):
        self.update_interval = update_interval
        self._running = False
        self._monitor_task: Optional[asyncio.Task] = None
        
        # Resource history
        self._resource_history: deque = deque(maxlen=100)
        self._current_metrics: Optional[ResourceMetrics] = None
    
    async def start_monitoring(self):
        """Start resource monitoring"""
        if self._running:
            return
            
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("Started resource monitoring")
    
    async def stop_monitoring(self):
        """Stop resource monitoring"""
        self._running = False
        
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Stopped resource monitoring")
    
    async def _monitor_loop(self):
        """Resource monitoring loop"""
        while self._running:
            try:
                # Collect metrics
                metrics = self._collect_metrics()
                self._current_metrics = metrics
                self._resource_history.append(metrics)
                
                await asyncio.sleep(self.update_interval)
                
            except Exception as e:
                logger.error(f"Error in resource monitoring: {e}")
                await asyncio.sleep(self.update_interval)
    
    def _collect_metrics(self) -> ResourceMetrics:
        """Collect current resource metrics"""
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)
        
        # Memory usage
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used_mb = memory.used / (1024 * 1024)
        memory_available_mb = memory.available / (1024 * 1024)
        
        # Disk I/O (simplified)
        disk_io = psutil.disk_io_counters()
        disk_io_rate = 0.0
        if disk_io:
            disk_io_rate = (disk_io.read_bytes + disk_io.write_bytes) / (1024 * 1024)
        
        # Network I/O (simplified)
        network_io = psutil.net_io_counters()
        network_io_rate = 0.0
        if network_io:
            network_io_rate = (network_io.bytes_sent + network_io.bytes_recv) / (1024 * 1024)
        
        # Load average (Unix-like systems)
        try:
            load_average = psutil.getloadavg()
        except AttributeError:
            load_average = (0.0, 0.0, 0.0)
        
        return ResourceMetrics(
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            memory_used_mb=memory_used_mb,
            memory_available_mb=memory_available_mb,
            disk_io_rate=disk_io_rate,
            network_io_rate=network_io_rate,
            load_average=load_average
        )
    
    def get_resource_usage(self) -> ResourceMetrics:
        """Get current resource usage"""
        if self._current_metrics is None:
            return self._collect_metrics()
        return self._current_metrics
    
    def get_resource_history(self) -> List[ResourceMetrics]:
        """Get resource usage history"""
        return list(self._resource_history)


class PerformanceOptimizer:
    """
    Main performance optimization system that coordinates all optimization strategies.
    Integrates with PerformanceMonitor and AsyncTaskManager for comprehensive optimization.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # Initialize core components
        self.cache = IntelligentCache(
            max_size=self.config.get("cache_max_size", 1000),
            ttl=self.config.get("cache_ttl", 3600)
        )
        
        self.task_manager = AsyncTaskManager(
            max_workers=self.config.get("max_workers", 10),
            queue_size=self.config.get("queue_size", 1000)
        )
        
        self.resource_monitor = ResourceMonitor(
            update_interval=self.config.get("monitor_interval", 1.0)
        )
        
        # Initialize external integrations if available
        self.performance_monitor: Optional[PerformanceMonitor] = None
        self.external_async_manager: Optional[ExternalAsyncTaskManager] = None
        
        if PerformanceMonitor:
            self.performance_monitor = PerformanceMonitor(self.config.get("performance_monitor", {}))
            
        if ExternalAsyncTaskManager:
            self.external_async_manager = ExternalAsyncTaskManager(self.config.get("async_task_manager", {}))
        
        # Performance profiles and metrics
        self.profiles: Dict[str, PerformanceProfile] = {}
        self.current_profile = "balanced"
        self.optimization_history: List[Dict[str, Any]] = []
        
        # Optimization strategies
        self.strategies: Dict[str, Callable] = {
            "cache_optimization": self._optimize_cache,
            "resource_balancing": self._balance_resources,
            "task_prioritization": self._optimize_task_priorities,
            "memory_cleanup": self._cleanup_memory,
            "adaptive_scaling": self._adaptive_scaling
        }
        
        # State tracking
        self.running = False
        self._optimization_task: Optional[asyncio.Task] = None
        self._last_optimization = datetime.now()
        
        # Initialize default profiles
        self._initialize_profiles()
        
    def _initialize_profiles(self):
        """Initialize default performance profiles"""
        self.profiles = {
            "performance": PerformanceProfile(
                name="performance",
                cache_strategy=CacheStrategy.AGGRESSIVE,
                max_concurrent_tasks=20,
                resource_limits={
                    ResourceType.CPU: 90.0,
                    ResourceType.MEMORY: 85.0,
                    ResourceType.DISK: 80.0,
                    ResourceType.NETWORK: 90.0
                },
                optimization_interval=30.0,
                adaptive_scaling=True
            ),
            "balanced": PerformanceProfile(
                name="balanced",
                cache_strategy=CacheStrategy.SMART,
                max_concurrent_tasks=10,
                resource_limits={
                    ResourceType.CPU: 70.0,
                    ResourceType.MEMORY: 75.0,
                    ResourceType.DISK: 70.0,
                    ResourceType.NETWORK: 80.0
                },
                optimization_interval=60.0,
                adaptive_scaling=True
            ),
            "conservative": PerformanceProfile(
                name="conservative",
                cache_strategy=CacheStrategy.CONSERVATIVE,
                max_concurrent_tasks=5,
                resource_limits={
                    ResourceType.CPU: 50.0,
                    ResourceType.MEMORY: 60.0,
                    ResourceType.DISK: 50.0,
                    ResourceType.NETWORK: 60.0
                },
                optimization_interval=120.0,
                adaptive_scaling=False
            )
        }
        
    async def start_optimization(self):
        """Start the performance optimization system"""
        if self.running:
            return
            
        self.running = True
        
        # Start core components
        await self.task_manager.start()
        await self.resource_monitor.start_monitoring()
        
        # Start external components if available
        if self.performance_monitor:
            await self.performance_monitor.start_monitoring()
            
        if self.external_async_manager:
            await self.external_async_manager.start()
        
        # Start optimization loop
        self._optimization_task = asyncio.create_task(self._optimization_loop())
        
        logger.info(f"Performance optimization started with profile: {self.current_profile}")
        
    async def stop_optimization(self):
        """Stop the performance optimization system"""
        self.running = False
        
        # Cancel optimization loop
        if self._optimization_task:
            self._optimization_task.cancel()
            try:
                await self._optimization_task
            except asyncio.CancelledError:
                pass
        
        # Stop core components
        await self.task_manager.stop()
        await self.resource_monitor.stop_monitoring()
        
        # Stop external components if available
        if self.performance_monitor:
            await self.performance_monitor.stop_monitoring()
            
        if self.external_async_manager:
            await self.external_async_manager.stop()
        
        logger.info("Performance optimization stopped")
        
    async def _optimization_loop(self):
        """Main optimization loop"""
        while self.running:
            try:
                current_profile = self.profiles[self.current_profile]
                
                # Run optimization strategies
                for strategy_name, strategy_func in self.strategies.items():
                    try:
                        await strategy_func()
                    except Exception as e:
                        logger.error(f"Error in optimization strategy {strategy_name}: {e}")
                
                # Adaptive profile switching if enabled
                if current_profile.adaptive_scaling:
                    await self._adaptive_profile_switching()
                
                # Update optimization history
                self._record_optimization_metrics()
                
                # Wait for next optimization cycle
                await asyncio.sleep(current_profile.optimization_interval)
                
            except Exception as e:
                logger.error(f"Error in optimization loop: {e}")
                await asyncio.sleep(60.0)  # Fallback delay
                
    async def _optimize_cache(self):
        """Optimize cache performance"""
        current_profile = self.profiles[self.current_profile]
        
        # Adjust cache strategy based on profile
        self.cache.strategy = current_profile.cache_strategy
        
        # Get cache statistics
        stats = self.cache.get_statistics()
        hit_rate = stats.get("hit_rate", 0)
        
        # Optimize based on hit rate
        if hit_rate < 0.5:  # Low hit rate
            # Increase cache size if memory allows
            memory_usage = self.resource_monitor.get_resource_usage().memory_percent
            if memory_usage < current_profile.resource_limits[ResourceType.MEMORY] * 0.8:
                new_size = min(self.cache.max_size * 1.2, self.cache.max_size + 100)
                self.cache.resize(int(new_size))
                logger.info(f"Increased cache size to {new_size} due to low hit rate")
                
        elif hit_rate > 0.9:  # Very high hit rate
            # Consider reducing cache size to free memory
            memory_usage = self.resource_monitor.get_resource_usage().memory_percent
            if memory_usage > current_profile.resource_limits[ResourceType.MEMORY] * 0.9:
                new_size = max(self.cache.max_size * 0.9, 100)
                self.cache.resize(int(new_size))
                logger.info(f"Reduced cache size to {new_size} to free memory")
        
        # Cleanup expired entries
        await self.cache.cleanup_expired()
        
    async def _balance_resources(self):
        """Balance system resources"""
        current_profile = self.profiles[self.current_profile]
        resource_usage = self.resource_monitor.get_resource_usage()
        
        # Check resource limits
        for resource_type, limit in current_profile.resource_limits.items():
            current_usage = getattr(resource_usage, f"{resource_type.value}_percent", 0)
            
            if current_usage > limit:
                await self._handle_resource_pressure(resource_type, current_usage, limit)
                
    async def _handle_resource_pressure(self, resource_type: ResourceType, 
                                      current_usage: float, limit: float):
        """Handle resource pressure situations"""
        logger.warning(f"{resource_type.value} usage ({current_usage:.1f}%) exceeds limit ({limit:.1f}%)")
        
        if resource_type == ResourceType.MEMORY:
            # Trigger memory cleanup
            await self._cleanup_memory()
            
            # Reduce cache size
            new_cache_size = max(self.cache.max_size * 0.8, 50)
            self.cache.resize(int(new_cache_size))
            
        elif resource_type == ResourceType.CPU:
            # Reduce task concurrency
            if hasattr(self.task_manager, 'max_workers'):
                new_workers = max(self.task_manager.max_workers - 1, 1)
                logger.info(f"Would reduce workers to {new_workers} due to CPU pressure")
                
    async def _optimize_task_priorities(self):
        """Optimize task priorities based on system state"""
        if not self.external_async_manager:
            return
            
        # Get system statistics
        try:
            stats = await self.external_async_manager.get_system_stats()
            queue_size = stats.get("queue_size", 0)
            
            # If queue is getting large, prioritize critical tasks
            if queue_size > 50:
                logger.info("Large task queue detected, prioritizing critical tasks")
        except Exception as e:
            logger.debug(f"Could not get external task manager stats: {e}")
            
    async def _cleanup_memory(self):
        """Perform memory cleanup operations"""
        # Force garbage collection
        collected = gc.collect()
        
        # Clear cache if memory pressure is high
        memory_usage = self.resource_monitor.get_resource_usage().memory_percent
        if memory_usage > 85:
            cleared = await self.cache.clear_expired()
            logger.info(f"Memory cleanup: collected {collected} objects, cleared {cleared} cache entries")
            
    async def _adaptive_scaling(self):
        """Implement adaptive scaling based on workload"""
        current_profile = self.profiles[self.current_profile]
        
        if not current_profile.adaptive_scaling:
            return
            
        # Get performance metrics
        resource_usage = self.resource_monitor.get_resource_usage()
        
        # Simple adaptive logic - could be much more sophisticated
        avg_cpu = resource_usage.cpu_percent
        avg_memory = resource_usage.memory_percent
        
        # Scale up if resources are underutilized
        if avg_cpu < 30 and avg_memory < 50:
            logger.debug("System underutilized - could scale up")
            
        # Scale down if resources are overutilized
        elif avg_cpu > 80 or avg_memory > 80:
            logger.debug("System overutilized - scaling down")
            
    async def _adaptive_profile_switching(self):
        """Automatically switch performance profiles based on conditions"""
        resource_usage = self.resource_monitor.get_resource_usage()
        
        # Get average resource usage
        avg_usage = (resource_usage.cpu_percent + resource_usage.memory_percent) / 2
        
        # Switch profiles based on usage patterns
        if avg_usage > 80 and self.current_profile != "conservative":
            await self.switch_profile("conservative")
            logger.info("Switched to conservative profile due to high resource usage")
            
        elif avg_usage < 30 and self.current_profile != "performance":
            await self.switch_profile("performance")
            logger.info("Switched to performance profile due to low resource usage")
            
        elif 30 <= avg_usage <= 80 and self.current_profile != "balanced":
            await self.switch_profile("balanced")
            logger.info("Switched to balanced profile")
            
    def _record_optimization_metrics(self):
        """Record optimization metrics for analysis"""
        resource_usage = self.resource_monitor.get_resource_usage()
        cache_stats = self.cache.get_statistics()
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "profile": self.current_profile,
            "resource_usage": {
                "cpu_percent": resource_usage.cpu_percent,
                "memory_percent": resource_usage.memory_percent,
                "disk_io_rate": resource_usage.disk_io_rate,
                "network_io_rate": resource_usage.network_io_rate
            },
            "cache_stats": cache_stats,
            "optimization_strategies_run": len(self.strategies)
        }
        
        self.optimization_history.append(metrics)
        
        # Keep only recent history
        if len(self.optimization_history) > 1000:
            self.optimization_history = self.optimization_history[-500:]
            
        self._last_optimization = datetime.now()
        
    async def switch_profile(self, profile_name: str):
        """Switch to a different performance profile"""
        if profile_name not in self.profiles:
            raise ValueError(f"Unknown profile: {profile_name}")
            
        old_profile = self.current_profile
        self.current_profile = profile_name
        
        # Apply new profile settings
        new_profile = self.profiles[profile_name]
        
        # Update cache strategy
        self.cache.strategy = new_profile.cache_strategy
        
        logger.info(f"Switched performance profile from {old_profile} to {profile_name}")
        
    def add_custom_profile(self, profile: PerformanceProfile):
        """Add a custom performance profile"""
        self.profiles[profile.name] = profile
        logger.info(f"Added custom performance profile: {profile.name}")
        
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get comprehensive optimization report"""
        resource_usage = self.resource_monitor.get_resource_usage()
        cache_stats = self.cache.get_statistics()
        
        # Calculate optimization effectiveness
        recent_metrics = self.optimization_history[-10:] if self.optimization_history else []
        
        effectiveness_score = 100.0  # Default
        if len(recent_metrics) >= 2:
            # Simple effectiveness calculation based on resource usage trends
            old_usage = recent_metrics[0]["resource_usage"]
            new_usage = recent_metrics[-1]["resource_usage"]
            
            old_avg = (old_usage["cpu_percent"] + old_usage["memory_percent"]) / 2
            new_avg = (new_usage["cpu_percent"] + new_usage["memory_percent"]) / 2
            
            if old_avg > 0:
                effectiveness_score = max(0, 100 - ((new_avg - old_avg) / old_avg * 100))
        
        return {
            "current_profile": self.current_profile,
            "optimization_effectiveness": effectiveness_score,
            "resource_usage": {
                "cpu_percent": resource_usage.cpu_percent,
                "memory_percent": resource_usage.memory_percent,
                "disk_io_rate": resource_usage.disk_io_rate,
                "network_io_rate": resource_usage.network_io_rate
            },
            "cache_performance": cache_stats,
            "last_optimization": self._last_optimization.isoformat(),
            "optimization_history_size": len(self.optimization_history),
            "available_profiles": list(self.profiles.keys()),
            "active_strategies": list(self.strategies.keys())
        }
        
    async def optimize_for_workload(self, workload_type: str):
        """Optimize system for specific workload type"""
        workload_profiles = {
            "cpu_intensive": "performance",
            "memory_intensive": "conservative", 
            "io_intensive": "balanced",
            "mixed": "balanced"
        }
        
        recommended_profile = workload_profiles.get(workload_type, "balanced")
        
        if recommended_profile != self.current_profile:
            await self.switch_profile(recommended_profile)
            logger.info(f"Optimized for {workload_type} workload using {recommended_profile} profile")
            
    def register_optimization_strategy(self, name: str, strategy: Callable):
        """Register custom optimization strategy"""
        self.strategies[name] = strategy
        logger.info(f"Registered custom optimization strategy: {name}")
        
    async def force_optimization(self):
        """Force immediate optimization cycle"""
        logger.info("Forcing immediate optimization cycle")
        
        for strategy_name, strategy_func in self.strategies.items():
            try:
                await strategy_func()
                logger.debug(f"Executed optimization strategy: {strategy_name}")
            except Exception as e:
                logger.error(f"Error in forced optimization strategy {strategy_name}: {e}")
                
        self._record_optimization_metrics()
        logger.info("Forced optimization cycle completed")


# Utility functions for performance optimization
async def optimize_system_performance(config: Dict[str, Any] = None) -> PerformanceOptimizer:
    """Initialize and start system performance optimization"""
    optimizer = PerformanceOptimizer(config)
    await optimizer.start_optimization()
    return optimizer


def create_performance_profile(name: str, **kwargs) -> PerformanceProfile:
    """Create a custom performance profile"""
    defaults = {
        "cache_strategy": CacheStrategy.BALANCED,
        "max_concurrent_tasks": 10,
        "resource_limits": {
            ResourceType.CPU: 70.0,
            ResourceType.MEMORY: 75.0,
            ResourceType.DISK: 70.0,
            ResourceType.NETWORK: 80.0
        },
        "optimization_interval": 60.0,
        "adaptive_scaling": True
    }
    
    # Merge with provided kwargs
    profile_config = {**defaults, **kwargs}
    
    return PerformanceProfile(name=name, **profile_config)


if __name__ == "__main__":
    # Example usage
    async def main():
        # Create and start performance optimizer
        optimizer = await optimize_system_performance({
            "cache_max_size": 2000,
            "max_workers": 15,
            "monitor_interval": 0.5
        })
        
        # Let it run for a while
        await asyncio.sleep(10)
        
        # Get performance report
        report = optimizer.get_optimization_report()
        print("Performance Report:", report)
        
        # Stop optimization
        await optimizer.stop_optimization()
    
    asyncio.run(main())