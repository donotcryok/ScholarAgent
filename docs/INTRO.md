# 📚 Scholar Agent 项目工作原理详解

> 本文档面向开发者，详细介绍系统的架构设计、数据流程和核心技术实现。

---

## 一、系统架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端 (Vue 3 + Vite)                        │
│  PapersView.vue → API 调用 → 展示论文列表、候选选择、对话界面      │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTP/SSE
┌───────────────────────────────▼─────────────────────────────────┐
│                     后端 (FastAPI + SQLAlchemy)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Routers   │  │  Services   │  │   Scrapers  │              │
│  │  papers.py  │  │ paper_parser│  │ semantic_   │              │
│  │  ai_agent.py│  │ llm_service │  │ scholar.py  │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└───────────────────────────────┬─────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────┐
│                     数据层 (SQLite + 文件系统)                     │
│  scholar.db (论文/作者/引用/对话历史)  +  PDF 文件存储             │
└─────────────────────────────────────────────────────────────────┘
```

### 技术栈一览

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | Vue 3 + Vite + TailwindCSS | 响应式 UI，组件化开发 |
| 后端 | FastAPI + SQLAlchemy | 异步 API，ORM 数据库操作 |
| 数据库 | SQLite | 轻量级嵌入式数据库，适合个人使用 |
| 大模型 | GLM-5 (OpenAI 兼容 API) | 论文解析、AI 对话 |
| 外部 API | Semantic Scholar, SerpApi | 论文元数据、引用数据获取 |

---

## 二、添加论文的完整流程

### 流程图

```
用户输入论文标题/DOI/arXiv ID
           │
           ▼
    ┌──────────────┐
    │  前端调用 API  │
    │  POST /papers │
    │  /auto-parse  │
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │  输入类型检测  │ ← DOI? arXiv? 标题? URL?
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │  多引擎获取    │ ← DOI直连 → Semantic Scholar → LLM补全
    │  元数据       │
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │  CCF/CORE    │ ← 括号简称 → 全称别名 → 模糊匹配
    │  评级校验     │
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │  数据持久化    │ → SQLite (papers, authors, paper_author_links)
    └──────────────┘
```

### 步骤 1: 用户输入 → 前端调用

```javascript
// frontend/src/api/index.js
export const parsePaper = (data, signal = null) => {
  return api.post('/papers/auto-parse', data, { signal })
}
```

**前端发送的数据结构**：
```json
{
  "title": "Attention Is All You Need"
}
```

### 步骤 2: 后端路由处理

```python
# backend/app/routers/papers.py:327
@router.post("/auto-parse")
async def create_paper_auto(paper_data: PaperAutoCreate, db: Session):
    # 调用解析服务
    result = await parse_paper_from_title(paper_data.title, db)
```

### 步骤 3: 多引擎元数据获取

```python
# backend/app/services/paper_parser_service.py
async def parse_paper(self, query: str) -> Dict[str, Any]:
    # 1. 检测输入类型 (DOI/arXiv/标题/URL)
    input_type, value = self.detect_input_type(query)
    
    # 2. 根据类型选择数据源
    if input_type == "doi":
        # DOI 直连抓取 (doi_scraper.py)
        metadata = await self.search_paper_by_doi(value)
    elif input_type == "arxiv":
        # arXiv API
        metadata = await self.search_paper_by_arxiv(value)
    else:
        # 标题搜索 → Semantic Scholar API
        metadata = await self.search_paper_by_title(value)
    
    # 3. LLM 补全元数据 (可选)
    if self.glm_api_key:
        metadata = await self.extract_metadata_with_llm(metadata, query)
    
    # 4. CCF/CORE 评级校验
    ccf_rank, core_rank = verify_ranks(metadata.get("venue"))
```

**数据源优先级**：
```
DOI 直连 (最准确) → Semantic Scholar (最全面) → LLM 补全 (兜底)
```

### 步骤 4: 数据持久化

```python
# backend/app/routers/papers.py:384-406
paper = Paper(
    title=metadata.get("title"),
    year=metadata.get("year"),
    venue=metadata.get("venue"),
    ccf_rank=metadata.get("ccf_rank"),      # CCF 评级
    core_rank=metadata.get("core_rank"),    # CORE 评级
    abstract=metadata.get("abstract"),
    doi=metadata.get("doi"),
    authors_list=json.dumps(authors),       # JSON 格式存储
    s2_paper_id=metadata.get("paper_id"),   # Semantic Scholar ID
    data_source=metadata.get("source"),     # 数据来源标记
)
db.add(paper)
db.commit()
```

---

## 三、数据存储结构

### 核心表结构 (SQLite)

```sql
-- 论文表 (主表)
CREATE TABLE papers (
    id INTEGER PRIMARY KEY,
    title VARCHAR(500) NOT NULL,        -- 论文标题
    year INTEGER,                        -- 发表年份
    venue VARCHAR(200),                  -- 会议/期刊名
    ccf_rank VARCHAR(2),                 -- CCF 评级 (A/B/C)
    core_rank VARCHAR(3),                -- CORE 评级 (A*/A/B/C)
    abstract TEXT,                       -- 摘要
    doi VARCHAR(100),                    -- DOI
    authors_list TEXT,                   -- 作者列表 (JSON)
    s2_paper_id VARCHAR(100),            -- Semantic Scholar ID
    citation_count INTEGER DEFAULT 0,    -- 引用数
    keywords TEXT,                       -- 关键词 (JSON)
    created_at DATETIME
);

-- 作者表
CREATE TABLE authors (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    institution VARCHAR(200),
    is_big_shot BOOLEAN DEFAULT FALSE    -- 是否为学术大佬
);

-- 论文-作者关联表 (多对多)
CREATE TABLE paper_author_links (
    paper_id INTEGER,
    author_id INTEGER,
    author_order INTEGER,                -- 作者顺序
    is_first_author BOOLEAN,             -- 是否第一作者
    is_corresponding_author BOOLEAN      -- 是否通讯作者
);

-- 引用表 (谁引用了这篇论文)
CREATE TABLE citations (
    id INTEGER PRIMARY KEY,
    original_paper_id INTEGER,           -- 被引用论文 ID
    citing_paper_title VARCHAR(500),     -- 引用论文标题
    citing_paper_venue VARCHAR(200),     -- 引用论文发表场所
    citing_year INTEGER,                 -- 引用年份
    citing_doi VARCHAR(100)              -- 引用论文 DOI
);

-- 对话历史表
CREATE TABLE chat_history (
    id INTEGER PRIMARY KEY,
    paper_id INTEGER,                    -- 关联论文
    role VARCHAR(20),                    -- user/assistant
    content TEXT,                        -- 对话内容
    created_at DATETIME
);
```

### 数据关系图 (ER 图)

```
┌──────────────┐       ┌───────────────────┐       ┌──────────────┐
│    Paper     │ 1───N │ PaperAuthorLink   │ N───1 │    Author    │
│  (论文表)    │       │   (关联表)         │       │   (作者表)   │
└──────────────┘       └───────────────────┘       └──────────────┘
       │
       │ 1
       │
       N
┌──────────────┐       ┌──────────────┐
│ ChatHistory  │       │   Citation   │
│  (对话历史)  │       │   (引用表)   │
└──────────────┘       └──────────────┘
```

### 字段说明

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `ccf_rank` | VARCHAR(2) | CCF 评级 | 'A', 'B', 'C' |
| `core_rank` | VARCHAR(3) | CORE 评级 | 'A*', 'A', 'B', 'C' |
| `authors_list` | TEXT (JSON) | 作者列表 | `["张三", "李四"]` |
| `s2_paper_id` | VARCHAR(100) | Semantic Scholar Paper ID | `204e3073870fae3d058cbc89c69ce0ee93ce5cfc` |
| `data_source` | VARCHAR(50) | 数据来源 | `semantic_scholar`, `doi_scraper`, `llm` |

---

## 四、与大模型对话的流程

### 流程图

```
用户输入问题
     │
     ▼
┌──────────────┐
│  前端发起 SSE │ ← EventSource 流式连接
│  请求        │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  加载论文    │ ← 从 SQLite 读取 paper 记录
│  加载历史    │ ← 从 chat_history 读取对话历史
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  构建 Prompt │ ← 系统提示 + 论文信息 + 历史对话 + 用户问题
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  调用 GLM-5  │ ← AsyncOpenAI 流式 API
│  (流式输出)  │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  保存对话    │ → chat_history 表
│  历史记录    │
└──────────────┘
```

### 步骤 1: 前端发起对话请求

```javascript
// frontend/src/api/index.js:574
export const aiChatStream = (paperId, message, { onChunk, onDone, onError }) => {
  // SSE 流式请求
  const eventSource = new EventSource(
    `/api/ai/chat/${paperId}/stream?message=${encodeURIComponent(message)}`
  )
  eventSource.onmessage = (event) => onChunk(event.data)
}
```

### 步骤 2: 后端构建 Prompt 并调用 LLM

```python
# backend/app/routers/ai_agent.py:306-350
@router.get("/chat/{paper_id}/stream")
async def chat_with_paper_stream_endpoint(paper_id: int, message: str, db: Session):
    # 1. 从数据库加载论文
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    
    # 2. 加载历史对话
    history = db.query(ChatHistory).filter(ChatHistory.paper_id == paper_id).all()
    
    # 3. 调用 LLM 服务 (流式)
    async def generate():
        async for chunk in chat_about_paper_stream(
            paper_title=paper.title,
            paper_venue=paper.venue,
            paper_year=paper.year,
            paper_abstract=paper.abstract,
            user_message=message,
            chat_history=history
        ):
            yield f"data: {json.dumps({'content': chunk})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")
```

### 步骤 3: LLM 服务处理

```python
# backend/app/services/llm_service.py:468-564
async def chat_about_paper_stream(
    paper_title: str,
    paper_abstract: Optional[str],
    user_message: str,
    chat_history: List[Dict],
    api_key: str,
    check_cancelled: Callable
) -> AsyncGenerator[str, None]:
    
    # 构建 Prompt
    messages = [
        {"role": "system", "content": "你是一位专业的学术研究助手..."},
        {"role": "user", "content": f"论文标题: {paper_title}\n摘要: {paper_abstract}\n\n问题: {user_message}"}
    ]
    
    # 添加历史对话
    for msg in chat_history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    
    # 调用 GLM-5 API (流式)
    client = AsyncOpenAI(api_key=api_key, base_url=base_url)
    response = await client.chat.completions.create(
        model="glm-5",
        messages=messages,
        stream=True  # 流式输出
    )
    
    async for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
```

### 步骤 4: 对话历史持久化

```python
# backend/app/routers/ai_agent.py:272-288
# 保存到 chat_history 表
user_msg = ChatHistory(paper_id=paper_id, role="user", content=message)
ai_msg = ChatHistory(paper_id=paper_id, role="assistant", content=reply)
db.add(user_msg)
db.add(ai_msg)
db.commit()
```

---

## 五、关键技术点

### 1. 多数据源融合策略

```
DOI 直连 (最准确) → Semantic Scholar (最全面) → LLM 补全 (兜底)
```

| 数据源 | 准确度 | 覆盖度 | 速度 | 使用场景 |
|--------|--------|--------|------|----------|
| DOI 直连 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | 有 DOI 时优先使用 |
| Semantic Scholar | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 标题搜索首选 |
| LLM 补全 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐ | 其他来源缺失时兜底 |

### 2. CCF 评级三重匹配

```
括号简称提取 (ICCAD) → 全称别名匹配 → 模糊匹配 (相似度 > 85%)
```

**示例**：
```
输入: "2020 IEEE/ACM International Conference On Computer Aided Design (ICCAD)"
     ↓
Step 1: 提取括号简称 "ICCAD" → 匹配成功 → CCF-B
```

**代码实现**：
```python
# backend/app/utils/ranking_dict.py
def _extract_acronym(self, venue: str) -> Optional[str]:
    """智能提取括号内的会议/期刊简称"""
    match = re.search(r'\(([A-Za-z][A-Za-z\-]{2,9})\)', venue)
    if match:
        return match.group(1).upper()  # ICCAD, DAC, CVPR...
    return None
```

### 3. 流式响应 (SSE)

**优势**：
- 避免"读条假死"，实时输出大模型回复
- 支持客户端断开检测，节省 API 调用

**实现**：
```python
# 后端返回 StreamingResponse
return StreamingResponse(generate(), media_type="text/event-stream")

# 前端使用 EventSource 接收
const eventSource = new EventSource(url)
eventSource.onmessage = (event) => onChunk(event.data)
```

### 4. API Key 优先级

```python
# 环境变量 (.env) > 数据库设置 (SystemSettings)
if key in API_KEY_FIELDS:
    env_value = getattr(env_settings, key, None)
    if env_value:
        return env_value  # 环境变量优先
```

**原因**：数据库中可能存储了旧的 API Key，环境变量优先确保 `.env` 文件的修改能立即生效。

### 5. 引用同步双引擎兜底

```
Semantic Scholar (主引擎) → Google Scholar/SerpApi (备用引擎)
```

**降级逻辑**：
```python
# 第一阶段：尝试 Semantic Scholar
try:
    citations = await s2_scraper.get_paper_citations(...)
except Exception:
    logger.warning("Semantic Scholar 失败，准备降级...")

# 第二阶段：Google Scholar 兜底
if not citations:
    gs_scraper = GoogleScholarScraper()
    citations = await gs_scraper.get_citations_by_paper_title(...)
```

---

## 六、文件存储位置

```
backend/
├── data/
│   └── scholar.db          # SQLite 数据库 (所有结构化数据)
├── app/
│   ├── models/
│   │   └── models.py       # 数据模型定义
│   ├── routers/
│   │   ├── papers.py       # 论文 CRUD API
│   │   ├── ai_agent.py     # AI 对话 API
│   │   ├── sync.py         # 引用同步 API
│   │   └── dashboard.py    # 仪表盘统计 API
│   ├── services/
│   │   ├── paper_parser_service.py  # 论文解析引擎
│   │   ├── llm_service.py           # LLM 服务封装
│   │   └── citation_sync_service.py # 引用同步服务
│   ├── scraper/
│   │   ├── semantic_scholar.py      # S2 API 爬虫
│   │   ├── google_scholar.py        # Google Scholar 爬虫
│   │   └── doi_scraper.py           # DOI 元数据提取
│   └── utils/
│       ├── ranking_dict.py          # CCF/CORE 评级字典
│       └── prompt_templates.py      # LLM Prompt 模板
├── .env                    # 环境变量 (API Keys)
└── requirements.txt        # Python 依赖

frontend/
├── src/
│   ├── views/
│   │   ├── PapersView.vue # 论文列表页
│   │   ├── ChatView.vue   # AI 对话页
│   │   └── DashboardView.vue # 仪表盘
│   ├── api/
│   │   └── index.js       # API 调用封装
│   └── composables/
│       └── useToast.js    # Toast 通知
└── package.json           # 前端依赖
```

---

## 七、API 接口一览

### 论文相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/papers` | 获取论文列表 |
| POST | `/api/papers/auto-parse` | 自动解析创建论文 |
| GET | `/api/papers/{id}` | 获取单篇论文详情 |
| PUT | `/api/papers/{id}` | 更新论文信息 |
| DELETE | `/api/papers/{id}` | 删除论文 |

### AI 对话相关

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/ai/chat/{paper_id}` | 与 AI 对话 (非流式) |
| GET | `/api/ai/chat/{paper_id}/stream` | 与 AI 对话 (流式 SSE) |
| GET | `/api/ai/chat/{paper_id}/history` | 获取对话历史 |
| DELETE | `/api/ai/chat/{paper_id}/history` | 清空对话历史 |

### 引用同步相关

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/sync/scholar` | 同步论文引用数据 |
| GET | `/api/sync/status` | 获取同步状态 |

---

## 八、环境配置

### 必需的环境变量

```bash
# backend/.env

# GLM-5 大模型配置 (必需)
GLM_API_KEY=your_glm_api_key
GLM_BASE_URL=https://aihub.arcsysu.cn/v1/
GLM_MODEL=glm-5

# Semantic Scholar API (推荐)
SEMANTIC_SCHOLAR_API_KEY=your_s2_api_key

# SerpApi (可选，用于 Google Scholar 兜底)
SERPAPI_KEY=your_serpapi_key
```

### 启动命令

```bash
# 后端
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 前端
cd frontend
npm run dev
```

---

## 九、常见问题

### Q1: 论文解析失败怎么办？

**排查步骤**：
1. 检查 API Key 是否配置正确
2. 查看后端日志，确认是哪个数据源失败
3. 尝试使用 DOI 输入，准确度更高

### Q2: CCF 评级识别不准确？

**原因**：本地字典可能未收录该会议/期刊

**解决方案**：
1. 检查 `backend/app/utils/ranking_dict.py` 中的 `CCF_DICT` 和 `VENUE_ALIASES`
2. 添加缺失的会议全称或别名

### Q3: AI 对话响应慢？

**原因**：大模型 API 调用需要时间

**优化方案**：
1. 使用流式响应 (SSE)，实时显示输出
2. 检查网络连接，确保 API 可达

---

## 十、扩展阅读

- [用户指南](./USER_GUIDE.md) - 面向用户的使用说明
- [开发日志](./DEV_LOG.md) - 版本更新记录
- [记忆库](./memory_bank.md) - 项目核心知识库