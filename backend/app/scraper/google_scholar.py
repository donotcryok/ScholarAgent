"""
Google Scholar 爬虫模块
当前为Mock实现，返回预设的测试数据

TODO: 未来接入真实的Google Scholar API
接入指南:
1. 使用 scholarly 库:
   from scholarly import scholarly
   search_query = scholarly.search_pubs('paper title')
   
2. 或使用 SerpAPI (需要API Key):
   https://serpapi.com/google-scholar-api
   
3. 注意事项:
   - Google Scholar 有反爬机制，频繁请求会被封IP
   - 建议使用代理池或API服务
   - 添加请求间隔避免被封
"""
from typing import List, Dict, Any, Optional
from loguru import logger
from bs4 import BeautifulSoup

from app.scraper.base import BaseScraper


# Mock数据 - 预设的引用信息
MOCK_CITATIONS = [
    {
        "citing_paper_title": "Attention Is All You Need: A Comprehensive Survey",
        "citing_paper_venue": "IEEE TPAMI",
        "citing_year": 2024,
        "authors": [
            {"name": "王伟", "institution": "清华大学", "is_big_shot": True, "honors": ["IEEE Fellow", "AAAI Fellow"]},
            {"name": "李明", "institution": "北京大学", "is_big_shot": False, "honors": []}
        ]
    },
    {
        "citing_paper_title": "Deep Learning for Natural Language Understanding: A Review",
        "citing_paper_venue": "ACM Computing Surveys",
        "citing_year": 2023,
        "authors": [
            {"name": "张华", "institution": "浙江大学", "is_big_shot": True, "honors": ["ACM Distinguished Member"]},
            {"name": "刘洋", "institution": "复旦大学", "is_big_shot": False, "honors": []},
            {"name": "陈静", "institution": "上海交通大学", "is_big_shot": False, "honors": []}
        ]
    },
    {
        "citing_paper_title": "Transformer Models in Computer Vision: A Survey",
        "citing_paper_venue": "CVPR",
        "citing_year": 2024,
        "authors": [
            {"name": "赵强", "institution": "中科院", "is_big_shot": True, "honors": ["IEEE Fellow", "IAPR Fellow"]},
            {"name": "孙丽", "institution": "南京大学", "is_big_shot": False, "honors": []}
        ]
    },
    {
        "citing_paper_title": "Efficient Transformers: A Survey",
        "citing_paper_venue": "NeurIPS",
        "citing_year": 2023,
        "authors": [
            {"name": "周杰", "institution": "中国科学技术大学", "is_big_shot": False, "honors": []},
            {"name": "吴芳", "institution": "武汉大学", "is_big_shot": False, "honors": []}
        ]
    },
    {
        "citing_paper_title": "Pre-trained Language Models: A Survey",
        "citing_paper_venue": "ACL",
        "citing_year": 2024,
        "authors": [
            {"name": "黄磊", "institution": "哈尔滨工业大学", "is_big_shot": True, "honors": ["AAAI Fellow", "ACL Fellow"]},
            {"name": "杨帆", "institution": "北京理工大学", "is_big_shot": False, "honors": []}
        ]
    }
]


class GoogleScholarScraper(BaseScraper):
    """Google Scholar 爬虫"""
    
    def __init__(self, timeout: int = 30):
        super().__init__(timeout)
        logger.info("GoogleScholarScraper initialized (Mock mode)")
    
    def get_citations_by_paper_title(self, title: str) -> List[Dict[str, Any]]:
        """
        根据论文标题获取引用信息
        
        TODO: 未来接入真实API
        当前返回Mock数据
        
        接入真实API示例:
        ```python
        from scholarly import scholarly
        
        # 搜索论文
        search_query = scholarly.search_pubs(title)
        paper = next(search_query, None)
        
        if paper:
            # 获取引用
            citations = []
            for citation in scholarly.citedby(paper):
                citations.append({
                    "citing_paper_title": citation.get('bib', {}).get('title'),
                    "citing_paper_venue": citation.get('bib', {}).get('venue'),
                    "citing_year": citation.get('bib', {}).get('year'),
                    "authors": self._parse_authors(citation.get('bib', {}).get('author', []))
                })
            return citations
        ```
        
        Args:
            title: 论文标题
            
        Returns:
            引用信息列表
        """
        logger.info(f"Getting citations for paper: {title}")
        logger.warning("Mock mode: returning preset citation data")
        
        return self._get_mock_citations(title)
    
    def _get_mock_citations(self, title: str) -> List[Dict[str, Any]]:
        """
        获取Mock引用数据
        
        Args:
            title: 论文标题（用于日志记录）
            
        Returns:
            Mock引用数据
        """
        logger.info(f"Returning mock citations for: {title}")
        return MOCK_CITATIONS
    
    def get_author_info(self, author_name: str) -> Optional[Dict[str, Any]]:
        """
        获取作者信息
        
        TODO: 未来接入真实API
        当前返回Mock数据
        
        接入真实API示例:
        ```python
        from scholarly import scholarly
        
        # 搜索作者
        search_query = scholarly.search_author(author_name)
        author = next(search_query, None)
        
        if author:
            # 填充作者信息
            author_filled = scholarly.fill(author)
            return {
                "name": author_filled.get('name'),
                "institution": author_filled.get('affiliation'),
                "interests": author_filled.get('interests', []),
                "citations": author_filled.get('citedby', 0),
                "h_index": author_filled.get('hindex', 0)
            }
        ```
        
        Args:
            author_name: 作者姓名
            
        Returns:
            作者信息字典
        """
        logger.info(f"Getting author info for: {author_name}")
        logger.warning("Mock mode: returning preset author data")
        
        # Mock作者数据
        mock_authors = {
            "王伟": {
                "name": "王伟",
                "institution": "清华大学",
                "interests": ["Machine Learning", "NLP"],
                "citations": 50000,
                "h_index": 85,
                "honors": ["IEEE Fellow", "AAAI Fellow"],
                "is_big_shot": True
            },
            "张华": {
                "name": "张华",
                "institution": "浙江大学",
                "interests": ["Deep Learning", "Computer Vision"],
                "citations": 30000,
                "h_index": 65,
                "honors": ["ACM Distinguished Member"],
                "is_big_shot": True
            }
        }
        
        return mock_authors.get(author_name, {
            "name": author_name,
            "institution": "Unknown",
            "interests": [],
            "citations": 0,
            "h_index": 0,
            "honors": [],
            "is_big_shot": False
        })
    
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