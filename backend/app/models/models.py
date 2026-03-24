"""
SQLAlchemy 数据模型定义
包含: Paper, Citation, Author, PaperAuthorLink, CitationAuthor, SystemSettings, Tag, Category, Scholar
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Table, Index
from sqlalchemy.orm import relationship
from app.database import Base


# 论文-标签多对多关联表
paper_tags = Table(
    'paper_tags',
    Base.metadata,
    Column('paper_id', Integer, ForeignKey('papers.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)
)

# 论文-分类多对多关联表
paper_categories = Table(
    'paper_categories',
    Base.metadata,
    Column('paper_id', Integer, ForeignKey('papers.id', ondelete='CASCADE'), primary_key=True),
    Column('category_id', Integer, ForeignKey('categories.id', ondelete='CASCADE'), primary_key=True)
)

# 学者-标签多对多关联表
scholar_tags = Table(
    'scholar_tags',
    Base.metadata,
    Column('scholar_id', Integer, ForeignKey('scholars.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)
)


class Paper(Base):
    """论文表"""
    __tablename__ = "papers"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(500), nullable=False, index=True, comment="论文标题")  # 添加索引，支持标题搜索
    year = Column(Integer, nullable=True, index=True, comment="发表年份")  # 添加索引，支持年份筛选
    venue = Column(String(200), nullable=True, index=True, comment="发表会议/期刊")  # 添加索引，支持场所筛选
    ccf_rank = Column(String(2), nullable=True, index=True, comment="CCF评级: A/B/C")  # 添加索引，支持评级筛选
    core_rank = Column(String(3), nullable=True, index=True, comment="CORE评级: A*/A/B/C")  # 添加索引
    citation_count = Column(Integer, default=0, index=True, comment="总引用次数")  # 添加索引，支持排序
    abstract = Column(Text, nullable=True, comment="摘要")
    doi = Column(String(100), nullable=True, index=True, comment="DOI")  # 添加索引，支持DOI查询
    # v3.0.0 新增字段
    authors_list = Column(Text, nullable=True, comment="作者列表，JSON格式")
    research_fields = Column(Text, nullable=True, comment="研究领域标签，JSON格式")
    auto_rank_confidence = Column(Integer, nullable=True, comment="自动评级置信度 0-100")
    source_url = Column(String(500), nullable=True, comment="论文来源URL")
    # v5.0.0 新增字段
    pdf_path = Column(String(500), nullable=True, comment="本地PDF文件路径")
    s2_paper_id = Column(String(100), nullable=True, index=True, comment="Semantic Scholar Paper ID")  # 添加索引
    publisher = Column(String(200), nullable=True, comment="出版商")
    keywords = Column(Text, nullable=True, comment="关键词列表，JSON格式")
    data_source = Column(String(50), nullable=True, comment="数据来源: semantic_scholar/doi_scraper/llm")
    # v6.0.0 新增字段
    is_read = Column(Boolean, default=False, index=True, comment="是否已读")  # 添加索引，支持阅读状态筛选
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment="创建时间")  # 添加索引
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    authors = relationship("PaperAuthorLink", back_populates="paper", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="original_paper", cascade="all, delete-orphan")
    chat_history = relationship("ChatHistory", back_populates="paper", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary=paper_tags, backref="papers")
    categories = relationship("Category", secondary=paper_categories, backref="papers")
    
    def __repr__(self):
        return f"<Paper(id={self.id}, title='{self.title[:30]}...', year={self.year})>"


class Citation(Base):
    """引用表 - 记录谁引用了某篇论文"""
    __tablename__ = "citations"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    original_paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True, comment="被引用论文ID")  # 添加索引
    citing_paper_title = Column(String(500), nullable=False, comment="引用论文标题")
    citing_paper_venue = Column(String(200), nullable=True, index=True, comment="引用论文发表场所")  # 添加索引
    citing_year = Column(Integer, nullable=True, index=True, comment="引用年份")  # 添加索引
    citing_doi = Column(String(100), nullable=True, comment="引用论文DOI")
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment="创建时间")  # 添加索引
    
    # 关系
    original_paper = relationship("Paper", back_populates="citations")
    authors = relationship("CitationAuthor", back_populates="citation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Citation(id={self.id}, citing_title='{self.citing_paper_title[:30]}...')>"


class Author(Base):
    """作者表"""
    __tablename__ = "authors"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, index=True, comment="作者姓名")  # 添加索引，支持姓名搜索
    institution = Column(String(200), nullable=True, index=True, comment="所属机构")  # 添加索引
    profile_url = Column(String(500), nullable=True, comment="个人主页URL")
    honors = Column(Text, nullable=True, comment="荣誉列表，JSON格式存储")
    is_big_shot = Column(Boolean, default=False, index=True, comment="是否为大佬")  # 添加索引，支持大佬筛选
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
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True)  # 添加索引
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False, index=True)  # 添加索引
    author_order = Column(Integer, default=1, comment="作者顺序，1为第一作者")
    is_first_author = Column(Boolean, default=False, index=True, comment="是否为第一作者")  # 添加索引
    is_corresponding_author = Column(Boolean, default=False, comment="是否为通讯作者")
    
    # 关系
    paper = relationship("Paper", back_populates="authors")
    author = relationship("Author", back_populates="papers")
    
    def __repr__(self):
        return f"<PaperAuthorLink(paper_id={self.paper_id}, author_id={self.author_id}, order={self.author_order})>"


class CitationAuthor(Base):
    """引用-作者关联表（多对多）"""
    __tablename__ = "citation_authors"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    citation_id = Column(Integer, ForeignKey("citations.id", ondelete="CASCADE"), nullable=False, index=True)  # 添加索引
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False, index=True)  # 添加索引
    author_order = Column(Integer, default=1, comment="作者顺序")
    
    # 关系
    citation = relationship("Citation", back_populates="authors")
    author = relationship("Author", back_populates="citations")
    
    def __repr__(self):
        return f"<CitationAuthor(citation_id={self.citation_id}, author_id={self.author_id})>"


class SystemSettings(Base):
    """系统设置表 - 存储用户可配置的API密钥等设置"""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    setting_key = Column(String(100), unique=True, nullable=False, comment="设置键名")
    setting_value = Column(Text, nullable=True, comment="设置值")
    description = Column(String(255), nullable=True, comment="设置描述")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    def __repr__(self):
        return f"<SystemSettings(key='{self.setting_key}', value='***')>"


class Tag(Base):
    """标签表 - 用于论文和学者的多维分类"""
    __tablename__ = "tags"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False, comment="标签名称")
    color = Column(String(20), nullable=True, default="#6366f1", comment="标签颜色")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    def __repr__(self):
        return f"<Tag(id={self.id}, name='{self.name}')>"


class Category(Base):
    """分类表 - 用于论文的文件夹式分类"""
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="分类名称")
    parent_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, comment="父分类ID")
    icon = Column(String(50), nullable=True, default="📁", comment="分类图标")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 自引用关系
    children = relationship("Category", backref="parent", remote_side=[id])
    
    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}')>"


class Scholar(Base):
    """学者表 - 追踪关注的学者"""
    __tablename__ = "scholars"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, index=True, comment="学者姓名")  # 添加索引
    institution = Column(String(200), nullable=True, index=True, comment="所属机构")  # 添加索引
    profile_url = Column(String(500), nullable=True, comment="个人主页URL")
    google_scholar_id = Column(String(100), nullable=True, index=True, comment="Google Scholar ID")  # 添加索引
    semantic_scholar_id = Column(String(100), nullable=True, index=True, comment="Semantic Scholar ID")  # 添加索引
    h_index = Column(Integer, nullable=True, index=True, comment="H-index")  # 添加索引
    citation_count = Column(Integer, default=0, index=True, comment="总引用数")  # 添加索引
    research_interests = Column(Text, nullable=True, comment="研究兴趣，JSON格式")
    honors = Column(Text, nullable=True, comment="荣誉列表，JSON格式")
    is_big_shot = Column(Boolean, default=False, index=True, comment="是否为大佬")  # 添加索引
    notes = Column(Text, nullable=True, comment="用户备注")
    last_synced_at = Column(DateTime, nullable=True, comment="最后同步时间")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关系
    tags = relationship("Tag", secondary=scholar_tags, backref="scholars")
    
    def __repr__(self):
        return f"<Scholar(id={self.id}, name='{self.name}', h_index={self.h_index})>"


class ChatHistory(Base):
    """AI研讨室对话历史表"""
    __tablename__ = "chat_history"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True, comment="论文ID")  # 添加索引
    role = Column(String(20), nullable=False, index=True, comment="角色: user/assistant")  # 添加索引
    content = Column(Text, nullable=False, comment="消息内容")
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment="创建时间")  # 添加索引
    
    # 关系
    paper = relationship("Paper", back_populates="chat_history")
    
    def __repr__(self):
        return f"<ChatHistory(paper_id={self.paper_id}, role='{self.role}')>"