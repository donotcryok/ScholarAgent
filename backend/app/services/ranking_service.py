"""
CCF/CORE 评级识别服务
提供本地字典匹配和双重校验功能

v4.2 更新：
- 整合 ranking_dict.py 硬编码字典
- 双重校验：JSON 配置 + 硬编码字典
- 支持强制覆盖模式
"""
import json
import re
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from loguru import logger
from difflib import SequenceMatcher

# 导入硬编码字典
from app.utils.ranking_dict import get_ccf_rank, get_core_rank, verify_and_fill_ranks


class RankingService:
    """
    评级识别服务
    
    提供两级校验：
    1. 本地字典精确匹配
    2. 模糊匹配（相似度阈值）
    """
    
    def __init__(self):
        self._rankings_data = None
        self._ccf_flat = {}  # 扁平化的 CCF 字典 {venue: rank}
        self._core_flat = {}  # 扁平化的 CORE 字典 {venue: rank}
        self._aliases = {}  # 别名映射
        self._load_rankings()
    
    def _load_rankings(self):
        """加载评级数据"""
        try:
            rankings_file = Path(__file__).parent.parent / "data" / "rankings.json"
            if not rankings_file.exists():
                logger.warning("[Ranking] 评级字典文件不存在，将使用空字典")
                return
            
            with open(rankings_file, 'r', encoding='utf-8') as f:
                self._rankings_data = json.load(f)
            
            # 扁平化 CCF 字典
            ccf_data = self._rankings_data.get('ccf', {})
            for rank, venues in ccf_data.items():
                for venue in venues:
                    self._ccf_flat[venue.lower()] = rank
                    self._ccf_flat[venue] = rank  # 同时保留原始大小写
            
            # 扁平化 CORE 字典
            core_data = self._rankings_data.get('core', {})
            for rank, venues in core_data.items():
                for venue in venues:
                    self._core_flat[venue.lower()] = rank
                    self._core_flat[venue] = rank
            
            # 加载别名
            self._aliases = self._rankings_data.get('venue_aliases', {})
            
            logger.info(f"[Ranking] 加载完成: CCF {len(self._ccf_flat)} 条, CORE {len(self._core_flat)} 条")
            
        except Exception as e:
            logger.error(f"[Ranking] 加载评级数据失败: {e}")
            self._rankings_data = {}
    
    def normalize_venue(self, venue: str) -> str:
        """
        规范化会议/期刊名称
        
        Args:
            venue: 原始名称
            
        Returns:
            规范化后的名称
        """
        if not venue:
            return ""
        
        # 去除常见前缀
        venue = venue.strip()
        prefixes = [
            "Proceedings of ", "Proc. ", "IEEE ", "ACM ", 
            "International Conference on ", "Int. Conf. ",
            "International Workshop on ", "Int. Workshop ",
            "Journal of ", "J. ", "Transactions on ", "Trans. "
        ]
        for prefix in prefixes:
            if venue.lower().startswith(prefix.lower()):
                venue = venue[len(prefix):]
        
        # 去除年份后缀
        venue = re.sub(r'\s*\d{4}$', '', venue)
        venue = re.sub(r'\s*[\'\']\d{2}$', '', venue)
        
        return venue.strip()
    
    def lookup_ccf(self, venue: str) -> Optional[str]:
        """
        查询 CCF 评级
        
        Args:
            venue: 会议/期刊名称
            
        Returns:
            评级 (A/B/C) 或 None
        """
        if not venue or not self._ccf_flat:
            return None
        
        try:
            # 1. 直接匹配
            if venue in self._ccf_flat:
                return self._ccf_flat[venue]
            
            # 2. 小写匹配
            venue_lower = venue.lower()
            if venue_lower in self._ccf_flat:
                return self._ccf_flat[venue_lower]
            
            # 3. 别名匹配
            if venue_lower in self._aliases:
                canonical = self._aliases[venue_lower]
                if canonical in self._ccf_flat:
                    return self._ccf_flat[canonical]
                if canonical.lower() in self._ccf_flat:
                    return self._ccf_flat[canonical.lower()]
            
            # 4. 规范化后匹配
            normalized = self.normalize_venue(venue)
            if normalized in self._ccf_flat:
                return self._ccf_flat[normalized]
            if normalized.lower() in self._ccf_flat:
                return self._ccf_flat[normalized.lower()]
            
            # 5. 模糊匹配（仅当相似度 > 0.85）
            best_match = None
            best_ratio = 0.85  # 阈值
            for key in self._ccf_flat.keys():
                if isinstance(key, str) and len(key) > 3:
                    ratio = SequenceMatcher(None, venue_lower, key.lower()).ratio()
                    if ratio > best_ratio:
                        best_ratio = ratio
                        best_match = key
            
            if best_match:
                logger.info(f"[Ranking] CCF 模糊匹配: '{venue}' -> '{best_match}' ({best_ratio:.2f})")
                return self._ccf_flat[best_match]
            
            return None
            
        except Exception as e:
            logger.error(f"[Ranking] CCF 查询失败: {e}")
            return None
    
    def lookup_core(self, venue: str) -> Optional[str]:
        """
        查询 CORE 评级
        
        Args:
            venue: 会议/期刊名称
            
        Returns:
            评级 (A*/A/B/C) 或 None
        """
        if not venue or not self._core_flat:
            return None
        
        try:
            # 1. 直接匹配
            if venue in self._core_flat:
                return self._core_flat[venue]
            
            # 2. 小写匹配
            venue_lower = venue.lower()
            if venue_lower in self._core_flat:
                return self._core_flat[venue_lower]
            
            # 3. 别名匹配
            if venue_lower in self._aliases:
                canonical = self._aliases[venue_lower]
                if canonical in self._core_flat:
                    return self._core_flat[canonical]
                if canonical.lower() in self._core_flat:
                    return self._core_flat[canonical.lower()]
            
            # 4. 规范化后匹配
            normalized = self.normalize_venue(venue)
            if normalized in self._core_flat:
                return self._core_flat[normalized]
            if normalized.lower() in self._core_flat:
                return self._core_flat[normalized.lower()]
            
            # 5. 模糊匹配
            best_match = None
            best_ratio = 0.85
            for key in self._core_flat.keys():
                if isinstance(key, str) and len(key) > 3:
                    ratio = SequenceMatcher(None, venue_lower, key.lower()).ratio()
                    if ratio > best_ratio:
                        best_ratio = ratio
                        best_match = key
            
            if best_match:
                logger.info(f"[Ranking] CORE 模糊匹配: '{venue}' -> '{best_match}' ({best_ratio:.2f})")
                return self._core_flat[best_match]
            
            return None
            
        except Exception as e:
            logger.error(f"[Ranking] CORE 查询失败: {e}")
            return None
    
    def lookup_both(self, venue: str) -> Dict[str, Optional[str]]:
        """
        同时查询 CCF 和 CORE 评级
        
        Args:
            venue: 会议/期刊名称
            
        Returns:
            {'ccf_rank': str, 'core_rank': str}
        """
        return {
            'ccf_rank': self.lookup_ccf(venue),
            'core_rank': self.lookup_core(venue)
        }
    
    def verify_and_fill_ranks(
        self, 
        venue: str, 
        ccf_rank: Optional[str] = None, 
        core_rank: Optional[str] = None
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        双重校验并填充评级
        
        如果 LLM 返回的评级为空或可疑，使用本地字典进行校验和填充。
        
        Args:
            venue: 会议/期刊名称
            ccf_rank: LLM 返回的 CCF 评级
            core_rank: LLM 返回的 CORE 评级
            
        Returns:
            (ccf_rank, core_rank) 元组
        """
        if not venue:
            return ccf_rank, core_rank
        
        # 查询本地字典
        local_ranks = self.lookup_both(venue)
        
        # CCF 校验
        final_ccf = ccf_rank
        if not ccf_rank or ccf_rank.lower() in ('unknown', 'none', 'null', '未识别', ''):
            final_ccf = local_ranks['ccf_rank']
            if final_ccf:
                logger.info(f"[Ranking] CCF 本地填充: '{venue}' -> {final_ccf}")
        
        # CORE 校验
        final_core = core_rank
        if not core_rank or core_rank.lower() in ('unknown', 'none', 'null', '未识别', ''):
            final_core = local_ranks['core_rank']
            if final_core:
                logger.info(f"[Ranking] CORE 本地填充: '{venue}' -> {final_core}")
        
        return final_ccf, final_core
    
    def get_rank_display(self, rank: Optional[str], rank_type: str = 'ccf') -> Dict[str, str]:
        """
        获取评级的显示信息
        
        Args:
            rank: 评级值
            rank_type: 'ccf' 或 'core'
            
        Returns:
            {'value': str, 'display': str, 'color': str}
        """
        if not rank:
            return {
                'value': None,
                'display': '未定级',
                'color': 'gray'
            }
        
        rank = rank.upper()
        
        if rank_type == 'ccf':
            colors = {
                'A': 'red',
                'B': 'orange', 
                'C': 'blue'
            }
            return {
                'value': rank,
                'display': f'CCF {rank}',
                'color': colors.get(rank, 'gray')
            }
        else:  # core
            colors = {
                'A*': 'red',
                'A': 'orange',
                'B': 'blue',
                'C': 'green'
            }
            return {
                'value': rank,
                'display': f'CORE {rank}',
                'color': colors.get(rank, 'gray')
            }


# 单例实例
_ranking_service = None


def get_ranking_service() -> RankingService:
    """获取评级服务单例"""
    global _ranking_service
    if _ranking_service is None:
        _ranking_service = RankingService()
    return _ranking_service


# 便捷函数
def lookup_ccf_rank(venue: str) -> Optional[str]:
    """查询 CCF 评级"""
    return get_ranking_service().lookup_ccf(venue)


def lookup_core_rank(venue: str) -> Optional[str]:
    """查询 CORE 评级"""
    return get_ranking_service().lookup_core(venue)


def verify_ranks(venue: str, ccf_rank: Optional[str] = None, core_rank: Optional[str] = None, force_override: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """
    校验并填充评级
    
    双重校验策略：
    1. 首先使用 JSON 配置文件中的数据
    2. 如果未找到，使用硬编码字典
    
    Args:
        venue: 期刊/会议名
        ccf_rank: 现有的 CCF 评级
        core_rank: 现有的 CORE 评级
        force_override: 是否强制覆盖现有评级
        
    Returns:
        (ccf_rank, core_rank) 元组
    """
    if not venue:
        return ccf_rank, core_rank
    
    # Step 1: 使用 JSON 配置校验
    json_ccf, json_core = get_ranking_service().verify_and_fill_ranks(venue, ccf_rank, core_rank)
    
    # Step 2: 如果 JSON 未找到，使用硬编码字典
    if not json_ccf or not json_core:
        dict_ccf, dict_core = verify_and_fill_ranks(venue, ccf_rank, core_rank, force_override)
        
        # 合并结果：优先使用 JSON 结果，其次使用字典结果
        final_ccf = json_ccf or dict_ccf
        final_core = json_core or dict_core
        
        if final_ccf != ccf_rank or final_core != core_rank:
            logger.info(f"[Ranking] 双重校验填充: '{venue}' -> CCF={final_ccf}, CORE={final_core}")
        
        return final_ccf, final_core
    
    return json_ccf, json_core