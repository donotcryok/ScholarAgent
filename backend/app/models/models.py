"""
SQLAlchemy 数据模型定义
包含: Paper, Citation, Author, PaperAuthorLink, CitationAuthor
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Paper(Base):
    """论文表"""
    __tablename__ = "papers"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(500), nullable=False, comment="论文标题")
    year = Column(Integer, nullable=True, comment="发表年份")
    venue = Column(String(200), nullable=True, comment="发表会议/期刊")
    ccf_rank = Column(String(2), nullable=True, comment="CCF评级: A/B/C")
    core_rank = Column(String(3), nullable=True, comment="CORE评级: A*/A/B/C")
    citation_count = Column(Integer, default=0, comment="总引用次数")
    abstract = Column(Text, nullable=True, comment="摘要")
    doi = Column(String(100), nullable=True, comment="DOI")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    authors = relationship("PaperAuthorLink", back_populates="paper", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="original_paper", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Paper(id={self.id}, title='{self.title[:30]}...', year={self.year})>"


class Citation(Base):
    """引用表 - 记录谁引用了某篇论文"""
    __tablename__ = "citations"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    original_paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, comment="被引用论文ID")
    citing_paper_title = Column(String(500), nullable=False, comment="引用论文标题")
    citing_paper_venue = Column(String(200), nullable=True, comment="引用论文发表场所")
    citing_year = Column(Integer, nullable=True, comment="引用年份")
    citing_doi = Column(String(100), nullable=True, comment="引用论文DOI")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关系
    original_paper = relationship("Paper", back_populates="citations")
    authors = relationship("CitationAuthor", back_populates="citation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Citation(id={self.id}, citing_title='{self.citing_paper_title[:30]}...')>"


class Author(Base):
    """作者表"""
    __tablename__ = "authors"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="作者姓名")
    institution = Column(String(200), nullable=True, comment="所属机构")
    profile_url = Column(String(500), nullable=True, comment="个人主页URL")
    honors = Column(Text, nullable=True, comment="荣誉列表，JSON格式存储")
    is_big_shot = Column(Boolean, default=False, comment="是否为大佬")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关系
    papers = relationship("PaperAuthorLink", back_populates="author", cascade="all, delete-orphan")
    citations = relationship("CitationAuthor", back_populates="author", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Author(id={self.id}, name='{self.name}', is_big_shot={self.is_big_shot})>"


class PaperAuthorLink(Base):
    """论文-作者关联表（多对多）"""
    __tablename__ = "paper_author_links"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False)
    author_order = Column(Integer, default=1, comment="作者顺序，1为第一作者")
    
    # 关系
    paper = relationship("Paper", back_populates="authors")
    author = relationship("Author", back_populates="papers")
    
    def __repr__(self):
        return f"<PaperAuthorLink(paper_id={self.paper_id}, author_id={self.author_id}, order={self.author_order})>"


class CitationAuthor(Base):
    """引用-作者关联表（多对多）"""
    __tablename__ = "citation_authors"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    citation_id = Column(Integer, ForeignKey("citations.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False)
    author_order = Column(Integer, default=1, comment="作者顺序")
    
    # 关系
    citation = relationship("Citation", back_populates="authors")
    author = relationship("Author", back_populates="citations")
    
    def __repr__(self):
        return f"<CitationAuthor(citation_id={self.citation_id}, author_id={self.author_id})>"