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
    获取学者列表 - V7.3 升级：动态关联 Authors 表统计论文数
    
    实体链接策略：
    - 通过 func.lower(name) 忽略大小写匹配 Author 表
    - 统计 paper_author_links 中关联的论文数量
    - 支持名字有微小差异的情况
    
    Args:
        page: 页码
        page_size: 每页数量
        search: 搜索关键词（姓名/机构）
        is_big_shot: 是否大佬筛选
        
    Returns:
        学者列表（含动态计算的 paper_count）
    """
    from sqlalchemy import func
    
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
    
    # ========== V7.3: 动态关联 Authors 表统计论文数 ==========
    scholars_data = []
    for s in scholars:
        # 通过忽略大小写的名字匹配，查找 Author 表中的作者
        author = db.query(Author).filter(
            func.lower(Author.name) == func.lower(s.name)
        ).first()
        
        # 计算论文数量
        paper_count = 0
        if author:
            # 统计该作者关联的论文数量
            paper_count = db.query(PaperAuthorLink).filter(
                PaperAuthorLink.author_id == author.id
            ).count()
        
        scholars_data.append({
            "id": s.id,
            "name": s.name,
            "institution": s.institution,
            "profile_url": s.profile_url,
            "research_interests": s.research_interests,
            "is_big_shot": s.is_big_shot,
            "honors": s.honors.split(",") if s.honors else [],
            "paper_count": paper_count,  # 动态计算的论文数
            "created_at": s.created_at.isoformat() if s.created_at else None
        })
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "scholars": scholars_data,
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


# ============== 学者洞察引擎（本地数据库模式） ==============

import logging
from sqlalchemy import func, desc, or_
from app.models.models import Paper, Author, PaperAuthorLink
from app.services.llm_service import LLMAgentService

logger = logging.getLogger(__name__)


@router.get("/insights", response_model=ApiResponse)
async def get_scholar_insights(
    name: str = Query(..., description="学者姓名"),
    db: Session = Depends(get_db)
):
    """
    学者 Agent 深度洞察引擎（本地数据库模式）
    
    数据来源：
    1. 从本地数据库查询该学者的所有论文
    2. 按引用数排序，取 top 5 代表作
    3. GLM-5 大模型分析研究方向、关键词、综合评价
    
    Args:
        name: 学者姓名
        
    Returns:
        {
            "papers": [5篇代表作简述],
            "research_fields": ["方向1", "方向2"],
            "keywords": ["词1", "词2"],
            "summary": "综合评价",
            "source": "local_db"
        }
    """
    logger.info(f"[ScholarInsights] 🔍 开始分析学者（本地模式）: {name}")
    
    try:
        # 步骤 A: 从本地数据库查询学者论文
        # 1. 先尝试精确匹配作者名
        author = db.query(Author).filter(Author.name == name).first()
        
        # 2. 如果精确匹配失败，尝试模糊匹配
        if not author:
            author = db.query(Author).filter(
                or_(
                    Author.name == name,
                    Author.name.ilike(f"%{name}%"),
                    Author.name.ilike(f"{name}%")
                )
            ).first()
        
        papers = []
        
        if author:
            logger.info(f"[ScholarInsights] 👤 找到作者记录: {author.name} (ID: {author.id})")
            
            # 查询该作者的所有论文，按引用数排序
            paper_links = db.query(PaperAuthorLink).filter(
                PaperAuthorLink.author_id == author.id
            ).join(Paper).order_by(desc(Paper.citation_count)).limit(10).all()
            
            for link in paper_links:
                paper = link.paper
                papers.append({
                    "title": paper.title,
                    "year": paper.year,
                    "citation_count": paper.citation_count or 0,
                    "venue": paper.venue,
                    "ccf_rank": paper.ccf_rank,
                    "abstract": paper.abstract[:300] if paper.abstract else None,
                    "doi": paper.doi,
                    "is_first_author": link.is_first_author,
                    "is_corresponding_author": link.is_corresponding_author
                })
        
        # 3. 如果作者表没找到，尝试从论文的 authors_list JSON 字段搜索
        if not papers:
            logger.info(f"[ScholarInsights] 📄 从论文作者列表搜索: {name}")
            
            # 使用 JSON 字段模糊匹配
            papers_from_json = db.query(Paper).filter(
                Paper.authors_list.ilike(f'%{name}%')
            ).order_by(desc(Paper.citation_count)).limit(10).all()
            
            for paper in papers_from_json:
                # 解析 authors_list 检查是否真的包含该作者
                import json
                try:
                    authors_list = json.loads(paper.authors_list) if paper.authors_list else []
                    author_names = [a.get("name", a) if isinstance(a, dict) else a for a in authors_list]
                    
                    # 检查是否有匹配的作者名
                    matched = any(name.lower() in an.lower() or an.lower() in name.lower()
                                  for an in author_names)
                    
                    if matched:
                        papers.append({
                            "title": paper.title,
                            "year": paper.year,
                            "citation_count": paper.citation_count or 0,
                            "venue": paper.venue,
                            "ccf_rank": paper.ccf_rank,
                            "abstract": paper.abstract[:300] if paper.abstract else None,
                            "doi": paper.doi,
                            "is_first_author": None,
                            "is_corresponding_author": None
                        })
                except (json.JSONDecodeError, TypeError):
                    pass
        
        if not papers:
            logger.warning(f"[ScholarInsights] ⚠️ 本地数据库未找到学者 '{name}' 的论文")
            return ApiResponse(
                code=200,
                message="本地数据库未找到该学者的论文数据",
                data={
                    "papers": [],
                    "research_fields": [],
                    "keywords": [],
                    "summary": f"本地数据库中未找到 '{name}' 的论文数据。请先通过论文录入功能添加该学者的论文，或检查姓名拼写是否正确。",
                    "source": "local_db",
                    "scholar_name": name,
                    "papers_count": 0
                }
            )
        
        logger.info(f"[ScholarInsights] 📚 找到 {len(papers)} 篇论文")
        
        # 步骤 B: 组装 prompt 发送给 GLM-5
        papers_info = []
        for i, paper in enumerate(papers[:5], 1):  # 只取 top 5
            ccf_info = f" [CCF-{paper.get('ccf_rank')}]" if paper.get('ccf_rank') else ""
            papers_info.append(f"""
{i}. 标题: {paper.get('title', '未知')}
   年份: {paper.get('year', '未知')}
   引用数: {paper.get('citation_count', 0)}
   发表场所: {paper.get('venue', '未知')}{ccf_info}
   摘要: {paper.get('abstract', '无摘要')[:200] if paper.get('abstract') else '无摘要'}...
""")
        
        prompt = f"""你是一位资深的学术研究分析师。请根据以下学者 {name} 在本地数据库中的代表作，分析其研究方向和学术影响力。

学者的代表作（按引用数排序）:
{''.join(papers_info)}

请以 JSON 格式返回分析结果，格式如下：
{{
    "papers": [
        {{"title": "论文标题", "brief": "一句话简述该论文的核心贡献"}}
    ],
    "research_fields": ["研究方向1", "研究方向2"],
    "keywords": ["关键词1", "关键词2", "关键词3"],
    "summary": "对该学者学术影响力的综合评价（100-200字）"
}}

注意：
1. papers 数组包含上述论文的简述
2. research_fields 提炼2-4个主要研究方向
3. keywords 提炼3-5个核心关键词
4. summary 给出专业、客观的综合评价

请只返回 JSON，不要有其他文字。"""

        # 步骤 C: 调用 GLM-5
        llm_service = LLMAgentService()
        try:
            import json
            import re
            
            response = await llm_service.client.chat.completions.create(
                model=llm_service.glm_model,
                messages=[
                    {"role": "system", "content": "你是一位专业的学术研究分析师，擅长分析学者的研究方向和学术影响力。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )
            
            content = response.choices[0].message.content
            logger.info(f"[ScholarInsights] 🤖 GLM-5 响应: {content[:200]}...")
            
            # 提取 JSON
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = {
                    "papers": [{"title": p.get("title", ""), "brief": "无法解析"} for p in papers[:5]],
                    "research_fields": [],
                    "keywords": [],
                    "summary": content
                }
                
        except Exception as e:
            logger.error(f"[ScholarInsights] ❌ GLM-5 调用失败: {e}")
            result = {
                "papers": [{"title": p.get("title", ""), "brief": "AI 分析暂不可用"} for p in papers[:5]],
                "research_fields": [],
                "keywords": [],
                "summary": f"基于 {len(papers)} 篇代表作的自动分析暂不可用，请稍后重试。"
            }
        
        logger.info(f"[ScholarInsights] ✅ 分析完成: {name}")
        
        return ApiResponse(
            code=200,
            message="success",
            data={
                "scholar_name": name,
                "papers_count": len(papers),
                "source": "local_db",
                **result
            }
        )
        
    except Exception as e:
        logger.error(f"[ScholarInsights] ❌ 分析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"学者洞察分析失败: {str(e)}"
        )