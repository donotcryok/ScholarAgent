"""
数据库连接模块
支持通过环境变量 DATABASE_URL 指定数据库路径（用于测试隔离）
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings, DATA_DIR

# 检查是否通过环境变量指定了数据库 URL（用于测试隔离）
DATABASE_URL_ENV = os.environ.get("DATABASE_URL")

if DATABASE_URL_ENV:
    # 使用环境变量指定的数据库（测试模式）
    SQLALCHEMY_DATABASE_URL = DATABASE_URL_ENV
    # 确保测试数据库目录存在
    if DATABASE_URL_ENV.startswith("sqlite:///"):
        db_path = DATABASE_URL_ENV.replace("sqlite:///", "")
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
else:
    # 使用默认的开发数据库
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_PATH = DATA_DIR / "scholar.db"
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # SQLite需要这个参数
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基类
Base = declarative_base()


def get_db():
    """获取数据库会话的依赖函数"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库，创建所有表"""
    from app.models.models import Paper, Citation, Author, PaperAuthorLink, CitationAuthor
    Base.metadata.create_all(bind=engine)