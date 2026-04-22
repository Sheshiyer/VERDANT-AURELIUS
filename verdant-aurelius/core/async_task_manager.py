"""
Advanced Asynchronous Task Management System for Verdant Aurelius
Handles concurrent operations, task queuing, priority scheduling, and resource management.
"""

import asyncio
import time
import threading
from typing import Dict, List, Optional, Callable, Any, Union, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from datetime import datetime, timedelta
import logging
import weakref
import json
from pathlib import Path
import uuid
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import psutil
from collections import defaultdict, deque
import heapq

logger = logging.getLogger(__name__)

class TaskPriority(IntEnum):
    """Task priority levels (higher number = higher priority)"""
    LOW = 1
    NORMAL = 5
    HIGH = 10
    CRITICAL = 20
    EMERGENCY = 50

class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    RETRYING = "retrying"

class TaskType(Enum):
    """Types of tasks"""
    CPU_BOUND = "cpu_bound"
    IO_BOUND = "io_bound"
    NETWORK_BOUND = "network_bound"
    MEMORY_INTENSIVE = "memory_intensive"
    MIXED = "mixed"

class ResourceType(Enum):
    """System resource types"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"

@dataclass
class TaskResult:
    """Task execution result"""
    task_id: str
    status: TaskStatus
    result: Any = None
    error: Optional[Exception] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    execution_time: Optional[float] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class TaskConfig:
    """Task configuration"""
    max_retries: int = 3
    timeout: Optional[float] = None
    retry_delay: float = 1.0
    retry_backoff: float = 2.0
    max_retry_delay: float = 60.0
    dependencies: List[str] = field(default_factory=list)
    resource_requirements: Dict[ResourceType, float] = field(default_factory=dict)
    callback: Optional[Callable[[TaskResult], None]] = None

@dataclass
class Task:
    """Asynchronous task definition"""
    id: str
    name: str
    func: Callable
    args: Tuple = field(default_factory=tuple)
    kwargs: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    task_type: TaskType = TaskType.MIXED
    config: TaskConfig = field(default_factory=TaskConfig)
    created_at: datetime = field(default_factory=datetime.now)
    scheduled_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[TaskResult] = None
    
    def __lt__(self, other):
        """For priority queue ordering"""
        if self.priority != other.priority:
            return self.priority > other.priority  # Higher priority first
        return self.created_at < other.created_at  # FIFO for same priority

@dataclass
class ResourceUsage:
    """Current resource usage metrics"""
    cpu_percent: float
    memory_percent: float
    disk_io_rate: float
    network_io_rate: float
    active_tasks: int
    queued_tasks: int
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class WorkerStats:
    """Worker thread/process statistics"""
    worker_id: str
    worker_type: str  # "thread" or "process"
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_execution_time: float = 0.0
    average_execution_time: float = 0.0
    current_task: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

class ResourceMonitor:
    """Monitors system resource usage"""
    
    def __init__(self, update_interval: float = 1.0):
        self.update_interval = update_interval
        self.current_usage = ResourceUsage(0, 0, 0, 0, 0, 0)
        self.usage_history: deque = deque(maxlen=300)  # 5 minutes at 1s intervals
        self.monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None
        
    async def start_monitoring(self):
        """Start resource monitoring"""
        if self.monitoring:
            return
            
        self.monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info("Resource monitoring started")
        
    async def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Resource monitoring stopped")
        
    async def _monitor_loop(self):
        """Resource monitoring loop"""
        while self.monitoring:
            try:
                # Get system metrics
                cpu_percent = psutil.cpu_percent(interval=None)
                memory = psutil.virtual_memory()
                
                # Get I/O metrics (simplified)
                disk_io = psutil.disk_io_counters()
                network_io = psutil.net_io_counters()
                
                disk_rate = 0.0
                network_rate = 0.0
                
                if disk_io and len(self.usage_history) > 0:
                    prev_usage = self.usage_history[-1]
                    time_diff = (datetime.now() - prev_usage.timestamp).total_seconds()
                    if time_diff > 0:
                        # Simplified rate calculation
                        disk_rate = (disk_io.read_bytes + disk_io.write_bytes) / time_diff
                        
                if network_io and len(self.usage_history) > 0:
                    prev_usage = self.usage_history[-1]
                    time_diff = (datetime.now() - prev_usage.timestamp).total_seconds()
                    if time_diff > 0:
                        network_rate = (network_io.bytes_sent + network_io.bytes_recv) / time_diff
                
                # Update current usage
                self.current_usage = ResourceUsage(
                    cpu_percent=cpu_percent,
                    memory_percent=memory.percent,
                    disk_io_rate=disk_rate,
                    network_io_rate=network_rate,
                    active_tasks=self.current_usage.active_tasks,
                    queued_tasks=self.current_usage.queued_tasks
                )
                
                # Store in history
                self.usage_history.append(self.current_usage)
                
                await asyncio.sleep(self.update_interval)
                
            except Exception as e:
                logger.error(f"Error in resource monitoring: {e}")
                await asyncio.sleep(self.update_interval)
                
    def get_resource_availability(self) -> Dict[ResourceType, float]:
        """Get current resource availability (0-100%)"""
        return {
            ResourceType.CPU: max(0, 100 - self.current_usage.cpu_percent),
            ResourceType.MEMORY: max(0, 100 - self.current_usage.memory_percent),
            ResourceType.DISK: 80.0,  # Simplified
            ResourceType.NETWORK: 90.0  # Simplified
        }
        
    def can_allocate_resources(self, requirements: Dict[ResourceType, float]) -> bool:
        """Check if required resources are available"""
        availability = self.get_resource_availability()
        
        for resource_type, required in requirements.items():
            if availability.get(resource_type, 0) < required:
                return False
                
        return True
        
    def update_task_counts(self, active: int, queued: int):
        """Update task count metrics"""
        self.current_usage.active_tasks = active
        self.current_usage.queued_tasks = queued

class TaskQueue:
    """Priority-based task queue with resource awareness"""
    
    def __init__(self, max_size: Optional[int] = None):
        self.max_size = max_size
        self._queue: List[Task] = []
        self._task_map: Dict[str, Task] = {}
        self._lock = asyncio.Lock()
        
    async def put(self, task: Task) -> bool:
        """Add task to queue"""
        async with self._lock:
            if self.max_size and len(self._queue) >= self.max_size:
                return False
                
            heapq.heappush(self._queue, task)
            self._task_map[task.id] = task
            task.status = TaskStatus.QUEUED
            return True
            
    async def get(self) -> Optional[Task]:
        """Get highest priority task from queue"""
        async with self._lock:
            if not self._queue:
                return None
                
            task = heapq.heappop(self._queue)
            del self._task_map[task.id]
            return task
            
    async def peek(self) -> Optional[Task]:
        """Peek at highest priority task without removing"""
        async with self._lock:
            return self._queue[0] if self._queue else None
            
    async def remove(self, task_id: str) -> bool:
        """Remove task from queue"""
        async with self._lock:
            if task_id not in self._task_map:
                return False
                
            task = self._task_map[task_id]
            try:
                self._queue.remove(task)
                heapq.heapify(self._queue)
                del self._task_map[task_id]
                task.status = TaskStatus.CANCELLED
                return True
            except ValueError:
                return False
                
    async def size(self) -> int:
        """Get queue size"""
        async with self._lock:
            return len(self._queue)
            
    async def get_tasks_by_priority(self, priority: TaskPriority) -> List[Task]:
        """Get all tasks with specific priority"""
        async with self._lock:
            return [task for task in self._queue if task.priority == priority]

class WorkerPool:
    """Manages worker threads and processes"""
    
    def __init__(self, 
                 thread_pool_size: int = 4,
                 process_pool_size: int = 2,
                 max_workers_per_type: Dict[TaskType, int] = None):
        self.thread_pool_size = thread_pool_size
        self.process_pool_size = process_pool_size
        self.max_workers_per_type = max_workers_per_type or {
            TaskType.IO_BOUND: thread_pool_size,
            TaskType.CPU_BOUND: process_pool_size,
            TaskType.NETWORK_BOUND: thread_pool_size,
            TaskType.MEMORY_INTENSIVE: min(thread_pool_size, 2),
            TaskType.MIXED: thread_pool_size
        }
        
        self.thread_executor: Optional[ThreadPoolExecutor] = None
        self.process_executor: Optional[ProcessPoolExecutor] = None
        self.worker_stats: Dict[str, WorkerStats] = {}
        self.active_tasks: Dict[str, Task] = {}
        
    async def start(self):
        """Start worker pools"""
        self.thread_executor = ThreadPoolExecutor(
            max_workers=self.thread_pool_size,
            thread_name_prefix="verdant-thread"
        )
        
        self.process_executor = ProcessPoolExecutor(
            max_workers=self.process_pool_size
        )
        
        logger.info(f"Worker pools started: {self.thread_pool_size} threads, {self.process_pool_size} processes")
        
    async def stop(self):
        """Stop worker pools"""
        if self.thread_executor:
            self.thread_executor.shutdown(wait=True)
            
        if self.process_executor:
            self.process_executor.shutdown(wait=True)
            
        logger.info("Worker pools stopped")
        
    def get_executor(self, task_type: TaskType):
        """Get appropriate executor for task type"""
        if task_type == TaskType.CPU_BOUND:
            return self.process_executor
        else:
            return self.thread_executor
            
    def can_accept_task(self, task: Task) -> bool:
        """Check if worker pool can accept new task"""
        current_count = sum(
            1 for t in self.active_tasks.values() 
            if t.task_type == task.task_type
        )
        
        max_count = self.max_workers_per_type.get(task.task_type, 1)
        return current_count < max_count
        
    def register_task_start(self, task: Task):
        """Register task start"""
        self.active_tasks[task.id] = task
        
    def register_task_completion(self, task: Task, execution_time: float):
        """Register task completion"""
        if task.id in self.active_tasks:
            del self.active_tasks[task.id]
            
        # Update worker stats (simplified)
        worker_id = f"{task.task_type.value}_worker"
        if worker_id not in self.worker_stats:
            self.worker_stats[worker_id] = WorkerStats(
                worker_id=worker_id,
                worker_type="thread" if task.task_type != TaskType.CPU_BOUND else "process"
            )
            
        stats = self.worker_stats[worker_id]
        stats.tasks_completed += 1
        stats.total_execution_time += execution_time
        stats.average_execution_time = stats.total_execution_time / stats.tasks_completed
        stats.last_activity = datetime.now()
        stats.current_task = None

class DependencyManager:
    """Manages task dependencies"""
    
    def __init__(self):
        self.completed_tasks: Set[str] = set()
        self.dependency_graph: Dict[str, Set[str]] = defaultdict(set)
        self.waiting_tasks: Dict[str, Task] = {}
        
    def add_dependency(self, task_id: str, depends_on: str):
        """Add dependency relationship"""
        self.dependency_graph[task_id].add(depends_on)
        
    def mark_completed(self, task_id: str):
        """Mark task as completed"""
        self.completed_tasks.add(task_id)
        
    def can_execute(self, task: Task) -> bool:
        """Check if task dependencies are satisfied"""
        if not task.config.dependencies:
            return True
            
        return all(dep in self.completed_tasks for dep in task.config.dependencies)
        
    def get_ready_tasks(self) -> List[Task]:
        """Get tasks that are ready to execute"""
        ready = []
        for task_id, task in list(self.waiting_tasks.items()):
            if self.can_execute(task):
                ready.append(task)
                del self.waiting_tasks[task_id]
                
        return ready
        
    def add_waiting_task(self, task: Task):
        """Add task to waiting list"""
        self.waiting_tasks[task.id] = task

class AsyncTaskManager:
    """Main asynchronous task management system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # Initialize components
        self.task_queue = TaskQueue(max_size=self.config.get("max_queue_size"))
        self.worker_pool = WorkerPool(
            thread_pool_size=self.config.get("thread_pool_size", 4),
            process_pool_size=self.config.get("process_pool_size", 2)
        )
        self.resource_monitor = ResourceMonitor(
            update_interval=self.config.get("resource_update_interval", 1.0)
        )
        self.dependency_manager = DependencyManager()
        
        # Task tracking
        self.tasks: Dict[str, Task] = {}
        self.task_results: Dict[str, TaskResult] = {}
        self.running = False
        
        # Execution control
        self._execution_task: Optional[asyncio.Task] = None
        self._scheduler_task: Optional[asyncio.Task] = None
        
        # Callbacks
        self.task_callbacks: Dict[str, List[Callable[[TaskResult], None]]] = defaultdict(list)
        
    async def start(self):
        """Start the task manager"""
        if self.running:
            return
            
        self.running = True
        
        # Start components
        await self.worker_pool.start()
        await self.resource_monitor.start_monitoring()
        
        # Start execution loops
        self._execution_task = asyncio.create_task(self._execution_loop())
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        
        logger.info("Async Task Manager started")
        
    async def stop(self):
        """Stop the task manager"""
        self.running = False
        
        # Cancel execution loops
        if self._execution_task:
            self._execution_task.cancel()
        if self._scheduler_task:
            self._scheduler_task.cancel()
            
        # Wait for loops to finish
        for task in [self._execution_task, self._scheduler_task]:
            if task:
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                    
        # Stop components
        await self.worker_pool.stop()
        await self.resource_monitor.stop_monitoring()
        
        logger.info("Async Task Manager stopped")
        
    async def submit_task(self, 
                         name: str,
                         func: Callable,
                         args: Tuple = (),
                         kwargs: Dict[str, Any] = None,
                         priority: TaskPriority = TaskPriority.NORMAL,
                         task_type: TaskType = TaskType.MIXED,
                         config: TaskConfig = None) -> str:
        """Submit a new task"""
        task_id = str(uuid.uuid4())
        
        task = Task(
            id=task_id,
            name=name,
            func=func,
            args=args,
            kwargs=kwargs or {},
            priority=priority,
            task_type=task_type,
            config=config or TaskConfig()
        )
        
        self.tasks[task_id] = task
        
        # Check dependencies
        if not self.dependency_manager.can_execute(task):
            self.dependency_manager.add_waiting_task(task)
            logger.info(f"Task {task_id} waiting for dependencies")
        else:
            await self.task_queue.put(task)
            logger.info(f"Task {task_id} queued for execution")
            
        return task_id
        
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a task"""
        if task_id not in self.tasks:
            return False
            
        task = self.tasks[task_id]
        
        if task.status == TaskStatus.RUNNING:
            # Cannot cancel running task directly
            return False
        elif task.status == TaskStatus.QUEUED:
            # Remove from queue
            success = await self.task_queue.remove(task_id)
            if success:
                task.status = TaskStatus.CANCELLED
                self._complete_task(task, TaskResult(
                    task_id=task_id,
                    status=TaskStatus.CANCELLED
                ))
            return success
        else:
            # Already completed or cancelled
            return False
            
    async def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get task status"""
        task = self.tasks.get(task_id)
        return task.status if task else None
        
    async def get_task_result(self, task_id: str) -> Optional[TaskResult]:
        """Get task result"""
        return self.task_results.get(task_id)
        
    async def wait_for_task(self, task_id: str, timeout: Optional[float] = None) -> TaskResult:
        """Wait for task completion"""
        start_time = time.time()
        
        while True:
            result = await self.get_task_result(task_id)
            if result and result.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                return result
                
            if timeout and (time.time() - start_time) > timeout:
                raise asyncio.TimeoutError(f"Task {task_id} did not complete within {timeout} seconds")
                
            await asyncio.sleep(0.1)
            
    async def _execution_loop(self):
        """Main task execution loop"""
        while self.running:
            try:
                # Get next task
                task = await self.task_queue.get()
                if not task:
                    await asyncio.sleep(0.1)
                    continue
                    
                # Check resource availability
                if not self.resource_monitor.can_allocate_resources(task.config.resource_requirements):
                    # Put task back in queue
                    await self.task_queue.put(task)
                    await asyncio.sleep(0.5)
                    continue
                    
                # Check worker availability
                if not self.worker_pool.can_accept_task(task):
                    # Put task back in queue
                    await self.task_queue.put(task)
                    await asyncio.sleep(0.1)
                    continue
                    
                # Execute task
                asyncio.create_task(self._execute_task(task))
                
            except Exception as e:
                logger.error(f"Error in execution loop: {e}")
                await asyncio.sleep(1.0)
                
    async def _scheduler_loop(self):
        """Task scheduling loop"""
        while self.running:
            try:
                # Update resource monitoring
                queue_size = await self.task_queue.size()
                active_count = len(self.worker_pool.active_tasks)
                self.resource_monitor.update_task_counts(active_count, queue_size)
                
                # Check for ready dependent tasks
                ready_tasks = self.dependency_manager.get_ready_tasks()
                for task in ready_tasks:
                    await self.task_queue.put(task)
                    
                await asyncio.sleep(1.0)
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(1.0)
                
    async def _execute_task(self, task: Task):
        """Execute a single task"""
        task.status = TaskStatus.RUNNING
        start_time = datetime.now()
        
        try:
            # Register task start
            self.worker_pool.register_task_start(task)
            
            # Get appropriate executor
            executor = self.worker_pool.get_executor(task.task_type)
            
            # Execute with timeout
            if task.config.timeout:
                result = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(
                        executor, task.func, *task.args, **task.kwargs
                    ),
                    timeout=task.config.timeout
                )
            else:
                result = await asyncio.get_event_loop().run_in_executor(
                    executor, task.func, *task.args, **task.kwargs
                )
                
            # Task completed successfully
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            task_result = TaskResult(
                task_id=task.id,
                status=TaskStatus.COMPLETED,
                result=result,
                start_time=start_time,
                end_time=end_time,
                execution_time=execution_time
            )
            
            self._complete_task(task, task_result)
            
        except asyncio.TimeoutError:
            # Task timed out
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            task_result = TaskResult(
                task_id=task.id,
                status=TaskStatus.TIMEOUT,
                start_time=start_time,
                end_time=end_time,
                execution_time=execution_time
            )
            
            self._complete_task(task, task_result)
            
        except Exception as e:
            # Task failed
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            # Check if we should retry
            if task.result and task.result.retry_count < task.config.max_retries:
                await self._retry_task(task, e)
            else:
                task_result = TaskResult(
                    task_id=task.id,
                    status=TaskStatus.FAILED,
                    error=e,
                    start_time=start_time,
                    end_time=end_time,
                    execution_time=execution_time,
                    retry_count=task.result.retry_count if task.result else 0
                )
                
                self._complete_task(task, task_result)
                
        finally:
            # Register task completion
            execution_time = (datetime.now() - start_time).total_seconds()
            self.worker_pool.register_task_completion(task, execution_time)
            
    async def _retry_task(self, task: Task, error: Exception):
        """Retry a failed task"""
        if not task.result:
            task.result = TaskResult(task_id=task.id, status=TaskStatus.RETRYING)
            
        task.result.retry_count += 1
        task.status = TaskStatus.RETRYING
        
        # Calculate retry delay with backoff
        delay = min(
            task.config.retry_delay * (task.config.retry_backoff ** (task.result.retry_count - 1)),
            task.config.max_retry_delay
        )
        
        logger.info(f"Retrying task {task.id} in {delay} seconds (attempt {task.result.retry_count})")
        
        # Schedule retry
        await asyncio.sleep(delay)
        await self.task_queue.put(task)
        
    def _complete_task(self, task: Task, result: TaskResult):
        """Complete task execution"""
        task.status = result.status
        task.result = result
        self.task_results[task.id] = result
        
        # Mark as completed for dependency management
        if result.status == TaskStatus.COMPLETED:
            self.dependency_manager.mark_completed(task.id)
            
        # Execute callbacks
        if task.config.callback:
            try:
                task.config.callback(result)
            except Exception as e:
                logger.error(f"Error in task callback: {e}")
                
        # Execute registered callbacks
        for callback in self.task_callbacks.get(task.id, []):
            try:
                callback(result)
            except Exception as e:
                logger.error(f"Error in registered callback: {e}")
                
        logger.info(f"Task {task.id} completed with status {result.status}")
        
    def register_task_callback(self, task_id: str, callback: Callable[[TaskResult], None]):
        """Register callback for task completion"""
        self.task_callbacks[task_id].append(callback)
        
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        queue_size = await self.task_queue.size()
        
        return {
            "queue_size": queue_size,
            "active_tasks": len(self.worker_pool.active_tasks),
            "completed_tasks": len([r for r in self.task_results.values() if r.status == TaskStatus.COMPLETED]),
            "failed_tasks": len([r for r in self.task_results.values() if r.status == TaskStatus.FAILED]),
            "resource_usage": {
                "cpu_percent": self.resource_monitor.current_usage.cpu_percent,
                "memory_percent": self.resource_monitor.current_usage.memory_percent,
                "disk_io_rate": self.resource_monitor.current_usage.disk_io_rate,
                "network_io_rate": self.resource_monitor.current_usage.network_io_rate
            },
            "worker_stats": {
                worker_id: {
                    "tasks_completed": stats.tasks_completed,
                    "tasks_failed": stats.tasks_failed,
                    "average_execution_time": stats.average_execution_time,
                    "current_task": stats.current_task
                }
                for worker_id, stats in self.worker_pool.worker_stats.items()
            }
        }