"""
工具函数单元测试
测试 db_helpers, cache, error_handler 等工具模块
"""
import pytest
import time
from unittest.mock import Mock, patch, MagicMock


# ========== db_helpers 测试 ==========

class TestDBQueryHelper:
    """数据库查询辅助工具测试"""
    
    def test_get_by_id_returns_none_for_nonexistent(self):
        """测试 ID 查询返回 None 当对象不存在"""
        from app.utils.db_helpers import DBQueryHelper
        
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = DBQueryHelper.get_by_id(mock_db, Mock(), 999)
        assert result is None
    
    def test_get_by_id_returns_object(self):
        """测试 ID 查询返回对象"""
        from app.utils.db_helpers import DBQueryHelper
        
        mock_db = Mock()
        mock_obj = Mock(id=1)
        mock_db.query.return_value.filter.return_value.first.return_value = mock_obj
        
        result = DBQueryHelper.get_by_id(mock_db, Mock(), 1)
        assert result == mock_obj
    
    def test_exists_returns_true(self):
        """测试存在性检查返回 True"""
        from app.utils.db_helpers import DBQueryHelper
        
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = Mock()
        
        result = DBQueryHelper.exists(mock_db, Mock(), 1)
        assert result is True
    
    def test_exists_returns_false(self):
        """测试存在性检查返回 False"""
        from app.utils.db_helpers import DBQueryHelper
        
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.first.return_value = None
        
        result = DBQueryHelper.exists(mock_db, Mock(), 999)
        assert result is False


# ========== cache 测试 ==========

class TestSimpleCache:
    """缓存工具测试"""
    
    def test_set_and_get(self):
        """测试设置和获取缓存"""
        from app.utils.cache import SimpleCache
        
        cache = SimpleCache(default_ttl=60)
        cache.set("test_key", "test_value")
        
        result = cache.get("test_key")
        assert result == "test_value"
    
    def test_get_returns_none_for_missing_key(self):
        """测试获取不存在的键返回 None"""
        from app.utils.cache import SimpleCache
        
        cache = SimpleCache()
        result = cache.get("nonexistent")
        assert result is None
    
    def test_delete_removes_key(self):
        """测试删除缓存键"""
        from app.utils.cache import SimpleCache
        
        cache = SimpleCache()
        cache.set("test_key", "test_value")
        
        deleted = cache.delete("test_key")
        assert deleted is True
        
        result = cache.get("test_key")
        assert result is None
    
    def test_expiry(self):
        """测试缓存过期"""
        from app.utils.cache import SimpleCache
        
        cache = SimpleCache(default_ttl=0.1)  # 0.1 秒过期
        cache.set("test_key", "test_value")
        
        # 立即获取应该有值
        result = cache.get("test_key")
        assert result == "test_value"
        
        # 等待过期
        time.sleep(0.2)
        result = cache.get("test_key")
        assert result is None
    
    def test_get_stats(self):
        """测试获取统计信息"""
        from app.utils.cache import SimpleCache
        
        cache = SimpleCache()
        cache.set("key1", "value1")
        cache.get("key1")  # hit
        cache.get("nonexistent")  # miss
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["sets"] == 1


class TestCachedDecorator:
    """缓存装饰器测试"""
    
    def test_cached_decorator(self):
        """测试缓存装饰器"""
        from app.utils.cache import cached, clear_cache
        
        clear_cache()
        
        call_count = 0
        
        @cached(ttl=60, key_prefix="test")
        def expensive_function(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        # 第一次调用
        result1 = expensive_function(5)
        assert result1 == 10
        assert call_count == 1
        
        # 第二次调用（应该从缓存获取）
        result2 = expensive_function(5)
        assert result2 == 10
        assert call_count == 1  # 没有增加


# ========== error_handler 测试 ==========

class TestAPIError:
    """API 错误类测试"""
    
    def test_api_error_creation(self):
        """测试 API 错误创建"""
        from app.utils.error_handler import APIError
        
        error = APIError(
            message="测试错误",
            status_code=404,
            error_code="NOT_FOUND",
            details={"resource": "paper"}
        )
        
        assert error.message == "测试错误"
        assert error.status_code == 404
        assert error.error_code == "NOT_FOUND"
        assert error.details["resource"] == "paper"
    
    def test_not_found_error(self):
        """测试资源不存在错误"""
        from app.utils.error_handler import NotFoundError
        
        error = NotFoundError("论文", "123")
        
        assert error.status_code == 404
        assert "论文" in error.message
        assert "123" in error.message
    
    def test_validation_error(self):
        """测试验证错误"""
        from app.utils.error_handler import ValidationError
        
        error = ValidationError("标题不能为空", "title")
        
        assert error.status_code == 422
        assert error.details["field"] == "title"
    
    def test_rate_limit_error(self):
        """测试速率限制错误"""
        from app.utils.error_handler import RateLimitError
        
        error = RateLimitError(retry_after=30)
        
        assert error.status_code == 429
        assert error.details["retry_after"] == 30


# ========== performance 测试 ==========

class TestPerformanceMonitor:
    """性能监控器测试"""
    
    def test_start_stop_timer(self):
        """测试开始和停止计时"""
        from app.utils.performance import PerformanceMonitor
        
        monitor = PerformanceMonitor()
        monitor.start_timer("test")
        time.sleep(0.01)  # 10ms
        duration = monitor.stop_timer("test")
        
        assert duration is not None
        assert duration >= 10  # 至少 10ms
    
    def test_slow_operation_warning(self):
        """测试慢操作警告"""
        from app.utils.performance import PerformanceMonitor
        
        monitor = PerformanceMonitor(slow_threshold_ms=10)
        monitor.start_timer("slow_op")
        time.sleep(0.02)  # 20ms
        duration = monitor.stop_timer("slow_op")
        
        assert duration > monitor.slow_threshold_ms
    
    def test_get_stats(self):
        """测试获取统计信息"""
        from app.utils.performance import PerformanceMonitor
        
        monitor = PerformanceMonitor()
        monitor.record("op1", 100)
        monitor.record("op2", 200)
        monitor.record("op3", 300)
        
        stats = monitor.get_stats()
        
        assert stats["total_requests"] == 3
        assert stats["avg_duration_ms"] == 200
        assert stats["max_duration_ms"] == 300
        assert stats["min_duration_ms"] == 100
    
    def test_get_slow_requests(self):
        """测试获取慢请求列表"""
        from app.utils.performance import PerformanceMonitor
        
        monitor = PerformanceMonitor(slow_threshold_ms=150)
        monitor.record("fast_op", 100)
        monitor.record("slow_op1", 200)
        monitor.record("slow_op2", 300)
        
        slow_requests = monitor.get_slow_requests()
        
        assert len(slow_requests) == 2
        assert slow_requests[0]["duration_ms"] == 300  # 最慢的在前面


class TestTimedDecorator:
    """计时装饰器测试"""
    
    def test_timed_decorator_sync(self):
        """测试同步函数计时装饰器"""
        from app.utils.performance import timed, performance_monitor
        
        performance_monitor.clear()
        
        @timed("test_sync")
        def sync_function():
            time.sleep(0.01)
            return "done"
        
        result = sync_function()
        
        assert result == "done"
        stats = performance_monitor.get_stats()
        assert stats["total_requests"] >= 1


# ========== rate_limit 测试 ==========

class TestInMemoryRateLimiter:
    """内存速率限制器测试"""
    
    def test_allows_requests_within_limit(self):
        """测试在限制内的请求被允许"""
        from app.middleware.rate_limit import InMemoryRateLimiter
        
        limiter = InMemoryRateLimiter()
        
        for i in range(5):
            allowed, remaining, _ = limiter.is_allowed(
                client_id="user1",
                endpoint="/api/test",
                max_requests=10,
                window_seconds=60
            )
            assert allowed is True
        
        # 检查剩余配额
        allowed, remaining, _ = limiter.is_allowed(
            client_id="user1",
            endpoint="/api/test",
            max_requests=10,
            window_seconds=60
        )
        assert remaining == 4  # 10 - 6 = 4
    
    def test_blocks_requests_over_limit(self):
        """测试超过限制的请求被阻止"""
        from app.middleware.rate_limit import InMemoryRateLimiter
        
        limiter = InMemoryRateLimiter()
        
        # 发送 5 次请求
        for i in range(5):
            limiter.is_allowed(
                client_id="user1",
                endpoint="/api/test",
                max_requests=5,
                window_seconds=60
            )
        
        # 第 6 次应该被阻止
        allowed, remaining, _ = limiter.is_allowed(
            client_id="user1",
            endpoint="/api/test",
            max_requests=5,
            window_seconds=60
        )
        
        assert allowed is False
        assert remaining == 0
    
    def test_different_clients_have_separate_limits(self):
        """测试不同客户端有独立的限制"""
        from app.middleware.rate_limit import InMemoryRateLimiter
        
        limiter = InMemoryRateLimiter()
        
        # user1 发送 5 次请求
        for i in range(5):
            limiter.is_allowed("user1", "/api/test", 5, 60)
        
        # user1 应该被阻止
        allowed1, _, _ = limiter.is_allowed("user1", "/api/test", 5, 60)
        assert allowed1 is False
        
        # user2 应该被允许
        allowed2, _, _ = limiter.is_allowed("user2", "/api/test", 5, 60)
        assert allowed2 is True


# ========== prompt_templates 测试 ==========

class TestPromptTemplates:
    """Prompt 模板测试"""
    
    def test_paper_summary_prompt(self):
        """测试论文总结 Prompt 构建"""
        from app.utils.prompt_templates import PaperSummaryPrompt
        
        prompt = PaperSummaryPrompt.build(
            title="Test Paper",
            venue="ICML",
            year=2024,
            abstract="This is a test abstract."
        )
        
        assert "Test Paper" in prompt
        assert "ICML" in prompt
        assert "2024" in prompt
        assert "JSON" in prompt
    
    def test_paper_chat_prompt(self):
        """测试论文对话 Prompt 构建"""
        from app.utils.prompt_templates import PaperChatPrompt
        
        prompt = PaperChatPrompt.build(
            title="Test Paper",
            user_message="What is the main contribution?",
            venue="NeurIPS",
            year=2024
        )
        
        assert "Test Paper" in prompt
        assert "What is the main contribution?" in prompt
        assert "NeurIPS" in prompt
    
    def test_paper_chat_prompt_with_history(self):
        """测试带历史对话的 Prompt 构建"""
        from app.utils.prompt_templates import PaperChatPrompt
        
        history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]
        
        prompt = PaperChatPrompt.build(
            title="Test Paper",
            user_message="Next question",
            chat_history=history
        )
        
        assert "Hello" in prompt
        assert "Hi there!" in prompt
        assert "Next question" in prompt
    
    def test_get_prompt_template(self):
        """测试获取 Prompt 模板"""
        from app.utils.prompt_templates import get_prompt_template, list_prompt_templates
        
        template = get_prompt_template("paper_summary")
        assert template is not None
        
        templates = list_prompt_templates()
        assert "paper_summary" in templates
        assert "paper_chat" in templates