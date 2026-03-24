# Scholar Agent 开发设计文档 (DEV_DESIGN)

> **文档性质**：开发者参考文档，包含 API 接口、爬虫设计和打包说明
> **目标读者**：开发者、架构师
> **版本**：v3.0.0
> **最后更新**：2026-03-24

---

## 目录

1. [API 接口设计](#api-接口设计)
2. [爬虫模块设计](#爬虫模块设计)
3. [系统架构](#系统架构)
4. [数据模型](#数据模型)
5. [部署打包](#部署打包)

---

## API 接口设计

### 基础信息

- **Base URL**: `http://localhost:8000/api`
- **Content-Type**: `application/json`
- **响应格式**: JSON

#### 通用响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

#### 错误响应

```json
{
  "detail": "Error message"
}
```

---

### 论文接口

#### 获取论文列表

**GET** `/papers`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码，默认1 |
| page_size | int | 否 | 每页数量，默认20，最大100 |
| search | string | 否 | 搜索关键词 |
| ccf_rank | string | 否 | CCF评级筛选: A/B/C |
| core_rank | string | 否 | CORE评级筛选: A*/A/B/C |
| year | int | 否 | 年份筛选 |

#### 获取单篇论文

**GET** `/papers/{id}`

#### 创建论文

**POST** `/papers`

```json
{
  "title": "论文标题",
  "year": 2024,
  "venue": "发表场所",
  "ccf_rank": "A",
  "core_rank": "A*",
  "abstract": "摘要内容",
  "doi": "10.xxxx/xxxx",
  "author_ids": [1, 2, 3]
}
```

#### 更新论文

**PUT** `/papers/{id}`

#### 删除论文

**DELETE** `/papers/{id}`

---

### 引用接口

#### 获取论文引用明细

**GET** `/citations/paper/{paper_id}`

#### 获取引用统计

**GET** `/citations/stats`

---

### 仪表盘接口

#### 获取统计数据

**GET** `/dashboard/stats`

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "total_papers": 10,
    "total_citations": 1500,
    "big_shot_citations": 150,
    "ccf_a_papers": 3,
    "ccf_b_papers": 4,
    "ccf_c_papers": 2,
    "recent_citations": [
      {"date": "2024-01", "count": 50}
    ]
  }
}
```

#### 获取最近引用

**GET** `/dashboard/recent-citations?limit=10`

#### 获取大佬作者列表

**GET** `/dashboard/big-shot-authors`

---

### 同步接口

#### 触发 Google Scholar 同步

**POST** `/sync/scholar`

```json
{
  "title": "论文标题",
  "maxResults": 10
}
```

#### 从个人主页同步

**POST** `/sync/homepage`

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| url | string | 是 | 个人主页URL |

---

### AI Agent API

#### AI 智能总结论文

**POST** `/api/ai/summarize-paper/{paper_id}`

使用 GLM-5 大模型智能分析论文，生成关键词、一句话总结和学术价值分析。

| 参数 | 类型 | 说明 |
|------|------|------|
| paper_id | integer | 论文 ID |

#### 获取 AI 服务状态

**GET** `/api/ai/status`

---

### 分类管理接口

#### 获取分类列表

**GET** `/categories`

#### 创建分类

**POST** `/categories`

```json
{
  "name": "分类名称",
  "description": "描述",
  "parent_id": null
}
```

---

### 导出接口

#### 导出论文 CSV

**GET** `/export/papers/csv`

#### 导出论文 PDF

**GET** `/export/papers/pdf`

#### 导出论文 BibTeX

**GET** `/export/papers/bibtex`

#### 导出论文 JSON

**GET** `/export/papers/json`

---

### 设置接口

#### 获取所有设置

**GET** `/settings`

#### 更新设置

**PUT** `/settings/{key}`

```json
{
  "value": "设置值",
  "description": "描述"
}
```

---

## 爬虫模块设计

### 架构概述

```
backend/app/scraper/
├── __init__.py
├── base.py              # 爬虫基类
├── google_scholar.py    # Google Scholar 爬虫 (SerpApi)
├── semantic_scholar.py  # Semantic Scholar API (免费)
└── doi_scraper.py       # DOI 直连爬虫
```

### 爬虫基类设计

```python
from abc import ABC, abstractmethod

class BaseScraper(ABC):
    """爬虫基类"""
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
    
    async def fetch(self, url: str) -> Optional[str]:
        """获取 HTML 内容"""
        pass
    
    @abstractmethod
    def parse(self, html: str) -> Dict[str, Any]:
        """解析 HTML，提取结构化数据"""
        pass
    
    @abstractmethod
    def _extract_data(self, soup) -> Dict[str, Any]:
        """提取核心数据"""
        pass
```

### Google Scholar 爬虫

#### 当前实现

使用 **SerpApi** (需要付费) 提供稳定的 Google Scholar API 服务。

```python
class GoogleScholarScraper(BaseScraper):
    """Google Scholar 爬虫 - 使用 SerpApi"""
    
    def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
        super().__init__(timeout)
        self.api_key = api_key or os.getenv('SERPAPI_KEY')
    
    async def get_citations_by_paper_title(
        self, 
        title: str, 
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """通过论文标题获取引用数据"""
        params = {
            "engine": "google_scholar",
            "q": title,
            "api_key": self.api_key
        }
        # 调用 SerpAPI...
```

#### 配置

在 `.env` 文件中配置：

```
SERPAPI_KEY=your_api_key_here
```

### Semantic Scholar 爬虫

#### 特点

- **免费 API**，无需密钥
- 提供 5000 请求/5 分钟配额
- 支持论文搜索、引用获取、作者信息查询

#### 实现

```python
class SemanticScholarScraper(BaseScraper):
    """Semantic Scholar API 爬虫 - 免费"""
    
    BASE_URL = "https://api.semanticscholar.org/graph/v1"
    
    async def search_papers(
        self, 
        query: str, 
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """搜索论文"""
        params = {
            "query": query,
            "limit": min(max_results, 100),
            "fields": "title,abstract,authors,venue,year,citationCount,doi"
        }
        # 调用 API...
    
    async def get_paper_citations(
        self, 
        paper_id: str, 
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """获取论文引用"""
        # 调用 API...
```

### DOI 直连爬虫

#### 特点

- 直接通过 DOI 解析到出版社网站
- 提取论文元数据（标题、作者、摘要等）
- 使用 Beautiful Soup 解析 HTML

#### 实现

```python
class DOIScraper(BaseScraper):
    """DOI 直连爬虫"""
    
    async def fetch_by_doi(self, doi: str) -> Dict[str, Any]:
        """通过 DOI 获取论文元数据"""
        # 1. 解析 DOI 获取实际 URL
        url = await self.resolve_doi(doi)
        
        # 2. 获取 HTML
        html = await self.fetch_html(url)
        
        # 3. 解析元数据
        metadata = self.extract_metadata_from_html(html, url)
        
        return metadata
```

### 个人主页爬虫

#### 特点

- 使用 GLM-5 大模型智能识别学者荣誉
- 关键词匹配兜底方案
- 支持 URL 和文本两种输入

#### 实现

```python
class HomepageCrawler(BaseScraper):
    """个人主页爬虫 - 结合 GLM-5 大模型"""
    
    HONOR_KEYWORDS = [
        "IEEE Fellow",
        "AAAI Fellow",
        "ACM Fellow",
        # ... 更多关键词
    ]
    
    async def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
        """从个人主页提取荣誉信息"""
        # 1. 获取 HTML
        html = await self.fetch_html(url)
        
        # 2. 提取文本
        text = self.extract_text_from_html(html)
        
        # 3. GLM-5 大模型识别
        try:
            honors = await self.call_glm_api(text)
        except Exception:
            # 降级：关键词匹配
            honors = self.keyword_matching_fallback(text)
        
        return {
            "name": self._extract_name(html),
            "institution": self._extract_institution(html),
            "honors": honors
        }
```

---

## 系统架构

### 整体架构

```
┌─────────────────────────────────────────────────┐
│                    前端 (Vue 3)                  │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐   │
│  │  论文库   │  │  仪表盘  │  │  AI 研讨室  │   │
│  └──────────┘  └──────────┘  └─────────────┘   │
└─────────────────┬───────────────────────────────┘
                  │ HTTP/JSON
                  ↓
┌─────────────────────────────────────────────────┐
│               后端 (FastAPI)                     │
│  ┌──────────────────────────────────────────┐   │
│  │           API 路由层                      │   │
│  │  papers | citations | dashboard | ai    │   │
│  └───────────────┬──────────────────────────┘   │
│                  ↓                               │
│  ┌──────────────────────────────────────────┐   │
│  │           服务层                          │   │
│  │  paper_parser | llm | ranking           │   │
│  └───────────────┬──────────────────────────┘   │
│                  ↓                               │
│  ┌──────────────────────────────────────────┐   │
│  │           爬虫层                          │   │
│  │  google_scholar | semantic | doi        │   │
│  └───────────────┬──────────────────────────┘   │
│                  ↓                               │
│  ┌──────────────────────────────────────────┐   │
│  │           数据层                          │   │
│  │  SQLAlchemy ORM + SQLite                 │   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
                  │
                  ↓
┌─────────────────────────────────────────────────┐
│              外部服务                            │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐   │
│  │ SerpApi  │  │ GLM-5    │  │ S2 API      │   │
│  └──────────┘  └──────────┘  └─────────────┘   │
└─────────────────────────────────────────────────┘
```

### 技术栈

| 层次 | 技术栈 |
|------|--------|
| 前端 | Vue 3 + Vite + TailwindCSS + Axios |
| 后端 | FastAPI + SQLAlchemy + SQLite |
| AI | GLM-5 大模型 (OpenAI 兼容 API) |
| 爬虫 | SerpApi + Semantic Scholar API + Beautiful Soup |

---

## 数据模型

### 核心实体

```python
# 论文
class Paper(Base):
    id = Column(Integer, primary_key=True)
    title = Column(String(500), index=True)
    abstract = Column(Text)
    year = Column(Integer, index=True)
    venue = Column(String(200), index=True)
    doi = Column(String(100), index=True)
    ccf_rank = Column(String(2), index=True)  # A/B/C
    core_rank = Column(String(2), index=True) # A*/A/B/C
    citation_count = Column(Integer, index=True)
    pdf_path = Column(String(500))
    is_read = Column(Boolean, default=False, index=True)

# 作者
class Author(Base):
    id = Column(Integer, primary_key=True)
    name = Column(String(100), index=True)
    institution = Column(String(200), index=True)
    is_big_shot = Column(Boolean, index=True)

# 引用
class Citation(Base):
    id = Column(Integer, primary_key=True)
    original_paper_id = Column(Integer, index=True)
    citing_paper_title = Column(String(500))
    citing_paper_venue = Column(String(200))
    citing_year = Column(Integer, index=True)
```

---

## 部署打包

### 项目结构

```
ScholarAgent/
├── ScholarAgent.exe          # 启动器程序（Windows）
├── start.bat                 # Windows 启动脚本
├── start.sh                  # Linux/Mac 启动脚本
├── backend/                  # 后端服务
│   ├── app/                  # FastAPI 应用
│   ├── data/                 # SQLite 数据库
│   ├── venv/                 # Python 虚拟环境
│   └── requirements.txt      # Python 依赖
├── frontend/                 # 前端
│   └── dist/                 # 构建后的静态文件
├── docs/                     # 文档
└── README.md                 # 说明文档
```

### Windows 环境打包

```bash
# 1. 安装依赖
cd backend
python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
pip install pyinstaller
cd ..

# 2. 构建前端
cd frontend
npm install
npm run build
cd ..

# 3. 构建启动器
cd launcher
pyinstaller --clean launcher.spec
cd ..

# 4. 运行打包脚本
build.bat
```

### Linux/Mac 环境打包

```bash
# 1. 安装依赖
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install pyinstaller
cd ..

# 2. 构建前端
cd frontend
npm install
npm run build
cd ..

# 3. 运行打包脚本
chmod +x build.sh
./build.sh
```

### 使用方法

**Windows 用户**：
1. 解压 `ScholarAgent.zip`
2. 双击 `ScholarAgent.exe` 启动
3. 等待加载动画完成后自动打开浏览器

**Linux/Mac 用户**：
1. 解压 `ScholarAgent.zip`
2. 运行 `./start.sh`
3. 在浏览器中访问 http://localhost:3000

### 开发模式

```bash
# 启动后端
cd backend
source venv/bin/activate
python -m uvicorn app.main:app --reload --port 8000

# 启动前端
cd frontend
npm run dev
```

### 启动器功能

启动器程序会：
1. 显示加载动画窗口
2. 启动后端服务（端口 8000）
3. 启动前端服务（端口 3000）
4. 等待服务就绪后自动打开浏览器
5. 关闭加载动画窗口

---

## 注意事项

1. **端口占用**：确保 8000 和 3000 端口未被占用
2. **防火墙**：首次运行可能需要允许防火墙访问
3. **数据库**：首次运行会自动创建 SQLite 数据库
4. **API Key**：需要在 `.env` 文件中配置 GLM-5 API Key

---

*Document created on 2026-03-24*