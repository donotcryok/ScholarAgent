"""
论文元数据自动解析引擎
结合 SerpApi/Semantic Scholar + GLM-5 实现论文信息自动提取
支持多种输入格式：标题、DOI、arXiv ID、URL

v4.3 更新：
- 集成 DOI 直连 HTML 元数据提取引擎
- 集成 CCF/CORE 本地评级字典双重校验
- 数据融合策略：DOI 元数据 > LLM > 普通爬虫
- DBLP 静默纠错：当 venue 无效或 CCF 匹配失败时自动查询 DBLP
"""
import json
import re
from typing import Optional, Dict, Any, List, Tuple
from loguru import logger
from sqlalchemy.orm import Session
from openai import AuthenticationError, RateLimitError, APIConnectionError, APIStatusError

from app.models.models import SystemSettings
from app.scraper.google_scholar import GoogleScholarScraper
from app.scraper.semantic_scholar import SemanticScholarScraper, SemanticScholarRateLimitError
from app.scraper.doi_scraper import DOIScraper, fetch_metadata_by_doi
from app.scraper.dblp_scraper import DBLPScraper, get_venue_from_dblp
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
        """
        从数据库或环境变量获取设置
        
        ⚠️ 重要：对于敏感的 API Key，优先使用环境变量！
        数据库中的设置可能是旧值，会导致 401 错误。
        """
        from app.config import settings as env_settings
        
        # 🚨 API Keys 优先从环境变量读取，避免数据库旧值覆盖
        API_KEY_FIELDS = {"GLM_API_KEY", "SERPAPI_KEY", "SEMANTIC_SCHOLAR_KEY"}
        
        if key in API_KEY_FIELDS:
            # 优先使用环境变量
            env_value = getattr(env_settings, key, None)
            if env_value:
                return env_value
            # 环境变量没有才查数据库
            if self.db:
                setting = self.db.query(SystemSettings).filter(
                    SystemSettings.setting_key == key
                ).first()
                if setting and setting.setting_value:
                    return setting.setting_value
            return None
        
        # 其他设置：数据库优先
        if self.db:
            setting = self.db.query(SystemSettings).filter(
                SystemSettings.setting_key == key
            ).first()
            if setting and setting.setting_value:
                return setting.setting_value
        
        # 回退到环境变量
        return getattr(env_settings, key, None)
    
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
        
        v5.0.1 更新：Fail-Fast 极速降级机制
        - Semantic Scholar 429/403 时立即降级到 SerpApi
        - 零重试等待，无阻塞切换
        """
        # 先尝试 Semantic Scholar（免费）
        should_fallback = False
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
        except SemanticScholarRateLimitError as e:
            # 🚨 Fail-Fast: 429/403 立即降级，不重试！
            logger.warning(f"[PaperParser] ⚡ Semantic Scholar 速率限制，立即降级到 SerpApi: {e}")
            should_fallback = True
        except Exception as e:
            logger.warning(f"[PaperParser] Semantic Scholar 搜索失败: {e}")
            should_fallback = True
        
        # 回退到 SerpApi（立即降级或普通失败）
        if should_fallback and self.serpapi_key:
            try:
                logger.info(f"[PaperParser] 🔄 降级到 SerpApi 搜索...")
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
            
        except AuthenticationError as e:
            # 🚨 致命错误：API Key 无效或已过期
            logger.error("=" * 60)
            logger.error("🚨 [致命错误] LLM API Key 无效或已过期！")
            logger.error(f"   错误详情: {e}")
            logger.error("   请检查 .env 文件中的 GLM_API_KEY 配置")
            logger.error("=" * 60)
            # 安全降级：移交给本地字典
            logger.warning("[PaperParser] 降级到本地字典匹配...")
            
        except RateLimitError as e:
            # ⚠️ 配额耗尽
            logger.error("=" * 60)
            logger.error("⚠️ [配额警告] LLM API 配额已耗尽！")
            logger.error(f"   错误详情: {e}")
            logger.error("=" * 60)
            logger.warning("[PaperParser] 降级到本地字典匹配...")
            
        except APIConnectionError as e:
            # 🔌 网络连接失败
            logger.error(f"[PaperParser] LLM API 连接失败: {e}")
            logger.warning("[PaperParser] 降级到本地字典匹配...")
            
        except APIStatusError as e:
            # 其他 API 状态错误 (如 500, 502, 503)
            logger.error(f"[PaperParser] LLM API 状态错误 ({e.status_code}): {e}")
            logger.warning("[PaperParser] 降级到本地字典匹配...")
            
        except Exception as e:
            logger.error(f"[PaperParser] LLM 提取失败: {e}")
            logger.warning("[PaperParser] 降级到本地字典匹配...")
        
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
            # 安全处理 authors 字段 - 可能是 dict 列表或字符串列表
            raw_authors = paper_info["authors"]
            if isinstance(raw_authors, list):
                author_names = []
                for a in raw_authors[:10]:
                    if isinstance(a, dict):
                        author_names.append(a.get("name", ""))
                    elif isinstance(a, str):
                        author_names.append(a)
                authors_str = ", ".join([a for a in author_names if a])
                if authors_str:
                    info_parts.append(f"作者: {authors_str}")
            elif isinstance(raw_authors, str):
                info_parts.append(f"作者: {raw_authors}")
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
        venue = paper_info.get("venue")
        if venue:
            venue = self._purify_venue(venue)
        
        # 防弹处理 authors - 确保返回统一格式
        authors_raw = paper_info.get("authors", [])
        authors = self._normalize_authors(authors_raw)
        
        return {
            "title": paper_info.get("title") or original_title,
            "year": paper_info.get("year"),
            "venue": venue,
            "authors": authors,
            "abstract": paper_info.get("abstract"),
            "doi": paper_info.get("doi"),
            "ccf_rank": None,
            "core_rank": None,
            "research_fields": [],
            "confidence": 0,
            "source": paper_info.get("source"),
            "citation_count": paper_info.get("citation_count", 0),
        }
    
    def _clean_dblp_author_name(self, name: str) -> str:
        """
        清洗 DBLP 作者名，去除 DBLP 唯一标识符
        
        DBLP 格式: "Xiaotian Dai 0001" -> "Xiaotian Dai"
        这里的 0001 是 DBLP 的作者唯一标识符，用于区分同名作者
        """
        if not name:
            return name
        
        import re
        # 去除末尾的 4 位数字（DBLP ID）
        cleaned = re.sub(r'\s+\d{4}$', '', name.strip())
        return cleaned.strip()
    
    def _normalize_authors(self, authors_raw: Any, corresponding_author_name: str = None) -> List[Dict[str, Any]]:
        """
        防弹的作者列表规范化 - V7.2 升级：三层漏斗逻辑
        
        【第一作者识别规则】
        - 绝对物理锁定：数组第一位 (index == 0) 就是一作
        
        【通讯作者识别规则 - 三层漏斗】
        1. 如果提供了 corresponding_author_name，尝试匹配
        2. 如果只有一个作者，他既是第一作者也是通讯作者
        3. CS 领域降级潜规则：最后一位作者 (index == len - 1) 标记为通讯作者
        
        处理各种可能的输入格式：
        - List[Dict]: [{"name": "xxx", ...}, ...]
        - List[str]: ["Author A", "Author B"]
        - str: "Author A, Author B" 或 "Author A; Author B"
        - None 或其他: 返回空列表
        
        Returns:
            统一格式: [{"name": "xxx", "is_first_author": bool, "is_corresponding_author": bool}, ...]
        """
        authors = []
        
        if not authors_raw:
            return authors
        
        if isinstance(authors_raw, list):
            for idx, a in enumerate(authors_raw):
                if isinstance(a, dict):
                    # 已经是字典格式
                    name = a.get("name", "")
                    if name and isinstance(name, str):
                        # 清洗 DBLP ID
                        clean_name = self._clean_dblp_author_name(name)
                        authors.append({
                            "name": clean_name,
                            "is_first_author": idx == 0,  # 绝对物理规则
                            "is_corresponding_author": False  # 先置为 False，后面统一处理
                        })
                elif isinstance(a, str) and a.strip():
                    # 字符串格式 - 清洗 DBLP ID
                    clean_name = self._clean_dblp_author_name(a)
                    authors.append({
                        "name": clean_name,
                        "is_first_author": idx == 0,  # 绝对物理规则
                        "is_corresponding_author": False
                    })
        
        elif isinstance(authors_raw, str) and authors_raw.strip():
            # 逗号或分号分隔的字符串
            import re
            names = re.split(r'[,;]', authors_raw)
            for idx, name in enumerate(names):
                name = name.strip()
                if name:
                    # 清洗 DBLP ID
                    clean_name = self._clean_dblp_author_name(name)
                    authors.append({
                        "name": clean_name,
                        "is_first_author": idx == 0,  # 绝对物理规则
                        "is_corresponding_author": False
                    })
        
        # ========== 三层漏斗：通讯作者识别 ==========
        if not authors:
            return authors
        
        # 第一层：如果有 PDF 提取的通讯作者名字，尝试匹配
        if corresponding_author_name:
            corresponding_author_name = corresponding_author_name.strip().lower()
            for author in authors:
                if author["name"].strip().lower() == corresponding_author_name:
                    author["is_corresponding_author"] = True
                    logger.info(f"[PaperParser] ✅ PDF 首页提取通讯作者: {author['name']}")
                    return authors
            # 模糊匹配（处理缩写）
            for author in authors:
                if self._names_match(author["name"], corresponding_author_name):
                    author["is_corresponding_author"] = True
                    logger.info(f"[PaperParser] ✅ PDF 首页提取通讯作者(模糊匹配): {author['name']}")
                    return authors
        
        # 第二层：如果只有一个作者，他既是第一作者也是通讯作者
        if len(authors) == 1:
            authors[0]["is_corresponding_author"] = True
            logger.info(f"[PaperParser] ✅ 单作者论文，自动标记为通讯作者: {authors[0]['name']}")
            return authors
        
        # 第三层：CS 领域降级潜规则 - 最后一位是 PI
        authors[-1]["is_corresponding_author"] = True
        logger.info(f"[PaperParser] ✅ CS 领域降级潜规则，最后一位标记为通讯作者: {authors[-1]['name']}")
        
        return authors
    
    def _purify_venue(self, venue: str) -> str:
        """
        暴力提纯 Venue 字段
        
        清除 SerpApi 返回的垃圾字段，如：
        - "2023•dl.acm.org"
        - "2024•arxiv.org"
        - 带有 URL 的无效 venue
        """
        if not venue:
            return venue
        
        original = venue
        
        # 1. 如果包含 URL 或域名，尝试提取有意义的部分
        if any(domain in venue.lower() for domain in ['.org', '.com', '.edu', 'http', 'www.']):
            # 尝试从 "2023•dl.acm.org" 格式中提取年份后的部分
            if '•' in venue:
                parts = venue.split('•')
                if len(parts) == 2:
                    # 检查是否是 "年份•域名" 格式
                    year_part = parts[0].strip()
                    domain_part = parts[1].strip()
                    
                    # 如果域名部分是已知的出版商域名，尝试推断 venue
                    known_publishers = {
                        'dl.acm.org': 'ACM',
                        'dl.acm.org/citation.cfm': 'ACM',
                        'arxiv.org': 'arXiv',
                        'ieeexplore.ieee.org': 'IEEE',
                        'link.springer.com': 'Springer',
                        'springer.com': 'Springer',
                        'sciencedirect.com': 'Elsevier',
                        'dl.google.com': 'Google Scholar',
                        'scholar.google.com': 'Google Scholar',
                    }
                    
                    for domain_key, publisher in known_publishers.items():
                        if domain_key in domain_part.lower():
                            logger.warning(f"[PaperParser] ⚠️ Venue 提纯: '{original}' -> '{publisher}' (从域名推断)")
                            return publisher
                    
                    # 无法推断，返回空
                    logger.warning(f"[PaperParser] ⚠️ Venue 提纯失败: '{original}' - 无法从域名推断 venue")
                    return ""
            
            # 包含 URL 但不是上述格式，尝试移除 URL 部分
            import re
            # 移除 URL
            venue = re.sub(r'https?://[^\s]+', '', venue)
            venue = re.sub(r'www\.[^\s]+', '', venue)
            venue = venue.strip(' •,;:')
            
            if venue:
                logger.info(f"[PaperParser] Venue 提纯: '{original}' -> '{venue}'")
                return venue
            else:
                logger.warning(f"[PaperParser] ⚠️ Venue 提纯失败: '{original}' - 仅包含 URL")
                return ""
        
        # 2. 移除年份前缀/后缀
        import re
        venue = re.sub(r'^\d{4}\s*[-–—•]\s*', '', venue)  # "2024 - Conference" -> "Conference"
        venue = re.sub(r'\s*[-–—•]\s*\d{4}$', '', venue)  # "Conference - 2024" -> "Conference"
        
        # 3. 移除特殊字符
        venue = venue.strip(' •,;:')
        
        if venue != original:
            logger.info(f"[PaperParser] Venue 提纯: '{original}' -> '{venue}'")
        
        return venue
    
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
        
        # 合并期刊/会议 - 并进行暴力清洗
        venue = (
            doi_meta.get("venue") or
            llm_metadata.get("venue") or
            paper_info.get("venue")
        )
        
        # Venue 暴力提纯 - 清除垃圾字段
        if venue:
            venue = self._purify_venue(venue)
        
        # 合并作者列表 - 使用防弹规范化方法
        authors_raw = (
            doi_meta.get("authors") or
            llm_metadata.get("authors") or
            paper_info.get("authors", [])
        )
        authors = self._normalize_authors(authors_raw)
        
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
        
        v4.3 更新：
        - DOI 输入时优先使用 DOI 直连抓取官方元数据
        - 标题搜索时也会尝试获取 DOI 并直连抓取
        - 所有输入都会进行 CCF/CORE 本地字典校验
        
        Args:
            query: 论文标题、DOI、arXiv ID 或 URL
            
        Returns:
            解析结果字典
        """
        logger.info(f"[PaperParser] 🚀 开始解析: {query[:80] if len(query) > 80 else query}")
        
        # Step 1: 检测输入类型
        input_type, normalized_value = self.detect_input_type(query)
        logger.info(f"[PaperParser] 📝 检测到输入类型: {input_type}")
        
        # Step 2: DOI 直连抓取（当输入为 DOI 时）
        doi_metadata = None
        if input_type == InputType.DOI:
            try:
                logger.info(f"[PaperParser] 🔗 尝试 DOI 直连抓取: {normalized_value}")
                doi_result = await fetch_metadata_by_doi(normalized_value, timeout=20)
                if doi_result.get("success") and doi_result.get("data"):
                    doi_metadata = doi_result["data"]
                    logger.info(f"[PaperParser] ✅ DOI 直连抓取成功: {doi_metadata.get('title', 'N/A')}")
                else:
                    error_detail = doi_result.get("error_detail", doi_result.get("error", "未知错误"))
                    logger.warning(f"[PaperParser] ⚠️ DOI 直连抓取失败: {error_detail}")
            except Exception as e:
                logger.warning(f"[PaperParser] ⚠️ DOI 直连抓取异常: {e}")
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
        
        # Step 3.5: 【新增】如果标题搜索拿到了 DOI，尝试 DOI 直连抓取
        if paper_info and not doi_metadata:
            paper_doi = paper_info.get("doi")
            if paper_doi:
                logger.info(f"[PaperParser] 🔗 从搜索结果获取到 DOI: {paper_doi}，尝试直连抓取")
                try:
                    doi_result = await fetch_metadata_by_doi(paper_doi, timeout=20)
                    if doi_result.get("success") and doi_result.get("data"):
                        doi_metadata = doi_result["data"]
                        logger.info(f"[PaperParser] ✅ DOI 直连抓取成功（从标题搜索）: {doi_metadata.get('title', 'N/A')}")
                    else:
                        error_detail = doi_result.get("error_detail", doi_result.get("error", "未知错误"))
                        logger.warning(f"[PaperParser] ⚠️ [DOIScraper] 校园网直连提取失败，原因: {error_detail}")
                except Exception as e:
                    logger.warning(f"[PaperParser] ⚠️ [DOIScraper] 校园网直连提取失败，原因: {e}")
        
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
        
        # Step 6: DBLP 真理交叉验证引擎
        # 对于计算机领域论文，DBLP 是最权威的数据源
        # 数据融合策略：
        # - Venue/Year/Authors: DBLP 最高优先级（真理级）
        # - Abstract/Citation: 保留 Semantic Scholar/Google Scholar
        paper_title = final_metadata.get("title", query)
        
        logger.info(f"[PaperParser] 🔍 启动 DBLP 交叉验证引擎...")
        try:
            dblp_scraper = DBLPScraper(timeout=15)
            dblp_data = await dblp_scraper.search_paper(paper_title)
            
            if dblp_data:
                logger.info(f"[PaperParser] ✅ DBLP 交叉验证成功!")
                
                # ========== DBLP 真理级字段覆盖 ==========
                
                # 1. Venue - DBLP 最权威
                dblp_venue = dblp_data.get("venue")
                if dblp_venue:
                    original_venue = final_metadata.get("venue", "")
                    if original_venue != dblp_venue:
                        logger.info(f"[PaperParser] 📍 DBLP Venue 覆盖: '{original_venue}' -> '{dblp_venue}'")
                    final_metadata["venue"] = dblp_venue
                    final_metadata["dblp_verified_venue"] = True
                
                # 2. Year - DBLP 最准确
                dblp_year = dblp_data.get("year")
                if dblp_year:
                    try:
                        dblp_year_int = int(dblp_year) if isinstance(dblp_year, str) else dblp_year
                        original_year = final_metadata.get("year")
                        if original_year != dblp_year_int:
                            logger.info(f"[PaperParser] 📅 DBLP Year 覆盖: '{original_year}' -> '{dblp_year_int}'")
                        final_metadata["year"] = dblp_year_int
                        final_metadata["dblp_verified_year"] = True
                    except (ValueError, TypeError):
                        pass
                
                # 3. Authors - DBLP 拼写最标准
                dblp_authors = dblp_data.get("authors", [])
                if dblp_authors and len(dblp_authors) > 0:
                    # 规范化 DBLP 作者数据
                    normalized_dblp_authors = []
                    for author in dblp_authors:
                        if isinstance(author, dict):
                            normalized_dblp_authors.append({
                                "name": author.get("name", ""),
                                "source": "dblp"
                            })
                        elif isinstance(author, str):
                            normalized_dblp_authors.append({
                                "name": author,
                                "source": "dblp"
                            })
                    
                    if normalized_dblp_authors:
                        # 合并作者：DBLP 提供标准拼写，保留原有的角色信息
                        existing_authors = final_metadata.get("authors", [])
                        merged_authors = self._merge_authors_with_dblp(
                            existing_authors,
                            normalized_dblp_authors
                        )
                        final_metadata["authors"] = merged_authors
                        final_metadata["dblp_verified_authors"] = True
                        logger.info(f"[PaperParser] 👥 DBLP 作者验证: {len(normalized_dblp_authors)} 位作者")
                
                # 4. DOI - 如果 DBLP 有而其他源没有
                dblp_doi = dblp_data.get("doi")
                if dblp_doi and not final_metadata.get("doi"):
                    final_metadata["doi"] = dblp_doi
                    logger.info(f"[PaperParser] 🔗 DBLP 补充 DOI: {dblp_doi}")
                
                # 5. 使用 DBLP 的 venue 重新匹配 CCF/CORE
                if dblp_venue:
                    new_ccf, new_core = verify_ranks(dblp_venue, None, None)
                    if new_ccf:
                        final_metadata["ccf_rank"] = new_ccf
                        logger.info(f"[PaperParser] 🎯 DBLP venue 匹配 CCF: {new_ccf}")
                    if new_core:
                        final_metadata["core_rank"] = new_core
                        logger.info(f"[PaperParser] 🎯 DBLP venue 匹配 CORE: {new_core}")
                
                # 标记数据来源
                final_metadata["dblp_cross_validated"] = True
                final_metadata["dblp_key"] = dblp_data.get("key", "")
                
            else:
                logger.info(f"[PaperParser] ⚠️ DBLP 未找到该论文，使用原有数据源")
                final_metadata["dblp_cross_validated"] = False
                
        except Exception as e:
            logger.warning(f"[PaperParser] DBLP 交叉验证失败: {e}")
            final_metadata["dblp_cross_validated"] = False
        
        return {
            "success": True,
            "message": "论文解析成功",
            "data": final_metadata
        }
    
    def _merge_authors_with_dblp(
        self,
        existing_authors: List[Dict[str, Any]],
        dblp_authors: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        合并现有作者数据与 DBLP 作者数据
        
        策略：
        - 使用 DBLP 的标准拼写
        - 保留现有数据的角色信息（一作、通讯）
        - 保留现有数据的机构信息
        """
        if not dblp_authors:
            return existing_authors
        
        if not existing_authors:
            # 没有现有数据，直接使用 DBLP
            return dblp_authors
        
        # 建立名字到现有作者的映射（用于匹配）
        existing_map = {}
        for author in existing_authors:
            name = author.get("name", "").lower().strip()
            if name:
                existing_map[name] = author
        
        merged = []
        for dblp_author in dblp_authors:
            dblp_name = dblp_author.get("name", "")
            dblp_name_lower = dblp_name.lower().strip()
            
            # 尝试匹配现有作者
            matched = False
            for existing_name, existing_author in existing_map.items():
                # 模糊匹配：名字相似度
                if self._names_match(dblp_name_lower, existing_name):
                    merged.append({
                        "name": dblp_name,  # 使用 DBLP 标准拼写
                        "institution": existing_author.get("institution"),
                        "is_first_author": existing_author.get("is_first_author", False),
                        "is_corresponding_author": existing_author.get("is_corresponding_author", False),
                        "is_big_shot": existing_author.get("is_big_shot", False),
                        "honors": existing_author.get("honors", []),
                        "id": existing_author.get("id"),
                        "source": "dblp_merged"
                    })
                    matched = True
                    break
            
            if not matched:
                # 新作者，直接添加
                merged.append({
                    "name": dblp_name,
                    "source": "dblp"
                })
        
        return merged
    
    def _names_match(self, name1: str, name2: str) -> bool:
        """
        判断两个作者名是否匹配
        
        支持缩写匹配：如 "J. Smith" 匹配 "John Smith"
        """
        if not name1 or not name2:
            return False
        
        # 完全匹配
        if name1 == name2:
            return True
        
        # 移除多余空格
        name1 = " ".join(name1.split())
        name2 = " ".join(name2.split())
        
        # 分割名字部分
        parts1 = name1.split()
        parts2 = name2.split()
        
        if not parts1 or not parts2:
            return False
        
        # 检查姓氏是否相同（假设姓氏在最后）
        if parts1[-1].lower() == parts2[-1].lower():
            return True
        
        # 检查首字母缩写匹配
        # 如 "J. Smith" 匹配 "John Smith"
        initials1 = "".join(p[0].lower() for p in parts1 if p)
        initials2 = "".join(p[0].lower() for p in parts2 if p)
        
        if initials1 and initials2:
            if initials1 == initials2:
                return True
            # 一个是另一个的前缀
            if initials1.startswith(initials2) or initials2.startswith(initials1):
                return True
        
        return False
    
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