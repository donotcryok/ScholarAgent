"""
爬虫基类
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import httpx
from bs4 import BeautifulSoup
from loguru import logger


class BaseScraper(ABC):
    """爬虫基类"""
    
    def __init__(self, timeout: int = 30):
        """
        初始化爬虫
        
        Args:
            timeout: 请求超时时间（秒）
        """
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    
    async def fetch(self, url: str) -> Optional[str]:
        """
        异步获取网页内容
        
        TODO: 未来实现真实的HTTP请求
        当前返回None，由子类提供Mock数据
        
        Args:
            url: 目标URL
            
        Returns:
            HTML内容或None
        """
        logger.info(f"Fetching URL: {url}")
        
        # TODO: 取消注释以启用真实请求
        # async with httpx.AsyncClient(timeout=self.timeout) as client:
        #     try:
        #         response = await client.get(url, headers=self.headers)
        #         response.raise_for_status()
        #         return response.text
        #     except httpx.HTTPError as e:
        #         logger.error(f"HTTP error fetching {url}: {e}")
        #         return None
        
        logger.warning("Mock mode: fetch() returns None")
        return None
    
    def parse(self, html: str) -> Dict[str, Any]:
        """
        解析HTML内容
        
        TODO: 未来实现真实的HTML解析
        当前返回空字典，由子类提供Mock数据
        
        Args:
            html: HTML内容
            
        Returns:
            解析后的数据字典
        """
        if not html:
            return {}
        
        # TODO: 取消注释以启用真实解析
        # soup = BeautifulSoup(html, 'lxml')
        # return self._extract_data(soup)
        
        logger.warning("Mock mode: parse() returns empty dict")
        return {}
    
    @abstractmethod
    def _extract_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        从BeautifulSoup对象中提取数据
        子类必须实现此方法
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            提取的数据字典
        """
        pass