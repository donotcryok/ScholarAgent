# Scholar Agent v2.0.0 发布说明

**发布日期**: 2026-03-22  
**版本号**: v2.0.0

---

## 🌟 版本亮点

### 1. 接入真实 Google Scholar 爬虫
通过 SerpApi 获取真实引用数据，支持论文搜索和引用同步。不再依赖 Mock 数据，实现真实学术数据获取。

### 2. Semantic Scholar API 集成
免费学术 API，无需付费即可获取论文引用数据。为用户提供零成本学术数据查询方案。

### 3. GLM-5 大模型驱动的 AI Agent 文献速读
一键生成论文摘要、关键词提取、深度分析。让 AI 帮你快速理解论文核心内容。

---

## 🚀 新增功能

### AI 智能体功能
| API | 方法 | 说明 |
|-----|------|------|
| `/api/ai/summarize-paper/{paper_id}` | POST | AI 智能总结论文 |
| `/api/ai/status` | GET | 获取 AI 服务状态 |

### 前端 UI
- 论文列表页新增 "✨ AI总结" 按钮
- AI 分析结果弹窗展示：
  - 关键词提取
  - 一句话摘要
  - 详细分析

### 爬虫模块
- `backend/app/scraper/semantic_scholar.py` - Semantic Scholar 免费API

### 服务模块
- `backend/app/services/llm_service.py` - LLM 服务封装
- `backend/app/routers/ai_agent.py` - AI Agent API 路由

---

## 🐛 Bug 修复

### 1. "同步数据不落地" 问题 (Critical)
**问题**: 点击"同步数据"显示成功，API 配额被扣除，但数据库中无数据。

**根因**: `sync_from_scholar` 函数只返回数据，从未调用 `db.add()` 或 `db.commit()`。

**修复**: 添加完整的数据库持久化逻辑：
```python
for citation_data in citations:
    new_citation = Citation(...)
    db.add(new_citation)
    saved_count += 1

db.commit()
```

### 2. 422 Unprocessable Entity 错误
**问题**: 某些请求返回 422 错误。

**根因**: 前端传递空参数，后端未正确处理。

**修复**: 添加参数校验和默认值处理。

### 3. 测试数据污染开发数据库
**问题**: 运行测试后开发数据库被污染。

**根因**: 测试使用相同数据库文件。

**修复**: 测试使用独立数据库 `test_scholar_agent.db`。

### 4. "幽灵异常" 问题
**问题**: API 调用失败但返回空数组，用户无法知道真实原因。

**根因**: 错误被静默吞掉。

**修复**: 诚实透传错误，返回具体错误信息。

---

## 🔒 安全性改进

- ✅ 所有 API Key 从环境变量加载
- ✅ 无硬编码密钥
- ✅ `.gitignore` 配置正确
- ✅ 安全审计通过

---

## 📦 依赖更新

新增依赖：
- `openai` - OpenAI SDK (用于 GLM-5 API 调用)

---

## 📝 文档更新

- `README.md` - 添加 v2.0.0 版本徽章和功能亮点
- `docs/API.md` - 添加 AI Agent API 文档
- `docs/USER_GUIDE.md` - 添加 AI 功能使用指南
- `docs/debuglog.md` - 添加详细修复记录
- `docs/PROGRESS.md` - 更新开发进度

---

## 🔄 升级指南

### 从 v1.0.0 升级

1. 拉取最新代码：
```bash
git pull origin main
git checkout v2.0.0
```

2. 更新后端依赖：
```bash
cd backend
pip install -r requirements.txt
```

3. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key
```

4. 重启服务：
```bash
./start.sh  # Linux/Mac
# 或
start.bat   # Windows
```

### 环境变量配置

```env
# SerpApi (Google Scholar 爬虫) - 可选
SERPAPI_KEY=your_serpapi_key

# Semantic Scholar - 免费，无需 API Key
# 无需配置

# GLM-5 大模型 - 必填
GLM_API_KEY=your_glm_api_key
GLM_BASE_URL=https://aihub.arcsysu.cn/v1
GLM_MODEL=glm-5
```

---

## 📊 测试覆盖

- 45 个自动化测试用例
- 覆盖 5 个模块
- 所有测试通过

---

## 🙏 致谢

感谢所有贡献者和测试人员的支持！

---

**下载地址**: [GitHub Releases](https://github.com/your-repo/scholar-agent/releases/tag/v2.0.0)

**问题反馈**: [GitHub Issues](https://github.com/your-repo/scholar-agent/issues)