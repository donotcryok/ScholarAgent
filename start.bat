@echo off
chcp 65001 >nul
title Scholar Agent 启动器

echo ========================================
echo   Scholar Agent 启动中...
echo ========================================
echo.

REM 获取当前目录
cd /d "%~dp0"

REM 启动后端
echo [1/3] 正在启动后端服务...
cd backend
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo [警告] 虚拟环境不存在，使用系统Python
)
start /b python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
cd ..

REM 等待后端启动
echo [2/3] 等待后端服务就绪...
timeout /t 3 /nobreak >nul

REM 启动前端服务器
echo [3/3] 正在启动前端服务...
cd frontend\dist
start /b python -m http.server 3000
cd ..\..

REM 等待前端启动
timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   Scholar Agent 已启动！
echo   前端地址: http://localhost:3000
echo   后端API: http://localhost:8000
echo ========================================
echo.

REM 打开浏览器
start http://localhost:3000

echo 按任意键停止服务...
pause >nul

REM 停止服务
taskkill /f /im python.exe 2>nul
echo 服务已停止