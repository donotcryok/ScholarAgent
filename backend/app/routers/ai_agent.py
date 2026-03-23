"""
AI Agent API 路由 v6.0.0 - 流式响应、安全中断、事务回滚

核心特性：
1. ✅ 流式响应 (SSE) - 消灭"读条假死"，打字机体验
2. ✅ 安全中断 - 客户端断开立即停止，不写脏数据
3. ✅ 事务回滚 - 中断时执行 rollback，保证数据一致性
4. ✅ 无状态设计 - 所有状态通过参数传递

作者: Scholar Agent Team
版本: v6.0.0 (2026-03-23 架构重构)
"""
import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from loguru import logger

from app.database import get_db, SessionLocal
from app.schemas.schemas import ApiResponse
from app.models.models import Paper, ChatHistory
from app.services.llm_service import (
    llm_service,
    summarize_paper,
    summarize_paper_stream,
    chat_about_paper,
    chat_about_paper_stream,
    LLMServiceError,
    LLMKeyNotConfiguredError,
    LLMResponseParseError,
    LLMCancelledError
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


# ============== 辅助函数 ==============

def check_client_disconnected(request: Request) -> bool:
    """
    检查客户端是否已断开连接
    
    Returns:
        True 表示客户端已断开，应取消操作
    """
    return asyncio.current_task().cancelled() or request.scope.get("disconnected", False)


# ============== API 端点 ==============

@router.post("/summarize-paper/{paper_id}", response_model=ApiResponse)
async def summarize_paper_endpoint(
    paper_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    AI 智能总结论文（非流式版本，向后兼容）
    
    使用 GLM-5 大模型分析论文，生成：
    - 核心关键词
    - 一句话总结
    - 详细分析
    """
    logger.info(f"[AI路由] 收到论文总结请求: paper_id={paper_id}")
    
    # 查询论文
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        logger.error(f"[AI路由] 论文不存在: paper_id={paper_id}")
        raise HTTPException(status_code=404, detail=f"❌ 论文不存在 (ID: {paper_id})")
    
    logger.info(f"[AI路由] 找到论文: {paper.title[:50]}...")
    
    # 定义取消检测回调
    def check_cancelled():
        return check_client_disconnected(request)
    
    try:
        result = await summarize_paper(
            title=paper.title,
            venue=paper.venue,
            year=paper.year,
            abstract=paper.abstract,
            check_cancelled=check_cancelled
        )
    except LLMCancelledError:
        logger.warning(f"[AI路由] ⚠️ 客户端已断开，操作已取消: paper_id={paper_id}")
        raise HTTPException(status_code=499, detail="客户端已断开，操作已取消")
    except LLMKeyNotConfiguredError as e:
        raise HTTPException(status_code=500, detail=f"❌ {str(e)}")
    except LLMResponseParseError as e:
        raise HTTPException(status_code=500, detail="❌ AI 返回数据格式异常，请稍后重试")
    except LLMServiceError as e:
        raise HTTPException(status_code=500, detail=f"❌ {str(e)}")
    except Exception as e:
        logger.error(f"[AI路由] 未知错误: {e}")
        raise HTTPException(status_code=500, detail=f"❌ AI 服务异常: {str(e)}")
    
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


@router.get("/summarize-paper/{paper_id}/stream")
async def summarize_paper_stream_endpoint(
    paper_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    AI 智能总结论文（流式版本 SSE）
    
    🌊 实时输出分析结果，消灭"读条假死"
    """
    logger.info(f"[AI路由流式] 收到论文总结请求: paper_id={paper_id}")
    
    # 查询论文
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail=f"❌ 论文不存在 (ID: {paper_id})")
    
    logger.info(f"[AI路由流式] 找到论文: {paper.title[:50]}...")
    
    # 定义取消检测回调
    def check_cancelled():
        return check_client_disconnected(request)
    
    async def generate():
        """SSE 生成器"""
        try:
            async for chunk in summarize_paper_stream(
                title=paper.title,
                venue=paper.venue,
                year=paper.year,
                abstract=paper.abstract,
                check_cancelled=check_cancelled
            ):
                yield chunk
        except Exception as e:
            logger.error(f"[AI路由流式] 生成错误: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
        }
    )


@router.get("/status", response_model=ApiResponse)
async def get_ai_status():
    """获取 AI 服务状态"""
    is_configured = bool(llm_service.api_key)
    
    return ApiResponse(
        code=200,
        message="AI 服务状态",
        data={
            "configured": is_configured,
            "model": llm_service.model if is_configured else None,
            "message": "AI 服务已就绪" if is_configured else "请配置 GLM_API_KEY",
            "streaming_supported": True  # v6.0.0 新增
        }
    )


@router.post("/chat/{paper_id}", response_model=ApiResponse)
async def chat_with_paper_endpoint(
    paper_id: int,
    request: ChatRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """
    与 AI 进行论文相关的多轮对话（非流式版本，向后兼容）
    
    使用 GLM-5 大模型，支持：
    - 论文内容讨论
    - 技术概念解释
    - 研究建议
    """
    logger.info(f"[AI聊天] 收到对话请求: paper_id={paper_id}, message={request.message[:30]}...")
    
    # 查询论文
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail=f"❌ 论文不存在 (ID: {paper_id})")
    
    logger.info(f"[AI聊天] 找到论文: {paper.title[:50]}...")
    
    # 转换历史对话格式
    chat_history = []
    if request.history:
        for msg in request.history:
            chat_history.append({
                "role": msg.role,
                "content": msg.content
            })
    
    # 定义取消检测回调
    def check_cancelled():
        return check_client_disconnected(http_request)
    
    try:
        reply = await chat_about_paper(
            paper_title=paper.title,
            paper_venue=paper.venue,
            paper_year=paper.year,
            paper_abstract=paper.abstract,
            user_message=request.message,
            chat_history=chat_history,
            check_cancelled=check_cancelled
        )
    except LLMCancelledError:
        # 🛑 客户端断开，执行回滚
        logger.warning(f"[AI聊天] ⚠️ 客户端已断开，事务已回滚: paper_id={paper_id}")
        db.rollback()
        raise HTTPException(status_code=499, detail="客户端已断开，操作已取消")
    except LLMKeyNotConfiguredError as e:
        raise HTTPException(status_code=500, detail=f"❌ {str(e)}")
    except LLMServiceError as e:
        raise HTTPException(status_code=500, detail=f"❌ {str(e)}")
    except Exception as e:
        logger.error(f"[AI聊天] 未知错误: {e}")
        raise HTTPException(status_code=500, detail=f"❌ AI 服务异常: {str(e)}")
    
    # 保存对话历史到数据库
    try:
        user_msg = ChatHistory(
            paper_id=paper_id,
            role="user",
            content=request.message
        )
        db.add(user_msg)
        
        ai_msg = ChatHistory(
            paper_id=paper_id,
            role="assistant",
            content=reply
        )
        db.add(ai_msg)
        
        db.commit()
        logger.info(f"[AI聊天] 对话历史已保存")
    except Exception as e:
        logger.warning(f"[AI聊天] 保存对话历史失败: {e}")
        db.rollback()
    
    logger.info(f"[AI聊天] ✅ 对话完成: paper_id={paper_id}")
    
    return ApiResponse(
        code=200,
        message="对话成功",
        data={
            "paper_id": paper_id,
            "reply": reply
        }
    )


@router.get("/chat/{paper_id}/stream")
async def chat_with_paper_stream_endpoint(
    paper_id: int,
    message: str,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """
    与 AI 进行论文相关的多轮对话（流式版本 SSE）
    
    🌊 打字机体验，实时输出回复
    🛡️ 支持安全中断，断开时不写脏数据
    """
    logger.info(f"[AI聊天流式] 收到对话请求: paper_id={paper_id}, message={message[:30]}...")
    
    # 查询论文
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail=f"❌ 论文不存在 (ID: {paper_id})")
    
    logger.info(f"[AI聊天流式] 找到论文: {paper.title[:50]}...")
    
    # 获取历史对话
    history_records = db.query(ChatHistory).filter(
        ChatHistory.paper_id == paper_id
    ).order_by(ChatHistory.created_at.desc()).limit(10).all()
    
    chat_history = []
    for record in reversed(history_records):
        chat_history.append({
            "role": record.role,
            "content": record.content
        })
    
    # 定义取消检测回调
    def check_cancelled():
        return check_client_disconnected(http_request)
    
    # 用于保存完整回复
    full_reply = []
    cancelled = False
    
    async def generate():
        """SSE 生成器"""
        nonlocal cancelled, full_reply
        
        try:
            async for chunk in chat_about_paper_stream(
                paper_title=paper.title,
                paper_venue=paper.venue,
                paper_year=paper.year,
                paper_abstract=paper.abstract,
                user_message=message,
                chat_history=chat_history,
                check_cancelled=check_cancelled
            ):
                # 解析 chunk 获取内容
                if chunk.startswith("data: "):
                    data_str = chunk[6:].strip()
                    if data_str:
                        try:
                            data = json.loads(data_str)
                            if "content" in data:
                                full_reply.append(data["content"])
                            if data.get("cancelled"):
                                cancelled = True
                        except json.JSONDecodeError:
                            pass
                yield chunk
            
            # 流式完成后，保存到数据库
            if not cancelled and full_reply:
                save_chat_to_db(paper_id, message, "".join(full_reply))
                
        except Exception as e:
            logger.error(f"[AI聊天流式] 生成错误: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    def save_chat_to_db(paper_id: int, user_msg: str, ai_reply: str):
        """保存对话到数据库（独立事务）"""
        bg_db = SessionLocal()
        try:
            user_msg_record = ChatHistory(
                paper_id=paper_id,
                role="user",
                content=user_msg
            )
            bg_db.add(user_msg_record)
            
            ai_msg_record = ChatHistory(
                paper_id=paper_id,
                role="assistant",
                content=ai_reply
            )
            bg_db.add(ai_msg_record)
            
            bg_db.commit()
            logger.info(f"[AI聊天流式] ✅ 对话已保存: paper_id={paper_id}")
        except Exception as e:
            logger.error(f"[AI聊天流式] 保存失败: {e}")
            bg_db.rollback()
        finally:
            bg_db.close()
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/chat/{paper_id}/history", response_model=ApiResponse)
async def get_chat_history(
    paper_id: int,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取论文的对话历史"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    history = db.query(ChatHistory).filter(
        ChatHistory.paper_id == paper_id
    ).order_by(ChatHistory.created_at.desc()).limit(limit).all()
    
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
    """清空论文的对话历史"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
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