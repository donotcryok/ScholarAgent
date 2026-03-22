@echo off
REM ============================================
REM Scholar Agent 自动化测试脚本 (Windows)
REM ============================================

setlocal enabledelayedexpansion

REM 项目路径
set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."
set "BACKEND_DIR=%PROJECT_ROOT%\backend"
set "REPORTS_DIR=%SCRIPT_DIR%reports"
set "TESTS_DIR=%SCRIPT_DIR%tests"

REM 测试服务器配置
set "TEST_PORT=8765"
set "TEST_HOST=127.0.0.1"

REM 日志文件
set "LOG_FILE=%REPORTS_DIR%\test_result.log"

echo ============================================
echo   Scholar Agent 自动化测试流水线
echo ============================================
echo.

REM 创建报告目录
if not exist "%REPORTS_DIR%" mkdir "%REPORTS_DIR%"

REM 步骤1: 检查 Python 环境
echo [1/6] 检查 Python 环境...
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo   [OK] %PYTHON_VERSION%

REM 步骤2: 检查并激活虚拟环境
echo [2/6] 检查虚拟环境...
set "VENV_PATH=%BACKEND_DIR%\venv"
if not exist "%VENV_PATH%" (
    echo   创建虚拟环境...
    python -m venv "%VENV_PATH%"
)

REM 激活虚拟环境
call "%VENV_PATH%\Scripts\activate.bat"
echo   [OK] 虚拟环境已激活

REM 步骤3: 安装测试依赖
echo [3/6] 安装测试依赖...
pip install --quiet --upgrade pip
pip install --quiet pytest pytest-asyncio httpx tenacity

REM 确保项目依赖也已安装
if exist "%BACKEND_DIR%\requirements.txt" (
    pip install --quiet -r "%BACKEND_DIR%\requirements.txt"
)
echo   [OK] 依赖安装完成

REM 步骤4: 检查环境变量
echo [4/6] 检查环境变量...
if "%SERPAPI_KEY%"=="" (
    echo   [!] SERPAPI_KEY 未设置 ^(Google Scholar 测试将使用降级模式^)
)
if "%GLM_API_KEY%"=="" (
    echo   [!] GLM_API_KEY 未设置 ^(荣誉识别测试将使用关键词匹配兜底^)
)
if not "%SERPAPI_KEY%"=="" if not "%GLM_API_KEY%"=="" (
    echo   [OK] 所有 API Key 已配置
)

REM 步骤5: 运行测试
echo [5/6] 运行自动化测试...
echo.

REM 清理可能存在的旧进程
taskkill /F /FI "WINDOWTITLE eq uvicorn*" >nul 2>&1
timeout /t 1 /nobreak >nul

REM 设置测试环境变量
set TESTING=true
set PYTHONPATH=%BACKEND_DIR%;%PYTHONPATH%

REM 运行 pytest
cd /d "%PROJECT_ROOT%"
pytest "%TESTS_DIR%" -v --tb=short --asyncio-mode=auto 2>&1 | tee "%LOG_FILE%"

set PYTEST_EXIT_CODE=%ERRORLEVEL%

REM 步骤6: 清理
echo.
echo [6/6] 清理测试环境...
taskkill /F /FI "WINDOWTITLE eq uvicorn*" >nul 2>&1
echo   [OK] 测试进程已清理

REM 输出结果
echo.
echo ============================================
if %PYTEST_EXIT_CODE% equ 0 (
    echo   [OK] 所有测试通过！
) else (
    echo   [!] 部分测试失败，请查看日志
)
echo ============================================
echo.
echo 测试报告已保存至: %LOG_FILE%

exit /b %PYTEST_EXIT_CODE%