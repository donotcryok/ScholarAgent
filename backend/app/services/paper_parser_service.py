"""
论文元数据自动解析引擎
结合 SerpApi/Semantic Scholar + GLM-5 实现论文信息自动提取
支持多种输入格式：标题、DOI、arXiv ID、URL

v4.2 更新：
- 集成 DOI 直连 HTML 元数据提取引擎
- 集成 CCF/CORE 本地评级字典双重校验
- 数据融合策略：DOI 元数据 > LLM > 普通爬虫
"""
import json
import re
from typing import Optional, Dict, Any, List, Tuple
from loguru import logger
from sqlalchemy.orm import Session

from app.models.models import SystemSettings
from app.scraper.google_scholar import GoogleScholarScraper
from app.scraper.semantic_scholar import SemanticScholarScraper
from app.scraper.doi_scraper import DOIScraper, fetch_metadata_by_doi
from app.services.llm_service import LLMAgentService
from app.services.ranking_service import verify_ranks, get_ranking_service


class InputType:
    """输入类型枚举"""
    TITLE = "title"
    DOI = "doi"
    ARXIV = "arxiv"
    URL = "url"
    SEMANTIC_SCHOLAR_URL = "semantic_scholar_url"
    ARXIV_URL = "arxiv_url"


class PaperParserService:
    """论文元数据自动解析服务"""
    
    def __init__(self, db: Session = None):
        self.db = db
        self._init_api_keys()
    
    def _init_api_keys(self):
        """初始化 API Keys"""
        # 从数据库获取设置，如果没有则使用环境变量
        self.serpapi_key = self._get_setting("SERPAPI_KEY")
        self.glm_api_key = self._get_setting("GLM_API_KEY")
        self.glm_base_url = self._get_setting("GLM_BASE_URL") or "https://aihub.arcsysu.cn/v1"
        self.glm_model = self._get_setting("GLM_MODEL") or "glm-5"
        self.semantic_scholar_key = self._get_setting("SEMANTIC_SCHOLAR_KEY")
    
    def _get_setting(self, key: str) -> Optional[str]:
        """从数据库或环境变量获取设置"""
        if self.db:
            setting = self.db.query(SystemSettings).filter(
                SystemSettings.setting_key == key
            ).first()
            if setting and setting.setting_value:
                return setting.setting_value
        
        # 回退到环境变量
        from app.config import settings
        return getattr(settings, key, None)
    
    def detect_input_type(self, query: str) -> Tuple[str, str]:
        """
        检测输入类型并返回 (类型, 规范化值)
        
        支持格式：
        - DOI: 10.xxxx/xxx 或 https://doi.org/10.xxxx/xxx
        - arXiv ID: arXiv:xxxx.xxxxx 或 https://arxiv.org/abs/xxxx.xxxxx
        - Semantic Scholar URL: https://www.semanticscholar.org/paper/xxx
        - URL: 任意论文 URL
        - 标题: 普通文本
        """
        query = query.strip()
        
        # DOI 检测 - 支持多种格式
        # 格式1: 10.xxxx/xxx
        doi_pattern1 = r'^10\.\d{4,}/.+$'
        # 格式2: https://doi.org/10.xxxx/xxx
        doi_pattern2 = r'^https?://doi\.org/(10\.\d{4,}/.+)$'
        # 格式3: dx.doi.org
        doi_pattern3 = r'^https?://dx\.doi\.org/(10\.\d{4,}/.+)$'
        
        doi_match = re.match(doi_pattern2, query) or re.match(doi_pattern3, query)
        if doi_match:
            return (InputType.DOI, doi_match.group(1))
        if re.match(doi_pattern1, query):
            return (InputType.DOI, query)
        
        # arXiv 检测
        # 格式1: arXiv:xxxx.xxxxx
        arxiv_pattern1 = r'^arXiv[:\s](\d{4}\.\d{4,5})$'
        # 格式2: https://arxiv.org/abs/xxxx.xxxxx
        arxiv_pattern2 = r'^https?://arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:\.pdf)?$'
        # 格式3: 老格式 arXiv:subject/xxxxxxx
        arxiv_pattern3 = r'^arXiv[:\s]([a-z-]+/\d+)$'
        arxiv_pattern4 = r'^https?://arxiv\.org/(?:abs|pdf)/([a-z-]+/\d+)(?:\.pdf)?$'
        
        arxiv_match = (re.match(arxiv_pattern1, query, re.IGNORECASE) or
                       re.match(arxiv_pattern2, query) or
                       re.match(arxiv_pattern3, query, re.IGNORECASE) or
                       re.match(arxiv_pattern4, query))
        if arxiv_match:
            return (InputType.ARXIV, arxiv_match.group(1))
        
        # Semantic Scholar URL 检测
        s2_pattern = r'^https?://www\.semanticscholar\.org/paper/([a-f0-9]{40})'
        s2_match = re.match(s2_pattern, query)
        if s2_match:
            return (InputType.SEMANTIC_SCHOLAR_URL, s2_match.group(1))
        
        # 通用 URL 检测
        url_pattern = r'^https?://.+\.[a-z]{2,}/.+'
        if re.match(url_pattern, query, re.IGNORECASE):
            return (InputType.URL, query)
        
        # 默认为标题
        return (InputType.TITLE, query)
    
    async def search_paper_by_doi(self, doi: str) -> Optional[Dict[str, Any]]:
        """通过 DOI 搜索论文"""
        logger.info(f"[PaperParser] 通过 DOI 搜索: {doi}")
        
        try:
            semantic_scholar = SemanticScholarScraper(api_key=self.semantic_scholar_key)
            # Semantic Scholar 支持 DOI 查询
            results = await semantic_scholar.search_papers(doi, max_results=1)
            
            if results:
                return {
                    "source": "semantic_scholar_doi",
                    "title": results[0].get("title"),
                    "year": results[0].get("year"),
                    "abstract": results[0].get("abstract"),
                    "venue": results[0].get("venue"),
                    "authors": results[0].get("authors", []),
                    "citation_count": results[0].get("citationCount", 0),
                    "paper_id": results[0].get("paperId"),
                    "doi": doi,
                }
        except Exception as e:
            logger.warning(f"[PaperParser] DOI 搜索失败: {e}")
        
        return None
    
    async def search_paper_by_arxiv(self, arxiv_id: str) -> Optional[Dict[str, Any]]:
        """通过 arXiv ID 搜索论文"""
        logger.info(f"[PaperParser] 通过 arXiv ID 搜索: {arxiv_id}")
        
        # arXiv URL
        arxiv_url = f"https://arxiv.org/abs/{arxiv_id}"
        
        try:
            semantic_scholar = SemanticScholarScraper(api_key=self.semantic_scholar_key)
            # 尝试用 arXiv ID 搜索
            results = await semantic_scholar.search_papers(f"arXiv:{arxiv_id}", max_results=3)
            
            if results:
                # 找包含 arXiv ID 的结果
                for result in results:
                    external_ids = result.get("externalIds", {}) or {}
                    if external_ids.get("ArXiv") == arxiv_id:
                        return {
                            "source": "semantic_scholar_arxiv",
                            "title": result.get("title"),
                            "year": result.get("year"),
                            "abstract": result.get("abstract"),
                            "venue": result.get("venue"),
                            "authors": result.get("authors", []),
                            "citation_count": result.get("citationCount", 0),
                            "paper_id": result.get("paperId"),
                            "arxiv_id": arxiv_id,
                            "url": arxiv_url,
                        }
                
                # 没找到精确匹配，返回第一个
                best = results[0]
                return {
                    "source": "semantic_scholar_arxiv",
                    "title": best.get("title"),
                    "year": best.get("year"),
                    "abstract": best.get("abstract"),
                    "venue": best.get("venue"),
                    "authors": best.get("authors", []),
                    "citation_count": best.get("citationCount", 0),
                    "paper_id": best.get("paperId"),
                    "arxiv_id": arxiv_id,
                    "url": arxiv_url,
                }
        except Exception as e:
            logger.warning(f"[PaperParser] arXiv 搜索失败: {e}")
        
        return None
    
    async def search_paper_by_s2_id(self, s2_id: str) -> Optional[Dict[str, Any]]:
        """通过 Semantic Scholar Paper ID 搜索论文"""
        logger.info(f"[PaperParser] 通过 S2 ID 搜索: {s2_id}")
        
        try:
            semantic_scholar = SemanticScholarScraper(api_key=self.semantic_scholar_key)
            # 直接通过 ID 获取论文信息
            paper = await semantic_scholar.get_paper_by_id(s2_id)
            
            if paper:
                return {
                    "source": "semantic_scholar_id",
                    "title": paper.get("title"),
                    "year": paper.get("year"),
                    "abstract": paper.get("abstract"),
                    "venue": paper.get("venue"),
                    "authors": paper.get("authors", []),
                    "citation_count": paper.get("citationCount", 0),
                    "paper_id": s2_id,
                    "doi": paper.get("externalIds", {}).get("DOI"),
                }
        except Exception as e:
            logger.warning(f"[PaperParser] S2 ID 搜索失败: {e}")
        
        return None
    
    async def search_paper_by_title(self, title: str) -> Optional[Dict[str, Any]]:
        """
        通过标题搜索论文，获取基础信息
        优先使用 Semantic Scholar（免费），回退到 SerpApi
        """
        # 先尝试 Semantic Scholar（免费）
        try:
            semantic_scholar = SemanticScholarScraper(
                api_key=self.semantic_scholar_key
            )
            results = await semantic_scholar.search_papers(title, max_results=5)
            
            if results:
                # 找最匹配的结果
                best_match = self._find_best_match(title, results)
                if best_match:
                    logger.info(f"[PaperParser] Semantic Scholar 找到论文: {best_match.get('title', '')[:50]}")
                    return {
                        "source": "semantic_scholar",
                        "title": best_match.get("title"),
                        "year": best_match.get("year"),
                        "abstract": best_match.get("abstract"),
                        "venue": best_match.get("venue"),
                        "authors": best_match.get("authors", []),
                        "citation_count": best_match.get("citationCount", 0),
                        "paper_id": best_match.get("paperId"),
                        "url": best_match.get("url"),
                        "doi": best_match.get("externalIds", {}).get("DOI"),
                    }
        except Exception as e:
            logger.warning(f"[PaperParser] Semantic Scholar 搜索失败: {e}")
        
        # 回退到 SerpApi
        if self.serpapi_key:
            try:
                google_scholar = GoogleScholarScraper(api_key=self.serpapi_key)
                results = await google_scholar.search_papers(title, max_results=5)
                
                if results:
                    best_match = self._find_best_match(title, results)
                    if best_match:
                        logger.info(f"[PaperParser] SerpApi 找到论文: {best_match.get('title', '')[:50]}")
                        return {
                            "source": "serpapi",
                            "title": best_match.get("title"),
                            "year": best_match.get("year"),
                            "abstract": best_match.get("snippet"),
                            "venue": best_match.get("venue"),
                            "authors": best_match.get("authors", []),
                            "citation_count": best_match.get("cited_by", 0),
                            "url": best_match.get("link"),
                            "doi": best_match.get("doi"),
                        }
            except Exception as e:
                logger.warning(f"[PaperParser] SerpApi 搜索失败: {e}")
        
        logger.warning(f"[PaperParser] 未找到论文: {title[:50]}")
        return None
    
    def _find_best_match(self, query: str, results: List[Dict]) -> Optional[Dict]:
        """找到最匹配的结果"""
        if not results:
            return None
        
        query_lower = query.lower().strip()
        
        # 精确匹配
        for result in results:
            title = result.get("title", "").lower().strip()
            if title == query_lower:
                return result
        
        # 包含匹配
        for result in results:
            title = result.get("title", "").lower().strip()
            if query_lower in title or title in query_lower:
                return result
        
        # 返回第一个结果
        return results[0]
    
    async def extract_metadata_with_llm(
        self, 
        paper_info: Dict[str, Any],
        original_title: str
    ) -> Dict[str, Any]:
        """
        使用 LLM 提取和补全论文元数据
        """
        if not self.glm_api_key:
            logger.warning("[PaperParser] GLM API Key 未配置，返回原始数据")
            return self._build_basic_metadata(paper_info, original_title)
        
        try:
            llm_service = LLMAgentService(
                api_key=self.glm_api_key,
                base_url=self.glm_base_url,
                model=self.glm_model
            )
            
            # 构建 prompt
            prompt = self._build_extraction_prompt(paper_info, original_title)
            
            # 调用 LLM
            response = await llm_service.client.chat.completions.create(
                model=llm_service.model,
                messages=[
                    {
                        "role": "system",
                        "content": """你是一个学术论文元数据提取专家。你的任务是从给定的论文信息中提取并补全结构化的元数据。

你需要返回一个 JSON 对象，包含以下字段：
1. title: 论文标题（完整、准确）
2. year: 发表年份（整数）
3. venue: 发表会议/期刊全称（不要缩写）
4. authors: 作者列表（对象数组，每个对象包含 name, is_first_author, is_corresponding_author）
   - name: 作者姓名（字符串）
   - is_first_author: 是否为第一作者（布尔值，通常作者列表第一位是第一作者）
   - is_corresponding_author: 是否为通讯作者（布尔值，通常是最后一位作者或带有星号/邮箱标识）
5. abstract: 摘要（如果有的话）
6. ccf_rank: CCF 评级（A/B/C，如果无法确定请填 null，不要填"未识别"）
7. core_rank: CORE 评级（A*/A/B/C，如果无法确定请填 null，不要填"未识别"）
8. research_fields: 研究领域标签（字符串数组，如 ["机器学习", "自然语言处理"]）
9. confidence: 评级置信度（0-100 的整数）

【重要】作者身份识别规则：
- 第一作者：作者列表中的第一位，is_first_author = true
- 通讯作者：通常是最后一位作者，或论文中标注有星号(*)、邮箱的作者，is_corresponding_author = true
- 一位作者可以同时是第一作者和通讯作者（这种情况较少见）

【重要】评级规则：
- 如果无法确定 CCF/CORE 评级，必须返回 null，绝对不要返回"未识别"、"Unknown"等字符串！
- 请仔细识别计算机领域的知名会议，不要漏判。

CCF 评级参考（计算机领域常见会议）：
- CCF A 类：NeurIPS, ICML, ICLR, ACL, EMNLP, CVPR, ICCV, SIGMOD, VLDB, OSDI, SOSP, PLDI, FOCS, STOC 等
- CCF B 类：AAAI, IJCAI, COLING, EACL, ECCV, ICDE, ICCAD, DAC, ASPLOS, ISCA, MICRO, HPCA, SIGGRAPH 等
- CCF C 类：CIKM, WSDM, ECML-PKDD, ICDM, PAKDD 等

请只返回 JSON，不要有其他文字。"""
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=800
            )
            
            content = response.choices[0].message.content
            metadata = llm_service._extract_json_from_response(content)
            
            if metadata:
                logger.info(f"[PaperParser] LLM 提取成功: {metadata.get('title', '')[:50]}")
                return self._merge_metadata(paper_info, metadata, original_title)
            
        except Exception as e:
            logger.error(f"[PaperParser] LLM 提取失败: {e}")
        
        return self._build_basic_metadata(paper_info, original_title)
    
    def _build_extraction_prompt(
        self, 
        paper_info: Dict[str, Any], 
        original_title: str
    ) -> str:
        """构建 LLM 提取 prompt"""
        info_parts = [
            f"用户输入的论文标题: {original_title}",
        ]
        
        if paper_info.get("title"):
            info_parts.append(f"搜索到的标题: {paper_info['title']}")
        if paper_info.get("year"):
            info_parts.append(f"年份: {paper_info['year']}")
        if paper_info.get("venue"):
            info_parts.append(f"发表场所: {paper_info['venue']}")
        if paper_info.get("authors"):
            authors_str = ", ".join(paper_info["authors"][:10])
            info_parts.append(f"作者: {authors_str}")
        if paper_info.get("abstract"):
            # 截取摘要前500字符
            abstract = paper_info["abstract"][:500]
            info_parts.append(f"摘要: {abstract}")
        if paper_info.get("citation_count"):
            info_parts.append(f"引用数: {paper_info['citation_count']}")
        
        return "\n".join(info_parts) + "\n\n请提取并补全论文元数据（JSON格式）："
    
    def _build_basic_metadata(
        self, 
        paper_info: Dict[str, Any], 
        original_title: str
    ) -> Dict[str, Any]:
        """构建基础元数据（无 LLM 时使用）"""
        return {
            "title": paper_info.get("title") or original_title,
            "year": paper_info.get("year"),
            "venue": paper_info.get("venue"),
            "authors": paper_info.get("authors", []),
            "abstract": paper_info.get("abstract"),
            "doi": paper_info.get("doi"),
            "ccf_rank": None,
            "core_rank": None,
            "research_fields": [],
            "confidence": 0,
            "source": paper_info.get("source"),
            "citation_count": paper_info.get("citation_count", 0),
        }
    
    def _merge_metadata(
        self,
        paper_info: Dict[str, Any],
        llm_metadata: Dict[str, Any],
        original_title: str,
        doi_metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        合并原始数据、LLM 提取数据和 DOI 元数据
        
        数据优先级：DOI 元数据 > LLM 提取 > 原始爬虫数据
        
        Args:
            paper_info: 原始爬虫数据
            llm_metadata: LLM 提取的元数据
            original_title: 原始标题
            doi_metadata: DOI 直连提取的元数据（最高优先级）
        """
        doi_meta = doi_metadata or {}
        
        # 合并标题：DOI > LLM > 爬虫 > 原始
        title = (
            doi_meta.get("title") or
            llm_metadata.get("title") or
            paper_info.get("title") or
            original_title
        )
        
        # 合并年份
        year = (
            doi_meta.get("year") or
            llm_metadata.get("year") or
            paper_info.get("year")
        )
        
        # 合并期刊/会议
        venue = (
            doi_meta.get("venue") or
            llm_metadata.get("venue") or
            paper_info.get("venue")
        )
        
        # 合并作者列表
        authors = (
            doi_meta.get("authors") or
            llm_metadata.get("authors") or
            paper_info.get("authors", [])
        )
        
        # 合并摘要
        abstract = (
            doi_meta.get("abstract") or
            llm_metadata.get("abstract") or
            paper_info.get("abstract")
        )
        
        # 合并 DOI
        doi = doi_meta.get("doi") or paper_info.get("doi")
        
        # CCF/CORE 评级 - 使用本地字典双重校验
        ccf_rank = llm_metadata.get("ccf_rank")
        core_rank = llm_metadata.get("core_rank")
        
        # 如果 LLM 未识别或识别失败，使用本地字典校验
        if venue:
            ccf_rank, core_rank = verify_ranks(venue, ccf_rank, core_rank)
        
        # 计算置信度
        confidence = llm_metadata.get("confidence", 50)
        if doi_meta:
            # 有 DOI 元数据时提高置信度
            confidence = min(100, confidence + 30)
        
        return {
            "title": title,
            "year": year,
            "venue": venue,
            "authors": authors,
            "abstract": abstract,
            "doi": doi,
            "ccf_rank": ccf_rank,
            "core_rank": core_rank,
            "research_fields": llm_metadata.get("research_fields", []),
            "confidence": confidence,
            "source": paper_info.get("source"),
            "citation_count": paper_info.get("citation_count", 0),
            "paper_id": paper_info.get("paper_id"),
            "url": doi_meta.get("pdf_url") or paper_info.get("url"),
            "publisher": doi_meta.get("publisher"),
            "keywords": doi_meta.get("keywords", []),
        }
    
    async def parse_paper(self, query: str) -> Dict[str, Any]:
        """
        完整的论文解析流程
        支持多种输入格式：标题、DOI、arXiv ID、URL
        
        v4.2 更新：
        - DOI 输入时优先使用 DOI 直连抓取官方元数据
        - 所有输入都会进行 CCF/CORE 本地字典校验
        
        Args:
            query: 论文标题、DOI、arXiv ID 或 URL
            
        Returns:
            解析结果字典
        """
        logger.info(f"[PaperParser] 开始解析: {query[:80] if len(query) > 80 else query}")
        
        # Step 1: 检测输入类型
        input_type, normalized_value = self.detect_input_type(query)
        logger.info(f"[PaperParser] 检测到输入类型: {input_type}")
        
        # Step 2: DOI 直连抓取（仅当输入为 DOI 时）
        doi_metadata = None
        if input_type == InputType.DOI:
            try:
                logger.info(f"[PaperParser] 尝试 DOI 直连抓取: {normalized_value}")
                doi_result = await fetch_metadata_by_doi(normalized_value, timeout=20)
                if doi_result.get("success") and doi_result.get("data"):
                    doi_metadata = doi_result["data"]
                    logger.info(f"[PaperParser] DOI 直连抓取成功: {doi_metadata.get('title', 'N/A')}")
            except Exception as e:
                logger.warning(f"[PaperParser] DOI 直连抓取失败: {e}")
                # 不影响后续流程，继续使用其他方式
        
        # Step 3: 根据类型搜索论文
        paper_info = None
        
        if input_type == InputType.DOI:
            paper_info = await self.search_paper_by_doi(normalized_value)
        elif input_type == InputType.ARXIV:
            paper_info = await self.search_paper_by_arxiv(normalized_value)
        elif input_type == InputType.SEMANTIC_SCHOLAR_URL:
            paper_info = await self.search_paper_by_s2_id(normalized_value)
        elif input_type == InputType.URL:
            # 对于通用 URL，尝试提取信息后搜索
            paper_info = await self._search_by_url(normalized_value)
        else:
            # 默认按标题搜索
            paper_info = await self.search_paper_by_title(normalized_value)
        
        if not paper_info:
            # 没找到，但如果有 DOI 元数据，仍然可以创建
            if doi_metadata:
                logger.info("[PaperParser] 使用 DOI 直连元数据创建论文")
                # 使用本地字典校验评级
                venue = doi_metadata.get("venue")
                ccf_rank, core_rank = verify_ranks(venue, None, None) if venue else (None, None)
                
                return {
                    "success": True,
                    "message": "论文解析成功（仅 DOI 元数据）",
                    "data": {
                        "title": doi_metadata.get("title", query),
                        "year": doi_metadata.get("year"),
                        "venue": venue,
                        "authors": doi_metadata.get("authors", []),
                        "abstract": doi_metadata.get("abstract"),
                        "doi": doi_metadata.get("doi") or normalized_value,
                        "ccf_rank": ccf_rank,
                        "core_rank": core_rank,
                        "research_fields": [],
                        "confidence": 80,  # DOI 元数据置信度较高
                        "input_type": input_type,
                        "source": "doi_scraper",
                        "url": doi_metadata.get("pdf_url"),
                        "publisher": doi_metadata.get("publisher"),
                    }
                }
            
            # 完全没找到，返回基本信息
            return {
                "success": False,
                "message": f"未找到匹配的论文，请检查{input_type}是否正确",
                "data": {
                    "title": query,
                    "year": None,
                    "venue": None,
                    "authors": [],
                    "abstract": None,
                    "ccf_rank": None,
                    "core_rank": None,
                    "research_fields": [],
                    "confidence": 0,
                    "input_type": input_type,
                }
            }
        
        # Step 4: LLM 提取
        metadata = await self.extract_metadata_with_llm(paper_info, query)
        
        # Step 5: 合并元数据（DOI > LLM > 爬虫）
        final_metadata = self._merge_metadata(
            paper_info,
            metadata,
            query,
            doi_metadata
        )
        final_metadata["input_type"] = input_type
        
        return {
            "success": True,
            "message": "论文解析成功",
            "data": final_metadata
        }
    
    async def _search_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        从 URL 中提取信息并搜索论文
        支持从 URL 中提取 DOI、arXiv ID 等
        """
        logger.info(f"[PaperParser] 从 URL 提取信息: {url}")
        
        # 尝试从 URL 中提取 DOI
        doi_patterns = [
            r'doi\.org/(10\.\d{4,}/[^\s&]+)',
            r'doi[:/](10\.\d{4,}/[^\s&]+)',
        ]
        for pattern in doi_patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                doi = match.group(1).rstrip('.')
                return await self.search_paper_by_doi(doi)
        
        # 尝试从 URL 中提取 arXiv ID
        arxiv_patterns = [
            r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})',
            r'arxiv\.org/(?:abs|pdf)/([a-z-]+/\d+)',
        ]
        for pattern in arxiv_patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                arxiv_id = match.group(1)
                return await self.search_paper_by_arxiv(arxiv_id)
        
        # 无法提取，尝试用 URL 作为关键词搜索
        return await self.search_paper_by_title(url)
    
    async def search_with_candidates(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """
        搜索论文并返回候选列表供用户确认
        
        Args:
            query: 搜索关键词（标题、DOI、arXiv ID 等）
            max_results: 最大返回结果数
            
        Returns:
            包含候选列表的字典
        """
        logger.info(f"[PaperParser] 搜索候选: {query[:50]}")
        
        input_type, normalized_value = self.detect_input_type(query)
        
        candidates = []
        
        try:
            semantic_scholar = SemanticScholarScraper(api_key=self.semantic_scholar_key)
            results = await semantic_scholar.search_papers(normalized_value, max_results=max_results)
            
            for result in results:
                # 规范化作者格式
                authors = []
                for author in result.get("authors", []):
                    if isinstance(author, dict):
                        authors.append({"name": author.get("name", "")})
                    elif isinstance(author, str):
                        authors.append({"name": author})
                
                candidates.append({
                    "title": result.get("title", ""),
                    "year": result.get("year"),
                    "venue": result.get("venue", ""),
                    "authors": authors,
                    "citation_count": result.get("citation_count", 0),
                    "paper_id": result.get("paper_id"),
                    "source": "semantic_scholar",
                })
        except Exception as e:
            logger.warning(f"[PaperParser] 搜索候选失败: {e}")
        
        return {
            "success": len(candidates) > 0,
            "message": f"找到 {len(candidates)} 个候选结果" if candidates else "未找到匹配结果",
            "data": {
                "query": query,
                "input_type": input_type,
                "candidates": candidates,
            }
        }


# 便捷函数
async def parse_paper_from_title(title: str, db: Session = None) -> Dict[str, Any]:
    """从标题解析论文元数据（兼容旧接口）"""
    service = PaperParserService(db)
    return await service.parse_paper(title)


async def search_paper_candidates(query: str, db: Session = None, max_results: int = 5) -> Dict[str, Any]:
    """搜索论文候选列表"""
    service = PaperParserService(db)
    return await service.search_with_candidates(query, max_results)