"""
应用配置模块
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基础配置
    APP_NAME: str = "Scholar Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///./data/scholar.db"
    
    # CORS配置
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]
    
    # API前缀
    API_PREFIX: str = "/api"
    
    # ============== 外部 API 配置 ==============
    # SerpApi (Google Scholar) - 付费，有免费额度
    SERPAPI_KEY: str = ""
    
    # Semantic Scholar API - 免费，推荐使用
    # 获取地址: https://www.semanticscholar.org/product/api#api-key-form
    SEMANTIC_SCHOLAR_API_KEY: str = ""
    
    # GLM-5 大模型配置
    GLM_API_KEY: str = ""
    GLM_BASE_URL: str = "https://aihub.arcsysu.cn/v1/"
    GLM_MODEL: str = "glm-5"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建数据目录
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# 实例化配置
settings = Settings()