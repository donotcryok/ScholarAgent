"""
FastAPI 应用主入口
"""
# 🔧 强制加载 .env 环境变量（必须在所有其他引用之前）
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.config import settings
from app.database import init_db
from app.routers import papers_router, citations_router, sync_router, dashboard_router, ai_agent_router, settings_router, scholars_router, categories_router, export_router, system_router
from app.middleware import RateLimitMiddleware
from app.utils.error_handler import register_exception_handlers

# 配置日志
logger.remove()
logger.add(sys.stdout, level="INFO", format="{time} | {level} | {message}")

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    科研文献及学者关系管理系统 API
    
    ## 功能模块
    - **论文管理**: CRUD操作管理个人论文库
    - **引用追踪**: 追踪论文引用关系和引用者信息
    - **学者画像**: 识别引用者是否为大佬（IEEE Fellow等）
    - **数据同步**: 从Google Scholar同步数据（Mock实现）
    
    ## 技术栈
    - FastAPI + SQLAlchemy + SQLite
    - Vue 3 + TailwindCSS (前端)
    """,
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加速率限制中间件（v6.1.0 新增）
app.add_middleware(RateLimitMiddleware)

# 注册路由
app.include_router(papers_router, prefix=settings.API_PREFIX)
app.include_router(citations_router, prefix=settings.API_PREFIX)
app.include_router(sync_router, prefix=settings.API_PREFIX)
app.include_router(dashboard_router, prefix=settings.API_PREFIX)
app.include_router(ai_agent_router, prefix=settings.API_PREFIX)
app.include_router(settings_router)  # 设置路由已包含 /api 前缀
app.include_router(scholars_router, prefix=settings.API_PREFIX)
app.include_router(categories_router, prefix=settings.API_PREFIX)
app.include_router(export_router, prefix=settings.API_PREFIX)
# system_router 已包含 /api/system 前缀，无需额外 prefix
app.include_router(system_router)


@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    logger.info("=" * 50)
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 50)
    
    # 初始化数据库
    init_db()
    logger.info("Database initialized")
    
    # 注册全局异常处理器（v6.1.0 新增）
    register_exception_handlers(app)
    
    logger.info(f"API Documentation: http://localhost:8000/docs")
    logger.info(f"CORS Origins: {settings.CORS_ORIGINS}")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行"""
    logger.info("Shutting down application...")


@app.get("/", tags=["root"])
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["health"])
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )