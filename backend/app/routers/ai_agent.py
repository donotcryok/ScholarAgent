"""
AI Agent API 路由
提供大模型智能分析功能

功能：
1. 论文智能总结 (AI Paper Summarizer)
2. 多轮对话 (AI Chat)
3. 完善的异常处理和错误透传

作者: Scholar Agent Team
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from loguru import logger

from app.database import get_db
from app.schemas.schemas import ApiResponse
from app.models.models import Paper, ChatHistory
from app.services.llm_service import (
    llm_service,
    LLMServiceError,
    LLMKeyNotConfiguredError,
    LLMResponseParseError
)


router = APIRouter(prefix="/ai", tags=["ai-agent"])


# ============== 请求/响应模型 ==============

class PaperSummaryResponse(BaseModel):
    """论文总结响应模型"""
    keywords: List[str]
    one_line_summary: str
    detailed_analysis: str


class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    history: Optional[List[ChatMessage]] = []


class ChatResponse(BaseModel):
    """聊天响应模型"""
    reply: str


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


@router.post("/chat/{paper_id}", response_model=ApiResponse)
async def chat_with_paper(
    paper_id: int,
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    与 AI 进行论文相关的多轮对话
    
    使用 GLM-5 大模型，支持：
    - 论文内容讨论
    - 技术概念解释
    - 研究建议
    
    特性：
    - 后台保活：即使客户端断开，AI 回复也会保存到数据库
    
    Args:
        paper_id: 论文 ID
        request: 聊天请求，包含用户消息和历史对话
        
    Returns:
        AI 的回复
        
    Raises:
        HTTPException 404: 论文不存在
        HTTPException 500: AI 服务错误
    """
    import asyncio
    from app.config import settings
    
    logger.info(f"[AI聊天] 收到对话请求: paper_id={paper_id}, message={request.message[:30]}...")
    
    # ========== 第一步：查询论文 ==========
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        logger.error(f"[AI聊天] 论文不存在: paper_id={paper_id}")
        raise HTTPException(
            status_code=404,
            detail=f"❌ 论文不存在 (ID: {paper_id})"
        )
    
    logger.info(f"[AI聊天] 找到论文: {paper.title[:50]}...")
    
    # ========== 第二步：转换历史对话格式 ==========
    chat_history = []
    if request.history:
        for msg in request.history:
            chat_history.append({
                "role": msg.role,
                "content": msg.content
            })
    
    # 保存必要数据用于后台任务
    user_message = request.message
    paper_title = paper.title
    paper_venue = paper.venue
    paper_year = paper.year
    paper_abstract = paper.abstract
    
    # ========== 第三步：定义后台保存任务 ==========
    async def save_chat_and_get_reply():
        """后台任务：调用 LLM 并保存对话历史（即使客户端断开也继续执行）"""
        from app.database import SessionLocal
        
        # 创建新的数据库会话（后台任务需要独立会话）
        bg_db = SessionLocal()
        
        try:
            # 调用 LLM 服务
            reply = await llm_service.chat_about_paper(
                paper_title=paper_title,
                paper_venue=paper_venue,
                paper_year=paper_year,
                paper_abstract=paper_abstract,
                user_message=user_message,
                chat_history=chat_history
            )
            
            # 保存用户消息
            user_msg = ChatHistory(
                paper_id=paper_id,
                role="user",
                content=user_message
            )
            bg_db.add(user_msg)
            
            # 保存 AI 回复
            ai_msg = ChatHistory(
                paper_id=paper_id,
                role="assistant",
                content=reply
            )
            bg_db.add(ai_msg)
            
            bg_db.commit()
            logger.info(f"[AI聊天] ✅ 后台保存完成: paper_id={paper_id}")
            
            return reply
            
        except Exception as e:
            logger.error(f"[AI聊天] 后台任务失败: {e}")
            bg_db.rollback()
            raise
        finally:
            bg_db.close()
    
    # ========== 第四步：调用 LLM 服务 ==========
    try:
        reply = await llm_service.chat_about_paper(
            paper_title=paper.title,
            paper_venue=paper.venue,
            paper_year=paper.year,
            paper_abstract=paper.abstract,
            user_message=request.message,
            chat_history=chat_history
        )
    except asyncio.CancelledError:
        # 客户端断开连接，但 AI 仍在后台继续工作
        logger.warning(f"[AI聊天] 客户端断开，启动后台保活任务: paper_id={paper_id}")
        background_tasks.add_task(save_chat_and_get_reply)
        raise HTTPException(
            status_code=499,  # Client Closed Request
            detail="客户端已断开，AI 正在后台继续处理，请稍后查看对话历史"
        )
    except LLMKeyNotConfiguredError as e:
        logger.error(f"[AI聊天] API Key 未配置: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ {str(e)}"
        )
    except LLMServiceError as e:
        logger.error(f"[AI聊天] LLM 服务错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ {str(e)}"
        )
    except Exception as e:
        logger.error(f"[AI聊天] 未知错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"❌ AI 服务异常: {str(e)}"
        )
    
    # ========== 第五步：保存对话历史到数据库 ==========
    try:
        # 保存用户消息
        user_msg = ChatHistory(
            paper_id=paper_id,
            role="user",
            content=request.message
        )
        db.add(user_msg)
        
        # 保存 AI 回复
        ai_msg = ChatHistory(
            paper_id=paper_id,
            role="assistant",
            content=reply
        )
        db.add(ai_msg)
        
        db.commit()
        logger.info(f"[AI聊天] 对话历史已保存")
    except Exception as e:
        logger.warning(f"[AI聊天] 保存对话历史失败（不影响回复）: {e}")
        db.rollback()
    
    # ========== 第六步：返回结果 ==========
    logger.info(f"[AI聊天] ✅ 对话完成: paper_id={paper_id}")
    
    return ApiResponse(
        code=200,
        message="对话成功",
        data={
            "paper_id": paper_id,
            "reply": reply
        }
    )


@router.get("/chat/{paper_id}/history", response_model=ApiResponse)
async def get_chat_history(
    paper_id: int,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    获取论文的对话历史
    
    Args:
        paper_id: 论文 ID
        limit: 返回的消息数量限制
        
    Returns:
        对话历史列表
    """
    # 检查论文是否存在
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 获取对话历史
    history = db.query(ChatHistory).filter(
        ChatHistory.paper_id == paper_id
    ).order_by(ChatHistory.created_at.desc()).limit(limit).all()
    
    # 反转顺序，使最早的在前面
    history.reverse()
    
    return ApiResponse(
        code=200,
        message="success",
        data={
            "paper_id": paper_id,
            "history": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat() if msg.created_at else None
                }
                for msg in history
            ]
        }
    )


@router.delete("/chat/{paper_id}/history", response_model=ApiResponse)
async def clear_chat_history(
    paper_id: int,
    db: Session = Depends(get_db)
):
    """
    清空论文的对话历史
    
    Args:
        paper_id: 论文 ID
        
    Returns:
        操作结果
    """
    # 检查论文是否存在
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 删除对话历史
    deleted_count = db.query(ChatHistory).filter(
        ChatHistory.paper_id == paper_id
    ).delete()
    
    db.commit()
    
    logger.info(f"[AI聊天] 清空对话历史: paper_id={paper_id}, 删除 {deleted_count} 条")
    
    return ApiResponse(
        code=200,
        message=f"已清空 {deleted_count} 条对话记录",
        data={"deleted_count": deleted_count}
    )