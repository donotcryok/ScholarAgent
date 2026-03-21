#!/bin/bash
# Scholar Agent 启动脚本 (Linux/Mac)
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

# 检查Python3是否可用
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "未找到 python3，请先安装 Python 3.9+"
        exit 1
    fi
    print_info "Python版本: $(python3 --version)"
}

# 检查并创建虚拟环境
setup_venv() {
    print_info "检查虚拟环境..."
    
    if [ ! -d "backend/venv" ]; then
        print_info "虚拟环境不存在，正在创建..."
        cd backend
        python3 -m venv venv || {
            print_error "创建虚拟环境失败"
            exit 1
        }
        cd ..
        print_success "虚拟环境创建完成"
    else
        print_success "虚拟环境已存在"
    fi
}

# 安装依赖
install_dependencies() {
    print_info "检查Python依赖..."
    
    cd backend
    source venv/bin/activate || {
        print_error "激活虚拟环境失败"
        exit 1
    }
    
    # 检查是否需要安装依赖
    if ! python3 -c "import fastapi" 2>/dev/null; then
        print_info "正在安装Python依赖..."
        pip3 install -r requirements.txt || {
            print_error "安装依赖失败"
            deactivate
            exit 1
        }
        print_success "依赖安装完成"
    else
        print_success "依赖已安装"
    fi
    
    deactivate
    cd ..
}

# 初始化数据库
init_database() {
    print_info "检查数据库..."
    
    if [ ! -f "backend/data/scholar.db" ]; then
        print_info "数据库不存在，正在初始化..."
        cd backend
        source venv/bin/activate
        mkdir -p data
        python3 scripts/init_db.py || {
            print_error "数据库初始化失败"
            deactivate
            exit 1
        }
        deactivate
        cd ..
        print_success "数据库初始化完成"
    else
        print_success "数据库已存在"
    fi
}

# 检查前端构建
check_frontend() {
    print_info "检查前端构建..."
    
    if [ ! -d "frontend/dist" ] || [ ! -f "frontend/dist/index.html" ]; then
        print_warning "前端未构建，正在构建..."
        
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
    else
        print_success "前端已构建"
    fi
}

# 启动后端服务
start_backend() {
    print_info "正在启动后端服务..."
    
    cd backend
    source venv/bin/activate
    
    # 检查端口是否被占用
    if lsof -i:8000 &> /dev/null; then
        print_warning "端口 8000 已被占用，尝试停止..."
        lsof -ti:8000 | xargs kill -9 2>/dev/null || true
        sleep 1
    fi
    
    # 启动后端
    python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!
    
    # 等待后端启动
    print_info "等待后端服务就绪..."
    for i in {1..30}; do
        if curl -s http://localhost:8000/health &> /dev/null; then
            print_success "后端服务已就绪 (PID: $BACKEND_PID)"
            break
        fi
        if [ $i -eq 30 ]; then
            print_error "后端启动超时"
            kill $BACKEND_PID 2>/dev/null || true
            exit 1
        fi
        sleep 1
    done
    
    deactivate
    cd ..
}

# 启动前端服务
start_frontend() {
    print_info "正在启动前端服务..."
    
    # 检查端口是否被占用
    if lsof -i:3000 &> /dev/null; then
        print_warning "端口 3000 已被占用，尝试停止..."
        lsof -ti:3000 | xargs kill -9 2>/dev/null || true
        sleep 1
    fi
    
    cd frontend/dist
    python3 -m http.server 3000 &
    FRONTEND_PID=$!
    cd ../..
    
    sleep 1
    print_success "前端服务已启动 (PID: $FRONTEND_PID)"
}

# 主函数
main() {
    echo ""
    echo "========================================"
    echo "  Scholar Agent 启动器"
    echo "========================================"
    echo ""
    
    # 执行检查和启动流程
    check_python
    setup_venv
    install_dependencies
    init_database
    check_frontend
    start_backend
    start_frontend
    
    echo ""
    echo "========================================"
    echo -e "  ${GREEN}Scholar Agent 已成功启动！${NC}"
    echo "  前端地址: http://localhost:3000"
    echo "  后端API: http://localhost:8000"
    echo "  API文档: http://localhost:8000/docs"
    echo "========================================"
    echo ""
    
    # 尝试打开浏览器
    if command -v xdg-open &> /dev/null; then
        xdg-open http://localhost:3000 2>/dev/null &
    elif command -v open &> /dev/null; then
        open http://localhost:3000 2>/dev/null &
    else
        print_info "请在浏览器中打开 http://localhost:3000"
    fi
    
    echo ""
    print_info "按 Ctrl+C 停止服务..."
    echo ""
    
    # 等待用户中断
    wait
}

# 捕获退出信号
trap 'echo ""; print_info "正在停止服务..."; kill $(jobs -p) 2>/dev/null; exit 0' INT TERM

# 运行主函数
main