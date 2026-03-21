"""
论文相关API路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.models import Paper, Author, PaperAuthorLink
from app.schemas.schemas import (
    PaperCreate, PaperUpdate, PaperResponse, 
    PaperListResponse, ApiResponse, AuthorResponse
)

router = APIRouter(prefix="/papers", tags=["papers"])


@router.get("", response_model=ApiResponse)
async def get_papers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    ccf_rank: Optional[str] = Query(None, description="CCF评级筛选"),
    core_rank: Optional[str] = Query(None, description="CORE评级筛选"),
    year: Optional[int] = Query(None, description="年份筛选"),
    db: Session = Depends(get_db)
):
    """
    获取论文列表
    支持分页、搜索、筛选
    """
    query = db.query(Paper)
    
    # 搜索条件
    if search:
        query = query.filter(
            or_(
                Paper.title.contains(search),
                Paper.venue.contains(search)
            )
        )
    
    # 筛选条件
    if ccf_rank:
        query = query.filter(Paper.ccf_rank == ccf_rank.upper())
    if core_rank:
        query = query.filter(Paper.core_rank == core_rank.upper())
    if year:
        query = query.filter(Paper.year == year)
    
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
    创建新论文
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


@router.delete("/{paper_id}", response_model=ApiResponse)
async def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    """
    删除论文
    """
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    db.delete(paper)
    db.commit()
    
    return ApiResponse(
        code=200,
        message="Paper deleted successfully",
        data=None
    )