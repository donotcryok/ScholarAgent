"""
LLM Agent 服务模块 v6.0.0 - 流式引擎、无状态设计

使用 OpenAI SDK 兼容的 GLM-5 大模型

核心特性：
1. ✅ 无状态设计 - 所有状态通过参数传递，杜绝并发记忆串扰
2. ✅ 流式响应 - 支持 SSE 实时输出，消灭"读条假死"
3. ✅ 取消检测 - 支持 check_cancelled 回调，响应客户端断开
4. ✅ JSON 容错提取 - 多格式兼容解析

作者: Scholar Agent Team
版本: v6.0.0 (2026-03-23 架构重构)
"""
import json
import re
import asyncio
from typing import Dict, Any, Optional, List, Callable, AsyncGenerator
from loguru import logger
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError

from app.config import settings


# ============================================================
# 自定义异常类
# ============================================================

class LLMServiceError(Exception):
    """LLM 服务错误基类"""
    pass


class LLMKeyNotConfiguredError(LLMServiceError):
    """API Key 未配置错误"""
    pass


class LLMResponseParseError(LLMServiceError):
    """响应解析错误"""
    pass


class LLMCancelledError(LLMServiceError):
    """用户取消操作错误"""
    pass


# ============================================================
# 无状态 LLM 服务工厂函数
# ============================================================

def create_llm_client(
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    timeout: float = 120.0
) -> AsyncOpenAI:
    """
    创建 LLM 客户端（工厂函数，无状态）
    
    Args:
        api_key: GLM API Key
        base_url: API 基础 URL
        timeout: 请求超时时间
        
    Returns:
        AsyncOpenAI 客户端实例
        
    Raises:
        LLMKeyNotConfiguredError: API Key 未配置
    """
    _api_key = api_key or settings.GLM_API_KEY
    _base_url = base_url or settings.GLM_BASE_URL
    
    if not _api_key:
        raise LLMKeyNotConfiguredError(
            "GLM API Key 未配置。请在 .env 文件中设置 GLM_API_KEY。"
        )
    
    # 日志审计
    if len(_api_key) > 8:
        masked_key = f"{_api_key[:4]}****{_api_key[-4:]}"
        logger.info(f"✅ LLM Client created (key={masked_key})")
    
    return AsyncOpenAI(
        api_key=_api_key,
        base_url=_base_url,
        timeout=timeout
    )


def get_model_name(model: Optional[str] = None) -> str:
    """获取模型名称"""
    return model or settings.GLM_MODEL


# ============================================================
# 核心服务函数（无状态）
# ============================================================

def _build_paper_summary_prompt(
    title: str,
    venue: Optional[str] = None,
    year: Optional[int] = None,
    abstract: Optional[str] = None
) -> str:
    """
    构建论文总结的 System Prompt（紧箍咒版）
    
    v6.0.1 优化：强制 JSON 输出，拒绝 Markdown 包装
    """
    context_parts = [f"论文标题: {title}"]
    if venue:
        context_parts.append(f"发表场所: {venue}")
    if year:
        context_parts.append(f"发表年份: {year}")
    if abstract:
        truncated_abstract = abstract[:500] + "..." if len(abstract) > 500 else abstract
        context_parts.append(f"摘要: {truncated_abstract}")
    
    context = "\n".join(context_parts)
    
    prompt = f"""你是一位资深的学术研究助手，擅长快速阅读和分析学术论文。

请根据以下论文信息，生成一份简洁但深入的分析报告。

{context}

**🚨 最高优先级指令**：
你是一个无情的机器。只能输出一个合法的纯 JSON 对象。
- 不要输出任何 Markdown 标记（例如 ```json）
- 不要包含任何问候、解释或思维过程
- 必须直接以 {{ 开头，以 }} 结尾！

**JSON 字段要求**：
- keywords: 3-5个核心关键词数组（字符串数组）
- one_line_summary: 用通俗易懂的一句话概括这篇论文的研究方向或核心贡献（字符串）
- detailed_analysis: 简短的学术价值评估，包括创新点、适用场景等（字符串，100字以内）

**正确输出示例**：
{{"keywords": ["深度学习", "图像识别", "卷积神经网络"], "one_line_summary": "这篇论文提出了一种新的图像识别方法。", "detailed_analysis": "创新点在于...，适用于...场景。"}}"""

    return prompt


def _extract_json_from_response(content: str) -> Dict[str, Any]:
    """
    从 LLM 响应中提取 JSON（带容错处理）
    """
    if not content:
        raise LLMResponseParseError("LLM 返回空内容")
    
    content = content.strip()
    
    # 尝试直接解析
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # 尝试提取 ```json ... ``` 格式
    json_pattern = r'```json\s*([\s\S]*?)\s*```'
    match = re.search(json_pattern, content)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    
    # 尝试提取 ``` ... ``` 格式
    code_pattern = r'```\s*([\s\S]*?)\s*```'
    match = re.search(code_pattern, content)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    
    # 尝试提取 { ... } 格式
    brace_pattern = r'\{[\s\S]*\}'
    match = re.search(brace_pattern, content)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    
    logger.error(f"JSON 解析失败，原始内容: {content[:200]}...")
    raise LLMResponseParseError(
        f"无法从 LLM 响应中解析 JSON。原始内容: {content[:100]}..."
    )


async def summarize_paper(
    title: str,
    venue: Optional[str] = None,
    year: Optional[int] = None,
    abstract: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    check_cancelled: Optional[Callable[[], bool]] = None
) -> Dict[str, Any]:
    """
    智能总结论文（无状态版本）
    
    Args:
        title: 论文标题
        venue: 发表场所
        year: 发表年份
        abstract: 摘要
        api_key: GLM API Key（可选）
        base_url: API 基础 URL（可选）
        model: 模型名称（可选）
        check_cancelled: 取消检测回调函数，返回 True 表示应取消操作
        
    Returns:
        包含 keywords, one_line_summary, detailed_analysis 的字典
        
    Raises:
        LLMCancelledError: 用户取消操作
        LLMKeyNotConfiguredError: API Key 未配置
        LLMServiceError: API 调用失败
    """
    logger.info(f"[AI总结] 开始分析论文: {title[:50]}...")
    
    # 检查取消
    if check_cancelled and check_cancelled():
        raise LLMCancelledError("用户取消了操作")
    
    prompt = _build_paper_summary_prompt(title, venue, year, abstract)
    client = create_llm_client(api_key, base_url)
    _model = get_model_name(model)
    
    try:
        logger.debug(f"[AI总结] 调用 GLM-5 API, model={_model}")
        
        # 再次检查取消
        if check_cancelled and check_cancelled():
            raise LLMCancelledError("用户取消了操作")
        
        response = await client.chat.completions.create(
            model=_model,
            messages=[
                {"role": "system", "content": "你是一位专业的学术研究助手，擅长分析学术论文。你必须只输出 JSON，不要任何其他内容。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,  # v6.0.1: 降低温度，提高确定性
            max_tokens=800    # v6.0.1: 压减 token 数，加速响应
        )
        
        content = response.choices[0].message.content
        logger.debug(f"[AI总结] LLM 原始响应: {content[:100]}...")
        
        result = _extract_json_from_response(content)
        
        # 验证必要字段
        required_fields = ["keywords", "one_line_summary", "detailed_analysis"]
        for field in required_fields:
            if field not in result:
                logger.warning(f"[AI总结] 缺少字段 {field}，使用默认值")
                if field == "keywords":
                    result[field] = []
                else:
                    result[field] = "无法生成分析"
        
        logger.info(f"[AI总结] ✅ 分析完成: keywords={result.get('keywords', [])}")
        return result
        
    except LLMCancelledError:
        raise
    except AuthenticationError as e:
        logger.error(f"[AI总结] ❌ API Key 认证失败: {e}")
        raise LLMServiceError(f"GLM API Key 认证失败，请检查 Key 是否正确: {str(e)}")
    except RateLimitError as e:
        logger.error(f"[AI总结] ❌ API 限流: {e}")
        raise LLMServiceError(f"GLM API 请求过于频繁或额度不足: {str(e)}")
    except APIConnectionError as e:
        logger.error(f"[AI总结] ❌ API 连接失败: {e}")
        raise LLMServiceError(f"无法连接到 GLM API 服务器: {str(e)}")
    except APIError as e:
        logger.error(f"[AI总结] ❌ API 错误: {e}")
        raise LLMServiceError(f"GLM API 调用失败: {str(e)}")
    except LLMResponseParseError:
        raise
    except Exception as e:
        logger.error(f"[AI总结] ❌ 未知错误: {e}")
        raise LLMServiceError(f"AI 分析过程中发生未知错误: {str(e)}")


async def summarize_paper_stream(
    title: str,
    venue: Optional[str] = None,
    year: Optional[int] = None,
    abstract: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    check_cancelled: Optional[Callable[[], bool]] = None
) -> AsyncGenerator[str, None]:
    """
    流式总结论文（SSE 版本）
    
    Yields:
        JSON 字符串片段，最终可拼接成完整 JSON
    """
    logger.info(f"[AI总结流式] 开始分析论文: {title[:50]}...")
    
    if check_cancelled and check_cancelled():
        yield json.dumps({"error": "用户取消了操作", "cancelled": True})
        return
    
    prompt = _build_paper_summary_prompt(title, venue, year, abstract)
    client = create_llm_client(api_key, base_url)
    _model = get_model_name(model)
    
    try:
        logger.debug(f"[AI总结流式] 调用 GLM-5 API (stream=True), model={_model}")
        
        if check_cancelled and check_cancelled():
            yield json.dumps({"error": "用户取消了操作", "cancelled": True})
            return
        
        # 流式调用
        stream = await client.chat.completions.create(
            model=_model,
            messages=[
                {"role": "system", "content": "你是一位专业的学术研究助手，擅长分析学术论文。你必须只输出 JSON，不要任何其他内容。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=800,
            stream=True  # 🌊 开启流式
        )
        
        full_content = ""
        async for chunk in stream:
            # 检查取消
            if check_cancelled and check_cancelled():
                yield json.dumps({"error": "用户取消了操作", "cancelled": True})
                return
            
            if chunk.choices and chunk.choices[0].delta.content:
                content_piece = chunk.choices[0].delta.content
                full_content += content_piece
                # 发送 SSE 格式数据
                yield f"data: {json.dumps({'content': content_piece})}\n\n"
        
        # 发送完成信号
        yield f"data: {json.dumps({'done': True, 'full_content': full_content})}\n\n"
        
    except Exception as e:
        logger.error(f"[AI总结流式] ❌ 错误: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


async def chat_about_paper(
    paper_title: str,
    paper_venue: Optional[str] = None,
    paper_year: Optional[int] = None,
    paper_abstract: Optional[str] = None,
    user_message: str = "",
    chat_history: Optional[List[Dict[str, str]]] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    check_cancelled: Optional[Callable[[], bool]] = None
) -> str:
    """
    与 AI 进行论文相关的多轮对话（无状态版本）
    
    Args:
        paper_title: 论文标题
        paper_venue: 发表场所
        paper_year: 发表年份
        paper_abstract: 摘要
        user_message: 用户当前消息
        chat_history: 历史对话记录 [{"role": "user/assistant", "content": "..."}]
        api_key: GLM API Key（可选）
        base_url: API 基础 URL（可选）
        model: 模型名称（可选）
        check_cancelled: 取消检测回调函数
        
    Returns:
        AI 的回复文本
    """
    logger.info(f"[AI对话] 开始对话: 论文={paper_title[:30]}..., 消息={user_message[:30]}...")
    
    if check_cancelled and check_cancelled():
        raise LLMCancelledError("用户取消了操作")
    
    # 构建系统提示词
    system_prompt = f"""你是一位资深的学术研究助手，正在与用户讨论一篇学术论文。

论文信息：
- 标题: {paper_title}
{f"- 发表场所: {paper_venue}" if paper_venue else ""}
{f"- 发表年份: {paper_year}" if paper_year else ""}
{f"- 摘要: {paper_abstract[:800]}..." if paper_abstract else ""}

你的职责：
1. 回答用户关于这篇论文的任何问题
2. 解释论文中的技术概念和方法
3. 分析论文的创新点和局限性
4. 提供相关的研究建议
5. 用通俗易懂的语言解释复杂概念

回答要求：
- 回答要准确、专业，但也要通俗易懂
- 如果问题超出论文范围，可以适当扩展相关知识
- 如果不确定，请诚实说明
- 回答使用中文，格式清晰"""

    # 构建消息列表
    messages = [{"role": "system", "content": system_prompt}]
    
    # 添加历史对话
    if chat_history:
        for msg in chat_history[-10:]:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
    
    # 添加当前用户消息
    messages.append({"role": "user", "content": user_message})
    
    client = create_llm_client(api_key, base_url)
    _model = get_model_name(model)
    
    try:
        logger.debug(f"[AI对话] 调用 GLM-5 API, 消息数={len(messages)}")
        
        if check_cancelled and check_cancelled():
            raise LLMCancelledError("用户取消了操作")
        
        response = await client.chat.completions.create(
            model=_model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        content = response.choices[0].message.content
        logger.info(f"[AI对话] ✅ 回复完成, 长度={len(content)}")
        
        return content
        
    except LLMCancelledError:
        raise
    except AuthenticationError as e:
        logger.error(f"[AI对话] ❌ API Key 认证失败: {e}")
        raise LLMServiceError(f"GLM API Key 认证失败: {str(e)}")
    except RateLimitError as e:
        logger.error(f"[AI对话] ❌ API 限流: {e}")
        raise LLMServiceError(f"GLM API 请求过于频繁或额度不足: {str(e)}")
    except APIConnectionError as e:
        logger.error(f"[AI对话] ❌ API 连接失败: {e}")
        raise LLMServiceError(f"无法连接到 GLM API 服务器: {str(e)}")
    except APIError as e:
        logger.error(f"[AI对话] ❌ API 错误: {e}")
        raise LLMServiceError(f"GLM API 调用失败: {str(e)}")
    except Exception as e:
        logger.error(f"[AI对话] ❌ 未知错误: {e}")
        raise LLMServiceError(f"AI 对话过程中发生未知错误: {str(e)}")


async def chat_about_paper_stream(
    paper_title: str,
    paper_venue: Optional[str] = None,
    paper_year: Optional[int] = None,
    paper_abstract: Optional[str] = None,
    user_message: str = "",
    chat_history: Optional[List[Dict[str, str]]] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    check_cancelled: Optional[Callable[[], bool]] = None
) -> AsyncGenerator[str, None]:
    """
    流式对话（SSE 版本）- 打字机体验
    
    Yields:
        文本片段，实时追加到界面
    """
    logger.info(f"[AI对话流式] 开始对话: 论文={paper_title[:30]}...")
    
    if check_cancelled and check_cancelled():
        yield f"data: {json.dumps({'error': '用户取消了操作', 'cancelled': True})}\n\n"
        return
    
    # 构建系统提示词
    system_prompt = f"""你是一位资深的学术研究助手，正在与用户讨论一篇学术论文。

论文信息：
- 标题: {paper_title}
{f"- 发表场所: {paper_venue}" if paper_venue else ""}
{f"- 发表年份: {paper_year}" if paper_year else ""}
{f"- 摘要: {paper_abstract[:800]}..." if paper_abstract else ""}

你的职责：
1. 回答用户关于这篇论文的任何问题
2. 解释论文中的技术概念和方法
3. 分析论文的创新点和局限性
4. 提供相关的研究建议
5. 用通俗易懂的语言解释复杂概念

回答要求：
- 回答要准确、专业，但也要通俗易懂
- 如果问题超出论文范围，可以适当扩展相关知识
- 如果不确定，请诚实说明
- 回答使用中文，格式清晰"""

    # 构建消息列表
    messages = [{"role": "system", "content": system_prompt}]
    
    if chat_history:
        for msg in chat_history[-10:]:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")
            })
    
    messages.append({"role": "user", "content": user_message})
    
    client = create_llm_client(api_key, base_url)
    _model = get_model_name(model)
    
    try:
        logger.debug(f"[AI对话流式] 调用 GLM-5 API (stream=True), 消息数={len(messages)}")
        
        if check_cancelled and check_cancelled():
            yield f"data: {json.dumps({'error': '用户取消了操作', 'cancelled': True})}\n\n"
            return
        
        # 🌊 流式调用
        stream = await client.chat.completions.create(
            model=_model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000,
            stream=True  # 开启流式
        )
        
        full_content = ""
        async for chunk in stream:
            # 检查取消
            if check_cancelled and check_cancelled():
                yield f"data: {json.dumps({'error': '用户取消了操作', 'cancelled': True})}\n\n"
                return
            
            if chunk.choices and chunk.choices[0].delta.content:
                content_piece = chunk.choices[0].delta.content
                full_content += content_piece
                # 发送 SSE 格式数据
                yield f"data: {json.dumps({'content': content_piece})}\n\n"
        
        # 发送完成信号
        yield f"data: {json.dumps({'done': True, 'full_content': full_content})}\n\n"
        logger.info(f"[AI对话流式] ✅ 回复完成, 长度={len(full_content)}")
        
    except Exception as e:
        logger.error(f"[AI对话流式] ❌ 错误: {e}")
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


# ============================================================
# 向后兼容：保留类封装（但内部无状态）
# ============================================================

class LLMAgentService:
    """
    LLM Agent 服务类（向后兼容封装）
    
    ⚠️ 注意：此类仅作为向后兼容的封装层，内部不存储任何状态！
    所有状态通过参数传递，确保并发安全。
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 120.0
    ):
        """初始化（存储配置 + 初始化连接池客户端）"""
        self.api_key = api_key or settings.GLM_API_KEY
        self.base_url = base_url or settings.GLM_BASE_URL
        self.model = model or settings.GLM_MODEL
        self.timeout = timeout
        
        # 🚨 修复：初始化 AsyncOpenAI 客户端（连接池对象，不属于业务状态）
        # client 是基础连接池，保留它不违反 Stateless 原则
        if self.api_key:
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                timeout=self.timeout
            )
        else:
            self.client = None
            logger.warning("⚠️ LLMAgentService initialized WITHOUT valid API Key - client is None")
        
        # 日志审计
        if self.api_key and len(self.api_key) > 8:
            masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            logger.info(f"✅ LLMAgentService initialized (model={self.model}, key={masked_key})")
        else:
            logger.warning("⚠️ LLMAgentService initialized WITHOUT valid API Key")
    
    async def summarize_paper(
        self,
        title: str,
        venue: Optional[str] = None,
        year: Optional[int] = None,
        abstract: Optional[str] = None
    ) -> Dict[str, Any]:
        """智能总结论文（向后兼容封装）"""
        return await summarize_paper(
            title=title,
            venue=venue,
            year=year,
            abstract=abstract,
            api_key=self.api_key,
            base_url=self.base_url,
            model=self.model
        )
    
    async def chat_about_paper(
        self,
        paper_title: str,
        paper_venue: Optional[str] = None,
        paper_year: Optional[int] = None,
        paper_abstract: Optional[str] = None,
        user_message: str = "",
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """多轮对话（向后兼容封装）"""
        return await chat_about_paper(
            paper_title=paper_title,
            paper_venue=paper_venue,
            paper_year=paper_year,
            paper_abstract=paper_abstract,
            user_message=user_message,
            chat_history=chat_history,
            api_key=self.api_key,
            base_url=self.base_url,
            model=self.model
        )


# 全局服务实例（向后兼容）
llm_service = LLMAgentService()