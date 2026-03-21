# 爬虫模块接入指南

本文档详细说明如何将爬虫模块从 Mock 实现切换到真实 API 调用。

## 目录

1. [概述](#概述)
2. [Google Scholar 爬虫](#google-scholar-爬虫)
3. [个人主页爬虫](#个人主页爬虫)
4. [注意事项](#注意事项)

---

## 概述

当前爬虫模块采用 Mock 实现，返回预设的测试数据。这种设计有以下优势：

- ✅ 防止开发期间因 IP 被封禁而中断
- ✅ 避免 Captcha 拦截
- ✅ 无需外部依赖即可运行
- ✅ 便于单元测试

### 文件位置

```
backend/app/scraper/
├── __init__.py
├── base.py              # 爬虫基类
├── google_scholar.py    # Google Scholar 爬虫
└── homepage.py          # 个人主页爬虫
```

---

## Google Scholar 爬虫

### 当前 Mock 实现

文件: `backend/app/scraper/google_scholar.py`

```python
def get_citations_by_paper_title(self, title: str) -> List[Dict[str, Any]]:
    """当前返回 Mock 数据"""
    logger.warning("Mock mode: returning preset citation data")
    return self._get_mock_citations(title)
```

### 接入真实 API

#### 方案一: 使用 scholarly 库

```python
from scholarly import scholarly

def get_citations_by_paper_title(self, title: str) -> List[Dict[str, Any]]:
    """使用 scholarly 库获取真实引用数据"""
    try:
        # 搜索论文
        search_query = scholarly.search_pubs(title)
        paper = next(search_query, None)
        
        if not paper:
            logger.warning(f"Paper not found: {title}")
            return []
        
        # 获取引用
        citations = []
        for citation in scholarly.citedby(paper):
            citation_data = {
                "citing_paper_title": citation.get('bib', {}).get('title', 'Unknown'),
                "citing_paper_venue": citation.get('bib', {}).get('venue', ''),
                "citing_year": citation.get('bib', {}).get('year'),
                "authors": []
            }
            
            # 解析作者
            authors = citation.get('bib', {}).get('author', [])
            for idx, author_name in enumerate(authors):
                citation_data["authors"].append({
                    "name": author_name,
                    "institution": "",
                    "is_big_shot": False,
                    "honors": []
                })
            
            citations.append(citation_data)
        
        return citations
        
    except Exception as e:
        logger.error(f"Error fetching citations: {e}")
        return []
```

#### 方案二: 使用 SerpAPI (推荐)

SerpAPI 提供稳定的 Google Scholar API 服务，需要付费订阅。

```python
import httpx

SERPAPI_KEY = "your-api-key"

async def get_citations_by_paper_title(self, title: str) -> List[Dict[str, Any]]:
    """使用 SerpAPI 获取引用数据"""
    params = {
        "engine": "google_scholar",
        "q": title,
        "api_key": SERPAPI_KEY
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get("https://serpapi.com/search", params=params)
        data = response.json()
    
    citations = []
    for result in data.get("organic_results", []):
        # 解析结果...
        pass
    
    return citations
```

### 启用真实 API

1. 打开 `backend/app/scraper/google_scholar.py`
2. 取消注释真实 API 代码
3. 注释掉 Mock 返回语句
4. 安装必要依赖: `pip install scholarly`

---

## 个人主页爬虫

### 当前 Mock 实现

文件: `backend/app/scraper/homepage.py`

```python
def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
    """当前返回 Mock 数据"""
    logger.warning("Mock mode: returning preset honor data")
    return self._get_mock_honors(url)
```

### 接入真实爬虫

```python
import httpx
from bs4 import BeautifulSoup

# 荣誉关键词列表
HONOR_KEYWORDS = [
    "IEEE Fellow",
    "AAAI Fellow",
    "ACM Fellow",
    "IAPR Fellow",
    "ACL Fellow",
    "SIAM Fellow",
    "Distinguished Member",
    "Distinguished Scientist",
]

async def extract_honors_from_html(self, url: str) -> Dict[str, Any]:
    """从个人主页提取荣誉信息"""
    try:
        # 获取 HTML
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            html = response.text
        
        # 解析 HTML
        soup = BeautifulSoup(html, 'lxml')
        text = soup.get_text()
        
        # 提取荣誉
        honors = []
        for keyword in HONOR_KEYWORDS:
            if keyword.lower() in text.lower():
                honors.append(keyword)
        
        # 提取姓名（常见模式）
        name = ""
        h1 = soup.find('h1')
        if h1:
            name = h1.get_text(strip=True)
        
        # 提取机构（常见模式）
        institution = ""
        for selector in ['.affiliation', '.institution', '.organization']:
            elem = soup.select_one(selector)
            if elem:
                institution = elem.get_text(strip=True)
                break
        
        return {
            "name": name,
            "institution": institution,
            "honors": honors,
            "is_big_shot": len(honors) > 0,
            "url": url
        }
        
    except Exception as e:
        logger.error(f"Error extracting honors from {url}: {e}")
        return {
            "name": "Unknown",
            "institution": "Unknown",
            "honors": [],
            "is_big_shot": False,
            "url": url
        }
```

### 启用真实爬虫

1. 打开 `backend/app/scraper/homepage.py`
2. 取消注释真实爬虫代码
3. 注释掉 Mock 返回语句
4. 确保已安装: `pip install beautifulsoup4 lxml httpx`

---

## 注意事项

### 1. 反爬机制

Google Scholar 有严格的反爬机制：

- ⚠️ 频繁请求会被封 IP
- ⚠️ 可能触发 Captcha 验证
- ⚠️ 建议使用代理池

### 2. 请求频率

建议添加请求间隔：

```python
import time
import random

def fetch_with_delay(func):
    """装饰器：添加随机延迟"""
    def wrapper(*args, **kwargs):
        time.sleep(random.uniform(2, 5))  # 2-5秒随机延迟
        return func(*args, **kwargs)
    return wrapper
```

### 3. 代理配置

```python
# 使用代理
PROXIES = {
    "http://": "http://proxy:port",
    "https://": "http://proxy:port"
}

async with httpx.AsyncClient(proxies=PROXIES) as client:
    response = await client.get(url)
```

### 4. 错误处理

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def fetch_with_retry(url: str):
    """带重试的请求"""
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.text
```

### 5. 数据缓存

建议实现缓存机制，避免重复请求：

```python
from functools import lru_cache
import hashlib

@lru_cache(maxsize=1000)
def get_cached_result(key: str):
    """LRU 缓存"""
    pass

def make_cache_key(url: str) -> str:
    """生成缓存键"""
    return hashlib.md5(url.encode()).hexdigest()
```

---

## 测试

### 单元测试

```python
import pytest
from app.scraper.google_scholar import GoogleScholarScraper

def test_get_citations_mock():
    """测试 Mock 模式"""
    scraper = GoogleScholarScraper()
    citations = scraper.get_citations_by_paper_title("test paper")
    assert isinstance(citations, list)
    assert len(citations) > 0
```

### 集成测试

```python
@pytest.mark.integration
async def test_get_citations_real():
    """测试真实 API（需要网络）"""
    scraper = GoogleScholarScraper()
    citations = await scraper.get_citations_by_paper_title(
        "Attention Is All You Need"
    )
    assert len(citations) > 0
```

---

## 推荐方案

| 场景 | 推荐方案 |
|------|----------|
| 开发/测试 | Mock 模式 |
| 小规模使用 | scholarly 库 + 代理 |
| 生产环境 | SerpAPI 付费服务 |

---

## 相关资源

- [scholarly 文档](https://github.com/scholarly-python-package/scholarly)
- [SerpAPI](https://serpapi.com/google-scholar-api)
- [BeautifulSoup 文档](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [httpx 文档](https://www.python-httpx.org/)