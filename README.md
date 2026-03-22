# Scholar Agent - 科研文献及学者关系管理系统

<div align="center">

![Scholar Agent](https://img.shields.io/badge/Scholar-Agent-indigo?style=for-the-badge)
![Version](https://img.shields.io/badge/version-2.0.0-brightgreen?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green?style=flat-square&logo=fastapi)
![Vue](https://img.shields.io/badge/Vue-3.4+-brightgreen?style=flat-square&logo=vue.js)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4+-cyan?style=flat-square&logo=tailwindcss)

**面向学者的学术CRM系统 - 管理论文、追踪引用、识别大佬**

[功能特性](#功能特性) • [快速开始](#快速开始) • [项目架构](#项目架构) • [API文档](#api文档)

</div>

---

## 📖 项目简介

Scholar Agent 是一个面向科研学者的文献管理系统，帮助您：

- 📚 **管理论文库** - CRUD操作管理个人发表的学术论文
- 🏷️ **评级标签** - 支持 CCF (A/B/C) 和 CORE (A*/A/B/C) 评级
- 🔗 **引用追踪** - 追踪谁引用了您的论文
- ⭐ **学者画像** - 识别引用者是否为大佬（IEEE Fellow、AAAI Fellow等）
- 🔄 **数据同步** - 从 Google Scholar / Semantic Scholar 同步数据

### 🌟 v2.0.0 新特性

- 🚀 **接入真实 Google Scholar 爬虫** - 通过 SerpApi 获取真实引用数据，支持论文搜索和引用同步
- 🆓 **Semantic Scholar API 集成** - 免费学术API，无需付费即可获取学术数据
- 🤖 **GLM-5 大模型驱动的 AI Agent** - 智能文献速读，一键生成论文摘要、关键词提取、深度分析

## ✨ 功能特性

### 1. 仪表盘 (Dashboard)
- 论文总数、总引用量、大佬引用次数统计
- CCF/CORE 评级分布可视化
- 引用趋势图表

### 2. 论文库 (Paper List)
- 表格形式展示论文
- 支持搜索、筛选（按评级、年份）
- CCF/CORE 标签颜色区分
- 一键查看引用详情

### 3. 引用网络 (Citation Detail)
- 查看单篇论文的引用明细
- 高亮显示大佬作者
- 显示作者机构和荣誉信息

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.10+ / FastAPI / SQLAlchemy / SQLite |
| 前端 | Vue 3 (Composition API) / TailwindCSS / Axios |
| 爬虫 | BeautifulSoup / Scholarly (预留接口) |

## 🚀 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- npm 或 yarn

### 方式一：一键启动（推荐）

项目提供了一键启动脚本，会自动完成环境配置、依赖安装、数据库初始化和服务启动：

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**Windows:**
```batch
start.bat
```

启动脚本会自动：
1. 检查并创建 Python 虚拟环境
2. 安装后端依赖
3. 初始化数据库（如不存在）
4. 构建前端生产版本
5. 启动后端和前端服务

### 方式二：手动启动（开发模式）

#### 后端启动

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 初始化数据库（创建表并插入Mock数据）
python scripts/init_db.py

# 启动后端服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端服务将在 http://localhost:8000 启动

API 文档地址: http://localhost:8000/docs

### 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install
# 或使用国内镜像
# npm install --registry=https://registry.npmmirror.com

# 启动开发服务器
npm run dev
```

前端服务将在 http://localhost:5173 启动

## 📁 项目结构

```
scholar-agent/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── main.py            # FastAPI 应用入口
│   │   ├── config.py          # 配置文件
│   │   ├── database.py        # 数据库连接
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── schemas/           # Pydantic 模型
│   │   ├── routers/           # API 路由
│   │   │   ├── papers.py      # 论文相关API
│   │   │   ├── citations.py   # 引用相关API
│   │   │   ├── dashboard.py   # 仪表盘API
│   │   │   └── sync.py        # 同步API
│   │   └── scraper/           # 爬虫模块（Mock）
│   ├── scripts/
│   │   └── init_db.py         # 数据库初始化脚本
│   ├── data/                   # SQLite 数据库文件
│   └── requirements.txt
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── main.js            # Vue 应用入口
│   │   ├── App.vue            # 根组件
│   │   ├── router/            # Vue Router 配置
│   │   ├── api/               # API 调用封装
│   │   ├── views/             # 页面组件
│   │   │   ├── HomeView.vue   # 仪表盘页面
│   │   │   ├── PapersView.vue # 论文列表页面
│   │   │   └── CitationsView.vue # 引用详情页面
│   │   └── assets/            # 静态资源
│   ├── package.json
│   └── vite.config.js
├── docs/                       # 文档目录
├── PROGRESS.md                 # 开发进度日志
└── README.md                   # 项目说明
```

## 📊 数据库设计

### ER 图

```
┌─────────────┐     ┌─────────────────────┐     ┌─────────────┐
│   Paper     │────<│   PaperAuthorLink   │>────│   Author    │
│             │     └─────────────────────┘     │             │
│ - id        │                                 │ - id        │
│ - title     │     ┌─────────────────────┐     │ - name      │
│ - year      │────<│   Citation          │     │ - institution│
│ - venue     │     │                     │     │ - honors    │
│ - ccf_rank  │     │ - citing_paper_title│     │ - is_big_shot│
│ - core_rank │     │ - citing_paper_venue│     └─────────────┘
│ - citation_ │     │ - citing_year       │           │
│   count     │     └─────────────────────┘           │
└─────────────┘              │                  ┌─────┴──────┐
                             │                  │ Citation   │
                             └─────────────────>│ Author     │
                                                └────────────┘
```

### 主要表结构

| 表名 | 说明 |
|------|------|
| papers | 论文表 |
| authors | 作者表 |
| citations | 引用表 |
| paper_author_links | 论文-作者关联表 |
| citation_authors | 引用-作者关联表 |

## 🔌 API 文档

### 论文相关

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/papers` | 获取论文列表 |
| GET | `/api/papers/{id}` | 获取单篇论文详情 |
| POST | `/api/papers` | 创建新论文 |
| PUT | `/api/papers/{id}` | 更新论文 |
| DELETE | `/api/papers/{id}` | 删除论文 |

### 引用相关

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/citations/paper/{paper_id}` | 获取论文引用明细 |
| GET | `/api/citations/stats` | 获取引用统计 |

### 仪表盘

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/dashboard/stats` | 获取仪表盘统计数据 |
| GET | `/api/dashboard/recent-citations` | 获取最近引用 |
| GET | `/api/dashboard/big-shot-authors` | 获取大佬作者列表 |

### 同步

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/sync/scholar` | 触发 Google Scholar 同步 |
| POST | `/api/sync/homepage` | 从个人主页同步学者信息 |

## 🔮 爬虫模块接入指南

> ⚠️ **注意**: 当前爬虫模块为 Mock 实现，返回预设的测试数据。

### Google Scholar 爬虫

文件位置: `backend/app/scraper/google_scholar.py`

```python
# 接入真实 API 示例
from scholarly import scholarly

# 搜索论文
search_query = scholarly.search_pubs('paper title')
paper = next(search_query, None)

if paper:
    # 获取引用
    for citation in scholarly.citedby(paper):
        print(citation['bib']['title'])
```

**注意事项**:
- Google Scholar 有反爬机制，频繁请求会被封IP
- 建议使用代理池或 SerpAPI 等付费服务
- 添加请求间隔避免被封

### 个人主页爬虫

文件位置: `backend/app/scraper/homepage.py`

```python
# 接入真实爬虫示例
import httpx
from bs4 import BeautifulSoup

async def extract_honors(url: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 搜索荣誉关键词
        honors = []
        text = soup.get_text()
        for keyword in ['IEEE Fellow', 'AAAI Fellow', 'ACM Fellow']:
            if keyword in text:
                honors.append(keyword)
        return honors
```

## 🎨 评级标签颜色

### CCF 评级
- **A类**: 红色 (`bg-red-100 text-red-800`)
- **B类**: 橙色 (`bg-orange-100 text-orange-800`)
- **C类**: 黄色 (`bg-yellow-100 text-yellow-800`)

### CORE 评级
- **A\***: 紫色 (`bg-purple-100 text-purple-800`)
- **A**: 蓝色 (`bg-blue-100 text-blue-800`)
- **B**: 绿色 (`bg-green-100 text-green-800`)
- **C**: 灰色 (`bg-gray-100 text-gray-800`)

## 📝 开发进度

详见 [PROGRESS.md](./PROGRESS.md)

## 📋 版本更新说明 (Changelog)

### v2.0.0 (2026-03-22) - 真实API接入与AI智能体集成

#### 🚀 重大更新
- ✅ **Google Scholar 真实爬虫接入** - 通过 SerpApi 获取真实引用数据
- ✅ **Semantic Scholar API 集成** - 免费学术API，无需付费即可使用
- ✅ **GLM-5 大模型 AI Agent** - 智能文献速读功能，一键生成论文摘要和深度分析

#### 新增功能
- 🔧 AI 智能总结论文 API (`POST /api/ai/summarize-paper/{paper_id}`)
- 🔧 AI 服务状态检查 API (`GET /api/ai/status`)
- 🔧 论文列表页 AI 总结按钮，支持弹窗展示分析结果
- 🔧 多层 JSON 提取策略，确保 LLM 响应解析稳定

#### Bug 修复
- 🐛 修复"同步数据不落地"问题 - 添加完整数据库持久化逻辑
- 🐛 修复 422 Unprocessable Entity 错误 - 正确处理空参数请求
- 🐛 修复测试数据污染开发数据库问题 - 使用独立测试数据库
- 🐛 修复"幽灵异常"问题 - 诚实透传错误而非静默吞掉

#### 技术改进
- 📦 新增 `backend/app/services/llm_service.py` - LLM 服务模块
- 📦 新增 `backend/app/routers/ai_agent.py` - AI Agent API 路由
- 📦 新增 `backend/app/scraper/semantic_scholar.py` - Semantic Scholar 爬虫
- 🔒 安全性：所有 API Key 从环境变量加载，无硬编码密钥

详细修复记录见 [docs/debuglog.md](./docs/debuglog.md)

---

### v1.0.0 (2026-03-21) - 基础架构搭建完成

#### 核心功能
- ✅ 完整的前后端分离架构（FastAPI + Vue 3）
- ✅ 论文管理、引用追踪、仪表盘统计功能
- ✅ SQLite 数据库与 SQLAlchemy ORM
- ✅ TailwindCSS 响应式 UI

#### 打包与部署
- ✅ 一键启动脚本 (`start.sh` / `start.bat`)
- ✅ PyInstaller 单文件打包支持
- ✅ tkinter 加载动画窗口

#### 关键技术修复
1. **启动脚本重写**: 添加完整的环境检查、自动创建虚拟环境、错误处理
2. **PyInstaller pathex 配置**: 解决打包时找不到 `app` 模块的问题
3. **进程内启动 uvicorn**: 规避 PyInstaller 打包后无法通过 subprocess 运行 `-m uvicorn` 的问题
4. **状态变量初始化顺序**: 修复 tkinter 动画窗口的 AttributeError

详细修复记录见 [docs/debuglog.md](./docs/debuglog.md)

## � 许可证

MIT License

---

<div align="center">

**Made with ❤️ by Scholar Agent Team**

</div>