"""
个人主页爬虫模块
结合 GLM-5 大模型实现智能荣誉识别

API 配置:
- Base URL: https://aihub.arcsysu.cn/v1/
- Model: glm-5
- 兼容 OpenAI SDK
"""
import os
import re
import json
from typing import List, Dict, Any, Optional
from loguru import logger
import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.scraper.base import BaseScraper


# ============== 配置 ==============

# GLM-5 API 配置 - 优先从环境变量读取
GLM_API_KEY = os.getenv("GLM_API_KEY", "")
GLM_BASE_URL = os.getenv("GLM_BASE_URL", "https://aihub.arcsysu.cn/v1/")
GLM_MODEL = os.getenv("GLM_MODEL", "glm-5")

# 请求超时配置
CONNECT_TIMEOUT = 10.0
READ_TIMEOUT = 60.0  # LLM 响应可能较慢

# 常见荣誉关键词列表（用于关键词匹配兜底）
HONOR_KEYWORDS = [
    "IEEE Fellow",
    "AAAI Fellow",
    "ACM Fellow",
    "IAPR Fellow",
    "ACL Fellow",
    "CVPR Fellow",
    "SIAM Fellow",
    "APS Fellow",
    "Distinguished Member",
    "Distinguished Scientist",
    "Distinguished Engineer",
    "Senior Member",
    "Life Fellow",
    "Fellow of the Royal Society",
    "EURASIP Fellow",
    "ISCA Fellow",
    "Optica Fellow",
    "SPIE Fellow",
]


# ============== GLM-5 Prompt ==============

SYSTEM_PROMPT = """你是一位资深的学术荣誉识别专家。你的任务是从学者个人主页的文本内容中，精准提取学者的荣誉信息。

## 输出要求
你必须以严格的 JSON 格式输出，不要包含任何其他文字。JSON 结构如下：
{
    "name": "学者姓名（如果无法确定则为空字符串）",
    "institution": "所属机构（如果无法确定则为空字符串）",
    "honors": ["荣誉1", "荣誉2"],
    "is_big_shot": true或false,
    "research_interests": ["研究方向1", "研究方向2"],
    "confidence": 0.0到1.0之间的置信度
}

## 识别规则
1. **荣誉识别**：识别以下类型的学术荣誉：
   - Fellow（如 IEEE Fellow, AAAI Fellow, ACM Fellow 等）
   - Distinguished Member/Scientist/Engineer
   - Senior Member
   - 院士、长江学者、杰青等中国学术头衔
   - 其他国际知名学术荣誉

2. **大佬判定**（is_big_shot）：
   - 拥有任何 Fellow 头衔 → true
   - 拥有 Distinguished 头衔 → true
   - 拥有院士头衔 → true
   - 其他情况 → false

3. **置信度**：
   - 信息明确、格式清晰 → 0.8-1.0
   - 信息模糊但有迹可循 → 0.5-0.7
   - 信息严重缺失或不确定 → 0.0-0.4

## 注意事项
- 如果文本中找不到相关信息，对应字段返回空字符串或空数组
- 不要编造或猜测不存在的荣誉
- 保持 JSON 格式严格正确，不要有多余的逗号或引号"""

USER_PROMPT_TEMPLATE = """请从以下学者主页文本中提取荣誉信息：

---
{text}
---

请输出 JSON 格式的提取结果："""


class GLMApiError(Exception):
    """GLM API 相关错误"""
    pass


class HomepageCrawler(BaseScraper):
    """个人主页爬虫 - 结合 GLM-5 大模型"""
    
    def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
        """
        初始化爬虫
        
        Args:
            timeout: 请求超时时间（秒）
            api_key: GLM API Key，不传则使用环境变量
        """
        super().__init__(timeout)
        self.api_key = api_key or GLM_API_KEY
        self.base_url = GLM_BASE_URL
        self.model = GLM_MODEL
        self.connect_timeout = CONNECT_TIMEOUT
        self.read_timeout = READ_TIMEOUT
        
        # 🔧 日志审计：显示 API Key 状态（前4位+后4位，中间打码）
        if self.api_key and len(self.api_key) > 8:
            masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            logger.info(f"✅ HomepageCrawler initialized (GLM-5 mode, model={self.model}, key={masked_key})")
        elif self.api_key:
            logger.warning(f"⚠️ HomepageCrawler initialized with short key (len={len(self.api_key)})")
        else:
            logger.warning("⚠️ HomepageCrawler initialized WITHOUT GLM API KEY - will use keyword matching fallback")
    
    async def fetch_html(self, url: str) -> Optional[str]:
        """
        异步获取网页 HTML 内容
        
        Args:
            url: 目标 URL
            
        Returns:
            HTML 内容或 None
        """
        timeout_config = httpx.Timeout(
            connect=self.connect_timeout,
            read=self.read_timeout,
            write=10.0,
            pool=5.0
        )
        
        try:
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                logger.debug(f"Fetching URL: {url}")
                response = await client.get(url, headers=self.headers, follow_redirects=True)
                response.raise_for_status()
                return response.text
                
        except httpx.TimeoutException as e:
            logger.error(f"Timeout fetching {url}: {e}")
            return None
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching {url}: {e.response.status_code}")
            return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_text_from_html(self, html: str) -> str:
        """
        从 HTML 中提取纯文本内容
        
        Args:
            html: HTML 内容
            
        Returns:
            纯文本内容
        """
        if not html:
            return ""
        
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # 移除不需要的标签
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'form', 'input', 'button']):
                tag.decompose()
            
            # 获取文本
            text = soup.get_text(separator='\n', strip=True)
            
            # 清理多余空白
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            text = '\n'.join(lines)
            
            # 限制长度（避免超过 LLM token 限制）
            max_length = 8000
            if len(text) > max_length:
                text = text[:max_length] + "\n... (内容已截断)"
            
            return text
            
        except Exception as e:
            logger.error(f"Error extracting text from HTML: {e}")
            return ""
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True
    )
    async def call_glm_api(self, text: str) -> Dict[str, Any]:
        """
        调用 GLM-5 API 进行荣誉识别
        
        Args:
            text: 学者主页文本内容
            
        Returns:
            API 响应数据
            
        Raises:
            GLMApiError: API 调用失败
        """
        if not self.api_key:
            raise GLMApiError("GLM API key not configured")
        
        timeout_config = httpx.Timeout(
            connect=self.connect_timeout,
            read=self.read_timeout,
            write=30.0,
            pool=10.0
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": USER_PROMPT_TEMPLATE.format(text=text)}
            ],
            "temperature": 0.1,  # 低温度，减少幻觉
            "max_tokens": 1000
        }
        
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            try:
                logger.debug(f"Calling GLM-5 API with text length: {len(text)}")
                response = await client.post(
                    f"{self.base_url}chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                error_text = e.response.text if e.response else "Unknown error"
                logger.error(f"GLM API HTTP error: {e.response.status_code} - {error_text}")
                raise GLMApiError(f"HTTP {e.response.status_code}: {error_text}")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse GLM API response: {e}")
                raise GLMApiError(f"Invalid JSON response: {e}")
    
    def parse_glm_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析 GLM API 响应
        
        Args:
            response: API 响应数据
            
        Returns:
            解析后的荣誉信息
        """
        try:
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            if not content:
                logger.warning("Empty response from GLM API")
                return self._get_empty_result()
            
            # 尝试解析 JSON
            result = self._parse_json_response(content)
            
            # 验证和清理结果
            result = self._validate_result(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error parsing GLM response: {e}")
            return self._get_empty_result()
    
    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """
        解析 LLM 返回的 JSON 内容
        包含正则修复和兜底逻辑
        
        Args:
            content: LLM 返回的内容
            
        Returns:
            解析后的字典
        """
        # 尝试直接解析
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # 尝试提取 JSON 块
        json_patterns = [
            r'```json\s*([\s\S]*?)\s*```',  # ```json ... ```
            r'```\s*([\s\S]*?)\s*```',       # ``` ... ```
            r'\{[\s\S]*\}',                   # {...}
        ]
        
        for pattern in json_patterns:
            match = re.search(pattern, content)
            if match:
                json_str = match.group(1) if '```' in pattern else match.group(0)
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    continue
        
        # 尝试修复常见 JSON 错误
        try:
            # 移除可能的注释
            content = re.sub(r'//.*$', '', content, flags=re.MULTILINE)
            # 修复尾随逗号
            content = re.sub(r',\s*([}\]])', r'\1', content)
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        logger.warning(f"Failed to parse JSON from LLM response: {content[:200]}...")
        return self._get_empty_result()
    
    def _validate_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证和清理结果
        
        Args:
            result: 原始结果
            
        Returns:
            验证后的结果
        """
        # 确保必要字段存在
        validated = {
            "name": str(result.get("name", "")),
            "institution": str(result.get("institution", "")),
            "honors": list(result.get("honors", [])),
            "is_big_shot": bool(result.get("is_big_shot", False)),
            "research_interests": list(result.get("research_interests", [])),
            "confidence": float(result.get("confidence", 0.0))
        }
        
        # 清理荣誉列表
        validated["honors"] = [h for h in validated["honors"] if h and isinstance(h, str)]
        
        # 清理研究方向
        validated["research_interests"] = [r for r in validated["research_interests"] if r and isinstance(r, str)]
        
        # 置信度范围限制
        validated["confidence"] = max(0.0, min(1.0, validated["confidence"]))
        
        return validated
    
    def _get_empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "name": "",
            "institution": "",
            "honors": [],
            "is_big_shot": False,
            "research_interests": [],
            "confidence": 0.0
        }
    
    def keyword_matching_fallback(self, text: str) -> Dict[str, Any]:
        """
        关键词匹配兜底方案
        当 GLM API 不可用时使用
        
        Args:
            text: 网页文本内容
            
        Returns:
            荣誉信息
        """
        if not text:
            return self._get_empty_result()
        
        honors = []
        text_lower = text.lower()
        
        for keyword in HONOR_KEYWORDS:
            if keyword.lower() in text_lower:
                honors.append(keyword)
        
        # 尝试提取姓名（常见模式）
        name = ""
        # 查找 "Welcome to XXX's homepage" 或类似模式
        name_match = re.search(r"(?:Welcome to |I am |I'm )([A-Z][a-z]+(?: [A-Z][a-z]+)?)", text)
        if name_match:
            name = name_match.group(1)
        
        # 尝试提取机构
        institution = ""
        inst_patterns = [
            r'(?:at|@)\s+([A-Z][A-Za-z\s]+(?:University|Institute|College|Lab))',
            r'((?:Tsinghua|Peking|Zhejiang|Fudan|Stanford|MIT|CMU)[\s\w]*University)',
        ]
        for pattern in inst_patterns:
            match = re.search(pattern, text)
            if match:
                institution = match.group(1).strip()
                break
        
        return {
            "name": name,
            "institution": institution,
            "honors": honors,
            "is_big_shot": len(honors) > 0,
            "research_interests": [],
            "confidence": 0.3 if honors else 0.1  # 关键词匹配置信度较低
        }
    
    async def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
        """
        从个人主页提取荣誉信息
        
        Args:
            url: 个人主页 URL
            
        Returns:
            荣誉信息字典，包含:
            - name: 学者姓名
            - institution: 所属机构
            - honors: 荣誉列表
            - is_big_shot: 是否为大佬
            - research_interests: 研究方向
            - confidence: 置信度
        """
        logger.info(f"Extracting honors from: {url}")
        
        # 1. 获取网页内容
        html = await self.fetch_html(url)
        if not html:
            logger.warning(f"Failed to fetch HTML from {url}")
            return self._get_empty_result()
        
        # 2. 提取纯文本
        text = self.extract_text_from_html(html)
        if not text:
            logger.warning(f"Failed to extract text from {url}")
            return self._get_empty_result()
        
        # 3. 尝试使用 GLM-5 API
        if self.api_key:
            try:
                response = await self.call_glm_api(text)
                result = self.parse_glm_response(response)
                
                # 如果置信度太低，使用关键词匹配补充
                if result["confidence"] < 0.3:
                    keyword_result = self.keyword_matching_fallback(text)
                    # 合并荣誉
                    all_honors = list(set(result["honors"] + keyword_result["honors"]))
                    result["honors"] = all_honors
                    result["is_big_shot"] = len(all_honors) > 0
                
                logger.info(f"GLM-5 extraction result: {result['name']}, honors: {result['honors']}")
                return result
                
            except GLMApiError as e:
                logger.error(f"GLM API error: {e}, falling back to keyword matching")
            except Exception as e:
                logger.error(f"Unexpected error calling GLM API: {e}, falling back to keyword matching")
        
        # 4. GLM API 不可用，使用关键词匹配
        result = self.keyword_matching_fallback(text)
        logger.info(f"Keyword matching result: {result['name']}, honors: {result['honors']}")
        return result
    
    async def extract_honors_from_text(self, text: str) -> Dict[str, Any]:
        """
        直接从文本提取荣誉信息（不需要抓取网页）
        
        Args:
            text: 文本内容
            
        Returns:
            荣誉信息字典
        """
        if not text:
            return self._get_empty_result()
        
        if self.api_key:
            try:
                response = await self.call_glm_api(text)
                return self.parse_glm_response(response)
            except Exception as e:
                logger.error(f"Error calling GLM API: {e}")
        
        return self.keyword_matching_fallback(text)
    
    def _extract_data(self, soup) -> Dict[str, Any]:
        """
        从 BeautifulSoup 对象中提取数据（基类要求实现）
        """
        return {}