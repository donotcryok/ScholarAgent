"""
论文 API 测试
测试论文的增删改查 (CRUD) 功能
"""
import pytest
import httpx
from typing import AsyncGenerator

from conftest import TEST_API_BASE


class TestPapersAPI:
    """论文 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_get_papers_list(self, client: httpx.AsyncClient):
        """测试获取论文列表"""
        response = await client.get(f"{TEST_API_BASE}/papers")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "code" in data, "Response should contain 'code'"
        assert data["code"] == 200, f"Expected code 200, got {data['code']}"
        assert "data" in data, "Response should contain 'data'"
        
        # 验证数据结构
        papers_data = data["data"]
        assert "papers" in papers_data, "Data should contain 'papers' list"
        assert "total" in papers_data, "Data should contain 'total' count"
        assert isinstance(papers_data["papers"], list), "Papers should be a list"
    
    @pytest.mark.asyncio
    async def test_get_papers_with_pagination(self, client: httpx.AsyncClient):
        """测试分页获取论文列表"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"page": 1, "page_size": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["data"]["page"] == 1
        assert data["data"]["page_size"] == 5
    
    @pytest.mark.asyncio
    async def test_get_papers_with_search(self, client: httpx.AsyncClient):
        """测试搜索论文"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"search": "learning"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data["data"]
    
    @pytest.mark.asyncio
    async def test_create_paper(self, client: httpx.AsyncClient, sample_paper_data: dict):
        """测试创建论文"""
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json=sample_paper_data
        )
        
        assert response.status_code in [200, 201], f"Expected 200/201, got {response.status_code}"
        
        data = response.json()
        assert data["code"] in [200, 201]
        assert "data" in data
        
        # 返回创建的论文 ID 用于后续测试
        return data["data"].get("id")
    
    @pytest.mark.asyncio
    async def test_get_single_paper(self, client: httpx.AsyncClient):
        """测试获取单篇论文"""
        # 首先获取论文列表
        list_response = await client.get(f"{TEST_API_BASE}/papers")
        assert list_response.status_code == 200
        
        papers = list_response.json()["data"]["papers"]
        
        if len(papers) > 0:
            # 获取第一篇论文的详情
            paper_id = papers[0]["id"]
            response = await client.get(f"{TEST_API_BASE}/papers/{paper_id}")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "id" in data["data"]
            assert "title" in data["data"]
            assert data["data"]["id"] == paper_id
        else:
            # 如果没有论文，跳过此测试
            pytest.skip("No papers available for testing")
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_paper(self, client: httpx.AsyncClient):
        """测试获取不存在的论文"""
        response = await client.get(f"{TEST_API_BASE}/papers/99999")
        
        # 应该返回 404 或错误响应，但不应该崩溃
        assert response.status_code in [404, 400, 500]
    
    @pytest.mark.asyncio
    async def test_update_paper(self, client: httpx.AsyncClient):
        """测试更新论文"""
        # 首先获取论文列表
        list_response = await client.get(f"{TEST_API_BASE}/papers")
        papers = list_response.json()["data"]["papers"]
        
        if len(papers) > 0:
            paper_id = papers[0]["id"]
            
            # 更新论文
            update_data = {
                "title": "Updated Title for Testing",
                "citation_count": 100
            }
            
            response = await client.put(
                f"{TEST_API_BASE}/papers/{paper_id}",
                json=update_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["code"] == 200
        else:
            pytest.skip("No papers available for testing")
    
    @pytest.mark.asyncio
    async def test_delete_paper(self, client: httpx.AsyncClient, sample_paper_data: dict):
        """测试删除论文"""
        # 先创建一篇论文
        create_response = await client.post(
            f"{TEST_API_BASE}/papers",
            json=sample_paper_data
        )
        
        if create_response.status_code in [200, 201]:
            paper_id = create_response.json()["data"].get("id")
            
            if paper_id:
                # 删除论文
                delete_response = await client.delete(
                    f"{TEST_API_BASE}/papers/{paper_id}"
                )
                
                assert delete_response.status_code == 200
                assert delete_response.json()["code"] == 200
    
    @pytest.mark.asyncio
    async def test_create_paper_with_invalid_data(self, client: httpx.AsyncClient):
        """测试使用无效数据创建论文"""
        invalid_data = {
            "title": "",  # 空标题
            "year": "invalid_year",  # 无效年份
        }
        
        response = await client.post(
            f"{TEST_API_BASE}/papers",
            json=invalid_data
        )
        
        # 应该返回验证错误，但不应该崩溃
        assert response.status_code in [400, 422, 500]
    
    @pytest.mark.asyncio
    async def test_papers_filter_by_year(self, client: httpx.AsyncClient):
        """测试按年份筛选论文"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"year": 2023}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 验证返回的论文都是指定年份
        papers = data["data"]["papers"]
        for paper in papers:
            if paper.get("year"):
                assert paper["year"] == 2023
    
    @pytest.mark.asyncio
    async def test_papers_filter_by_ccf_rank(self, client: httpx.AsyncClient):
        """测试按 CCF 评级筛选论文"""
        response = await client.get(
            f"{TEST_API_BASE}/papers",
            params={"ccf_rank": "A"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        papers = data["data"]["papers"]
        for paper in papers:
            if paper.get("ccf_rank"):
                assert paper["ccf_rank"] == "A"