# Scholar Agent - 科研文献及学者关系管理系统

<div align="center">

![Scholar Agent](https://img.shields.io/badge/Scholar-Agent-indigo?style=for-the-badge)
![Version](https://img.shields.io/badge/version-3.0.0-brightgreen?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.9+-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green?style=flat-square&logo=fastapi)
![Vue](https://img.shields.io/badge/Vue-3.4+-brightgreen?style=flat-square&logo=vue.js)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4+-cyan?style=flat-square&logo=tailwindcss)

**面向学者的学术CRM系统 - 管理论文、追踪引用、识别大佬**

[功能特性](#功能特性) • [快速开始](#快速开始) • [项目架构](#项目架构) • [文档](#文档)

</div>

---

## 📖 项目简介

Scholar Agent 是一个面向科研学者的文献管理系统，帮助您：

- 📚 **管理论文库** - 支持多种输入方式（标题/DOI/arXiv/PDF）
- 🤖 **AI 智能解析** - 自动提取论文元数据、识别作者、CCF 评级
- 💬 **AI 研讨助手** - 基于论文内容的智能问答
- 📊 **引用网络分析** - 追踪论文引用关系，识别学术大佬
- 📤 **数据导出** - CSV/PDF/BibTeX/JSON 多格式导出

---

## ✨ 功能特性

### 1. 仪表盘 (Dashboard)
- 论文总数、总引用量、大佬引用次数统计
- CCF/CORE 评级分布可视化
- 引用趋势图表

### 2. 论文库 (Paper List)
- 支持多种输入：标题、DOI、arXiv ID、PDF 上传
- 搜索、筛选（按评级、年份）
- CCF/CORE 标签颜色区分
- DOI 快捷链接、BibTeX 一键复制

### 3. 引用网络 (Citation Detail)
- 查看单篇论文的引用明细
- 高亮显示大佬作者
- 显示作者机构和荣誉信息

### 4. AI 研讨室 (AI Chat)
- 基于论文内容的智能问答
- 流式输出，实时显示回答
- 支持随时停止生成

### 5. 全局快捷搜索
- `Ctrl+K` 打开搜索弹窗
- 快速查找论文并跳转

---

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.9+ / FastAPI / SQLAlchemy / SQLite |
| 前端 | Vue 3 (Composition API) / TailwindCSS / Axios |
| AI | GLM-5 大模型 (OpenAI 兼容 API) |
| 爬虫 | SerpApi / Semantic Scholar API / Beautiful Soup |

---

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Node.js 16+
- npm 或 yarn

### 方式一：一键启动（推荐）

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**Windows:**
```batch
start.bat
```

### 方式二：手动启动（开发模式）

#### 后端启动

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
python scripts/init_db.py
python -m uvicorn app.main:app --reload --port 8000
```

#### 前端启动

```bash
cd frontend
npm install
npm run dev
```

**访问地址**：
- 前端：http://localhost:5173
- 后端 API：http://localhost:8000
- API 文档：http://localhost:8000/docs

---

## 📁 项目结构

```
scholar-agent/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── main.py            # FastAPI 应用入口
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── routers/           # API 路由
│   │   ├── services/          # 业务服务
│   │   ├── scraper/           # 爬虫模块
│   │   └── utils/             # 工具函数
│   ├── scripts/               # 脚本
│   └── requirements.txt
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── views/             # 页面组件
│   │   ├── components/        # 通用组件
│   │   ├── api/               # API 调用
│   │   └── composables/       # 组合式函数
│   └── package.json
├── docs/                       # 文档
│   ├── memory_bank.md         # 项目记忆库
│   ├── USER_GUIDE.md          # 用户指南
│   └── DEV_DESIGN.md          # 开发设计文档
└── README.md
```

---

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
│ - doi       │     │ - citing_year       │
└─────────────┘     └─────────────────────┘
```

### 主要表结构

| 表名 | 说明 |
|------|------|
| papers | 论文表 |
| authors | 作者表 |
| citations | 引用表 |
| paper_author_links | 论文-作者关联表 |
| chat_history | AI 对话历史 |

---

## 🔌 API 概览

### 论文相关

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/papers` | 获取论文列表 |
| POST | `/api/papers` | 创建新论文 |
| PUT | `/api/papers/{id}` | 更新论文 |
| DELETE | `/api/papers/{id}` | 删除论文 |

### AI 相关

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/ai/summarize-paper/{id}` | AI 总结论文 |
| GET | `/api/ai/chat/{id}/stream` | AI 对话（流式） |

### 导出相关

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/export/papers/csv` | 导出 CSV |
| GET | `/api/export/papers/bibtex` | 导出 BibTeX |

详细 API 文档见 [docs/DEV_DESIGN.md](./docs/DEV_DESIGN.md)

---

## 📚 文档

| 文档 | 说明 |
|------|------|
| [memory_bank.md](./docs/memory_bank.md) | 项目记忆库，记录架构决策和红线约束 |
| [USER_GUIDE.md](./docs/USER_GUIDE.md) | 用户指南，面向普通用户 |
| [DEV_DESIGN.md](./docs/DEV_DESIGN.md) | 开发设计文档，面向开发者 |
| [PROGRESS.md](./docs/PROGRESS.md) | 开发进度日志 |

---

## ⌨️ 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+K` | 打开全局搜索 |
| `←` `→` | 翻页 |
| `/` | 聚焦搜索框 |
| `Esc` | 关闭弹窗 |

---

## 📋 版本更新说明

### v3.0.0 (2026-03-24)

#### 🚀 核心功能
- 多源论文解析（DOI/arXiv/标题/URL/PDF）
- AI 智能解析与研讨助手
- CCF/CORE 评级自动识别
- 引用网络同步与分析
- 多格式数据导出

#### 🎨 UX 优化
- 全局快捷搜索 (Ctrl+K)
- 键盘导航支持
- 骨架屏加载
- Toast 通知
- 空状态优化

#### ⚡ 性能优化
- SQLite WAL 模式
- 数据库索引优化
- Dashboard 统计缓存
- API 速率限制

---

## 📄 许可证

MIT License

---

<div align="center">

**Made with ❤️ by Scholar Agent Team**

</div>