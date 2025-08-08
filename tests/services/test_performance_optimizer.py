"""
性能优化器测试
测试批量查询、缓存预热等功能
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock

from packages.shared.services.performance_optimizer import (
    PerformanceOptimizer,
    PerformanceMetrics,
    BatchQueryConfig,
    get_performance_optimizer
)
from packages.shared.services.sorare_client import GraphQLResponse


class TestPerformanceMetrics:
    """PerformanceMetrics数据类测试"""
    
    def test_metrics_initialization(self):
        """测试指标初始化"""
        metrics = PerformanceMetrics()
        assert metrics.total_queries == 0
        assert metrics.cached_queries == 0
        assert metrics.batch_queries == 0
        assert metrics.single_queries == 0
        assert metrics.average_response_time == 0.0
        assert metrics.cache_hit_rate == 0.0
        assert metrics.errors == 0
    
    def test_batch_ratio_calculation(self):
        """测试批量查询比例计算"""
        metrics = PerformanceMetrics()
        metrics.batch_queries = 8
        metrics.single_queries = 2
        
        assert metrics.batch_ratio == 0.8  # 8 / (8+2) = 0.8
        
        # 边界情况测试
        empty_metrics = PerformanceMetrics()
        assert empty_metrics.batch_ratio == 0.0


class TestBatchQueryConfig:
    """BatchQueryConfig数据类测试"""
    
    def test_config_defaults(self):
        """测试配置默认值"""
        config = BatchQueryConfig()
        assert config.max_batch_size == 50
        assert config.batch_timeout == 10.0
        assert config.enable_caching == True
        assert config.cache_ttl == 300
        assert config.retry_attempts == 2


class TestPerformanceOptimizer:
    """PerformanceOptimizer主类测试"""
    
    @pytest.fixture
    def mock_client(self):
        """模拟Sorare客户端"""
        client = AsyncMock()
        return client
    
    @pytest.fixture
    def mock_cache(self):
        """模拟缓存服务"""
        cache = AsyncMock()
        cache.get.return_value = None
        cache.set.return_value = True
        return cache
    
    @pytest.fixture
    def optimizer(self, mock_client, mock_cache):
        """PerformanceOptimizer实例"""
        optimizer = PerformanceOptimizer(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        return optimizer
    
    @pytest.mark.asyncio
    async def test_optimizer_initialization(self, optimizer):
        """测试优化器初始化"""
        await optimizer.initialize()
        assert optimizer.batch_config.max_batch_size == 50
        assert optimizer.metrics.total_queries == 0
        assert isinstance(optimizer.pending_queries, dict)
        assert isinstance(optimizer.query_locks, dict)
        assert optimizer.response_times == []
    
    @pytest.mark.asyncio
    async def test_batch_get_players_empty_list(self, optimizer):
        """测试空列表批量查询"""
        await optimizer.initialize()
        result = await optimizer.batch_get_players([])
        assert result == {}
    
    @pytest.mark.asyncio
    async def test_batch_get_players_with_cache_hit(self, optimizer, mock_cache):
        """测试缓存命中的批量查询"""
        await optimizer.initialize()
        # 模拟缓存命中
        mock_cache.get.side_effect = [
            {"slug": "player1", "displayName": "Player 1"},  # player1缓存命中
            None  # player2缓存未命中
        ]
        
        # 模拟API响应
        mock_response = GraphQLResponse(
            data={
                "players": [
                    {"slug": "player2", "displayName": "Player 2"}
                ]
            }
        )
        optimizer.client.query.return_value = mock_response
        
        result = await optimizer.batch_get_players(["player1", "player2"])
        
        assert len(result) == 2
        assert result["player1"]["displayName"] == "Player 1"
        assert result["player2"]["displayName"] == "Player 2"
        assert optimizer.metrics.cached_queries == 1
        assert optimizer.metrics.total_queries == 1
    
    @pytest.mark.asyncio
    async def test_batch_get_players_all_from_api(self, optimizer, mock_cache):
        """测试全部从API获取的批量查询"""
        await optimizer.initialize()
        # 模拟缓存未命中
        mock_cache.get.return_value = None
        
        # 模拟API响应
        mock_response = GraphQLResponse(
            data={
                "players": [
                    {"slug": "player1", "displayName": "Player 1"},
                    {"slug": "player2", "displayName": "Player 2"},
                    {"slug": "player3", "displayName": "Player 3"}
                ]
            }
        )
        optimizer.client.query.return_value = mock_response
        
        result = await optimizer.batch_get_players(["player1", "player2", "player3"])
        
        assert len(result) == 3
        assert optimizer.metrics.batch_queries == 1
        assert optimizer.metrics.cached_queries == 0
        
        # 验证缓存操作被调用
        assert mock_cache.set.call_count == 3  # 3个球员数据被缓存
    
    @pytest.mark.asyncio
    async def test_batch_get_players_with_prices(self, optimizer, mock_cache):
        """测试包含价格的批量查询"""
        await optimizer.initialize()
        mock_cache.get.return_value = None
        
        mock_response = GraphQLResponse(
            data={
                "players": [
                    {
                        "slug": "player1",
                        "displayName": "Player 1",
                        "cardPrice": 1500,
                        "activeInjuries": []
                    }
                ]
            }
        )
        optimizer.client.query.return_value = mock_response
        
        result = await optimizer.batch_get_players(["player1"], include_prices=True)
        
        assert result["player1"]["cardPrice"] == 1500
        
        # 验证使用了正确的缓存类型
        mock_cache.get.assert_called_with("player_complete", "player1")
    
    @pytest.mark.asyncio
    async def test_batch_query_with_error(self, optimizer, mock_cache):
        """测试API错误处理"""
        await optimizer.initialize()
        mock_cache.get.return_value = None
        
        # 模拟API错误
        mock_response = GraphQLResponse(
            data=None,
            errors=[{"message": "Rate limit exceeded"}]
        )
        optimizer.client.query.return_value = mock_response
        
        result = await optimizer.batch_get_players(["player1"])
        
        # 错误时应该返回空结果但不抛出异常
        assert result == {}
    
    @pytest.mark.asyncio
    async def test_cache_warmup_popular_players(self, optimizer):
        """测试热门球员缓存预热"""
        await optimizer.initialize()
        with patch.object(optimizer, 'batch_get_players', return_value={}):
            await optimizer._warmup_popular_players(["messi", "ronaldo"])
            
            # 验证预热调用了两次batch_get_players（基础数据+价格数据）
            assert optimizer.batch_get_players.call_count == 2
    
    @pytest.mark.asyncio
    async def test_cache_warmup_market_data(self, optimizer, mock_cache):
        """测试市场数据缓存预热"""
        await optimizer.initialize()
        await optimizer._warmup_market_data()
        
        # 验证市场数据被缓存
        mock_cache.set.assert_called_once()
        call_args = mock_cache.set.call_args
        assert call_args[0][0] == "market_data"
        assert call_args[0][1] == "overview"
        assert "total_players" in call_args[0][2]
    
    @pytest.mark.asyncio
    async def test_full_cache_warmup(self, optimizer):
        """测试完整缓存预热流程"""
        await optimizer.initialize()
        warmup_config = {
            "popular_players": ["messi", "ronaldo"],
            "u23_sample": 5,
            "price_data": True
        }
        
        with patch.object(optimizer, '_warmup_popular_players') as mock_popular, \
             patch.object(optimizer, '_warmup_u23_sample') as mock_u23, \
             patch.object(optimizer, '_warmup_market_data') as mock_market:
            
            await optimizer.cache_warmup(warmup_config)
            
            # 验证所有预热任务被调用
            mock_popular.assert_called_once_with(["messi", "ronaldo"])
            mock_u23.assert_called_once_with(5)
            mock_market.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_bulk_player_query_format(self, optimizer):
        """测试批量球员查询格式"""
        await optimizer.initialize()
        query = optimizer._get_bulk_player_query()
        
        # 验证查询包含必要字段
        assert "BulkPlayerData" in query
        assert "players: nodes(ids: $slugs)" in query
        assert "includePrices" in query
        assert "@include(if: $includePrices)" in query
        assert "displayName" in query
        assert "activeClub" in query
    
    @pytest.mark.asyncio
    async def test_performance_metrics_update(self, optimizer):
        """测试性能指标更新"""
        await optimizer.initialize()
        # 添加一些响应时间
        optimizer.response_times = [0.1, 0.2, 0.15, 0.3, 0.25]
        optimizer.metrics.cached_queries = 3
        optimizer.metrics.batch_queries = 2
        optimizer.metrics.single_queries = 1
        
        optimizer._update_performance_metrics()
        
        # 验证平均响应时间计算
        expected_avg = sum([0.1, 0.2, 0.15, 0.3, 0.25]) / 5
        assert optimizer.metrics.average_response_time == expected_avg
        
        # 验证缓存命中率计算
        expected_hit_rate = 3 / (3 + 2 + 1)  # 3 / 6 = 0.5
        assert optimizer.metrics.cache_hit_rate == expected_hit_rate
    
    @pytest.mark.asyncio
    async def test_get_performance_report(self, optimizer):
        """测试获取性能报告"""
        await optimizer.initialize()
        # 设置一些测试数据
        optimizer.metrics.total_queries = 10
        optimizer.metrics.cached_queries = 6
        optimizer.metrics.batch_queries = 3
        optimizer.response_times = [0.1, 0.2, 0.3]
        
        report = await optimizer.get_performance_report()
        
        assert "metrics" in report
        assert "configuration" in report
        assert "recent_response_times" in report
        assert "report_generated_at" in report
        
        assert report["metrics"]["total_queries"] == 10
        assert report["metrics"]["cached_queries"] == 6
        assert report["metrics"]["batch_queries"] == 3
        assert len(report["recent_response_times"]) == 3
    
    @pytest.mark.asyncio
    async def test_reset_metrics(self, optimizer):
        """测试重置性能指标"""
        await optimizer.initialize()
        # 设置一些数据
        optimizer.metrics.total_queries = 5
        optimizer.metrics.errors = 2
        optimizer.response_times = [0.1, 0.2]
        
        await optimizer.reset_metrics()
        
        # 验证指标被重置
        assert optimizer.metrics.total_queries == 0
        assert optimizer.metrics.errors == 0
        assert optimizer.response_times == []
    
    @pytest.mark.asyncio
    async def test_group_similar_operations(self, optimizer):
        """测试操作分组"""
        await optimizer.initialize()
        operations = [
            {"type": "player_query", "params": {"slugs": ["player1"]}},
            {"type": "player_query", "params": {"slugs": ["player2"]}},
            {"type": "price_query", "params": {"slug": "player1"}},
            {"type": "player_query", "params": {"slugs": ["player3"]}}
        ]
        
        groups = optimizer._group_similar_operations(operations)
        
        assert len(groups) == 2
        assert "player_query" in groups
        assert "price_query" in groups
        assert len(groups["player_query"]) == 3
        assert len(groups["price_query"]) == 1


class TestGlobalFunctions:
    """测试全局函数"""
    
    @pytest.mark.asyncio
    async def test_get_performance_optimizer_singleton(self):
        """测试全局优化器单例模式"""
        # 清理可能存在的实例
        import packages.shared.services.performance_optimizer as optimizer_module
        optimizer_module._performance_optimizer_instance = None
        
        optimizer1 = await get_performance_optimizer()
        optimizer2 = await get_performance_optimizer()
        
        assert optimizer1 is optimizer2  # 应该是同一个实例
        assert isinstance(optimizer1, PerformanceOptimizer)


# 运行器
if __name__ == "__main__":
    pytest.main([__file__, "-v"])