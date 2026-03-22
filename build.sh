#!/bin/bash
# Scholar Agent 打包脚本 (Linux/Mac)
# 修复版本：包含完整的环境检查、错误处理和依赖安装

set -e  # 任何命令失败时立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

echo "========================================"
echo "  Scholar Agent 打包脚本"
echo "========================================"
echo ""

# 检查Python3
print_info "检查Python环境..."
if ! command -v python3 &> /dev/null; then
    print_error "未找到 python3，请先安装 Python 3.9+"
    exit 1
fi
print_info "Python版本: $(python3 --version)"

# 检查并创建后端虚拟环境
print_info "检查后端虚拟环境..."
if [ ! -d "backend/venv" ]; then
    print_info "正在创建后端虚拟环境..."
    cd backend
    python3 -m venv venv || {
        print_error "创建虚拟环境失败"
        exit 1
    }
    cd ..
    print_success "虚拟环境创建完成"
fi

# 激活虚拟环境并安装依赖
print_info "安装Python依赖..."
cd backend
source venv/bin/activate || {
    print_error "激活虚拟环境失败"
    exit 1
}
pip3 install -r requirements.txt || {
    print_error "安装依赖失败"
    exit 1
}
print_success "Python依赖安装完成"

# 安装PyInstaller
if ! pip3 show pyinstaller &> /dev/null; then
    print_info "正在安装PyInstaller..."
    pip3 install pyinstaller || {
        print_error "安装PyInstaller失败"
        exit 1
    }
fi
deactivate
cd ..

# 初始化数据库（如果不存在）
print_info "检查数据库..."
if [ ! -f "backend/data/scholar.db" ]; then
    print_info "正在初始化数据库..."
    cd backend
    source venv/bin/activate
    mkdir -p data
    python3 scripts/init_db.py || {
        print_error "数据库初始化失败"
        exit 1
    }
    deactivate
    cd ..
    print_success "数据库初始化完成"
fi

# 检查前端构建
print_info "检查前端构建..."
if [ ! -f "frontend/dist/index.html" ]; then
    print_info "正在构建前端..."
    
    # 检查npm
    if ! command -v npm &> /dev/null; then
        print_error "未找到 npm，请先安装 Node.js"
        exit 1
    fi
    
    cd frontend
    npm install || {
        print_error "npm install 失败"
        exit 1
    }
    npm run build || {
        print_error "前端构建失败"
        exit 1
    }
    cd ..
    print_success "前端构建完成"
fi

# 构建启动器
print_info "正在构建启动器..."
cd launcher
source ../backend/venv/bin/activate
pyinstaller --clean standalone.spec || {
    print_error "启动器构建失败"
    exit 1
}
deactivate
cd ..

# 创建发布目录
print_info "正在创建发布包..."
rm -rf new_release/ScholarAgent
mkdir -p new_release/ScholarAgent

# 复制启动器
if [ -f "launcher/dist/ScholarAgent" ]; then
    cp launcher/dist/ScholarAgent new_release/ScholarAgent/ || {
        print_error "复制启动器失败"
        exit 1
    }
else
    print_error "启动器文件不存在: launcher/dist/ScholarAgent"
    exit 1
fi

# 复制文档
cp -r docs new_release/ScholarAgent/ || {
    print_warning "复制文档失败，继续..."
}
cp README.md new_release/ScholarAgent/ || {
    print_warning "复制README失败，继续..."
}

# 复制启动脚本
cp start.sh new_release/ScholarAgent/ || {
    print_warning "复制启动脚本失败，继续..."
}
chmod +x new_release/ScholarAgent/start.sh

# 打包为zip
print_info "正在打包为zip..."
cd new_release
zip -r ScholarAgent-v2.0.0-linux-x64.zip ScholarAgent || {
    print_error "打包失败"
    exit 1
}
cd ..

echo ""
echo "========================================"
print_success "打包完成！"
echo "  输出文件: new_release/ScholarAgent-v2.0.0-linux-x64.zip"
echo "========================================"