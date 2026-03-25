"""
Pydantic 数据模型定义
用于API请求和响应的数据验证
"""
from datetime import datetime
from typing import List, Optional, Any
from pydantic import BaseModel, Field, field_validator


def normalize_rank_value(value: Optional[Any]) -> Optional[str]:
    """
    规范化评级字段值
    将 "未识别"、"Unknown"、空字符串等转换为 None
    支持任意类型输入，安全转换
    """
    if value is None:
        return None
    
    # 处理非字符串类型
    if not isinstance(value, str):
        try:
            value = str(value)
        except:
            return None
    
    # 去除前后空格
    value = value.strip()
    
    # 无效值列表（扩展版）
    invalid_values = [
        '', '未识别', 'unknown', 'Unknown', 'UNKNOWN',
        'N/A', 'n/a', 'null', 'None', 'none', '-',
        'undefined', 'Undefined', 'UNDEFINED',
        'nan', 'NaN', 'NAN',
        '未确定', '待定', '无', '无评级',
        'Not Rated', 'not rated', 'NOT RATED',
        'TBD', 'tbd'
    ]
    
    if value in invalid_values:
        return None
    
    # 检查是否包含"未识别"等关键词
    invalid_keywords = ['未识别', 'unknown', 'unidentified', '待定', 'tbd']
    for keyword in invalid_keywords:
        if keyword.lower() in value.lower():
            return None
    
    # CCF 有效值
    ccf_valid = ['A', 'B', 'C']
    # CORE 有效值
    core_valid = ['A*', 'A', 'B', 'C']
    
    # 如果是有效值，直接返回
    if value in ccf_valid + core_valid:
        return value
    
    # 其他所有情况返回 None
    return None


# ==================== 作者相关 ====================
class AuthorBase(BaseModel):
    """作者基础模型"""
    name: str = Field(..., description="作者姓名")
    institution: Optional[str] = Field(None, description="所属机构")
    profile_url: Optional[str] = Field(None, description="个人主页URL")
    honors: Optional[List[str]] = Field(default=[], description="荣誉列表")
    is_big_shot: bool = Field(default=False, description="是否为大佬")


class AuthorResponse(AuthorBase):
    """作者响应模型"""
    id: int = Field(..., description="作者ID")
    is_first_author: bool = Field(default=False, description="是否为第一作者")
    is_corresponding_author: bool = Field(default=False, description="是否为通讯作者")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True


# ==================== 论文相关 ====================
class PaperBase(BaseModel):
    """论文基础模型"""
    title: str = Field(..., description="论文标题")
    year: Optional[int] = Field(None, description="发表年份")
    venue: Optional[str] = Field(None, description="发表会议/期刊")
    ccf_rank: Optional[str] = Field(None, description="CCF评级: A/B/C")
    core_rank: Optional[str] = Field(None, description="CORE评级: A*/A/B/C")
    abstract: Optional[str] = Field(None, description="摘要")
    doi: Optional[str] = Field(None, description="DOI")
    is_read: bool = Field(default=False, description="是否已读")
    
    @field_validator('ccf_rank', 'core_rank', mode='before')
    @classmethod
    def validate_rank(cls, v):
        """验证并规范化评级字段"""
        return normalize_rank_value(v)


class PaperCreate(PaperBase):
    """创建论文请求模型"""
    author_ids: Optional[List[int]] = Field(default=[], description="作者ID列表")
    
    @field_validator('ccf_rank', 'core_rank', mode='before')
    @classmethod
    def validate_rank(cls, v):
        """验证并规范化评级字段"""
        return normalize_rank_value(v)


class PaperUpdate(BaseModel):
    """更新论文请求模型"""
    title: Optional[str] = Field(None, description="论文标题")
    year: Optional[int] = Field(None, description="发表年份")
    venue: Optional[str] = Field(None, description="发表会议/期刊")
    ccf_rank: Optional[str] = Field(None, description="CCF评级")
    core_rank: Optional[str] = Field(None, description="CORE评级")
    citation_count: Optional[int] = Field(None, description="引用次数")
    abstract: Optional[str] = Field(None, description="摘要")
    doi: Optional[str] = Field(None, description="DOI")
    is_read: Optional[bool] = Field(None, description="是否已读")
    
    @field_validator('ccf_rank', 'core_rank', mode='before')
    @classmethod
    def validate_rank(cls, v):
        """验证并规范化评级字段"""
        return normalize_rank_value(v)


class AuthorRoleUpdate(BaseModel):
    """作者角色更新模型"""
    author_id: int = Field(..., description="作者ID")
    is_first_author: Optional[bool] = Field(None, description="是否为第一作者")
    is_corresponding_author: Optional[bool] = Field(None, description="是否为通讯作者")


class PaperManualOverride(BaseModel):
    """论文人工覆写请求模型 - 支持完整元数据编辑和作者角色调整"""
    # 论文元数据
    title: Optional[str] = Field(None, description="论文标题")
    year: Optional[int] = Field(None, description="发表年份")
    venue: Optional[str] = Field(None, description="发表会议/期刊")
    ccf_rank: Optional[str] = Field(None, description="CCF评级 (手动覆写)")
    core_rank: Optional[str] = Field(None, description="CORE评级 (手动覆写)")
    abstract: Optional[str] = Field(None, description="摘要")
    doi: Optional[str] = Field(None, description="DOI")
    # 作者角色调整
    authors_roles: Optional[List[AuthorRoleUpdate]] = Field(None, description="作者角色更新列表")
    # 覆写标记
    override_venue_rank: bool = Field(default=False, description="是否覆写 venue 自动匹配的评级")
    
    @field_validator('ccf_rank', 'core_rank', mode='before')
    @classmethod
    def validate_rank(cls, v):
        """验证并规范化评级字段"""
        return normalize_rank_value(v)


class PaperResponse(PaperBase):
    """论文响应模型"""
    id: int = Field(..., description="论文ID")
    citation_count: int = Field(default=0, description="总引用次数")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    authors: List[AuthorResponse] = Field(default=[], description="作者列表")
    
    class Config:
        from_attributes = True


class PaperListResponse(BaseModel):
    """论文列表响应模型"""
    papers: List[PaperResponse] = Field(..., description="论文列表")
    total: int = Field(..., description="总数")
    page: int = Field(default=1, description="当前页")
    page_size: int = Field(default=20, description="每页数量")


# ==================== 引用相关 ====================
class CitationAuthorResponse(BaseModel):
    """引用作者响应模型"""
    id: int = Field(..., description="作者ID")
    name: str = Field(..., description="作者姓名")
    institution: Optional[str] = Field(None, description="所属机构")
    is_big_shot: bool = Field(default=False, description="是否为大佬")
    honors: List[str] = Field(default=[], description="荣誉列表")
    author_order: int = Field(default=1, description="作者顺序")
    
    class Config:
        from_attributes = True


class CitationResponse(BaseModel):
    """引用响应模型"""
    id: int = Field(..., description="引用ID")
    original_paper_id: int = Field(..., description="被引用论文ID")
    citing_paper_title: str = Field(..., description="引用论文标题")
    citing_paper_venue: Optional[str] = Field(None, description="引用论文发表场所")
    citing_year: Optional[int] = Field(None, description="引用年份")
    citing_doi: Optional[str] = Field(None, description="引用论文DOI")
    authors: List[CitationAuthorResponse] = Field(default=[], description="引用论文作者列表")
    created_at: datetime = Field(..., description="创建时间")
    
    class Config:
        from_attributes = True


class CitationDetailResponse(BaseModel):
    """引用详情响应模型"""
    paper: PaperResponse = Field(..., description="被引用论文信息")
    citations: List[CitationResponse] = Field(..., description="引用列表")
    total_citations: int = Field(..., description="总引用次数")
    big_shot_citations: int = Field(..., description="大佬引用次数")


# ==================== 仪表盘统计 ====================
class DashboardStats(BaseModel):
    """仪表盘统计数据"""
    total_papers: int = Field(default=0, description="论文总数")
    total_citations: int = Field(default=0, description="总引用量")
    big_shot_citations: int = Field(default=0, description="大佬引用次数")
    ccf_a_papers: int = Field(default=0, description="CCF A类论文数")
    ccf_b_papers: int = Field(default=0, description="CCF B类论文数")
    ccf_c_papers: int = Field(default=0, description="CCF C类论文数")
    core_a_star_papers: int = Field(default=0, description="CORE A*类论文数")
    core_a_papers: int = Field(default=0, description="CORE A类论文数")
    core_b_papers: int = Field(default=0, description="CORE B类论文数")
    core_c_papers: int = Field(default=0, description="CORE C类论文数")
    recent_citations: List[dict] = Field(default=[], description="最近引用趋势")


# ==================== 通用响应 ====================
class ApiResponse(BaseModel):
    """通用API响应模型"""
    code: int = Field(default=200, description="状态码")
    message: str = Field(default="success", description="消息")
    data: Optional[Any] = Field(None, description="数据")


# ==================== 同步相关 ====================
class SyncResponse(BaseModel):
    """同步响应模型"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="消息")
    papers_synced: int = Field(default=0, description="同步论文数")
    citations_synced: int = Field(default=0, description="同步引用数")