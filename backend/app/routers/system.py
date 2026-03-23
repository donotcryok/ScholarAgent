"""
系统状态 API 路由
提供系统健康检查、性能统计、缓存状态等接口
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.models import Paper, Author, Citation, ChatHistory, Scholar
from app.schemas.schemas import ApiResponse
from app.utils.cache import get_cache_stats
from app.utils.performance import get_performance_stats, get_slow_requests
import time

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/health", response_model=ApiResponse)
async def health_check():
    """健康检查接口"""
    return {
        "success": True,
        "data": {
            "status": "healthy",
            "timestamp": time.time()
        }
    }


@router.get("/stats", response_model=ApiResponse)
async def get_system_stats(db: Session = Depends(get_db)):
    """获取系统统计信息"""
    # 数据库统计
    paper_count = db.query(func.count(Paper.id)).scalar() or 0
    author_count = db.query(func.count(Author.id)).scalar() or 0
    citation_count = db.query(func.count(Citation.id)).scalar() or 0
    scholar_count = db.query(func.count(Scholar.id)).scalar() or 0
    chat_count = db.query(func.count(ChatHistory.id)).scalar() or 0
    
    # 缓存统计
    cache_stats = get_cache_stats()
    
    # 性能统计
    perf_stats = get_performance_stats()
    
    return {
        "success": True,
        "data": {
            "database": {
                "papers": paper_count,
                "authors": author_count,
                "citations": citation_count,
                "scholars": scholar_count,
                "chat_messages": chat_count
            },
            "cache": cache_stats,
            "performance": perf_stats
        }
    }


@router.get("/performance", response_model=ApiResponse)
async def get_performance_report(limit: int = 20):
    """获取性能报告"""
    stats = get_performance_stats()
    slow_requests = get_slow_requests(limit)
    
    return {
        "success": True,
        "data": {
            "summary": stats,
            "slow_requests": slow_requests
        }
    }


@router.get("/cache", response_model=ApiResponse)
async def get_cache_status():
    """获取缓存状态"""
    stats = get_cache_stats()
    
    return {
        "success": True,
        "data": stats
    }


@router.delete("/cache", response_model=ApiResponse)
async def clear_cache():
    """清空缓存"""
    from app.utils.cache import clear_cache
    clear_cache()
    
    return {
        "success": True,
        "message": "缓存已清空"
    }


@router.get("/version", response_model=ApiResponse)
async def get_version():
    """获取版本信息"""
    from app.config import settings
    
    return {
        "success": True,
        "data": {
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "python_version": "3.10+",
            "framework": "FastAPI + Vue 3"
        }
    }