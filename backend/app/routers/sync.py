"""
同步相关API路由
用于触发爬虫同步（已接入真实 API）

支持两种 API：
1. Semantic Scholar API（免费，推荐）- https://www.semanticscholar.org/product/api
2. SerpApi（付费，有免费额度）- https://serpapi.com/
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from loguru import logger

from app.database import get_db
from app.schemas.schemas import ApiResponse
from app.scraper.google_scholar import GoogleScholarScraper, SerpApiError
from app.scraper.semantic_scholar import SemanticScholarScraper, SemanticScholarError
from app.scraper.homepage import HomepageCrawler
from app.config import settings
from app.models.models import Paper, Citation, Author, CitationAuthor


router = APIRouter(prefix="/sync", tags=["sync"])


# ============== 请求/响应模型 ==============

class ScholarSyncRequest(BaseModel):
    """Google Scholar 同步请求"""
    paper_title: str
    max_results: int = 10


class HomepageSyncRequest(BaseModel):
    """个人主页同步请求"""
    url: str


class CitationResult(BaseModel):
    """引用结果"""
    citing_paper_title: str
    citing_paper_venue: str
    citing_year: Optional[int]
    authors: List[dict]


class HonorResult(BaseModel):
    """荣誉识别结果"""
    name: str
    institution: str
    honors: List[str]
    is_big_shot: bool
    research_interests: List[str]
    confidence: float


# ============== API 端点 ==============

@router.post("/scholar", response_model=ApiResponse)
async def sync_from_scholar(
    request: ScholarSyncRequest,
    db: Session = Depends(get_db)
):
    """
    从学术数据库同步引用数据
    
    优先使用免费的 Semantic Scholar API，如果未配置则尝试 SerpApi
    
    Args:
        request: 包含 paper_title 和 max_results
        
    Returns:
        引用数据列表
    """
    logger.info(f"[同步] 开始同步论文: {request.paper_title}")
    
    # ========== 第一步：查找对应的论文记录 ==========
    paper = db.query(Paper).filter(Paper.title == request.paper_title).first()
    if not paper:
        # 尝试模糊匹配
        paper = db.query(Paper).filter(Paper.title.contains(request.paper_title)).first()
    
    if not paper:
        logger.error(f"[同步] 未找到论文: {request.paper_title}")
        raise HTTPException(
            status_code=404,
            detail=f"❌ 未找到论文 '{request.paper_title}'，请先在论文库中添加该论文"
        )
    
    logger.info(f"[同步] 找到论文: ID={paper.id}, 标题={paper.title[:50]}...")
    
    # ========== 第二步：从 API 获取引用数据 ==========
    citations = []
    api_used = None
    last_error = None
    
    # 优先使用 Semantic Scholar API（免费）
    if settings.SEMANTIC_SCHOLAR_API_KEY:
        try:
            logger.info("[同步] 使用 Semantic Scholar API (免费)")
            scraper = SemanticScholarScraper()
            citations = await scraper.get_citations_by_paper_title(
                title=request.paper_title,
                max_results=request.max_results
            )
            api_used = "Semantic Scholar"
        except SemanticScholarError as e:
            logger.error(f"[同步] Semantic Scholar API 错误: {e}")
            last_error = f"Semantic Scholar API 错误: {str(e)}"
        except Exception as e:
            logger.error(f"[同步] Semantic Scholar API 异常: {e}")
            last_error = f"Semantic Scholar API 异常: {str(e)}"
    
    # 如果 Semantic Scholar 未配置或失败，尝试 SerpApi
    if not citations and settings.SERPAPI_KEY:
        try:
            logger.info("[同步] 回退到 SerpApi (Google Scholar)")
            scraper = GoogleScholarScraper()
            citations = await scraper.get_citations_by_paper_title(
                title=request.paper_title,
                max_results=request.max_results
            )
            api_used = "SerpApi (Google Scholar)"
        except SerpApiError as e:
            logger.error(f"[同步] SerpApi 错误: {e}")
            last_error = f"SerpApi 错误: {str(e)}"
        except Exception as e:
            logger.error(f"[同步] SerpApi 异常: {e}")
            last_error = f"SerpApi 异常: {str(e)}"
    
    # ========== 第三步：错误处理 ==========
    if not citations:
        if not settings.SEMANTIC_SCHOLAR_API_KEY and not settings.SERPAPI_KEY:
            raise HTTPException(
                status_code=500,
                detail="❌ 未配置 API Key。请在 .env 文件中设置 SEMANTIC_SCHOLAR_API_KEY 或 SERPAPI_KEY。"
            )
        if last_error:
            raise HTTPException(
                status_code=500,
                detail=f"❌ {last_error}"
            )
        # API 返回空结果，不算错误
        logger.info(f"[同步] API 返回空结果: {request.paper_title}")
        return ApiResponse(
            code=200,
            message=f"同步完成，但未找到引用数据 (via {api_used})" if api_used else "同步完成，未找到引用数据",
            data={
                "paper_id": paper.id,
                "paper_title": request.paper_title,
                "citations_count": 0,
                "citations": [],
                "api_used": api_used,
                "db_saved": 0
            }
        )
    
    # ========== 第四步：数据持久化（关键！） ==========
    saved_count = 0
    try:
        logger.info(f"[同步] 开始写入数据库，共 {len(citations)} 条引用...")
        
        for idx, citation_data in enumerate(citations):
            citing_title = citation_data.get('citing_paper_title', '')
            
            # 🛡️ 防止自己引用自己 - 标题完全一致或高度相似
            if citing_title and paper.title:
                citing_title_normalized = citing_title.lower().strip()
                paper_title_normalized = paper.title.lower().strip()
                
                # 标题完全一致 -> 丢弃
                if citing_title_normalized == paper_title_normalized:
                    logger.warning(f"[同步] 跳过自引用: {citing_title[:50]}")
                    continue
                
                # 标题高度相似 (>90%) -> 丢弃
                from difflib import SequenceMatcher
                similarity = SequenceMatcher(None, citing_title_normalized, paper_title_normalized).ratio()
                if similarity > 0.9:
                    logger.warning(f"[同步] 跳过相似标题(相似度{similarity:.0%}): {citing_title[:50]}")
                    continue
            
            # 🛡️ 防止自己引用自己 - 外部 ID 一致
            citing_s2_id = citation_data.get('s2_paper_id') or citation_data.get('paper_id')
            if citing_s2_id and paper.s2_paper_id:
                if citing_s2_id == paper.s2_paper_id:
                    logger.warning(f"[同步] 跳过相同 S2 ID 的自引用: {citing_s2_id}")
                    continue
            
            # 检查是否已存在（避免重复）
            existing = db.query(Citation).filter(
                Citation.original_paper_id == paper.id,
                Citation.citing_paper_title == citing_title
            ).first()
            
            if existing:
                logger.debug(f"[同步] 引用已存在，跳过: {citing_title[:30]}...")
                continue
            
            # 创建 Citation 记录
            new_citation = Citation(
                original_paper_id=paper.id,
                citing_paper_title=citation_data.get('citing_paper_title', 'Unknown'),
                citing_paper_venue=citation_data.get('citing_paper_venue', ''),
                citing_year=citation_data.get('citing_year')
            )
            db.add(new_citation)
            db.flush()  # 获取 ID
            
            logger.info(f"[同步] 写入引用 #{idx+1}: ID={new_citation.id}, 标题={new_citation.citing_paper_title[:30]}...")
            
            # 处理作者
            authors_data = citation_data.get('authors', [])
            for author_order, author_info in enumerate(authors_data, 1):
                author_name = author_info.get('name', '') if isinstance(author_info, dict) else str(author_info)
                if not author_name:
                    continue
                
                # 查找或创建作者
                author = db.query(Author).filter(Author.name == author_name).first()
                if not author:
                    author = Author(
                        name=author_name,
                        institution=author_info.get('institution', '') if isinstance(author_info, dict) else '',
                        is_big_shot=author_info.get('is_big_shot', False) if isinstance(author_info, dict) else False
                    )
                    db.add(author)
                    db.flush()
                    logger.debug(f"[同步] 创建作者: ID={author.id}, 姓名={author_name}")
                
                # 创建引用-作者关联
                citation_author = CitationAuthor(
                    citation_id=new_citation.id,
                    author_id=author.id,
                    author_order=author_order
                )
                db.add(citation_author)
            
            saved_count += 1
        
        # 更新论文引用数
        paper.citation_count = (paper.citation_count or 0) + saved_count
        logger.info(f"[同步] 更新论文引用数: {paper.citation_count}")
        
        # 提交事务
        db.commit()
        logger.info(f"[同步] ✅ 数据库提交成功！保存了 {saved_count} 条新引用")
        
    except Exception as e:
        db.rollback()
        logger.error(f"[同步] ❌ 数据库写入失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ 数据库写入失败: {str(e)}"
        )
    
    # ========== 第五步：返回结果 ==========
    return ApiResponse(
        code=200,
        message=f"同步成功！保存了 {saved_count} 条新引用 (via {api_used})" if saved_count > 0 else f"同步完成，无新数据 (via {api_used})",
        data={
            "paper_id": paper.id,
            "paper_title": request.paper_title,
            "citations_count": len(citations),
            "citations": citations,
            "api_used": api_used,
            "db_saved": saved_count
        }
    )


@router.get("/scholar/search", response_model=ApiResponse)
async def search_papers(
    query: str = Query(..., description="搜索关键词"),
    max_results: int = Query(10, ge=1, le=20, description="最大结果数"),
    db: Session = Depends(get_db)
):
    """
    搜索论文
    
    使用 SerpApi 搜索 Google Scholar 论文
    
    Args:
        query: 搜索关键词
        max_results: 最大返回结果数
        
    Returns:
        论文列表
    """
    logger.info(f"Paper search triggered: {query}")
    
    try:
        scraper = GoogleScholarScraper()
        papers = await scraper.search_papers(query=query, max_results=max_results)
        
        return ApiResponse(
            code=200,
            message="success",
            data={
                "query": query,
                "papers_count": len(papers),
                "papers": papers
            }
        )
        
    except Exception as e:
        logger.error(f"Error searching papers: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to search papers: {str(e)}"
        )


@router.post("/homepage", response_model=ApiResponse)
async def sync_from_homepage(
    request: HomepageSyncRequest,
    db: Session = Depends(get_db)
):
    """
    从个人主页同步学者信息
    
    使用 GLM-5 大模型智能识别学者荣誉
    
    Args:
        request: 包含主页 URL
        
    Returns:
        学者荣誉信息
    """
    logger.info(f"Homepage sync triggered for: {request.url}")
    
    try:
        # 初始化爬虫
        crawler = HomepageCrawler()
        
        # 提取荣誉信息
        result = await crawler.extract_honors_from_html(url=request.url)
        
        return ApiResponse(
            code=200,
            message="success",
            data={
                "url": request.url,
                "name": result.get("name", ""),
                "institution": result.get("institution", ""),
                "honors": result.get("honors", []),
                "is_big_shot": result.get("is_big_shot", False),
                "research_interests": result.get("research_interests", []),
                "confidence": result.get("confidence", 0.0)
            }
        )
        
    except Exception as e:
        logger.error(f"Error syncing from homepage: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to sync from homepage: {str(e)}"
        )


@router.post("/homepage/text", response_model=ApiResponse)
async def extract_from_text(
    text: str = Query(..., description="文本内容"),
    db: Session = Depends(get_db)
):
    """
    直接从文本提取学者荣誉信息
    
    使用 GLM-5 大模型智能识别（不需要抓取网页）
    
    Args:
        text: 文本内容
        
    Returns:
        学者荣誉信息
    """
    logger.info(f"Text extraction triggered, text length: {len(text)}")
    
    try:
        crawler = HomepageCrawler()
        result = await crawler.extract_honors_from_text(text=text)
        
        return ApiResponse(
            code=200,
            message="success",
            data={
                "name": result.get("name", ""),
                "institution": result.get("institution", ""),
                "honors": result.get("honors", []),
                "is_big_shot": result.get("is_big_shot", False),
                "research_interests": result.get("research_interests", []),
                "confidence": result.get("confidence", 0.0)
            }
        )
        
    except Exception as e:
        logger.error(f"Error extracting from text: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract from text: {str(e)}"
        )


@router.get("/status", response_model=ApiResponse)
async def get_sync_status():
    """
    获取同步服务状态
    
    返回各 API 的配置状态
    """
    import os
    
    serpapi_configured = bool(os.getenv("SERPAPI_KEY", ""))
    glm_configured = bool(os.getenv("GLM_API_KEY", ""))
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "google_scholar": {
                "provider": "SerpApi",
                "configured": serpapi_configured,
                "status": "ready" if serpapi_configured else "api_key_missing"
            },
            "homepage_crawler": {
                "provider": "GLM-5",
                "configured": glm_configured,
                "status": "ready" if glm_configured else "api_key_missing (will use keyword fallback)"
            }
        }
    )