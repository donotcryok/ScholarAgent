# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Scholar Agent Standalone Launcher
This creates a single exe that includes everything needed to run the application.
"""

import os
import sys
from pathlib import Path

block_cipher = None

# 获取项目根目录
project_root = Path(SPECPATH).parent
backend_path = str(project_root / 'backend')

# 收集后端文件
backend_app = str(project_root / 'backend' / 'app')
backend_data = str(project_root / 'backend' / 'data')

# 收集前端文件
frontend_dist = str(project_root / 'frontend' / 'dist')

print(f"[SPEC] Project root: {project_root}")
print(f"[SPEC] Backend path: {backend_path}")
print(f"[SPEC] Backend app: {backend_app}")
print(f"[SPEC] Frontend dist: {frontend_dist}")

a = Analysis(
    ['launcher.py'],
    pathex=[
        str(project_root),  # 项目根目录
        backend_path,       # backend目录 - 关键！让PyInstaller能找到app模块
        backend_app,        # backend/app目录
    ],
    binaries=[],
    datas=[
        # 后端应用代码
        (backend_app, 'backend/app'),
        # 后端数据（数据库）
        (backend_data, 'backend/data'),
        # 前端静态文件
        (frontend_dist, 'frontend/dist'),
    ],
    hiddenimports=[
        # GUI
        'tkinter',
        'tkinter.ttk',
        # Uvicorn
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.http.h11_impl',
        'uvicorn.protocols.http.httptools_impl',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.protocols.websockets.websockets_impl',
        'uvicorn.protocols.websockets.wsproto_impl',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        # FastAPI & Starlette
        'fastapi',
        'fastapi.applications',
        'fastapi.routing',
        'fastapi.dependencies',
        'fastapi.middleware',
        'starlette',
        'starlette.applications',
        'starlette.responses',
        'starlette.routing',
        'starlette.middleware',
        'starlette.middleware.cors',
        'starlette.requests',
        'starlette.exceptions',
        'starlette.status',
        # Database
        'sqlalchemy',
        'sqlalchemy.orm',
        'sqlalchemy.ext',
        'sqlalchemy.ext.declarative',
        'sqlalchemy.sql',
        'sqlalchemy.sql.schema',
        'sqlalchemy.dialects',
        'sqlalchemy.dialects.sqlite',
        # Pydantic
        'pydantic',
        'pydantic.fields',
        'pydantic.main',
        'pydantic.types',
        # Logging
        'loguru',
        # HTTP
        'anyio',
        'anyio._backends',
        'anyio._backends._asyncio',
        'httpcore',
        'httpcore._backends',
        'httpcore._backends.sync',
        'httpcore._backends.auto',
        'httpx',
        'h11',
        'httptools',
        # App modules - 关键！必须显式声明
        'app',
        'app.config',
        'app.database',
        'app.main',
        'app.models',
        'app.models.models',
        'app.schemas',
        'app.schemas.schemas',
        'app.routers',
        'app.routers.papers',
        'app.routers.citations',
        'app.routers.dashboard',
        'app.routers.sync',
        'app.scraper',
        'app.scraper.base',
        'app.scraper.google_scholar',
        'app.scraper.homepage',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='ScholarAgent',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)