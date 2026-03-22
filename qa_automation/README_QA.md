# Scholar Agent 自动化测试文档

## 📋 概述

本目录包含 Scholar Agent 项目的工业级自动化测试流水线，用于验证系统的功能正确性、API 连通性和容错能力。

## 📁 目录结构

```
qa_automation/
├── tests/                      # 测试用例目录
│   ├── conftest.py             # pytest 配置和 fixtures
│   ├── test_papers_api.py      # 论文 CRUD 测试
│   ├── test_citations_api.py   # 引用接口测试
│   ├── test_dashboard_api.py   # 仪表盘测试
│   ├── test_sync_api.py        # 真实 API 连通性测试
│   └── test_error_handling.py  # 容错与错误处理测试
├── reports/                    # 测试报告目录
│   └── test_result.log         # 自动生成的测试日志
├── run_tests.sh                # Linux/Mac 一键测试脚本
├── run_tests.bat               # Windows 一键测试脚本
└── README_QA.md                # 本文档
```

## 🚀 快速开始

### 前置条件

1. **Python 3.8+** 已安装
2. **项目依赖** 已安装（运行 `pip install -r backend/requirements.txt`）
3. **（可选）API Key** 已配置（用于真实 API 测试）

### 配置 API Key（可选）

如需测试真实的 Google Scholar 和 GLM-5 API，请设置以下环境变量：

**Linux/Mac:**
```bash
export SERPAPI_KEY="your_serpapi_key"
export GLM_API_KEY="your_glm_api_key"
```

**Windows:**
```cmd
set SERPAPI_KEY=your_serpapi_key
set GLM_API_KEY=your_glm_api_key
```

> **注意**：即使不配置 API Key，测试也能运行。系统会自动使用降级模式（返回空结果或关键词匹配兜底）。

### 运行测试

**Linux/Mac:**
```bash
cd qa_automation
chmod +x run_tests.sh
./run_tests.sh
```

**Windows:**
```cmd
cd qa_automation
run_tests.bat
```

## 📊 测试覆盖范围

### 1. 基础功能测试 (`test_papers_api.py`)

| 测试用例 | 描述 |
|----------|------|
| `test_get_papers_list` | 获取论文列表 |
| `test_get_papers_with_pagination` | 分页获取论文 |
| `test_get_papers_with_search` | 搜索论文 |
| `test_create_paper` | 创建论文 |
| `test_get_single_paper` | 获取单篇论文 |
| `test_update_paper` | 更新论文 |
| `test_delete_paper` | 删除论文 |
| `test_create_paper_with_invalid_data` | 无效数据处理 |

### 2. 引用接口测试 (`test_citations_api.py`)

| 测试用例 | 描述 |
|----------|------|
| `test_get_citations_for_paper` | 获取论文引用 |
| `test_get_citations_for_nonexistent_paper` | 不存在论文处理 |
| `test_citation_data_structure` | 引用数据结构验证 |
| `test_get_citation_stats` | 引用统计 |

### 3. 仪表盘测试 (`test_dashboard_api.py`)

| 测试用例 | 描述 |
|----------|------|
| `test_get_dashboard_stats` | 获取仪表盘统计 |
| `test_dashboard_stats_data_types` | 统计数据类型验证 |
| `test_health_check` | 健康检查接口 |

### 4. 真实 API 测试 (`test_sync_api.py`)

| 测试用例 | 描述 |
|----------|------|
| `test_get_sync_status` | 获取 API 配置状态 |
| `test_sync_scholar_without_key` | 无 Key 降级测试 |
| `test_sync_scholar_with_valid_params` | 有效参数测试 |
| `test_sync_homepage_without_key` | 主页爬虫降级测试 |
| `test_sync_homepage_text_extraction` | 文本提取测试 |

### 5. 容错测试 (`test_error_handling.py`)

| 测试用例 | 描述 |
|----------|------|
| `test_invalid_endpoint` | 无效端点处理 |
| `test_malformed_json` | 格式错误 JSON 处理 |
| `test_sql_injection_attempt` | SQL 注入防护 |
| `test_xss_attempt` | XSS 防护 |
| `test_multiple_rapid_requests` | 快速连续请求 |
| `test_api_key_missing_degradation` | API Key 缺失降级 |

## 📝 查看测试报告

测试完成后，报告保存在 `qa_automation/reports/test_result.log`。

**查看报告:**
```bash
cat qa_automation/reports/test_result.log
```

## 🔧 手动运行测试

如需手动运行特定测试：

```bash
# 激活虚拟环境
source backend/venv/bin/activate

# 安装测试依赖
pip install pytest pytest-asyncio httpx

# 运行所有测试
pytest qa_automation/tests -v

# 运行特定测试文件
pytest qa_automation/tests/test_papers_api.py -v

# 运行特定测试用例
pytest qa_automation/tests/test_papers_api.py::TestPapersAPI::test_get_papers_list -v
```

## ⚠️ 常见问题

### 1. 端口被占用

**错误信息:** `Address already in use` 或测试服务器启动失败

**解决方案:**
```bash
# Linux/Mac
lsof -i :8765
kill -9 <PID>

# Windows
netstat -ano | findstr :8765
taskkill /PID <PID> /F
```

### 2. 虚拟环境未激活

**错误信息:** `ModuleNotFoundError: No module named 'pytest'`

**解决方案:**
```bash
source backend/venv/bin/activate
pip install pytest pytest-asyncio httpx
```

### 3. 测试超时

**错误信息:** `Timeout waiting for server`

**解决方案:**
- 检查是否有其他进程占用端口
- 增加等待时间（修改 `conftest.py` 中的 `timeout` 参数）

### 4. API Key 无效

**错误信息:** 测试返回 500 错误

**解决方案:**
- 检查 API Key 是否正确配置
- 确认 API Key 是否有效（未过期）
- 测试会在无 Key 时自动降级，不影响基础功能测试

## 📈 测试指标

| 指标 | 目标值 |
|------|--------|
| 测试覆盖率 | > 80% |
| 通过率 | 100% |
| 响应时间 | < 1s (基础 API) |
| 并发处理 | > 10 req/s |

## 🔄 CI/CD 集成

可将测试脚本集成到 CI/CD 流水线：

**GitHub Actions 示例:**
```yaml
name: Test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - run: cd qa_automation && chmod +x run_tests.sh && ./run_tests.sh
```

---

**维护者:** Scholar Agent 开发团队  
**最后更新:** 2026-03-21