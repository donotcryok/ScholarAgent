"""
引用 API 测试
测试引用相关接口
"""
import pytest
import httpx

from conftest import TEST_API_BASE


class TestCitationsAPI:
    """引用 API 测试类"""
    
    @pytest.mark.asyncio
    async def test_get_citations_for_paper(self, client: httpx.AsyncClient):
        """测试获取论文引用"""
        # 首先获取论文列表
        list_response = await client.get(f"{TEST_API_BASE}/papers")
        papers = list_response.json()["data"]["papers"]
        
        if len(papers) > 0:
            paper_id = papers[0]["id"]
            
            response = await client.get(
                f"{TEST_API_BASE}/citations/paper/{paper_id}"
            )
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["code"] == 200
            assert "data" in data
            
            # 验证数据结构
            citations_data = data["data"]
            assert "citations" in citations_data
            # API 返回 total_citations 而不是 total
            assert "total_citations" in citations_data or "total" in citations_data
            assert isinstance(citations_data["citations"], list)
        else:
            pytest.skip("No papers available for testing")
    
    @pytest.mark.asyncio
    async def test_get_citations_for_nonexistent_paper(self, client: httpx.AsyncClient):
        """测试获取不存在论文的引用"""
        response = await client.get(f"{TEST_API_BASE}/citations/paper/99999")
        
        # 应该返回错误，但不应该崩溃
        assert response.status_code in [200, 404, 400]
        
        if response.status_code == 200:
            data = response.json()
            # 如果返回 200，应该是空列表
            assert data["data"]["citations"] == []
    
    @pytest.mark.asyncio
    async def test_citation_data_structure(self, client: httpx.AsyncClient):
        """测试引用数据结构"""
        list_response = await client.get(f"{TEST_API_BASE}/papers")
        papers = list_response.json()["data"]["papers"]
        
        if len(papers) > 0:
            paper_id = papers[0]["id"]
            
            response = await client.get(
                f"{TEST_API_BASE}/citations/paper/{paper_id}"
            )
            
            if response.status_code == 200:
                citations = response.json()["data"]["citations"]
                
                for citation in citations:
                    # 验证引用数据结构
                    assert "citing_paper_title" in citation
                    assert "authors" in citation
                    assert isinstance(citation["authors"], list)
                    
                    # 验证作者数据结构
                    for author in citation.get("authors", []):
                        assert "name" in author
        else:
            pytest.skip("No papers available for testing")
    
    @pytest.mark.asyncio
    async def test_get_citation_stats(self, client: httpx.AsyncClient):
        """测试获取引用统计"""
        response = await client.get(f"{TEST_API_BASE}/citations/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["code"] == 200
        assert "data" in data
        
        stats = data["data"]
        # 验证统计字段
        assert "total_citations" in stats or "total" in stats