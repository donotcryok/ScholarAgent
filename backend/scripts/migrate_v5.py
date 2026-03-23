#!/usr/bin/env python3
"""
v5.0.0 数据库迁移脚本
添加全息数据入库新字段: s2_paper_id, publisher, keywords, data_source

使用方法:
    python backend/scripts/migrate_v5.py
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from loguru import logger
from app.database import engine


def migrate():
    """执行数据库迁移"""
    logger.info("=" * 60)
    logger.info("Scholar Agent v5.0.0 数据库迁移")
    logger.info("=" * 60)
    
    # 检查表是否存在
    with engine.connect() as conn:
        result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='papers'"))
        if not result.fetchone():
            logger.error("papers 表不存在，请先运行 init_db.py")
            return False
    
    # 要添加的新字段
    new_columns = [
        ("s2_paper_id", "VARCHAR(100)", "Semantic Scholar Paper ID"),
        ("publisher", "VARCHAR(200)", "出版商"),
        ("keywords", "TEXT", "关键词列表，JSON格式"),
        ("data_source", "VARCHAR(50)", "数据来源: semantic_scholar/doi_scraper/llm"),
    ]
    
    # 获取现有列
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(papers)"))
        existing_columns = {row[1] for row in result.fetchall()}
    
    logger.info(f"现有字段: {existing_columns}")
    
    # 添加缺失的列
    added_count = 0
    for col_name, col_type, col_comment in new_columns:
        if col_name not in existing_columns:
            try:
                sql = f"ALTER TABLE papers ADD COLUMN {col_name} {col_type}"
                logger.info(f"添加字段: {col_name} ({col_type})")
                with engine.connect() as conn:
                    conn.execute(text(sql))
                    conn.commit()
                logger.success(f"✅ 字段 {col_name} 添加成功")
                added_count += 1
            except Exception as e:
                logger.error(f"❌ 添加字段 {col_name} 失败: {e}")
        else:
            logger.info(f"⏭️ 字段 {col_name} 已存在，跳过")
    
    # 验证迁移结果
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(papers)"))
        final_columns = {row[1] for row in result.fetchall()}
    
    logger.info(f"迁移后字段: {final_columns}")
    
    # 检查所有新字段是否都已存在
    missing = [col[0] for col in new_columns if col[0] not in final_columns]
    if missing:
        logger.error(f"❌ 迁移不完整，缺失字段: {missing}")
        return False
    
    logger.success("=" * 60)
    logger.success(f"✅ v5.0.0 数据库迁移完成！新增 {added_count} 个字段")
    logger.success("=" * 60)
    return True


if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)