#!/usr/bin/env python3
"""
v6.1.0 数据库迁移脚本
为常用查询字段添加索引，提升查询性能

运行方式：
cd backend
python scripts/migrate_v6.py
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.database import engine, SessionLocal
from loguru import logger


def get_existing_indexes(session) -> set:
    """获取现有索引列表"""
    result = session.execute(text(
        "SELECT name FROM sqlite_master WHERE type='index'"
    ))
    return {row[0] for row in result.fetchall()}


def create_index_if_not_exists(session, index_name: str, table: str, columns: str) -> bool:
    """创建索引（如果不存在）"""
    existing = get_existing_indexes(session)
    
    if index_name in existing:
        logger.info(f"  [跳过] 索引 {index_name} 已存在")
        return False
    
    try:
        sql = f"CREATE INDEX {index_name} ON {table}({columns})"
        session.execute(text(sql))
        session.commit()
        logger.info(f"  [创建] 索引 {index_name} ON {table}({columns})")
        return True
    except Exception as e:
        logger.error(f"  [错误] 创建索引 {index_name} 失败: {e}")
        session.rollback()
        return False


def migrate():
    """执行迁移"""
    logger.info("=" * 50)
    logger.info("v6.1.0 数据库迁移 - 添加索引")
    logger.info("=" * 50)
    
    session = SessionLocal()
    
    try:
        # ========== papers 表索引 ==========
        logger.info("\n[1/6] papers 表索引...")
        
        create_index_if_not_exists(session, "idx_papers_title", "papers", "title")
        create_index_if_not_exists(session, "idx_papers_year", "papers", "year")
        create_index_if_not_exists(session, "idx_papers_venue", "papers", "venue")
        create_index_if_not_exists(session, "idx_papers_ccf_rank", "papers", "ccf_rank")
        create_index_if_not_exists(session, "idx_papers_core_rank", "papers", "core_rank")
        create_index_if_not_exists(session, "idx_papers_citation_count", "papers", "citation_count")
        create_index_if_not_exists(session, "idx_papers_doi", "papers", "doi")
        create_index_if_not_exists(session, "idx_papers_s2_paper_id", "papers", "s2_paper_id")
        create_index_if_not_exists(session, "idx_papers_created_at", "papers", "created_at")
        
        # ========== authors 表索引 ==========
        logger.info("\n[2/6] authors 表索引...")
        
        create_index_if_not_exists(session, "idx_authors_name", "authors", "name")
        create_index_if_not_exists(session, "idx_authors_institution", "authors", "institution")
        create_index_if_not_exists(session, "idx_authors_is_big_shot", "authors", "is_big_shot")
        
        # ========== citations 表索引 ==========
        logger.info("\n[3/6] citations 表索引...")
        
        create_index_if_not_exists(session, "idx_citations_original_paper_id", "citations", "original_paper_id")
        create_index_if_not_exists(session, "idx_citations_citing_year", "citations", "citing_year")
        create_index_if_not_exists(session, "idx_citations_citing_paper_venue", "citations", "citing_paper_venue")
        create_index_if_not_exists(session, "idx_citations_created_at", "citations", "created_at")
        
        # ========== paper_author_links 表索引 ==========
        logger.info("\n[4/6] paper_author_links 表索引...")
        
        create_index_if_not_exists(session, "idx_paper_author_links_paper_id", "paper_author_links", "paper_id")
        create_index_if_not_exists(session, "idx_paper_author_links_author_id", "paper_author_links", "author_id")
        create_index_if_not_exists(session, "idx_paper_author_links_is_first_author", "paper_author_links", "is_first_author")
        
        # ========== citation_authors 表索引 ==========
        logger.info("\n[5/6] citation_authors 表索引...")
        
        create_index_if_not_exists(session, "idx_citation_authors_citation_id", "citation_authors", "citation_id")
        create_index_if_not_exists(session, "idx_citation_authors_author_id", "citation_authors", "author_id")
        
        # ========== chat_history 表索引 ==========
        logger.info("\n[6/6] chat_history 表索引...")
        
        create_index_if_not_exists(session, "idx_chat_history_paper_id", "chat_history", "paper_id")
        create_index_if_not_exists(session, "idx_chat_history_role", "chat_history", "role")
        create_index_if_not_exists(session, "idx_chat_history_created_at", "chat_history", "created_at")
        
        # ========== scholars 表索引 ==========
        logger.info("\n[额外] scholars 表索引...")
        
        create_index_if_not_exists(session, "idx_scholars_name", "scholars", "name")
        create_index_if_not_exists(session, "idx_scholars_institution", "scholars", "institution")
        create_index_if_not_exists(session, "idx_scholars_google_scholar_id", "scholars", "google_scholar_id")
        create_index_if_not_exists(session, "idx_scholars_semantic_scholar_id", "scholars", "semantic_scholar_id")
        create_index_if_not_exists(session, "idx_scholars_h_index", "scholars", "h_index")
        create_index_if_not_exists(session, "idx_scholars_citation_count", "scholars", "citation_count")
        create_index_if_not_exists(session, "idx_scholars_is_big_shot", "scholars", "is_big_shot")
        
        logger.info("\n" + "=" * 50)
        logger.info("迁移完成！")
        logger.info("=" * 50)
        
        # 显示索引统计
        existing = get_existing_indexes(session)
        logger.info(f"\n当前数据库共有 {len(existing)} 个索引")
        
    except Exception as e:
        logger.error(f"迁移失败: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def verify_indexes():
    """验证索引是否正确创建"""
    logger.info("\n验证索引...")
    
    session = SessionLocal()
    
    try:
        # 检查关键索引
        key_indexes = [
            "idx_papers_title",
            "idx_papers_year",
            "idx_authors_name",
            "idx_citations_original_paper_id",
            "idx_chat_history_paper_id",
        ]
        
        existing = get_existing_indexes(session)
        
        all_ok = True
        for idx in key_indexes:
            if idx in existing:
                logger.info(f"  ✅ {idx}")
            else:
                logger.warning(f"  ❌ {idx} 缺失")
                all_ok = False
        
        if all_ok:
            logger.info("\n✅ 所有关键索引已正确创建")
        else:
            logger.warning("\n⚠️ 部分索引缺失，请重新运行迁移")
        
        return all_ok
        
    finally:
        session.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="v6.1.0 数据库迁移脚本")
    parser.add_argument("--verify", action="store_true", help="仅验证索引，不执行迁移")
    args = parser.parse_args()
    
    if args.verify:
        verify_indexes()
    else:
        migrate()
        verify_indexes()