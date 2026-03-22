"""
AI Agent API 路由
提供大模型智能分析功能

功能：
1. 论文智能总结 (AI Paper Summarizer)
2. 完善的异常处理和错误透传

作者: Scholar Agent Team
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from loguru import logger

from app.database import get_db
from app.schemas.schemas import ApiResponse
from app.models.models import Paper
from app.services.llm_service import (
    llm_service,
    LLMServiceError,
    LLMKeyNotConfiguredError,
    LLMResponseParseError
)


router = APIRouter(prefix="/ai", tags=["ai-agent"])


# ============== 响应模型 ==============

class PaperSummaryResponse(BaseModel):
    """论文总结响应模型"""
    keywords: List[str]
    one_line_summary: str
    detailed_analysis: str


# ============== API 端点 ==============

@router.post("/summarize-paper/{paper_id}", response_model=ApiResponse)
async def summarize_paper(
    paper_id: int,
    db: Session = Depends(get_db)
):
    """
    AI 智能总结论文
    
    使用 GLM-5 大模型分析论文，生成：
    - 核心关键词
    - 一句话总结
    - 详细分析
    
    Args:
        paper_id: 论文 ID
        
    Returns:
        包含 AI 分析结果的响应
        
    Raises:
        HTTPException 404: 论文不存在
        HTTPException 500: AI 服务错误
    """
    logger.info(f"[AI路由] 收到论文总结请求: paper_id={paper_id}")
    
    # ========== 第一步：查询论文 ==========
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        logger.error(f"[AI路由] 论文不存在: paper_id={paper_id}")
        raise HTTPException(
            status_code=404,
            detail=f"❌ 论文不存在 (ID: {paper_id})"
        )
    
    logger.info(f"[AI路由] 找到论文: {paper.title[:50]}...")
    
    # ========== 第二步：调用 LLM 服务 ==========
    try:
        result = await llm_service.summarize_paper(
            title=paper.title,
            venue=paper.venue,
            year=paper.year,
            abstract=paper.abstract
        )
    except LLMKeyNotConfiguredError as e:
        logger.error(f"[AI路由] API Key 未配置: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ {str(e)}"
        )
    
    except LLMResponseParseError as e:
        logger.error(f"[AI路由] 响应解析失败: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ AI 返回数据格式异常，请稍后重试"
        )
    
    except LLMServiceError as e:
        logger.error(f"[AI路由] LLM 服务错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ {str(e)}"
        )
    
    except Exception as e:
        logger.error(f"[AI路由] 未知错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ AI 服务异常: {str(e)}"
        )
    
    # ========== 第三步：返回结果 ==========
    logger.info(f"[AI路由] ✅ 论文总结成功: paper_id={paper_id}")
    
    return ApiResponse(
        code=200,
        message="AI 分析完成",
        data={
            "paper_id": paper_id,
            "paper_title": paper.title,
            "keywords": result.get("keywords", []),
            "one_line_summary": result.get("one_line_summary", ""),
            "detailed_analysis": result.get("detailed_analysis", "")
        }
    )


@router.get("/status", response_model=ApiResponse)
async def get_ai_status():
    """
    获取 AI 服务状态
    
    Returns:
        AI 服务配置状态
    """
    is_configured = bool(llm_service.api_key)
    
    return ApiResponse(
        code=200,
        message="AI 服务状态",
        data={
            "configured": is_configured,
            "model": llm_service.model if is_configured else None,
            "message": "AI 服务已就绪" if is_configured else "请配置 GLM_API_KEY"
        }
    )