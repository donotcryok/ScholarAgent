"""
pytest 配置文件
提供测试 fixtures：测试客户端、测试数据库等
"""
import os
import sys
import asyncio
import subprocess
import time
import signal
from pathlib import Path
from typing import Generator, AsyncGenerator

import pytest
import httpx

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

# 测试服务器配置
TEST_SERVER_HOST = "127.0.0.1"
TEST_SERVER_PORT = 8765  # 使用非标准端口避免冲突
TEST_SERVER_URL = f"http://{TEST_SERVER_HOST}:{TEST_SERVER_PORT}"
TEST_API_BASE = f"{TEST_SERVER_URL}/api"

# 全局变量存储服务器进程
_server_process = None


def wait_for_server(url: str, timeout: float = 30.0) -> bool:
    """
    等待服务器启动
    
    Args:
        url: 服务器 URL
        timeout: 超时时间（秒）
        
    Returns:
        服务器是否启动成功
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = httpx.get(f"{url}/health", timeout=2.0)
            if response.status_code == 200:
                return True
        except (httpx.ConnectError, httpx.TimeoutException):
            pass
        time.sleep(0.5)
    return False


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_server():
    """
    启动测试服务器（session 级别，整个测试会话只启动一次）
    
    Yields:
        服务器 URL
    """
    global _server_process
    
    # 设置测试环境变量 - 使用独立的测试数据库
    env = os.environ.copy()
    env["TESTING"] = "true"
    
    # 🔒 关键：使用独立的测试数据库，避免污染开发数据库
    # 使用内存数据库（最快）或独立的测试数据库文件
    test_db_path = PROJECT_ROOT / "qa_automation" / "test.db"
    env["DATABASE_URL"] = f"sqlite:///{test_db_path}"
    
    # 如果有测试用的 API Key，可以在这里设置
    # env["SERPAPI_KEY"] = "test_key"
    # env["GLM_API_KEY"] = "test_key"
    
    # 启动 uvicorn 服务器
    backend_path = PROJECT_ROOT / "backend"
    
    _server_process = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn",
            "app.main:app",
            "--host", TEST_SERVER_HOST,
            "--port", str(TEST_SERVER_PORT),
            "--log-level", "warning"
        ],
        cwd=str(backend_path),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        preexec_fn=os.setsid if hasattr(os, 'setsid') else None
    )
    
    # 等待服务器启动
    if not wait_for_server(TEST_SERVER_URL):
        # 启动失败，清理进程
        cleanup_server()
        pytest.fail(f"Failed to start test server at {TEST_SERVER_URL}")
    
    print(f"\n✅ Test server started at {TEST_SERVER_URL}")
    
    yield TEST_SERVER_URL
    
    # 测试结束后清理服务器
    cleanup_server()


def cleanup_server():
    """清理服务器进程"""
    global _server_process
    
    if _server_process is None:
        return
    
    try:
        # 尝试优雅关闭
        if hasattr(os, 'killpg'):
            os.killpg(os.getpgid(_server_process.pid), signal.SIGTERM)
        else:
            _server_process.terminate()
        
        # 等待进程结束
        try:
            _server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            # 强制杀死
            if hasattr(os, 'killpg'):
                os.killpg(os.getpgid(_server_process.pid), signal.SIGKILL)
            else:
                _server_process.kill()
            _server_process.wait()
        
        print("\n🧹 Test server cleaned up")
        
    except (ProcessLookupError, OSError):
        # 进程可能已经不存在
        pass
    finally:
        _server_process = None


@pytest.fixture
async def client(test_server: str) -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    异步 HTTP 客户端
    
    Args:
        test_server: 测试服务器 URL
        
    Yields:
        httpx.AsyncClient 实例
    """
    async with httpx.AsyncClient(base_url=test_server, timeout=30.0) as async_client:
        yield async_client


@pytest.fixture
def api_base() -> str:
    """返回 API 基础路径"""
    return TEST_API_BASE


# ============== 测试数据 fixtures ==============

@pytest.fixture
def sample_paper_data() -> dict:
    """示例论文数据"""
    return {
        "title": "Test Paper: A Comprehensive Study",
        "year": 2024,
        "venue": "Test Conference",
        "ccf_rank": "A",
        "core_rank": "A*",
        "abstract": "This is a test paper for automated testing.",
        "doi": "10.1234/test.2024.001",
        "author_ids": []
    }


@pytest.fixture
def sample_author_data() -> dict:
    """示例作者数据"""
    return {
        "name": "Test Author",
        "institution": "Test University",
        "profile_url": "https://example.com/test-author",
        "honors": ["IEEE Fellow"],
        "is_big_shot": True
    }