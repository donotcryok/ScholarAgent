"""
DOI 直连 HTML 元数据提取引擎
通过 DOI 解析到出版社页面，提取官方 <meta> 标签元数据
"""
import re
import json
from typing import Dict, Any, Optional, List
from loguru import logger
import httpx
from bs4 import BeautifulSoup

from app.scraper.base import BaseScraper


class DOIScraper(BaseScraper):
    """
    DOI 元数据提取器
    
    通过 doi.org 重定向到出版社页面，解析 HTML <head> 中的标准元数据标签。
    支持的元数据格式：
    - Highwire Press (Google Scholar 标准)
    - Dublin Core
    - Open Graph
    """
    
    # 常见出版社域名映射
    PUBLISHER_DOMAINS = {
        'ieeexplore.ieee.org': 'IEEE',
        'dl.acm.org': 'ACM',
        'link.springer.com': 'Springer',
        'www.springer.com': 'Springer',
        'sciencedirect.com': 'Elsevier',
        'www.sciencedirect.com': 'Elsevier',
        'onlinelibrary.wiley.com': 'Wiley',
        'arxiv.org': 'arXiv',
        'www.nature.com': 'Nature',
        'www.science.org': 'Science',
        'pubs.acs.org': 'ACS',
        'journals.aps.org': 'APS',
    }
    
    def __init__(self, timeout: int = 30):
        super().__init__(timeout=timeout)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
    
    async def fetch_html(self, url: str) -> Optional[str]:
        """
        获取 HTML 内容（增强容错版）
        
        Args:
            url: 目标 URL
            
        Returns:
            HTML 字符串或 None
        """
        logger.info(f"[DOI Scraper] 🌐 开始获取 HTML: {url}")
        
        try:
            timeout_config = httpx.Timeout(self.timeout, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout_config, follow_redirects=True) as client:
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()
                
                content_length = len(response.text)
                logger.info(f"[DOI Scraper] ✅ 成功获取 HTML: {url} ({content_length} bytes)")
                return response.text
                
        except httpx.TimeoutException:
            logger.warning(f"[DOI Scraper] ⏱️ 请求超时: {url} (timeout={self.timeout}s)")
            return None
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            if status_code == 403:
                logger.warning(f"[DOI Scraper] 🚫 访问被拒绝 (403): {url} - 可能需要验证码或反爬机制")
            elif status_code == 404:
                logger.warning(f"[DOI Scraper] 📄 页面不存在 (404): {url}")
            elif status_code == 429:
                logger.warning(f"[DOI Scraper] 🔄 请求过于频繁 (429): {url} - 触发限流")
            elif status_code >= 500:
                logger.warning(f"[DOI Scraper] 🔧 服务器错误 ({status_code}): {url}")
            else:
                logger.warning(f"[DOI Scraper] ⚠️ HTTP 错误 ({status_code}): {url}")
            return None
        except httpx.ConnectError as e:
            logger.warning(f"[DOI Scraper] 🔌 连接失败: {url} - {str(e)}")
            return None
        except httpx.ReadError as e:
            logger.warning(f"[DOI Scraper] 📖 读取错误: {url} - {str(e)}")
            return None
        except Exception as e:
            logger.error(f"[DOI Scraper] ❌ 未知错误: {url}, 错误类型: {type(e).__name__}, 详情: {e}")
            return None
    
    async def resolve_doi(self, doi: str) -> Optional[str]:
        """
        解析 DOI 到实际 URL（增强容错版）
        
        Args:
            doi: DOI 字符串
            
        Returns:
            解析后的 URL 或 None
        """
        logger.info(f"[DOI Scraper] 🔗 开始解析 DOI: {doi}")
        
        try:
            doi_url = f"https://doi.org/{doi}"
            timeout_config = httpx.Timeout(self.timeout, connect=10.0)
            async with httpx.AsyncClient(timeout=timeout_config, follow_redirects=True) as client:
                response = await client.head(doi_url, headers=self.headers)
                resolved_url = str(response.url)
                logger.info(f"[DOI Scraper] ✅ DOI 解析成功: {doi} -> {resolved_url}")
                return resolved_url
                
        except httpx.TimeoutException:
            logger.warning(f"[DOI Scraper] ⏱️ DOI 解析超时: {doi}")
            return None
        except httpx.HTTPStatusError as e:
            logger.warning(f"[DOI Scraper] ⚠️ DOI 解析 HTTP 错误 ({e.response.status_code}): {doi}")
            return None
        except Exception as e:
            logger.warning(f"[DOI Scraper] ❌ DOI 解析失败: {doi}, 错误类型: {type(e).__name__}, 详情: {e}")
            return None
    
    def extract_metadata_from_html(self, html: str, url: str = "") -> Dict[str, Any]:
        """
        从 HTML 中提取元数据
        
        支持的标签格式：
        - citation_title: 论文标题
        - citation_author: 作者（多个）
        - citation_corresponding_author: 通讯作者
        - citation_publication_date: 发布日期
        - citation_journal_title: 期刊名
        - citation_conference_title: 会议名
        - citation_pdf_url: PDF 链接
        - citation_doi: DOI
        - citation_abstract: 摘要
        
        Args:
            html: HTML 内容
            url: 原始 URL（用于日志）
            
        Returns:
            提取的元数据字典
        """
        if not html:
            return {}
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            metadata = {}
            
            # 提取标题
            title = self._get_meta_content(soup, 'citation_title')
            if not title:
                title = self._get_meta_content(soup, 'dc.title')
            if not title:
                # 尝试从 <title> 标签获取
                title_tag = soup.find('title')
                if title_tag:
                    title = title_tag.get_text(strip=True)
            metadata['title'] = title
            
            # 提取作者列表
            authors = self._get_meta_contents(soup, 'citation_author')
            if not authors:
                authors = self._get_meta_contents(soup, 'dc.creator')
            metadata['authors'] = authors
            
            # 提取通讯作者 - 多来源尝试
            corresponding_author = self._get_meta_content(soup, 'citation_corresponding_author')
            if not corresponding_author:
                # 尝试 dc.creator.corresponding
                corresponding_author = self._get_meta_content(soup, 'dc.creator.corresponding')
            if not corresponding_author:
                # 尝试从作者 affiliations 中查找
                corresponding_author = self._extract_corresponding_from_authors(soup)
            metadata['corresponding_author'] = corresponding_author
            
            # 提取第一作者
            first_author = None
            if authors:
                first_author = authors[0]
            metadata['first_author'] = first_author
            
            # 提取发布日期
            pub_date = self._get_meta_content(soup, 'citation_publication_date')
            if not pub_date:
                pub_date = self._get_meta_content(soup, 'citation_date')
            if not pub_date:
                pub_date = self._get_meta_content(soup, 'dc.date')
            metadata['publication_date'] = pub_date
            
            # 提取年份
            if pub_date:
                year_match = re.search(r'(\d{4})', pub_date)
                if year_match:
                    metadata['year'] = int(year_match.group(1))
            
            # 提取期刊/会议名 - 多来源尝试
            journal = self._get_meta_content(soup, 'citation_journal_title')
            if not journal:
                journal = self._get_meta_content(soup, 'citation_conference_title')
            if not journal:
                journal = self._get_meta_content(soup, 'prism.publicationName')
            if not journal:
                journal = self._get_meta_content(soup, 'dc.source')
            if not journal:
                # 尝试 Open Graph site_name
                journal = self._get_meta_content(soup, 'og:site_name')
            if not journal:
                # 尝试 Twitter card site
                journal = self._get_meta_content(soup, 'twitter:site')
            if not journal:
                # 尝试从页面标题中提取（去除论文标题部分）
                journal = self._extract_venue_from_title(soup, metadata.get('title'))
            metadata['venue'] = journal
            
            # 存储原始期刊名用于评级匹配
            metadata['journal_title'] = journal
            
            # 提取 DOI
            doi = self._get_meta_content(soup, 'citation_doi')
            if not doi:
                doi = self._get_meta_content(soup, 'prism.doi')
            if not doi:
                doi = self._get_meta_content(soup, 'dc.identifier')
            metadata['doi'] = doi
            
            # 提取 PDF 链接
            pdf_url = self._get_meta_content(soup, 'citation_pdf_url')
            if not pdf_url:
                # 尝试查找 <a> 标签中的 PDF 链接
                pdf_link = soup.find('a', href=re.compile(r'\.pdf$', re.I))
                if pdf_link:
                    pdf_url = pdf_link.get('href')
            metadata['pdf_url'] = pdf_url
            
            # 提取摘要
            abstract = self._get_meta_content(soup, 'citation_abstract')
            if not abstract:
                abstract = self._get_meta_content(soup, 'dc.description')
            if not abstract:
                # 尝试从 Open Graph 获取
                abstract = self._get_meta_content(soup, 'og:description')
            metadata['abstract'] = abstract
            
            # 提取关键词
            keywords = self._get_meta_content(soup, 'citation_keywords')
            if keywords:
                metadata['keywords'] = [k.strip() for k in keywords.split(',') if k.strip()]
            
            # 提取出版社
            publisher = self._get_meta_content(soup, 'citation_publisher')
            if not publisher:
                publisher = self._get_meta_content(soup, 'dc.publisher')
            metadata['publisher'] = publisher
            
            # 从 URL 推断出版社
            if not metadata.get('publisher') and url:
                for domain, pub_name in self.PUBLISHER_DOMAINS.items():
                    if domain in url:
                        metadata['publisher'] = pub_name
                        break
            
            # 提取卷号和页码
            volume = self._get_meta_content(soup, 'citation_volume')
            if volume:
                metadata['volume'] = volume
            
            issue = self._get_meta_content(soup, 'citation_issue')
            if issue:
                metadata['issue'] = issue
            
            first_page = self._get_meta_content(soup, 'citation_firstpage')
            last_page = self._get_meta_content(soup, 'citation_lastpage')
            if first_page:
                metadata['pages'] = f"{first_page}-{last_page}" if last_page else first_page
            
            # 提取 ISSN
            issn = self._get_meta_content(soup, 'citation_issn')
            if issn:
                metadata['issn'] = issn
            
            # 清理空值
            metadata = {k: v for k, v in metadata.items() if v}
            
            logger.info(f"[DOI Scraper] 成功提取 {len(metadata)} 个元数据字段")
            return metadata
            
        except Exception as e:
            logger.error(f"[DOI Scraper] HTML 解析失败: {e}")
            return {}
    
    def _get_meta_content(self, soup: BeautifulSoup, name: str) -> Optional[str]:
        """
        获取单个 meta 标签的内容
        
        Args:
            soup: BeautifulSoup 对象
            name: meta 标签的 name 属性值
            
        Returns:
            标签内容或 None
        """
        try:
            # 尝试 name 属性
            tag = soup.find('meta', attrs={'name': name})
            if tag and tag.get('content'):
                return tag['content'].strip()
            
            # 尝试 property 属性 (Open Graph)
            tag = soup.find('meta', attrs={'property': name})
            if tag and tag.get('content'):
                return tag['content'].strip()
            
            return None
        except Exception:
            return None
    
    def _get_meta_contents(self, soup: BeautifulSoup, name: str) -> List[str]:
        """
        获取多个同名 meta 标签的内容
        
        Args:
            soup: BeautifulSoup 对象
            name: meta 标签的 name 属性值
            
        Returns:
            内容列表
        """
        try:
            tags = soup.find_all('meta', attrs={'name': name})
            contents = []
            for tag in tags:
                if tag.get('content'):
                    content = tag['content'].strip()
                    if content:
                        contents.append(content)
            return contents
        except Exception:
            return []
    
    def _extract_corresponding_from_authors(self, soup: BeautifulSoup) -> Optional[str]:
        """
        从作者信息中提取通讯作者
        
        某些出版社会在作者标签中标注通讯作者信息
        
        Args:
            soup: BeautifulSoup 对象
            
        Returns:
            通讯作者姓名或 None
        """
        try:
            # 查找带有 corresponding 标记的作者
            for tag in soup.find_all('meta', attrs={'name': 'citation_author'}):
                content = tag.get('content', '')
                # 检查是否有通讯作者标记
                if 'corresponding' in content.lower() or 'correspondence' in content.lower():
                    # 提取作者名（去除标记）
                    name = re.sub(r'\s*\(.*corresponding.*\)\s*', '', content, flags=re.I)
                    return name.strip()
            
            # 尝试查找专门的通讯作者邮箱链接
            email_link = soup.find('a', href=re.compile(r'^mailto:', re.I))
            if email_link:
                # 查找最近的作者名
                parent = email_link.find_parent(['p', 'div', 'span'])
                if parent:
                    text = parent.get_text(strip=True)
                    # 尝试提取作者名
                    name_match = re.match(r'^([A-Z][a-z]+\s+[A-Z][a-z]+)', text)
                    if name_match:
                        return name_match.group(1)
            
            return None
        except Exception:
            return None
    
    def _extract_venue_from_title(self, soup: BeautifulSoup, paper_title: Optional[str] = None) -> Optional[str]:
        """
        从页面标题中提取期刊/会议名
        
        某些页面的 <title> 格式为 "论文标题 - 期刊名" 或 "论文标题 | 期刊名"
        
        Args:
            soup: BeautifulSoup 对象
            paper_title: 已提取的论文标题
            
        Returns:
            期刊/会议名或 None
        """
        try:
            title_tag = soup.find('title')
            if not title_tag:
                return None
            
            page_title = title_tag.get_text(strip=True)
            if not page_title:
                return None
            
            # 常见分隔符
            separators = [' - ', ' | ', ' :: ', ' – ', ' — ', ': ']
            
            for sep in separators:
                if sep in page_title:
                    parts = page_title.split(sep)
                    # 通常期刊名在最后
                    for part in reversed(parts):
                        part = part.strip()
                        # 跳过论文标题部分
                        if paper_title and part.lower() in paper_title.lower():
                            continue
                        # 跳过太短的部分（可能是缩写）
                        if len(part) < 3:
                            continue
                        # 跳过看起来像论文标题的部分
                        if paper_title and paper_title.lower() in part.lower():
                            continue
                        return part
            
            return None
        except Exception:
            return None
    
    async def fetch_by_doi(self, doi: str) -> Dict[str, Any]:
        """
        通过 DOI 获取论文元数据
        
        这是主入口方法，完成：
        1. DOI 解析到实际 URL
        2. 获取 HTML 内容
        3. 提取元数据
        
        Args:
            doi: DOI 字符串
            
        Returns:
            包含元数据的字典，格式：
            {
                'success': bool,
                'data': {
                    'title': str,
                    'authors': List[str],
                    'year': int,
                    'venue': str,
                    'doi': str,
                    'abstract': str,
                    'pdf_url': str,
                    'publisher': str,
                    ...
                },
                'source': 'doi_scraper',
                'url': str
            }
        """
        result = {
            'success': False,
            'data': {},
            'source': 'doi_scraper',
            'url': None,
            'error': None,
            'error_detail': None  # 新增：详细错误信息
        }
        
        try:
            # 清理 DOI
            original_doi = doi
            doi = doi.strip()
            if doi.startswith('https://doi.org/'):
                doi = doi.replace('https://doi.org/', '')
            elif doi.startswith('http://doi.org/'):
                doi = doi.replace('http://doi.org/', '')
            elif doi.startswith('doi:'):
                doi = doi.replace('doi:', '').strip()
            
            logger.info(f"[DOI Scraper] 🚀 开始处理 DOI: '{original_doi}' -> 清理后: '{doi}'")
            
            # 解析 DOI 到实际 URL
            resolved_url = await self.resolve_doi(doi)
            if not resolved_url:
                result['error'] = 'DOI 解析失败'
                result['error_detail'] = f'无法将 DOI "{doi}" 解析为有效 URL，可能是无效 DOI 或网络问题'
                logger.warning(f"[DOI Scraper] ❌ DOI 解析失败: {doi}")
                return result
            
            result['url'] = resolved_url
            logger.info(f"[DOI Scraper] 🔗 DOI 解析成功: {doi} -> {resolved_url}")
            
            # 获取 HTML 内容
            html = await self.fetch_html(resolved_url)
            if not html:
                result['error'] = '无法获取页面内容'
                result['error_detail'] = f'URL "{resolved_url}" 返回空内容，可能是反爬机制或页面需要登录'
                logger.warning(f"[DOI Scraper] ❌ 无法获取页面内容: {resolved_url}")
                return result
            
            # 提取元数据
            metadata = self.extract_metadata_from_html(html, resolved_url)
            if not metadata:
                result['error'] = '无法提取元数据'
                result['error_detail'] = f'页面 "{resolved_url}" 未找到有效的元数据标签'
                logger.warning(f"[DOI Scraper] ❌ 无法提取元数据: {resolved_url}")
                return result
            
            # 确保 DOI 在结果中
            if not metadata.get('doi'):
                metadata['doi'] = doi
            
            result['success'] = True
            result['data'] = metadata
            
            # 详细的成功日志
            title = metadata.get('title', 'N/A')
            authors_count = len(metadata.get('authors', []))
            year = metadata.get('year', 'N/A')
            venue = metadata.get('venue', 'N/A')
            
            logger.info(f"[DOI Scraper] ✅ 成功获取元数据:")
            logger.info(f"[DOI Scraper]    📄 标题: {title}")
            logger.info(f"[DOI Scraper]    👥 作者: {authors_count} 人")
            logger.info(f"[DOI Scraper]    📅 年份: {year}")
            logger.info(f"[DOI Scraper]    🏛️ 期刊/会议: {venue}")
            
            return result
            
        except Exception as e:
            error_type = type(e).__name__
            logger.error(f"[DOI Scraper] ❌ 处理失败: {error_type}: {e}")
            result['error'] = f'{error_type}: {str(e)}'
            result['error_detail'] = f'处理 DOI 时发生未预期的错误: {error_type} - {str(e)}'
            return result
    
    def _extract_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """实现基类抽象方法"""
        return self.extract_metadata_from_html(str(soup))


# 便捷函数
async def fetch_metadata_by_doi(doi: str, timeout: int = 30) -> Dict[str, Any]:
    """
    通过 DOI 获取论文元数据的便捷函数
    
    Args:
        doi: DOI 字符串
        timeout: 超时时间（秒）
        
    Returns:
        元数据字典
    """
    scraper = DOIScraper(timeout=timeout)
    return await scraper.fetch_by_doi(doi)