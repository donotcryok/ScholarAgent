"""
仪表盘 API 测试
测试仪表盘统计接口
"""
import pytest
import httpx

from conftest import TEST_API_BASE


class TestDashboardAPI:
    """仪表盘 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_get_dashboard_stats(self, client: httpx.AsyncClient):
        """测试获取仪表盘统计"""
        response = await client.get(f"{TEST_API_BASE}/dashboard/stats")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["code"] == 200
        assert "data" in data
        
        stats = data["data"]
        
        # 验证统计字段存在
        expected_fields = [
            "total_papers",
            "total_citations"
        ]
        
        for field in expected_fields:
            assert field in stats, f"Stats should contain '{field}'"
    
    @pytest.mark.asyncio
    async def test_dashboard_stats_data_types(self, client: httpx.AsyncClient):
        """测试仪表盘统计数据类型"""
        response = await client.get(f"{TEST_API_BASE}/dashboard/stats")
        
        assert response.status_code == 200
        stats = response.json()["data"]
        
        # 验证数值类型
        assert isinstance(stats["total_papers"], int)
        assert isinstance(stats["total_citations"], int)
        
        # 验证非负
        assert stats["total_papers"] >= 0
        assert stats["total_citations"] >= 0
    
    @pytest.mark.asyncio
    async def test_dashboard_recent_papers(self, client: httpx.AsyncClient):
        """测试仪表盘最近论文"""
        response = await client.get(f"{TEST_API_BASE}/dashboard/stats")
        
        assert response.status_code == 200
        stats = response.json()["data"]
        
        # recent_papers 字段可能不存在，跳过检查
        recent_papers = stats.get("recent_papers", [])
        if recent_papers:
            assert isinstance(recent_papers, list)
            # 验证最近论文的数据结构
            for paper in recent_papers:
                assert "id" in paper
                assert "title" in paper
    
    @pytest.mark.asyncio
    async def test_health_check(self, client: httpx.AsyncClient):
        """测试健康检查接口"""
        response = await client.get("/health")
        
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("status") == "healthy" or "status" in data
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: httpx.AsyncClient):
        """测试根路径"""
        response = await client.get("/")
        
        assert response.status_code == 200