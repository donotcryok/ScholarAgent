"""
数据库连接模块
支持通过环境变量 DATABASE_URL 指定数据库路径（用于测试隔离）

v6.0.0 性能优化：
- 启用 WAL 模式提升并发读写性能
- 设置 synchronous=NORMAL 平衡安全与性能
- 配置连接池参数
"""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from loguru import logger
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

# 创建引擎，配置连接池和性能参数
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={
        "check_same_thread": False,  # SQLite 需要这个参数
        "timeout": 30,  # 连接超时 30 秒
    },
    pool_pre_ping=True,  # 连接前检查可用性
    pool_recycle=3600,  # 每小时回收连接
    echo=False,  # 不打印 SQL 日志
)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """
    SQLite 性能优化 PRAGMA 配置
    在每个连接建立时执行
    
    WAL 模式优势：
    - 读写不阻塞：多个读取者可以同时工作
    - 写入不阻塞读取：写入时读取仍可进行
    - 更好的并发性能：适合 Web 应用场景
    """
    cursor = dbapi_connection.cursor()
    
    # 1. 启用 WAL 模式（Write-Ahead Logging）
    # 这是 SQLite 并发性能的关键优化
    cursor.execute("PRAGMA journal_mode=WAL;")
    result = cursor.fetchone()
    if result and result[0].upper() == 'WAL':
        logger.debug("[DB] WAL 模式已启用")
    
    # 2. 设置同步级别为 NORMAL
    # FULL: 最安全，每次写入都同步到磁盘（慢）
    # NORMAL: 每个事务同步一次（推荐）
    # OFF: 不同步（最快但可能丢数据）
    cursor.execute("PRAGMA synchronous=NORMAL;")
    
    # 3. 设置缓存大小（单位：页，每页约 4KB）
    # 负数表示 KB，-64000 表示 64MB 缓存
    cursor.execute("PRAGMA cache_size=-64000;")
    
    # 4. 设置临时存储为内存
    cursor.execute("PRAGMA temp_store=MEMORY;")
    
    # 5. 设置 busy_timeout（等待锁释放的超时时间，毫秒）
    cursor.execute("PRAGMA busy_timeout=30000;")
    
    # 6. 启用外键约束
    cursor.execute("PRAGMA foreign_keys=ON;")
    
    cursor.close()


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
    logger.info("[DB] 数据库初始化完成，WAL 模式已启用")


def get_db_stats():
    """获取数据库统计信息（用于监控）"""
    from sqlalchemy import text
    with engine.connect() as conn:
        # 获取页面数
        page_count = conn.execute(text("PRAGMA page_count;")).scalar()
        # 获取缓存命中情况
        cache_status = conn.execute(text("PRAGMA cache_status;")).fetchall()
        return {
            "page_count": page_count,
            "cache_status": dict(cache_status) if cache_status else {}
        }