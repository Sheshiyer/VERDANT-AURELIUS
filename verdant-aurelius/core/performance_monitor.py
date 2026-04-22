"""
Performance Monitoring System for Verdant Aurelius
Provides real-time performance tracking, metrics collection, and optimization recommendations.
"""

import time
import psutil
import threading
import asyncio
from typing import Dict, List, Optional, Callable, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
import weakref
import gc
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Types of performance metrics"""
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    DISK_IO = "disk_io"
    NETWORK_IO = "network_io"
    RESPONSE_TIME = "response_time"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    CACHE_HIT_RATE = "cache_hit_rate"
    QUEUE_SIZE = "queue_size"
    ACTIVE_CONNECTIONS = "active_connections"

class AlertLevel(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class PerformanceThreshold(Enum):
    """Performance threshold levels"""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"

@dataclass
class MetricValue:
    """Individual metric measurement"""
    timestamp: datetime
    value: float
    unit: str
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PerformanceAlert:
    """Performance alert notification"""
    id: str
    level: AlertLevel
    metric_type: MetricType
    message: str
    value: float
    threshold: float
    timestamp: datetime
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    actions_taken: List[str] = field(default_factory=list)

@dataclass
class SystemHealth:
    """Overall system health status"""
    overall_score: float  # 0-100
    cpu_health: float
    memory_health: float
    disk_health: float
    network_health: float
    application_health: float
    timestamp: datetime
    recommendations: List[str] = field(default_factory=list)
    alerts: List[PerformanceAlert] = field(default_factory=list)

@dataclass
class PerformanceReport:
    """Comprehensive performance report"""
    period_start: datetime
    period_end: datetime
    system_health: SystemHealth
    metrics_summary: Dict[MetricType, Dict[str, float]]
    trends: Dict[MetricType, str]  # "improving", "stable", "degrading"
    bottlenecks: List[str]
    recommendations: List[str]
    cost_analysis: Dict[str, float]

class MetricsCollector:
    """Collects system and application metrics"""
    
    def __init__(self, collection_interval: float = 1.0):
        self.collection_interval = collection_interval
        self.metrics_history: Dict[MetricType, deque] = defaultdict(
            lambda: deque(maxlen=1000)
        )
        self.custom_metrics: Dict[str, Callable] = {}
        self.running = False
        self._collection_thread: Optional[threading.Thread] = None
        
    def start_collection(self):
        """Start metrics collection"""
        if self.running:
            return
            
        self.running = True
        self._collection_thread = threading.Thread(
            target=self._collection_loop,
            daemon=True
        )
        self._collection_thread.start()
        logger.info("Metrics collection started")
        
    def stop_collection(self):
        """Stop metrics collection"""
        self.running = False
        if self._collection_thread:
            self._collection_thread.join(timeout=5.0)
        logger.info("Metrics collection stopped")
        
    def _collection_loop(self):
        """Main collection loop"""
        while self.running:
            try:
                self._collect_system_metrics()
                self._collect_custom_metrics()
                time.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Error in metrics collection: {e}")
                
    def _collect_system_metrics(self):
        """Collect system-level metrics"""
        now = datetime.now()
        
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=None)
        self.metrics_history[MetricType.CPU_USAGE].append(
            MetricValue(now, cpu_percent, "%")
        )
        
        # Memory metrics
        memory = psutil.virtual_memory()
        self.metrics_history[MetricType.MEMORY_USAGE].append(
            MetricValue(now, memory.percent, "%")
        )
        
        # Disk I/O metrics
        disk_io = psutil.disk_io_counters()
        if disk_io:
            self.metrics_history[MetricType.DISK_IO].append(
                MetricValue(
                    now, 
                    disk_io.read_bytes + disk_io.write_bytes,
                    "bytes",
                    {"read_bytes": str(disk_io.read_bytes), "write_bytes": str(disk_io.write_bytes)}
                )
            )
            
        # Network I/O metrics
        network_io = psutil.net_io_counters()
        if network_io:
            self.metrics_history[MetricType.NETWORK_IO].append(
                MetricValue(
                    now,
                    network_io.bytes_sent + network_io.bytes_recv,
                    "bytes",
                    {"sent_bytes": str(network_io.bytes_sent), "recv_bytes": str(network_io.bytes_recv)}
                )
            )
            
    def _collect_custom_metrics(self):
        """Collect custom application metrics"""
        now = datetime.now()
        
        for metric_name, collector_func in self.custom_metrics.items():
            try:
                value = collector_func()
                if isinstance(value, (int, float)):
                    # Store in appropriate metric type based on name
                    metric_type = self._infer_metric_type(metric_name)
                    self.metrics_history[metric_type].append(
                        MetricValue(now, value, "count", {"custom_metric": metric_name})
                    )
            except Exception as e:
                logger.error(f"Error collecting custom metric {metric_name}: {e}")
                
    def _infer_metric_type(self, metric_name: str) -> MetricType:
        """Infer metric type from name"""
        name_lower = metric_name.lower()
        
        if "response" in name_lower or "latency" in name_lower:
            return MetricType.RESPONSE_TIME
        elif "throughput" in name_lower or "rate" in name_lower:
            return MetricType.THROUGHPUT
        elif "error" in name_lower:
            return MetricType.ERROR_RATE
        elif "cache" in name_lower:
            return MetricType.CACHE_HIT_RATE
        elif "queue" in name_lower:
            return MetricType.QUEUE_SIZE
        elif "connection" in name_lower:
            return MetricType.ACTIVE_CONNECTIONS
        else:
            return MetricType.THROUGHPUT  # Default
            
    def register_custom_metric(self, name: str, collector: Callable[[], float]):
        """Register a custom metric collector"""
        self.custom_metrics[name] = collector
        logger.info(f"Registered custom metric: {name}")
        
    def get_recent_metrics(self, metric_type: MetricType, count: int = 100) -> List[MetricValue]:
        """Get recent metrics for a specific type"""
        return list(self.metrics_history[metric_type])[-count:]
        
    def get_metric_statistics(self, metric_type: MetricType, 
                            duration: timedelta = timedelta(minutes=5)) -> Dict[str, float]:
        """Get statistical summary of metrics"""
        cutoff_time = datetime.now() - duration
        recent_values = [
            m.value for m in self.metrics_history[metric_type]
            if m.timestamp >= cutoff_time
        ]
        
        if not recent_values:
            return {}
            
        return {
            "count": len(recent_values),
            "min": min(recent_values),
            "max": max(recent_values),
            "avg": sum(recent_values) / len(recent_values),
            "current": recent_values[-1] if recent_values else 0
        }

class AlertManager:
    """Manages performance alerts and notifications"""
    
    def __init__(self):
        self.alerts: Dict[str, PerformanceAlert] = {}
        self.thresholds: Dict[MetricType, Dict[AlertLevel, float]] = {
            MetricType.CPU_USAGE: {
                AlertLevel.WARNING: 70.0,
                AlertLevel.CRITICAL: 85.0,
                AlertLevel.EMERGENCY: 95.0
            },
            MetricType.MEMORY_USAGE: {
                AlertLevel.WARNING: 75.0,
                AlertLevel.CRITICAL: 90.0,
                AlertLevel.EMERGENCY: 98.0
            },
            MetricType.RESPONSE_TIME: {
                AlertLevel.WARNING: 1000.0,  # ms
                AlertLevel.CRITICAL: 3000.0,
                AlertLevel.EMERGENCY: 10000.0
            },
            MetricType.ERROR_RATE: {
                AlertLevel.WARNING: 1.0,  # %
                AlertLevel.CRITICAL: 5.0,
                AlertLevel.EMERGENCY: 10.0
            }
        }
        self.alert_callbacks: List[Callable[[PerformanceAlert], None]] = []
        
    def check_thresholds(self, metrics: Dict[MetricType, float]) -> List[PerformanceAlert]:
        """Check metrics against thresholds and generate alerts"""
        new_alerts = []
        
        for metric_type, value in metrics.items():
            if metric_type not in self.thresholds:
                continue
                
            # Check each alert level
            for level, threshold in self.thresholds[metric_type].items():
                if value >= threshold:
                    alert_id = f"{metric_type.value}_{level.value}"
                    
                    # Create new alert if not exists or update existing
                    if alert_id not in self.alerts or self.alerts[alert_id].resolved:
                        alert = PerformanceAlert(
                            id=alert_id,
                            level=level,
                            metric_type=metric_type,
                            message=f"{metric_type.value} is {value:.2f}, exceeding {level.value} threshold of {threshold}",
                            value=value,
                            threshold=threshold,
                            timestamp=datetime.now()
                        )
                        
                        self.alerts[alert_id] = alert
                        new_alerts.append(alert)
                        
                        # Notify callbacks
                        for callback in self.alert_callbacks:
                            try:
                                callback(alert)
                            except Exception as e:
                                logger.error(f"Error in alert callback: {e}")
                    break  # Only trigger highest level alert
                    
        return new_alerts
        
    def resolve_alert(self, alert_id: str, actions_taken: List[str] = None):
        """Mark an alert as resolved"""
        if alert_id in self.alerts:
            self.alerts[alert_id].resolved = True
            self.alerts[alert_id].resolution_time = datetime.now()
            if actions_taken:
                self.alerts[alert_id].actions_taken.extend(actions_taken)
                
    def get_active_alerts(self) -> List[PerformanceAlert]:
        """Get all active (unresolved) alerts"""
        return [alert for alert in self.alerts.values() if not alert.resolved]
        
    def register_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Register callback for alert notifications"""
        self.alert_callbacks.append(callback)

class PerformanceAnalyzer:
    """Analyzes performance data and provides insights"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        
    def analyze_system_health(self) -> SystemHealth:
        """Analyze overall system health"""
        now = datetime.now()
        
        # Get recent metrics for analysis
        cpu_stats = self.metrics_collector.get_metric_statistics(MetricType.CPU_USAGE)
        memory_stats = self.metrics_collector.get_metric_statistics(MetricType.MEMORY_USAGE)
        
        # Calculate health scores (0-100)
        cpu_health = max(0, 100 - cpu_stats.get("avg", 0))
        memory_health = max(0, 100 - memory_stats.get("avg", 0))
        disk_health = 85.0  # Placeholder - would need disk health metrics
        network_health = 90.0  # Placeholder - would need network health metrics
        application_health = 80.0  # Placeholder - would need app-specific metrics
        
        overall_score = (cpu_health + memory_health + disk_health + 
                        network_health + application_health) / 5
        
        # Generate recommendations
        recommendations = []
        if cpu_health < 50:
            recommendations.append("High CPU usage detected - consider optimizing CPU-intensive operations")
        if memory_health < 50:
            recommendations.append("High memory usage detected - check for memory leaks or optimize memory usage")
            
        return SystemHealth(
            overall_score=overall_score,
            cpu_health=cpu_health,
            memory_health=memory_health,
            disk_health=disk_health,
            network_health=network_health,
            application_health=application_health,
            timestamp=now,
            recommendations=recommendations
        )
        
    def detect_bottlenecks(self) -> List[str]:
        """Detect performance bottlenecks"""
        bottlenecks = []
        
        # CPU bottleneck detection
        cpu_stats = self.metrics_collector.get_metric_statistics(MetricType.CPU_USAGE)
        if cpu_stats.get("avg", 0) > 80:
            bottlenecks.append("CPU bottleneck: High average CPU usage")
            
        # Memory bottleneck detection
        memory_stats = self.metrics_collector.get_metric_statistics(MetricType.MEMORY_USAGE)
        if memory_stats.get("avg", 0) > 85:
            bottlenecks.append("Memory bottleneck: High memory usage")
            
        return bottlenecks
        
    def analyze_trends(self, duration: timedelta = timedelta(hours=1)) -> Dict[MetricType, str]:
        """Analyze performance trends"""
        trends = {}
        
        for metric_type in [MetricType.CPU_USAGE, MetricType.MEMORY_USAGE]:
            recent_metrics = self.metrics_collector.get_recent_metrics(metric_type, 100)
            
            if len(recent_metrics) < 10:
                trends[metric_type] = "insufficient_data"
                continue
                
            # Simple trend analysis - compare first and last quartiles
            values = [m.value for m in recent_metrics]
            first_quarter = values[:len(values)//4]
            last_quarter = values[-len(values)//4:]
            
            first_avg = sum(first_quarter) / len(first_quarter)
            last_avg = sum(last_quarter) / len(last_quarter)
            
            change_percent = ((last_avg - first_avg) / first_avg) * 100
            
            if change_percent > 10:
                trends[metric_type] = "degrading"
            elif change_percent < -10:
                trends[metric_type] = "improving"
            else:
                trends[metric_type] = "stable"
                
        return trends

class PerformanceMonitor:
    """Main performance monitoring system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.metrics_collector = MetricsCollector(
            collection_interval=self.config.get("collection_interval", 1.0)
        )
        self.alert_manager = AlertManager()
        self.analyzer = PerformanceAnalyzer(self.metrics_collector)
        self.running = False
        self._monitor_task: Optional[asyncio.Task] = None
        
        # Setup default alert callback
        self.alert_manager.register_alert_callback(self._default_alert_handler)
        
    async def start_monitoring(self):
        """Start performance monitoring"""
        if self.running:
            return
            
        self.running = True
        self.metrics_collector.start_collection()
        
        # Start monitoring loop
        self._monitor_task = asyncio.create_task(self._monitoring_loop())
        
        logger.info("Performance monitoring started")
        
    async def stop_monitoring(self):
        """Stop performance monitoring"""
        self.running = False
        self.metrics_collector.stop_collection()
        
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
                
        logger.info("Performance monitoring stopped")
        
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Get current metrics
                current_metrics = {}
                for metric_type in [MetricType.CPU_USAGE, MetricType.MEMORY_USAGE]:
                    stats = self.metrics_collector.get_metric_statistics(metric_type)
                    if stats:
                        current_metrics[metric_type] = stats.get("current", 0)
                
                # Check for alerts
                self.alert_manager.check_thresholds(current_metrics)
                
                # Sleep before next check
                await asyncio.sleep(self.config.get("monitoring_interval", 5.0))
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(1.0)
                
    def _default_alert_handler(self, alert: PerformanceAlert):
        """Default alert handler"""
        logger.warning(f"Performance Alert [{alert.level.value.upper()}]: {alert.message}")
        
    def get_system_health(self) -> SystemHealth:
        """Get current system health"""
        return self.analyzer.analyze_system_health()
        
    def get_performance_report(self, duration: timedelta = timedelta(hours=1)) -> PerformanceReport:
        """Generate comprehensive performance report"""
        end_time = datetime.now()
        start_time = end_time - duration
        
        system_health = self.get_system_health()
        
        # Get metrics summary
        metrics_summary = {}
        for metric_type in [MetricType.CPU_USAGE, MetricType.MEMORY_USAGE, 
                           MetricType.DISK_IO, MetricType.NETWORK_IO]:
            stats = self.metrics_collector.get_metric_statistics(metric_type, duration)
            if stats:
                metrics_summary[metric_type] = stats
                
        # Analyze trends
        trends = self.analyzer.analyze_trends(duration)
        
        # Detect bottlenecks
        bottlenecks = self.analyzer.detect_bottlenecks()
        
        # Generate recommendations
        recommendations = system_health.recommendations.copy()
        if bottlenecks:
            recommendations.extend([f"Address bottleneck: {b}" for b in bottlenecks])
            
        return PerformanceReport(
            period_start=start_time,
            period_end=end_time,
            system_health=system_health,
            metrics_summary=metrics_summary,
            trends=trends,
            bottlenecks=bottlenecks,
            recommendations=recommendations,
            cost_analysis={}  # Placeholder for cost analysis
        )
        
    def register_custom_metric(self, name: str, collector: Callable[[], float]):
        """Register custom metric collector"""
        self.metrics_collector.register_custom_metric(name, collector)
        
    def register_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Register alert notification callback"""
        self.alert_manager.register_alert_callback(callback)
        
    def export_metrics(self, filepath: Path, format: str = "json") -> bool:
        """Export metrics to file"""
        try:
            if format.lower() == "json":
                data = {}
                for metric_type, metrics in self.metrics_collector.metrics_history.items():
                    data[metric_type.value] = [
                        {
                            "timestamp": m.timestamp.isoformat(),
                            "value": m.value,
                            "unit": m.unit,
                            "tags": m.tags,
                            "metadata": m.metadata
                        }
                        for m in metrics
                    ]
                    
                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)
                    
                return True
        except Exception as e:
            logger.error(f"Error exporting metrics: {e}")
            return False