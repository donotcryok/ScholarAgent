"""
Google Scholar 爬虫模块
使用 SerpApi 获取真实的学术引用数据

API 文档: https://serpapi.com/google-scholar-api
"""
import os
import re
from typing import List, Dict, Any, Optional
from loguru import logger
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.scraper.base import BaseScraper


# SerpApi 配置 - 优先从环境变量读取，否则使用默认值
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
SERPAPI_BASE_URL = "https://serpapi.com/search"

# 请求超时配置
CONNECT_TIMEOUT = 5.0  # 连接超时
READ_TIMEOUT = 30.0    # 读取超时


class SerpApiError(Exception):
    """SerpApi 相关错误"""
    pass


class GoogleScholarScraper(BaseScraper):
    """Google Scholar 爬虫 - 使用 SerpApi"""
    
    def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
        """
        初始化爬虫
        
        Args:
            timeout: 请求超时时间（秒）
            api_key: SerpApi Key，不传则使用环境变量或默认值
        """
        super().__init__(timeout)
        self.api_key = api_key or SERPAPI_KEY
        self.connect_timeout = CONNECT_TIMEOUT
        self.read_timeout = READ_TIMEOUT
        
        # 🔧 日志审计：显示 API Key 状态（前4位+后4位，中间打码）
        if self.api_key and len(self.api_key) > 8:
            masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            logger.info(f"✅ GoogleScholarScraper initialized (SerpApi mode, key={masked_key})")
        elif self.api_key:
            logger.warning(f"⚠️ GoogleScholarScraper initialized with short key (len={len(self.api_key)})")
        else:
            logger.error("❌ GoogleScholarScraper initialized WITHOUT API KEY - will raise error on use")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True
    )
    async def _call_serpapi(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        调用 SerpApi（带重试机制）
        
        Args:
            params: 请求参数
            
        Returns:
            API 响应数据
            
        Raises:
            SerpApiError: API 调用失败
            httpx.TimeoutException: 请求超时
            httpx.NetworkError: 网络错误
        """
        if not self.api_key:
            raise SerpApiError("SerpApi key not configured")
        
        params["api_key"] = self.api_key
        
        timeout_config = httpx.Timeout(
            connect=self.connect_timeout,
            read=self.read_timeout,
            write=10.0,
            pool=5.0
        )
        
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            try:
                logger.debug(f"Calling SerpApi with params: {params.get('q', 'N/A')}")
                response = await client.get(SERPAPI_BASE_URL, params=params)
                response.raise_for_status()
                data = response.json()
                
                # 检查 API 错误
                if "error" in data:
                    raise SerpApiError(f"SerpApi error: {data['error']}")
                
                return data
                
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error from SerpApi: {e.response.status_code} - {e.response.text}")
                raise SerpApiError(f"HTTP {e.response.status_code}: {e.response.text}")
    
    async def get_citations_by_paper_title(self, title: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """
        根据论文标题获取引用信息
        
        Args:
            title: 论文标题
            max_results: 最大返回结果数
            
        Returns:
            引用信息列表，每个元素包含:
            - citing_paper_title: 引用论文标题
            - citing_paper_venue: 发表场所
            - citing_year: 发表年份
            - authors: 作者列表
            
        Raises:
            SerpApiError: API 配置或调用错误（需要透传给前端）
            httpx.TimeoutException: 请求超时
        """
        logger.info(f"Getting citations for paper: {title}")
        
        if not self.api_key:
            error_msg = "SerpApi key not configured. Please set SERPAPI_KEY in .env file."
            logger.error(error_msg)
            raise SerpApiError(error_msg)
        
        # 构建搜索参数
        params = {
            "engine": "google_scholar",
            "q": title,
            "hl": "en",
            "num": min(max_results, 20)  # SerpApi 单次最多返回 20 条
        }
        
        # 调用 API - 不再捕获异常，让错误透传
        data = await self._call_serpapi(params)
        
        # 解析结果
        citations = self._parse_organic_results(data)
        
        logger.info(f"Found {len(citations)} citations for: {title}")
        return citations
    
    def _parse_organic_results(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        解析 SerpApi 返回的 organic_results
        
        Args:
            data: SerpApi 响应数据
            
        Returns:
            解析后的引用列表
        """
        citations = []
        organic_results = data.get("organic_results", [])
        
        for result in organic_results:
            try:
                citation = self._parse_single_result(result)
                if citation:
                    citations.append(citation)
            except Exception as e:
                logger.warning(f"Failed to parse result: {e}")
                continue
        
        return citations
    
    def _parse_single_result(self, result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        解析单条搜索结果
        
        Args:
            result: 单条 organic_result
            
        Returns:
            解析后的引用信息，解析失败返回 None
        """
        # 提取标题
        title = result.get("title", "")
        if not title:
            return None
        
        # 提取发表信息
        publication_info = result.get("publication_info", {})
        summary = publication_info.get("summary", "")
        
        # 解析年份
        year = self._extract_year(summary)
        
        # 解析期刊/会议名
        venue = self._extract_venue(summary)
        
        # 解析作者
        authors_data = result.get("authors", [])
        if not authors_data:
            # 尝试从 summary 中提取作者
            authors_data = self._extract_authors_from_summary(summary)
        
        authors = []
        for author_info in authors_data[:10]:  # 最多取 10 个作者
            if isinstance(author_info, dict):
                authors.append({
                    "name": author_info.get("name", "Unknown"),
                    "institution": "",
                    "is_big_shot": False,
                    "honors": []
                })
            elif isinstance(author_info, str):
                authors.append({
                    "name": author_info,
                    "institution": "",
                    "is_big_shot": False,
                    "honors": []
                })
        
        return {
            "citing_paper_title": title,
            "citing_paper_venue": venue,
            "citing_year": year,
            "authors": authors
        }
    
    def _extract_year(self, summary: str) -> Optional[int]:
        """
        从 publication_info.summary 中提取年份
        
        Args:
            summary: 发表信息摘要，如 "John Doe, 2023, Journal of AI"
            
        Returns:
            年份或 None
        """
        if not summary:
            return None
        
        # 匹配 4 位数字年份 (1900-2099)
        year_match = re.search(r'\b(19\d{2}|20\d{2})\b', summary)
        if year_match:
            return int(year_match.group(1))
        
        return None
    
    def _extract_venue(self, summary: str) -> str:
        """
        从 publication_info.summary 中提取期刊/会议名
        
        Args:
            summary: 发表信息摘要
            
        Returns:
            期刊/会议名或空字符串
        """
        if not summary:
            return ""
        
        # 常见模式: "Author, Year, Venue" 或 "Author - Venue, Year"
        # 尝试提取最后一个有意义的部分
        
        # 移除年份和作者名，保留期刊名
        parts = re.split(r'[,，\-–—]', summary)
        
        for part in reversed(parts):
            part = part.strip()
            # 跳过年份
            if re.match(r'^\d{4}$', part):
                continue
            # 跳过太短的部分
            if len(part) < 3:
                continue
            # 跳过纯数字
            if part.isdigit():
                continue
            # 跳过 "pages" 相关
            if 'page' in part.lower():
                continue
            
            return part
        
        return ""
    
    def _extract_authors_from_summary(self, summary: str) -> List[str]:
        """
        从 publication_info.summary 中提取作者名
        
        Args:
            summary: 发表信息摘要
            
        Returns:
            作者名列表
        """
        if not summary:
            return []
        
        # 通常作者在开头，用逗号分隔
        parts = summary.split(',')
        
        authors = []
        for part in parts[:5]:  # 最多取前 5 个部分
            part = part.strip()
            # 跳过年份
            if re.match(r'^\d{4}$', part):
                continue
            # 跳过太长的部分（可能是期刊名）
            if len(part) > 50:
                continue
            # 跳过包含数字的部分
            if any(c.isdigit() for c in part):
                continue
            
            # 可能是作者名
            if part and len(part) > 1:
                authors.append(part)
        
        return authors[:5]  # 最多返回 5 个作者
    
    async def get_author_info(self, author_name: str) -> Optional[Dict[str, Any]]:
        """
        获取作者信息
        
        Args:
            author_name: 作者姓名
            
        Returns:
            作者信息字典或 None
        """
        logger.info(f"Getting author info for: {author_name}")
        
        if not self.api_key:
            logger.warning("SerpApi key not configured, returning None")
            return None
        
        try:
            # 使用 Google Scholar Author 搜索
            params = {
                "engine": "google_scholar_author",
                "author_id": author_name,  # 可以是作者 ID 或姓名
                "hl": "en"
            }
            
            data = await self._call_serpapi(params)
            
            # 解析作者信息
            author = data.get("author", {})
            if not author:
                return None
            
            return {
                "name": author.get("name", author_name),
                "institution": author.get("affiliations", ""),
                "h_index": author.get("h_index", 0),
                "citations": author.get("cited_by", 0),
                "interests": author.get("interests", []),
                "thumbnail": author.get("thumbnail", "")
            }
            
        except Exception as e:
            logger.error(f"Error getting author info for '{author_name}': {e}")
            return None
    
    async def search_papers(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        搜索论文
        
        Args:
            query: 搜索关键词
            max_results: 最大返回结果数
            
        Returns:
            论文列表
            
        Raises:
            SerpApiError: API 配置或调用错误
        """
        logger.info(f"Searching papers with query: {query}")
        
        if not self.api_key:
            error_msg = "SerpApi key not configured. Please set SERPAPI_KEY in .env file."
            logger.error(error_msg)
            raise SerpApiError(error_msg)
        
        params = {
            "engine": "google_scholar",
            "q": query,
            "hl": "en",
            "num": min(max_results, 20)
        }
        
        data = await self._call_serpapi(params)
        
        papers = []
        for result in data.get("organic_results", []):
            paper = self._parse_single_result(result)
            if paper:
                # 转换为论文格式
                papers.append({
                    "title": paper["citing_paper_title"],
                    "year": paper["citing_year"],
                    "venue": paper["citing_paper_venue"],
                    "authors": paper["authors"]
                })
        
        return papers
    
    def _extract_data(self, soup) -> Dict[str, Any]:
        """
        从 BeautifulSoup 对象中提取数据（基类要求实现）
        
        注意: SerpApi 返回 JSON，不需要 HTML 解析
        """
        return {}