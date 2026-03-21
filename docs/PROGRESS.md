# 科研文献及学者关系管理系统 - 开发进度日志

## 项目概述
- **项目名称**: Scholar Agent - 科研文献及学者关系管理系统
- **技术栈**:
  - 后端: Python 3 + FastAPI + SQLite + SQLAlchemy
  - 前端: Vue 3 (Composition API) + TailwindCSS
  - 爬虫: BeautifulSoup / Scrapy / Scholarly (预留结构)
- **开发策略**: Mock优先，防止外部API阻塞

---

## 开发进度

### Step 1: 环境与工程初始化 ✅
- [x] 创建项目目录结构
- [x] 后端 requirements.txt 创建
- [x] 前端 package.json 和配置文件创建
- [ ] 安装依赖（待执行）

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
- [x] POST /api/sync/scholar - 爬虫同步API (Mock)
- [x] 配置CORS

### Step 4: 爬虫模块服务化 ✅
- [x] 创建scraper目录结构
- [x] BaseScraper 基类
- [x] GoogleScholarScraper (Mock实现)
- [x] HomepageCrawler (Mock实现)

### Step 5: 前端UI搭建 ✅
- [x] Vue Router 路由配置
- [x] API 调用封装
- [x] 仪表盘页面 (HomeView.vue)
- [x] 论文列表页 (PapersView.vue)
- [x] 引用详情页 (CitationsView.vue)
- [x] TailwindCSS 样式配置

### 最终校验 🔄
- [ ] 安装后端依赖
- [ ] 安装前端依赖
- [ ] 初始化数据库
- [ ] 前后端联调测试
- [x] README.md 编写
- [x] docs文档目录创建

---

## 变更日志

### 2026-03-21 (北京时间)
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
1. 接入真实Google Scholar API
2. 实现真实的网页爬虫逻辑
3. 添加用户认证系统
4. 支持论文PDF上传和解析
5. 添加数据导出功能