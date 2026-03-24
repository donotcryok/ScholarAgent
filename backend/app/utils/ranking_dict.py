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
            # EDA/设计自动化
            'DAC',  # Design Automation Conference - CCF-A
            # 实时系统
            'RTSS',  # IEEE Real-Time Systems Symposium - CCF-A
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
            # EDA/设计自动化
            'ICCAD',  # International Conference on Computer-Aided Design - CCF-B
            'DATE',   # Design, Automation and Test in Europe - CCF-B
            # 实时系统
            'RTAS',   # IEEE Real-Time and Embedded Technology and Applications Symposium - CCF-B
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
            'RTNS',  # Real-Time and Network Systems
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
# 强化版：覆盖更多变体和常见拼写错误
# ============================================================

VENUE_ALIASES = {
    # ==================== 会议别名 ====================
    # NeurIPS / NIPS
    'NIPS': 'NeurIPS',
    'Neural Information Processing Systems': 'NeurIPS',
    'Advances in Neural Information Processing Systems': 'NeurIPS',
    'NeurIPS Conference': 'NeurIPS',
    'NIPS Conference': 'NeurIPS',
    
    # ICML
    'International Conference on Machine Learning': 'ICML',
    'ICML Conference': 'ICML',
    
    # ICLR
    'International Conference on Learning Representations': 'ICLR',
    'ICLR Conference': 'ICLR',
    
    # CVPR
    'IEEE/CVF Conference on Computer Vision and Pattern Recognition': 'CVPR',
    'Computer Vision and Pattern Recognition': 'CVPR',
    'CVPR Conference': 'CVPR',
    'IEEE CVPR': 'CVPR',
    
    # ICCV
    'IEEE International Conference on Computer Vision': 'ICCV',
    'International Conference on Computer Vision': 'ICCV',
    'ICCV Conference': 'ICCV',
    
    # ECCV
    'European Conference on Computer Vision': 'ECCV',
    'ECCV Conference': 'ECCV',
    
    # ACL
    'Annual Meeting of the Association for Computational Linguistics': 'ACL',
    'ACL Conference': 'ACL',
    'Association for Computational Linguistics': 'ACL',
    
    # EMNLP
    'Conference on Empirical Methods in Natural Language Processing': 'EMNLP',
    'EMNLP Conference': 'EMNLP',
    
    # NAACL
    'North American Chapter of the Association for Computational Linguistics': 'NAACL',
    'NAACL Conference': 'NAACL',
    
    # ICSE
    'International Conference on Software Engineering': 'ICSE',
    'ICSE Conference': 'ICSE',
    
    # FSE / ESEC-FSE
    'Foundations of Software Engineering': 'FSE',
    'ESEC/FSE': 'FSE',
    'ESEC FSE': 'FSE',
    'ACM SIGSOFT Symposium on Foundations of Software Engineering': 'FSE',
    
    # ASE
    'International Conference on Automated Software Engineering': 'ASE',
    'ASE Conference': 'ASE',
    
    # SIGMOD
    'ACM SIGMOD International Conference on Management of Data': 'SIGMOD',
    'SIGMOD Conference': 'SIGMOD',
    'SIGMOD International Conference': 'SIGMOD',
    'Management of Data': 'SIGMOD',
    
    # VLDB
    'Very Large Data Bases': 'VLDB',
    'VLDB Conference': 'VLDB',
    'Very Large Database': 'VLDB',
    
    # ICDE
    'International Conference on Data Engineering': 'ICDE',
    'ICDE Conference': 'ICDE',
    
    # KDD
    'ACM SIGKDD International Conference on Knowledge Discovery and Data Mining': 'KDD',
    'Knowledge Discovery and Data Mining': 'KDD',
    'KDD Conference': 'KDD',
    'SIGKDD': 'KDD',
    
    # SIGIR
    'International Conference on Research and Development in Information Retrieval': 'SIGIR',
    'ACM SIGIR': 'SIGIR',
    'SIGIR Conference': 'SIGIR',
    
    # WWW
    'The Web Conference': 'WWW',
    'International World Wide Web Conference': 'WWW',
    'WWW Conference': 'WWW',
    'Web Conference': 'WWW',
    
    # SOSP
    'Symposium on Operating Systems Principles': 'SOSP',
    'SOSP Conference': 'SOSP',
    
    # OSDI
    'USENIX Symposium on Operating Systems Design and Implementation': 'OSDI',
    'OSDI Conference': 'OSDI',
    'Operating Systems Design and Implementation': 'OSDI',
    
    # CCS
    'ACM Conference on Computer and Communications Security': 'CCS',
    'CCS Conference': 'CCS',
    'Computer and Communications Security': 'CCS',
    
    # IEEE S&P
    'IEEE Symposium on Security and Privacy': 'IEEE S&P',
    'Oakland': 'IEEE S&P',
    'Security and Privacy': 'IEEE S&P',
    'IEEE S&P Symposium': 'IEEE S&P',
    
    # USENIX Security
    'USENIX Security Symposium': 'USENIX Security',
    'USENIX Security Conference': 'USENIX Security',
    
    # NDSS
    'Network and Distributed System Security Symposium': 'NDSS',
    'NDSS Conference': 'NDSS',
    
    # SIGCOMM
    'ACM SIGCOMM Conference': 'SIGCOMM',
    'SIGCOMM Conference': 'SIGCOMM',
    'Special Interest Group on Data Communication': 'SIGCOMM',
    
    # MobiCom
    'International Conference on Mobile Computing and Networking': 'MobiCom',
    'MobiCom Conference': 'MobiCom',
    'Mobile Computing and Networking': 'MobiCom',
    
    # SIGGRAPH
    'ACM SIGGRAPH': 'SIGGRAPH',
    'SIGGRAPH Conference': 'SIGGRAPH',
    
    # CHI
    'ACM CHI Conference on Human Factors in Computing Systems': 'CHI',
    'Conference on Human Factors in Computing Systems': 'CHI',
    'CHI Conference': 'CHI',
    'Human Factors in Computing Systems': 'CHI',
    
    # IJCAI
    'International Conference on Artificial Intelligence': 'IJCAI',
    'IJCAI Conference': 'IJCAI',
    
    # AAAI
    'AAAI Conference on Artificial Intelligence': 'AAAI',
    'AAAI Conference': 'AAAI',
    'AAAI Artificial Intelligence': 'AAAI',
    
    # ICASSP
    'International Conference on Acoustics, Speech, and Signal Processing': 'ICASSP',
    'ICASSP Conference': 'ICASSP',
    'Acoustics, Speech, and Signal Processing': 'ICASSP',
    
    # INFOCOM
    'IEEE International Conference on Computer Communications': 'INFOCOM',
    'INFOCOM Conference': 'INFOCOM',
    'Computer Communications': 'INFOCOM',
    
    # AAMAS
    'International Conference on Autonomous Agents and Multiagent Systems': 'AAMAS',
    'AAMAS Conference': 'AAMAS',
    'Autonomous Agents and Multiagent Systems': 'AAMAS',
    
    # WSDM
    'Web Search and Data Mining': 'WSDM',
    'WSDM Conference': 'WSDM',
    'ACM WSDM': 'WSDM',
    
    # CIKM
    'International Conference on Information and Knowledge Management': 'CIKM',
    'CIKM Conference': 'CIKM',
    'Information and Knowledge Management': 'CIKM',
    
    # ICDM
    'International Conference on Data Mining': 'ICDM',
    'ICDM Conference': 'ICDM',
    'IEEE ICDM': 'ICDM',
    
    # SDM
    'SIAM International Conference on Data Mining': 'SDM',
    'SDM Conference': 'SDM',
    'SIAM Data Mining': 'SDM',
    
    # ECML-PKDD
    'European Conference on Machine Learning and Principles and Practice of Knowledge Discovery in Databases': 'ECML-PKDD',
    'ECML PKDD': 'ECML-PKDD',
    'ECML/PKDD': 'ECML-PKDD',
    
    # COLING
    'International Conference on Computational Linguistics': 'COLING',
    'COLING Conference': 'COLING',
    'Computational Linguistics': 'COLING',
    
    # STOC
    'ACM Symposium on Theory of Computing': 'STOC',
    'STOC Conference': 'STOC',
    'Symposium on Theory of Computing': 'STOC',
    
    # FOCS
    'IEEE Symposium on Foundations of Computer Science': 'FOCS',
    'FOCS Conference': 'FOCS',
    'Foundations of Computer Science': 'FOCS',
    
    # SODA
    'ACM-SIAM Symposium on Discrete Algorithms': 'SODA',
    'SODA Conference': 'SODA',
    'Symposium on Discrete Algorithms': 'SODA',
    
    # LICS
    'IEEE Symposium on Logic in Computer Science': 'LICS',
    'LICS Conference': 'LICS',
    'Logic in Computer Science': 'LICS',
    
    # PLDI
    'ACM SIGPLAN Conference on Programming Language Design and Implementation': 'PLDI',
    'PLDI Conference': 'PLDI',
    'Programming Language Design and Implementation': 'PLDI',
    
    # ASPLOS
    'International Conference on Architectural Support for Programming Languages and Operating Systems': 'ASPLOS',
    'ASPLOS Conference': 'ASPLOS',
    'Architectural Support for Programming Languages and Operating Systems': 'ASPLOS',
    
    # SC
    'International Conference for High Performance Computing, Networking, Storage and Analysis': 'SC',
    'SC Conference': 'SC',
    'Supercomputing': 'SC',
    'High Performance Computing': 'SC',
    
    # SAT
    'International Conference on Theory and Applications of Satisfiability Testing': 'SAT',
    'SAT Conference': 'SAT',
    
    # RTNS (Real-Time and Network Systems) - CCF-C
    'Real-Time and Network Systems': 'RTNS',
    'International Conference on Real-Time and Network Systems': 'RTNS',
    'RTNS Conference': 'RTNS',
    
    # DAC (Design Automation Conference) - CCF-A
    'Design Automation Conference': 'DAC',
    'ACM Design Automation Conference': 'DAC',
    'ACM/IEEE Design Automation Conference': 'DAC',
    
    # ICCAD (International Conference on Computer-Aided Design) - CCF-B
    'International Conference on Computer-Aided Design': 'ICCAD',
    'IEEE/ACM International Conference on Computer-Aided Design': 'ICCAD',
    'International Conference On Computer Aided Design': 'ICCAD',
    'Computer-Aided Design': 'ICCAD',
    
    # DATE (Design, Automation and Test in Europe) - CCF-B
    'Design, Automation and Test in Europe': 'DATE',
    'Design Automation and Test in Europe': 'DATE',
    'Design, Automation & Test in Europe': 'DATE',
    
    # RTSS (IEEE Real-Time Systems Symposium) - CCF-A
    'IEEE Real-Time Systems Symposium': 'RTSS',
    'Real-Time Systems Symposium': 'RTSS',
    'Real Time Systems Symposium': 'RTSS',
    
    # RTAS (IEEE Real-Time and Embedded Technology and Applications Symposium) - CCF-B
    'IEEE Real-Time and Embedded Technology and Applications Symposium': 'RTAS',
    'Real-Time and Embedded Technology and Applications Symposium': 'RTAS',
    'Real Time Technology and Applications Symposium': 'RTAS',
    
    # Journal of Systems Architecture - CCF-B
    'Journal of Systems Architecture': 'JSA',
    'JSA': 'JSA',
    
    # ==================== 期刊别名 ====================
    # TPAMI
    'IEEE Transactions on Pattern Analysis and Machine Intelligence': 'TPAMI',
    'TPAMI': 'TPAMI',
    'IEEE TPAMI': 'TPAMI',
    'Pattern Analysis and Machine Intelligence': 'TPAMI',
    'IEEE Trans. Pattern Anal. Mach. Intell.': 'TPAMI',
    
    # JMLR
    'Journal of Machine Learning Research': 'JMLR',
    'JMLR': 'JMLR',
    
    # TNNLS
    'IEEE Transactions on Neural Networks and Learning Systems': 'TNNLS',
    'TNNLS': 'TNNLS',
    'Neural Networks and Learning Systems': 'TNNLS',
    
    # TIP
    'IEEE Transactions on Image Processing': 'TIP',
    'TIP': 'TIP',
    'Image Processing': 'TIP',
    
    # TKDE
    'IEEE Transactions on Knowledge and Data Engineering': 'TKDE',
    'TKDE': 'TKDE',
    'Knowledge and Data Engineering': 'TKDE',
    
    # TODS
    'ACM Transactions on Database Systems': 'TODS',
    'ACM TODS': 'TODS',
    'Database Systems': 'TODS',
    
    # VLDB Journal
    'VLDB Journal': 'VLDBJ',
    'VLDBJ': 'VLDBJ',
    'The VLDB Journal': 'VLDBJ',
    
    # TSE
    'IEEE Transactions on Software Engineering': 'TSE',
    'IEEE TSE': 'TSE',
    'Software Engineering': 'TSE',
    'IEEE Trans. Software Eng.': 'TSE',
    
    # TC (IEEE Transactions on Computers) - CCF-A
    'IEEE Transactions on Computers': 'TC',
    'IEEE TC': 'TC',
    'IEEE Trans. Comput.': 'TC',
    'Transactions on Computers': 'TC',
    
    # TOIS
    'ACM Transactions on Information Systems': 'TOIS',
    'TOIS': 'TOIS',
    'Information Systems': 'TOIS',
    
    # TON
    'IEEE/ACM Transactions on Networking': 'TON',
    'TON': 'TON',
    'Networking': 'TON',
    'IEEE ACM Trans. Networking': 'TON',
    
    # TMC
    'IEEE Transactions on Mobile Computing': 'TMC',
    'TMC': 'TMC',
    'Mobile Computing': 'TMC',
    
    # TWC
    'IEEE Transactions on Wireless Communications': 'TWC',
    'TWC': 'TWC',
    'Wireless Communications': 'TWC',
    
    # TIFS
    'IEEE Transactions on Information Forensics and Security': 'TIFS',
    'TIFS': 'TIFS',
    'Information Forensics and Security': 'TIFS',
    
    # TDSC
    'IEEE Transactions on Dependable and Secure Computing': 'TDSC',
    'TDSC': 'TDSC',
    'Dependable and Secure Computing': 'TDSC',
    
    # TOG
    'ACM Transactions on Graphics': 'TOG',
    'ACM TOG': 'TOG',
    'Graphics': 'TOG',
    
    # TVCG
    'IEEE Transactions on Visualization and Computer Graphics': 'TVCG',
    'TVCG': 'TVCG',
    'Visualization and Computer Graphics': 'TVCG',
    
    # JACM
    'Journal of the ACM': 'JACM',
    'JACM': 'JACM',
    
    # SICOMP
    'SIAM Journal on Computing': 'SICOMP',
    'SIAM J. Comput.': 'SICOMP',
    'SICOMP': 'SICOMP',
    
    # AI Journal
    'Artificial Intelligence': 'AI',
    'AI Journal': 'AI',
    'Artificial Intelligence Journal': 'AI',
    
    # JAIR
    'Journal of Artificial Intelligence Research': 'JAIR',
    'JAIR': 'JAIR',
    
    # PR
    'Pattern Recognition': 'PR',
    'PR': 'PR',
    
    # Neurocomputing
    'Neurocomputing': 'Neurocomputing',
    
    # Neural Networks
    'Neural Networks': 'Neural Networks',
    
    # KBS
    'Knowledge-Based Systems': 'KBS',
    'KBS': 'KBS',
    
    # CSUR
    'ACM Computing Surveys': 'CSUR',
    'CSUR': 'CSUR',
    'Computing Surveys': 'CSUR',
    
    # CACM
    'Communications of the ACM': 'CACM',
    'CACM': 'CACM',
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
        """
        极简标准化期刊/会议名
        
        v5.0.1 修复：删除单词黑名单，只保留最基本的清洗
        
        清洗策略：
        1. 转小写
        2. 移除年份后缀
        3. 移除特殊标点（保留字母、数字、空格）
        4. 规范化空格
        
        ⚠️ 红线：绝不删除 "IEEE", "ACM", "Transactions", "Journal" 等核心关键词！
        """
        if not venue:
            return ''
        
        original = venue  # 保存原始值用于日志
        
        # 1. 转小写
        venue = venue.lower().strip()
        
        # 2. 移除年份后缀（各种格式）
        venue = re.sub(r'\s*\d{4}$', '', venue)  # 2024
        venue = re.sub(r"\s*['']\d{2}$", '', venue)  # '24
        venue = re.sub(r'\s*\(\d{4}\)$', '', venue)  # (2024)
        venue = re.sub(r'\s*-\s*\d{4}$', '', venue)  # -2024
        
        # 3. 移除罗马数字年份（必须有空格前缀，避免误删单词内部字母）
        venue = re.sub(r'\s+[ivxlc]+$', '', venue)  # XXIV (需有空格前缀)
        
        # 4. 移除版本信息（序数词必须紧跟数字，避免误删单词内部字母如 systems -> syems）
        venue = re.sub(r'\d+\s*(th|st|nd|rd)\s*(annual|international|conference|edition)?', '', venue)
        venue = re.sub(r'\s*vol\.?\s*\d+', '', venue)
        venue = re.sub(r'\s*no\.?\s*\d+', '', venue)
        venue = re.sub(r'\s*pp\.?\s*\d+[-–]\d+', '', venue)
        
        # 5. 只移除特殊标点，保留字母、数字、空格（关键！不删除任何单词）
        venue = re.sub(r'[^a-z0-9\s]', '', venue)
        
        # 6. 规范化空格（多个空格变一个）
        venue = re.sub(r'\s+', ' ', venue).strip()
        
        # 日志输出（调试用）
        normalized = venue.strip()
        if original.lower().strip() != normalized:
            logger.debug(f"[RankingDict] 标准化: '{original}' -> '{normalized}'")
        
        return normalized
    
    def _extract_acronym(self, venue: str) -> Optional[str]:
        """
        智能提取括号内的会议/期刊简称
        
        例如：从 "2020 IEEE/ACM International Conference On Computer Aided Design (ICCAD)"
             提取 "ICCAD"
        
        Args:
            venue: 期刊/会议全称
            
        Returns:
            括号内的简称（大写），如果没有则返回 None
        """
        if not venue:
            return None
        
        # 匹配括号内的 3-10 字母简称（大写）
        # 例如：(ICCAD), (DAC), (CVPR), (NeurIPS)
        match = re.search(r'\(([A-Za-z][A-Za-z\-]{2,9})\)', venue)
        if match:
            acronym = match.group(1).upper()
            logger.debug(f"[CCFDict] 🎯 提取括号简称: '{venue}' -> '{acronym}'")
            return acronym
        
        return None
    
    def lookup(self, venue: str, threshold: float = 0.85) -> Optional[str]:
        """
        查找期刊/会议的 CCF 评级
        
        v6.0.0 新增：智能括号提取法 - 优先匹配括号内的简称
        
        Args:
            venue: 期刊/会议名
            threshold: 模糊匹配阈值 (0-1)
            
        Returns:
            'A', 'B', 'C' 或 None
        """
        if not venue:
            return None
        
        logger.info(f"[CCFDict] 🔍 查询评级: '{venue}'")
        
        # 🎯 Step 0: 智能括号提取法 - 优先匹配括号内的简称
        acronym = self._extract_acronym(venue)
        if acronym:
            # 直接用简称去索引里找
            acronym_key = self._normalize(acronym)
            if acronym_key in self._index:
                result = self._index[acronym_key]
                logger.info(f"[CCFDict] ✅ 括号简称匹配: '{venue}' -> '{acronym}' -> {result}")
                return result
            
            # 简称可能在 CCF_DICT 原始列表中（大写）
            for category, ranks in CCF_DICT.items():
                for rank, venues_list in ranks.items():
                    if acronym in venues_list:
                        logger.info(f"[CCFDict] ✅ 括号简称直接匹配: '{venue}' -> '{acronym}' -> {rank}")
                        return rank
        
        # Step 1: 精确匹配
        key = self._normalize(venue)
        if key in self._index:
            result = self._index[key]
            logger.info(f"[CCFDict] ✅ 精确匹配: '{venue}' -> {result}")
            return result
        
        # Step 2: 别名匹配
        for alias, canonical in VENUE_ALIASES.items():
            if self._normalize(alias) == key:
                canonical_key = self._normalize(canonical)
                if canonical_key in self._index:
                    result = self._index[canonical_key]
                    logger.info(f"[CCFDict] ✅ 别名匹配: '{venue}' -> '{canonical}' -> {result}")
                    return result
        
        # Step 3: 模糊匹配
        if threshold > 0:
            best_match = None
            best_score = threshold
            best_venue = None
            
            for indexed_venue, rank in self._index.items():
                score = SequenceMatcher(None, key, indexed_venue).ratio()
                if score > best_score:
                    best_score = score
                    best_match = rank
                    best_venue = indexed_venue
            
            if best_match:
                logger.info(f"[CCFDict] ✅ 模糊匹配: '{venue}' -> {best_match} (score: {best_score:.2f}, matched: '{best_venue}')")
                return best_match
        
        # Step 4: 未找到 - 强制打印警告
        logger.warning(f"[CCFDict] ❌ 未找到评级: '{venue}' (normalized: '{key}')")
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
        """
        暴力标准化期刊/会议名（与 CCFDict 保持一致）
        """
        if not venue:
            return ''
        
        original = venue
        
        # 1. 转小写
        venue = venue.lower().strip()
        
        # 2. 移除常见前缀
        prefixes_to_remove = [
            'proceedings of ', 'proc. ', 'proc of ', 'proceedings ',
            'ieee ', 'acm ', 'springer ', 'elsevier ',
            'international conference on ', 'int. conf. ', 'int conf on ', 'international conf. on ',
            'international workshop on ', 'int. workshop ', 'int workshop on ',
            'international symposium on ', 'int. symp. ', 'int symp on ',
            'international journal of ', 'int. j. ', 'int j ',
            'journal of ', 'j. ', 'journal ',
            'transactions on ', 'trans. ', 'trans on ',
            'conference on ', 'conf. ', 'conf on ',
            'workshop on ', 'workshop ',
            'symposium on ', 'symp. ', 'symp on ',
            'annual ', 'th ', 'st ', 'nd ', 'rd ',
        ]
        for prefix in prefixes_to_remove:
            if venue.startswith(prefix):
                venue = venue[len(prefix):]
        
        # 3. 移除年份后缀
        venue = re.sub(r'\s*\d{4}$', '', venue)
        venue = re.sub(r"\s*['']\d{2}$", '', venue)
        venue = re.sub(r'\s*\(\d{4}\)$', '', venue)
        venue = re.sub(r'\s*-\s*\d{4}$', '', venue)
        
        # 4. 移除罗马数字年份
        venue = re.sub(r'\s*[ivxlc]+$', '', venue)
        
        # 5. 移除版本信息
        venue = re.sub(r'\s*(th|st|nd|rd)\s*(annual|international|conference|edition)?', '', venue)
        venue = re.sub(r'\s*vol\.?\s*\d+', '', venue)
        venue = re.sub(r'\s*no\.?\s*\d+', '', venue)
        venue = re.sub(r'\s*pp\.?\s*\d+[-–]\d+', '', venue)
        
        # 6. 移除所有非字母数字字符
        venue = re.sub(r'[^a-z0-9]', '', venue)
        
        normalized = venue.strip()
        if original.lower().strip() != normalized:
            logger.debug(f"[COREDict] 标准化: '{original}' -> '{normalized}'")
        
        return normalized
    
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
        
        logger.info(f"[COREDict] 🔍 查询评级: '{venue}'")
        
        # 1. 精确匹配
        key = self._normalize(venue)
        if key in self._index:
            result = self._index[key]
            logger.info(f"[COREDict] ✅ 精确匹配: '{venue}' -> {result}")
            return result
        
        # 2. 别名匹配
        for alias, canonical in VENUE_ALIASES.items():
            if self._normalize(alias) == key:
                canonical_key = self._normalize(canonical)
                if canonical_key in self._index:
                    result = self._index[canonical_key]
                    logger.info(f"[COREDict] ✅ 别名匹配: '{venue}' -> '{canonical}' -> {result}")
                    return result
        
        # 3. 模糊匹配
        if threshold > 0:
            best_match = None
            best_score = threshold
            best_venue = None
            
            for indexed_venue, rank in self._index.items():
                score = SequenceMatcher(None, key, indexed_venue).ratio()
                if score > best_score:
                    best_score = score
                    best_match = rank
                    best_venue = indexed_venue
            
            if best_match:
                logger.info(f"[COREDict] ✅ 模糊匹配: '{venue}' -> {best_match} (score: {best_score:.2f}, matched: '{best_venue}')")
                return best_match
        
        # 4. 未找到 - 强制打印警告
        logger.warning(f"[COREDict] ❌ 未找到评级: '{venue}' (normalized: '{key}')")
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