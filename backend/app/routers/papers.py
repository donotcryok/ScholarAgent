"""
论文相关API路由
v3.0.0: 支持论文元数据自动解析
"""
import json
import os
import re
import asyncio
import tempfile
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks, File, UploadFile, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_, distinct
from pydantic import BaseModel
from loguru import logger

from app.database import get_db
from app.models.models import Paper, Author, PaperAuthorLink, Tag
from app.schemas.schemas import (
    PaperCreate, PaperUpdate, PaperResponse,
    PaperListResponse, ApiResponse, AuthorResponse,
    PaperManualOverride, AuthorRoleUpdate
)
from app.services.paper_parser_service import parse_paper_from_title

router = APIRouter(prefix="/papers", tags=["papers"])


# ==================== 新增的请求模型 ====================

class PaperAutoCreate(BaseModel):
    """自动解析创建论文请求"""
    title: str  # 只需要标题


class PaperPreviewCreate(BaseModel):
    """从预览数据创建论文请求（强制预览-确认-添加流程）"""
    title: str
    year: Optional[int] = None
    venue: Optional[str] = None
    ccf_rank: Optional[str] = None
    core_rank: Optional[str] = None
    abstract: Optional[str] = None
    doi: Optional[str] = None
    citation_count: Optional[int] = 0
    authors: Optional[List] = []
    research_fields: Optional[List[str]] = []
    source_url: Optional[str] = None
    confidence: Optional[int] = None
    auto_parse: bool = True  # 是否自动解析
    # v5.0.0 新增字段 - 全息数据入库
    s2_paper_id: Optional[str] = None
    publisher: Optional[str] = None
    keywords: Optional[List[str]] = []
    data_source: Optional[str] = None


class PaperParseRequest(BaseModel):
    """论文解析请求"""
    title: str


class PaperParseResponse(BaseModel):
    """论文解析响应"""
    success: bool
    message: str
    data: dict


@router.get("", response_model=ApiResponse)
async def get_papers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    ccf_rank: Optional[str] = Query(None, description="CCF评级筛选"),
    core_rank: Optional[str] = Query(None, description="CORE评级筛选"),
    year: Optional[int] = Query(None, description="年份筛选"),
    author_id: Optional[int] = Query(None, description="作者ID筛选"),
    author_name: Optional[str] = Query(None, description="作者姓名筛选（支持模糊匹配）"),
    db: Session = Depends(get_db)
):
    """
    获取论文列表
    支持分页、搜索、筛选、按作者筛选
    
    v4.3 新增：
    - author_name 参数：支持按作者姓名筛选论文
    """
    # V7.4: 基础查询 - 使用 outerjoin 支持跨表作者名搜索
    query = db.query(Paper).outerjoin(
        PaperAuthorLink, Paper.id == PaperAuthorLink.paper_id
    ).outerjoin(
        Author, PaperAuthorLink.author_id == Author.id
    )
    
    # 搜索条件 - V7.4: 扩展支持作者名模糊匹配
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Paper.title.ilike(search_pattern),
                Paper.venue.ilike(search_pattern),
                Author.name.ilike(search_pattern)  # 关键修复：支持作者名搜索
            )
        )
    
    # 筛选条件
    if ccf_rank:
        query = query.filter(Paper.ccf_rank == ccf_rank.upper())
    if core_rank:
        query = query.filter(Paper.core_rank == core_rank.upper())
    if year:
        query = query.filter(Paper.year == year)
    
    # 按作者ID筛选
    if author_id:
        query = query.filter(PaperAuthorLink.author_id == author_id)
    
    # 按作者姓名筛选（模糊匹配）
    if author_name:
        author_pattern = f"%{author_name}%"
        query = query.filter(Author.name.ilike(author_pattern))
    
    # V7.4: 去重 - 由于 JOIN Author 可能产生重复记录
    query = query.distinct()
    
    # 排序（按年份降序，引用数降序）
    query = query.order_by(Paper.year.desc(), Paper.citation_count.desc())
    
    # 总数
    total = query.count()
    
    # 分页
    papers = query.offset((page - 1) * page_size).limit(page_size).all()
    
    # 构建响应
    paper_responses = []
    for paper in papers:
        # 获取作者信息
        author_links = db.query(PaperAuthorLink).filter(
            PaperAuthorLink.paper_id == paper.id
        ).order_by(PaperAuthorLink.author_order).all()
        
        authors = []
        for link in author_links:
            author = db.query(Author).filter(Author.id == link.author_id).first()
            if author:
                authors.append(AuthorResponse(
                    id=author.id,
                    name=author.name,
                    institution=author.institution,
                    profile_url=author.profile_url,
                    honors=author.honors.split(",") if author.honors else [],
                    is_big_shot=author.is_big_shot,
                    is_first_author=link.is_first_author,
                    is_corresponding_author=link.is_corresponding_author,
                    created_at=author.created_at
                ))
        
        paper_responses.append(PaperResponse(
            id=paper.id,
            title=paper.title,
            year=paper.year,
            venue=paper.venue,
            ccf_rank=paper.ccf_rank,
            core_rank=paper.core_rank,
            citation_count=paper.citation_count,
            abstract=paper.abstract,
            doi=paper.doi,
            created_at=paper.created_at,
            updated_at=paper.updated_at,
            authors=authors
        ))
    
    return ApiResponse(
        code=200,
        message="success",
        data=PaperListResponse(
            papers=paper_responses,
            total=total,
            page=page,
            page_size=page_size
        )
    )


@router.get("/author-stats", response_model=ApiResponse)
async def get_author_stats(db: Session = Depends(get_db)):
    """
    获取作者统计信息
    返回每个作者的论文数量，用于侧边栏导航
    注意：此路由必须在 /{paper_id} 之前定义，否则会被误匹配
    """
    try:
        from sqlalchemy import func
        
        # 查询每个作者的论文数量
        author_stats = db.query(
            Author.id,
            Author.name,
            Author.is_big_shot,
            func.count(PaperAuthorLink.paper_id).label('paper_count')
        ).join(
            PaperAuthorLink, Author.id == PaperAuthorLink.author_id
        ).group_by(
            Author.id, Author.name, Author.is_big_shot
        ).order_by(
            func.count(PaperAuthorLink.paper_id).desc()
        ).all()
        
        # 转换为字典列表
        result = []
        for stat in author_stats:
            result.append({
                "id": stat.id,
                "name": stat.name,
                "is_big_shot": stat.is_big_shot,
                "paper_count": stat.paper_count
            })
        
        return ApiResponse(
            code=200,
            message="获取作者统计成功",
            data={"authors": result}
        )
    except Exception as e:
        logger.error(f"获取作者统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{paper_id}", response_model=ApiResponse)
async def get_paper(paper_id: int, db: Session = Depends(get_db)):
    """
    获取单篇论文详情
    """
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 获取作者信息
    author_links = db.query(PaperAuthorLink).filter(
        PaperAuthorLink.paper_id == paper.id
    ).order_by(PaperAuthorLink.author_order).all()
    
    authors = []
    for link in author_links:
        author = db.query(Author).filter(Author.id == link.author_id).first()
        if author:
            authors.append(AuthorResponse(
                id=author.id,
                name=author.name,
                institution=author.institution,
                profile_url=author.profile_url,
                honors=author.honors.split(",") if author.honors else [],
                is_big_shot=author.is_big_shot,
                created_at=author.created_at
            ))
    
    return ApiResponse(
        code=200,
        message="success",
        data=PaperResponse(
            id=paper.id,
            title=paper.title,
            year=paper.year,
            venue=paper.venue,
            ccf_rank=paper.ccf_rank,
            core_rank=paper.core_rank,
            citation_count=paper.citation_count,
            abstract=paper.abstract,
            doi=paper.doi,
            created_at=paper.created_at,
            updated_at=paper.updated_at,
            authors=authors
        )
    )


@router.post("", response_model=ApiResponse)
async def create_paper(paper_data: PaperCreate, db: Session = Depends(get_db)):
    """
    创建新论文（传统方式）
    """
    # 创建论文
    paper = Paper(
        title=paper_data.title,
        year=paper_data.year,
        venue=paper_data.venue,
        ccf_rank=paper_data.ccf_rank,
        core_rank=paper_data.core_rank,
        abstract=paper_data.abstract,
        doi=paper_data.doi
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    
    # 关联作者
    if paper_data.author_ids:
        for idx, author_id in enumerate(paper_data.author_ids):
            author = db.query(Author).filter(Author.id == author_id).first()
            if author:
                link = PaperAuthorLink(
                    paper_id=paper.id,
                    author_id=author_id,
                    author_order=idx + 1
                )
                db.add(link)
        db.commit()
    
    return ApiResponse(
        code=201,
        message="Paper created successfully",
        data={"id": paper.id}
    )


@router.post("/auto-parse", response_model=ApiResponse)
async def create_paper_auto(
    paper_data: PaperAutoCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    自动解析创建论文（v4.2 更新）
    只需输入论文标题，系统自动获取并补全元数据
    
    v4.2 新增：
    - 创建成功后自动触发后台引用同步任务
    - 集成 DOI 直连元数据提取
    - CCF/CORE 本地字典校验
    """
    logger.info(f"[Papers] 自动解析论文: {paper_data.title[:50]}")
    
    # 调用解析服务
    result = await parse_paper_from_title(paper_data.title, db)
    
    if not result.get("success"):
        return ApiResponse(
            code=400,
            message=result.get("message", "论文解析失败"),
            data=result.get("data")
        )
    
    metadata = result.get("data", {})
    
    # 规范化作者列表 - 保留完整的作者信息（包括 is_first_author, is_corresponding_author）
    raw_authors = metadata.get("authors", [])
    normalized_authors = []  # 用于存储作者姓名字符串（兼容旧逻辑）
    author_details = []  # 用于存储完整作者信息
    
    if raw_authors and isinstance(raw_authors, list):
        for idx, author_item in enumerate(raw_authors):
            if isinstance(author_item, dict):
                name = author_item.get("name", "")
                if name:
                    normalized_authors.append(name)
                    author_details.append({
                        "name": name,
                        "is_first_author": author_item.get("is_first_author", idx == 0),  # 默认第一位是第一作者
                        "is_corresponding_author": author_item.get("is_corresponding_author", False)
                    })
            elif isinstance(author_item, str) and author_item:
                normalized_authors.append(author_item)
                author_details.append({
                    "name": author_item,
                    "is_first_author": idx == 0,  # 默认第一位是第一作者
                    "is_corresponding_author": False
                })
    
    logger.info(f"[Papers] 作者解析: 共 {len(normalized_authors)} 位作者")
    for detail in author_details:
        logger.debug(f"[Papers]   - {detail['name']}: first={detail['is_first_author']}, corr={detail['is_corresponding_author']}")
    
    # 创建论文 - 全息数据入库
    paper = Paper(
        title=metadata.get("title") or paper_data.title,
        year=metadata.get("year"),
        venue=metadata.get("venue"),
        ccf_rank=metadata.get("ccf_rank"),
        core_rank=metadata.get("core_rank"),
        abstract=metadata.get("abstract"),
        doi=metadata.get("doi"),
        citation_count=metadata.get("citation_count", 0),
        authors_list=json.dumps(normalized_authors, ensure_ascii=False) if normalized_authors else None,
        research_fields=json.dumps(metadata.get("research_fields", []), ensure_ascii=False) if metadata.get("research_fields") else None,
        auto_rank_confidence=metadata.get("confidence"),
        source_url=metadata.get("url"),
        # v5.0.0 全息数据入库
        s2_paper_id=metadata.get("paper_id"),
        publisher=metadata.get("publisher"),
        keywords=json.dumps(metadata.get("keywords", []), ensure_ascii=False) if metadata.get("keywords") else None,
        data_source=metadata.get("source"),
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    
    # 处理作者 - 使用完整的作者信息
    if author_details:
        for idx, author_info in enumerate(author_details[:20]):  # 最多20个作者
            author_name = author_info["name"]
            if not author_name or not isinstance(author_name, str):
                continue
            
            # 查找或创建作者
            author = db.query(Author).filter(Author.name == author_name).first()
            if not author:
                author = Author(name=author_name)
                db.add(author)
                db.commit()
                db.refresh(author)
            
            # 创建关联 - 包含第一作者和通讯作者标记
            link = PaperAuthorLink(
                paper_id=paper.id,
                author_id=author.id,
                author_order=idx + 1,
                is_first_author=author_info["is_first_author"],
                is_corresponding_author=author_info["is_corresponding_author"]
            )
            db.add(link)
        db.commit()
    
    logger.info(f"[Papers] 论文创建成功: ID={paper.id}, 标题={paper.title[:30]}")
    
    # v4.2: 触发后台引用同步任务
    from app.services.citation_sync_service import sync_citations_background
    from app.config import settings
    
    db_url = settings.DATABASE_URL
    background_tasks.add_task(sync_citations_background, paper.id, db_url)
    logger.info(f"[Papers] 已触发后台引用同步任务: paper_id={paper.id}")
    
    return ApiResponse(
        code=201,
        message="论文自动解析并创建成功，引用数据正在后台同步中...",
        data={
            "id": paper.id,
            "title": paper.title,
            "year": paper.year,
            "venue": paper.venue,
            "ccf_rank": paper.ccf_rank,
            "core_rank": paper.core_rank,
            "authors": normalized_authors,  # 修复：使用正确的变量名
            "research_fields": metadata.get("research_fields", []),
            "confidence": metadata.get("confidence"),
            "source": metadata.get("source")
        }
    )


@router.post("/parse", response_model=ApiResponse)
async def parse_paper_only(paper_data: PaperParseRequest, db: Session = Depends(get_db)):
    """
    仅解析论文元数据，不创建记录
    用于预览解析结果
    """
    import asyncio
    
    logger.info(f"[Papers] 预览解析论文: {paper_data.title[:50]}")
    
    try:
        result = await parse_paper_from_title(paper_data.title, db)
        
        return ApiResponse(
            code=200 if result.get("success") else 400,
            message=result.get("message", "解析完成"),
            data=result.get("data")
        )
    except asyncio.CancelledError:
        logger.info(f"[Papers] 预览解析请求被取消: {paper_data.title[:50]}")
        raise
    except Exception as e:
        logger.error(f"[Papers] 预览解析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search-candidates", response_model=ApiResponse)
async def search_paper_candidates(
    paper_data: PaperParseRequest,
    db: Session = Depends(get_db),
    max_results: int = 5
):
    """
    搜索论文候选列表（极简版）
    
    核心业务流第一步：根据论文标题搜索，返回最多 5 条候选记录
    - 只返回基础信息：标题、作者名、年份、DOI/外部ID
    - 不调用 LLM，快速响应
    - 用户需手动选择其中一条后，再调用 /parse 进行深度解析
    """
    query = paper_data.title.strip()
    logger.info(f"[Papers] 搜索候选: {query[:50]}...")
    
    if not query:
        return ApiResponse(
            code=400,
            message="请输入论文标题",
            data={"candidates": []}
        )
    
    try:
        from app.services.paper_parser_service import search_paper_candidates as _search_candidates
        result = await _search_candidates(query, db, max_results)
        
        return ApiResponse(
            code=200 if result.get("success") else 400,
            message=result.get("message", "搜索完成"),
            data=result.get("data")
        )
    except asyncio.CancelledError:
        logger.info(f"[Papers] 搜索候选请求被取消: {query[:50]}")
        raise
    except Exception as e:
        logger.error(f"[Papers] 搜索候选失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-from-preview", response_model=ApiResponse)
async def create_paper_from_preview(
    paper_data: PaperPreviewCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    从预览数据创建论文（强制预览-确认-添加流程）
    
    用户必须先预览解析结果，确认后再调用此接口创建论文
    避免二次解析导致的数据不一致问题
    """
    logger.info(f"[Papers] 从预览数据创建论文: {paper_data.title[:50]}")
    
    # 规范化作者列表
    raw_authors = paper_data.authors or []
    normalized_authors = []
    author_details = []
    
    if raw_authors and isinstance(raw_authors, list):
        for idx, author_item in enumerate(raw_authors):
            if isinstance(author_item, dict):
                name = author_item.get("name", "")
                if name:
                    normalized_authors.append(name)
                    author_details.append({
                        "name": name,
                        "is_first_author": author_item.get("is_first_author", idx == 0),
                        "is_corresponding_author": author_item.get("is_corresponding_author", False)
                    })
            elif isinstance(author_item, str) and author_item:
                normalized_authors.append(author_item)
                author_details.append({
                    "name": author_item,
                    "is_first_author": idx == 0,
                    "is_corresponding_author": False
                })
    
    # 创建论文 - 全息数据入库
    paper = Paper(
        title=paper_data.title,
        year=paper_data.year,
        venue=paper_data.venue,
        ccf_rank=paper_data.ccf_rank,
        core_rank=paper_data.core_rank,
        abstract=paper_data.abstract,
        doi=paper_data.doi,
        citation_count=paper_data.citation_count or 0,
        authors_list=json.dumps(normalized_authors, ensure_ascii=False) if normalized_authors else None,
        research_fields=json.dumps(paper_data.research_fields, ensure_ascii=False) if paper_data.research_fields else None,
        auto_rank_confidence=paper_data.confidence,
        source_url=paper_data.source_url,
        # v5.0.0 全息数据入库
        s2_paper_id=paper_data.s2_paper_id,
        publisher=paper_data.publisher,
        keywords=json.dumps(paper_data.keywords, ensure_ascii=False) if paper_data.keywords else None,
        data_source=paper_data.data_source,
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    
    # 处理作者
    if author_details:
        for idx, author_info in enumerate(author_details[:20]):
            author_name = author_info["name"]
            if not author_name or not isinstance(author_name, str):
                continue
            
            author = db.query(Author).filter(Author.name == author_name).first()
            if not author:
                author = Author(name=author_name)
                db.add(author)
                db.commit()
                db.refresh(author)
            
            link = PaperAuthorLink(
                paper_id=paper.id,
                author_id=author.id,
                author_order=idx + 1,
                is_first_author=author_info["is_first_author"],
                is_corresponding_author=author_info["is_corresponding_author"]
            )
            db.add(link)
        db.commit()
    
    logger.info(f"[Papers] 论文创建成功: ID={paper.id}, 标题={paper.title[:30]}")
    
    # 触发后台引用同步任务
    from app.services.citation_sync_service import sync_citations_background
    from app.config import settings
    
    db_url = settings.DATABASE_URL
    background_tasks.add_task(sync_citations_background, paper.id, db_url)
    logger.info(f"[Papers] 已触发后台引用同步任务: paper_id={paper.id}")
    
    return ApiResponse(
        code=201,
        message="论文创建成功，引用数据正在后台同步中...",
        data={
            "id": paper.id,
            "title": paper.title,
            "year": paper.year,
            "venue": paper.venue,
            "ccf_rank": paper.ccf_rank,
            "core_rank": paper.core_rank,
            "authors": normalized_authors,
            "research_fields": paper_data.research_fields,
            "confidence": paper_data.confidence
        }
    )


@router.put("/{paper_id}", response_model=ApiResponse)
async def update_paper(
    paper_id: int, 
    paper_data: PaperUpdate, 
    db: Session = Depends(get_db)
):
    """
    更新论文信息
    """
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 更新字段
    update_data = paper_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(paper, field, value)
    
    db.commit()
    db.refresh(paper)
    
    return ApiResponse(
        code=200,
        message="Paper updated successfully",
        data={"id": paper.id}
    )


@router.put("/{paper_id}/manual-override", response_model=ApiResponse)
async def manual_override_paper(
    paper_id: int,
    override_data: PaperManualOverride,
    db: Session = Depends(get_db)
):
    """
    论文人工覆写接口 - 支持完整元数据编辑和作者角色调整
    
    功能：
    1. 论文元数据覆写（标题、年份、venue、评级等）
    2. 作者角色调整（第一作者、通讯作者）
    3. 评级手动覆写（跳过自动匹配）
    
    使用场景：
    - 自动解析的 venue 不准确时手动修正
    - CCF/CORE 评级需要人工干预时
    - 作者角色需要调整时
    """
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    logger.info(f"[Papers] 📝 人工覆写论文 ID={paper_id}: {override_data}")
    
    # ========== 1. 论文元数据更新 ==========
    update_fields = []
    
    if override_data.title is not None:
        paper.title = override_data.title
        update_fields.append("title")
    
    if override_data.year is not None:
        paper.year = override_data.year
        update_fields.append("year")
    
    if override_data.venue is not None:
        paper.venue = override_data.venue
        update_fields.append("venue")
        
        # 如果 venue 更新了，且未设置 override_venue_rank，则自动重新匹配评级
        if not override_data.override_venue_rank:
            from app.services.ranking_service import verify_ranks
            new_ccf, new_core = verify_ranks(override_data.venue, None, None)
            if new_ccf:
                paper.ccf_rank = new_ccf
                update_fields.append(f"ccf_rank(auto:{new_ccf})")
            if new_core:
                paper.core_rank = new_core
                update_fields.append(f"core_rank(auto:{new_core})")
    
    if override_data.abstract is not None:
        paper.abstract = override_data.abstract
        update_fields.append("abstract")
    
    if override_data.doi is not None:
        paper.doi = override_data.doi
        update_fields.append("doi")
    
    # ========== 2. 评级手动覆写 ==========
    # 只有明确设置了 override_venue_rank=True 时才允许手动覆写评级
    if override_data.override_venue_rank:
        if override_data.ccf_rank is not None:
            paper.ccf_rank = override_data.ccf_rank
            update_fields.append(f"ccf_rank(manual:{override_data.ccf_rank})")
        
        if override_data.core_rank is not None:
            paper.core_rank = override_data.core_rank
            update_fields.append(f"core_rank(manual:{override_data.core_rank})")
    
    # ========== 3. 作者角色调整 ==========
    updated_authors = []
    if override_data.authors_roles:
        for role_update in override_data.authors_roles:
            # 查找论文-作者关联
            link = db.query(PaperAuthorLink).filter(
                PaperAuthorLink.paper_id == paper_id,
                PaperAuthorLink.author_id == role_update.author_id
            ).first()
            
            if link:
                if role_update.is_first_author is not None:
                    # 如果设置为第一作者，需要取消其他作者的第一作者标记
                    if role_update.is_first_author:
                        db.query(PaperAuthorLink).filter(
                            PaperAuthorLink.paper_id == paper_id,
                            PaperAuthorLink.is_first_author == True
                        ).update({"is_first_author": False})
                    
                    link.is_first_author = role_update.is_first_author
                
                if role_update.is_corresponding_author is not None:
                    link.is_corresponding_author = role_update.is_corresponding_author
                
                updated_authors.append(role_update.author_id)
                logger.info(f"[Papers] 更新作者角色: author_id={role_update.author_id}, first={role_update.is_first_author}, corr={role_update.is_corresponding_author}")
            else:
                logger.warning(f"[Papers] ⚠️ 未找到论文-作者关联: paper_id={paper_id}, author_id={role_update.author_id}")
    
    # 提交更改
    db.commit()
    db.refresh(paper)
    
    logger.info(f"[Papers] ✅ 人工覆写完成: 更新字段={update_fields}, 作者角色={updated_authors}")
    
    return ApiResponse(
        code=200,
        message="Paper manually overridden successfully",
        data={
            "id": paper.id,
            "updated_fields": update_fields,
            "updated_authors": updated_authors
        }
    )


@router.delete("/{paper_id}", response_model=ApiResponse)
async def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    """
    删除论文（物理级彻底删除）
    
    删除内容包括：
    1. 数据库记录（通过 ORM cascade 自动删除关联的 citations, chat_history, author_links）
    2. 本地 PDF 文件（如果存在）
    """
    import os
    
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 记录删除信息
    paper_title = paper.title[:50] if paper.title else f"ID={paper_id}"
    pdf_path = getattr(paper, 'pdf_path', None)
    
    logger.info(f"[Papers] 开始删除论文: {paper_title}")
    
    # ========== 物理级删除 PDF 文件 ==========
    if pdf_path:
        try:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
                logger.info(f"[Papers] ✅ PDF 文件已删除: {pdf_path}")
            else:
                logger.warning(f"[Papers] ⚠️ PDF 文件不存在: {pdf_path}")
        except PermissionError:
            logger.error(f"[Papers] ❌ PDF 文件删除失败（权限不足）: {pdf_path}")
        except Exception as e:
            logger.error(f"[Papers] ❌ PDF 文件删除失败: {e}")
    
    # ========== 数据库级联删除 ==========
    # ORM cascade 会自动删除：
    # - PaperAuthorLink (cascade="all, delete-orphan")
    # - Citation (cascade="all, delete-orphan")
    # - ChatHistory (cascade="all, delete-orphan")
    try:
        db.delete(paper)
        db.commit()
        logger.info(f"[Papers] ✅ 论文数据库记录已删除: {paper_title}")
    except Exception as e:
        db.rollback()
        logger.error(f"[Papers] ❌ 论文删除失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
    
    return ApiResponse(
        code=200,
        message="论文已彻底删除（含关联数据和PDF文件）",
        data={
            "deleted_paper_id": paper_id,
            "deleted_pdf": pdf_path is not None
        }
    )


@router.post("/clean-garbage", response_model=ApiResponse)
async def clean_garbage_data(db: Session = Depends(get_db)):
    """
    清理测试/垃圾数据
    删除标题为空、标题过短或明显测试数据的论文
    """
    try:
        from app.models.models import Citation, Author, PaperAuthorLink, CitationAuthor
        
        deleted_count = 0
        
        # 查找垃圾论文
        papers = db.query(Paper).all()
        garbage_ids = []
        
        for paper in papers:
            is_garbage = False
            title = paper.title or ""
            
            # 判断是否为垃圾数据
            if not title or len(title.strip()) < 5:
                is_garbage = True
            elif title.lower() in ['test', '测试', 'test paper', 'xxx', 'demo']:
                is_garbage = True
            elif title.startswith('测试') or title.startswith('test'):
                is_garbage = True
            
            if is_garbage:
                garbage_ids.append(paper.id)
        
        # 删除关联数据和论文
        for paper_id in garbage_ids:
            # 删除引用作者关联
            db.query(CitationAuthor).filter(
                CitationAuthor.citation_id.in_(
                    db.query(Citation.id).filter(Citation.paper_id == paper_id)
                )
            ).delete(synchronize_session=False)
            
            # 删除引用
            db.query(Citation).filter(Citation.paper_id == paper_id).delete()
            
            # 删除论文作者关联
            db.query(PaperAuthorLink).filter(PaperAuthorLink.paper_id == paper_id).delete()
            
            # 删除论文
            db.query(Paper).filter(Paper.id == paper_id).delete()
            
            deleted_count += 1
        
        db.commit()
        
        logger.info(f"清理了 {deleted_count} 条垃圾数据")
        
        return ApiResponse(
            code=200,
            message=f"成功清理 {deleted_count} 条垃圾数据",
            data={"deleted_count": deleted_count}
        )
    except Exception as e:
        logger.error(f"清理垃圾数据失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset-database", response_model=ApiResponse)
async def reset_database(db: Session = Depends(get_db)):
    """
    重置数据库 - 删除所有数据
    ⚠️ 危险操作，仅供开发/测试使用
    """
    try:
        from app.models.models import Citation, Author, PaperAuthorLink, CitationAuthor, Tag, Category, Scholar, ChatHistory
        
        # 按依赖顺序删除所有数据
        db.query(CitationAuthor).delete()
        db.query(ChatHistory).delete()
        db.query(Tag).delete()
        db.query(Category).delete()
        db.query(PaperAuthorLink).delete()
        db.query(Citation).delete()
        db.query(Scholar).delete()
        db.query(Author).delete()
        db.query(Paper).delete()
        
        db.commit()
        
        logger.warning("数据库已重置，所有数据已删除")
        
        return ApiResponse(
            code=200,
            message="数据库已重置，所有数据已删除",
            data={"reset": True}
        )
    except Exception as e:
        logger.error(f"重置数据库失败: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==================== PDF 上传与解析 ====================

@router.post("/upload", response_model=ApiResponse)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    上传 PDF 文件并解析元数据
    支持 single file 和批量上传
    """
    from fastapi import UploadFile, File
    from app.services.pdf_parser_service import parse_pdf_upload
    
    # 获取 GLM API 配置
    from app.routers.settings import get_setting_value
    glm_api_key = get_setting_value(db, "GLM_API_KEY")
    glm_base_url = get_setting_value(db, "GLM_BASE_URL") or "https://aihub.arcsysu.cn/v1"
    
    if not glm_api_key:
        raise HTTPException(status_code=400, detail="GLM API Key 未配置，请在设置中配置")
    
    # 这里需要从 request 中获取文件
    # 由于 FastAPI 的限制，我们需要重新定义这个端点
    return ApiResponse(
        code=200,
        message="请使用 /upload-files 端点上传文件",
        data=None
    )


@router.post("/upload-files", response_model=ApiResponse)
async def upload_pdf_files(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """
    上传 PDF 文件并解析元数据
    支持批量上传
    
    【容错机制】
    1. 文件类型校验 - 非 PDF 返回 400 错误
    2. LLM 解析失败 - 返回默认元数据，允许用户手动修改
    3. 数据库错误 - 回滚事务，不影响其他文件
    """
    from app.services.pdf_parser_service import parse_pdf_upload
    from app.routers.settings import get_setting_value
    
    # 前置检查：文件列表不能为空
    if not files or len(files) == 0:
        return ApiResponse(
            code=400,
            message="未选择任何文件",
            data={"results": [], "errors": [{"filename": "", "message": "请选择至少一个 PDF 文件"}]}
        )
    
    # 获取 GLM API 配置
    glm_api_key = get_setting_value(db, "GLM_API_KEY")
    glm_base_url = get_setting_value(db, "GLM_BASE_URL") or "https://aihub.arcsysu.cn/v1"
    
    # 如果没有配置 API Key，仍然允许上传，但使用基础解析
    use_llm = bool(glm_api_key)
    if not use_llm:
        logger.warning("[PDF上传] GLM API Key 未配置，将使用基础解析模式")
    
    results = []
    errors = []
    
    for file in files:
        # 文件名校验
        if not file.filename:
            errors.append({
                "filename": "未知文件",
                "message": "文件名无效"
            })
            continue
        
        # 文件类型校验
        if not file.filename.lower().endswith('.pdf'):
            errors.append({
                "filename": file.filename,
                "message": "不是 PDF 文件，请上传 .pdf 格式文件"
            })
            continue
        
        # 文件大小校验（限制 50MB）
        try:
            content = await file.read()
            if len(content) == 0:
                errors.append({
                    "filename": file.filename,
                    "message": "文件内容为空"
                })
                continue
            if len(content) > 50 * 1024 * 1024:  # 50MB
                errors.append({
                    "filename": file.filename,
                    "message": "文件过大，请上传小于 50MB 的 PDF"
                })
                continue
        except Exception as e:
            errors.append({
                "filename": file.filename,
                "message": f"读取文件失败: {str(e)}"
            })
            continue
        
        try:
            # 解析 PDF（带容错）
            parse_result = await parse_pdf_upload(
                content,
                file.filename,
                glm_api_key=glm_api_key if use_llm else None,
                glm_base_url=glm_base_url
            )
            
            # 提取元数据（即使解析失败也有默认值）
            metadata = parse_result.get("metadata", {})
            
            # 清洗评级字段（防止 "未识别" 等无效值）
            ccf_rank = metadata.get("ccf_rank")
            core_rank = metadata.get("core_rank")
            
            # 验证评级值是否有效
            valid_ccf = ['A', 'B', 'C']
            valid_core = ['A*', 'A', 'B', 'C']
            
            if ccf_rank not in valid_ccf:
                ccf_rank = None
            if core_rank not in valid_core:
                core_rank = None
            
            # 创建论文记录 - 全息数据入库
            paper = Paper(
                title=metadata.get("title") or file.filename.replace('.pdf', '').replace('_', ' '),
                year=metadata.get("year"),
                venue=metadata.get("venue"),
                abstract=metadata.get("abstract"),
                ccf_rank=ccf_rank,
                core_rank=core_rank,
                doi=metadata.get("doi"),
                citation_count=0,
                # v5.0.0 全息数据入库
                authors_list=json.dumps(metadata.get("authors", []), ensure_ascii=False) if metadata.get("authors") else None,
                research_fields=json.dumps(metadata.get("research_fields", []), ensure_ascii=False) if metadata.get("research_fields") else None,
                keywords=json.dumps(metadata.get("keywords", []), ensure_ascii=False) if metadata.get("keywords") else None,
                publisher=metadata.get("publisher"),
                data_source="pdf_upload",
            )
            db.add(paper)
            db.flush()  # 获取 paper.id
            
            # 处理作者
            authors_data = metadata.get("authors", [])
            if authors_data:
                for idx, author_info in enumerate(authors_data):
                    try:
                        if isinstance(author_info, dict):
                            author_name = author_info.get("name", "")
                            is_first = author_info.get("is_first_author", False)
                            is_corresponding = author_info.get("is_corresponding_author", False)
                        else:
                            author_name = str(author_info)
                            is_first = (idx == 0)
                            is_corresponding = (idx == len(authors_data) - 1)
                        
                        if not author_name or not author_name.strip():
                            continue
                        
                        # 查找或创建作者
                        author = db.query(Author).filter(Author.name == author_name.strip()).first()
                        if not author:
                            author = Author(name=author_name.strip())
                            db.add(author)
                            db.flush()
                        
                        # 创建关联
                        link = PaperAuthorLink(
                            paper_id=paper.id,
                            author_id=author.id,
                            author_order=idx + 1,
                            is_first_author=is_first,
                            is_corresponding_author=is_corresponding
                        )
                        db.add(link)
                    except Exception as author_error:
                        logger.warning(f"[PDF上传] 处理作者失败: {author_error}")
                        continue
            
            db.commit()
            
            results.append({
                "filename": file.filename,
                "success": True,
                "paper_id": paper.id,
                "title": paper.title,
                "metadata": metadata,
                "parse_mode": "llm" if use_llm else "basic"
            })
            
            logger.info(f"[PDF上传] 成功解析并创建论文: {paper.title}")
            
        except Exception as e:
            logger.error(f"[PDF上传] 处理文件失败 {file.filename}: {e}")
            # 回滚当前文件的事务
            db.rollback()
            
            # 返回友好的错误信息，而不是让整个请求失败
            errors.append({
                "filename": file.filename,
                "message": f"解析失败: {str(e)[:100]}，请检查 PDF 格式是否正确"
            })
    
    success_count = len(results)
    total_count = len(files)
    
    return ApiResponse(
        code=200,
        message=f"成功导入 {success_count}/{total_count} 篇论文" + (f"，{len(errors)} 个文件处理失败" if errors else ""),
        data={
            "total": total_count,
            "success_count": success_count,
            "error_count": len(errors),
            "results": results,
            "errors": errors
        }
    )


@router.post("/upload-preview", response_model=ApiResponse)
async def preview_pdf_upload(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    """
    预览 PDF 解析结果（不保存到数据库）
    
    【V7.1 升级】PDF 智能解析提取管线
    1. 提取 PDF 标题/DOI
    2. 自动搜索候选论文（复用 DBLP + S2 + LLM 管线）
    3. 返回候选列表供用户手动确认
    
    遵守系统红线：不自动入库，必须用户手动确认
    """
    from app.services.pdf_parser_service import parse_pdf_upload
    from app.services.paper_parser_service import PaperParserService
    from app.routers.settings import get_setting_value
    
    # 获取 GLM API 配置
    glm_api_key = get_setting_value(db, "GLM_API_KEY")
    glm_base_url = get_setting_value(db, "GLM_BASE_URL") or "https://aihub.arcsysu.cn/v1"
    
    if not glm_api_key:
        raise HTTPException(status_code=400, detail="GLM API Key 未配置")
    
    # 初始化论文解析服务（用于搜索候选）
    parser_service = PaperParserService(db)
    
    results = []
    
    for file in files:
        if not file.filename.lower().endswith('.pdf'):
            continue
        
        try:
            content = await file.read()
            parse_result = await parse_pdf_upload(
                content,
                file.filename,
                glm_api_key=glm_api_key,
                glm_base_url=glm_base_url
            )
            
            metadata = parse_result.get("metadata", {})
            extracted_title = metadata.get("title", "")
            extracted_doi = metadata.get("doi", "")
            
            # 使用提取的标题或 DOI 搜索候选论文
            candidates = []
            search_query = extracted_doi or extracted_title
            
            if search_query:
                try:
                    logger.info(f"[PDF预览] 使用 '{search_query[:50]}...' 搜索候选论文")
                    candidate_result = await parser_service.search_with_candidates(
                        search_query,
                        max_results=5
                    )
                    candidates = candidate_result.get("candidates", [])
                    logger.info(f"[PDF预览] 找到 {len(candidates)} 个候选")
                except Exception as e:
                    logger.warning(f"[PDF预览] 候选搜索失败: {e}")
            
            results.append({
                "filename": file.filename,
                "success": parse_result.get("success", False),
                "metadata": metadata,
                "text_preview": parse_result.get("text_preview", "")[:200],
                # V7.1 新增：候选论文列表
                "extracted_title": extracted_title,
                "extracted_doi": extracted_doi,
                "candidates": candidates,
                "search_query": search_query
            })
        except Exception as e:
            logger.error(f"[PDF预览] 处理失败: {e}")
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e),
                "candidates": []
            })
    
    return ApiResponse(
        code=200,
        message="预览完成，请确认选择候选论文",
        data={"results": results}
    )