# 科研文献及学者关系管理系统 - 开发进度日志

## 项目概述
- **项目名称**: Scholar Agent - 科研文献及学者关系管理系统
- **技术栈**:
  - 后端: Python 3 + FastAPI + SQLite + SQLAlchemy
  - 前端: Vue 3 (Composition API) + TailwindCSS
  - 爬虫: SerpApi + GLM-5 大模型
- **开发策略**: Mock优先，逐步接入真实API

---

## 开发进度

### Step 1: 环境与工程初始化 ✅
- [x] 创建项目目录结构
- [x] 后端 requirements.txt 创建
- [x] 前端 package.json 和配置文件创建
- [x] 安装依赖

### Step 2: 数据库设计与ORM建立 ✅
- [x] 创建SQLAlchemy模型 (Paper, Citation, Author, PaperAuthorLink, CitationAuthor)
- [x] 编写 init_db.py 脚本
- [x] 设计10条Mock测试数据

### Step 3: 后端API接口开发 ✅
- [x] GET /api/papers - 论文列表API
- [x] GET /api/papers/{id} - 论文详情API
- [x] POST /api/papers - 创建论文API
- [x] PUT /api/papers/{id} - 更新论文API
- [x] DELETE /api/papers/{id} - 删除论文API
- [x] GET /api/citations/paper/{id} - 引用明细API
- [x] GET /api/dashboard/stats - 仪表盘统计API
- [x] POST /api/sync/scholar - 爬虫同步API
- [x] 配置CORS

### Step 4: 爬虫模块服务化 ✅
- [x] 创建scraper目录结构
- [x] BaseScraper 基类
- [x] GoogleScholarScraper (SerpApi 真实实现)
- [x] HomepageCrawler (GLM-5 大模型智能识别)

### Step 5: 前端UI搭建 ✅
- [x] Vue Router 路由配置
- [x] API 调用封装
- [x] 仪表盘页面 (HomeView.vue)
- [x] 论文列表页 (PapersView.vue)
- [x] 引用详情页 (CitationsView.vue)
- [x] TailwindCSS 样式配置

### Step 6: 打包与部署 ✅
- [x] PyInstaller 打包配置
- [x] 一键启动脚本 (start.sh, start.bat)
- [x] 加载动画启动器
- [x] 打包测试通过

### Step 7: 真实API接入 ✅
- [x] 接入 SerpApi (Google Scholar)
- [x] 接入 GLM-5 大模型
- [x] 实现智能荣誉识别
- [x] 添加重试机制 (tenacity)
- [x] 完善异常处理

### 最终校验 ✅
- [x] 安装后端依赖
- [x] 安装前端依赖
- [x] 初始化数据库
- [x] 前后端联调测试
- [x] README.md 编写
- [x] docs文档目录创建

---

## 变更日志

### 2026-03-22 (北京时间) - v2.0.0 正式发布

#### 🚀 重大功能更新
- **AI Agent 智能文献速读**
  - 新增 `backend/app/services/llm_service.py` - LLM 服务模块
  - 新增 `backend/app/routers/ai_agent.py` - AI Agent API 路由
  - 前端新增 AI 总结按钮和结果弹窗
  - 支持 GLM-5 大模型一键生成论文摘要、关键词、深度分析

- **Semantic Scholar API 集成**
  - 新增 `backend/app/scraper/semantic_scholar.py` - 免费学术API
  - 无需付费即可获取论文引用数据
  - 支持论文搜索、引用获取、作者信息查询

#### 🐛 关键 Bug 修复
- **修复"同步数据不落地"问题**
  - 根因：`sync_from_scholar` 函数只返回数据，从未调用 `db.add()` 或 `db.commit()`
  - 修复：添加完整的数据库持久化逻辑，包括 Citation、Author、CitationAuthor 模型
  - 影响：同步数据现在正确保存到数据库

- **修复 422 Unprocessable Entity 错误**
  - 根因：前端传递空参数，后端未正确处理
  - 修复：添加参数校验和默认值处理

- **修复测试数据污染开发数据库问题**
  - 根因：测试使用相同数据库文件
  - 修复：测试使用独立数据库 `test_scholar_agent.db`

- **修复"幽灵异常"问题**
  - 根因：错误被静默吞掉，返回空数组
  - 修复：诚实透传错误，让用户知道真实原因

#### 🔒 安全性改进
- 所有 API Key 从环境变量加载
- 无硬编码密钥
- 安全审计通过

#### 📦 新增文件
- `backend/app/services/llm_service.py`
- `backend/app/routers/ai_agent.py`
- `backend/app/scraper/semantic_scholar.py`

#### 📝 文档更新
- README.md 添加 v2.0.0 版本徽章和功能亮点
- API.md 添加 AI Agent API 文档
- USER_GUIDE.md 添加 AI 功能使用指南
- debuglog.md 添加详细修复记录

---

### 2026-03-21 (北京时间) - Phase 2 工业级测试与打包
- **自动化测试流水线构建**
  - 创建 `qa_automation/` 目录结构
  - 编写 45 个 pytest 测试用例，覆盖 5 个模块
  - 实现进程管理，确保测试后无僵尸进程
  - 使用非标准端口 8765 避免冲突
- **测试执行与修复**
  - 修复 API 响应字段不匹配问题
  - 修复 URL 编码问题
  - 修复超时测试异常处理
  - 修复并发请求测试阈值
  - 所有 45 个测试用例通过
- **安全打包**
  - 修改 `build.sh` 输出到 `release_new/`
  - 修改 `build.bat` 输出到 `release_new/`
  - 保留原有 `release/` 目录 (v1.0.0)
  - 新版本打包成功: `release_new/ScholarAgent-linux-x64.zip`
- **文档更新**
  - 创建 `docs/PHASE2_TESTING_LOG.md` 测试日志
  - 创建 `qa_automation/README_QA.md` QA文档

### 2026-03-21 (北京时间) - 真实API接入
- 接入 SerpApi 实现 Google Scholar 论文搜索和引用获取
- 接入 GLM-5 大模型实现智能荣誉识别
- 重写 `google_scholar.py`:
  - 使用 `httpx.AsyncClient` 异步请求
  - 添加 `tenacity` 重试机制
  - 完善数据解析和错误处理
- 重写 `homepage.py`:
  - 使用 GLM-5 大模型智能识别学者荣誉
  - 设计稳定的 System Prompt
  - 实现 JSON 输出解析和修复
  - 添加关键词匹配兜底方案
- 更新 `sync.py` 路由:
  - 新增 `/sync/scholar` - 获取论文引用
  - 新增 `/sync/scholar/search` - 搜索论文
  - 新增 `/sync/homepage` - 提取学者荣誉
  - 新增 `/sync/homepage/text` - 从文本提取荣誉
  - 新增 `/sync/status` - 查看API配置状态
- 添加依赖: `tenacity`, `openai`
- 创建 `.env.example` 环境变量模板

### 2026-03-21 (北京时间) - 项目启动
- 项目启动
- 创建项目目录结构
- 创建PROGRESS.md进度跟踪文件
- 完成后端所有代码：
  - FastAPI应用主入口
  - SQLAlchemy数据模型
  - Pydantic数据验证模型
  - 论文/引用/仪表盘/同步API路由
  - 爬虫模块骨架（Mock实现）
  - 数据库初始化脚本
- 完成前端所有代码：
  - Vue 3 + Vite 项目配置
  - TailwindCSS 样式配置
  - Vue Router 路由配置
  - API调用封装
  - 仪表盘页面
  - 论文列表页面
  - 引用详情页面
- 完成文档编写：
  - README.md
  - docs/README.md
  - docs/API.md
  - docs/SCRAPER_GUIDE.md

---

## 未来计划
1. ~~接入真实Google Scholar API~~ ✅ 已完成
2. ~~实现真实的网页爬虫逻辑~~ ✅ 已完成
3. 添加用户认证系统
4. 支持论文PDF上传和解析
5. 添加数据导出功能
6. 优化大模型 Prompt，提高识别准确率
7. 添加缓存机制，减少 API 调用