"""
DBLP API 爬虫 - 计算机领域最权威的论文归档库

用于静默纠错：当其他数据源的 Venue 识别失败时，使用 DBLP 获取准确的会议/期刊名称

API 文档: https://dblp.org/faq/How+to+use+the+dblp+search+API.html
"""
import httpx
from typing import Optional, Dict, Any, List
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential


class DBLPScraper:
    """DBLP API 爬虫 - 专注于 Venue 纠错"""
    
    BASE_URL = "https://dblp.org/search/publ/api"
    
    def __init__(self, timeout: int = 15):
        self.timeout = timeout
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True
    )
    async def _call_api(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """调用 DBLP API"""
        timeout_config = httpx.Timeout(self.timeout, connect=5.0)
        
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            response = await client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            return response.json()
    
    async def search_venue(self, title: str) -> Optional[str]:
        """
        根据论文标题搜索 Venue (会议/期刊名称)
        
        这是核心方法，用于静默纠错：
        - 当 Semantic Scholar 返回的 venue 为空、"unknown"、太长无法匹配时
        - 当 CCF 评级匹配失败时
        调用此方法获取 DBLP 的权威 Venue 名称
        
        Args:
            title: 论文标题
            
        Returns:
            Venue 名称 (如 "ICCAD", "DAC", "TC") 或 None
        """
        if not title or len(title.strip()) < 5:
            return None
        
        try:
            params = {
                "q": title.strip(),
                "format": "json"
            }
            
            data = await self._call_api(params)
            
            # 解析返回结果
            hits = data.get("result", {}).get("hits", {})
            total = int(hits.get("@total", 0))
            
            if total == 0:
                logger.debug(f"[DBLP] 未找到论文: {title[:50]}")
                return None
            
            # 获取第一个匹配结果
            hit = hits.get("hit", [])
            if isinstance(hit, list) and len(hit) > 0:
                first_hit = hit[0]
            elif isinstance(hit, dict):
                first_hit = hit
            else:
                return None
            
            # 提取 Venue
            info = first_hit.get("info", {})
            venue = info.get("venue", "")
            
            if venue:
                logger.info(f"[DBLP] ✅ 找到 Venue: '{venue}' (论文: {title[:30]}...)")
                return venue
            
            # 尝试从 publication 类型推断
            pub_type = info.get("type", "")
            if pub_type == "Conference and Workshop Papers":
                # 尝试提取会议简称
                key = info.get("key", "")
                if key:
                    # key 格式通常是 "conf/iccad/Author2020"
                    parts = key.split("/")
                    if len(parts) >= 2:
                        conference = parts[1].upper()
                        logger.info(f"[DBLP] 从 key 推断会议: '{conference}'")
                        return conference
            
            return None
            
        except httpx.HTTPStatusError as e:
            logger.warning(f"[DBLP] HTTP 错误: {e}")
            return None
        except Exception as e:
            logger.warning(f"[DBLP] 查询失败: {e}")
            return None
    
    async def search_paper(self, title: str) -> Optional[Dict[str, Any]]:
        """
        搜索论文完整信息
        
        Args:
            title: 论文标题
            
        Returns:
            论文信息字典，包含 title, venue, year, authors, doi 等
        """
        if not title or len(title.strip()) < 5:
            return None
        
        try:
            params = {
                "q": title.strip(),
                "format": "json"
            }
            
            data = await self._call_api(params)
            
            hits = data.get("result", {}).get("hits", {})
            total = int(hits.get("@total", 0))
            
            if total == 0:
                return None
            
            hit = hits.get("hit", [])
            if isinstance(hit, list) and len(hit) > 0:
                first_hit = hit[0]
            elif isinstance(hit, dict):
                first_hit = hit
            else:
                return None
            
            info = first_hit.get("info", {})
            
            # 解析作者
            authors = []
            authors_data = info.get("authors", {}).get("author", [])
            if isinstance(authors_data, list):
                for author in authors_data:
                    if isinstance(author, dict):
                        authors.append({
                            "name": author.get("text", ""),
                            "url": author.get("url", "")
                        })
                    elif isinstance(author, str):
                        authors.append({"name": author})
            elif isinstance(authors_data, dict):
                authors.append({"name": authors_data.get("text", "")})
            
            # 构建结果
            result = {
                "title": info.get("title", ""),
                "venue": info.get("venue", ""),
                "year": info.get("year"),
                "doi": info.get("doi", ""),
                "url": info.get("url", ""),
                "authors": authors,
                "type": info.get("type", ""),
                "key": info.get("key", ""),
                "source": "dblp"
            }
            
            logger.info(f"[DBLP] 找到论文: {result['title'][:50]}...")
            return result
            
        except Exception as e:
            logger.warning(f"[DBLP] 搜索失败: {e}")
            return None


# 便捷函数
async def get_venue_from_dblp(title: str) -> Optional[str]:
    """
    便捷函数：根据论文标题获取 Venue
    
    Args:
        title: 论文标题
        
    Returns:
        Venue 名称或 None
    """
    scraper = DBLPScraper()
    return await scraper.search_venue(title)


async def get_paper_from_dblp(title: str) -> Optional[Dict[str, Any]]:
    """
    便捷函数：根据论文标题获取完整信息
    
    Args:
        title: 论文标题
        
    Returns:
        论文信息字典或 None
    """
    scraper = DBLPScraper()
    return await scraper.search_paper(title)