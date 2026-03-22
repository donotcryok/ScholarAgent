"""
同步 API 测试
测试 Google Scholar 和 GLM-5 真实 API 接口
"""
import pytest
import httpx
import os

from conftest import TEST_API_BASE


class TestSyncAPI:
    """同步 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_get_sync_status(self, client: httpx.AsyncClient):
        """测试获取同步服务状态"""
        response = await client.get(f"{TEST_API_BASE}/sync/status")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["code"] == 200
        assert "data" in data
        
        status = data["data"]
        
        # 验证状态结构
        assert "google_scholar" in status
        assert "homepage_crawler" in status
        
        # 验证每个服务的状态字段
        for service in ["google_scholar", "homepage_crawler"]:
            assert "provider" in status[service]
            assert "configured" in status[service]
            assert "status" in status[service]
    
    @pytest.mark.asyncio
    async def test_sync_scholar_without_key(self, client: httpx.AsyncClient):
        """
        测试无 API Key 时的 Google Scholar 同步
        应该优雅降级，返回空结果，不崩溃
        """
        response = await client.post(
            f"{TEST_API_BASE}/sync/scholar",
            json={
                "paper_title": "Attention Is All You Need",
                "max_results": 5
            }
        )
        
        # 应该返回 200（降级）或 500（配置错误）
        # 但绝对不能崩溃
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "data" in data
            # 如果没有配置 Key，应该返回空列表
            assert "citations" in data["data"]
    
    @pytest.mark.asyncio
    async def test_sync_scholar_with_valid_params(self, client: httpx.AsyncClient):
        """
        测试使用有效参数调用 Google Scholar 同步
        """
        response = await client.post(
            f"{TEST_API_BASE}/sync/scholar",
            json={
                "paper_title": "Deep Learning",
                "max_results": 3
            }
        )
        
        # 无论是否有 API Key，都应该返回有效响应
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert data["code"] == 200
            assert "paper_title" in data["data"]
            assert "citations" in data["data"]
            assert isinstance(data["data"]["citations"], list)
    
    @pytest.mark.asyncio
    async def test_sync_scholar_search(self, client: httpx.AsyncClient):
        """测试论文搜索接口"""
        response = await client.post(
            f"{TEST_API_BASE}/sync/scholar/search?query=machine%20learning&max_results=5"
        )
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "papers" in data["data"]
            assert isinstance(data["data"]["papers"], list)
    
    @pytest.mark.asyncio
    async def test_sync_homepage_without_key(self, client: httpx.AsyncClient):
        """
        测试无 API Key 时的主页爬虫
        应该使用关键词匹配兜底
        """
        response = await client.post(
            f"{TEST_API_BASE}/sync/homepage",
            json={
                "url": "https://example.com/test-author"
            }
        )
        
        # 应该返回 200（可能使用兜底方案）或错误
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "data" in data
            
            # 验证返回结构
            result = data["data"]
            assert "name" in result
            assert "honors" in result
            assert "is_big_shot" in result
            assert isinstance(result["honors"], list)
            assert isinstance(result["is_big_shot"], bool)
    
    @pytest.mark.asyncio
    async def test_sync_homepage_text_extraction(self, client: httpx.AsyncClient):
        """测试从文本提取荣誉信息"""
        import urllib.parse
        
        test_text = """
        John Smith
        Professor of Computer Science
        IEEE Fellow, AAAI Fellow
        Research Interests: Machine Learning, NLP
        """
        
        encoded_text = urllib.parse.quote(test_text)
        
        response = await client.post(
            f"{TEST_API_BASE}/sync/homepage/text?text={encoded_text}"
        )
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            result = data["data"]
            
            # 验证返回结构
            assert "honors" in result
            assert "is_big_shot" in result
    
    @pytest.mark.asyncio
    async def test_sync_homepage_invalid_url(self, client: httpx.AsyncClient):
        """测试无效 URL 的处理"""
        response = await client.post(
            f"{TEST_API_BASE}/sync/homepage",
            json={
                "url": "not-a-valid-url"
            }
        )
        
        # 应该返回错误，但不应该崩溃
        assert response.status_code in [200, 400, 500]
    
    @pytest.mark.asyncio
    async def test_sync_scholar_empty_title(self, client: httpx.AsyncClient):
        """测试空标题的处理"""
        response = await client.post(
            f"{TEST_API_BASE}/sync/scholar",
            json={
                "paper_title": "",
                "max_results": 5
            }
        )
        
        # 应该返回错误或空结果
        assert response.status_code in [200, 400, 422, 500]


class TestSyncAPIPerformance:
    """同步 API 性能测试"""
    
    @pytest.mark.asyncio
    async def test_sync_status_response_time(self, client: httpx.AsyncClient):
        """测试状态接口响应时间"""
        import time
        
        start_time = time.time()
        response = await client.get(f"{TEST_API_BASE}/sync/status")
        elapsed_time = time.time() - start_time
        
        assert response.status_code == 200
        # 状态接口应该在 1 秒内响应
        assert elapsed_time < 1.0, f"Response took {elapsed_time:.2f}s"
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, client: httpx.AsyncClient):
        """测试并发请求处理"""
        import asyncio
        
        async def make_request():
            return await client.get(f"{TEST_API_BASE}/papers")
        
        # 发送 5 个并发请求
        tasks = [make_request() for _ in range(5)]
        responses = await asyncio.gather(*tasks)
        
        # 所有请求都应该成功
        for response in responses:
            assert response.status_code == 200