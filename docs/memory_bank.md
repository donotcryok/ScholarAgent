# 🧠 Scholar Agent - 项目记忆库 (Memory Bank)

> **文档性质**：永久性架构认知文档
> **目标读者**：未来的 AI Agent（你自己）
> **最后更新**：2026-03-24
> **版本**：v6.0.0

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
- [`frontend/vite.config.js`](frontend/vite.config.js) - 已配置 `host: '0.0.0.0'`
- [`backend/app/main.py`](backend/app/main.py) - CORS 已正确配置

---

## 3. 🏗️ Core Workflows (核心业务流与红线约束)

> ⚠️ **这是最重要的一部分！禁止随意修改！**

### 3.1 论文添加标准工作流

```
┌─────────────────────────────────────────────────────────────────┐
│                    论文添加标准工作流                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. 输入标题                                                     │
│     └─> 用户在前端输入论文标题                                     │
│                                                                 │
│  2. 搜索候选 (/search-candidates)                                │
│     └─> 调用 SerpApi/SemanticScholar                            │
│     └─> 返回最多 5 条候选记录                                      │
│     └─> ⚠️ 此步骤不调用 LLM，快速响应                              │
│                                                                 │
│  3. 用户选择                                                     │
│     └─> 前端展示候选列表                                          │
│     └─> 用户必须手动点击选择其一                                   │
│                                                                 │
│  4. 深度解析 (/parse)                                            │
│     └─> 调用 GLM-5 提取元数据                                     │
│     └─> 识别一作/通讯作者                                         │
│     └─> CCF/CORE 评级匹配                                        │
│                                                                 │
│  5. 用户确认                                                     │
│     └─> 前端展示解析结果                                          │
│     └─> 用户检查后点击"确认添加"                                   │
│                                                                 │
│  6. 入库 (/papers 或 /create-from-preview)                       │
│     └─> 数据写入 SQLite                                          │
│     └─> 后台异步抓取引用数据                                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**API 调用链**：
```
POST /api/papers/search-candidates  →  返回候选列表
     ↓ (用户选择)
POST /api/papers/parse              →  返回完整元数据
     ↓ (用户确认)
POST /api/papers/create-from-preview →  入库
```

### 3.2 大模型解析红线

> 🚨 **绝对禁止强转字符串或使用 `.join()` 导致 500 崩溃！**

LLM 返回的 `authors` 字段格式不确定，可能是：
- 字典数组：`[{"name": "xxx", "is_first_author": true, ...}, ...]`
- 字符串数组：`["Author A", "Author B"]`
- 字符串：`"Author A, Author B"`

**必须使用防弹解析方法**：

```python
# ✅ 正确做法 - 使用 _normalize_authors()
def _normalize_authors(self, authors_raw: Any) -> List[Dict[str, Any]]:
    """
    防弹的作者列表规范化
    """
    authors = []
    if not authors_raw:
        return authors
    
    if isinstance(authors_raw, list):
        for idx, a in enumerate(authors_raw):
            if isinstance(a, dict):
                name = a.get("name", "")
                if name and isinstance(name, str):
                    authors.append({
                        "name": name.strip(),
                        "is_first_author": a.get("is_first_author", idx == 0),
                        "is_corresponding_author": a.get("is_corresponding_author", False)
                    })
            elif isinstance(a, str) and a.strip():
                authors.append({
                    "name": a.strip(),
                    "is_first_author": idx == 0,
                    "is_corresponding_author": False
                })
    elif isinstance(authors_raw, str) and authors_raw.strip():
        # 逗号或分号分隔
        import re
        names = re.split(r'[,;]', authors_raw)
        for idx, name in enumerate(names):
            name = name.strip()
            if name:
                authors.append({
                    "name": name,
                    "is_first_author": idx == 0,
                    "is_corresponding_author": False
                })
    return authors

# ❌ 错误做法 - 会导致崩溃
authors_str = ", ".join(authors)  # 如果 authors 是 dict 列表会崩溃！
```

**相关文件**：
- [`backend/app/services/paper_parser_service.py`](backend/app/services/paper_parser_service.py) - `_normalize_authors()` 方法

### 3.3 CCF 定级红线

> 🚨 **放弃复杂的正则清洗！使用最简单的模糊匹配！**

```python
# ✅ 正确做法 - 简单模糊匹配
def lookup_ccf(self, venue: str, threshold: float = 0.85) -> Optional[str]:
    """使用 difflib 模糊匹配本地字典"""
    if not venue:
        return None
    
    # 1. 转小写
    normalized = venue.lower().strip()
    
    # 2. 剔除特殊字符
    import re
    normalized = re.sub(r'[^a-z0-9\s]', '', normalized)
    
    # 3. 模糊匹配本地字典
    for known_venue, rank in self.ccf_dict.items():
        ratio = difflib.SequenceMatcher(None, normalized, known_venue).ratio()
        if ratio >= threshold:
            return rank
    
    # 4. 匹配不到返回 None，不抛异常
    return None

# ❌ 错误做法 - 复杂正则容易出错
if venue in ['未识别', 'Unknown', 'N/A']:
    raise ValidationError(...)  # 禁止抛异常！
```

**本地字典位置**：
- [`backend/app/data/rankings.json`](backend/app/data/rankings.json) - CCF/CORE 评级字典
- [`backend/app/utils/ranking_dict.py`](backend/app/utils/ranking_dict.py) - 评级查询工具

### 3.4 后台任务机制

> ⚠️ 入库后必须使用 `BackgroundTasks` 异步抓取引用数据

```python
# ✅ 正确做法
@router.post("/create-from-preview")
async def create_paper_from_preview(
    paper_data: PaperPreviewCreate,
    background_tasks: BackgroundTasks,  # 注入 BackgroundTasks
    db: Session = Depends(get_db)
):
    # ... 创建论文 ...
    
    # 异步抓取引用，不阻塞主流程
    background_tasks.add_task(sync_citations_background, paper.id, db_url)
    
    return ApiResponse(code=201, message="论文创建成功，引用数据正在后台同步中...")

# ❌ 错误做法 - 同步调用会阻塞
await sync_citations(paper.id)  # 禁止在主流程中同步调用！
```

---

## 4. 🗄️ Database Schema & Relationships (核心数据模型)

### ER 图

```
┌─────────────┐       ┌──────────────────┐       ┌─────────────┐
│   papers    │───1:N─│ paper_author_links│─N:1───│   authors   │
└─────────────┘       └──────────────────┘       └─────────────┘
       │
       │ 1:N
       ▼
┌─────────────┐       ┌──────────────────┐
│  citations  │───1:N─│ citation_authors │
└─────────────┘       └──────────────────┘
       │
       │ N:1
       ▼
┌─────────────┐
│   papers    │ (被引用论文)
└─────────────┘

┌─────────────┐
│ chat_history│ (论文关联的 AI 对话)
└─────────────┘
```

### 核心表结构

#### `papers` 表

```python
class Paper(Base):
    __tablename__ = "papers"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 基础字段
    title = Column(String(500), nullable=False)
    year = Column(Integer, nullable=True)
    venue = Column(String(200), nullable=True)
    ccf_rank = Column(String(2), nullable=True)      # A/B/C
    core_rank = Column(String(3), nullable=True)     # A*/A/B/C
    citation_count = Column(Integer, default=0)
    abstract = Column(Text, nullable=True)
    doi = Column(String(100), nullable=True)
    
    # v3.0.0 新增
    authors_list = Column(Text, nullable=True)       # JSON 格式
    research_fields = Column(Text, nullable=True)    # JSON 格式
    auto_rank_confidence = Column(Integer, nullable=True)
    source_url = Column(String(500), nullable=True)
    
    # v5.0.0 新增
    pdf_path = Column(String(500), nullable=True)
    s2_paper_id = Column(String(100), nullable=True)
    publisher = Column(String(200), nullable=True)
    keywords = Column(Text, nullable=True)           # JSON 格式
    data_source = Column(String(50), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
```

#### `authors` 表

```python
class Author(Base):
    __tablename__ = "authors"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    institution = Column(String(200), nullable=True)
    profile_url = Column(String(500), nullable=True)
    honors = Column(Text, nullable=True)             # JSON 格式
    is_big_shot = Column(Boolean, default=False)
```

#### `paper_author_links` 表（多对多关联）

```python
class PaperAuthorLink(Base):
    __tablename__ = "paper_author_links"
    
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    author_id = Column(Integer, ForeignKey("authors.id", ondelete="CASCADE"))
    author_order = Column(Integer)                   # 作者顺序
    is_first_author = Column(Boolean, default=False)
    is_corresponding_author = Column(Boolean, default=False)
```

### 级联删除红线

> 🚨 **必须配置 `cascade="all, delete-orphan"`**

```python
# ✅ 正确配置
class Paper(Base):
    authors = relationship(
        "PaperAuthorLink", 
        back_populates="paper", 
        cascade="all, delete-orphan"  # 删除论文时级联删除关联
    )
    citations = relationship(
        "Citation", 
        back_populates="original_paper", 
        cascade="all, delete-orphan"
    )
    chat_history = relationship(
        "ChatHistory", 
        back_populates="paper", 
        cascade="all, delete-orphan"
    )
```

**物理级删除逻辑**（在 `delete_paper` 端点）：

```python
@router.delete("/{paper_id}")
async def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # 1. 物理删除 PDF 文件
    if paper.pdf_path and os.path.exists(paper.pdf_path):
        os.remove(paper.pdf_path)
    
    # 2. 数据库级联删除（依赖 ORM 配置）
    db.delete(paper)
    db.commit()
    
    return ApiResponse(code=200, message="论文已彻底删除")
```

---

## 5. 🚦 Known Quirks & Fallbacks (已知痛点与降级策略)

### 5.1 DOI 校园网直连

**工作原理**：
- `DOIScraper` 尝试直接访问 `https://doi.org/{doi}` 获取 HTML
- 从 HTML meta 标签提取元数据

**脆弱性**：
- 某些 DOI 会重定向到需要登录的页面
- 校园网环境可能有代理干扰
- 部分出版商返回 403 Forbidden

**降级策略**：

```python
# ✅ 正确做法 - 静默降级
try:
    doi_result = await fetch_metadata_by_doi(doi)
    if doi_result.get("success"):
        metadata = doi_result["data"]
except Exception as e:
    logger.warning(f"DOI 直连失败: {e}")
    # 不阻断业务，继续使用其他数据源
    pass

# ❌ 错误做法 - 抛异常阻断
if not doi_result.get("success"):
    raise HTTPException(500, "DOI 获取失败")  # 禁止！
```

### 5.2 GLM API 调用超时

**问题**：GLM-5 响应可能较慢（5-15秒）

**解决方案**：
- 前端显示骨架屏/Loading 动画
- 设置合理的超时时间（30秒）
- 超时后降级为基础解析（不调用 LLM）

### 5.3 SerpApi 配额限制

**问题**：免费版 SerpApi 有月度配额限制

**降级策略**：
- 优先使用 Semantic Scholar API（免费无限制）
- SerpApi 失败时静默降级
- 记录失败日志供排查

### 5.4 Semantic Scholar 速率限制 (v5.0.1 新增)

**问题**：Semantic Scholar API 在高频调用时返回 429/403 错误

**Fail-Fast 极速降级机制**：
```python
# backend/app/scraper/semantic_scholar.py
class SemanticScholarRateLimitError(SemanticScholarError):
    """速率限制错误 - 立即降级，不重试！"""
    pass

# 检测 429/403 时立即抛出
if status_code in (429, 403):
    raise SemanticScholarRateLimitError(f"Rate limited ({status_code})")
```

**降级流程**：
1. Semantic Scholar 返回 429/403 → 立即抛出 `SemanticScholarRateLimitError`
2. `paper_parser_service.py` 捕获异常 → 零等待切换 SerpApi
3. SerpApi 搜索 → 返回结果

**关键文件**：
- [`backend/app/scraper/semantic_scholar.py`](backend/app/scraper/semantic_scholar.py) - 添加 `SemanticScholarRateLimitError`
- [`backend/app/services/paper_parser_service.py`](backend/app/services/paper_parser_service.py) - Fail-Fast 降级逻辑

### 5.5 CCF 评级过度清洗修复 (v5.0.1 新增)

**问题**：`_normalize()` 方法过度清洗期刊名，导致 `IEEE Transactions on Computers` → `computers`，丢失关键信息

**修复方案**：
- 删除单词黑名单过滤逻辑
- 只保留最基本的清洗：转小写、移除年份后缀、移除特殊标点
- ⚠️ **红线**：绝不删除 `IEEE`, `ACM`, `Transactions`, `Journal` 等核心关键词

**新增别名映射**：
```python
# backend/app/utils/ranking_dict.py - VENUE_ALIASES
'IEEE Transactions on Computers': 'TC',
'IEEE TC': 'TC',
'IEEE Trans. Comput.': 'TC',
'Transactions on Computers': 'TC',
```

---

## 6. 📅 Current Status & Next Steps (当前状态与待办)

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

### 待办事项 (To-Do)

```markdown
[ ] 性能优化：大量论文时的分页查询优化
[ ] 功能增强：论文标签/分类管理
[ ] 功能增强：导出 BibTeX 格式
[ ] 用户体验：暗色模式支持
[ ] 稳定性：添加更多单元测试
[ ] 文档：API 文档完善
```

---

## 7. 🌊 v6.0.0 架构重构记录 (2026-03-24)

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
const cancelGeneration = () => {
  abortController.abort()
  // 清理 UI 状态
}
```

**后端 (ai_agent.py)**:
```python
async def chat_stream_endpoint(request: Request, ...):
    def check_cancelled():
        return asyncio.current_task().cancelled()
    
    try:
        async for chunk in chat_stream(..., check_cancelled=check_cancelled):
            yield chunk
    except asyncio.CancelledError:
        logger.warning("客户端已断开，事务已回滚")
        db.rollback()
```

### 7.5 JSON 紧箍咒 Prompt

```python
prompt = """
**🚨 最高优先级指令**：
你是一个无情的机器。只能输出一个合法的纯 JSON 对象。
- 不要输出任何 Markdown 标记（例如 ```json）
- 不要包含任何问候、解释或思维过程
- 必须直接以 { 开头，以 } 结尾！
"""
```

### 7.6 性能压榨参数

```python
response = await client.chat.completions.create(
    model=model,
    messages=messages,
    temperature=0.1,  # 降低随机性，提高确定性
    max_tokens=800,   # 压减 token 数，加速响应
    stream=True       # 流式输出
)
```

### 7.7 关键文件变更

| 文件 | 变更内容 |
|------|----------|
| `backend/app/services/llm_service.py` | 无状态重构 + 流式函数 |
| `backend/app/routers/ai_agent.py` | SSE 端点 + 取消检测 |
| `frontend/src/api/index.js` | 流式 API + AbortController |
| `frontend/src/views/ChatView.vue` | 打字机效果 + 停止按钮 |

---

## 8. v6.1.0 代码质量与性能优化 (2026-03-23)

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

### 8.7 新增文件清单

| 文件路径 | 用途 |
|----------|------|
| `backend/app/utils/db_helpers.py` | 数据库查询辅助工具 |
| `backend/app/utils/cache.py` | 内存缓存工具 |
| `backend/app/utils/error_handler.py` | 全局错误处理 |
| `backend/app/utils/prompt_templates.py` | LLM Prompt 模板 |
| `backend/app/middleware/__init__.py` | 中间件模块 |
| `backend/app/middleware/rate_limit.py` | API 速率限制 |
| `frontend/src/components/ToastNotification.vue` | Toast 通知组件 |
| `frontend/src/composables/useToast.js` | Toast 管理器 |

---

## 📎 Quick Reference (快速参考)

### 关键文件索引

| 文件 | 用途 |
|------|------|
| [`backend/app/main.py`](backend/app/main.py) | FastAPI 应用入口 |
| [`backend/app/models/models.py`](backend/app/models/models.py) | 数据模型定义 |
| [`backend/app/routers/papers.py`](backend/app/routers/papers.py) | 论文 API 路由 |
| [`backend/app/services/paper_parser_service.py`](backend/app/services/paper_parser_service.py) | 论文解析服务 |
| [`backend/app/services/llm_service.py`](backend/app/services/llm_service.py) | LLM 服务封装 |
| [`backend/app/utils/ranking_dict.py`](backend/app/utils/ranking_dict.py) | CCF/CORE 评级字典 |
| [`frontend/src/views/PapersView.vue`](frontend/src/views/PapersView.vue) | 论文管理主界面 |
| [`frontend/src/api/index.js`](frontend/src/api/index.js) | API 调用封装 |

### 常用命令

```bash
# 启动后端开发服务器
cd backend && ./venv/bin/uvicorn app.main:app --reload --host 0.0.0.0

# 启动前端开发服务器
cd frontend && npm run dev

# 运行数据库迁移
cd backend && ./venv/bin/python scripts/hotfix_db.py

# 运行测试
cd backend && ./venv/bin/pytest
```

---

> **最后提醒**：当你（AI Agent）在新的会话中阅读此文档时，请务必严格遵守所有红线约束。这些约束是用无数次的调试和崩溃换来的经验教训。**不要试图"优化"或"重构"已固化的核心流程**，除非你有绝对的把握和明确的用户需求。

---

*Document created by CTO AI Agent on 2026-03-23*