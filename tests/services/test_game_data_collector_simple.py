"""
比赛数据收集服务简化测试
专注于核心功能测试，避免复杂的异步fixture问题
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock

from packages.shared.services.game_data_collector import (
    GameDataCollector,
    GameCollectionStats
)
from packages.shared.services.sorare_client import GraphQLResponse
from packages.shared.models.performance_stats import PerformanceStats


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


class TestGameDataCollectorBasic:
    """GameDataCollector基础功能测试"""
    
    def test_collector_initialization(self):
        """测试收集器初始化"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        
        collector = GameDataCollector(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        
        assert not collector.collection_active
        assert collector.collection_task is None
        assert collector.collection_interval == 3600
        assert len(collector.monitored_competitions) == 6
        assert "premier-league" in collector.monitored_competitions
        assert "champions-league" in collector.monitored_competitions
    
    def test_upcoming_games_query_format(self):
        """测试即将到来的比赛查询格式"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        collector = GameDataCollector(mock_client, mock_cache)
        
        query = collector._get_upcoming_games_query()
        
        # 验证查询包含必要字段
        assert "competitionGames" in query
        assert "fromDate" in query
        assert "toDate" in query
        assert "sport: FOOTBALL" in query
        assert "homeTeam" in query
        assert "awayTeam" in query
        assert "so5Fixture" in query
    
    @pytest.mark.asyncio
    async def test_collect_recent_games_api_error(self):
        """测试API错误处理"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        
        # 模拟API错误响应
        mock_response = GraphQLResponse(
            data=None,
            errors=[{"message": "Rate limit exceeded"}]
        )
        mock_client.query.return_value = mock_response
        
        collector = GameDataCollector(
            sorare_client=mock_client,
            cache_service=mock_cache
        )
        await collector.initialize()
        
        stats = await collector.collect_recent_games()
        
        assert stats.games_processed == 0
        assert stats.errors == 1
        assert stats.success_rate == 0.0
    
    @pytest.mark.asyncio
    async def test_get_collection_stats(self):
        """测试获取收集统计"""
        mock_client = AsyncMock()
        mock_cache = AsyncMock()
        collector = GameDataCollector(mock_client, mock_cache)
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


class TestPerformanceStatsCreation:
    """测试PerformanceStats创建功能"""
    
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
    
    def test_player_position_properties(self):
        """测试球员位置相关属性"""
        stats = PerformanceStats()
        
        # 测试首发球员
        stats.minutes_played = 90
        assert stats.is_starter == True
        assert stats.is_substitute == False
        
        # 测试替补球员
        stats.minutes_played = 30
        assert stats.is_starter == False
        assert stats.is_substitute == True
        
        # 测试未出场
        stats.minutes_played = 0
        assert stats.is_starter == False
        assert stats.is_substitute == False
    
    def test_disciplinary_points_calculation(self):
        """测试纪律扣分计算"""
        stats = PerformanceStats()
        stats.yellow_cards = 2
        stats.red_cards = 1
        
        # 黄牌1分，红牌3分
        assert stats.disciplinary_points == 5  # 2*1 + 1*3


# 运行器
if __name__ == "__main__":
    pytest.main([__file__, "-v"])