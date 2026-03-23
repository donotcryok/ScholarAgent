"""
全局错误处理工具
提供统一的错误响应格式和异常处理
"""
from typing import Optional, Dict, Any
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from loguru import logger
import traceback
import sys


class APIError(Exception):
    """API 错误基类"""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or f"ERR_{status_code}"
        self.details = details or {}
        super().__init__(self.message)


class NotFoundError(APIError):
    """资源不存在错误"""
    
    def __init__(self, resource: str, resource_id: Optional[str] = None):
        message = f"{resource} 不存在"
        if resource_id:
            message = f"{resource} (ID: {resource_id}) 不存在"
        super().__init__(
            message=message,
            status_code=404,
            error_code="NOT_FOUND",
            details={"resource": resource, "resource_id": resource_id}
        )


class ValidationError(APIError):
    """验证错误"""
    
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(
            message=message,
            status_code=422,
            error_code="VALIDATION_ERROR",
            details={"field": field} if field else {}
        )


class AuthenticationError(APIError):
    """认证错误"""
    
    def __init__(self, message: str = "认证失败"):
        super().__init__(
            message=message,
            status_code=401,
            error_code="AUTHENTICATION_ERROR"
        )


class PermissionError(APIError):
    """权限错误"""
    
    def __init__(self, message: str = "权限不足"):
        super().__init__(
            message=message,
            status_code=403,
            error_code="PERMISSION_ERROR"
        )


class RateLimitError(APIError):
    """速率限制错误"""
    
    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="请求过于频繁，请稍后再试",
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            details={"retry_after": retry_after}
        )


class ExternalAPIError(APIError):
    """外部 API 错误"""
    
    def __init__(self, service: str, message: str = "外部服务不可用"):
        super().__init__(
            message=message,
            status_code=502,
            error_code="EXTERNAL_API_ERROR",
            details={"service": service}
        )


class DatabaseError(APIError):
    """数据库错误"""
    
    def __init__(self, operation: str, message: str = "数据库操作失败"):
        super().__init__(
            message=message,
            status_code=500,
            error_code="DATABASE_ERROR",
            details={"operation": operation}
        )


def create_error_response(
    error: Exception,
    include_trace: bool = False
) -> Dict[str, Any]:
    """创建标准错误响应
    
    Args:
        error: 异常对象
        include_trace: 是否包含堆栈跟踪（开发模式）
    
    Returns:
        标准格式的错误响应字典
    """
    if isinstance(error, APIError):
        response = {
            "success": False,
            "message": error.message,
            "error_code": error.error_code,
            "details": error.details
        }
        status_code = error.status_code
    elif isinstance(error, HTTPException):
        response = {
            "success": False,
            "message": str(error.detail),
            "error_code": f"HTTP_{error.status_code}",
            "details": {}
        }
        status_code = error.status_code
    else:
        response = {
            "success": False,
            "message": "服务器内部错误",
            "error_code": "INTERNAL_ERROR",
            "details": {}
        }
        status_code = 500
    
    # 开发模式下添加堆栈跟踪
    if include_trace and not isinstance(error, (APIError, HTTPException)):
        response["trace"] = traceback.format_exc()
    
    return response, status_code


async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    """API 错误处理器
    
    Usage:
        app.add_exception_handler(APIError, api_error_handler)
    """
    logger.error(f"[APIError] {exc.error_code}: {exc.message} - Path: {request.url.path}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code,
            "details": exc.details
        }
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """HTTP 异常处理器
    
    Usage:
        app.add_exception_handler(HTTPException, http_exception_handler)
    """
    logger.warning(f"[HTTP {exc.status_code}] {request.url.path} - {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": str(exc.detail),
            "error_code": f"HTTP_{exc.status_code}"
        }
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """通用异常处理器
    
    Usage:
        app.add_exception_handler(Exception, generic_exception_handler)
    """
    # 记录完整错误信息
    logger.error(f"[Unhandled Exception] {request.url.path}")
    logger.error(traceback.format_exc())
    
    # 返回通用错误响应
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "服务器内部错误，请稍后再试",
            "error_code": "INTERNAL_ERROR"
        }
    )


def register_exception_handlers(app):
    """注册所有异常处理器到 FastAPI 应用
    
    Args:
        app: FastAPI 应用实例
    """
    app.add_exception_handler(APIError, api_error_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
    
    logger.info("[ErrorHandler] Exception handlers registered")


# 便捷函数：用于路由中抛出错误
def raise_not_found(resource: str, resource_id: Optional[str] = None):
    """抛出资源不存在错误"""
    raise NotFoundError(resource, resource_id)


def raise_validation(message: str, field: Optional[str] = None):
    """抛出验证错误"""
    raise ValidationError(message, field)


def raise_external_api(service: str, message: str = "外部服务不可用"):
    """抛出外部 API 错误"""
    raise ExternalAPIError(service, message)