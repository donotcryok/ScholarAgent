"""
引用相关API路由
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.models import Paper, Citation, Author, CitationAuthor
from app.schemas.schemas import (
    CitationResponse, CitationDetailResponse, 
    ApiResponse, CitationAuthorResponse, PaperResponse, AuthorResponse
)

router = APIRouter(prefix="/citations", tags=["citations"])


@router.get("/paper/{paper_id}", response_model=ApiResponse)
async def get_paper_citations(paper_id: int, db: Session = Depends(get_db)):
    """
    获取某论文的引用明细
    包含引用者信息，高亮显示大佬作者
    """
    # 检查论文是否存在
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 获取论文作者
    from app.models.models import PaperAuthorLink
    author_links = db.query(PaperAuthorLink).filter(
        PaperAuthorLink.paper_id == paper.id
    ).order_by(PaperAuthorLink.author_order).all()
    
    paper_authors = []
    for link in author_links:
        author = db.query(Author).filter(Author.id == link.author_id).first()
        if author:
            paper_authors.append(AuthorResponse(
                id=author.id,
                name=author.name,
                institution=author.institution,
                profile_url=author.profile_url,
                honors=author.honors.split(",") if author.honors else [],
                is_big_shot=author.is_big_shot,
                created_at=author.created_at
            ))
    
    # 构建论文响应
    paper_response = PaperResponse(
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
        authors=paper_authors
    )
    
    # 获取引用列表
    citations = db.query(Citation).filter(
        Citation.original_paper_id == paper_id
    ).all()
    
    citation_responses = []
    big_shot_count = 0
    
    for citation in citations:
        # 获取引用论文的作者
        citation_authors = db.query(CitationAuthor).filter(
            CitationAuthor.citation_id == citation.id
        ).order_by(CitationAuthor.author_order).all()
        
        author_responses = []
        has_big_shot = False
        
        for ca in citation_authors:
            author = db.query(Author).filter(Author.id == ca.author_id).first()
            if author:
                if author.is_big_shot:
                    has_big_shot = True
                
                author_responses.append(CitationAuthorResponse(
                    id=author.id,
                    name=author.name,
                    institution=author.institution,
                    is_big_shot=author.is_big_shot,
                    honors=author.honors.split(",") if author.honors else [],
                    author_order=ca.author_order
                ))
        
        if has_big_shot:
            big_shot_count += 1
        
        citation_responses.append(CitationResponse(
            id=citation.id,
            original_paper_id=citation.original_paper_id,
            citing_paper_title=citation.citing_paper_title,
            citing_paper_venue=citation.citing_paper_venue,
            citing_year=citation.citing_year,
            citing_doi=citation.citing_doi,
            authors=author_responses,
            created_at=citation.created_at
        ))
    
    return ApiResponse(
        code=200,
        message="success",
        data=CitationDetailResponse(
            paper=paper_response,
            citations=citation_responses,
            total_citations=len(citation_responses),
            big_shot_citations=big_shot_count
        )
    )


@router.get("/stats", response_model=ApiResponse)
async def get_citation_stats(db: Session = Depends(get_db)):
    """
    获取引用统计信息
    """
    # 总引用数
    total_citations = db.query(func.count(Citation.id)).scalar()
    
    # 大佬引用数
    big_shot_citations = db.query(func.count(Citation.id)).join(
        CitationAuthor, Citation.id == CitationAuthor.citation_id
    ).join(
        Author, CitationAuthor.author_id == Author.id
    ).filter(Author.is_big_shot == True).distinct().scalar()
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "total_citations": total_citations,
            "big_shot_citations": big_shot_citations
        }
    )