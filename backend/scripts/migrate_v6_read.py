#!/usr/bin/env python3
"""
V6.0.0 数据库迁移脚本
添加 is_read 字段到 papers 表
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import text
from app.database import engine, SessionLocal


def migrate_add_is_read():
    """添加 is_read 字段到 papers 表"""
    print("🔄 开始迁移: 添加 is_read 字段...")
    
    with engine.connect() as conn:
        # 检查字段是否已存在
        result = conn.execute(text("PRAGMA table_info(papers)"))
        columns = [row[1] for row in result.fetchall()]
        
        if 'is_read' in columns:
            print("✅ is_read 字段已存在，跳过迁移")
            return
        
        # 添加 is_read 字段
        conn.execute(text("""
            ALTER TABLE papers 
            ADD COLUMN is_read BOOLEAN DEFAULT 0
        """))
        conn.commit()
        
        # 创建索引
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_papers_is_read 
            ON papers(is_read)
        """))
        conn.commit()
        
        print("✅ 成功添加 is_read 字段和索引")


def verify_migration():
    """验证迁移结果"""
    print("\n🔍 验证迁移结果...")
    
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(papers)"))
        columns = {row[1]: row[2] for row in result.fetchall()}
        
        if 'is_read' in columns:
            print(f"  ✅ is_read 字段存在，类型: {columns['is_read']}")
        else:
            print("  ❌ is_read 字段不存在")
            return False
        
        # 检查索引
        result = conn.execute(text("""
            SELECT name FROM sqlite_master 
            WHERE type='index' AND tbl_name='papers'
        """))
        indexes = [row[0] for row in result.fetchall()]
        
        if 'ix_papers_is_read' in indexes:
            print("  ✅ ix_papers_is_read 索引存在")
        else:
            print("  ⚠️ ix_papers_is_read 索引不存在")
        
        return True


def main():
    """主函数"""
    print("=" * 50)
    print("Scholar Agent V6.0.0 数据库迁移")
    print("=" * 50)
    
    try:
        migrate_add_is_read()
        verify_migration()
        print("\n🎉 迁移完成!")
    except Exception as e:
        print(f"\n❌ 迁移失败: {e}")
        raise


if __name__ == "__main__":
    main()