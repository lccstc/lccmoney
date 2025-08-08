"""
球员表现统计数据模型 (ClickHouse)
存储时序性的球员表现数据，支持高效的分析查询
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid

try:
    from clickhouse_sqlalchemy import make_session, get_declarative_base, engines
    from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Boolean
    from sqlalchemy.dialects.clickhouse import UUID
    from sqlalchemy import MetaData
    
    # ClickHouse Base
    metadata = MetaData()
    ClickHouseBase = get_declarative_base(metadata=metadata)
    HAS_CLICKHOUSE = True
except ImportError:
    # 开发环境：如果没有ClickHouse依赖，使用SQLAlchemy基类
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Boolean
    
    ClickHouseBase = declarative_base()
    HAS_CLICKHOUSE = False
    
    # UUID字段的回退实现
    UUID = String


class GameStatus(Enum):
    """比赛状态枚举"""
    SCHEDULED = "scheduled"
    LIVE = "live"
    FINISHED = "finished"
    CANCELLED = "cancelled"
    POSTPONED = "postponed"


class PlayerPosition(Enum):
    """球员位置枚举"""
    GOALKEEPER = "GK"
    DEFENDER = "DEF"
    MIDFIELDER = "MID"
    FORWARD = "FWD"


@dataclass
class PerformanceFilters:
    """表现数据查询过滤条件"""
    player_slugs: Optional[List[str]] = None
    competition_slugs: Optional[List[str]] = None
    club_slugs: Optional[List[str]] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    min_score: Optional[float] = None
    max_score: Optional[float] = None
    positions: Optional[List[str]] = None
    game_status: Optional[GameStatus] = None
    limit: int = 100
    offset: int = 0


class PerformanceStats(ClickHouseBase):
    """
    球员表现统计表
    
    存储每场比赛的球员表现数据，支持：
    - 时间序列查询和分析
    - 按球员、俱乐部、联赛聚合
    - SO5评分趋势分析
    - 表现指标统计
    """
    __tablename__ = "performance_stats"
    
    # 主键和索引字段
    id = Column(UUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 球员信息
    player_sorare_id = Column(String(100), nullable=False)
    player_slug = Column(String(200), nullable=False)
    player_name = Column(String(200), nullable=False)
    player_position = Column(String(10))  # 该场比赛的位置
    
    # 俱乐部信息
    club_id = Column(String(100))
    club_name = Column(String(200))
    club_slug = Column(String(200))
    
    # 联赛信息
    competition_id = Column(String(100))
    competition_name = Column(String(200))
    competition_slug = Column(String(200))
    
    # 比赛信息
    game_id = Column(String(100), nullable=False)
    game_date = Column(DateTime, nullable=False)
    game_status = Column(String(20))  # scheduled, live, finished
    
    # 对手信息
    opponent_id = Column(String(100))
    opponent_name = Column(String(200))
    is_home_game = Column(Boolean, default=False)
    
    # === 核心表现数据 ===
    # SO5评分系统
    so5_score = Column(Float)  # 主要评分
    decisive_score = Column(Float)  # 决定性评分
    all_around_score = Column(Float)  # 全能评分
    
    # 基础统计
    minutes_played = Column(Integer, default=0)
    goals = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    yellow_cards = Column(Integer, default=0)
    red_cards = Column(Integer, default=0)
    
    # 守门员专用统计
    saves = Column(Integer)
    clean_sheet = Column(Boolean)
    goals_conceded = Column(Integer)
    
    # 后卫专用统计
    tackles = Column(Integer)
    interceptions = Column(Integer)
    clearances = Column(Integer)
    blocks = Column(Integer)
    
    # 中场专用统计
    passes_completed = Column(Integer)
    pass_accuracy = Column(Float)  # 传球成功率
    key_passes = Column(Integer)
    crosses = Column(Integer)
    
    # 前锋专用统计
    shots = Column(Integer)
    shots_on_target = Column(Integer)
    shot_accuracy = Column(Float)
    dribbles_successful = Column(Integer)
    
    # 比赛结果
    team_goals_for = Column(Integer)
    team_goals_against = Column(Integer)
    match_result = Column(String(10))  # W/D/L
    
    # === 高级统计 ===
    # 体能数据
    distance_covered = Column(Float)  # 公里
    sprints = Column(Integer)
    duels_won = Column(Integer)
    duels_total = Column(Integer)
    
    # 位置热点数据 (JSON格式存储)
    heatmap_data = Column(String(1000))  # JSON字符串
    
    # === 评级和排名 ===
    position_ranking = Column(Integer)  # 该位置球员中的排名
    overall_ranking = Column(Integer)   # 所有球员中的排名
    
    # 表现等级 (A+, A, B+, B, C+, C, D)
    performance_grade = Column(String(2))
    
    # === 风险因素 ===
    injury_risk = Column(Float)  # 伤病风险评分 0-100
    suspension_risk = Column(Float)  # 停赛风险评分 0-100
    form_trend = Column(Float)  # 状态趋势 -100到100
    
    # === 市场影响 ===
    pre_game_price = Column(Integer)  # 比赛前价格 (Wei)
    post_game_price = Column(Integer)  # 比赛后价格 (Wei)
    price_impact = Column(Float)  # 价格影响百分比
    
    # === 系统字段 ===
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)
    data_source = Column(String(50), default="sorare_api")  # 数据来源
    
    # 原始数据存储
    raw_sorare_data = Column(String(5000))  # JSON字符串
    
    def __repr__(self):
        return f"<PerformanceStats(player='{self.player_slug}', game='{self.game_id}', score={self.so5_score})>"
    
    @property
    def performance_summary(self) -> Dict[str, Any]:
        """获取表现摘要"""
        return {
            "so5_score": self.so5_score,
            "goals": self.goals,
            "assists": self.assists,
            "minutes_played": self.minutes_played,
            "match_result": self.match_result,
            "performance_grade": self.performance_grade,
            "ranking": self.position_ranking
        }
    
    @property
    def is_starter(self) -> bool:
        """是否首发"""
        return self.minutes_played is not None and self.minutes_played >= 45
    
    @property
    def is_substitute(self) -> bool:
        """是否替补出场"""
        return self.minutes_played is not None and 0 < self.minutes_played < 45
    
    @property
    def goals_involvement(self) -> int:
        """进球参与数 (进球+助攻)"""
        goals = self.goals or 0
        assists = self.assists or 0
        return goals + assists
    
    @property
    def disciplinary_points(self) -> int:
        """纪律扣分"""
        yellow = (self.yellow_cards or 0) * 1
        red = (self.red_cards or 0) * 3
        return yellow + red
    
    @classmethod
    def from_sorare_game_data(
        cls, 
        player_data: Dict[str, Any], 
        game_data: Dict[str, Any],
        performance_data: Optional[Dict[str, Any]] = None
    ) -> "PerformanceStats":
        """从Sorare比赛数据创建表现统计记录"""
        stats = cls()
        
        # 球员基础信息
        stats.player_sorare_id = player_data.get("id")
        stats.player_slug = player_data.get("slug")
        stats.player_name = player_data.get("displayName")
        stats.player_position = player_data.get("position")
        
        # 俱乐部信息
        active_club = player_data.get("activeClub", {})
        if active_club:
            stats.club_id = active_club.get("id")
            stats.club_name = active_club.get("name")
            stats.club_slug = active_club.get("slug")
        
        # 比赛基础信息
        stats.game_id = game_data.get("id")
        game_date = game_data.get("date")
        if game_date:
            try:
                stats.game_date = datetime.fromisoformat(game_date.replace("Z", "+00:00"))
            except:
                stats.game_date = datetime.now()
        
        stats.game_status = game_data.get("status", "finished")
        
        # 主客场信息
        home_team = game_data.get("homeTeam", {})
        away_team = game_data.get("awayTeam", {})
        
        if stats.club_name == home_team.get("name"):
            stats.is_home_game = True
            stats.opponent_id = away_team.get("id")
            stats.opponent_name = away_team.get("name")
        else:
            stats.is_home_game = False
            stats.opponent_id = home_team.get("id") 
            stats.opponent_name = home_team.get("name")
        
        # 比赛结果
        stats.team_goals_for = game_data.get("homeGoals") if stats.is_home_game else game_data.get("awayGoals")
        stats.team_goals_against = game_data.get("awayGoals") if stats.is_home_game else game_data.get("homeGoals")
        
        # 胜负关系
        if stats.team_goals_for is not None and stats.team_goals_against is not None:
            if stats.team_goals_for > stats.team_goals_against:
                stats.match_result = "W"
            elif stats.team_goals_for < stats.team_goals_against:
                stats.match_result = "L"
            else:
                stats.match_result = "D"
        
        # 表现数据 (如果有)
        if performance_data:
            stats.so5_score = performance_data.get("so5Score")
            stats.decisive_score = performance_data.get("decisiveScore")
            stats.all_around_score = performance_data.get("allAroundScore")
            
            stats.minutes_played = performance_data.get("minutesPlayed")
            stats.goals = performance_data.get("goals")
            stats.assists = performance_data.get("assists")
            stats.yellow_cards = performance_data.get("yellowCards")
            stats.red_cards = performance_data.get("redCards")
            
            # 位置特定统计
            if stats.player_position == "GK":
                stats.saves = performance_data.get("saves")
                stats.clean_sheet = performance_data.get("cleanSheet")
                stats.goals_conceded = performance_data.get("goalsConceded")
            
            elif stats.player_position in ["DEF", "CB", "RB", "LB"]:
                stats.tackles = performance_data.get("tackles")
                stats.interceptions = performance_data.get("interceptions")
                stats.clearances = performance_data.get("clearances")
                stats.blocks = performance_data.get("blocks")
            
            elif stats.player_position in ["MID", "CDM", "CM", "CAM"]:
                stats.passes_completed = performance_data.get("passesCompleted")
                stats.pass_accuracy = performance_data.get("passAccuracy")
                stats.key_passes = performance_data.get("keyPasses")
                stats.crosses = performance_data.get("crosses")
            
            elif stats.player_position in ["FWD", "ST", "CF", "RW", "LW"]:
                stats.shots = performance_data.get("shots")
                stats.shots_on_target = performance_data.get("shotsOnTarget")
                stats.dribbles_successful = performance_data.get("dribblesSuccessful")
                
                # 计算射门精度
                if stats.shots and stats.shots > 0:
                    stats.shot_accuracy = (stats.shots_on_target or 0) / stats.shots * 100
            
            # 通用高级统计
            stats.distance_covered = performance_data.get("distanceCovered")
            stats.sprints = performance_data.get("sprints")
            stats.duels_won = performance_data.get("duelsWon")
            stats.duels_total = performance_data.get("duelsTotal")
        
        # 存储原始数据
        combined_data = {
            "player": player_data,
            "game": game_data,
            "performance": performance_data
        }
        stats.raw_sorare_data = str(combined_data)[:5000]  # 限制长度
        
        return stats
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "id": str(self.id),
            "player_slug": self.player_slug,
            "player_name": self.player_name,
            "player_position": self.player_position,
            "club_name": self.club_name,
            "competition_name": self.competition_name,
            "game_date": self.game_date.isoformat() if self.game_date else None,
            "opponent_name": self.opponent_name,
            "is_home_game": self.is_home_game,
            
            # 表现数据
            "so5_score": self.so5_score,
            "goals": self.goals,
            "assists": self.assists,
            "minutes_played": self.minutes_played,
            "match_result": self.match_result,
            "performance_grade": self.performance_grade,
            
            # 扩展统计
            "goals_involvement": self.goals_involvement,
            "disciplinary_points": self.disciplinary_points,
            "is_starter": self.is_starter,
            
            # 价格影响
            "pre_game_price": self.pre_game_price,
            "post_game_price": self.post_game_price,
            "price_impact": self.price_impact,
            
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class PlayerSeasonStats(ClickHouseBase):
    """
    球员赛季统计聚合表
    
    用于快速查询球员整个赛季的统计数据
    """
    __tablename__ = "player_season_stats"
    
    # 主键
    id = Column(UUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 球员和赛季信息
    player_sorare_id = Column(String(100), nullable=False)
    player_slug = Column(String(200), nullable=False)
    player_name = Column(String(200), nullable=False)
    
    season_year = Column(Integer, nullable=False)  # 2024, 2025等
    competition_id = Column(String(100))
    competition_name = Column(String(200))
    
    # 聚合统计
    games_played = Column(Integer, default=0)
    games_started = Column(Integer, default=0)
    minutes_played_total = Column(Integer, default=0)
    
    # 进攻数据
    goals_total = Column(Integer, default=0)
    assists_total = Column(Integer, default=0)
    goals_per_game = Column(Float, default=0.0)
    assists_per_game = Column(Float, default=0.0)
    
    # SO5评分
    average_so5_score = Column(Float)
    highest_so5_score = Column(Float)
    lowest_so5_score = Column(Float)
    score_consistency = Column(Float)  # 评分一致性 (标准差)
    
    # 纪律记录
    yellow_cards_total = Column(Integer, default=0)
    red_cards_total = Column(Integer, default=0)
    
    # 比赛结果
    wins = Column(Integer, default=0)
    draws = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)
    
    # 表现等级分布
    grade_a_plus = Column(Integer, default=0)
    grade_a = Column(Integer, default=0)
    grade_b_plus = Column(Integer, default=0)
    grade_b = Column(Integer, default=0)
    grade_c_plus = Column(Integer, default=0)
    grade_c = Column(Integer, default=0)
    grade_d = Column(Integer, default=0)
    
    # 价格影响统计
    average_price_impact = Column(Float)
    max_positive_impact = Column(Float)
    max_negative_impact = Column(Float)
    
    # 系统字段
    last_updated = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<PlayerSeasonStats(player='{self.player_slug}', season={self.season_year}, games={self.games_played})>"
    
    @property
    def average_minutes_per_game(self) -> float:
        """每场比赛平均出场时间"""
        if self.games_played == 0:
            return 0.0
        return self.minutes_played_total / self.games_played
    
    @property
    def goals_per_90min(self) -> float:
        """每90分钟进球数"""
        if self.minutes_played_total == 0:
            return 0.0
        return (self.goals_total * 90) / self.minutes_played_total
    
    @property
    def assists_per_90min(self) -> float:
        """每90分钟助攻数"""
        if self.minutes_played_total == 0:
            return 0.0
        return (self.assists_total * 90) / self.minutes_played_total


# 辅助查询函数

async def get_player_recent_performances(
    player_slug: str,
    days: int = 30,
    limit: int = 10
) -> List[PerformanceStats]:
    """获取球员最近的表现数据"""
    # 这里应该是ClickHouse查询实现
    # 暂时返回空列表作为占位符
    return []


async def calculate_player_form_trend(
    player_slug: str,
    games: int = 5
) -> float:
    """计算球员状态趋势"""
    # 基于最近几场比赛的SO5评分计算趋势
    # 返回-100到100的趋势分数
    return 0.0


async def get_competition_top_performers(
    competition_slug: str,
    position: Optional[str] = None,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """获取联赛表现最佳球员"""
    return []


async def analyze_price_performance_correlation(
    player_slug: str,
    days: int = 90
) -> Dict[str, float]:
    """分析价格与表现的相关性"""
    return {
        "correlation_coefficient": 0.0,
        "r_squared": 0.0,
        "sample_size": 0
    }