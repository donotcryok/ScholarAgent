"""
缓存工具模块
提供简单内存缓存功能，适用于小规模部署
对于生产环境，建议使用 Redis
"""
import time
import hashlib
import json
from typing import Any, Optional, Callable, TypeVar, Dict
from functools import wraps
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


class SimpleCache:
    """简单内存缓存类（线程安全需要配合使用）
    
    注意：对于多进程/多线程环境，建议使用 Redis
    """
    
    def __init__(self, default_ttl: int = 300):
        """初始化缓存
        
        Args:
            default_ttl: 默认过期时间（秒）
        """
        self._cache: Dict[str, tuple[Any, float]] = {}
        self.default_ttl = default_ttl
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "deletes": 0
        }
    
    def _is_expired(self, expiry_time: float) -> bool:
        """检查是否过期"""
        return time.time() > expiry_time
    
    def _cleanup_expired(self):
        """清理过期条目（内部使用，不暴露）"""
        current_time = time.time()
        expired_keys = [
            key for key, (_, expiry) in self._cache.items()
            if self._is_expired(expiry)
        ]
        for key in expired_keys:
            del self._cache[key]
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值
        
        Args:
            key: 缓存键
        
        Returns:
            缓存的值，不存在或已过期返回 None
        """
        if key in self._cache:
            value, expiry = self._cache[key]
            if not self._is_expired(expiry):
                self._stats["hits"] += 1
                return value
            else:
                # 过期删除
                del self._cache[key]
        
        self._stats["misses"] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存的值
            ttl: 过期时间（秒），None 表示使用默认 TTL
        """
        if ttl is None:
            ttl = self.default_ttl
        
        expiry = time.time() + ttl
        self._cache[key] = (value, expiry)
        self._stats["sets"] += 1
    
    def delete(self, key: str) -> bool:
        """删除缓存
        
        Args:
            key: 缓存键
        
        Returns:
            是否删除成功
        """
        if key in self._cache:
            del self._cache[key]
            self._stats["deletes"] += 1
            return True
        return False
    
    def clear(self) -> None:
        """清空所有缓存"""
        self._cache.clear()
        self._stats["deletes"] += len(self._cache)
    
    def get_stats(self) -> Dict[str, int]:
        """获取缓存统计信息"""
        total_requests = self._stats["hits"] + self._stats["misses"]
        hit_rate = (self._stats["hits"] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self._stats,
            "size": len(self._cache),
            "hit_rate": round(hit_rate, 2)
        }
    
    def cleanup(self) -> int:
        """清理所有过期条目
        
        Returns:
            清理的条目数
        """
        self._cleanup_expired()
        return len(self._cache)


# 全局缓存实例
_cache = SimpleCache(default_ttl=300)  # 默认 5 分钟


def cache_key(prefix: str, *args, **kwargs) -> str:
    """生成缓存键
    
    Args:
        prefix: 键前缀
        *args, **kwargs: 用于生成键的参数
    
    Returns:
        缓存键字符串
    """
    # 对参数进行哈希
    key_parts = [prefix]
    
    # 添加位置参数
    for arg in args:
        if isinstance(arg, (str, int, float, bool)):
            key_parts.append(str(arg))
        else:
            # 对复杂对象使用 JSON 序列化
            key_parts.append(json.dumps(arg, sort_keys=True, default=str))
    
    # 添加关键字参数
    for k, v in sorted(kwargs.items()):
        if isinstance(v, (str, int, float, bool)):
            key_parts.append(f"{k}={v}")
        else:
            key_parts.append(f"{k}={json.dumps(v, sort_keys=True, default=str)}")
    
    # 生成 MD5 哈希
    key_string = ":".join(key_parts)
    return f"{prefix}:{hashlib.md5(key_string.encode()).hexdigest()[:12]}"


def cached(ttl: int = 300, key_prefix: str = "default"):
    """缓存装饰器
    
    Args:
        ttl: 缓存过期时间（秒）
        key_prefix: 缓存键前缀
    
    Usage:
        @cached(ttl=60, key_prefix="paper_stats")
        def get_paper_stats(paper_id: int):
            # ...
            pass
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            # 生成缓存键
            key = cache_key(key_prefix, *args, **kwargs)
            
            # 尝试从缓存获取
            cached_value = _cache.get(key)
            if cached_value is not None:
                logger.debug(f"[Cache] Hit: {key}")
                return cached_value
            
            # 缓存未命中，执行函数
            result = func(*args, **kwargs)
            
            # 存入缓存
            _cache.set(key, result, ttl=ttl)
            logger.debug(f"[Cache] Set: {key}, TTL={ttl}s")
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(key_prefix: str, *args, **kwargs) -> int:
    """使缓存失效
    
    Args:
        key_prefix: 缓存键前缀
        *args, **kwargs: 用于生成键的参数
    
    Returns:
        删除的缓存条目数
    """
    key = cache_key(key_prefix, *args, **kwargs)
    deleted = 1 if _cache.delete(key) else 0
    logger.debug(f"[Cache] Invalidate: {key}, deleted={deleted}")
    return deleted


def invalidate_pattern(prefix: str) -> int:
    """使匹配前缀的所有缓存失效
    
    Args:
        prefix: 缓存键前缀模式
    
    Returns:
        删除的缓存条目数
    """
    keys_to_delete = [
        key for key in _cache._cache.keys()
        if key.startswith(prefix)
    ]
    
    for key in keys_to_delete:
        _cache.delete(key)
    
    logger.debug(f"[Cache] Invalidate pattern: {prefix}, deleted={len(keys_to_delete)}")
    return len(keys_to_delete)


def get_cache_stats() -> Dict[str, int]:
    """获取全局缓存统计信息"""
    return _cache.get_stats()


def clear_cache() -> None:
    """清空所有缓存"""
    _cache.clear()
    logger.info("[Cache] Cleared all cache")


# 特定场景的缓存函数
class APICache:
    """API 响应缓存"""
    
    @staticmethod
    def get(key: str) -> Optional[Any]:
        """获取 API 缓存"""
        return _cache.get(f"api:{key}")
    
    @staticmethod
    def set(key: str, value: Any, ttl: int = 60) -> None:
        """设置 API 缓存（默认 1 分钟）"""
        _cache.set(f"api:{key}", value, ttl=ttl)
    
    @staticmethod
    def invalidate(key: str) -> None:
        """使 API 缓存失效"""
        _cache.delete(f"api:{key}")


class DatabaseCache:
    """数据库查询缓存"""
    
    @staticmethod
    def get(key: str) -> Optional[Any]:
        """获取数据库缓存"""
        return _cache.get(f"db:{key}")
    
    @staticmethod
    def set(key: str, value: Any, ttl: int = 300) -> None:
        """设置数据库缓存（默认 5 分钟）"""
        _cache.set(f"db:{key}", value, ttl=ttl)
    
    @staticmethod
    def invalidate(key: str) -> None:
        """使数据库缓存失效"""
        _cache.delete(f"db:{key}")
    
    @staticmethod
    def invalidate_table(table_name: str) -> int:
        """使表的所有缓存失效"""
        return invalidate_pattern(f"db:{table_name}:")