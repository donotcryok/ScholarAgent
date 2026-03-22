#!/usr/bin/env python3
"""
数据库清理脚本
用于清理自动化测试产生的垃圾数据，保留用户真实数据

使用方法:
    cd backend
    python scripts/clean_dev_db.py
    
    # 或者使用命令行参数
    python scripts/clean_dev_db.py --reset  # 完全重置数据库
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models.models import Paper, Citation, Author, PaperAuthorLink, CitationAuthor
from loguru import logger


# 垃圾数据特征关键词
GARBAGE_KEYWORDS = [
    # XSS 测试
    '<script>',
    'javascript:',
    'onerror',
    'onload',
    'alert(',
    # SQL 注入测试
    'DROP TABLE',
    'SELECT *',
    'UNION SELECT',
    '--',
    "1=1",
    "OR '1",
    # 超长测试字符串
    'AAAA',  # 超长 A 字符串
    'BBBB',
    # 测试标识
    'test_',
    'Test Paper',
    'Invalid',
    'Malformed',
    'extremely_long_title',
]


def is_garbage_title(title: str) -> bool:
    """检查标题是否为垃圾数据"""
    if not title:
        return False
    
    title_lower = title.lower()
    
    for keyword in GARBAGE_KEYWORDS:
        if keyword.lower() in title_lower:
            return True
    
    # 检查是否为超长标题（超过 200 字符的测试数据）
    if len(title) > 200:
        return True
    
    return False


def clean_garbage_data(session, dry_run: bool = False):
    """清理垃圾数据"""
    logger.info("开始扫描垃圾数据...")
    
    # 获取所有论文
    all_papers = session.query(Paper).all()
    garbage_papers = []
    
    for paper in all_papers:
        if is_garbage_title(paper.title):
            garbage_papers.append(paper)
    
    if not garbage_papers:
        logger.info("✅ 未发现垃圾数据，数据库很干净！")
        return 0
    
    logger.info(f"🔍 发现 {len(garbage_papers)} 条垃圾数据:")
    print("-" * 60)
    for i, paper in enumerate(garbage_papers, 1):
        title_preview = paper.title[:50] + "..." if len(paper.title) > 50 else paper.title
        print(f"  {i}. ID={paper.id}: {title_preview}")
    print("-" * 60)
    
    if dry_run:
        logger.info("🔍 [预览模式] 不会实际删除数据")
        return len(garbage_papers)
    
    # 删除垃圾数据
    deleted_count = 0
    for paper in garbage_papers:
        try:
            # 先删除关联的引用作者
            citations = session.query(Citation).filter(Citation.paper_id == paper.id).all()
            for citation in citations:
                session.query(CitationAuthor).filter(CitationAuthor.citation_id == citation.id).delete()
            
            # 删除引用
            session.query(Citation).filter(Citation.paper_id == paper.id).delete()
            
            # 删除论文作者关联
            session.query(PaperAuthorLink).filter(PaperAuthorLink.paper_id == paper.id).delete()
            
            # 删除论文
            session.query(Paper).filter(Paper.id == paper.id).delete()
            
            deleted_count += 1
            logger.debug(f"已删除论文 ID={paper.id}")
        except Exception as e:
            logger.error(f"删除论文 ID={paper.id} 失败: {e}")
    
    session.commit()
    logger.info(f"✅ 成功清理 {deleted_count} 条垃圾数据！")
    
    return deleted_count


def reset_database(session, engine):
    """完全重置数据库"""
    logger.warning("⚠️ 即将完全重置数据库，所有数据将被删除！")
    
    confirm = input("确认要重置数据库吗？输入 'YES' 确认: ")
    if confirm != 'YES':
        logger.info("已取消重置操作")
        return False
    
    # 删除所有数据
    logger.info("正在删除所有数据...")
    
    # 按依赖顺序删除
    session.query(CitationAuthor).delete()
    session.query(PaperAuthorLink).delete()
    session.query(Citation).delete()
    session.query(Author).delete()
    session.query(Paper).delete()
    
    session.commit()
    
    # 重新初始化
    logger.info("正在重新初始化数据库...")
    from app.models.models import Base
    Base.metadata.create_all(bind=engine)
    
    logger.info("✅ 数据库已重置！")
    return True


def show_stats(session):
    """显示数据库统计"""
    papers_count = session.query(Paper).count()
    citations_count = session.query(Citation).count()
    authors_count = session.query(Author).count()
    
    print("\n📊 数据库统计:")
    print(f"  - 论文数量: {papers_count}")
    print(f"  - 引用数量: {citations_count}")
    print(f"  - 作者数量: {authors_count}")
    print()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='数据库清理脚本')
    parser.add_argument('--reset', action='store_true', help='完全重置数据库')
    parser.add_argument('--dry-run', action='store_true', help='预览模式，不实际删除')
    parser.add_argument('--stats', action='store_true', help='仅显示统计信息')
    args = parser.parse_args()
    
    # 连接数据库
    db_path = Path(__file__).parent.parent / "data" / "scholar.db"
    logger.info(f"数据库路径: {db_path}")
    
    if not db_path.exists():
        logger.error(f"数据库文件不存在: {db_path}")
        sys.exit(1)
    
    engine = create_engine(f"sqlite:///{db_path}")
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # 显示统计
        show_stats(session)
        
        if args.stats:
            return
        
        if args.reset:
            reset_database(session, engine)
            show_stats(session)
        else:
            # 清理垃圾数据
            clean_garbage_data(session, dry_run=args.dry_run)
            show_stats(session)
    
    finally:
        session.close()


if __name__ == '__main__':
    main()