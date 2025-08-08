"""
Sorare客户端服务测试
测试GraphQL客户端的各种功能和错误处理
"""

import pytest
import asyncio
import json
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from packages.shared.services.sorare_client import (
    SorareClient,
    SorareClientConfig,
    GraphQLRequest,
    GraphQLResponse,
    SorareAPIError,
    SorareRateLimitError,
    SorareAuthenticationError,
    get_sorare_client,
    cleanup_sorare_client
)


class TestGraphQLResponse:
    """GraphQLResponse类测试"""
    
    def test_successful_response(self):
        """测试成功响应"""
        response = GraphQLResponse(
            data={"player": {"id": "1", "displayName": "Test Player"}},
            errors=None
        )
        
        assert response.is_success
        assert len(response.error_messages) == 0
    
    def test_error_response(self):
        """测试错误响应"""
        response = GraphQLResponse(
            data=None,
            errors=[
                {"message": "Player not found"},
                {"message": "Invalid query"}
            ]
        )
        
        assert not response.is_success
        assert len(response.error_messages) == 2
        assert "Player not found" in response.error_messages
        assert "Invalid query" in response.error_messages
    
    def test_partial_success_response(self):
        """测试部分成功响应"""
        response = GraphQLResponse(
            data={"player": {"id": "1", "displayName": "Test Player"}},
            errors=[{"message": "Some field unavailable"}]
        )
        
        assert not response.is_success  # 有错误就不算完全成功
        assert len(response.error_messages) == 1


class TestSorareClientConfig:
    """SorareClientConfig测试"""
    
    def test_default_config(self):
        """测试默认配置"""
        config = SorareClientConfig()
        
        assert config.api_url == "https://api.sorare.com/graphql"
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.rate_limit_requests == 100
        assert config.rate_limit_window == 60
        assert config.enable_caching is True
    
    def test_custom_config(self):
        """测试自定义配置"""
        config = SorareClientConfig(
            api_key="test-key",
            timeout=60,
            max_retries=5,
            rate_limit_requests=50
        )
        
        assert config.api_key == "test-key"
        assert config.timeout == 60
        assert config.max_retries == 5
        assert config.rate_limit_requests == 50


@pytest.fixture
def mock_client():
    """创建mock的HTTP客户端"""
    config = SorareClientConfig(api_key="test-key")
    client = SorareClient(config)
    
    # Mock httpx client
    client.client = AsyncMock()
    
    return client


@pytest.fixture
def sample_player_data():
    """示例球员数据"""
    return {
        "data": {
            "player": {
                "id": "test-player-1",
                "slug": "lionel-messi",
                "displayName": "Lionel Messi",
                "age": 36,
                "u23Eligible": False,
                "activeClub": {
                    "name": "Inter Miami CF",
                    "displayName": "Inter Miami CF"
                },
                "averageScore": 85.5,
                "cardPrice": 1500
            }
        }
    }


class TestSorareClient:
    """SorareClient类测试"""
    
    def test_headers_with_api_key(self):
        """测试带API密钥的请求头"""
        config = SorareClientConfig(api_key="test-api-key")
        client = SorareClient(config)
        
        headers = client._get_headers()
        
        assert headers["Content-Type"] == "application/json"
        assert headers["Accept"] == "application/json"
        assert headers["APIKEY"] == "test-api-key"
        assert "SorareTerminal" in headers["User-Agent"]
    
    def test_headers_without_api_key(self):
        """测试无API密钥的请求头"""
        config = SorareClientConfig()
        client = SorareClient(config)
        
        headers = client._get_headers()
        
        assert "APIKEY" not in headers
        assert headers["Content-Type"] == "application/json"
    
    @pytest.mark.asyncio
    async def test_successful_query(self, mock_client, sample_player_data):
        """测试成功的GraphQL查询"""
        # Mock HTTP响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_player_data
        mock_response.headers = {}
        mock_client.client.post.return_value = mock_response
        
        # 执行查询
        query = "query { player(slug: \"lionel-messi\") { id displayName } }"
        response = await mock_client.query(query, {"slug": "lionel-messi"})
        
        assert response.is_success
        assert response.data["player"]["displayName"] == "Lionel Messi"
        
        # 验证HTTP请求参数
        mock_client.client.post.assert_called_once()
        call_args = mock_client.client.post.call_args
        
        assert call_args[0][0] == "https://api.sorare.com/graphql"
        assert "json" in call_args[1]
        assert call_args[1]["json"]["query"] == query
        assert call_args[1]["json"]["variables"]["slug"] == "lionel-messi"
    
    @pytest.mark.asyncio
    async def test_rate_limit_error(self, mock_client):
        """测试请求限制错误处理"""
        # Mock 429响应
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "60"}
        mock_client.client.post.return_value = mock_response
        
        query = "query { player(slug: \"test\") { id } }"
        
        with pytest.raises(SorareRateLimitError) as exc_info:
            await mock_client.query(query, retry_count=999)  # 跳过重试
        
        assert exc_info.value.retry_after == 60
    
    @pytest.mark.asyncio
    async def test_authentication_error(self, mock_client):
        """测试认证错误处理"""
        # Mock 401响应
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_client.client.post.return_value = mock_response
        
        query = "query { player(slug: \"test\") { id } }"
        
        with pytest.raises(SorareAuthenticationError):
            await mock_client.query(query, retry_count=999)  # 跳过重试
    
    @pytest.mark.asyncio
    async def test_graphql_errors_in_response(self, mock_client):
        """测试GraphQL响应中的错误"""
        error_response = {
            "data": None,
            "errors": [
                {"message": "Player not found", "locations": [{"line": 1, "column": 1}]}
            ]
        }
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = error_response
        mock_response.headers = {}
        mock_client.client.post.return_value = mock_response
        
        query = "query { player(slug: \"nonexistent\") { id } }"
        response = await mock_client.query(query)
        
        assert not response.is_success
        assert "Player not found" in response.error_messages
    
    @pytest.mark.asyncio
    async def test_retry_mechanism(self, mock_client):
        """测试重试机制"""
        import httpx
        
        # 第二次成功
        success_response = MagicMock()
        success_response.status_code = 200
        success_response.json.return_value = {"data": {"player": {"id": "1"}}}
        success_response.headers = {}
        
        mock_client.client.post.side_effect = [
            httpx.RequestError("Network error"),  # 第一次失败
            success_response  # 第二次成功
        ]
        
        # 减少重试延迟用于测试
        mock_client.config.retry_delay = 0.01
        
        query = "query { player(slug: \"test\") { id } }"
        response = await mock_client.query(query)
        
        assert response.is_success
        assert mock_client.client.post.call_count == 2
    
    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self, mock_client):
        """测试超过最大重试次数"""
        import httpx
        
        mock_client.client.post.side_effect = httpx.RequestError("Persistent network error")
        mock_client.config.max_retries = 2
        mock_client.config.retry_delay = 0.01
        
        query = "query { player(slug: \"test\") { id } }"
        
        with pytest.raises(SorareAPIError):
            await mock_client.query(query)
        
        assert mock_client.client.post.call_count == 3  # 初始请求 + 2次重试
    
    def test_stats_tracking(self, mock_client):
        """测试统计信息跟踪"""
        initial_stats = mock_client.get_stats()
        
        assert initial_stats["total_requests"] == 0
        assert initial_stats["successful_requests"] == 0
        assert initial_stats["failed_requests"] == 0
        assert initial_stats["success_rate"] == 0.0
    
    @pytest.mark.asyncio 
    async def test_stats_update_on_success(self, mock_client, sample_player_data):
        """测试成功请求的统计更新"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_player_data
        mock_response.headers = {}
        mock_client.client.post.return_value = mock_response
        
        await mock_client.query("query { player(slug: \"test\") { id } }")
        
        stats = mock_client.get_stats()
        assert stats["total_requests"] == 1
        assert stats["successful_requests"] == 1
        assert stats["failed_requests"] == 0
        assert stats["success_rate"] == 1.0
        assert stats["avg_response_time"] >= 0  # 可能为0，因为mock执行很快
        assert stats["last_request_time"] is not None
    
    @pytest.mark.asyncio
    async def test_convenience_methods(self, mock_client, sample_player_data):
        """测试便捷查询方法"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_player_data
        mock_response.headers = {}
        mock_client.client.post.return_value = mock_response
        
        # 测试get_player_complete方法
        response = await mock_client.get_player_complete("lionel-messi")
        
        assert response.is_success
        assert mock_client.client.post.called
        
        # 验证调用的查询包含正确的操作名
        call_args = mock_client.client.post.call_args
        payload = call_args[1]["json"]
        assert payload["variables"]["slug"] == "lionel-messi"


class TestGlobalClient:
    """全局客户端测试"""
    
    def test_singleton_pattern(self):
        """测试单例模式"""
        client1 = get_sorare_client()
        client2 = get_sorare_client()
        
        assert client1 is client2  # 应该是同一个实例
    
    @pytest.mark.asyncio
    async def test_cleanup_client(self):
        """测试客户端清理"""
        client = get_sorare_client()
        assert client is not None
        
        await cleanup_sorare_client()
        
        # 获取新客户端应该是不同的实例
        new_client = get_sorare_client()
        assert new_client is not client


@pytest.mark.asyncio
async def test_client_context_manager():
    """测试客户端上下文管理器"""
    config = SorareClientConfig()
    
    async with SorareClient(config) as client:
        assert client is not None
        # 客户端应该正常工作
    
    # 退出上下文后，客户端应该被关闭


class TestErrorHandling:
    """错误处理测试"""
    
    @pytest.mark.asyncio
    async def test_invalid_json_response(self, mock_client):
        """测试无效JSON响应"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
        mock_client.client.post.return_value = mock_response
        
        query = "query { player(slug: \"test\") { id } }"
        
        with pytest.raises(SorareAPIError) as exc_info:
            await mock_client.query(query, retry_count=999)  # 跳过重试
        
        assert "Invalid JSON response" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_network_timeout(self, mock_client):
        """测试网络超时"""
        import httpx
        mock_client.client.post.side_effect = httpx.TimeoutException("Request timeout")
        
        query = "query { player(slug: \"test\") { id } }"
        
        with pytest.raises(SorareAPIError) as exc_info:
            await mock_client.query(query, retry_count=999)  # 跳过重试
        
        assert "Request failed" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])