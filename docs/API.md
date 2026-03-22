# API 接口文档

## 基础信息

- **Base URL**: `http://localhost:8000/api`
- **Content-Type**: `application/json`
- **响应格式**: JSON

## 通用响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

### 错误响应

```json
{
  "detail": "Error message"
}
```

---

## 论文接口

### 获取论文列表

**GET** `/papers`

#### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| page | int | 否 | 页码，默认1 |
| page_size | int | 否 | 每页数量，默认20，最大100 |
| search | string | 否 | 搜索关键词 |
| ccf_rank | string | 否 | CCF评级筛选: A/B/C |
| core_rank | string | 否 | CORE评级筛选: A*/A/B/C |
| year | int | 否 | 年份筛选 |

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "papers": [
      {
        "id": 1,
        "title": "Deep Learning for Natural Language Processing: A Survey",
        "year": 2023,
        "venue": "ACL",
        "ccf_rank": "A",
        "core_rank": "A*",
        "citation_count": 256,
        "abstract": "This paper provides...",
        "doi": null,
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00",
        "authors": [
          {
            "id": 1,
            "name": "张三",
            "institution": "清华大学",
            "profile_url": "https://example.com/zhangsan",
            "honors": ["IEEE Fellow", "AAAI Fellow"],
            "is_big_shot": true,
            "created_at": "2024-01-01T00:00:00"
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

---

### 获取单篇论文

**GET** `/papers/{id}`

#### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| id | int | 论文ID |

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "title": "Deep Learning for Natural Language Processing: A Survey",
    "year": 2023,
    "venue": "ACL",
    "ccf_rank": "A",
    "core_rank": "A*",
    "citation_count": 256,
    "abstract": "This paper provides...",
    "doi": null,
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00",
    "authors": [...]
  }
}
```

---

### 创建论文

**POST** `/papers`

#### 请求体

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

#### 响应示例

```json
{
  "code": 201,
  "message": "Paper created successfully",
  "data": {
    "id": 11
  }
}
```

---

### 更新论文

**PUT** `/papers/{id}`

#### 请求体

```json
{
  "title": "新标题",
  "citation_count": 300
}
```

#### 响应示例

```json
{
  "code": 200,
  "message": "Paper updated successfully",
  "data": {
    "id": 1
  }
}
```

---

### 删除论文

**DELETE** `/papers/{id}`

#### 响应示例

```json
{
  "code": 200,
  "message": "Paper deleted successfully",
  "data": null
}
```

---

## 引用接口

### 获取论文引用明细

**GET** `/citations/paper/{paper_id}`

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "paper": {
      "id": 1,
      "title": "Deep Learning for NLP",
      ...
    },
    "citations": [
      {
        "id": 1,
        "original_paper_id": 1,
        "citing_paper_title": "A Survey on NLP Techniques",
        "citing_paper_venue": "EMNLP",
        "citing_year": 2024,
        "citing_doi": null,
        "authors": [
          {
            "id": 2,
            "name": "李四",
            "institution": "北京大学",
            "is_big_shot": false,
            "honors": [],
            "author_order": 1
          }
        ],
        "created_at": "2024-01-01T00:00:00"
      }
    ],
    "total_citations": 10,
    "big_shot_citations": 3
  }
}
```

---

### 获取引用统计

**GET** `/citations/stats`

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "total_citations": 1500,
    "big_shot_citations": 150
  }
}
```

---

## 仪表盘接口

### 获取统计数据

**GET** `/dashboard/stats`

#### 响应示例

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
    "core_b_papers": 2,
    "core_c_papers": 1,
    "recent_citations": [
      {"date": "2024-01", "count": 50},
      {"date": "2024-02", "count": 75}
    ]
  }
}
```

---

### 获取最近引用

**GET** `/dashboard/recent-citations`

#### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| limit | int | 否 | 数量限制，默认10 |

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "original_paper_title": "Deep Learning for NLP",
      "citing_paper_title": "A Survey on NLP",
      "citing_paper_venue": "EMNLP",
      "citing_year": 2024,
      "authors": [...],
      "created_at": "2024-01-01T00:00:00"
    }
  ]
}
```

---

### 获取大佬作者列表

**GET** `/dashboard/big-shot-authors`

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "name": "张三",
      "institution": "清华大学",
      "honors": ["IEEE Fellow", "AAAI Fellow"],
      "citation_count": 5
    }
  ]
}
```

---

## 同步接口

### 触发Google Scholar同步

**POST** `/sync/scholar`

> ⚠️ 当前为Mock实现，仅返回成功消息

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "success": true,
    "message": "Mock sync completed successfully.",
    "papers_synced": 0,
    "citations_synced": 0
  }
}
```

---

### 从个人主页同步

**POST** `/sync/homepage`

#### 请求参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| url | string | 是 | 个人主页URL |

#### 响应示例

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "success": true,
    "message": "Mock homepage sync completed",
    "url": "https://example.com/profile",
    "honors_found": []
  }
}
```

---

## AI Agent API

### AI 智能总结论文

```
POST /api/ai/summarize-paper/{paper_id}
```

使用 GLM-5 大模型智能分析论文，生成关键词、一句话总结和学术价值分析。

#### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| paper_id | integer | 论文 ID |

#### 响应示例

```json
{
  "code": 200,
  "message": "AI 分析完成",
  "data": {
    "paper_id": 1,
    "paper_title": "Attention Is All You Need",
    "keywords": ["Transformer", "自注意力机制", "神经网络", "自然语言处理"],
    "one_line_summary": "提出了Transformer架构，完全基于注意力机制，无需循环神经网络。",
    "detailed_analysis": "创新点在于自注意力机制，适用于大规模并行计算，在NLP任务中表现优异。"
  }
}
```

#### 错误响应

| 状态码 | 说明 |
|--------|------|
| 404 | 论文不存在 |
| 500 | AI 服务错误（如 API Key 未配置、额度不足等） |

### 获取 AI 服务状态

```
GET /api/ai/status
```

#### 响应示例

```json
{
  "code": 200,
  "message": "AI 服务状态",
  "data": {
    "configured": true,
    "model": "glm-5",
    "message": "AI 服务已就绪"
  }
}
```

---

## HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

---

## CORS 配置

后端已配置以下CORS源：

- `http://localhost:5173`
- `http://127.0.0.1:5173`
- `http://localhost:3000`

如需添加其他源，请修改 `backend/app/config.py` 中的 `CORS_ORIGINS` 配置。