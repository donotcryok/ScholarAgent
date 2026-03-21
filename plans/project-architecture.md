# 科研文献及学者关系管理系统 - 项目架构设计

## 1. 项目概述

### 1.1 项目名称
Scholar Agent - 科研文献及学者关系管理系统

### 1.2 核心功能
1. **我的论文库**: 支持CRUD管理个人论文
2. **评级标签**: 包含CCF (A/B/C) 和 CORE index (A*/A/B/C) 字段
3. **引用网络追踪**: 论文A被论文B引用，记录论文B的标题、作者、机构
4. **学者画像提取**: 识别引用者是否为大佬，包含IEEE Fellow、AAAI Fellow等荣誉
5. **爬虫模块**: 从Google Scholar和个人主页抓取信息（Mock优先）

### 1.3 技术栈
- **后端**: Python 3 + FastAPI + SQLite + SQLAlchemy
- **前端**: Vue 3 (Composition API) + TailwindCSS
- **爬虫**: BeautifulSoup / Scrapy / Scholarly (预留结构)

---

## 2. 目录结构

```
scholar-agent/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI 应用入口
│   │   ├── config.py               # 配置文件
│   │   ├── database.py             # 数据库连接
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── models.py           # SQLAlchemy 模型
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py          # Pydantic 模型
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── papers.py           # 论文相关路由
│   │   │   ├── citations.py        # 引用相关路由
│   │   │   └── sync.py             # 同步相关路由
│   │   └── scraper/
│   │       ├── __init__.py
│   │       ├── base.py             # 爬虫基类
│   │       ├── google_scholar.py   # Google Scholar 爬虫 (Mock)
│   │       └── homepage.py         # 个人主页爬虫 (Mock)
│   ├── scripts/
│   │   └── init_db.py              # 数据库初始化脚本
│   ├── data/
│   │   └── scholar.db              # SQLite 数据库文件
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── main.js
│   │   ├── App.vue
│   │   ├── components/
│   │   │   ├── Dashboard.vue       # 仪表盘组件
│   │   │   ├── PaperList.vue       # 论文列表组件
│   │   │   ├── CitationDetail.vue  # 引用详情组件
│   │   │   └── common/
│   │   │       ├── Header.vue
│   │   │       ├── Sidebar.vue
│   │   │       └── TagBadge.vue
│   │   ├── views/
│   │   │   ├── HomeView.vue
│   │   │   ├── PapersView.vue
│   │   │   └── CitationsView.vue
│   │   ├── api/
│   │   │   └── index.js            # API 调用封装
│   │   ├── router/
│   │   │   └── index.js            # Vue Router 配置
│   │   └── assets/
│   │       └── main.css            # TailwindCSS 入口
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── index.html
├── docs/
│   ├── README.md                   # 使用文档
│   ├── API.md                      # API 文档
│   └── SCRAPER_GUIDE.md            # 爬虫模块接入指南
├── PROGRESS.md                     # 开发进度日志
└── README.md                       # 项目说明
```

---

## 3. 数据库设计

### 3.1 ER图 (Mermaid)

```mermaid
erDiagram
    Paper ||--o{ Citation : "被引用"
    Paper ||--o{ PaperAuthorLink : "拥有"
    Author ||--o{ PaperAuthorLink : "撰写"
    Citation ||--o{ CitationAuthor : "包含"
    Author ||--o{ CitationAuthor : "引用者"

    Paper {
        int id PK
        string title
        int year
        string venue
        string ccf_rank
        string core_rank
        int citation_count
        datetime created_at
        datetime updated_at
    }

    Citation {
        int id PK
        int original_paper_id FK
        string citing_paper_title
        string citing_paper_venue
        int citing_year
        datetime created_at
    }

    Author {
        int id PK
        string name
        string institution
        string profile_url
        string honors
        bool is_big_shot
        datetime created_at
    }

    PaperAuthorLink {
        int id PK
        int paper_id FK
        int author_id FK
        int author_order
    }

    CitationAuthor {
        int id PK
        int citation_id FK
        int author_id FK
        int author_order
    }
```

### 3.2 表结构详细设计

#### Paper 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| title | VARCHAR(500) | 论文标题 |
| year | INTEGER | 发表年份 |
| venue | VARCHAR(200) | 发表会议/期刊 |
| ccf_rank | VARCHAR(2) | CCF评级: A/B/C/None |
| core_rank | VARCHAR(2) | CORE评级: A*/A/B/C/None |
| citation_count | INTEGER | 总引用次数 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

#### Citation 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| original_paper_id | INTEGER | 外键，被引用论文ID |
| citing_paper_title | VARCHAR(500) | 引用论文标题 |
| citing_paper_venue | VARCHAR(200) | 引用论文发表场所 |
| citing_year | INTEGER | 引用年份 |
| created_at | DATETIME | 创建时间 |

#### Author 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| name | VARCHAR(100) | 作者姓名 |
| institution | VARCHAR(200) | 所属机构 |
| profile_url | VARCHAR(500) | 个人主页URL |
| honors | TEXT | 荣誉列表，JSON格式 |
| is_big_shot | BOOLEAN | 是否为大佬 |
| created_at | DATETIME | 创建时间 |

#### PaperAuthorLink 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| paper_id | INTEGER | 外键，论文ID |
| author_id | INTEGER | 外键，作者ID |
| author_order | INTEGER | 作者顺序 |

#### CitationAuthor 表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| citation_id | INTEGER | 外键，引用记录ID |
| author_id | INTEGER | 外键，作者ID |
| author_order | INTEGER | 作者顺序 |

---

## 4. API 设计

### 4.1 API 端点列表

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | /api/papers | 获取论文列表 |
| GET | /api/papers/{id} | 获取单篇论文详情 |
| POST | /api/papers | 创建新论文 |
| PUT | /api/papers/{id} | 更新论文 |
| DELETE | /api/papers/{id} | 删除论文 |
| GET | /api/papers/{id}/citations | 获取论文引用明细 |
| GET | /api/authors | 获取作者列表 |
| GET | /api/authors/{id} | 获取作者详情 |
| GET | /api/dashboard/stats | 获取仪表盘统计数据 |
| POST | /api/sync/scholar | 触发爬虫同步 |

### 4.2 响应格式

#### 论文列表响应
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "papers": [
      {
        "id": 1,
        "title": "Deep Learning for Natural Language Processing",
        "year": 2023,
        "venue": "ACL",
        "ccf_rank": "A",
        "core_rank": "A*",
        "citation_count": 150,
        "authors": [
          {
            "id": 1,
            "name": "张三",
            "institution": "清华大学",
            "is_big_shot": true,
            "honors": ["IEEE Fellow", "AAAI Fellow"]
          }
        ]
      }
    ],
    "total": 10,
    "page": 1,
    "page_size": 20
  }
}
```

#### 引用明细响应
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "paper": {
      "id": 1,
      "title": "Deep Learning for Natural Language Processing"
    },
    "citations": [
      {
        "id": 1,
        "citing_paper_title": "A Survey on NLP Techniques",
        "citing_paper_venue": "EMNLP",
        "citing_year": 2024,
        "authors": [
          {
            "id": 2,
            "name": "李四",
            "institution": "北京大学",
            "is_big_shot": false,
            "honors": []
          }
        ]
      }
    ],
    "total_citations": 150,
    "big_shot_citations": 25
  }
}
```

#### 仪表盘统计响应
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
    "core_a_star_papers": 2,
    "core_a_papers": 3,
    "recent_citations": [
      {"date": "2024-01", "count": 50},
      {"date": "2024-02", "count": 75}
    ]
  }
}
```

---

## 5. 前端页面设计

### 5.1 页面结构

```mermaid
flowchart TB
    subgraph App[Scholar Agent]
        Header[Header 导航栏]
        Sidebar[Sidebar 侧边栏]
        Main[Main 内容区]
    end
    
    subgraph Pages[页面]
        Dashboard[仪表盘 Dashboard]
        Papers[论文列表 Papers]
        Citations[引用详情 Citations]
    end
    
    Main --> Pages
    Sidebar --> Dashboard
    Sidebar --> Papers
    Papers --> Citations
```

### 5.2 组件设计

#### Dashboard 仪表盘
- 统计卡片: 论文总数、总引用量、大佬引用次数
- 图表: 引用趋势图、评级分布图
- 最近引用列表

#### PaperList 论文列表
- 表格展示论文
- CCF/CORE标签颜色区分:
  - CCF A: 红色
  - CCF B: 橙色
  - CCF C: 黄色
  - CORE A*: 紫色
  - CORE A: 蓝色
  - CORE B: 绿色
  - CORE C: 灰色
- 搜索、筛选、排序功能
- 点击跳转引用详情

#### CitationDetail 引用详情
- 论文基本信息
- 引用者列表
- 高亮显示大佬作者
- 显示作者机构和荣誉

---

## 6. 爬虫模块设计 (Mock优先)

### 6.1 模块结构

```python
# scraper/base.py
class BaseScraper:
    """爬虫基类"""
    async def fetch(self, url: str) -> str:
        # 预留: HTTP请求逻辑
        pass
    
    def parse(self, html: str) -> dict:
        # 预留: HTML解析逻辑
        pass

# scraper/google_scholar.py
class GoogleScholarScraper(BaseScraper):
    """Google Scholar 爬虫"""
    def get_citations_by_paper_title(self, title: str) -> list:
        """
        TODO: 未来接入真实API
        当前返回Mock数据
        """
        return self._get_mock_citations(title)
    
    def _get_mock_citations(self, title: str) -> list:
        # 返回Mock数据
        pass

# scraper/homepage.py
class HomepageCrawler(BaseScraper):
    """个人主页爬虫"""
    def extract_honors_from_html(self, url: str) -> list:
        """
        TODO: 未来接入BeautifulSoup解析
        当前返回Mock数据
        """
        return self._get_mock_honors(url)
    
    def _get_mock_honors(self, url: str) -> list:
        # 返回Mock数据
        pass
```

### 6.2 Mock数据示例

```python
MOCK_AUTHORS = [
    {
        "name": "张三",
        "institution": "清华大学",
        "profile_url": "https://example.com/zhangsan",
        "honors": ["IEEE Fellow", "AAAI Fellow", "ACM Distinguished Member"],
        "is_big_shot": True
    },
    {
        "name": "李四",
        "institution": "北京大学",
        "profile_url": "https://example.com/lisi",
        "honors": [],
        "is_big_shot": False
    }
]

MOCK_PAPERS = [
    {
        "title": "Deep Learning for Natural Language Processing",
        "year": 2023,
        "venue": "ACL",
        "ccf_rank": "A",
        "core_rank": "A*",
        "citation_count": 150
    }
]
```

---

## 7. 开发执行计划

### Step 1: 环境与工程初始化
1. 创建项目目录结构
2. 初始化Python虚拟环境
3. 安装后端依赖
4. 初始化Vue 3前端项目
5. 安装前端依赖和TailwindCSS

### Step 2: 数据库设计与ORM建立
1. 创建SQLAlchemy模型
2. 编写数据库初始化脚本
3. 插入10条Mock测试数据

### Step 3: 后端API接口开发
1. 创建FastAPI应用
2. 实现论文CRUD接口
3. 实现引用查询接口
4. 实现仪表盘统计接口
5. 配置CORS

### Step 4: 爬虫模块服务化
1. 创建爬虫目录结构
2. 实现GoogleScholarScraper (Mock)
3. 实现HomepageCrawler (Mock)

### Step 5: 前端UI搭建
1. 创建Vue Router路由
2. 实现Dashboard页面
3. 实现PaperList页面
4. 实现CitationDetail页面
5. 配置TailwindCSS样式

### Step 6: 最终校验
1. 前后端联调测试
2. 编写README.md
3. 创建docs文档

---

## 8. 注意事项

### 8.1 防阻塞原则
- 所有爬虫模块必须先返回Mock数据
- 外部API调用必须预留接口
- 网络请求设置合理超时

### 8.2 容错与日志
- 使用loguru进行日志记录
- 每个模块完成时记录进度
- 安装失败时尝试清华镜像源

### 8.3 代码规范
- 后端使用Python类型注解
- 前端使用Vue 3 Composition API
- 遵循PEP8和ESLint规范