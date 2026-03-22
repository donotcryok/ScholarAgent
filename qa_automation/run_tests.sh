#!/bin/bash
# ============================================
# Scholar Agent 自动化测试脚本 (Linux/Mac)
# ============================================

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目路径
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
REPORTS_DIR="$SCRIPT_DIR/reports"
TESTS_DIR="$SCRIPT_DIR/tests"

# 测试服务器配置
TEST_PORT=8765
TEST_HOST="127.0.0.1"

# 日志文件
LOG_FILE="$REPORTS_DIR/test_result.log"

echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}  Scholar Agent 自动化测试流水线${NC}"
echo -e "${BLUE}============================================${NC}"
echo ""

# 创建报告目录
mkdir -p "$REPORTS_DIR"

# 步骤1: 检查 Python 环境
echo -e "${YELLOW}[1/6] 检查 Python 环境...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}错误: 未找到 Python3，请先安装 Python 3.8+${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version)
echo -e "  ${GREEN}✓${NC} $PYTHON_VERSION"

# 步骤2: 检查并激活虚拟环境
echo -e "${YELLOW}[2/6] 检查虚拟环境...${NC}"
VENV_PATH="$BACKEND_DIR/venv"
if [ ! -d "$VENV_PATH" ]; then
    echo -e "  ${YELLOW}创建虚拟环境...${NC}"
    python3 -m venv "$VENV_PATH"
fi

# 激活虚拟环境
source "$VENV_PATH/bin/activate"
echo -e "  ${GREEN}✓${NC} 虚拟环境已激活"

# 步骤3: 安装测试依赖
echo -e "${YELLOW}[3/6] 安装测试依赖...${NC}"
pip install --quiet --upgrade pip
pip install --quiet pytest pytest-asyncio httpx tenacity

# 确保项目依赖也已安装
if [ -f "$BACKEND_DIR/requirements.txt" ]; then
    pip install --quiet -r "$BACKEND_DIR/requirements.txt"
fi
echo -e "  ${GREEN}✓${NC} 依赖安装完成"

# 步骤4: 检查环境变量
echo -e "${YELLOW}[4/6] 检查环境变量...${NC}"
if [ -z "$SERPAPI_KEY" ]; then
    echo -e "  ${YELLOW}⚠${NC} SERPAPI_KEY 未设置 (Google Scholar 测试将使用降级模式)"
fi
if [ -z "$GLM_API_KEY" ]; then
    echo -e "  ${YELLOW}⚠${NC} GLM_API_KEY 未设置 (荣誉识别测试将使用关键词匹配兜底)"
fi
if [ -n "$SERPAPI_KEY" ] && [ -n "$GLM_API_KEY" ]; then
    echo -e "  ${GREEN}✓${NC} 所有 API Key 已配置"
fi

# 步骤5: 运行测试
echo -e "${YELLOW}[5/6] 运行自动化测试...${NC}"
echo ""

# 清理可能存在的旧进程
pkill -f "uvicorn.*:$TEST_PORT" 2>/dev/null || true
sleep 1

# 设置测试环境变量
export TESTING=true
export PYTHONPATH="$BACKEND_DIR:$PYTHONPATH"

# 运行 pytest
cd "$PROJECT_ROOT"
pytest "$TESTS_DIR" \
    -v \
    --tb=short \
    --asyncio-mode=auto \
    --color=yes \
    2>&1 | tee "$LOG_FILE"

PYTEST_EXIT_CODE=${PIPESTATUS[0]}

# 步骤6: 清理
echo ""
echo -e "${YELLOW}[6/6] 清理测试环境...${NC}"
pkill -f "uvicorn.*:$TEST_PORT" 2>/dev/null || true
echo -e "  ${GREEN}✓${NC} 测试进程已清理"

# 输出结果
echo ""
echo -e "${BLUE}============================================${NC}"
if [ $PYTEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}  ✅ 所有测试通过！${NC}"
else
    echo -e "${RED}  ❌ 部分测试失败，请查看日志${NC}"
fi
echo -e "${BLUE}============================================${NC}"
echo ""
echo -e "测试报告已保存至: ${YELLOW}$LOG_FILE${NC}"

exit $PYTEST_EXIT_CODE