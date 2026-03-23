"""
LLM Prompt 模板管理
集中管理所有 LLM prompt，便于维护和优化
"""
from typing import Optional, List, Dict, Any
from string import Template


class PromptTemplate:
    """Prompt 模板基类"""
    
    @staticmethod
    def format(template: str, **kwargs) -> str:
        """格式化模板"""
        return template.format(**kwargs)


class PaperSummaryPrompt(PromptTemplate):
    """论文总结 Prompt 模板"""
    
    # 系统角色定义
    SYSTEM_ROLE = """你是一位资深的学术研究助手，擅长快速阅读和分析学术论文。
你的任务是帮助研究者快速理解论文的核心内容。"""

    # JSON 紧箍咒（强制 JSON 输出）
    JSON_CONSTRAINT = """
【重要约束】
1. 你必须且只能返回一个有效的 JSON 对象
2. 不要输出任何其他文字、解释或 markdown 标记
3. JSON 必须符合以下格式，不要添加额外字段
4. 如果无法分析，返回 {"error": "原因"}"""

    # 主模板
    TEMPLATE = """请分析以下论文，提取关键信息。

论文信息：
- 标题：{title}
{venue_line}
{year_line}
{abstract_line}

请返回 JSON 格式的分析结果：
{{
    "keywords": ["关键词1", "关键词2", "关键词3"],
    "one_line_summary": "一句话总结（30字以内）",
    "detailed_analysis": "详细分析（包含创新点、方法、应用场景，200字以内）"
}}

{json_constraint}

正确示例：
{{"keywords": ["深度学习", "图像识别", "卷积神经网络"], "one_line_summary": "提出新的图像识别方法。", "detailed_analysis": "创新点在于...，适用于...场景。"}}"""

    @classmethod
    def build(
        cls,
        title: str,
        venue: Optional[str] = None,
        year: Optional[int] = None,
        abstract: Optional[str] = None
    ) -> str:
        """构建论文总结 Prompt
        
        Args:
            title: 论文标题
            venue: 发表场所
            year: 发表年份
            abstract: 摘要
        
        Returns:
            格式化后的 Prompt
        """
        venue_line = f"- 发表于：{venue}" if venue else ""
        year_line = f"- 年份：{year}" if year else ""
        abstract_line = f"- 摘要：{abstract[:500]}..." if abstract else ""
        
        return cls.TEMPLATE.format(
            title=title,
            venue_line=venue_line,
            year_line=year_line,
            abstract_line=abstract_line,
            json_constraint=cls.JSON_CONSTRAINT
        )


class PaperChatPrompt(PromptTemplate):
    """论文对话 Prompt 模板"""
    
    # 系统角色
    SYSTEM_ROLE = """你是一位专业的学术研究助手，正在与研究者讨论一篇论文。
请基于论文内容回答问题，提供专业、准确的见解。
如果问题超出论文范围，请诚实说明。"""

    # 对话模板
    TEMPLATE = """你是一位专业的学术研究助手，正在与研究者讨论论文。

论文信息：
- 标题：{title}
{venue_line}
{year_line}
{abstract_line}

{history_section}

用户问题：{user_message}

请提供专业、有帮助的回答。如果问题与论文无关，请礼貌地引导话题。"""

    @classmethod
    def build(
        cls,
        title: str,
        user_message: str,
        venue: Optional[str] = None,
        year: Optional[int] = None,
        abstract: Optional[str] = None,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """构建论文对话 Prompt
        
        Args:
            title: 论文标题
            user_message: 用户消息
            venue: 发表场所
            year: 发表年份
            abstract: 摘要
            chat_history: 对话历史
        
        Returns:
            格式化后的 Prompt
        """
        venue_line = f"- 发表于：{venue}" if venue else ""
        year_line = f"- 年份：{year}" if year else ""
        abstract_line = f"- 摘要：{abstract[:500]}..." if abstract else ""
        
        # 构建历史对话
        history_section = ""
        if chat_history:
            history_lines = []
            for msg in chat_history[-6:]:  # 最多保留 6 轮对话
                role = "用户" if msg.get("role") == "user" else "助手"
                history_lines.append(f"{role}：{msg.get('content', '')}")
            history_section = "历史对话：\n" + "\n".join(history_lines) + "\n"
        
        return cls.TEMPLATE.format(
            title=title,
            venue_line=venue_line,
            year_line=year_line,
            abstract_line=abstract_line,
            history_section=history_section,
            user_message=user_message
        )


class MetadataExtractionPrompt(PromptTemplate):
    """元数据提取 Prompt 模板"""
    
    SYSTEM_ROLE = """你是一位学术论文元数据提取专家。
从给定的文本中准确提取论文的标题、作者、年份、发表场所等信息。"""

    TEMPLATE = """请从以下文本中提取论文元数据。

文本内容：
{text}

请返回 JSON 格式：
{{
    "title": "论文标题",
    "authors": ["作者1", "作者2"],
    "year": 2024,
    "venue": "发表场所",
    "doi": "DOI（如果有）",
    "abstract": "摘要（如果有）"
}}

{json_constraint}"""

    JSON_CONSTRAINT = """
【重要约束】
1. 只返回 JSON，不要其他文字
2. 如果某字段无法提取，设为 null
3. 标题和作者是必需字段"""

    @classmethod
    def build(cls, text: str) -> str:
        """构建元数据提取 Prompt"""
        return cls.TEMPLATE.format(
            text=text[:2000],  # 限制文本长度
            json_constraint=cls.JSON_CONSTRAINT
        )


class AuthorExtractionPrompt(PromptTemplate):
    """作者信息提取 Prompt 模板"""
    
    SYSTEM_ROLE = """你是一位学术作者信息提取专家。
从论文文本中准确识别作者姓名和机构信息。"""

    TEMPLATE = """请从以下论文信息中提取作者信息。

论文标题：{title}
作者文本：{authors_text}

请返回 JSON 格式：
{{
    "authors": [
        {{
            "name": "作者姓名",
            "institution": "所属机构（如果有）",
            "is_corresponding": false
        }}
    ]
}}

{json_constraint}"""

    JSON_CONSTRAINT = """
【重要约束】
1. 只返回 JSON
2. 作者姓名必须准确
3. 如果无法确定机构，设为 null"""

    @classmethod
    def build(cls, title: str, authors_text: str) -> str:
        """构建作者提取 Prompt"""
        return cls.TEMPLATE.format(
            title=title,
            authors_text=authors_text[:500],
            json_constraint=cls.JSON_CONSTRAINT
        )


class HonorExtractionPrompt(PromptTemplate):
    """荣誉信息提取 Prompt 模板"""
    
    SYSTEM_ROLE = """你是一位学术荣誉识别专家。
从学者主页或简历文本中识别学术荣誉和奖项。"""

    TEMPLATE = """请从以下文本中识别学者的学术荣誉。

文本内容：
{text}

请识别以下类型的荣誉：
- 院士（中国科学院、中国工程院、IEEE Fellow、ACM Fellow 等）
- 国家级人才计划（长江学者、杰青、优青等）
- 重要奖项（国家科学技术奖、何梁何利奖等）
- 其他重要学术荣誉

请返回 JSON 格式：
{{
    "honors": [
        {{
            "name": "荣誉名称",
            "year": "获得年份（如果有）",
            "category": "类别（院士/人才计划/奖项/其他）"
        }}
    ],
    "is_big_shot": true/false
}}

{json_constraint}"""

    JSON_CONSTRAINT = """
【重要约束】
1. 只返回 JSON
2. is_big_shot 为 true 表示该学者具有重要学术地位（院士、Fellow 等）
3. 荣誉名称要准确完整"""

    @classmethod
    def build(cls, text: str) -> str:
        """构建荣誉提取 Prompt"""
        return cls.TEMPLATE.format(
            text=text[:3000],
            json_constraint=cls.JSON_CONSTRAINT
        )


# Prompt 模板注册表
PROMPT_TEMPLATES = {
    "paper_summary": PaperSummaryPrompt,
    "paper_chat": PaperChatPrompt,
    "metadata_extraction": MetadataExtractionPrompt,
    "author_extraction": AuthorExtractionPrompt,
    "honor_extraction": HonorExtractionPrompt,
}


def get_prompt_template(name: str) -> type:
    """获取 Prompt 模板类
    
    Args:
        name: 模板名称
    
    Returns:
        Prompt 模板类
    
    Raises:
        ValueError: 模板不存在
    """
    if name not in PROMPT_TEMPLATES:
        raise ValueError(f"未知的 Prompt 模板: {name}，可用模板: {list(PROMPT_TEMPLATES.keys())}")
    return PROMPT_TEMPLATES[name]


def list_prompt_templates() -> List[str]:
    """列出所有可用的 Prompt 模板"""
    return list(PROMPT_TEMPLATES.keys())