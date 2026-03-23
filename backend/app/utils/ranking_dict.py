"""
CCF/CORE 评级本地硬编码字典
支持模糊匹配和强制覆盖评级

CCF (中国计算机学会) 推荐国际学术会议和期刊目录
CORE (Computing Research and Education) 评级
"""
from typing import Optional, Tuple, Dict, List
from difflib import SequenceMatcher
import re
from loguru import logger


# ============================================================
# CCF 推荐目录 (计算机科学与技术)
# 数据来源：CCF 官方推荐国际学术会议和期刊目录
# ============================================================

CCF_DICT = {
    # ==================== CCF A 类会议 ====================
    'conferences': {
        'A': [
            # 人工智能
            'AAAI', 'IJCAI', 'NeurIPS', 'ICML', 'ICLR', 'CVPR', 'ICCV', 'ECCV',
            'ACL', 'EMNLP', 'NAACL', 'SIGIR', 'WWW', 'KDD',
            # 软件工程/系统
            'ICSE', 'FSE', 'ASE', 'ISSTA', 'SIGMOD', 'VLDB', 'ICDE', 'PODS',
            'SOSP', 'OSDI', 'ASPLOS', 'PLDI', 'CGO', 'PPoPP', 'SC',
            'SIGCOMM', 'MobiCom', 'INFOCOM', 'NDSS', 'IEEE S&P', 'CCS', 'USENIX Security',
            'SIGGRAPH', 'CHI', 'UIST',
            # 理论
            'STOC', 'FOCS', 'SODA', 'LICS',
        ],
        'B': [
            # 人工智能
            'AAMAS', 'ECML-PKDD', 'COLING', 'EACL', 'AACL', 'Findings of ACL',
            'WSDM', 'CIKM', 'ECIR', 'RecSys', 'ICDM', 'SDM', 'PAKDD',
            'ACCV', 'BMVC', 'WACV', 'DCC', 'ICPR', 'ICASSP',
            # 软件工程/系统
            'MSR', 'ICSME', 'SANER', 'ICPC', 'ICST', 'ESEC/FSE',
            'DASFAA', 'SSDBM', 'EDBT', 'SSDBM',
            'EuroSys', 'ATC', 'FAST', 'SoCC', 'HPDC', 'IPDPS', 'ICPP', 'PACT',
            'SIGMETRICS', 'IMC', 'CoNEXT', 'ICNP', 'MobiSys', 'SenSys', 'SECON',
            'DSN', 'SRP', 'RAID', 'ACSAC',
            'VR', 'TVCG', 'IUI', 'CSCW',
            # 理论
            'ICALP', 'STACS', 'MFCS', 'LICS', 'CSL', 'CONCUR',
        ],
        'C': [
            # 人工智能
            'PRICAI', 'ICTAI', 'IEA/AIE', 'ECAI', 'AI*IA',
            'ECAI', 'PAKDD', 'DaWaK', 'HIS',
            'PCM', 'ICIMCS', 'ICAR', 'ROBIO',
            # 软件工程/系统
            'APSEC', 'EASE', 'ESEM', 'QUATIC',
            'BDA', 'DaWaK',
            'CloudCom', 'UCC', 'GLOBECOM', 'ICC', 'VTC',
            'TrustCom', 'ISC', 'ICICS',
            'CAD/Graphics', 'CGI', 'SGP',
            # 理论
            'COCOON', 'ISAAC', 'FSTTCS', 'TAMC',
        ],
    },
    
    # ==================== CCF A 类期刊 ====================
    'journals': {
        'A': [
            # 人工智能
            'JMLR', 'TPAMI', 'TNNLS', 'TIP', 'TACL', 'CL',
            'TKDE', 'TIST', 'TOIS', 'TITS',
            # 软件工程/系统
            'TSE', 'TSC', 'TSE', 'EMSE', 'IST',
            'TODS', 'VLDBJ', 'TKDE', 'ACM TODS', 'VLDB Journal',
            'TOS', 'TACO', 'TCAS', 'TVLSI', 'TC', 'TPDS', 'TDSC',
            'TON', 'TMC', 'TWC', 'TNSM', 'JSAC', 'TIFS',
            'TOG', 'TVC', 'CGF', 'CG&A',
            'JACM', 'SIAM J. Comput.', 'SICOMP',
        ],
        'B': [
            # 人工智能
            'AI', 'JAIR', 'Machine Learning', 'Neural Computation',
            'PR', 'Pattern Recognition', 'IJPRAI',
            'Computational Linguistics', 'TSLP',
            'IPM', 'Information Processing & Management',
            'TMM', 'TCSVT', 'TASLP',
            # 软件工程/系统
            'JSS', 'JSEP', 'SCP', 'STVR',
            'DKE', 'Information Systems', 'KAIS',
            'JPDC', 'PPL', 'FGCS', 'TCC', 'CCPE',
            'Computer Networks', 'TNSM', 'MONET',
            'Computers & Security', 'JCS',
            'CGF', 'Computer Graphics Forum',
            'Information and Computation', 'JCSS',
        ],
        'C': [
            # 人工智能
            'IJAIT', 'KBS', 'Knowledge-Based Systems',
            'Neurocomputing', 'Neural Networks',
            'IJDAR', 'IET CV',
            'JASIST', 'IPM',
            # 软件工程/系统
            'IET Software', 'JSS', 'SoSyM',
            'DKE', 'Data & Knowledge Engineering',
            'IJHPCA', 'IJHPS', 'J. Grid Computing',
            'IJCS', 'IJNM',
            'JISA', 'Computers & Security',
            'The Visual Computer', 'J. Visualization',
            'Theoretical Computer Science', 'IPL',
        ],
    },
}

# ============================================================
# CORE 评级目录
# 数据来源：CORE Rankings Portal
# ============================================================

CORE_DICT = {
    'A*': [
        # 人工智能
        'AAAI', 'IJCAI', 'NeurIPS', 'ICML', 'ICLR', 'CVPR', 'ICCV', 'ECCV',
        'ACL', 'EMNLP', 'NAACL', 'SIGIR', 'WWW', 'KDD',
        # 软件工程/系统
        'ICSE', 'FSE', 'ASE', 'SIGMOD', 'VLDB', 'ICDE',
        'SOSP', 'OSDI', 'ASPLOS', 'PLDI', 'SC',
        'SIGCOMM', 'MobiCom', 'IEEE S&P', 'CCS', 'USENIX Security',
        'SIGGRAPH', 'CHI',
        # 理论
        'STOC', 'FOCS', 'SODA', 'JACM', 'SIAM J. Comput.',
    ],
    'A': [
        # 人工智能
        'AAMAS', 'ECML-PKDD', 'COLING', 'EACL',
        'WSDM', 'CIKM', 'ECIR', 'ICDM', 'SDM',
        'ACCV', 'BMVC', 'WACV', 'ICPR', 'ICASSP',
        'JMLR', 'TPAMI', 'TNNLS', 'TIP', 'TACL',
        'TKDE', 'TIST', 'TOIS',
        # 软件工程/系统
        'MSR', 'ICSME', 'SANER', 'ICPC', 'ICST',
        'DASFAA', 'EDBT',
        'EuroSys', 'ATC', 'FAST', 'SoCC', 'HPDC', 'IPDPS',
        'SIGMETRICS', 'IMC', 'ICNP', 'MobiSys', 'SenSys',
        'DSN', 'RAID',
        'TSE', 'TSC', 'TODS', 'VLDBJ', 'TON', 'TMC', 'TIFS',
        'TOG', 'TVC',
        # 理论
        'ICALP', 'LICS', 'Information and Computation', 'JCSS',
    ],
    'B': [
        # 人工智能
        'PRICAI', 'ICTAI', 'IEA/AIE', 'ECAI',
        'PAKDD', 'DaWaK', 'HIS',
        'PCM', 'ICIMCS',
        'AI', 'JAIR', 'Machine Learning', 'PR', 'TMM', 'TCSVT',
        'TKDE', 'IPM',
        # 软件工程/系统
        'APSEC', 'EASE', 'ESEM',
        'BDA', 'SSDBM',
        'CloudCom', 'UCC', 'GLOBECOM', 'ICC',
        'TrustCom', 'ISC',
        'JSS', 'SCP', 'DKE', 'JPDC', 'FGCS',
        'Computer Networks', 'Computers & Security',
        'CGF', 'The Visual Computer',
        # 理论
        'COCOON', 'ISAAC', 'TCS', 'IPL',
    ],
    'C': [
        # 人工智能
        'AI*IA', 'ICAR', 'ROBIO',
        'Neurocomputing', 'Neural Networks', 'KBS',
        # 软件工程/系统
        'QUATIC',
        'VTC',
        'IET Software', 'SoSyM', 'IJHPCA',
        'IJCS', 'JISA',
        # 理论
        'FSTTCS', 'TAMC',
    ],
}

# ============================================================
# 别名映射（常见缩写和全称）
# ============================================================

VENUE_ALIASES = {
    # 会议别名
    'NIPS': 'NeurIPS',
    'Neural Information Processing Systems': 'NeurIPS',
    'International Conference on Machine Learning': 'ICML',
    'International Conference on Learning Representations': 'ICLR',
    'IEEE/CVF Conference on Computer Vision and Pattern Recognition': 'CVPR',
    'Computer Vision and Pattern Recognition': 'CVPR',
    'IEEE International Conference on Computer Vision': 'ICCV',
    'International Conference on Computer Vision': 'ICCV',
    'European Conference on Computer Vision': 'ECCV',
    'Annual Meeting of the Association for Computational Linguistics': 'ACL',
    'Conference on Empirical Methods in Natural Language Processing': 'EMNLP',
    'International Conference on Software Engineering': 'ICSE',
    'Foundations of Software Engineering': 'FSE',
    'ACM SIGMOD International Conference on Management of Data': 'SIGMOD',
    'SIGMOD Conference': 'SIGMOD',
    'Very Large Data Bases': 'VLDB',
    'International Conference on Data Engineering': 'ICDE',
    'Symposium on Operating Systems Principles': 'SOSP',
    'USENIX Symposium on Operating Systems Design and Implementation': 'OSDI',
    'ACM Conference on Computer and Communications Security': 'CCS',
    'IEEE Symposium on Security and Privacy': 'IEEE S&P',
    'Oakland': 'IEEE S&P',
    'USENIX Security Symposium': 'USENIX Security',
    'International Conference on Acoustics, Speech, and Signal Processing': 'ICASSP',
    'ACM SIGGRAPH': 'SIGGRAPH',
    'ACM CHI Conference on Human Factors in Computing Systems': 'CHI',
    'Conference on Human Factors in Computing Systems': 'CHI',
    'ACM SIGKDD International Conference on Knowledge Discovery and Data Mining': 'KDD',
    'Knowledge Discovery and Data Mining': 'KDD',
    'International Conference on Research and Development in Information Retrieval': 'SIGIR',
    'ACM SIGIR': 'SIGIR',
    'The Web Conference': 'WWW',
    'International World Wide Web Conference': 'WWW',
    'International Conference on Automated Software Engineering': 'ASE',
    'International Conference on Artificial Intelligence': 'IJCAI',
    'AAAI Conference on Artificial Intelligence': 'AAAI',
    'International Conference on Theory and Applications of Satisfiability Testing': 'SAT',
    
    # 期刊别名
    'IEEE Transactions on Pattern Analysis and Machine Intelligence': 'TPAMI',
    'TPAMI': 'TPAMI',
    'IEEE TPAMI': 'TPAMI',
    'Journal of Machine Learning Research': 'JMLR',
    'ACM Transactions on Database Systems': 'TODS',
    'ACM TODS': 'TODS',
    'IEEE Transactions on Software Engineering': 'TSE',
    'IEEE TSE': 'TSE',
    'ACM Transactions on Software Engineering and Methodology': 'TSE',
    'ACM Computing Surveys': 'CSUR',
    'Communications of the ACM': 'CACM',
    'IEEE/ACM Transactions on Networking': 'TON',
    'IEEE Transactions on Mobile Computing': 'TMC',
    'ACM Transactions on Graphics': 'TOG',
    'ACM TOG': 'TOG',
    'Journal of the ACM': 'JACM',
    'SIAM Journal on Computing': 'SICOMP',
    'SIAM J. Comput.': 'SICOMP',
}


class CCFDict:
    """CCF 评级字典类"""
    
    def __init__(self):
        self._build_index()
    
    def _build_index(self):
        """构建快速查找索引"""
        self._index: Dict[str, str] = {}
        
        for category, ranks in CCF_DICT.items():
            for rank, venues in ranks.items():
                for venue in venues:
                    # 标准化键名
                    key = self._normalize(venue)
                    self._index[key] = rank
        
        # 添加别名
        for alias, canonical in VENUE_ALIASES.items():
            key = self._normalize(alias)
            canonical_key = self._normalize(canonical)
            if canonical_key in self._index:
                self._index[key] = self._index[canonical_key]
    
    def _normalize(self, venue: str) -> str:
        """标准化期刊/会议名"""
        if not venue:
            return ''
        # 转小写，去除多余空格和标点
        venue = venue.lower().strip()
        venue = re.sub(r'[\s\-_:]+', '', venue)
        return venue
    
    def lookup(self, venue: str, threshold: float = 0.85) -> Optional[str]:
        """
        查找期刊/会议的 CCF 评级
        
        Args:
            venue: 期刊/会议名
            threshold: 模糊匹配阈值 (0-1)
            
        Returns:
            'A', 'B', 'C' 或 None
        """
        if not venue:
            return None
        
        # 1. 精确匹配
        key = self._normalize(venue)
        if key in self._index:
            return self._index[key]
        
        # 2. 别名匹配
        for alias, canonical in VENUE_ALIASES.items():
            if self._normalize(alias) == key:
                canonical_key = self._normalize(canonical)
                if canonical_key in self._index:
                    return self._index[canonical_key]
        
        # 3. 模糊匹配
        if threshold > 0:
            best_match = None
            best_score = threshold
            
            for indexed_venue, rank in self._index.items():
                score = SequenceMatcher(None, key, indexed_venue).ratio()
                if score > best_score:
                    best_score = score
                    best_match = rank
            
            if best_match:
                logger.debug(f"[CCFDict] 模糊匹配: '{venue}' -> {best_match} (score: {best_score:.2f})")
                return best_match
        
        return None
    
    def get_all_venues(self, rank: Optional[str] = None) -> List[str]:
        """
        获取所有期刊/会议列表
        
        Args:
            rank: 可选的评级过滤 ('A', 'B', 'C')
            
        Returns:
            期刊/会议名列表
        """
        venues = []
        for category, ranks in CCF_DICT.items():
            for r, v in ranks.items():
                if rank is None or r == rank:
                    venues.extend(v)
        return venues


class COREDict:
    """CORE 评级字典类"""
    
    def __init__(self):
        self._build_index()
    
    def _build_index(self):
        """构建快速查找索引"""
        self._index: Dict[str, str] = {}
        
        for rank, venues in CORE_DICT.items():
            for venue in venues:
                key = self._normalize(venue)
                self._index[key] = rank
        
        # 添加别名
        for alias, canonical in VENUE_ALIASES.items():
            key = self._normalize(alias)
            canonical_key = self._normalize(canonical)
            if canonical_key in self._index:
                self._index[key] = self._index[canonical_key]
    
    def _normalize(self, venue: str) -> str:
        """标准化期刊/会议名"""
        if not venue:
            return ''
        venue = venue.lower().strip()
        venue = re.sub(r'[\s\-_:]+', '', venue)
        return venue
    
    def lookup(self, venue: str, threshold: float = 0.85) -> Optional[str]:
        """
        查找期刊/会议的 CORE 评级
        
        Args:
            venue: 期刊/会议名
            threshold: 模糊匹配阈值 (0-1)
            
        Returns:
            'A*', 'A', 'B', 'C' 或 None
        """
        if not venue:
            return None
        
        # 1. 精确匹配
        key = self._normalize(venue)
        if key in self._index:
            return self._index[key]
        
        # 2. 别名匹配
        for alias, canonical in VENUE_ALIASES.items():
            if self._normalize(alias) == key:
                canonical_key = self._normalize(canonical)
                if canonical_key in self._index:
                    return self._index[canonical_key]
        
        # 3. 模糊匹配
        if threshold > 0:
            best_match = None
            best_score = threshold
            
            for indexed_venue, rank in self._index.items():
                score = SequenceMatcher(None, key, indexed_venue).ratio()
                if score > best_score:
                    best_score = score
                    best_match = rank
            
            if best_match:
                logger.debug(f"[COREDict] 模糊匹配: '{venue}' -> {best_match} (score: {best_score:.2f})")
                return best_match
        
        return None


# 全局单例
_ccf_dict = None
_core_dict = None


def get_ccf_dict() -> CCFDict:
    """获取 CCF 字典单例"""
    global _ccf_dict
    if _ccf_dict is None:
        _ccf_dict = CCFDict()
    return _ccf_dict


def get_core_dict() -> COREDict:
    """获取 CORE 字典单例"""
    global _core_dict
    if _core_dict is None:
        _core_dict = COREDict()
    return _core_dict


def get_ccf_rank(venue: str, threshold: float = 0.85) -> Optional[str]:
    """
    获取期刊/会议的 CCF 评级
    
    Args:
        venue: 期刊/会议名
        threshold: 模糊匹配阈值
        
    Returns:
        'A', 'B', 'C' 或 None
    """
    return get_ccf_dict().lookup(venue, threshold)


def get_core_rank(venue: str, threshold: float = 0.85) -> Optional[str]:
    """
    获取期刊/会议的 CORE 评级
    
    Args:
        venue: 期刊/会议名
        threshold: 模糊匹配阈值
        
    Returns:
        'A*', 'A', 'B', 'C' 或 None
    """
    return get_core_dict().lookup(venue, threshold)


def verify_and_fill_ranks(
    venue: str,
    ccf_rank: Optional[str] = None,
    core_rank: Optional[str] = None,
    force_override: bool = False,
    threshold: float = 0.85
) -> Tuple[Optional[str], Optional[str]]:
    """
    验证并填充期刊/会议的 CCF/CORE 评级
    
    Args:
        venue: 期刊/会议名
        ccf_rank: 现有的 CCF 评级
        core_rank: 现有的 CORE 评级
        force_override: 是否强制覆盖现有评级
        threshold: 模糊匹配阈值
        
    Returns:
        (ccf_rank, core_rank) 元组
    """
    if not venue:
        return ccf_rank, core_rank
    
    # 从字典获取评级
    dict_ccf = get_ccf_rank(venue, threshold)
    dict_core = get_core_rank(venue, threshold)
    
    # 根据 force_override 决定是否覆盖
    if force_override:
        return dict_ccf, dict_core
    else:
        # 只在现有评级为空时填充
        new_ccf = ccf_rank if ccf_rank else dict_ccf
        new_core = core_rank if core_rank else dict_core
        return new_ccf, new_core