"""
仪表盘相关API路由
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from sqlalchemy import extract, and_

from app.database import get_db
from app.models.models import Paper, Citation, Author, CitationAuthor
from app.schemas.schemas import ApiResponse, DashboardStats
from app.utils.cache import SimpleCache

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# Dashboard 统计缓存 (30秒 TTL)
_dashboard_cache = SimpleCache(default_ttl=30)


def _compute_dashboard_stats(db: Session) -> dict:
    """计算仪表盘统计数据（内部函数）"""
    # 论文总数
    total_papers = db.query(func.count(Paper.id)).scalar() or 0
    
    # 总引用量
    total_citations = db.query(func.sum(Paper.citation_count)).scalar() or 0
    
    # CCF评级分布
    ccf_a_papers = db.query(func.count(Paper.id)).filter(Paper.ccf_rank == "A").scalar() or 0
    ccf_b_papers = db.query(func.count(Paper.id)).filter(Paper.ccf_rank == "B").scalar() or 0
    ccf_c_papers = db.query(func.count(Paper.id)).filter(Paper.ccf_rank == "C").scalar() or 0
    
    # CORE评级分布
    core_a_star_papers = db.query(func.count(Paper.id)).filter(Paper.core_rank == "A*").scalar() or 0
    core_a_papers = db.query(func.count(Paper.id)).filter(Paper.core_rank == "A").scalar() or 0
    core_b_papers = db.query(func.count(Paper.id)).filter(Paper.core_rank == "B").scalar() or 0
    core_c_papers = db.query(func.count(Paper.id)).filter(Paper.core_rank == "C").scalar() or 0
    
    # 大佬引用次数
    # 查询有大佬作者的引用记录
    big_shot_citations = db.query(func.count(func.distinct(Citation.id))).join(
        CitationAuthor, Citation.id == CitationAuthor.citation_id
    ).join(
        Author, CitationAuthor.author_id == Author.id
    ).filter(Author.is_big_shot == True).scalar() or 0
    
    # 最近引用趋势 - 从数据库实时计算
    recent_citations = []
    try:
        # 获取最近6个月的引用趋势
        today = datetime.now()
        for i in range(5, -1, -1):
            month_date = today - timedelta(days=i * 30)
            year = month_date.year
            month = month_date.month
            
            # 统计该月的引用数量
            month_start = datetime(year, month, 1)
            if month == 12:
                month_end = datetime(year + 1, 1, 1)
            else:
                month_end = datetime(year, month + 1, 1)
            
            count = db.query(func.count(Citation.id)).filter(
                and_(
                    Citation.created_at >= month_start,
                    Citation.created_at < month_end
                )
            ).scalar() or 0
            
            recent_citations.append({
                "date": f"{year}-{month:02d}",
                "count": count
            })
    except Exception as e:
        # 如果计算失败，返回空数据
        recent_citations = []
    
    return {
        "total_papers": total_papers,
        "total_citations": total_citations,
        "big_shot_citations": big_shot_citations,
        "ccf_a_papers": ccf_a_papers,
        "ccf_b_papers": ccf_b_papers,
        "ccf_c_papers": ccf_c_papers,
        "core_a_star_papers": core_a_star_papers,
        "core_a_papers": core_a_papers,
        "core_b_papers": core_b_papers,
        "core_c_papers": core_c_papers,
        "recent_citations": recent_citations
    }


@router.get("/stats", response_model=ApiResponse)
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    获取仪表盘统计数据（带 30 秒缓存）
    """
    # 尝试从缓存获取
    cached_stats = _dashboard_cache.get("dashboard_stats")
    if cached_stats is not None:
        return ApiResponse(
            code=200,
            message="success (cached)",
            data=DashboardStats(**cached_stats)
        )
    
    # 缓存未命中，计算统计数据
    stats = _compute_dashboard_stats(db)
    
    # 存入缓存
    _dashboard_cache.set("dashboard_stats", stats, ttl=30)
    
    return ApiResponse(
        code=200,
        message="success",
        data=DashboardStats(**stats)
    )


@router.get("/recent-citations", response_model=ApiResponse)
async def get_recent_citations(limit: int = 10, db: Session = Depends(get_db)):
    """
    获取最近的引用记录
    """
    citations = db.query(Citation).order_by(
        Citation.created_at.desc()
    ).limit(limit).all()
    
    result = []
    for citation in citations:
        # 获取原论文信息
        paper = db.query(Paper).filter(Paper.id == citation.original_paper_id).first()
        
        # 获取引用作者
        citation_authors = db.query(CitationAuthor).filter(
            CitationAuthor.citation_id == citation.id
        ).all()
        
        authors = []
        for ca in citation_authors:
            author = db.query(Author).filter(Author.id == ca.author_id).first()
            if author:
                authors.append({
                    "name": author.name,
                    "institution": author.institution,
                    "is_big_shot": author.is_big_shot
                })
        
        result.append({
            "id": citation.id,
            "original_paper_title": paper.title if paper else "Unknown",
            "citing_paper_title": citation.citing_paper_title,
            "citing_paper_venue": citation.citing_paper_venue,
            "citing_year": citation.citing_year,
            "authors": authors,
            "created_at": citation.created_at.isoformat()
        })
    
    return ApiResponse(
        code=200,
        message="success",
        data=result
    )


@router.get("/big-shot-authors", response_model=ApiResponse)
async def get_big_shot_authors(db: Session = Depends(get_db)):
    """
    获取大佬作者列表
    """
    authors = db.query(Author).filter(Author.is_big_shot == True).all()
    
    result = []
    for author in authors:
        # 统计该作者的引用次数
        citation_count = db.query(func.count(CitationAuthor.id)).filter(
            CitationAuthor.author_id == author.id
        ).scalar() or 0
        
        result.append({
            "id": author.id,
            "name": author.name,
            "institution": author.institution,
            "honors": author.honors.split(",") if author.honors else [],
            "citation_count": citation_count
        })
    
    # 按引用次数排序
    result.sort(key=lambda x: x["citation_count"], reverse=True)
    
    return ApiResponse(
        code=200,
        message="success",
        data=result
    )