@echo off
chcp 65001 >nul
echo ========================================
echo   Scholar Agent 打包脚本
echo ========================================
echo.

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.9+
    pause
    exit /b 1
)

REM 检查PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [信息] 正在安装PyInstaller...
    pip install pyinstaller
)

REM 检查后端虚拟环境
if not exist "backend\venv\Scripts\python.exe" (
    echo [信息] 正在创建后端虚拟环境...
    cd backend
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
    cd ..
)

REM 初始化数据库（如果不存在）
if not exist "backend\data\scholar.db" (
    echo [信息] 正在初始化数据库...
    cd backend
    call venv\Scripts\activate
    python scripts\init_db.py
    cd ..
)

REM 检查前端构建
if not exist "frontend\dist\index.html" (
    echo [信息] 正在构建前端...
    cd frontend
    call npm install
    call npm run build
    cd ..
)

REM 构建启动器exe
echo [信息] 正在构建启动器...
cd launcher
pyinstaller --clean launcher.spec
cd ..

REM 创建发布目录
echo [信息] 正在创建发布包...
if exist "release\ScholarAgent" rmdir /s /q "release\ScholarAgent"
mkdir "release\ScholarAgent"

REM 复制启动器exe
copy "dist\ScholarAgent.exe" "release\ScholarAgent\" >nul

REM 复制后端
xcopy "backend\app" "release\ScholarAgent\backend\app\" /E /I /Q >nul
xcopy "backend\data" "release\ScholarAgent\backend\data\" /E /I /Q >nul
copy "backend\requirements.txt" "release\ScholarAgent\backend\" >nul

REM 创建后端虚拟环境（复制）
xcopy "backend\venv" "release\ScholarAgent\backend\venv\" /E /I /Q >nul

REM 复制前端
xcopy "frontend\dist" "release\ScholarAgent\frontend\dist\" /E /I /Q >nul

REM 复制文档
xcopy "docs" "release\ScholarAgent\docs\" /E /I /Q >nul
copy "README.md" "release\ScholarAgent\" >nul

REM 创建启动脚本（备用）
echo @echo off > "release\ScholarAgent\start.bat"
echo cd /d "%%~dp0backend" >> "release\ScholarAgent\start.bat"
echo call venv\Scripts\activate >> "release\ScholarAgent\start.bat"
echo start /b python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 >> "release\ScholarAgent\start.bat"
echo cd /d "%%~dp0frontend\dist" >> "release\ScholarAgent\start.bat"
echo start /b python -m http.server 3000 >> "release\ScholarAgent\start.bat"
echo timeout /t 3 /nobreak ^>nul >> "release\ScholarAgent\start.bat"
echo start http://localhost:3000 >> "release\ScholarAgent\start.bat"
echo pause >> "release\ScholarAgent\start.bat"

REM 打包为zip
echo [信息] 正在打包为zip...
cd release
powershell -Command "Compress-Archive -Path 'ScholarAgent' -DestinationPath 'ScholarAgent.zip' -Force"
cd ..

echo.
echo ========================================
echo   打包完成！
echo   输出文件: release\ScholarAgent.zip
echo ========================================
pause