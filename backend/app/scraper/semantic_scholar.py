"""
Semantic Scholar API 爬虫
免费 API，无需信用卡，每5秒100次请求
API 文档: https://www.semanticscholar.org/product/api
"""
import httpx
from typing import List, Dict, Any, Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings


# API 基础 URL
SEMANTIC_SCHOLAR_API_URL = "https://api.semanticscholar.org/graph/v1"


class SemanticScholarError(Exception):
    """Semantic Scholar API 错误"""
    pass


class SemanticScholarRateLimitError(SemanticScholarError):
    """
    Semantic Scholar 速率限制错误 (429/403)
    
    ⚠️ 关键：此错误表示需要立即降级到 SerpApi，不应重试！
    """
    pass


class SemanticScholarScraper:
    """Semantic Scholar API 爬虫 - 免费"""
    
    def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
        self.timeout = timeout
        self.api_key = api_key or settings.SEMANTIC_SCHOLAR_API_KEY
        self.connect_timeout = 10
        self.read_timeout = timeout
        
        # 🔧 日志审计：显示 API Key 状态（前4位+后4位，中间打码）
        if self.api_key and len(self.api_key) > 8:
            masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
            logger.info(f"✅ SemanticScholarScraper initialized (key={masked_key})")
        elif self.api_key:
            logger.warning(f"⚠️ SemanticScholarScraper initialized with short key (len={len(self.api_key)})")
        else:
            logger.info("ℹ️ SemanticScholarScraper initialized without API key (free tier, rate limited)")
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {
            "Accept": "application/json"
        }
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True
    )
    async def _call_api(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        调用 Semantic Scholar API
        
        Args:
            endpoint: API 端点
            params: 请求参数
            
        Returns:
            API 响应数据
        """
        timeout_config = httpx.Timeout(
            connect=self.connect_timeout,
            read=self.read_timeout,
            write=10.0,
            pool=5.0
        )
        
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            try:
                url = f"{SEMANTIC_SCHOLAR_API_URL}/{endpoint}"
                logger.debug(f"Calling Semantic Scholar API: {url}")
                response = await client.get(url, params=params, headers=self._get_headers())
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code if e.response else 0
                error_text = e.response.text if e.response else "Unknown error"
                
                # 🚨 Fail-Fast: 429/403 立即抛出 RateLimitError，不重试！
                if status_code in (429, 403):
                    logger.warning(f"⚠️ Semantic Scholar rate limited ({status_code}), should fallback to SerpApi immediately!")
                    raise SemanticScholarRateLimitError(f"Rate limited ({status_code}): {error_text}")
                
                logger.error(f"HTTP error from Semantic Scholar: {status_code} - {error_text}")
                raise SemanticScholarError(f"HTTP {status_code}: {error_text}")
    
    async def search_papers(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        搜索论文
        
        Args:
            query: 搜索关键词
            max_results: 最大返回结果数
            
        Returns:
            论文列表
        """
        logger.info(f"Searching papers with query: {query}")
        
        params = {
            "query": query,
            "limit": min(max_results, 100),
            "fields": "paperId,title,year,venue,authors,publicationDate,citationCount"
        }
        
        data = await self._call_api("paper/search", params)
        
        papers = []
        for item in data.get("data", []):
            paper = {
                "paper_id": item.get("paperId"),
                "title": item.get("title", ""),
                "year": item.get("year"),
                "venue": item.get("venue", ""),
                "citation_count": item.get("citationCount", 0),
                "authors": [
                    {"name": author.get("name", "")}
                    for author in item.get("authors", [])
                ]
            }
            papers.append(paper)
        
        logger.info(f"Found {len(papers)} papers for query: {query}")
        return papers
    
    async def get_paper_citations(self, paper_id: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        获取论文引用列表
        
        Args:
            paper_id: 论文 ID（Semantic Scholar ID 或 DOI）
            max_results: 最大返回结果数
            
        Returns:
            引用论文列表
        """
        logger.info(f"Getting citations for paper: {paper_id}")
        
        params = {
            "limit": min(max_results, 100),
            "fields": "paperId,title,year,venue,authors"
        }
        
        data = await self._call_api(f"paper/{paper_id}/citations", params)
        
        citations = []
        for item in data.get("data", []):
            citing_paper = item.get("citingPaper", {})
            citation = {
                "paper_id": citing_paper.get("paperId"),
                "title": citing_paper.get("title", ""),
                "year": citing_paper.get("year"),
                "venue": citing_paper.get("venue", ""),
                "authors": [
                    {"name": author.get("name", "")}
                    for author in citing_paper.get("authors", [])
                ]
            }
            citations.append(citation)
        
        logger.info(f"Found {len(citations)} citations for paper: {paper_id}")
        return citations
    
    async def get_paper_by_title(self, title: str) -> Optional[Dict[str, Any]]:
        """
        根据标题搜索论文并返回第一个匹配结果
        
        Args:
            title: 论文标题
            
        Returns:
            论文信息或 None
        """
        papers = await self.search_papers(title, max_results=5)
        
        if not papers:
            return None
        
        # 尝试找到最匹配的结果
        title_lower = title.lower()
        for paper in papers:
            if paper.get("title", "").lower() == title_lower:
                return paper
        
        # 返回第一个结果
        return papers[0]
    
    async def get_paper_by_id(self, paper_id: str) -> Optional[Dict[str, Any]]:
        """
        根据 Semantic Scholar Paper ID 获取论文详情
        
        Args:
            paper_id: Semantic Scholar Paper ID (40位十六进制字符串)
            
        Returns:
            论文信息或 None
        """
        logger.info(f"Getting paper by ID: {paper_id}")
        
        params = {
            "fields": "paperId,title,year,venue,authors,publicationDate,citationCount,abstract,externalIds,url"
        }
        
        try:
            data = await self._call_api(f"paper/{paper_id}", params)
            
            return {
                "paper_id": data.get("paperId"),
                "title": data.get("title", ""),
                "year": data.get("year"),
                "venue": data.get("venue", ""),
                "citation_count": data.get("citationCount", 0),
                "abstract": data.get("abstract"),
                "authors": [
                    {"name": author.get("name", "")}
                    for author in data.get("authors", [])
                ],
                "externalIds": data.get("externalIds", {}),
                "url": data.get("url"),
            }
        except Exception as e:
            logger.error(f"Failed to get paper by ID {paper_id}: {e}")
            return None
    
    async def get_citations_by_paper_title(self, title: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        根据论文标题获取引用信息
        
        Args:
            title: 论文标题
            max_results: 最大返回结果数
            
        Returns:
            引用信息列表
        """
        logger.info(f"Getting citations by paper title: {title}")
        
        # 先搜索论文获取 ID
        paper = await self.get_paper_by_title(title)
        
        if not paper:
            logger.warning(f"Paper not found: {title}")
            return []
        
        paper_id = paper.get("paper_id")
        if not paper_id:
            logger.warning(f"Paper ID not found for: {title}")
            return []
        
        # 获取引用
        citations = await self.get_paper_citations(paper_id, max_results)
        
        # 转换为统一格式
        result = []
        for citation in citations:
            result.append({
                "citing_paper_title": citation.get("title", ""),
                "citing_paper_venue": citation.get("venue", ""),
                "citing_year": citation.get("year"),
                "authors": citation.get("authors", [])
            })
        
        return result
    
    async def get_author_info(self, author_name: str) -> Optional[Dict[str, Any]]:
        """
        搜索作者信息
        
        Args:
            author_name: 作者姓名
            
        Returns:
            作者信息
        """
        logger.info(f"Searching author: {author_name}")
        
        params = {
            "query": author_name,
            "limit": 5,
            "fields": "authorId,name,affiliations,paperCount,citationCount"
        }
        
        data = await self._call_api("author/search", params)
        
        authors = data.get("data", [])
        if not authors:
            return None
        
        # 返回第一个匹配的作者
        author = authors[0]
        return {
            "author_id": author.get("authorId"),
            "name": author.get("name", ""),
            "affiliations": author.get("affiliations", []),
            "paper_count": author.get("paperCount", 0),
            "citation_count": author.get("citationCount", 0)
        }