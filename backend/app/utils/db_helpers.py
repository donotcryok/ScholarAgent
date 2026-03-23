"""
数据库查询辅助工具函数
提供常用的查询模式，减少重复代码
"""
from typing import Optional, List, TypeVar, Generic, Type
from sqlalchemy.orm import Session
from app.models.models import Paper, Author, Citation, ChatHistory, Tag, Category, Scholar, SystemSettings

# 泛型类型，用于类型提示
T = TypeVar('T', bound=object)


class DBQueryHelper:
    """数据库查询辅助类 - 封装常用查询模式"""

    @staticmethod
    def get_by_id(db: Session, model: Type[T], obj_id: int) -> Optional[T]:
        """通过 ID 查询单个对象

        Args:
            db: 数据库会话
            model: 模型类
            obj_id: 对象 ID

        Returns:
            找到的对象，不存在则返回 None
        """
        return db.query(model).filter(model.id == obj_id).first()

    @staticmethod
    def get_by_field(db: Session, model: Type[T], field_name: str, value: any) -> Optional[T]:
        """通过指定字段查询单个对象

        Args:
            db: 数据库会话
            model: 模型类
            field_name: 字段名
            value: 字段值

        Returns:
            找到的对象，不存在则返回 None
        """
        return db.query(model).filter(getattr(model, field_name) == value).first()

    @staticmethod
    def get_or_none(db: Session, model: Type[T], obj_id: int) -> Optional[T]:
        """安全获取对象，不存在返回 None（别名方法，语义更清晰）

        Args:
            db: 数据库会话
            model: 模型类
            obj_id: 对象 ID

        Returns:
            找到的对象，不存在则返回 None
        """
        return DBQueryHelper.get_by_id(db, model, obj_id)

    @staticmethod
    def exists(db: Session, model: Type[T], obj_id: int) -> bool:
        """检查对象是否存在

        Args:
            db: 数据库会话
            model: 模型类
            obj_id: 对象 ID

        Returns:
            存在返回 True，否则返回 False
        """
        return db.query(model).filter(model.id == obj_id).first() is not None

    @staticmethod
    def exists_by_field(db: Session, model: Type[T], field_name: str, value: any) -> bool:
        """通过指定字段检查对象是否存在

        Args:
            db: 数据库会话
            model: 模型类
            field_name: 字段名
            value: 字段值

        Returns:
            存在返回 True，否则返回 False
        """
        return db.query(model).filter(getattr(model, field_name) == value).first() is not None

    @staticmethod
    def get_or_404(db: Session, model: Type[T], obj_id: int, detail: str = "Resource not found") -> T:
        """获取对象，不存在则抛出 404 错误

        Args:
            db: 数据库会话
            model: 模型类
            obj_id: 对象 ID
            detail: 错误详情

        Returns:
            找到的对象

        Raises:
            ValueError: 对象不存在时抛出
        """
        obj = db.query(model).filter(model.id == obj_id).first()
        if not obj:
            raise ValueError(detail)
        return obj


# 针对特定模型的便捷查询函数
class PaperQuery:
    """论文相关查询"""

    @staticmethod
    def get_by_id(db: Session, paper_id: int) -> Optional[Paper]:
        """获取论文"""
        return DBQueryHelper.get_by_id(db, Paper, paper_id)

    @staticmethod
    def get_by_title(db: Session, title: str) -> Optional[Paper]:
        """通过标题获取论文"""
        return DBQueryHelper.get_by_field(db, Paper, 'title', title)

    @staticmethod
    def search_by_title(db: Session, keyword: str) -> List[Paper]:
        """通过关键词搜索论文"""
        return db.query(Paper).filter(Paper.title.ilike(f'%{keyword}%')).all()

    @staticmethod
    def exists(db: Session, paper_id: int) -> bool:
        """检查论文是否存在"""
        return DBQueryHelper.exists(db, Paper, paper_id)


class AuthorQuery:
    """作者相关查询"""

    @staticmethod
    def get_by_id(db: Session, author_id: int) -> Optional[Author]:
        """获取作者"""
        return DBQueryHelper.get_by_id(db, Author, author_id)

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Author]:
        """通过姓名获取作者（精确匹配）"""
        return DBQueryHelper.get_by_field(db, Author, 'name', name)

    @staticmethod
    def get_big_shots(db: Session) -> List[Author]:
        """获取所有大佬作者"""
        return db.query(Author).filter(Author.is_big_shot == True).all()


class ChatHistoryQuery:
    """对话历史相关查询"""

    @staticmethod
    def get_by_paper_id(db: Session, paper_id: int) -> List[ChatHistory]:
        """获取论文的所有对话历史"""
        return db.query(ChatHistory).filter(
            ChatHistory.paper_id == paper_id
        ).order_by(ChatHistory.created_at.asc()).all()

    @staticmethod
    def clear_by_paper_id(db: Session, paper_id: int) -> int:
        """清空论文的对话历史"""
        return db.query(ChatHistory).filter(
            ChatHistory.paper_id == paper_id
        ).delete()


class TagQuery:
    """标签相关查询"""

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Tag]:
        """通过名称获取标签"""
        return DBQueryHelper.get_by_field(db, Tag, 'name', name)

    @staticmethod
    def get_all(db: Session) -> List[Tag]:
        """获取所有标签"""
        return db.query(Tag).order_by(Tag.name).all()

    @staticmethod
    def exists_by_name(db: Session, name: str) -> bool:
        """检查标签名称是否存在"""
        return DBQueryHelper.exists_by_field(db, Tag, 'name', name)


class CategoryQuery:
    """分类相关查询"""

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Category]:
        """通过名称获取分类"""
        return DBQueryHelper.get_by_field(db, Category, 'name', name)

    @staticmethod
    def get_children(db: Session, parent_id: int) -> List[Category]:
        """获取子分类"""
        return db.query(Category).filter(Category.parent_id == parent_id).all()

    @staticmethod
    def exists_by_name(db: Session, name: str, exclude_id: Optional[int] = None) -> bool:
        """检查分类名称是否存在（排除指定 ID）"""
        query = db.query(Category).filter(Category.name == name)
        if exclude_id:
            query = query.filter(Category.id != exclude_id)
        return query.first() is not None


class ScholarQuery:
    """学者相关查询"""

    @staticmethod
    def get_by_id(db: Session, scholar_id: int) -> Optional[Scholar]:
        """获取学者"""
        return DBQueryHelper.get_by_id(db, Scholar, scholar_id)

    @staticmethod
    def get_by_name(db: Session, name: str) -> Optional[Scholar]:
        """通过姓名获取学者"""
        return DBQueryHelper.get_by_field(db, Scholar, 'name', name)

    @staticmethod
    def exists_by_name(db: Session, name: str) -> bool:
        """检查学者姓名是否存在"""
        return DBQueryHelper.exists_by_field(db, Scholar, 'name', name)


class CitationQuery:
    """引用相关查询"""

    @staticmethod
    def get_by_paper_id(db: Session, paper_id: int) -> List[Citation]:
        """获取论文的所有引用"""
        return db.query(Citation).filter(
            Citation.original_paper_id == paper_id
        ).order_by(Citation.created_at.desc()).all()