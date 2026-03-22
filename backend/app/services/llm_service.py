"""
LLM Agent 服务模块
使用 OpenAI SDK 兼容的 GLM-5 大模型

功能：
1. 论文智能总结 (AI Paper Summarizer)
2. JSON 格式容错提取
3. 完善的异常处理

作者: Scholar Agent Team
"""
import json
import re
from typing import Dict, Any, Optional, List
from loguru import logger
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError

from app.config import settings


class LLMServiceError(Exception):
    """LLM 服务错误基类"""
    pass


class LLMKeyNotConfiguredError(LLMServiceError):
    """API Key 未配置错误"""
    pass


class LLMResponseParseError(LLMServiceError):
    """响应解析错误"""
    pass


class LLMAgentService:
    """
    LLM Agent 服务类
    
    使用 OpenAI SDK 调用 GLM-5 大模型，提供论文智能分析功能
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 60.0
    ):
        """
        初始化 LLM Agent 服务
        
        Args:
            api_key: GLM API Key，不传则使用环境变量
            base_url: API 基础 URL，不传则使用环境变量
            model: 模型名称，不传则使用环境变量
            timeout: 请求超时时间（秒），默认 60 秒
        """
        self.api_key = api_key or settings.GLM_API_KEY
        self.base_url = base_url or settings.GLM_BASE_URL
        self.model = model or settings.GLM_MODEL
        self.timeout = timeout
        
        # 日志审计：显示 API Key 状态
        if self.api_key and len(self.api_key) > 8:
            masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            logger.info(f"✅ LLMAgentService initialized (model={self.model}, key={masked_key})")
        else:
            logger.warning("⚠️ LLMAgentService initialized WITHOUT valid API Key")
        
        # 初始化 OpenAI 客户端（延迟初始化）
        self._client: Optional[AsyncOpenAI] = None
    
    @property
    def client(self) -> AsyncOpenAI:
        """
        获取 OpenAI 异步客户端（延迟初始化）
        
        Returns:
            AsyncOpenAI 客户端实例
            
        Raises:
            LLMKeyNotConfiguredError: API Key 未配置
        """
        if self._client is None:
            if not self.api_key:
                raise LLMKeyNotConfiguredError(
                    "GLM API Key 未配置。请在 .env 文件中设置 GLM_API_KEY。"
                )
            
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                timeout=self.timeout
            )
            logger.debug(f"OpenAI client initialized with base_url={self.base_url}")
        
        return self._client
    
    def _build_paper_summary_prompt(
        self,
        title: str,
        venue: Optional[str] = None,
        year: Optional[int] = None,
        abstract: Optional[str] = None
    ) -> str:
        """
        构建论文总结的 System Prompt
        
        Args:
            title: 论文标题
            venue: 发表场所
            year: 发表年份
            abstract: 摘要
            
        Returns:
            构建好的 prompt
        """
        # 构建上下文信息
        context_parts = [f"论文标题: {title}"]
        if venue:
            context_parts.append(f"发表场所: {venue}")
        if year:
            context_parts.append(f"发表年份: {year}")
        if abstract:
            # 限制摘要长度，避免 token 过多
            truncated_abstract = abstract[:500] + "..." if len(abstract) > 500 else abstract
            context_parts.append(f"摘要: {truncated_abstract}")
        
        context = "\n".join(context_parts)
        
        # 构建完整的 System Prompt
        prompt = f"""你是一位资深的学术研究助手，擅长快速阅读和分析学术论文。

请根据以下论文信息，生成一份简洁但深入的分析报告。

{context}

**重要要求**：
1. 你必须以严格的 JSON 格式返回结果，不要包含任何其他文字
2. JSON 必须包含以下字段：
   - keywords: 3-5个核心关键词数组（字符串数组）
   - one_line_summary: 用通俗易懂的一句话概括这篇论文的研究方向或核心贡献（字符串）
   - detailed_analysis: 简短的学术价值评估，包括创新点、适用场景等（字符串，100字以内）

**返回格式示例**：
```json
{{
    "keywords": ["深度学习", "图像识别", "卷积神经网络"],
    "one_line_summary": "这篇论文提出了一种新的图像识别方法。",
    "detailed_analysis": "创新点在于...，适用于...场景。"
}}
```

请直接返回 JSON，不要包含 ```json 标记或其他说明文字。"""
        
        return prompt
    
    def _extract_json_from_response(self, content: str) -> Dict[str, Any]:
        """
        从 LLM 响应中提取 JSON（带容错处理）
        
        支持以下格式：
        1. 纯 JSON 字符串
        2. 包含 ```json ... ``` 的 Markdown 格式
        3. 包含 ``` ... ``` 的代码块格式
        
        Args:
            content: LLM 返回的原始内容
            
        Returns:
            解析后的字典
            
        Raises:
            LLMResponseParseError: 解析失败
        """
        if not content:
            raise LLMResponseParseError("LLM 返回空内容")
        
        # 清理内容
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
        
        # 所有尝试都失败
        logger.error(f"JSON 解析失败，原始内容: {content[:200]}...")
        raise LLMResponseParseError(
            f"无法从 LLM 响应中解析 JSON。原始内容: {content[:100]}..."
        )
    
    async def summarize_paper(
        self,
        title: str,
        venue: Optional[str] = None,
        year: Optional[int] = None,
        abstract: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        智能总结论文
        
        Args:
            title: 论文标题
            venue: 发表场所
            year: 发表年份
            abstract: 摘要
            
        Returns:
            包含 keywords, one_line_summary, detailed_analysis 的字典
            
        Raises:
            LLMKeyNotConfiguredError: API Key 未配置
            LLMServiceError: API 调用失败
            LLMResponseParseError: 响应解析失败
        """
        logger.info(f"[AI总结] 开始分析论文: {title[:50]}...")
        
        # 构建提示词
        prompt = self._build_paper_summary_prompt(title, venue, year, abstract)
        
        try:
            # 调用 LLM API
            logger.debug(f"[AI总结] 调用 GLM-5 API, model={self.model}")
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一位专业的学术研究助手，擅长分析学术论文。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            # 提取响应内容
            content = response.choices[0].message.content
            logger.debug(f"[AI总结] LLM 原始响应: {content[:100]}...")
            
            # 解析 JSON
            result = self._extract_json_from_response(content)
            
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
            raise  # 直接透传
        
        except Exception as e:
            logger.error(f"[AI总结] ❌ 未知错误: {e}")
            raise LLMServiceError(f"AI 分析过程中发生未知错误: {str(e)}")


# 创建全局服务实例
llm_service = LLMAgentService()