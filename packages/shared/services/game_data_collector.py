"""
比赛数据收集服务
收集比赛信息和球员表现数据，存储到ClickHouse进行分析
"""

import asyncio
import logging
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass

from ..services.sorare_client import SorareClient, get_sorare_client
from ..services.cache_service import CacheService, get_cache_service
from ..models.performance_stats import PerformanceStats, PlayerSeasonStats, PerformanceFilters
from ..utils.validators import PlayerDataValidator
from ..config.sorare_config import get_config


@dataclass
class GameCollectionStats:
    """比赛数据收集统计"""
    games_processed: int = 0
    players_processed: int = 0
    performance_records_created: int = 0
    performance_records_updated: int = 0
    errors: int = 0
    processing_time: float = 0.0
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        total = self.games_processed + self.errors
        return self.games_processed / total if total > 0 else 0.0


class GameDataCollector:
    """
    比赛数据收集器
    
    功能：
    - 获取即将到来和最近结束的比赛
    - 收集球员在比赛中的表现数据
    - 存储表现统计到ClickHouse
    - 更新球员评分和排名
    - 计算价格影响分析
    """
    
    def __init__(
        self,
        sorare_client: Optional[SorareClient] = None,
        cache_service: Optional[CacheService] = None
    ):
        self.client = sorare_client or get_sorare_client()
        self.cache = cache_service
        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        self.validator = PlayerDataValidator(strict=False)
        
        # 收集配置
        self.collection_interval = 3600  # 1小时收集一次
        self.lookback_days = 7  # 收集过去7天的比赛
        self.lookahead_days = 3  # 收集未来3天的比赛
        
        # 支持的联赛列表
        self.monitored_competitions = [
            "premier-league",
            "la-liga", 
            "bundesliga",
            "serie-a",
            "ligue-1",
            "champions-league"
        ]
        
        # 收集状态
        self.collection_active = False
        self.collection_task: Optional[asyncio.Task] = None
        
        # 统计信息
        self.total_stats = GameCollectionStats()
    
    async def initialize(self):
        """初始化收集服务"""
        if self.cache is None:
            self.cache = await get_cache_service()
        
        self.logger.info("Game data collector initialized")
    
    async def start_collection(self):
        """开始自动收集比赛数据"""
        if self.collection_active:
            self.logger.warning("Game data collection is already active")
            return
        
        self.collection_active = True
        self.collection_task = asyncio.create_task(self._collection_loop())
        
        self.logger.info("Started automatic game data collection")
    
    async def stop_collection(self):
        """停止自动收集"""
        self.collection_active = False
        
        if self.collection_task:
            self.collection_task.cancel()
            try:
                await self.collection_task
            except asyncio.CancelledError:
                pass
            self.collection_task = None
        
        self.logger.info("Game data collection stopped")
    
    async def _collection_loop(self):
        """收集循环"""
        self.logger.info(f"Game data collection loop started (interval: {self.collection_interval}s)")
        
        while self.collection_active:
            try:
                start_time = datetime.now()
                
                # 收集最近比赛数据
                await self.collect_recent_games()
                
                # 收集即将到来的比赛
                await self.collect_upcoming_games()
                
                processing_time = (datetime.now() - start_time).total_seconds()
                self.logger.info(f"Collection cycle completed in {processing_time:.2f}s")
                
                # 等待下次收集
                await asyncio.sleep(max(0, self.collection_interval - processing_time))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.total_stats.errors += 1
                self.logger.error(f"Error in collection loop: {str(e)}", exc_info=True)
                await asyncio.sleep(300)  # 错误时等待5分钟
        
        self.logger.info("Game data collection loop ended")
    
    async def collect_recent_games(self, days_back: Optional[int] = None) -> GameCollectionStats:
        """
        收集最近的比赛数据
        
        Args:
            days_back: 回溯天数，默认使用配置值
            
        Returns:
            收集统计信息
        """
        days_back = days_back or self.lookback_days
        start_time = datetime.now()
        stats = GameCollectionStats()
        
        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        self.logger.info(f"Collecting games from {start_date.date()} to {end_date.date()}")
        
        try:
            # 获取比赛数据
            response = await self.client.query(
                query=self._get_upcoming_games_query(),
                variables={
                    "fromDate": start_date.isoformat(),
                    "toDate": end_date.isoformat()
                },
                operation_name="GetRecentGames"
            )
            
            if not response.is_success:
                error_msg = f"Failed to fetch recent games: {response.error_messages}"
                self.logger.error(error_msg)
                stats.errors += 1
                return stats
            
            # 处理比赛数据
            competition_games = response.data.get("competitionGames", [])
            
            for competition_data in competition_games:
                competition = competition_data.get("competition", {})
                games = competition_data.get("games", [])
                
                self.logger.debug(f"Processing {len(games)} games from {competition.get('name', 'Unknown')}")
                
                for game_data in games:
                    try:
                        game_stats = await self._process_single_game(game_data, competition)
                        
                        # 合并统计
                        stats.games_processed += 1
                        stats.players_processed += game_stats.players_processed
                        stats.performance_records_created += game_stats.performance_records_created
                        stats.performance_records_updated += game_stats.performance_records_updated
                        
                    except Exception as e:
                        stats.errors += 1
                        self.logger.error(f"Error processing game {game_data.get('id', 'unknown')}: {str(e)}")
            
            stats.processing_time = (datetime.now() - start_time).total_seconds()
            
            self.logger.info(
                f"Recent games collection completed: {stats.games_processed} games, "
                f"{stats.performance_records_created} records created, "
                f"{stats.errors} errors"
            )
            
        except Exception as e:
            stats.errors += 1
            self.logger.error(f"Failed to collect recent games: {str(e)}", exc_info=True)
            stats.processing_time = (datetime.now() - start_time).total_seconds()
        
        return stats
    
    async def collect_upcoming_games(self, days_ahead: Optional[int] = None) -> GameCollectionStats:
        """
        收集即将到来的比赛
        
        Args:
            days_ahead: 提前天数，默认使用配置值
            
        Returns:
            收集统计信息
        """
        days_ahead = days_ahead or self.lookahead_days
        start_time = datetime.now()
        stats = GameCollectionStats()
        
        # 计算日期范围
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days_ahead)
        
        self.logger.info(f"Collecting upcoming games from {start_date.date()} to {end_date.date()}")
        
        try:
            # 获取即将到来的比赛
            response = await self.client.query(
                query=self._get_upcoming_games_query(),
                variables={
                    "fromDate": start_date.isoformat(),
                    "toDate": end_date.isoformat()
                },
                operation_name="GetUpcomingGames"
            )
            
            if not response.is_success:
                error_msg = f"Failed to fetch upcoming games: {response.error_messages}"
                self.logger.error(error_msg)
                stats.errors += 1
                return stats
            
            # 处理比赛数据并缓存
            competition_games = response.data.get("competitionGames", [])
            upcoming_games = []
            
            for competition_data in competition_games:
                competition = competition_data.get("competition", {})
                games = competition_data.get("games", [])
                
                for game_data in games:
                    game_status = game_data.get("status", "").lower()
                    if game_status in ["scheduled", "live"]:
                        # 提取关键比赛信息用于缓存
                        game_info = {
                            "id": game_data.get("id"),
                            "date": game_data.get("date"),
                            "home_team": game_data.get("homeTeam", {}).get("name"),
                            "away_team": game_data.get("awayTeam", {}).get("name"),
                            "competition": competition.get("name"),
                            "status": game_status
                        }
                        upcoming_games.append(game_info)
                        stats.games_processed += 1
            
            # 缓存即将到来的比赛信息
            if upcoming_games:
                await self.cache.set(
                    "system_stats", 
                    "upcoming_games", 
                    value=upcoming_games,
                    ttl=3600  # 1小时缓存
                )
            
            stats.processing_time = (datetime.now() - start_time).total_seconds()
            
            self.logger.info(f"Upcoming games cached: {len(upcoming_games)} games")
            
        except Exception as e:
            stats.errors += 1
            self.logger.error(f"Failed to collect upcoming games: {str(e)}", exc_info=True)
            stats.processing_time = (datetime.now() - start_time).total_seconds()
        
        return stats
    
    async def _process_single_game(self, game_data: Dict[str, Any], competition: Dict[str, Any]) -> GameCollectionStats:
        """处理单场比赛数据"""
        stats = GameCollectionStats()
        game_id = game_data.get("id")
        
        if not game_id:
            return stats
        
        # 检查比赛是否已处理过
        cache_key = f"game_processed:{game_id}"
        if await self.cache.exists("system_stats", cache_key):
            return stats
        
        try:
            # 获取比赛中球员的详细表现数据
            # 注意：这里需要额外的API调用来获取球员表现数据
            # 实际实现中需要根据Sorare API的具体结构来获取
            
            home_team = game_data.get("homeTeam", {})
            away_team = game_data.get("awayTeam", {})
            
            # 获取参赛球员列表 (这里需要实际的API调用)
            participating_players = await self._get_game_participants(game_id, home_team, away_team)
            
            for player_data in participating_players:
                try:
                    # 创建表现统计记录
                    performance_stats = PerformanceStats.from_sorare_game_data(
                        player_data=player_data,
                        game_data=game_data,
                        performance_data=player_data.get("performance")  # 表现数据
                    )
                    
                    # 设置联赛信息
                    performance_stats.competition_id = competition.get("id")
                    performance_stats.competition_name = competition.get("name")
                    performance_stats.competition_slug = competition.get("slug")
                    
                    # 这里应该保存到ClickHouse数据库
                    # await self._save_performance_stats(performance_stats)
                    
                    stats.players_processed += 1
                    stats.performance_records_created += 1
                    
                except Exception as e:
                    self.logger.error(f"Error processing player performance: {str(e)}")
            
            # 标记比赛已处理
            await self.cache.set("system_stats", cache_key, value=True, ttl=86400)  # 24小时
            
        except Exception as e:
            self.logger.error(f"Error processing game {game_id}: {str(e)}")
            raise
        
        return stats
    
    async def _get_game_participants(
        self, 
        game_id: str, 
        home_team: Dict[str, Any], 
        away_team: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """获取比赛参与球员列表"""
        participants = []
        
        try:
            # 这里需要根据实际的Sorare API来获取比赛阵容
            # 由于API限制，这里返回空列表作为占位符
            
            # 实际实现可能需要：
            # 1. 查询球队阵容API
            # 2. 获取比赛统计API  
            # 3. 解析球员表现数据
            
            self.logger.debug(f"Retrieved {len(participants)} participants for game {game_id}")
            
        except Exception as e:
            self.logger.error(f"Error getting game participants: {str(e)}")
        
        return participants
    
    def _get_upcoming_games_query(self) -> str:
        """获取即将到来的比赛查询"""
        return """
        query GetUpcomingGames($fromDate: ISO8601DateTime, $toDate: ISO8601DateTime) {
          competitionGames(
            fromDate: $fromDate
            toDate: $toDate
            sport: FOOTBALL
          ) {
            competition {
              id
              name
              displayName
              slug
              country {
                name
                code
              }
            }
            
            games {
              id
              date
              status
              
              # 主客队信息
              homeTeam {
                id
                name
                displayName
                pictureUrl
              }
              awayTeam {
                id
                name  
                displayName
                pictureUrl
              }
              
              # 比赛结果 (如果已结束)
              homeGoals
              awayGoals
              
              # SO5相关
              so5Fixture {
                id
                slug
                state
                cutOffDate
              }
              
              # 天气信息 (如果可用)
              weather {
                temperature
                conditions
              }
            }
          }
        }
        """
    
    async def get_player_recent_performance(
        self, 
        player_slug: str, 
        days: int = 30,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """获取球员最近表现"""
        cache_key = f"recent_performance:{player_slug}:{days}:{limit}"
        
        # 尝试从缓存获取
        cached_data = await self.cache.get("search_players", cache_key)
        if cached_data:
            return cached_data
        
        # 这里应该查询ClickHouse获取实际数据
        # 暂时返回空列表
        performance_data = []
        
        # 缓存结果
        await self.cache.set("search_players", cache_key, value=performance_data, ttl=1800)
        
        return performance_data
    
    async def analyze_performance_trends(
        self, 
        filters: PerformanceFilters
    ) -> Dict[str, Any]:
        """分析表现趋势"""
        analysis = {
            "total_games": 0,
            "average_score": 0.0,
            "score_trend": "stable",  # increasing, decreasing, stable
            "best_performance": None,
            "worst_performance": None,
            "consistency_score": 0.0,
            "position_ranking": None,
            "recent_form": "good"  # excellent, good, average, poor
        }
        
        # 这里应该实现基于ClickHouse的复杂分析查询
        # 包括趋势分析、排名计算等
        
        return analysis
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """获取收集统计信息"""
        return {
            "collection_active": self.collection_active,
            "monitored_competitions": self.monitored_competitions,
            "collection_interval": self.collection_interval,
            "lookback_days": self.lookback_days,
            "lookahead_days": self.lookahead_days,
            
            "total_stats": {
                "games_processed": self.total_stats.games_processed,
                "players_processed": self.total_stats.players_processed,
                "performance_records_created": self.total_stats.performance_records_created,
                "errors": self.total_stats.errors,
                "success_rate": self.total_stats.success_rate,
                "processing_time": self.total_stats.processing_time
            }
        }


# 全局实例
_game_collector_instance: Optional[GameDataCollector] = None

async def get_game_data_collector() -> GameDataCollector:
    """获取比赛数据收集器实例"""
    global _game_collector_instance
    
    if _game_collector_instance is None:
        _game_collector_instance = GameDataCollector()
        await _game_collector_instance.initialize()
    
    return _game_collector_instance