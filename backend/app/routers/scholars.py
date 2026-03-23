"""
学者管理 API 路由
提供学者的 CRUD 操作和论文关联管理

作者: Scholar Agent Team
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.schemas.schemas import ApiResponse
from app.models.models import Scholar, Paper, Tag, scholar_tags


router = APIRouter(prefix="/scholars", tags=["scholars"])


# ============== 请求/响应模型 ==============

class ScholarCreate(BaseModel):
    """创建学者请求"""
    name: str
    institution: Optional[str] = None
    profile_url: Optional[str] = None
    research_interests: Optional[str] = None
    is_big_shot: bool = False
    honors: Optional[str] = None


class ScholarUpdate(BaseModel):
    """更新学者请求"""
    name: Optional[str] = None
    institution: Optional[str] = None
    profile_url: Optional[str] = None
    research_interests: Optional[str] = None
    is_big_shot: Optional[bool] = None
    honors: Optional[str] = None


class TagCreate(BaseModel):
    """创建标签请求"""
    name: str
    color: Optional[str] = "#6366F1"


class TagUpdate(BaseModel):
    """更新标签请求"""
    name: Optional[str] = None
    color: Optional[str] = None


# ============== 学者 API ==============

@router.get("", response_model=ApiResponse)
async def get_scholars(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_big_shot: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    获取学者列表
    
    Args:
        page: 页码
        page_size: 每页数量
        search: 搜索关键词（姓名/机构）
        is_big_shot: 是否大佬筛选
        
    Returns:
        学者列表
    """
    query = db.query(Scholar)
    
    # 搜索
    if search:
        query = query.filter(
            (Scholar.name.contains(search)) |
            (Scholar.institution.contains(search))
        )
    
    # 大佬筛选
    if is_big_shot is not None:
        query = query.filter(Scholar.is_big_shot == is_big_shot)
    
    # 排序：大佬优先，然后按姓名
    query = query.order_by(Scholar.is_big_shot.desc(), Scholar.name)
    
    # 分页
    total = query.count()
    scholars = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "scholars": [
                {
                    "id": s.id,
                    "name": s.name,
                    "institution": s.institution,
                    "profile_url": s.profile_url,
                    "research_interests": s.research_interests,
                    "is_big_shot": s.is_big_shot,
                    "honors": s.honors.split(",") if s.honors else [],
                    "paper_count": len(s.papers) if hasattr(s, 'papers') else 0,
                    "created_at": s.created_at.isoformat() if s.created_at else None
                }
                for s in scholars
            ],
            "total": total,
            "page": page,
            "page_size": page_size
        }
    )


@router.get("/{scholar_id}", response_model=ApiResponse)
async def get_scholar(
    scholar_id: int,
    db: Session = Depends(get_db)
):
    """
    获取学者详情
    
    Args:
        scholar_id: 学者 ID
        
    Returns:
        学者详情，包含关联的论文
    """
    scholar = db.query(Scholar).filter(Scholar.id == scholar_id).first()
    if not scholar:
        raise HTTPException(status_code=404, detail="Scholar not found")
    
    # 获取关联的论文
    papers = [
        {
            "id": p.id,
            "title": p.title,
            "year": p.year,
            "venue": p.venue,
            "ccf_rank": p.ccf_rank,
            "core_rank": p.core_rank,
            "citation_count": p.citation_count
        }
        for p in scholar.papers
    ] if hasattr(scholar, 'papers') else []
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "id": scholar.id,
            "name": scholar.name,
            "institution": scholar.institution,
            "profile_url": scholar.profile_url,
            "research_interests": scholar.research_interests,
            "is_big_shot": scholar.is_big_shot,
            "honors": scholar.honors.split(",") if scholar.honors else [],
            "papers": papers,
            "created_at": scholar.created_at.isoformat() if scholar.created_at else None
        }
    )


@router.post("", response_model=ApiResponse)
async def create_scholar(
    data: ScholarCreate,
    db: Session = Depends(get_db)
):
    """
    创建学者
    
    Args:
        data: 学者数据
        
    Returns:
        创建的学者
    """
    # 检查是否已存在
    existing = db.query(Scholar).filter(Scholar.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Scholar with this name already exists")
    
    scholar = Scholar(
        name=data.name,
        institution=data.institution,
        profile_url=data.profile_url,
        research_interests=data.research_interests,
        is_big_shot=data.is_big_shot,
        honors=data.honors
    )
    
    db.add(scholar)
    db.commit()
    db.refresh(scholar)
    
    return ApiResponse(
        code=200,
        message="Scholar created successfully",
        data={
            "id": scholar.id,
            "name": scholar.name,
            "institution": scholar.institution,
            "is_big_shot": scholar.is_big_shot
        }
    )


@router.put("/{scholar_id}", response_model=ApiResponse)
async def update_scholar(
    scholar_id: int,
    data: ScholarUpdate,
    db: Session = Depends(get_db)
):
    """
    更新学者信息
    
    Args:
        scholar_id: 学者 ID
        data: 更新数据
        
    Returns:
        更新后的学者
    """
    scholar = db.query(Scholar).filter(Scholar.id == scholar_id).first()
    if not scholar:
        raise HTTPException(status_code=404, detail="Scholar not found")
    
    # 更新字段
    if data.name is not None:
        scholar.name = data.name
    if data.institution is not None:
        scholar.institution = data.institution
    if data.profile_url is not None:
        scholar.profile_url = data.profile_url
    if data.research_interests is not None:
        scholar.research_interests = data.research_interests
    if data.is_big_shot is not None:
        scholar.is_big_shot = data.is_big_shot
    if data.honors is not None:
        scholar.honors = data.honors
    
    db.commit()
    db.refresh(scholar)
    
    return ApiResponse(
        code=200,
        message="Scholar updated successfully",
        data={
            "id": scholar.id,
            "name": scholar.name,
            "institution": scholar.institution,
            "is_big_shot": scholar.is_big_shot
        }
    )


@router.delete("/{scholar_id}", response_model=ApiResponse)
async def delete_scholar(
    scholar_id: int,
    db: Session = Depends(get_db)
):
    """
    删除学者
    
    Args:
        scholar_id: 学者 ID
        
    Returns:
        操作结果
    """
    scholar = db.query(Scholar).filter(Scholar.id == scholar_id).first()
    if not scholar:
        raise HTTPException(status_code=404, detail="Scholar not found")
    
    db.delete(scholar)
    db.commit()
    
    return ApiResponse(
        code=200,
        message="Scholar deleted successfully",
        data={"id": scholar_id}
    )


# ============== 标签 API ==============

@router.get("/tags/all", response_model=ApiResponse)
async def get_all_tags(db: Session = Depends(get_db)):
    """
    获取所有标签
    
    Returns:
        标签列表
    """
    tags = db.query(Tag).order_by(Tag.name).all()
    
    return ApiResponse(
        code=200,
        message="success",
        data=[
            {
                "id": t.id,
                "name": t.name,
                "color": t.color,
                "scholar_count": len(t.scholars) if hasattr(t, 'scholars') else 0
            }
            for t in tags
        ]
    )


@router.post("/tags", response_model=ApiResponse)
async def create_tag(
    data: TagCreate,
    db: Session = Depends(get_db)
):
    """
    创建标签
    
    Args:
        data: 标签数据
        
    Returns:
        创建的标签
    """
    # 检查是否已存在
    existing = db.query(Tag).filter(Tag.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tag with this name already exists")
    
    tag = Tag(
        name=data.name,
        color=data.color
    )
    
    db.add(tag)
    db.commit()
    db.refresh(tag)
    
    return ApiResponse(
        code=200,
        message="Tag created successfully",
        data={
            "id": tag.id,
            "name": tag.name,
            "color": tag.color
        }
    )


@router.put("/tags/{tag_id}", response_model=ApiResponse)
async def update_tag(
    tag_id: int,
    data: TagUpdate,
    db: Session = Depends(get_db)
):
    """
    更新标签
    
    Args:
        tag_id: 标签 ID
        data: 更新数据
        
    Returns:
        更新后的标签
    """
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    
    if data.name is not None:
        tag.name = data.name
    if data.color is not None:
        tag.color = data.color
    
    db.commit()
    db.refresh(tag)
    
    return ApiResponse(
        code=200,
        message="Tag updated successfully",
        data={
            "id": tag.id,
            "name": tag.name,
            "color": tag.color
        }
    )


@router.delete("/tags/{tag_id}", response_model=ApiResponse)
async def delete_tag(
    tag_id: int,
    db: Session = Depends(get_db)
):
    """
    删除标签
    
    Args:
        tag_id: 标签 ID
        
    Returns:
        操作结果
    """
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    
    db.delete(tag)
    db.commit()
    
    return ApiResponse(
        code=200,
        message="Tag deleted successfully",
        data={"id": tag_id}
    )


# ============== 学者-标签关联 API ==============

@router.post("/{scholar_id}/tags/{tag_id}", response_model=ApiResponse)
async def add_tag_to_scholar(
    scholar_id: int,
    tag_id: int,
    db: Session = Depends(get_db)
):
    """
    为学者添加标签
    
    Args:
        scholar_id: 学者 ID
        tag_id: 标签 ID
        
    Returns:
        操作结果
    """
    scholar = db.query(Scholar).filter(Scholar.id == scholar_id).first()
    if not scholar:
        raise HTTPException(status_code=404, detail="Scholar not found")
    
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    
    # 检查是否已关联
    if tag in scholar.tags:
        return ApiResponse(
            code=200,
            message="Tag already associated with this scholar",
            data={"scholar_id": scholar_id, "tag_id": tag_id}
        )
    
    scholar.tags.append(tag)
    db.commit()
    
    return ApiResponse(
        code=200,
        message="Tag added to scholar successfully",
        data={"scholar_id": scholar_id, "tag_id": tag_id}
    )


@router.delete("/{scholar_id}/tags/{tag_id}", response_model=ApiResponse)
async def remove_tag_from_scholar(
    scholar_id: int,
    tag_id: int,
    db: Session = Depends(get_db)
):
    """
    移除学者的标签
    
    Args:
        scholar_id: 学者 ID
        tag_id: 标签 ID
        
    Returns:
        操作结果
    """
    scholar = db.query(Scholar).filter(Scholar.id == scholar_id).first()
    if not scholar:
        raise HTTPException(status_code=404, detail="Scholar not found")
    
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    
    if tag in scholar.tags:
        scholar.tags.remove(tag)
        db.commit()
    
    return ApiResponse(
        code=200,
        message="Tag removed from scholar successfully",
        data={"scholar_id": scholar_id, "tag_id": tag_id}
    )