# 🧠 Scholar Agent - 项目记忆库 (Memory Bank)

> **文档性质**：永久性架构认知文档
> **目标读者**：未来的 AI Agent（你自己）
> **最后更新**：2026-03-24
> **版本**：v3.0.0

---

## 1. 🚀 Project Overview (项目愿景与定位)

### 核心目标

**Scholar Agent** 是一个专为科研人员打造的、基于本地文献库的 AI 赋能学术管理系统。

核心价值主张：
- 📚 **本地文献库管理**：用户自主管理自己的论文收藏
- 🤖 **AI 智能解析**：自动提取论文元数据、识别一作/通讯作者、CCF 评级
- 💬 **学术研讨助手**：基于论文内容的智能问答
- 📊 **引用网络分析**：追踪论文引用关系，识别学术大佬

### 明确边界 (Scope) - 系统不做什么

> ⚠️ **红线警告**：以下功能明确排除在系统范围之外，禁止开发！

| ❌ 不做 | 原因 |
|--------|------|
| 公网学者的广泛搜索 | 系统定位是**本地文献库**管理，不是学术搜索引擎 |
| 自动批量入库论文 | 必须走**手动检索确认流程**，用户明确选择后才入库 |
| 富文本参考文献预处理 | 已废弃。搜索框只接受纯净论文标题 |
| 复杂的正则清洗 CCF 评级 | 使用简单的模糊匹配 + 本地字典，匹配不到存 `None` |
| 实时引用监控 | 引用数据在入库时异步抓取，不提供实时更新 |

---

## 2. 🛠️ Tech Stack & Environment (技术栈与环境约束)

### 前端技术栈

```
Vue 3 (Composition API) + Vite + TailwindCSS + Axios
```

关键文件：
- [`frontend/src/views/PapersView.vue`](frontend/src/views/PapersView.vue) - 论文管理主界面
- [`frontend/src/api/index.js`](frontend/src/api/index.js) - API 调用封装

### 后端技术栈

```
FastAPI + SQLAlchemy (ORM) + SQLite
```

关键文件：
- [`backend/app/main.py`](backend/app/main.py) - FastAPI 应用入口
- [`backend/app/models/models.py`](backend/app/models/models.py) - 数据模型定义
- [`backend/app/routers/papers.py`](backend/app/routers/papers.py) - 论文相关 API

### AI 引擎

```
GLM-5 大模型 (通过 OpenAI 兼容 API 调用)
```

用途：
- 论文元数据提纯（标题、摘要、作者）
- 一作/通讯作者识别
- 学术研讨问答
- 论文摘要生成

关键文件：
- [`backend/app/services/llm_service.py`](backend/app/services/llm_service.py) - LLM 服务封装
- [`backend/app/services/paper_parser_service.py`](backend/app/services/paper_parser_service.py) - 论文解析服务

### 外部 API

| API | 用途 | 配置位置 |
|-----|------|----------|
| SerpApi | Google Scholar 搜索 | `SERPAPI_KEY` 环境变量 |
| Semantic Scholar API | 论文元数据检索 | 免费，无需 Key |

### 环境红线记录

> 🚨 **WSL2 网络隔离问题**

```
问题现象：WSL2 中前端访问后端 localhost:8000 失败
根本原因：WSL2 使用虚拟网络，localhost 指向不同的网络命名空间

解决方案：
1. 前端 Vite 配置绑定 0.0.0.0（已配置）
2. 后端 FastAPI 绑定 0.0.0.0（已配置）
3. 宿主机通过 WSL2 IP (172.x.x.x) 访问

禁止事项：
❌ 禁止因 localhost 无法访问而随意修改跨域配置
❌ 禁止修改 API 路由逻辑
```

相关配置：
- [`frontend/vite.config.js`](frontend/vite.config.js) - Vite 服务器配置
- [`backend/app/main.py`](backend/app/main.py) - FastAPI CORS 配置

---

## 3. 🏗️ Core Workflows (核心业务流与红线约束)

### 3.1 论文添加标准工作流

```
用户输入（标题/DOI/arXiv ID/URL）
    ↓
PaperParserService.parse_paper()
    ↓
detect_input_type() → 识别输入类型
    ↓
┌─────────────────────────────────────────┐
│  根据 input_type 路由到不同搜索方法：      │
│  - doi → search_paper_by_doi()          │
│  - arxiv → search_paper_by_arxiv()      │
│  - s2_id → search_paper_by_s2_id()      │
│  - title → search_paper_by_title()      │
│  - url → _search_by_url()               │
└─────────────────────────────────────────┘
    ↓
_merge_metadata() → 合并多源数据
    ↓
_normalize_authors() → 作者数据标准化 ⚠️ 红线
    ↓
_purify_venue() → 期刊/会议名清洗
    ↓
verify_and_fill_ranks() → CCF/CORE 评级
    ↓
返回标准化论文数据
```

### 3.2 大模型解析红线

> ⚠️ **红线**：`_normalize_authors()` 必须处理任意格式的作者数据

```python
# ✅ 正确做法 - 使用 _normalize_authors()
authors_raw = data.get('authors', [])
normalized_authors = self._normalize_authors(authors_raw)

# ❌ 错误做法 - 会导致崩溃
authors = [a['name'] for a in data['authors']]  # 可能 KeyError
```

**原因**：不同数据源的作者字段格式差异巨大：
- Semantic Scholar: `[{name, id}, ...]`
- DOI 爬取: `["张三", "李四"]` 或 `"张三, 李四"`
- arXiv: `"Zhang San, Li Si"`

### 3.3 CCF 定级红线

> ⚠️ **红线**：使用简单模糊匹配，不使用复杂正则

```python
# ✅ 正确做法 - 简单模糊匹配
from app.utils.ranking_dict import get_ccf_rank, get_core_rank
ccf_rank = get_ccf_rank(venue)  # 返回 'A', 'B', 'C' 或 None
core_rank = get_core_rank(venue)  # 返回 'A*', 'A', 'B', 'C' 或 None

# ❌ 错误做法 - 复杂正则容易出错
import re
rank = re.search(r'(CCF-?[ABC])', venue).group(1)  # 可能 AttributeError
```

### 3.4 后台任务机制

```python
# ✅ 正确做法
from app.services.citation_sync_service import sync_citations_background

# 在后台线程中执行，不阻塞 API 响应
sync_citations_background.delay(paper_id, db_url)

# ❌ 错误做法 - 同步调用会阻塞
sync_paper_citations(paper_id, db)  # 阻塞 30+ 秒
```

---

## 4. 📊 Database Schema (数据库架构)

### ER 图

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐
│   papers    │────<│ paper_author_links│>────│   authors   │
└─────────────┘     └──────────────────┘     └─────────────┘
       │                                            │
       │                                            │
       ▼                                            ▼
┌─────────────┐                            ┌──────────────────┐
│  citations  │                            │citation_authors  │
└─────────────┘                            └──────────────────┘
       │
       │
       ▼
┌─────────────┐     ┌─────────────┐
│ chat_history│     │scholars     │
└─────────────┘     └─────────────┘
```

### `papers` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| title | String(500) | 论文标题 |
| abstract | Text | 摘要 |
| year | Integer | 发表年份 |
| venue | String(200) | 期刊/会议名 |
| doi | String(100) | DOI |
| arxiv_id | String(50) | arXiv ID |
| s2_paper_id | String(100) | Semantic Scholar ID |
| ccf_rank | String(2) | CCF 评级 (A/B/C) |
| core_rank | String(2) | CORE 评级 (A*/A/B/C) |
| citation_count | Integer | 引用数 |
| pdf_path | String(500) | 本地 PDF 路径 |
| is_read | Boolean | 是否已读 |
| created_at | DateTime | 创建时间 |

### `authors` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| name | String(100) | 作者姓名 |
| institution | String(200) | 所属机构 |
| is_big_shot | Boolean | 是否为学术大佬 |
| s2_author_id | String(100) | Semantic Scholar 作者 ID |

### `paper_author_links` 表（多对多关联）

| 字段 | 类型 | 说明 |
|------|------|------|
| paper_id | Integer | 论文 ID（外键） |
| author_id | Integer | 作者 ID（外键） |
| author_position | Integer | 作者排序位置 |
| is_corresponding | Boolean | 是否为通讯作者 |

### 级联删除红线

```python
# ✅ 正确配置
class Paper(Base):
    authors = relationship("Author", secondary="paper_author_links", 
                          back_populates="papers", 
                          cascade="all, delete")  # 级联删除关联
```

---

## 5. 🛡️ Error Handling & Degradation (错误处理与降级策略)

### 5.1 DOI 校园网直连

```python
# ✅ 正确做法 - 静默降级
try:
    metadata = await doi_scraper.fetch_by_doi(doi)
except Exception as e:
    logger.warning(f"DOI 抓取失败: {e}")
    metadata = {}  # 继续流程，不阻断

# ❌ 错误做法 - 抛异常阻断
if not metadata:
    raise ValueError("DOI 抓取失败")  # 阻断整个添加流程
```

### 5.2 GLM API 调用超时

```python
# 配置超时
timeout = httpx.Timeout(60.0, connect=10.0)

# 超时降级
try:
    response = await client.post(url, json=payload, timeout=timeout)
except httpx.TimeoutException:
    logger.error("GLM API 超时")
    return {"error": "timeout", "message": "大模型服务暂时不可用"}
```

### 5.3 SerpApi 配额限制

```python
# 检测配额耗尽
if response.status_code == 403:
    logger.warning("SerpApi 配额已耗尽")
    return {"error": "quota_exceeded"}
```

### 5.4 Semantic Scholar 速率限制

```python
# backend/app/scraper/semantic_scholar.py
class SemanticScholarRateLimitError(SemanticScholarError):
    """速率限制错误"""
    pass

# 检测 429/403 时立即抛出
if response.status_code in (403, 429):
    raise SemanticScholarRateLimitError("API rate limit exceeded")
```

### 5.5 CCF 评级过度清洗修复

当 venue 字段包含过多无关信息时，会导致评级匹配失败。

```python
# backend/app/utils/ranking_dict.py - VENUE_ALIASES
# 添加常见别名映射
VENUE_ALIASES = {
    'IEEE Transactions on Software Engineering': 'TSE',
    'ACM Transactions on Software Engineering and Methodology': 'TOSEM',
    'International Conference on Software Engineering': 'ICSE',
    # ... 更多别名
}
```

---

## 6. 📅 Current Status (当前状态)

### 当前状态

| 模块 | 状态 | 备注 |
|------|------|------|
| 论文添加流程 | ✅ 稳定 | 核心业务流已固化 |
| LLM 解析 | ✅ 稳定 | 无状态设计 + 流式输出 |
| CCF 评级 | ✅ 稳定 | 本地字典 + 模糊匹配 |
| 引用同步 | ✅ 稳定 | 后台异步任务 |
| PDF 上传 | ✅ 稳定 | 支持批量上传 |
| AI 对话 | ✅ 稳定 | 流式输出 + 安全中断 |
| 物理删除 | ✅ 稳定 | PDF + 数据库级联删除 |

---

## 7. 🏗️ v3.0.0 架构与功能记录

### 7.1 核心痛点与解决方案

| 痛点 | 解决方案 | 关键文件 |
|------|----------|----------|
| 大模型解析假死 | SSE 流式响应 | `llm_service.py`, `ai_agent.py` |
| 并发记忆串扰 | 无状态设计 | `llm_service.py` |
| 取消后写脏数据 | AbortController + CancelledError | `ChatView.vue`, `ai_agent.py` |

### 7.2 无状态设计原则

```python
# ❌ 错误：实例状态会导致并发串扰
class LLMAgentService:
    def __init__(self):
        self.chat_history = []  # 危险！多用户共享

# ✅ 正确：所有状态通过参数传递
async def chat_about_paper(
    paper_title: str,
    user_message: str,
    chat_history: List[Dict],  # 从外部传入
    check_cancelled: Callable  # 取消检测回调
) -> str:
    ...
```

### 7.3 流式响应架构

```
用户点击对话
    ↓
前端创建 AbortController
    ↓
fetch() 发起 SSE 请求
    ↓
后端 StreamingResponse 返回
    ↓
LLM stream=True 生成
    ↓
async for chunk in stream:
    yield f"data: {json.dumps({'content': chunk})}\n\n"
    ↓
前端 onChunk 回调追加内容
    ↓
打字机效果实时显示
    ↓
用户点击停止 → abort()
    ↓
后端捕获 CancelledError
    ↓
db.rollback() 事务回滚
    ↓
不保存残缺数据
```

### 7.4 安全中断机制

**前端 (ChatView.vue)**:
```javascript
// 创建 AbortController
const abortController = new AbortController()

// 传递 signal 给 fetch
fetch(url, { signal: abortController.signal })

// 用户点击停止
abortController.abort()
```

**后端 (ai_agent.py)**:
```python
async def generate():
    try:
        async for chunk in llm_stream:
            if await request.is_disconnected():
                raise asyncio.CancelledError
            yield chunk
    except asyncio.CancelledError:
        db.rollback()  # 回滚事务
```

### 7.5 JSON 紧箍咒 Prompt

```python
# backend/app/services/llm_service.py
SYSTEM_PROMPT = """
你是一个学术助手。你的回复必须是严格的 JSON 格式。
不要输出任何 JSON 之外的内容。
不要使用 Markdown 代码块标记。
"""
```

### 7.6 性能压榨参数

```python
# backend/app/database.py
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")        # 写前日志
    cursor.execute("PRAGMA synchronous=NORMAL;")      # 平衡安全与性能
    cursor.execute("PRAGMA cache_size=-64000;")       # 64MB 缓存
    cursor.execute("PRAGMA temp_store=MEMORY;")       # 临时表内存存储
    cursor.execute("PRAGMA busy_timeout=30000;")      # 30秒超时
    cursor.execute("PRAGMA foreign_keys=ON;")         # 外键约束
    cursor.close()
```

### 7.7 关键文件变更

| 文件 | 变更 |
|------|------|
| `backend/app/database.py` | SQLite WAL 模式配置 |
| `backend/app/models/models.py` | 新增 is_read 字段 |
| `backend/app/schemas/schemas.py` | PaperBase/PaperUpdate 添加 is_read |
| `backend/app/routers/dashboard.py` | 统计接口 30 秒缓存 |
| `backend/app/routers/export.py` | 单篇论文 BibTeX API |
| `frontend/src/App.vue` | 集成 CommandPalette |
| `frontend/src/api/index.js` | 流式 API + AbortController |
| `frontend/src/views/ChatView.vue` | 打字机效果 + 停止按钮 |
| `frontend/src/views/PapersView.vue` | DOI 链接、键盘导航、骨架屏 |
| `frontend/src/views/DashboardView.vue` | 评级分布可视化 |

---

## 8. 📦 代码质量与性能优化

### 8.1 核心优化项

| 优化项 | 文件 | 说明 |
|--------|------|------|
| 数据库索引优化 | `models.py` | 为常用查询字段添加索引，提升查询性能 |
| 数据库查询工具 | `utils/db_helpers.py` | 封装常用查询模式，减少重复代码 |
| API 速率限制 | `middleware/rate_limit.py` | 防止 API 滥用，保护服务稳定性 |
| 请求缓存机制 | `utils/cache.py` | 内存缓存，减少重复计算 |
| 全局错误处理 | `utils/error_handler.py` | 统一错误响应格式 |
| Toast 通知组件 | `components/ToastNotification.vue` | 用户友好的操作反馈 |
| Prompt 模板管理 | `utils/prompt_templates.py` | 集中管理 LLM prompt |

### 8.2 数据库索引清单

```python
# Paper 表索引
title = Column(String(500), index=True)      # 标题搜索
year = Column(Integer, index=True)           # 年份筛选
venue = Column(String(200), index=True)      # 场所筛选
ccf_rank = Column(String(2), index=True)     # 评级筛选
citation_count = Column(Integer, index=True) # 引用排序
doi = Column(String(100), index=True)        # DOI 查询
s2_paper_id = Column(String(100), index=True) # S2 ID 查询
created_at = Column(DateTime, index=True)    # 时间排序

# Author 表索引
name = Column(String(100), index=True)       # 姓名搜索
institution = Column(String(200), index=True) # 机构筛选
is_big_shot = Column(Boolean, index=True)    # 大佬筛选

# Citation 表索引
original_paper_id = Column(Integer, index=True) # 论文引用查询
citing_year = Column(Integer, index=True)    # 年份筛选

# ChatHistory 表索引
paper_id = Column(Integer, index=True)       # 论文对话查询
role = Column(String(20), index=True)        # 角色筛选
```

### 8.3 API 速率限制配置

```python
RATE_LIMITS = {
    "/api/ai/": {"max_requests": 30, "window_seconds": 60},      # AI 接口
    "/api/ai/chat/": {"max_requests": 20, "window_seconds": 60}, # 对话
    "/api/sync/": {"max_requests": 20, "window_seconds": 60},    # 同步
    "/api/papers/upload": {"max_requests": 10, "window_seconds": 60}, # 上传
    "default": {"max_requests": 100, "window_seconds": 60},      # 默认
}
```

### 8.4 缓存使用示例

```python
from app.utils.cache import cached, get_cache_stats

# 装饰器方式
@cached(ttl=60, key_prefix="paper_stats")
def get_paper_stats(paper_id: int):
    # 复杂计算...
    return stats

# 手动方式
from app.utils.cache import APICache
APICache.set("key", data, ttl=60)
data = APICache.get("key")
```

### 8.5 错误处理示例

```python
from app.utils.error_handler import APIError, NotFoundError, raise_not_found

# 抛出标准错误
raise NotFoundError("论文", paper_id)

# 或使用便捷函数
raise_not_found("论文", paper_id)
```

### 8.6 Toast 通知使用

```javascript
import { useToast } from '@/composables/useToast'

const toast = useToast()

// 显示通知
toast.success('操作成功！')
toast.error('操作失败，请重试')
toast.warning('请注意...')
toast.info('提示信息')
```

---

## 9. 🎨 UX 优化记录

### 9.1 全局快捷搜索 (Command Palette)

| 功能 | 快捷键 | 说明 |
|------|--------|------|
| 打开搜索 | `Ctrl+K` / `Cmd+K` | 全局论文搜索弹窗 |
| 导航 | `↑` `↓` | 选择搜索结果 |
| 打开 | `Enter` | 进入 AI 研讨室 |
| 关闭 | `Esc` | 关闭弹窗 |

**新增文件**: `frontend/src/components/CommandPalette.vue`

### 9.2 Toast 消息去重

```javascript
// frontend/src/composables/useToast.js
const dedupeCache = new Map()
const DEDUPE_TTL = 3000  // 3秒内相同消息不重复显示

function shouldDedupe(type, message) {
  // 只对 error 和 warning 类型进行去重
  if (type !== 'error' && type !== 'warning') return false
  
  const key = `${type}:${message}`
  const now = Date.now()
  
  if (dedupeCache.has(key)) {
    if (now - dedupeCache.get(key) < DEDUPE_TTL) return true
  }
  dedupeCache.set(key, now)
  return false
}
```

### 9.3 一键 BibTeX 导出

| API | 方法 | 说明 |
|-----|------|------|
| `/api/export/paper/{id}/bibtex` | GET | 获取单篇论文 BibTeX 格式 |

**前端使用**:
```javascript
import { getPaperBibTeX } from '@/api'

const copyBibTeX = async (paper) => {
  const response = await getPaperBibTeX(paper.id)
  await navigator.clipboard.writeText(response.data.bibtex)
  toast.success('BibTeX 已复制到剪贴板')
}
```

### 9.4 Paper 模型字段

```python
# backend/app/models/models.py
class Paper(Base):
    # ... 其他字段
    is_read = Column(Boolean, default=False, index=True, comment="是否已读")
```

### 9.5 论文卡片增强

```vue
<!-- DOI 快捷链接 -->
<a v-if="paper.doi"
   :href="`https://doi.org/${paper.doi}`"
   target="_blank"
   class="text-indigo-500 hover:text-indigo-600 text-xs">
  DOI: {{ paper.doi }}
</a>

<!-- BibTeX 复制按钮 -->
<button @click="copyBibTeX(paper.id)">
  复制 BibTeX
</button>
```

### 9.6 键盘导航实现

```javascript
// frontend/src/views/PapersView.vue
const handleKeyboardNavigation = (e) => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return
  
  switch (e.key) {
    case 'ArrowLeft': prevPage(); break;
    case 'ArrowRight': nextPage(); break;
    case '/': document.querySelector('input[type="text"]')?.focus(); break;
    case 'Escape': /* 关闭所有弹窗 */ break;
  }
}
```

### 9.7 Dashboard 评级分布

```vue
<!-- CCF 评级分布可视化 -->
<div class="space-y-2">
  <div v-for="rank in ['A', 'B', 'C']" :key="rank">
    <div class="flex justify-between text-sm mb-1">
      <span>CCF {{ rank }}</span>
      <span>{{ count }} 篇</span>
    </div>
    <div class="h-2 bg-gray-100 rounded-full overflow-hidden">
      <div class="h-full bg-indigo-500 rounded-full" :style="{ width: percentage + '%' }"></div>
    </div>
  </div>
</div>
```

### 9.8 骨架屏组件

```vue
<!-- frontend/src/components/SkeletonLoader.vue -->
<div v-else-if="type === 'paper-card'" class="space-y-4">
  <div v-for="i in rows" :key="i" class="bg-white rounded-xl shadow-sm border p-5">
    <div class="h-6 bg-gray-200 rounded w-3/4 mb-3 animate-pulse"></div>
    <div class="h-4 bg-gray-100 rounded w-1/2 mb-2 animate-pulse"></div>
    <div class="h-4 bg-gray-100 rounded w-1/4 animate-pulse"></div>
  </div>
</div>
```

### 9.9 空状态组件使用

```vue
<!-- 使用 EmptyState 组件 -->
<EmptyState
  :type="searchQuery ? 'search' : 'papers'"
  :title="searchQuery ? '未找到匹配的论文' : '暂无论文数据'"
  :show-action="!searchQuery"
  action-text="添加论文"
  @action="showAddModal = true"
>
  <template #action>
    <button @click="showAddModal = true">添加论文</button>
    <label>上传 PDF <input type="file" accept=".pdf" /></label>
  </template>
</EmptyState>
```

---

## 10. 🔬 DBLP 交叉验证数据融合策略 (v2.1 新增)

### 10.1 核心策略

DBLP 从「备用数据源」升级为「真理级验证引擎」，专门用于 CS 论文的 Venue/Year/Authors 校准。

**数据融合优先级**：
| 字段 | 优先级顺序 | 说明 |
|------|-----------|------|
| Venue | DBLP > S2 > GS | DBLP 提供最权威的会议/期刊名称 |
| Year | DBLP > S2 > GS | DBLP 出版年份最准确 |
| Authors | DBLP > S2 > GS | DBLP 作者名拼写最标准 |
| Abstract | S2 > GS | DBLP 无摘要，保留 S2/GS |
| Citations | S2 only | DBLP 无引用数据 |

### 10.2 作者合并算法

```python
# backend/app/services/paper_parser_service.py

def _merge_authors_with_dblp(self, existing_authors, dblp_authors) -> List[Dict]:
    """
    合并策略：
    1. 使用 DBLP 标准拼写作为权威名称
    2. 保留现有数据中的角色信息（first_author, corresponding等）
    3. 新增 DBLP 独有作者
    """
    
def _names_match(self, name1: str, name2: str) -> bool:
    """
    模糊匹配支持：
    - "J. Smith" 匹配 "John Smith"
    - "J Smith" 匹配 "John Smith"
    - 大小写不敏感
    """
```

### 10.3 API 调用示例

```python
# DBLP 搜索 API
# https://dblp.org/search/publ/api?q={title}&format=json

# 返回结构
{
    "result": {
        "hits": {
            "hit": [
                {
                    "info": {
                        "title": "...",
                        "authors": {"author": [...]},
                        "venue": "...",
                        "year": "..."
                    }
                }
            ]
        }
    }
}
```

### 10.4 红线约束

```python
# ✅ 正确做法 - DBLP 作为真理验证
if dblp_data:
    venue = dblp_data.get('venue') or s2_venue
    year = dblp_data.get('year') or s2_year

# ❌ 错误做法 - 完全覆盖可能丢失角色信息
authors = dblp_authors  # 丢失了 corresponding_author 等信息
```

---

## 11. 🎨 UI 组件规范 (v2.1 更新)

### 11.1 删除按钮位置

删除按钮必须位于下拉菜单中，避免误操作：

```vue
<!-- frontend/src/views/PapersView.vue -->
<!-- 下拉菜单中的删除按钮 -->
<template #dropdown>
  <button @click="showDeleteConfirm = true" class="text-red-600">
    <TrashIcon class="w-4 h-4 mr-2" />
    删除
  </button>
</template>
```

### 11.2 空状态文案规范

各视图的空状态应使用 EmptyState 组件，并提供友好的提示文案：

| 视图 | 标题 | 描述 |
|------|------|------|
| PapersView | 您的学术宇宙还是一片荒芜 🌌 | 快去添加第一篇论文吧！ |
| ScholarsView | 您的学术星图还是一片虚空 ✨ | 学者库空空如也，快去添加您关注的大佬吧！ |
| Dashboard (Citations) | 引用网络还是一片宁静 🌙 | 暂无引用数据，添加论文后点击「同步数据」获取引用信息 |
| Dashboard (BigShots) | 尚未发现学术大佬 🔭 | 大佬学者会在这里展示，您可以在学者库中标记重要学者 |

### 11.3 解析进度提示

```vue
<!-- 论文解析时显示进度 -->
<div v-if="parsing" class="mt-3 p-3 bg-indigo-50 rounded-lg">
  <p class="text-sm font-medium text-indigo-900">正在解析论文元数据...</p>
  <p class="text-xs text-indigo-600 mt-0.5">
    🔍 查询 Semantic Scholar → 📚 DBLP 交叉验证 → 🎯 CCF 定级
  </p>
</div>
```

---

## 12. 👤 作者识别三层漏斗策略 (V7.2 新增)

### 12.1 第一作者识别规则

> **绝对物理锁定**：数组第一位 (index == 0) 就是一作

```python
# ✅ 正确做法 - 硬编码规则
for idx, author in enumerate(authors):
    author["is_first_author"] = (idx == 0)

# ❌ 错误做法 - 让 LLM 猜测
# LLM 会凭空猜测，导致严重幻觉
```

### 12.2 通讯作者识别规则 - 三层漏斗

```
┌─────────────────────────────────────────┐
│  第一层：PDF 首页物理提取                │
│  - 提取 PDF 第一页文本                   │
│  - LLM 分析星号(*)、Corresponding 字样   │
│  - 返回通讯作者名字                      │
└─────────────────┬───────────────────────┘
                  ↓ 未找到
┌─────────────────────────────────────────┐
│  第二层：单作者特例                      │
│  - 如果只有一个作者                      │
│  - 他既是第一作者也是通讯作者            │
└─────────────────┬───────────────────────┘
                  ↓ 多作者
┌─────────────────────────────────────────┐
│  第三层：CS 领域降级潜规则               │
│  - 最后一位作者 (index == len - 1)       │
│  - CS 领域最后一位通常是 PI              │
└─────────────────────────────────────────┘
```

### 12.3 相关代码

```python
# backend/app/services/paper_parser_service.py
def _normalize_authors(self, authors_raw, corresponding_author_name=None):
    # 第一作者：绝对物理锁定
    # 通讯作者：三层漏斗逻辑
    
# backend/app/services/pdf_parser_service.py
async def extract_corresponding_author(self, first_page_text, authors_list):
    # 从 PDF 首页提取通讯作者
```

### 12.4 红线约束

> ⚠️ **红线**：禁止让 LLM 只看标题和摘要去猜通讯作者

```python
# ❌ 错误做法 - LLM 凭空猜测
prompt = "根据标题猜测谁是通讯作者"  # 严重幻觉！

# ✅ 正确做法 - PDF 首页物理证据
prompt = "以下是论文第一页文本，找出带星号或Corresponding字样的作者"
```

---

## 13. 🔗 学者-论文实体关联 (V7.3 新增)

### 13.1 核心策略

打通「学者追踪」与「本地论文库」的数据孤岛，实现动态实体关联：

```
Scholars 表 (追踪学者)
    ↓ func.lower() 忽略大小写匹配
Authors 表 (论文作者)
    ↓ PaperAuthorLink 关联
Papers 表 (本地论文库)
```

### 13.2 后端实现

```python
# backend/app/routers/scholars.py - get_scholars()
from sqlalchemy import func

# 动态计算 paper_count
for s in scholars:
    author = db.query(Author).filter(
        func.lower(Author.name) == func.lower(s.name)
    ).first()
    
    paper_count = 0
    if author:
        paper_count = db.query(PaperAuthorLink).filter(
            PaperAuthorLink.author_id == author.id
        ).count()
```

### 13.3 前端路由联动

```javascript
// ScholarsView.vue - 查看论文按钮
const viewScholarPapers = (scholar) => {
  router.push({ path: '/papers', query: { search: scholar.name } })
}

// PapersView.vue - onMounted 读取 query 参数
const searchParam = route.query.search
if (searchParam) {
  searchQuery.value = searchParam.trim()
}
loadPapers()  // 自动触发搜索
```

### 13.4 相关文件

| 文件 | 用途 |
|------|------|
| [`backend/app/routers/scholars.py`](backend/app/routers/scholars.py:57) | 学者 API - 动态 paper_count |
| [`frontend/src/views/ScholarsView.vue`](frontend/src/views/ScholarsView.vue:627) | 学者卡片 - 路由跳转 |
| [`frontend/src/views/PapersView.vue`](frontend/src/views/PapersView.vue:2579) | 论文列表 - query 参数处理 |


## 13. � PDF 智能解析提取管线 (V7.1 新增)

### 12.1 核心流程

PDF 上传后不再直接入库，而是走以下流程：

```
用户上传 PDF
    ↓
POST /api/papers/upload-preview
    ↓
PDFParserService 提取标题/DOI
    ↓
PaperParserService.search_with_candidates() 搜索候选
    ↓
返回候选列表给前端
    ↓
用户手动选择确认
    ↓
复用 DBLP + S2 + LLM 深度解析管线
    ↓
入库
```

### 12.2 红线约束

> ⚠️ **红线**：PDF 上传必须遵守"手动确认"流程

```python
# ✅ 正确做法 - 返回候选列表供用户选择
results.append({
    "filename": file.filename,
    "extracted_title": extracted_title,
    "candidates": candidates,  # 用户必须手动选择
})

# ❌ 错误做法 - 直接入库
paper = Paper(title=extracted_title)
db.add(paper)  # 违反手动确认红线！
```

### 12.3 前端处理逻辑

```javascript
// PDF 上传后展示候选列表
if (result.candidates && result.candidates.length > 0) {
  candidates.value = result.candidates
  showCandidatesModal.value = true  // 用户必须手动选择
}
```

### 12.4 相关文件

| 文件 | 用途 |
|------|------|
| [`backend/app/routers/papers.py`](backend/app/routers/papers.py:1174) | `/upload-preview` 端点 |
| [`backend/app/services/pdf_parser_service.py`](backend/app/services/pdf_parser_service.py) | PDF 文本提取 |
| [`frontend/src/views/PapersView.vue`](frontend/src/views/PapersView.vue:2436) | PDF 上传处理 |

---

## 13. � Quick Reference (快速参考)

### 关键文件索引

| 文件 | 用途 |
|------|------|
| [`backend/app/main.py`](backend/app/main.py) | FastAPI 应用入口 |
| [`backend/app/models/models.py`](backend/app/models/models.py) | 数据模型定义 |
| [`backend/app/routers/papers.py`](backend/app/routers/papers.py) | 论文 API 路由 |
| [`backend/app/services/paper_parser_service.py`](backend/app/services/paper_parser_service.py) | 论文解析服务（含 DBLP 交叉验证） |
| [`backend/app/services/llm_service.py`](backend/app/services/llm_service.py) | LLM 服务封装 |
| [`backend/app/services/citation_sync_service.py`](backend/app/services/citation_sync_service.py) | 引用同步服务 |
| [`backend/app/scraper/dblp_scraper.py`](backend/app/scraper/dblp_scraper.py) | DBLP API 爬虫 |
| [`backend/app/utils/ranking_dict.py`](backend/app/utils/ranking_dict.py) | CCF/CORE 评级字典 |
| [`frontend/src/views/PapersView.vue`](frontend/src/views/PapersView.vue) | 论文管理主界面 |
| [`frontend/src/views/ScholarsView.vue`](frontend/src/views/ScholarsView.vue) | 学者管理界面 |
| [`frontend/src/views/DashboardView.vue`](frontend/src/views/DashboardView.vue) | 仪表盘界面 |
| [`frontend/src/api/index.js`](frontend/src/api/index.js) | API 调用封装 |

### 新增文件清单

| 文件路径 | 用途 |
|----------|------|
| `backend/app/utils/db_helpers.py` | 数据库查询辅助工具 |
| `backend/app/utils/cache.py` | 内存缓存工具 |
| `backend/app/utils/error_handler.py` | 全局错误处理 |
| `backend/app/utils/prompt_templates.py` | LLM Prompt 模板 |
| `backend/app/middleware/__init__.py` | 中间件模块 |
| `backend/app/middleware/rate_limit.py` | API 速率限制 |
| `frontend/src/components/ToastNotification.vue` | Toast 通知组件 |
| `frontend/src/components/CommandPalette.vue` | 全局快捷搜索组件 |
| `frontend/src/components/SkeletonLoader.vue` | 骨架屏加载组件 |
| `frontend/src/components/EmptyState.vue` | 空状态显示组件 |
| `frontend/src/composables/useToast.js` | Toast 管理器 |

### 常用命令

```bash
# 启动后端开发服务器
cd backend && ./venv/bin/uvicorn app.main:app --reload --host 0.0.0.0

# 启动前端开发服务器
cd frontend && npm run dev

# 运行数据库迁移
cd backend && ./venv/bin/python scripts/hotfix_db.py
```

---

> **最后提醒**：当你（AI Agent）在新的会话中阅读此文档时，请务必严格遵守所有红线约束。这些约束是用无数次的调试和崩溃换来的经验教训。**不要试图"优化"或"重构"已固化的核心流程**，除非你有绝对的把握和明确的用户需求。

---

*Document created by CTO AI Agent on 2026-03-24*