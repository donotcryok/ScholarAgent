# 开发日志 - 真实 API 接入

## 概述

本文档记录了将 Scholar Agent 从 Mock 数据切换到真实 API 的开发过程，包括技术选型、实现细节和遇到的问题。

---

## 一、Google Scholar API 接入

### 1.1 技术选型

| 方案 | 优点 | 缺点 | 最终选择 |
|------|------|------|----------|
| `scholarly` 库 | 免费、开源 | 反爬严重、不稳定 | ❌ |
| SerpApi | 稳定、无反爬风险 | 付费 | ✅ |
| Semantic Scholar API | 免费、学术友好 | 数据覆盖有限 | 备选 |

### 1.2 SerpApi 数据映射

**API 端点**: `https://serpapi.com/search?engine=google_scholar`

**请求参数**:
```python
params = {
    "engine": "google_scholar",
    "q": "paper title",      # 搜索关键词
    "hl": "en",              # 语言
    "num": 10,               # 结果数量
    "api_key": "xxx"         # API Key
}
```

**响应数据结构**:
```json
{
  "organic_results": [
    {
      "title": "Paper Title",
      "publication_info": {
        "summary": "Author Name, 2023, Journal Name",
        "authors": [{"name": "Author 1"}, {"name": "Author 2"}]
      },
      "year": 2023
    }
  ]
}
```

**字段映射关系**:

| SerpApi 字段 | 系统字段 | 处理逻辑 |
|--------------|----------|----------|
| `title` | `citing_paper_title` | 直接映射 |
| `publication_info.summary` | `citing_year` | 正则提取 4 位数字 |
| `publication_info.summary` | `citing_paper_venue` | 分割提取期刊名 |
| `authors` | `authors` | 转换为标准格式 |

### 1.3 关键实现

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
)
async def _call_serpapi(self, params: Dict[str, Any]) -> Dict[str, Any]:
    """带重试机制的 SerpApi 调用"""
    async with httpx.AsyncClient(timeout=timeout_config) as client:
        response = await client.get(SERPAPI_BASE_URL, params=params)
        response.raise_for_status()
        return response.json()
```

### 1.4 遇到的问题与解决

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 网络超时 | SerpApi 响应慢 | 设置 30s 读取超时 + 重试机制 |
| 年份提取失败 | summary 格式不统一 | 多正则匹配 + 容错处理 |
| 作者列表为空 | 部分结果无 authors 字段 | 从 summary 中提取兜底 |

---

## 二、GLM-5 大模型智能识别

### 2.1 技术选型

| 方案 | 优点 | 缺点 | 最终选择 |
|------|------|------|----------|
| 关键词匹配 | 简单、快速 | 准确率低、覆盖有限 | 兜底方案 |
| GLM-5 大模型 | 智能识别、覆盖广 | 有幻觉风险 | ✅ 主方案 |

### 2.2 Prompt 工程

**System Prompt 设计原则**:
1. 明确角色定位（学术荣誉识别专家）
2. 强制 JSON 输出格式
3. 详细定义识别规则
4. 设置置信度机制

**最终 Prompt**:
```
你是一位资深的学术荣誉识别专家。你的任务是从学者个人主页的文本内容中，精准提取学者的荣誉信息。

## 输出要求
你必须以严格的 JSON 格式输出，不要包含任何其他文字。JSON 结构如下：
{
    "name": "学者姓名",
    "institution": "所属机构",
    "honors": ["荣誉1", "荣誉2"],
    "is_big_shot": true或false,
    "research_interests": ["研究方向1"],
    "confidence": 0.0到1.0
}

## 识别规则
1. **荣誉识别**：识别 Fellow、Distinguished、院士等头衔
2. **大佬判定**：拥有 Fellow/Distinguished/院士 → true
3. **置信度**：信息明确 → 0.8-1.0，模糊 → 0.5-0.7，缺失 → 0.0-0.4
```

### 2.3 JSON 输出修复

大模型输出可能存在格式问题，实现了多层修复逻辑：

```python
def _parse_json_response(self, content: str) -> Dict[str, Any]:
    """解析 LLM 返回的 JSON，包含修复逻辑"""
    
    # 1. 尝试直接解析
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # 2. 提取 JSON 块 (```json ... ```)
    json_patterns = [
        r'```json\s*([\s\S]*?)\s*```',
        r'```\s*([\s\S]*?)\s*```',
        r'\{[\s\S]*\}',
    ]
    
    # 3. 修复常见错误（注释、尾随逗号）
    content = re.sub(r'//.*$', '', content, flags=re.MULTILINE)
    content = re.sub(r',\s*([}\]])', r'\1', content)
    
    return json.loads(content)
```

### 2.4 遇到的问题与解决

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| LLM 输出非标准 JSON | 模型生成不稳定 | 多层正则修复 + 重试 |
| 网页内容过长 | 超过 token 限制 | 截断至 8000 字符 |
| API 调用超时 | LLM 响应慢 | 60s 超时 + 重试 |
| 幻觉问题 | 模型编造荣誉 | 低置信度时使用关键词匹配补充 |

### 2.5 兜底方案

当 GLM-5 API 不可用时，使用关键词匹配：

```python
HONOR_KEYWORDS = [
    "IEEE Fellow", "AAAI Fellow", "ACM Fellow",
    "IAPR Fellow", "ACL Fellow", "SIAM Fellow",
    "Distinguished Member", "Distinguished Scientist",
    # ... 更多关键词
]

def keyword_matching_fallback(self, text: str) -> Dict[str, Any]:
    """关键词匹配兜底"""
    honors = []
    for keyword in HONOR_KEYWORDS:
        if keyword.lower() in text.lower():
            honors.append(keyword)
    return {"honors": honors, "is_big_shot": len(honors) > 0, ...}
```

---

## 三、安全性设计

### 3.1 API Key 管理

- ✅ 通过环境变量读取 (`os.getenv`)
- ✅ 代码中不硬编码真实密钥
- ✅ 提供 `.env.example` 模板
- ✅ `.gitignore` 忽略 `.env` 文件

### 3.2 请求安全

- ✅ 所有请求强制 Timeout
- ✅ 使用 HTTPS
- ✅ 异步请求，不阻塞主线程

### 3.3 错误处理

- ✅ 所有外部调用有 try-catch
- ✅ 详细的错误日志
- ✅ 优雅降级（返回空结果而非崩溃）

---

## 四、API 端点汇总

| 端点 | 方法 | 功能 | 状态 |
|------|------|------|------|
| `/api/sync/scholar` | POST | 获取论文引用 | ✅ |
| `/api/sync/scholar/search` | POST | 搜索论文 | ✅ |
| `/api/sync/homepage` | POST | 提取学者荣誉 | ✅ |
| `/api/sync/homepage/text` | POST | 从文本提取荣誉 | ✅ |
| `/api/sync/status` | GET | 查看 API 状态 | ✅ |

---

## 五、后续优化方向

1. **缓存机制**: 减少 API 调用次数
2. **批量处理**: 支持批量论文搜索
3. **Prompt 优化**: 提高识别准确率
4. **多模型支持**: 接入更多 LLM 选项
5. **异步任务队列**: 处理大量请求