"""
性能监控工具
提供请求计时、慢查询检测、性能统计等功能
"""
import time
import functools
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """性能指标数据类"""
    name: str
    duration_ms: float
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "duration_ms": round(self.duration_ms, 2),
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self, slow_threshold_ms: float = 1000.0):
        """
        Args:
            slow_threshold_ms: 慢操作阈值（毫秒）
        """
        self.slow_threshold_ms = slow_threshold_ms
        self._metrics: List[PerformanceMetric] = []
        self._active_timers: Dict[str, float] = {}
    
    def start_timer(self, name: str) -> None:
        """开始计时
        
        Args:
            name: 计时器名称
        """
        self._active_timers[name] = time.perf_counter()
    
    def stop_timer(self, name: str, metadata: Optional[Dict[str, Any]] = None) -> Optional[float]:
        """停止计时并记录
        
        Args:
            name: 计时器名称
            metadata: 附加元数据
        
        Returns:
            耗时（毫秒），如果计时器不存在则返回 None
        """
        if name not in self._active_timers:
            logger.warning(f"[Performance] 计时器 '{name}' 不存在")
            return None
        
        start_time = self._active_timers.pop(name)
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        metric = PerformanceMetric(
            name=name,
            duration_ms=duration_ms,
            metadata=metadata or {}
        )
        self._metrics.append(metric)
        
        # 慢操作警告
        if duration_ms > self.slow_threshold_ms:
            logger.warning(
                f"[Performance] 慢操作: {name} 耗时 {duration_ms:.2f}ms"
            )
        else:
            logger.debug(f"[Performance] {name}: {duration_ms:.2f}ms")
        
        return duration_ms
    
    def record(self, name: str, duration_ms: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """直接记录性能指标
        
        Args:
            name: 指标名称
            duration_ms: 耗时（毫秒）
            metadata: 附加元数据
        """
        metric = PerformanceMetric(
            name=name,
            duration_ms=duration_ms,
            metadata=metadata or {}
        )
        self._metrics.append(metric)
        
        if duration_ms > self.slow_threshold_ms:
            logger.warning(f"[Performance] 慢操作: {name} 耗时 {duration_ms:.2f}ms")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取性能统计
        
        Returns:
            统计信息字典
        """
        if not self._metrics:
            return {
                "total_requests": 0,
                "avg_duration_ms": 0,
                "max_duration_ms": 0,
                "slow_requests": 0
            }
        
        durations = [m.duration_ms for m in self._metrics]
        slow_count = sum(1 for d in durations if d > self.slow_threshold_ms)
        
        return {
            "total_requests": len(self._metrics),
            "avg_duration_ms": round(sum(durations) / len(durations), 2),
            "max_duration_ms": round(max(durations), 2),
            "min_duration_ms": round(min(durations), 2),
            "slow_requests": slow_count,
            "slow_threshold_ms": self.slow_threshold_ms
        }
    
    def get_slow_requests(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取慢请求列表
        
        Args:
            limit: 返回数量限制
        
        Returns:
            慢请求列表
        """
        slow_metrics = [
            m for m in self._metrics
            if m.duration_ms > self.slow_threshold_ms
        ]
        slow_metrics.sort(key=lambda x: x.duration_ms, reverse=True)
        
        return [m.to_dict() for m in slow_metrics[:limit]]
    
    def clear(self) -> None:
        """清空所有记录"""
        self._metrics.clear()
        self._active_timers.clear()


# 全局性能监控器实例
performance_monitor = PerformanceMonitor(slow_threshold_ms=1000.0)


def timed(name: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None):
    """计时装饰器
    
    Usage:
        @timed("database_query")
        async def query_database():
            ...
        
        @timed()  # 使用函数名作为名称
        def process_data():
            ...
    """
    def decorator(func: Callable) -> Callable:
        timer_name = name or func.__name__
        
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            performance_monitor.start_timer(timer_name)
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                performance_monitor.stop_timer(timer_name, metadata)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            performance_monitor.start_timer(timer_name)
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                performance_monitor.stop_timer(timer_name, metadata)
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


class PerformanceContext:
    """性能计时上下文管理器
    
    Usage:
        with PerformanceContext("database_query"):
            # ... 数据库操作
    """
    
    def __init__(self, name: str, metadata: Optional[Dict[str, Any]] = None):
        self.name = name
        self.metadata = metadata
        self.duration_ms: Optional[float] = None
    
    def __enter__(self):
        performance_monitor.start_timer(self.name)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.duration_ms = performance_monitor.stop_timer(self.name, self.metadata)
        return False
    
    async def __aenter__(self):
        performance_monitor.start_timer(self.name)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.duration_ms = performance_monitor.stop_timer(self.name, self.metadata)
        return False


def get_performance_stats() -> Dict[str, Any]:
    """获取全局性能统计"""
    return performance_monitor.get_stats()


def get_slow_requests(limit: int = 10) -> List[Dict[str, Any]]:
    """获取慢请求列表"""
    return performance_monitor.get_slow_requests(limit)


def clear_performance_stats() -> None:
    """清空性能统计"""
    performance_monitor.clear()


# FastAPI 中间件集成
async def performance_middleware(request, call_next):
    """性能监控中间件
    
    Usage:
        app.middleware("http")(performance_middleware)
    """
    # 排除健康检查等路径
    if request.url.path in ["/health", "/", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    timer_name = f"request:{request.method}:{request.url.path}"
    performance_monitor.start_timer(timer_name)
    
    try:
        response = await call_next(request)
        return response
    finally:
        duration = performance_monitor.stop_timer(timer_name, {
            "method": request.method,
            "path": request.url.path,
            "status_code": getattr(response, 'status_code', None)
        })