"""
数据库初始化脚本
创建表结构并插入Mock测试数据
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.models.models import Paper, Citation, Author, PaperAuthorLink, CitationAuthor
from loguru import logger


def create_tables():
    """创建所有表"""
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Tables created successfully")


def insert_mock_data(db: Session):
    """插入Mock测试数据"""
    logger.info("Inserting mock data...")
    
    # 检查是否已有数据
    existing_papers = db.query(Paper).count()
    if existing_papers > 0:
        logger.info(f"Database already has {existing_papers} papers, skipping mock data insertion")
        return
    
    # ==================== 创建作者 ====================
    authors_data = [
        # 大佬作者
        {
            "name": "张三",
            "institution": "清华大学",
            "profile_url": "https://example.com/zhangsan",
            "honors": "IEEE Fellow,AAAI Fellow,ACM Distinguished Member",
            "is_big_shot": True
        },
        {
            "name": "王伟",
            "institution": "北京大学",
            "profile_url": "https://example.com/wangwei",
            "honors": "IEEE Fellow,AAAI Fellow",
            "is_big_shot": True
        },
        {
            "name": "黄磊",
            "institution": "哈尔滨工业大学",
            "profile_url": "https://example.com/huanglei",
            "honors": "AAAI Fellow,ACL Fellow",
            "is_big_shot": True
        },
        {
            "name": "赵强",
            "institution": "中科院",
            "profile_url": "https://example.com/zhaoqiang",
            "honors": "IEEE Fellow,IAPR Fellow",
            "is_big_shot": True
        },
        {
            "name": "张华",
            "institution": "浙江大学",
            "profile_url": "https://example.com/zhanghua",
            "honors": "ACM Distinguished Member",
            "is_big_shot": True
        },
        # 普通作者
        {
            "name": "李明",
            "institution": "复旦大学",
            "profile_url": "https://example.com/liming",
            "honors": "",
            "is_big_shot": False
        },
        {
            "name": "刘洋",
            "institution": "上海交通大学",
            "profile_url": "https://example.com/liuyang",
            "honors": "",
            "is_big_shot": False
        },
        {
            "name": "陈静",
            "institution": "南京大学",
            "profile_url": "https://example.com/chenjing",
            "honors": "",
            "is_big_shot": False
        },
        {
            "name": "孙丽",
            "institution": "武汉大学",
            "profile_url": "https://example.com/sunli",
            "honors": "",
            "is_big_shot": False
        },
        {
            "name": "周杰",
            "institution": "中国科学技术大学",
            "profile_url": "https://example.com/zhoujie",
            "honors": "",
            "is_big_shot": False
        }
    ]
    
    authors = []
    for author_data in authors_data:
        author = Author(**author_data)
        db.add(author)
        authors.append(author)
    
    db.commit()
    
    # 刷新获取ID
    for author in authors:
        db.refresh(author)
    
    logger.info(f"Created {len(authors)} authors")
    
    # ==================== 创建论文 ====================
    papers_data = [
        {
            "title": "Deep Learning for Natural Language Processing: A Survey",
            "year": 2023,
            "venue": "ACL",
            "ccf_rank": "A",
            "core_rank": "A*",
            "citation_count": 256,
            "abstract": "This paper provides a comprehensive survey of deep learning techniques for natural language processing tasks."
        },
        {
            "title": "Transformer Models in Computer Vision",
            "year": 2024,
            "venue": "CVPR",
            "ccf_rank": "A",
            "core_rank": "A*",
            "citation_count": 189,
            "abstract": "We explore the application of transformer architectures in computer vision tasks."
        },
        {
            "title": "Efficient Attention Mechanisms for Large-Scale Models",
            "year": 2023,
            "venue": "NeurIPS",
            "ccf_rank": "A",
            "core_rank": "A*",
            "citation_count": 312,
            "abstract": "This paper proposes efficient attention mechanisms for scaling up neural network models."
        },
        {
            "title": "Knowledge Graph Embedding: A Survey of Approaches and Applications",
            "year": 2022,
            "venue": "IEEE TKDE",
            "ccf_rank": "A",
            "core_rank": "A*",
            "citation_count": 445,
            "abstract": "A comprehensive survey on knowledge graph embedding methods and their applications."
        },
        {
            "title": "Graph Neural Networks for Social Network Analysis",
            "year": 2023,
            "venue": "WWW",
            "ccf_rank": "A",
            "core_rank": "A*",
            "citation_count": 178,
            "abstract": "Applying graph neural networks to analyze social network structures and dynamics."
        },
        {
            "title": "Multi-Modal Learning for Video Understanding",
            "year": 2024,
            "venue": "ACM MM",
            "ccf_rank": "A",
            "core_rank": "A",
            "citation_count": 95,
            "abstract": "A multi-modal approach for video content understanding using visual and audio features."
        },
        {
            "title": "Reinforcement Learning for Recommendation Systems",
            "year": 2023,
            "venue": "SIGIR",
            "ccf_rank": "A",
            "core_rank": "A",
            "citation_count": 234,
            "abstract": "Applying reinforcement learning techniques to improve recommendation system performance."
        },
        {
            "title": "Federated Learning: Challenges and Opportunities",
            "year": 2022,
            "venue": "ICDE",
            "ccf_rank": "A",
            "core_rank": "A",
            "citation_count": 567,
            "abstract": "A comprehensive study on federated learning systems, their challenges and future directions."
        },
        {
            "title": "Semantic Segmentation with Self-Supervised Learning",
            "year": 2024,
            "venue": "ECCV",
            "ccf_rank": "B",
            "core_rank": "A",
            "citation_count": 78,
            "abstract": "Leveraging self-supervised learning for improved semantic segmentation."
        },
        {
            "title": "Neural Machine Translation with Document-Level Context",
            "year": 2023,
            "venue": "EMNLP",
            "ccf_rank": "B",
            "core_rank": "A",
            "citation_count": 145,
            "abstract": "Incorporating document-level context for improved neural machine translation quality."
        }
    ]
    
    papers = []
    for paper_data in papers_data:
        paper = Paper(**paper_data)
        db.add(paper)
        papers.append(paper)
    
    db.commit()
    
    # 刷新获取ID
    for paper in papers:
        db.refresh(paper)
    
    logger.info(f"Created {len(papers)} papers")
    
    # ==================== 创建论文-作者关联 ====================
    # 为每篇论文分配作者
    paper_author_links = [
        # Paper 1: 张三(1), 李明(2)
        {"paper_id": papers[0].id, "author_id": authors[0].id, "author_order": 1},
        {"paper_id": papers[0].id, "author_id": authors[5].id, "author_order": 2},
        
        # Paper 2: 王伟(1), 刘洋(2), 陈静(3)
        {"paper_id": papers[1].id, "author_id": authors[1].id, "author_order": 1},
        {"paper_id": papers[1].id, "author_id": authors[6].id, "author_order": 2},
        {"paper_id": papers[1].id, "author_id": authors[7].id, "author_order": 3},
        
        # Paper 3: 黄磊(1), 孙丽(2)
        {"paper_id": papers[2].id, "author_id": authors[2].id, "author_order": 1},
        {"paper_id": papers[2].id, "author_id": authors[8].id, "author_order": 2},
        
        # Paper 4: 赵强(1), 周杰(2)
        {"paper_id": papers[3].id, "author_id": authors[3].id, "author_order": 1},
        {"paper_id": papers[3].id, "author_id": authors[9].id, "author_order": 2},
        
        # Paper 5: 张华(1), 李明(2)
        {"paper_id": papers[4].id, "author_id": authors[4].id, "author_order": 1},
        {"paper_id": papers[4].id, "author_id": authors[5].id, "author_order": 2},
        
        # Paper 6: 张三(1), 刘洋(2)
        {"paper_id": papers[5].id, "author_id": authors[0].id, "author_order": 1},
        {"paper_id": papers[5].id, "author_id": authors[6].id, "author_order": 2},
        
        # Paper 7: 王伟(1), 陈静(2), 孙丽(3)
        {"paper_id": papers[6].id, "author_id": authors[1].id, "author_order": 1},
        {"paper_id": papers[6].id, "author_id": authors[7].id, "author_order": 2},
        {"paper_id": papers[6].id, "author_id": authors[8].id, "author_order": 3},
        
        # Paper 8: 黄磊(1), 周杰(2)
        {"paper_id": papers[7].id, "author_id": authors[2].id, "author_order": 1},
        {"paper_id": papers[7].id, "author_id": authors[9].id, "author_order": 2},
        
        # Paper 9: 赵强(1), 李明(2)
        {"paper_id": papers[8].id, "author_id": authors[3].id, "author_order": 1},
        {"paper_id": papers[8].id, "author_id": authors[5].id, "author_order": 2},
        
        # Paper 10: 张华(1), 刘洋(2)
        {"paper_id": papers[9].id, "author_id": authors[4].id, "author_order": 1},
        {"paper_id": papers[9].id, "author_id": authors[6].id, "author_order": 2},
    ]
    
    for link_data in paper_author_links:
        link = PaperAuthorLink(**link_data)
        db.add(link)
    
    db.commit()
    logger.info(f"Created {len(paper_author_links)} paper-author links")
    
    # ==================== 创建引用记录 ====================
    citations_data = [
        # Paper 1 的引用
        {
            "original_paper_id": papers[0].id,
            "citing_paper_title": "Advances in NLP: A 2024 Perspective",
            "citing_paper_venue": "ACL",
            "citing_year": 2024
        },
        {
            "original_paper_id": papers[0].id,
            "citing_paper_title": "Large Language Models: A Comprehensive Survey",
            "citing_paper_venue": "IEEE TPAMI",
            "citing_year": 2024
        },
        {
            "original_paper_id": papers[0].id,
            "citing_paper_title": "Neural Networks for Text Processing",
            "citing_paper_venue": "EMNLP",
            "citing_year": 2023
        },
        # Paper 2 的引用
        {
            "original_paper_id": papers[1].id,
            "citing_paper_title": "Vision Transformers: A Review",
            "citing_paper_venue": "CVPR",
            "citing_year": 2024
        },
        {
            "original_paper_id": papers[1].id,
            "citing_paper_title": "Attention in Computer Vision",
            "citing_paper_venue": "ICCV",
            "citing_year": 2023
        },
        # Paper 3 的引用
        {
            "original_paper_id": papers[2].id,
            "citing_paper_title": "Scaling Up Neural Networks Efficiently",
            "citing_paper_venue": "NeurIPS",
            "citing_year": 2024
        },
        {
            "original_paper_id": papers[2].id,
            "citing_paper_title": "Memory-Efficient Transformers",
            "citing_paper_venue": "ICLR",
            "citing_year": 2024
        },
        # Paper 4 的引用
        {
            "original_paper_id": papers[3].id,
            "citing_paper_title": "Knowledge Graphs in the Era of LLMs",
            "citing_paper_venue": "AAAI",
            "citing_year": 2024
        },
        # Paper 5 的引用
        {
            "original_paper_id": papers[4].id,
            "citing_paper_title": "Social Network Analysis with Deep Learning",
            "citing_paper_venue": "KDD",
            "citing_year": 2024
        },
        # Paper 6 的引用
        {
            "original_paper_id": papers[5].id,
            "citing_paper_title": "Video Understanding: A Multi-Modal Approach",
            "citing_paper_venue": "ACM MM",
            "citing_year": 2024
        }
    ]
    
    citations = []
    for citation_data in citations_data:
        citation = Citation(**citation_data)
        db.add(citation)
        citations.append(citation)
    
    db.commit()
    
    # 刷新获取ID
    for citation in citations:
        db.refresh(citation)
    
    logger.info(f"Created {len(citations)} citations")
    
    # ==================== 创建引用-作者关联 ====================
    citation_author_links = [
        # Citation 1: 张三(大佬), 李明
        {"citation_id": citations[0].id, "author_id": authors[0].id, "author_order": 1},
        {"citation_id": citations[0].id, "author_id": authors[5].id, "author_order": 2},
        
        # Citation 2: 王伟(大佬), 刘洋
        {"citation_id": citations[1].id, "author_id": authors[1].id, "author_order": 1},
        {"citation_id": citations[1].id, "author_id": authors[6].id, "author_order": 2},
        
        # Citation 3: 周杰
        {"citation_id": citations[2].id, "author_id": authors[9].id, "author_order": 1},
        
        # Citation 4: 黄磊(大佬), 孙丽
        {"citation_id": citations[3].id, "author_id": authors[2].id, "author_order": 1},
        {"citation_id": citations[3].id, "author_id": authors[8].id, "author_order": 2},
        
        # Citation 5: 陈静
        {"citation_id": citations[4].id, "author_id": authors[7].id, "author_order": 1},
        
        # Citation 6: 赵强(大佬), 李明
        {"citation_id": citations[5].id, "author_id": authors[3].id, "author_order": 1},
        {"citation_id": citations[5].id, "author_id": authors[5].id, "author_order": 2},
        
        # Citation 7: 张华(大佬), 刘洋
        {"citation_id": citations[6].id, "author_id": authors[4].id, "author_order": 1},
        {"citation_id": citations[6].id, "author_id": authors[6].id, "author_order": 2},
        
        # Citation 8: 张三(大佬), 周杰
        {"citation_id": citations[7].id, "author_id": authors[0].id, "author_order": 1},
        {"citation_id": citations[7].id, "author_id": authors[9].id, "author_order": 2},
        
        # Citation 9: 王伟(大佬), 陈静
        {"citation_id": citations[8].id, "author_id": authors[1].id, "author_order": 1},
        {"citation_id": citations[8].id, "author_id": authors[7].id, "author_order": 2},
        
        # Citation 10: 黄磊(大佬), 孙丽
        {"citation_id": citations[9].id, "author_id": authors[2].id, "author_order": 1},
        {"citation_id": citations[9].id, "author_id": authors[8].id, "author_order": 2},
    ]
    
    for link_data in citation_author_links:
        link = CitationAuthor(**link_data)
        db.add(link)
    
    db.commit()
    logger.info(f"Created {len(citation_author_links)} citation-author links")
    
    logger.info("=" * 50)
    logger.info("Mock data insertion completed!")
    logger.info(f"  - Authors: {len(authors)} (including {sum(1 for a in authors if a.is_big_shot)} big shots)")
    logger.info(f"  - Papers: {len(papers)}")
    logger.info(f"  - Citations: {len(citations)}")
    logger.info("=" * 50)


def main():
    """主函数"""
    logger.info("Starting database initialization...")
    
    # 创建表
    create_tables()
    
    # 创建会话
    db = SessionLocal()
    
    try:
        # 插入Mock数据
        insert_mock_data(db)
    except Exception as e:
        logger.error(f"Error inserting mock data: {e}")
        db.rollback()
        raise
    finally:
        db.close()
    
    logger.info("Database initialization completed!")


if __name__ == "__main__":
    main()