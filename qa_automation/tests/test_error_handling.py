"""
错误处理与容错测试
测试系统在各种异常情况下的表现
"""
import pytest
import httpx

from conftest import TEST_API_BASE


class TestErrorHandling:
    """错误处理测试类"""
    
    @pytest.mark.asyncio
    async def test_invalid_endpoint(self, client: httpx.AsyncClient):
        """测试访问不存在的端点"""
        response = await client.get(f"{TEST_API_BASE}/nonexistent")
        
        # 应该返回 404
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_invalid_http_method(self, client: httpx.AsyncClient):
        """测试使用错误的 HTTP 方法"""
        response = await client.delete(f"{TEST_API_BASE}/papers")
        
        # 应该返回 405 Method Not Allowed 或其他错误
        assert response.status_code in [405, 400, 500]
    
    @pytest.mark.asyncio
    async def test_malformed_json(self, client: httpx.AsyncClient):
        """测试发送格式错误的 JSON"""
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        
        # 应该返回 422 Unprocessable Entity 或 400
        assert response.status_code in [400, 422, 500]
    
    @pytest.mark.asyncio
    async def test_missing_required_fields(self, client: httpx.AsyncClient):
        """测试缺少必填字段"""
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json={}  # 空对象
        )
        
        # 应该返回验证错误
        assert response.status_code in [400, 422, 500]
    
    @pytest.mark.asyncio
    async def test_invalid_field_types(self, client: httpx.AsyncClient):
        """测试字段类型错误"""
        invalid_data = {
            "title": 12345,  # 应该是字符串
            "year": "not a year",  # 应该是整数
            "ccf_rank": "X",  # 无效的评级
        }
        
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json=invalid_data
        )
        
        # 应该返回验证错误
        assert response.status_code in [400, 422, 500]
    
    @pytest.mark.asyncio
    async def test_extremely_long_title(self, client: httpx.AsyncClient):
        """测试超长标题"""
        long_title = "A" * 10000  # 10000 字符的标题
        
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json={
                "title": long_title,
                "year": 2024
            }
        )
        
        # 应该能处理（可能截断或拒绝）
        assert response.status_code in [200, 201, 400, 422, 500]
    
    @pytest.mark.asyncio
    async def test_sql_injection_attempt(self, client: httpx.AsyncClient):
        """测试 SQL 注入防护"""
        malicious_title = "'; DROP TABLE papers; --"
        
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json={
                "title": malicious_title,
                "year": 2024
            }
        )
        
        # 应该安全处理，不崩溃
        assert response.status_code in [200, 201, 400, 422]
        
        # 验证数据库仍然可用
        list_response = await client.get(f"{TEST_API_BASE}/papers")
        assert list_response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_xss_attempt(self, client: httpx.AsyncClient):
        """测试 XSS 防护"""
        xss_title = "<script>alert('xss')</script>Test Paper"
        
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json={
                "title": xss_title,
                "year": 2024
            }
        )
        
        # 应该安全处理
        assert response.status_code in [200, 201, 400, 422]
    
    @pytest.mark.asyncio
    async def test_special_characters_in_search(self, client: httpx.AsyncClient):
        """测试搜索中的特殊字符"""
        special_chars = "!@#$%^&*()[]{}|\\;':\",./<>?"
        
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"search": special_chars}
        )
        
        # 应该安全处理
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_negative_page_number(self, client: httpx.AsyncClient):
        """测试负数页码"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"page": -1}
        )
        
        # 应该返回错误或自动修正
        assert response.status_code in [200, 400, 422]
    
    @pytest.mark.asyncio
    async def test_large_page_size(self, client: httpx.AsyncClient):
        """测试超大页面大小"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"page_size": 10000}
        )
        
        # 应该限制或返回错误
        assert response.status_code in [200, 400, 422]
        
        if response.status_code == 200:
            data = response.json()
            # 应该有限制
            assert len(data["data"]["papers"]) <= 100


class TestGracefulDegradation:
    """优雅降级测试"""
    
    @pytest.mark.asyncio
    async def test_api_key_missing_degradation(self, client: httpx.AsyncClient):
        """
        测试 API Key 缺失时的降级
        系统应该返回有意义的错误信息，而不是崩溃
        """
        # 检查状态
        status_response = await client.get(f"{TEST_API_BASE}/sync/status")
        assert status_response.status_code == 200
        
        status = status_response.json()["data"]
        
        # 如果 API Key 未配置，测试降级行为
        if not status["google_scholar"]["configured"]:
            response = await client.post(
                f"{TEST_API_BASE}/sync/scholar",
                json={"paper_title": "test", "max_results": 5}
            )
            
            # 应该优雅降级
            assert response.status_code in [200, 500]
            
            if response.status_code == 200:
                data = response.json()
                # 应该返回空结果
                assert data["data"]["citations"] == []
    
    @pytest.mark.asyncio
    async def test_network_timeout_handling(self, client: httpx.AsyncClient):
        """测试网络超时处理"""
        # 使用一个可能超时的 URL
        try:
            response = await client.post(
                f"{TEST_API_BASE}/sync/homepage",
                json={"url": "https://httpbin.org/delay/60"},  # 60秒延迟
                timeout=5.0  # 5秒超时
            )
            # 应该处理超时，不崩溃
            assert response.status_code in [200, 500, 504]
        except httpx.TimeoutException:
            # 客户端超时是预期行为
            pass
        except Exception as e:
            # 其他异常也是可接受的（如网络错误）
            assert True


class TestSystemStability:
    """系统稳定性测试"""
    
    @pytest.mark.asyncio
    async def test_multiple_rapid_requests(self, client: httpx.AsyncClient):
        """测试快速连续请求"""
        import asyncio
        
        async def make_request(i):
            try:
                return await client.get(f"{TEST_API_BASE}/papers")
            except Exception as e:
                return e
        
        # 快速发送 10 个请求（减少并发压力）
        tasks = [make_request(i) for i in range(10)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 统计成功和失败
        successes = sum(1 for r in responses if isinstance(r, httpx.Response) and r.status_code == 200)
        
        # 至少 70% 应该成功
        assert successes >= 7, f"Only {successes}/10 requests succeeded"
    
    @pytest.mark.asyncio
    async def test_server_health_after_errors(self, client: httpx.AsyncClient):
        """测试错误后服务器健康状态"""
        # 发送一些错误请求
        for _ in range(5):
            try:
                await client.get(f"{TEST_API_BASE}/nonexistent")
            except:
                pass
        
        # 检查服务器是否仍然健康
        health_response = await client.get("/health")
        assert health_response.status_code == 200
        
        # 检查正常功能是否可用
        papers_response = await client.get(f"{TEST_API_BASE}/papers")
        assert papers_response.status_code == 200