#!/usr/bin/env python3
"""
数据库 Schema 热修复脚本
用于修复 v5.0.0 新增字段缺失的问题

使用方法:
    cd backend
    ./venv/bin/python scripts/hotfix_db.py
"""
import sqlite3
import os
import sys

# 数据库文件路径 - 尝试多个可能的位置
possible_db_paths = [
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "scholar_agent.db"),
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "scholar.db"),
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "scholar_agent.db"),
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "scholar.db"),
]

db_path = None
for path in possible_db_paths:
    if os.path.exists(path):
        db_path = path
        break

if not db_path:
    # 如果数据库文件不存在，尝试创建
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "scholar_agent.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    print(f"📦 数据库文件不存在，将在以下位置创建: {db_path}")
else:
    print(f"📦 找到数据库文件: {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查 papers 表是否存在
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='papers'")
    if not cursor.fetchone():
        print("⚠️ papers 表不存在，将创建完整表结构...")
        # 创建完整的 papers 表
        cursor.execute("""
            CREATE TABLE papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title VARCHAR(500) NOT NULL,
                year INTEGER,
                venue VARCHAR(200),
                ccf_rank VARCHAR(2),
                core_rank VARCHAR(3),
                citation_count INTEGER DEFAULT 0,
                abstract TEXT,
                doi VARCHAR(100),
                authors_list TEXT,
                research_fields TEXT,
                auto_rank_confidence INTEGER,
                source_url VARCHAR(500),
                pdf_path VARCHAR(500),
                s2_paper_id VARCHAR(100),
                publisher VARCHAR(200),
                keywords TEXT,
                data_source VARCHAR(50),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✅ papers 表创建成功！")
        conn.commit()
        conn.close()
        print("🎉 数据库 Schema 热修复完成！")
        sys.exit(0)

    # 根据最新的 models.py，列出所有可能缺失的新列
    columns_to_add = [
        ("pdf_path", "VARCHAR(500)"),
        ("s2_paper_id", "VARCHAR(100)"),
        ("publisher", "VARCHAR(200)"),
        ("keywords", "TEXT"),
        ("data_source", "VARCHAR(50)"),
        ("research_fields", "TEXT"),
        ("authors_list", "TEXT"),
        ("auto_rank_confidence", "INTEGER"),
        ("source_url", "VARCHAR(500)"),
    ]

    added_count = 0
    for col_name, col_type in columns_to_add:
        try:
            cursor.execute(f"ALTER TABLE papers ADD COLUMN {col_name} {col_type}")
            print(f"✅ 成功添加列: {col_name} ({col_type})")
            added_count += 1
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e).lower():
                print(f"ℹ️  列已存在，跳过: {col_name}")
            else:
                print(f"❌ 发生错误 ({col_name}): {e}")

    conn.commit()
    conn.close()
    
    print("=" * 50)
    print(f"🎉 数据库 Schema 热修复完成！新增 {added_count} 个字段")
    print("=" * 50)
    
except Exception as e:
    print(f"🚨 致命错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)