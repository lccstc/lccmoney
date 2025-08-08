"""
比赛数据收集服务测试
测试GameDataCollector的各种功能
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock
from typing import Dict, Any, List

from packages.shared.services.game_data_collector import (
    GameDataCollector,
    GameCollectionStats,
    get_game_data_collector
)
from packages.shared.services.sorare_client import GraphQLResponse
from packages.shared.models.performance_stats import PerformanceStats, PerformanceFilters


class TestGameCollectionStats:
    """GameCollectionStats数据类测试"""
    
    def test_default_stats(self):
        """测试默认统计"""
        stats = GameCollectionStats()
        assert stats.games_processed == 0
        assert stats.players_processed == 0
        assert stats.performance_records_created == 0
        assert stats.errors == 0
        assert stats.success_rate == 0.0
    
    def test_success_rate_calculation(self):
        """测试成功率计算"""
        stats = GameCollectionStats()
        stats.games_processed = 8
        stats.errors = 2
        assert stats.success_rate == 0.8
        
        # 边界情况测试
        stats_empty = GameCollectionStats()
        assert stats_empty.success_rate == 0.0


class TestGameDataCollector:
    """GameDataCollector主类测试"""
    
    @pytest.fixture
    def mock_client(self):
        """模拟Sorare客户端"""
        client = AsyncMock()
        client.query.return_value = GraphQLResponse(
            data={"competitionGames": []},
            errors=None
        )
        return client
    
    @pytest.fixture
    def mock_cache(self):
        """模拟缓存服务"""
        cache = AsyncMock()
        cache.get.return_value = None
        cache.set.return_value = True
        cache.exists.return_value = False
        return cache
    
    @pytest.fixture
    def collector(self, mock_client, mock_cache):
        """GameDataCollector实例"""
        collector = GameDataCollector(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        return collector
    
    @pytest.mark.asyncio
    async def test_initialization(self, collector):
        """测试初始化"""
        await collector.initialize()
        assert not collector.collection_active
        assert collector.collection_task is None
        assert collector.collection_interval == 3600
        assert len(collector.monitored_competitions) == 6
        assert "premier-league" in collector.monitored_competitions
        assert "champions-league" in collector.monitored_competitions
    
    @pytest.mark.asyncio
    async def test_collect_recent_games_success(self, collector, mock_client):
        """测试成功收集最近比赛"""
        # 模拟成功的API响应
        mock_response = GraphQLResponse(
            data={
                "competitionGames": [
                    {
                        "competition": {
                            "id": "comp1",
                            "name": "Premier League",
                            "slug": "premier-league"
                        },
                        "games": [
                            {
                                "id": "game1",
                                "date": "2025-08-07T15:00:00Z",
                                "status": "finished",
                                "homeTeam": {"id": "team1", "name": "Arsenal"},
                                "awayTeam": {"id": "team2", "name": "Chelsea"},
                                "homeGoals": 2,
                                "awayGoals": 1
                            }
                        ]
                    }
                ]
            }
        )
        
        mock_client.query.return_value = mock_response
        await collector.initialize()
        
        # 模拟_process_single_game方法
        with patch.object(collector, '_process_single_game') as mock_process:
            mock_process.return_value = GameCollectionStats(
                games_processed=1,
                players_processed=22,
                performance_records_created=22
            )
            
            stats = await collector.collect_recent_games(days_back=1)
            
            assert stats.games_processed == 1
            assert stats.errors == 0
            assert stats.success_rate == 1.0
            mock_client.query.assert_called_once()
            mock_process.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_collect_recent_games_api_error(self, collector, mock_client):
        """测试API错误处理"""
        await collector.initialize()
        # 模拟API错误响应
        mock_response = GraphQLResponse(
            data=None,
            errors=[{"message": "Rate limit exceeded"}]
        )
        mock_client.query.return_value = mock_response
        
        stats = await collector.collect_recent_games()
        
        assert stats.games_processed == 0
        assert stats.errors == 1
        assert stats.success_rate == 0.0
    
    @pytest.mark.asyncio
    async def test_collect_upcoming_games(self, collector, mock_client, mock_cache):
        """测试收集即将到来的比赛"""
        await collector.initialize()
        mock_response = GraphQLResponse(
            data={
                "competitionGames": [
                    {
                        "competition": {"name": "La Liga"},
                        "games": [
                            {
                                "id": "upcoming1",
                                "date": "2025-08-09T20:00:00Z",
                                "status": "scheduled",
                                "homeTeam": {"name": "Barcelona"},
                                "awayTeam": {"name": "Real Madrid"}
                            },
                            {
                                "id": "live1", 
                                "date": "2025-08-08T18:00:00Z",
                                "status": "live",
                                "homeTeam": {"name": "Valencia"},
                                "awayTeam": {"name": "Sevilla"}
                            }
                        ]
                    }
                ]
            }
        )
        
        mock_client.query.return_value = mock_response
        
        stats = await collector.collect_upcoming_games()
        
        assert stats.games_processed == 2  # scheduled + live
        assert stats.errors == 0
        
        # 验证缓存调用
        mock_cache.set.assert_called_once()
        call_args = mock_cache.set.call_args
        assert call_args[0][1] == "upcoming_games"  # cache key
        assert len(call_args[1]["value"]) == 2  # 两场比赛
    
    @pytest.mark.asyncio
    async def test_start_stop_collection(self, collector):
        """测试启动和停止自动收集"""
        await collector.initialize()
        # 启动收集
        await collector.start_collection()
        assert collector.collection_active
        assert collector.collection_task is not None
        
        # 等待一小段时间确保循环开始
        await asyncio.sleep(0.1)
        
        # 停止收集
        await collector.stop_collection()
        assert not collector.collection_active
        assert collector.collection_task is None
    
    @pytest.mark.asyncio
    async def test_process_single_game(self, collector, mock_cache):
        """测试处理单场比赛"""
        await collector.initialize()
        game_data = {
            "id": "test_game",
            "date": "2025-08-08T15:00:00Z",
            "homeTeam": {"id": "home", "name": "Home Team"},
            "awayTeam": {"id": "away", "name": "Away Team"}
        }
        
        competition = {
            "id": "test_comp",
            "name": "Test Competition",
            "slug": "test-league"
        }
        
        # 模拟获取参与球员
        with patch.object(collector, '_get_game_participants') as mock_participants:
            mock_participants.return_value = [
                {
                    "id": "player1",
                    "slug": "test-player",
                    "displayName": "Test Player",
                    "position": "MID",
                    "activeClub": {"name": "Home Team"},
                    "performance": {
                        "so5Score": 75.5,
                        "goals": 1,
                        "assists": 0,
                        "minutesPlayed": 90
                    }
                }
            ]
            
            stats = await collector._process_single_game(game_data, competition)
            
            assert stats.players_processed == 1
            assert stats.performance_records_created == 1
            mock_participants.assert_called_once_with(
                "test_game", 
                {"id": "home", "name": "Home Team"},
                {"id": "away", "name": "Away Team"}
            )
    
    @pytest.mark.asyncio
    async def test_get_player_recent_performance(self, collector, mock_cache):
        """测试获取球员最近表现"""
        await collector.initialize()
        # 模拟缓存未命中
        mock_cache.get.return_value = None
        
        result = await collector.get_player_recent_performance("test-player")
        
        assert result == []  # 当前返回空列表
        mock_cache.get.assert_called_once()
        mock_cache.set.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_analyze_performance_trends(self, collector):
        """测试表现趋势分析"""
        await collector.initialize()
        filters = PerformanceFilters(
            player_slugs=["test-player"],
            start_date=datetime.now().date() - timedelta(days=30),
            limit=10
        )
        
        analysis = await collector.analyze_performance_trends(filters)
        
        assert "total_games" in analysis
        assert "average_score" in analysis
        assert "score_trend" in analysis
        assert analysis["score_trend"] in ["increasing", "decreasing", "stable"]
        assert analysis["recent_form"] in ["excellent", "good", "average", "poor"]
    
    @pytest.mark.asyncio
    async def test_get_collection_stats(self, collector):
        """测试获取收集统计"""
        await collector.initialize()
        # 更新一些统计数据
        collector.total_stats.games_processed = 50
        collector.total_stats.performance_records_created = 1100
        collector.total_stats.errors = 2
        
        stats = await collector.get_collection_stats()
        
        assert stats["collection_active"] == False
        assert len(stats["monitored_competitions"]) == 6
        assert stats["collection_interval"] == 3600
        assert stats["total_stats"]["games_processed"] == 50
        assert stats["total_stats"]["performance_records_created"] == 1100
        assert stats["total_stats"]["errors"] == 2
        assert stats["total_stats"]["success_rate"] == 50/52  # (50+2总数中的50成功)
    
    @pytest.mark.asyncio
    async def test_upcoming_games_query_format(self, collector):
        """测试即将到来的比赛查询格式"""
        await collector.initialize()
        query = collector._get_upcoming_games_query()
        
        # 验证查询包含必要字段
        assert "competitionGames" in query
        assert "fromDate" in query
        assert "toDate" in query
        assert "sport: FOOTBALL" in query
        assert "homeTeam" in query
        assert "awayTeam" in query
        assert "so5Fixture" in query


class TestGlobalFunctions:
    """测试全局函数"""
    
    @pytest.mark.asyncio
    async def test_get_game_data_collector_singleton(self):
        """测试全局收集器单例模式"""
        # 清理可能存在的实例
        import packages.shared.services.game_data_collector as collector_module
        collector_module._game_collector_instance = None
        
        # Mock Redis连接避免实际连接
        with patch('packages.shared.services.cache_service.get_cache_service') as mock_cache:
            mock_cache.return_value = AsyncMock()
            
            collector1 = await get_game_data_collector()
            collector2 = await get_game_data_collector()
            
            assert collector1 is collector2  # 应该是同一个实例
            assert isinstance(collector1, GameDataCollector)


class TestPerformanceStatsIntegration:
    """测试与PerformanceStats模型的集成"""
    
    def test_performance_stats_from_game_data(self):
        """测试从比赛数据创建表现统计"""
        player_data = {
            "id": "player123",
            "slug": "test-player",
            "displayName": "Test Player",
            "position": "MID",
            "activeClub": {
                "id": "club1",
                "name": "Test Club",
                "slug": "test-club"
            }
        }
        
        game_data = {
            "id": "game123",
            "date": "2025-08-08T15:00:00Z",
            "status": "finished",
            "homeTeam": {"id": "home", "name": "Test Club"},
            "awayTeam": {"id": "away", "name": "Away Club"},
            "homeGoals": 2,
            "awayGoals": 1
        }
        
        performance_data = {
            "so5Score": 75.5,
            "goals": 1,
            "assists": 1,
            "minutesPlayed": 90,
            "passesCompleted": 85,
            "passAccuracy": 94.1
        }
        
        stats = PerformanceStats.from_sorare_game_data(
            player_data, game_data, performance_data
        )
        
        assert stats.player_slug == "test-player"
        assert stats.player_name == "Test Player"
        assert stats.so5_score == 75.5
        assert stats.goals == 1
        assert stats.assists == 1
        assert stats.is_home_game == True
        assert stats.match_result == "W"
        assert stats.goals_involvement == 2
        assert stats.passes_completed == 85
        assert stats.pass_accuracy == 94.1
    
    def test_performance_summary_property(self):
        """测试表现摘要属性"""
        stats = PerformanceStats()
        stats.so5_score = 80.0
        stats.goals = 2
        stats.assists = 1
        stats.minutes_played = 90
        stats.match_result = "W"
        stats.performance_grade = "A"
        stats.position_ranking = 3
        
        summary = stats.performance_summary
        
        assert summary["so5_score"] == 80.0
        assert summary["goals"] == 2
        assert summary["assists"] == 1
        assert summary["minutes_played"] == 90
        assert summary["match_result"] == "W"
        assert summary["performance_grade"] == "A"
        assert summary["ranking"] == 3


# 异步测试运行器
if __name__ == "__main__":
    pytest.main([__file__, "-v"])