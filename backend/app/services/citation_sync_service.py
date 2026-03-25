"""
引用数据同步服务
负责从 Semantic Scholar 获取真实的引用数据
支持双引擎兜底：Semantic Scholar -> Google Scholar
"""
import json
from typing import Dict, Any, Optional, List
from loguru import logger
from sqlalchemy.orm import Session

from app.models.models import Paper, Citation, Author, CitationAuthor
from app.scraper.semantic_scholar import SemanticScholarScraper
from app.scraper.google_scholar import GoogleScholarScraper


async def sync_paper_citations(
    paper_id: int, 
    db: Session, 
    max_citations: int = 50
) -> Dict[str, Any]:
    """
    同步论文的引用数据
    
    这是核心同步函数，严格使用 Semantic Scholar 的 citations API
    获取"谁引用了本论文"的真实数据。
    
    Args:
        paper_id: 数据库中的论文 ID
        db: 数据库会话
        max_citations: 最大同步引用数
        
    Returns:
        同步结果 {'success': bool, 'count': int, 'message': str}
    """
    result = {
        'success': False,
        'count': 0,
        'message': '',
        'citations': []
    }
    
    try:
        # 获取论文
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            result['message'] = f'论文不存在: ID={paper_id}'
            return result
        
        logger.info(f"[CitationSync] 开始同步论文引用: {paper.title[:50]}")
        
        # 🚨 双引擎策略：Semantic Scholar (主) → Google Scholar (备)
        citations = []
        s2_paper_id = None
        
        # ========== 第一阶段：尝试 Semantic Scholar ==========
        try:
            scraper = SemanticScholarScraper(timeout=30)
            
            # 方式1: 使用 DOI 查询
            if paper.doi:
                logger.info(f"[CitationSync] 使用 DOI 查询: {paper.doi}")
                paper_info = await scraper.get_paper_by_id(f"DOI:{paper.doi}")
                if paper_info:
                    s2_paper_id = paper_info.get("paper_id")
            
            # 方式2: 使用标题查询
            if not s2_paper_id:
                logger.info(f"[CitationSync] 使用标题查询")
                paper_info = await scraper.get_paper_by_title(paper.title)
                if paper_info:
                    s2_paper_id = paper_info.get("paper_id")
            
            if s2_paper_id:
                logger.info(f"[CitationSync] 找到 S2 Paper ID: {s2_paper_id}")
                citations = await scraper.get_paper_citations(s2_paper_id, max_results=max_citations)
                if citations:
                    logger.info(f"[CitationSync] ✅ Semantic Scholar 成功获取 {len(citations)} 条引用")
                else:
                    logger.warning(f"[CitationSync] Semantic Scholar 返回 0 结果")
            else:
                logger.warning(f"[CitationSync] Semantic Scholar 未找到该论文")
                
        except Exception as s2_error:
            # 🚨 关键修复：Semantic Scholar 失败时，不抛异常，而是记录并降级
            logger.warning(f"[CitationSync] ⚠️ Semantic Scholar 失败 ({s2_error}), 准备降级到 Google Scholar...")
        
        # ========== 第二阶段：Google Scholar 兜底 ==========
        # 条件：Semantic Scholar 失败或返回 0 结果
        if not citations:
            logger.info(f"[CitationSync] 🔄 正在回退到 Google Scholar (SerpApi)...")
            
            try:
                gs_scraper = GoogleScholarScraper(timeout=30)
                gs_citations = await gs_scraper.get_citations_by_paper_title(paper.title, max_results=max_citations)
                
                if gs_citations:
                    logger.info(f"[CitationSync] ✅ Google Scholar 兜底成功，获取 {len(gs_citations)} 条引用")
                    citations = gs_citations
                else:
                    logger.warning(f"[CitationSync] Google Scholar 也无结果")
                    
            except Exception as gs_error:
                logger.error(f"[CitationSync] ❌ Google Scholar 兜底也失败: {gs_error}")
        
        # ========== 第三阶段：双引擎都失败 ==========
        if not citations:
            result['success'] = True
            result['message'] = '该论文暂无引用数据（双引擎均已尝试）'
            return result
        
        # 保存引用数据
        saved_count = 0
        for citing_paper in citations:
            try:
                citing_title = citing_paper.get("title", "")
                
                # 🛡️ 防止自己引用自己 - 标题完全一致或高度相似
                if citing_title and paper.title:
                    citing_title_normalized = citing_title.lower().strip()
                    paper_title_normalized = paper.title.lower().strip()
                    
                    # 标题完全一致 -> 丢弃
                    if citing_title_normalized == paper_title_normalized:
                        logger.warning(f"[CitationSync] 跳过自引用: {citing_title[:50]}")
                        continue
                    
                    # 标题高度相似 (>90%) -> 丢弃
                    from difflib import SequenceMatcher
                    similarity = SequenceMatcher(None, citing_title_normalized, paper_title_normalized).ratio()
                    if similarity > 0.9:
                        logger.warning(f"[CitationSync] 跳过相似标题(相似度{similarity:.0%}): {citing_title[:50]}")
                        continue
                
                # 🛡️ 防止自己引用自己 - 外部 ID 一致
                citing_s2_id = citing_paper.get("paper_id") or citing_paper.get("s2_paper_id")
                if citing_s2_id and paper.s2_paper_id:
                    if citing_s2_id == paper.s2_paper_id:
                        logger.warning(f"[CitationSync] 跳过相同 S2 ID 的自引用: {citing_s2_id}")
                        continue
                
                # 检查是否已存在 - 使用正确的字段名 original_paper_id
                existing = db.query(Citation).filter(
                    Citation.original_paper_id == paper_id,
                    Citation.citing_paper_title == citing_title
                ).first()
                
                if existing:
                    continue
                
                # 创建引用记录 - 使用正确的字段名
                citation = Citation(
                    original_paper_id=paper_id,
                    citing_paper_title=citing_title,
                    citing_paper_venue=citing_paper.get("venue", ""),
                    citing_year=citing_paper.get("year"),
                    citing_doi=citing_paper.get("doi", "")
                )
                db.add(citation)
                db.flush()  # 获取 ID
                
                # 处理引用论文的作者
                authors = citing_paper.get("authors", [])
                for author_data in authors:
                    author_name = author_data.get("name", "") if isinstance(author_data, dict) else str(author_data)
                    if not author_name:
                        continue
                    
                    # 查找或创建作者
                    author = db.query(Author).filter(Author.name == author_name).first()
                    if not author:
                        author = Author(name=author_name)
                        db.add(author)
                        db.flush()
                    
                    # 创建引用作者关联
                    citation_author = CitationAuthor(
                        citation_id=citation.id,
                        author_id=author.id
                    )
                    db.add(citation_author)
                
                saved_count += 1
                result['citations'].append({
                    'title': citation.citing_paper_title,
                    'year': citation.citing_year,
                    'venue': citation.citing_paper_venue
                })
                
            except Exception as e:
                logger.warning(f"[CitationSync] 保存引用失败: {e}")
                continue
        
        # 更新论文引用数
        paper.citation_count = saved_count
        db.commit()
        
        # ========== 统计信息 ==========
        total_fetched = len(citations) if citations else 0
        self_citations_removed = total_fetched - saved_count
        
        result['success'] = True
        result['count'] = saved_count
        result['total_fetched'] = total_fetched
        result['self_citations_removed'] = self_citations_removed
        result['message'] = f'成功同步 {saved_count} 条引用数据'
        
        # 详细日志输出
        logger.info(f"[CitationSync] ✅ 同步完成!")
        logger.info(f"[CitationSync] 📊 获取到 {total_fetched} 条引文，已剔除 {self_citations_removed} 条自引用，保存 {saved_count} 条")
        if result.get('source'):
            logger.info(f"[CitationSync] 🔗 数据来源: {result['source']}")
        
        return result
        
    except Exception as e:
        logger.error(f"[CitationSync] 同步失败: {e}")
        db.rollback()
        result['message'] = f'同步失败: {str(e)}'
        return result


async def sync_citations_background(paper_id: int, db_url: str = "sqlite:///./data/scholar.db"):
    """
    后台任务版本的引用同步
    
    用于 BackgroundTasks 调用，创建独立的数据库会话
    
    Args:
        paper_id: 论文 ID
        db_url: 数据库连接字符串
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    try:
        # 创建临时数据库会话
        engine = create_engine(db_url)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        
        try:
            result = await sync_paper_citations(paper_id, db)
            logger.info(f"[CitationSync] 后台同步完成: {result['message']}")
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"[CitationSync] 后台同步异常: {e}")