"""
个人主页爬虫模块
当前为Mock实现，返回预设的测试数据

TODO: 未来接入真实的网页爬虫
接入指南:
1. 使用 BeautifulSoup 解析HTML:
   from bs4 import BeautifulSoup
   soup = BeautifulSoup(html, 'lxml')
   
2. 常见的荣誉关键词搜索:
   - "IEEE Fellow"
   - "AAAI Fellow" 
   - "ACM Fellow"
   - "Distinguished Member"
   
3. 注意事项:
   - 不同网站结构不同，需要针对性解析
   - 添加请求间隔避免被封
   - 处理各种编码问题
"""
from typing import List, Dict, Any, Optional
from loguru import logger
from bs4 import BeautifulSoup

from app.scraper.base import BaseScraper


# Mock数据 - 预设的学者荣誉信息
MOCK_HONORS = {
    "https://example.com/zhangsan": {
        "name": "张三",
        "institution": "清华大学",
        "honors": ["IEEE Fellow", "AAAI Fellow", "ACM Distinguished Member"],
        "is_big_shot": True,
        "research_interests": ["Machine Learning", "Natural Language Processing", "Computer Vision"],
        "h_index": 95,
        "citations": 80000
    },
    "https://example.com/lisi": {
        "name": "李四",
        "institution": "北京大学",
        "honors": [],
        "is_big_shot": False,
        "research_interests": ["Data Mining", "Information Retrieval"],
        "h_index": 35,
        "citations": 8000
    },
    "https://example.com/wangwu": {
        "name": "王五",
        "institution": "浙江大学",
        "honors": ["IEEE Fellow"],
        "is_big_shot": True,
        "research_interests": ["Computer Vision", "Deep Learning"],
        "h_index": 72,
        "citations": 45000
    },
    "https://example.com/zhaoliu": {
        "name": "赵六",
        "institution": "中科院",
        "honors": ["AAAI Fellow", "IAPR Fellow"],
        "is_big_shot": True,
        "research_interests": ["Pattern Recognition", "Machine Learning"],
        "h_index": 88,
        "citations": 62000
    }
}

# 常见荣誉关键词列表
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
    "Life Fellow"
]


class HomepageCrawler(BaseScraper):
    """个人主页爬虫"""
    
    def __init__(self, timeout: int = 30):
        super().__init__(timeout)
        logger.info("HomepageCrawler initialized (Mock mode)")
    
    def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
        """
        从个人主页提取荣誉信息
        
        TODO: 未来接入真实爬虫
        当前返回Mock数据
        
        接入真实爬虫示例:
        ```python
        import httpx
        from bs4 import BeautifulSoup
        
        async def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
            # 获取HTML
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=self.headers)
                html = response.text
            
            # 解析HTML
            soup = BeautifulSoup(html, 'lxml')
            
            # 提取荣誉
            honors = []
            text = soup.get_text()
            for keyword in HONOR_KEYWORDS:
                if keyword.lower() in text.lower():
                    honors.append(keyword)
            
            # 提取其他信息
            name = self._extract_name(soup)
            institution = self._extract_institution(soup)
            
            return {
                "name": name,
                "institution": institution,
                "honors": honors,
                "is_big_shot": len(honors) > 0
            }
        ```
        
        Args:
            url: 个人主页URL
            
        Returns:
            荣誉信息字典
        """
        logger.info(f"Extracting honors from: {url}")
        logger.warning("Mock mode: returning preset honor data")
        
        return self._get_mock_honors(url)
    
    def _get_mock_honors(self, url: str) -> Dict[str, Any]:
        """
        获取Mock荣誉数据
        
        Args:
            url: 个人主页URL
            
        Returns:
            Mock荣誉数据
        """
        if url in MOCK_HONORS:
            return MOCK_HONORS[url]
        
        # 默认返回空数据
        return {
            "name": "Unknown",
            "institution": "Unknown",
            "honors": [],
            "is_big_shot": False,
            "research_interests": [],
            "h_index": 0,
            "citations": 0
        }
    
    def extract_publications(self, url: str) -> List[Dict[str, Any]]:
        """
        从个人主页提取发表论列表
        
        TODO: 未来接入真实爬虫
        
        Args:
            url: 个人主页URL
            
        Returns:
            论文列表
        """
        logger.info(f"Extracting publications from: {url}")
        logger.warning("Mock mode: returning preset publication data")
        
        # Mock论文数据
        return [
            {
                "title": "Deep Learning for Natural Language Processing",
                "year": 2023,
                "venue": "ACL",
                "authors": ["张三", "李四"]
            },
            {
                "title": "Transformer Models: A Survey",
                "year": 2024,
                "venue": "IEEE TPAMI",
                "authors": ["张三", "王五"]
            }
        ]
    
    def check_big_shot(self, author_name: str, url: Optional[str] = None) -> Dict[str, Any]:
        """
        检查作者是否为大佬
        
        Args:
            author_name: 作者姓名
            url: 个人主页URL（可选）
            
        Returns:
            作者信息，包含是否为大佬
        """
        logger.info(f"Checking if {author_name} is a big shot")
        
        if url:
            info = self.extract_honors_from_html(url)
            return info
        
        # 如果没有URL，返回默认信息
        return {
            "name": author_name,
            "institution": "Unknown",
            "honors": [],
            "is_big_shot": False
        }
    
    def _extract_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        从BeautifulSoup对象中提取数据
        
        TODO: 实现真实的HTML解析
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            提取的数据
        """
        # TODO: 实现真实的解析逻辑
        # 当前返回空字典
        return {}
    
    def _extract_name(self, soup: BeautifulSoup) -> str:
        """
        从HTML中提取作者姓名
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            作者姓名
        """
        # TODO: 实现真实的姓名提取逻辑
        # 常见模式: <h1>, <title>, class="name" 等
        return "Unknown"
    
    def _extract_institution(self, soup: BeautifulSoup) -> str:
        """
        从HTML中提取机构信息
        
        Args:
            soup: BeautifulSoup对象
            
        Returns:
            机构名称
        """
        # TODO: 实现真实的机构提取逻辑
        # 常见模式: class="affiliation", class="institution" 等
        return "Unknown"