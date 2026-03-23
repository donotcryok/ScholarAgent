"""
分类管理 API 路由
支持论文的文件夹式分类管理
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.models.models import Category, Paper, paper_categories
from app.schemas.schemas import ApiResponse

router = APIRouter(prefix="/categories", tags=["categories"])


# ==================== Pydantic Models ====================

class CategoryCreate(BaseModel):
    """创建分类请求"""
    name: str
    parent_id: Optional[int] = None
    icon: Optional[str] = "📁"


class CategoryUpdate(BaseModel):
    """更新分类请求"""
    name: Optional[str] = None
    parent_id: Optional[int] = None
    icon: Optional[str] = None


class CategoryResponse(BaseModel):
    """分类响应"""
    id: int
    name: str
    parent_id: Optional[int]
    icon: Optional[str]
    paper_count: int = 0
    children: List["CategoryResponse"] = []


# ==================== API Endpoints ====================

@router.get("", response_model=ApiResponse)
async def get_categories(
    include_count: bool = True,
    db: Session = Depends(get_db)
):
    """
    获取所有分类（树形结构）
    
    Args:
        include_count: 是否包含论文数量统计
    """
    # 获取所有分类
    categories = db.query(Category).all()
    
    # 统计每个分类的论文数量
    paper_counts = {}
    if include_count:
        counts = db.query(
            paper_categories.c.category_id,
            func.count(paper_categories.c.paper_id).label('count')
        ).group_by(paper_categories.c.category_id).all()
        
        paper_counts = {c.category_id: c.count for c in counts}
    
    # 构建树形结构
    def build_tree(parent_id=None):
        result = []
        for cat in categories:
            if cat.parent_id == parent_id:
                cat_dict = {
                    "id": cat.id,
                    "name": cat.name,
                    "parent_id": cat.parent_id,
                    "icon": cat.icon,
                    "paper_count": paper_counts.get(cat.id, 0),
                    "children": build_tree(cat.id)
                }
                result.append(cat_dict)
        return result
    
    tree = build_tree()
    
    return ApiResponse(
        code=200,
        message="获取分类列表成功",
        data=tree
    )


@router.get("/flat", response_model=ApiResponse)
async def get_categories_flat(db: Session = Depends(get_db)):
    """获取所有分类（扁平列表）"""
    categories = db.query(Category).all()
    
    # 统计论文数量
    counts = db.query(
        paper_categories.c.category_id,
        func.count(paper_categories.c.paper_id).label('count')
    ).group_by(paper_categories.c.category_id).all()
    
    paper_counts = {c.category_id: c.count for c in counts}
    
    result = [
        {
            "id": cat.id,
            "name": cat.name,
            "parent_id": cat.parent_id,
            "icon": cat.icon,
            "paper_count": paper_counts.get(cat.id, 0)
        }
        for cat in categories
    ]
    
    return ApiResponse(
        code=200,
        message="获取分类列表成功",
        data=result
    )


@router.post("", response_model=ApiResponse)
async def create_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db)
):
    """创建新分类"""
    # 检查名称是否重复
    existing = db.query(Category).filter(Category.name == category_data.name).first()
    if existing:
        return ApiResponse(
            code=400,
            message=f"分类名称 '{category_data.name}' 已存在",
            data=None
        )
    
    # 检查父分类是否存在
    if category_data.parent_id:
        parent = db.query(Category).filter(Category.id == category_data.parent_id).first()
        if not parent:
            return ApiResponse(
                code=400,
                message="父分类不存在",
                data=None
            )
    
    category = Category(
        name=category_data.name,
        parent_id=category_data.parent_id,
        icon=category_data.icon
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return ApiResponse(
        code=201,
        message="分类创建成功",
        data={
            "id": category.id,
            "name": category.name,
            "parent_id": category.parent_id,
            "icon": category.icon
        }
    )


@router.put("/{category_id}", response_model=ApiResponse)
async def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    db: Session = Depends(get_db)
):
    """更新分类"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    
    # 更新字段
    if category_data.name is not None:
        # 检查名称是否重复
        existing = db.query(Category).filter(
            Category.name == category_data.name,
            Category.id != category_id
        ).first()
        if existing:
            return ApiResponse(
                code=400,
                message=f"分类名称 '{category_data.name}' 已存在",
                data=None
            )
        category.name = category_data.name
    
    if category_data.parent_id is not None:
        # 不能将自己设为父分类
        if category_data.parent_id == category_id:
            return ApiResponse(
                code=400,
                message="不能将自己设为父分类",
                data=None
            )
        category.parent_id = category_data.parent_id
    
    if category_data.icon is not None:
        category.icon = category_data.icon
    
    db.commit()
    db.refresh(category)
    
    return ApiResponse(
        code=200,
        message="分类更新成功",
        data={
            "id": category.id,
            "name": category.name,
            "parent_id": category.parent_id,
            "icon": category.icon
        }
    )


@router.delete("/{category_id}", response_model=ApiResponse)
async def delete_category(
    category_id: int,
    move_to: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    删除分类
    
    Args:
        category_id: 要删除的分类ID
        move_to: 将该分类下的论文移动到目标分类（可选）
    """
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    
    # 处理子分类
    children = db.query(Category).filter(Category.parent_id == category_id).all()
    for child in children:
        child.parent_id = category.parent_id  # 子分类提升到父级
    
    # 处理论文关联
    if move_to:
        # 移动论文到目标分类
        target = db.query(Category).filter(Category.id == move_to).first()
        if not target:
            return ApiResponse(
                code=400,
                message="目标分类不存在",
                data=None
            )
        
        # 更新论文的分类关联
        db.execute(
            paper_categories.update()
            .where(paper_categories.c.category_id == category_id)
            .values(category_id=move_to)
        )
    else:
        # 删除论文关联
        db.execute(
            paper_categories.delete()
            .where(paper_categories.c.category_id == category_id)
        )
    
    db.delete(category)
    db.commit()
    
    return ApiResponse(
        code=200,
        message="分类删除成功",
        data=None
    )


@router.post("/{category_id}/papers/{paper_id}", response_model=ApiResponse)
async def add_paper_to_category(
    category_id: int,
    paper_id: int,
    db: Session = Depends(get_db)
):
    """将论文添加到分类"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 检查是否已关联
    existing = db.execute(
        paper_categories.select().where(
            paper_categories.c.category_id == category_id,
            paper_categories.c.paper_id == paper_id
        )
    ).fetchone()
    
    if existing:
        return ApiResponse(
            code=400,
            message="论文已在该分类中",
            data=None
        )
    
    # 添加关联
    db.execute(
        paper_categories.insert().values(
            category_id=category_id,
            paper_id=paper_id
        )
    )
    db.commit()
    
    return ApiResponse(
        code=200,
        message="论文已添加到分类",
        data=None
    )


@router.delete("/{category_id}/papers/{paper_id}", response_model=ApiResponse)
async def remove_paper_from_category(
    category_id: int,
    paper_id: int,
    db: Session = Depends(get_db)
):
    """从分类中移除论文"""
    db.execute(
        paper_categories.delete().where(
            paper_categories.c.category_id == category_id,
            paper_categories.c.paper_id == paper_id
        )
    )
    db.commit()
    
    return ApiResponse(
        code=200,
        message="论文已从分类中移除",
        data=None
    )


@router.get("/{category_id}/papers", response_model=ApiResponse)
async def get_papers_by_category(
    category_id: int,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    """获取分类下的所有论文"""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    
    # 查询论文
    query = db.query(Paper).join(paper_categories).filter(
        paper_categories.c.category_id == category_id
    )
    
    total = query.count()
    papers = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ApiResponse(
        code=200,
        message="获取分类论文成功",
        data={
            "category": {
                "id": category.id,
                "name": category.name,
                "icon": category.icon
            },
            "papers": [
                {
                    "id": p.id,
                    "title": p.title,
                    "year": p.year,
                    "venue": p.venue,
                    "ccf_rank": p.ccf_rank,
                    "core_rank": p.core_rank,
                    "citation_count": p.citation_count,
                    "authors": p.authors_list
                }
                for p in papers
            ],
            "total": total,
            "page": page,
            "page_size": page_size
        }
    )