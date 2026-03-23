"""
API 速率限制中间件
防止 API 滥用，保护服务稳定性
"""
import time
from typing import Dict, Optional, Callable
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    """内存速率限制器（单机版，适合小规模部署）
    
    对于生产环境大规模部署，建议替换为 Redis 版本
    """
    
    def __init__(self):
        # 存储格式: {client_id: {endpoint: [(timestamp, ), ...]}}
        self._requests: Dict[str, Dict[str, list]] = {}
        # 清理间隔（秒）
        self._cleanup_interval = 60
        self._last_cleanup = time.time()
    
    def _cleanup_old_records(self, current_time: float, window_seconds: int):
        """清理过期记录，防止内存泄漏"""
        if current_time - self._last_cleanup < self._cleanup_interval:
            return
        
        self._last_cleanup = current_time
        cutoff = current_time - window_seconds
        
        # 清理过期记录
        for client_id in list(self._requests.keys()):
            for endpoint in list(self._requests[client_id].keys()):
                self._requests[client_id][endpoint] = [
                    ts for ts in self._requests[client_id][endpoint]
                    if ts[0] > cutoff
                ]
                # 如果端点没有记录了，删除
                if not self._requests[client_id][endpoint]:
                    del self._requests[client_id][endpoint]
            # 如果客户端没有记录了，删除
            if not self._requests[client_id]:
                del self._requests[client_id]
    
    def is_allowed(
        self,
        client_id: str,
        endpoint: str,
        max_requests: int,
        window_seconds: int
    ) -> tuple[bool, int, int]:
        """检查请求是否允许
        
        Args:
            client_id: 客户端标识（通常是 IP 地址）
            endpoint: 端点标识
            max_requests: 时间窗口内最大请求数
            window_seconds: 时间窗口（秒）
        
        Returns:
            (是否允许, 剩余配额, 重置时间秒数)
        """
        current_time = time.time()
        
        # 清理过期记录
        self._cleanup_old_records(current_time, window_seconds)
        
        # 初始化客户端记录
        if client_id not in self._requests:
            self._requests[client_id] = {}
        
        if endpoint not in self._requests[client_id]:
            self._requests[client_id][endpoint] = []
        
        # 获取时间窗口内的请求
        cutoff = current_time - window_seconds
        requests_in_window = [
            ts for ts in self._requests[client_id][endpoint]
            if ts[0] > cutoff
        ]
        
        # 计算剩余配额和重置时间
        remaining = max(0, max_requests - len(requests_in_window))
        reset_in = window_seconds if not requests_in_window else int(window_seconds - (current_time - requests_in_window[0][0]))
        reset_in = max(1, reset_in)
        
        # 检查是否超限
        if len(requests_in_window) >= max_requests:
            return False, 0, reset_in
        
        # 记录本次请求
        self._requests[client_id][endpoint].append((current_time,))
        
        return True, remaining - 1, reset_in


# 全局速率限制器实例
rate_limiter = InMemoryRateLimiter()


# 速率限制配置
RATE_LIMITS = {
    # AI 相关接口 - 较严格限制（消耗资源大）
    "/api/ai/": {"max_requests": 30, "window_seconds": 60},  # 每分钟 30 次
    "/api/ai/chat/": {"max_requests": 20, "window_seconds": 60},  # 每分钟 20 次
    "/api/ai/summarize-paper/": {"max_requests": 10, "window_seconds": 60},  # 每分钟 10 次
    
    # 同步接口 - 中等限制
    "/api/sync/": {"max_requests": 20, "window_seconds": 60},  # 每分钟 20 次
    
    # 论文解析接口 - 中等限制
    "/api/papers/auto-parse": {"max_requests": 30, "window_seconds": 60},
    "/api/papers/parse": {"max_requests": 30, "window_seconds": 60},
    "/api/papers/upload": {"max_requests": 10, "window_seconds": 60},
    "/api/papers/upload-files": {"max_requests": 10, "window_seconds": 60},
    
    # 导出接口 - 较宽松限制
    "/api/export/": {"max_requests": 60, "window_seconds": 60},
    
    # 默认限制 - 宽松
    "default": {"max_requests": 100, "window_seconds": 60},
}


def get_rate_limit_config(path: str) -> dict:
    """根据路径获取速率限制配置
    
    Args:
        path: 请求路径
    
    Returns:
        速率限制配置字典
    """
    # 精确匹配优先
    if path in RATE_LIMITS:
        return RATE_LIMITS[path]
    
    # 前缀匹配
    for prefix, config in RATE_LIMITS.items():
        if path.startswith(prefix):
            return config
    
    # 默认配置
    return RATE_LIMITS["default"]


def get_client_id(request: Request) -> str:
    """获取客户端标识
    
    优先使用 X-Forwarded-For（反向代理场景），
    其次使用 X-Real-IP，最后使用 client.host
    """
    # 检查反向代理头
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # 取第一个 IP（最原始的客户端 IP）
        return forwarded.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    
    # 直接连接
    if request.client:
        return request.client.host
    
    return "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """速率限制中间件"""
    
    async def dispatch(self, request: Request, call_next: Callable):
        # 只对 API 路径进行限制
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        # 获取客户端标识
        client_id = get_client_id(request)
        
        # 获取速率限制配置
        config = get_rate_limit_config(request.url.path)
        max_requests = config["max_requests"]
        window_seconds = config["window_seconds"]
        
        # 检查是否允许
        allowed, remaining, reset_in = rate_limiter.is_allowed(
            client_id=client_id,
            endpoint=request.url.path,
            max_requests=max_requests,
            window_seconds=window_seconds
        )
        
        if not allowed:
            logger.warning(
                f"[RateLimit] 客户端 {client_id} 请求 {request.url.path} 超限，"
                f"限制: {max_requests}/{window_seconds}s"
            )
            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "message": "请求过于频繁，请稍后再试",
                    "detail": f"速率限制: {max_requests} 次/{window_seconds} 秒",
                    "retry_after": reset_in
                },
                headers={
                    "Retry-After": str(reset_in),
                    "X-RateLimit-Limit": str(max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_in)
                }
            )
        
        # 添加速率限制头
        response = await call_next(request)
        
        # 注意：Starlette 的 Response 不支持直接添加头
        # 这里通过修改已有的响应来实现
        try:
            response.headers["X-RateLimit-Limit"] = str(max_requests)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_in)
        except Exception:
            pass  # 某些响应类型可能不支持修改头
        
        return response


# 便捷函数：用于路由级别的速率限制检查
def check_rate_limit(request: Request, max_requests: int = 10, window_seconds: int = 60) -> None:
    """在路由中手动检查速率限制
    
    Args:
        request: FastAPI 请求对象
        max_requests: 最大请求数
        window_seconds: 时间窗口（秒）
    
    Raises:
        HTTPException: 超过速率限制时抛出 429 错误
    """
    client_id = get_client_id(request)
    
    allowed, remaining, reset_in = rate_limiter.is_allowed(
        client_id=client_id,
        endpoint=f"manual:{request.url.path}",
        max_requests=max_requests,
        window_seconds=window_seconds
    )
    
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "请求过于频繁，请稍后再试",
                "retry_after": reset_in
            }
        )