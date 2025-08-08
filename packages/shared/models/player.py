"""
球员数据模型
基于PostgreSQL的球员数据结构定义，支持完整的球员信息存储
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import uuid

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class Position(Enum):
    """球员位置枚举"""
    GOALKEEPER = "GK"
    DEFENDER = "DEF"
    MIDFIELDER = "MID"  
    FORWARD = "FWD"
    
    # 详细位置
    CENTER_BACK = "CB"
    RIGHT_BACK = "RB"
    LEFT_BACK = "LB"
    RIGHT_WING_BACK = "RWB"
    LEFT_WING_BACK = "LWB"
    
    DEFENSIVE_MIDFIELDER = "CDM"
    CENTRAL_MIDFIELDER = "CM"
    ATTACKING_MIDFIELDER = "CAM"
    RIGHT_MIDFIELDER = "RM"
    LEFT_MIDFIELDER = "LM"
    
    CENTER_FORWARD = "CF"
    STRIKER = "ST"
    RIGHT_WINGER = "RW"
    LEFT_WINGER = "LW"


class ContractType(Enum):
    """合同类型枚举"""
    PERMANENT = "permanent"
    LOAN = "loan"
    FREE_AGENT = "free_agent"
    YOUTH = "youth"


class Rarity(Enum):
    """卡片稀有度枚举"""
    COMMON = "COMMON"
    LIMITED = "LIMITED" 
    RARE = "RARE"
    SUPER_RARE = "SUPER_RARE"
    UNIQUE = "UNIQUE"


@dataclass
class PlayerSearchFilters:
    """球员搜索过滤条件"""
    u23_eligible: Optional[bool] = None
    positions: Optional[List[Position]] = None
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    min_score: Optional[float] = None
    max_score: Optional[float] = None
    competition_slugs: Optional[List[str]] = None
    club_slugs: Optional[List[str]] = None
    min_price: Optional[int] = None
    max_price: Optional[int] = None
    has_active_injuries: Optional[bool] = None
    contract_ending_soon: Optional[bool] = None  # 合同6个月内到期
    limit: int = 50
    offset: int = 0


class Player(Base):
    """
    球员数据模型
    
    存储从Sorare API获取的完整球员信息，包括：
    - 基础身份信息
    - U23状态和年龄
    - 俱乐部和合同信息
    - 位置和技术特征
    - 统计和表现数据
    - 价格和市场数据
    - 伤病和停赛状态
    - 媒体资源
    """
    __tablename__ = "players"
    
    # 主键和唯一标识
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sorare_id = Column(String(100), unique=True, nullable=False, index=True)  # Sorare官方ID
    slug = Column(String(200), unique=True, nullable=False, index=True)
    
    # === 基础身份信息 ===
    display_name = Column(String(200), nullable=False, index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    abbreviated_name = Column(String(50))
    match_name = Column(String(100))
    
    # === U23关键字段 (FR3核心) ===
    u23_eligible = Column(Boolean, default=False, index=True)
    u23_eligible_until = Column(Date, index=True)
    age = Column(Integer, index=True)
    birth_date = Column(Date)
    birth_day = Column(Integer)  # 生日（一年中的第几天）
    
    # === 位置与技术特征 ===
    primary_position = Column(String(10), index=True)  # 主位置
    any_positions = Column(JSON)  # 所有可踢位置列表
    card_positions = Column(JSON)  # 卡片位置列表
    best_foot = Column(String(10))  # L/R/Both
    height = Column(Integer)  # 厘米
    weight = Column(Integer)  # 公斤
    shirt_number = Column(Integer)
    
    # === 国籍与地理信息 ===
    country_name = Column(String(100), index=True)
    country_code = Column(String(3), index=True)
    country_flag_url = Column(Text)
    
    # === 俱乐部信息 ===
    active_club_id = Column(String(100), index=True)
    active_club_name = Column(String(200), index=True)
    active_club_display_name = Column(String(200))
    active_club_slug = Column(String(200))
    active_club_country = Column(String(100))
    
    # === 合同信息 ===
    membership_start_date = Column(Date)
    membership_end_date = Column(Date, index=True)  # 用于合同到期查询
    contract_type = Column(String(20))
    
    # 租借信息
    is_on_loan = Column(Boolean, default=False)
    loan_parent_club = Column(String(200))
    loan_end_date = Column(Date)
    
    # === 统计与表现数据 ===
    appearances = Column(Integer, default=0, index=True)
    season_appearances = Column(Integer, default=0)
    average_score = Column(Float, index=True)  # SO5平均分
    last_fifteen_so5_appearances = Column(Integer, default=0)
    last_five_so5_appearances = Column(Integer, default=0)
    last_ten_so5_appearances = Column(Integer, default=0)
    last_forty_so5_appearances = Column(Integer, default=0)
    
    # === 价格与市场数据 (存储最新价格) ===
    limited_price = Column(Integer)  # LIMITED稀有度价格 (Wei)
    rare_price = Column(Integer)     # RARE稀有度价格
    super_rare_price = Column(Integer)  # SUPER_RARE稀有度价格
    unique_price = Column(Integer)   # UNIQUE稀有度价格
    
    # 价格更新时间
    price_updated_at = Column(DateTime, default=func.now())
    
    # === 状态标识 ===
    is_active = Column(Boolean, default=True, index=True)
    has_active_injuries = Column(Boolean, default=False, index=True)
    has_active_suspensions = Column(Boolean, default=False, index=True)
    
    # 伤病和停赛信息 (JSON格式存储详细信息)
    active_injuries = Column(JSON)  # 当前伤病列表
    active_suspensions = Column(JSON)  # 当前停赛列表
    
    # === 媒体资源 ===
    avatar_picture_url = Column(Text)
    full_picture_url = Column(Text)
    squared_picture_url = Column(Text)
    
    # === 系统字段 ===
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_synced_at = Column(DateTime, default=func.now(), index=True)  # 最后同步时间
    
    # === 运动项目 ===
    sport = Column(String(20), default="FOOTBALL")
    
    # === 额外信息 ===
    opta_id = Column(String(50), index=True)  # OPTA数据ID
    national_team = Column(String(200))
    subscriptions_count = Column(Integer, default=0)
    
    # 存储原始Sorare数据的JSON字段（用于调试和扩展）
    raw_sorare_data = Column(JSON)
    
    # 索引提示
    __table_args__ = (
        # 复合索引用于常见查询性能优化
        # Index('idx_u23_score', 'u23_eligible', 'average_score'),
        # Index('idx_club_position', 'active_club_id', 'primary_position'), 
        # Index('idx_age_position', 'age', 'primary_position'),
        # Index('idx_price_updated', 'price_updated_at', 'is_active'),
        # Index('idx_active_u23', 'is_active', 'u23_eligible'),
        # Index('idx_contract_risk', 'membership_end_date', 'is_active'),
        {"comment": "Player model optimized for Sorare trading analysis"}
    )
    
    def __repr__(self):
        return f"<Player(sorare_id='{self.sorare_id}', display_name='{self.display_name}', club='{self.active_club_name}')>"
    
    @property
    def full_name(self) -> str:
        """获取球员全名"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.display_name
    
    @property
    def is_u23_eligible(self) -> bool:
        """检查是否符合U23条件"""
        if not self.u23_eligible:
            return False
        
        if self.u23_eligible_until:
            return date.today() <= self.u23_eligible_until
        
        return self.age is not None and self.age <= 23
    
    @property
    def contract_expires_soon(self) -> bool:
        """检查合同是否即将到期（6个月内）"""
        if not self.membership_end_date:
            return False
        
        from datetime import timedelta
        six_months_later = date.today() + timedelta(days=180)
        return self.membership_end_date <= six_months_later
    
    @property
    def positions_list(self) -> List[str]:
        """获取位置列表"""
        if isinstance(self.any_positions, list):
            return self.any_positions
        elif isinstance(self.any_positions, str):
            return [self.any_positions]
        elif self.primary_position:
            return [self.primary_position]
        return []
    
    @property
    def latest_price(self) -> Optional[int]:
        """获取最新价格（优先LIMITED）"""
        prices = [
            self.limited_price,
            self.rare_price, 
            self.super_rare_price,
            self.unique_price
        ]
        
        for price in prices:
            if price is not None and price > 0:
                return price
        
        return None
    
    @property
    def risk_score(self) -> float:
        """计算风险评分 (0-100, 越高风险越大)"""
        risk = 0.0
        
        # 年龄风险
        if self.age:
            if self.age > 35:
                risk += 30
            elif self.age > 30:
                risk += 15
            elif self.age < 18:
                risk += 10
        
        # 伤病风险
        if self.has_active_injuries:
            risk += 25
        
        # 停赛风险
        if self.has_active_suspensions:
            risk += 20
        
        # 合同风险
        if self.contract_expires_soon:
            risk += 15
        
        # 出场次数风险（缺乏比赛时间）
        if self.season_appearances is not None:
            if self.season_appearances == 0:
                risk += 20
            elif self.season_appearances < 5:
                risk += 10
        
        return min(risk, 100.0)  # 最大100分
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "id": str(self.id),
            "sorare_id": self.sorare_id,
            "slug": self.slug,
            "display_name": self.display_name,
            "full_name": self.full_name,
            "age": self.age,
            "u23_eligible": self.u23_eligible,
            "positions": self.positions_list,
            "primary_position": self.primary_position,
            "active_club_name": self.active_club_name,
            "country_name": self.country_name,
            "average_score": self.average_score,
            "appearances": self.appearances,
            "latest_price": self.latest_price,
            "has_active_injuries": self.has_active_injuries,
            "has_active_suspensions": self.has_active_suspensions,
            "risk_score": self.risk_score,
            "contract_expires_soon": self.contract_expires_soon,
            "avatar_picture_url": self.avatar_picture_url,
            "last_synced_at": self.last_synced_at.isoformat() if self.last_synced_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_sorare_data(cls, sorare_data: Dict[str, Any]) -> "Player":
        """从Sorare GraphQL响应数据创建Player实例"""
        if not sorare_data:
            raise ValueError("Sorare data cannot be None or empty")
        
        # 验证必需字段
        required_fields = ["id", "slug", "displayName"]
        for field in required_fields:
            if not sorare_data.get(field):
                raise ValueError(f"Missing required field: {field}")
        
        player = cls()
        
        # 基础字段映射
        player.sorare_id = sorare_data.get("id")
        player.slug = sorare_data.get("slug")
        player.display_name = sorare_data.get("displayName")
        player.first_name = sorare_data.get("firstName")
        player.last_name = sorare_data.get("lastName")
        player.abbreviated_name = sorare_data.get("abbreviatedName")
        player.match_name = sorare_data.get("matchName")
        
        # U23和年龄信息
        player.u23_eligible = sorare_data.get("u23Eligible", False)
        u23_until = sorare_data.get("u23EligibleUntil")
        if u23_until:
            try:
                player.u23_eligible_until = datetime.fromisoformat(u23_until.replace("Z", "+00:00")).date()
            except:
                pass
        
        player.age = sorare_data.get("age")
        birth_date = sorare_data.get("birthDate")
        if birth_date:
            try:
                player.birth_date = datetime.fromisoformat(birth_date).date()
            except:
                pass
        
        player.birth_day = sorare_data.get("birthDay")
        
        # 位置信息
        player.primary_position = sorare_data.get("position")
        player.any_positions = sorare_data.get("anyPositions")
        player.card_positions = sorare_data.get("cardPositions")
        
        # 技术特征
        player.best_foot = sorare_data.get("bestFoot")
        player.height = sorare_data.get("height")
        player.weight = sorare_data.get("weight")
        player.shirt_number = sorare_data.get("shirtNumber")
        
        # 国籍信息
        country = sorare_data.get("country", {})
        if country:
            player.country_name = country.get("name")
            player.country_code = country.get("code")
            player.country_flag_url = country.get("flagUrl")
        
        # 俱乐部信息
        active_club = sorare_data.get("activeClub", {})
        if active_club:
            player.active_club_id = active_club.get("id")
            player.active_club_name = active_club.get("name")
            player.active_club_display_name = active_club.get("displayName")
            player.active_club_slug = active_club.get("slug")
            
            club_country = active_club.get("country", {})
            if club_country:
                player.active_club_country = club_country.get("name")
        
        # 合同信息
        membership = sorare_data.get("activeClubMembership", {})
        if membership:
            start_date = membership.get("startDate")
            if start_date:
                try:
                    player.membership_start_date = datetime.fromisoformat(start_date).date()
                except:
                    pass
            
            end_date = membership.get("endDate")
            if end_date:
                try:
                    player.membership_end_date = datetime.fromisoformat(end_date).date()
                except:
                    pass
            
            player.contract_type = membership.get("contractType")
            
            # 租借信息
            loan_details = membership.get("loanDetails")
            if loan_details:
                player.is_on_loan = True
                parent_club = loan_details.get("parentClub", {})
                if parent_club:
                    player.loan_parent_club = parent_club.get("name")
                
                loan_end = loan_details.get("endDate")
                if loan_end:
                    try:
                        player.loan_end_date = datetime.fromisoformat(loan_end).date()
                    except:
                        pass
        
        # 统计数据
        player.appearances = sorare_data.get("appearances", 0)
        player.season_appearances = sorare_data.get("seasonAppearances", 0)
        player.average_score = sorare_data.get("averageScore")
        player.last_fifteen_so5_appearances = sorare_data.get("lastFifteenSo5Appearances", 0)
        player.last_five_so5_appearances = sorare_data.get("lastFiveSo5Appearances", 0)
        player.last_ten_so5_appearances = sorare_data.get("lastTenSo5Appearances", 0)
        player.last_forty_so5_appearances = sorare_data.get("lastFortySo5Appearances", 0)
        
        # 价格信息
        player.limited_price = sorare_data.get("cardPrice")  # 默认LIMITED价格
        
        # 伤病和停赛状态
        injuries = sorare_data.get("activeInjuries", [])
        player.has_active_injuries = len(injuries) > 0
        player.active_injuries = injuries
        
        suspensions = sorare_data.get("activeSuspensions", [])
        player.has_active_suspensions = len(suspensions) > 0
        player.active_suspensions = suspensions
        
        # 媒体资源
        player.avatar_picture_url = sorare_data.get("avatarPictureUrl")
        player.full_picture_url = sorare_data.get("fullPictureUrl")
        player.squared_picture_url = sorare_data.get("squaredPictureUrl")
        
        # 其他信息
        player.is_active = sorare_data.get("isActive", True)
        player.opta_id = sorare_data.get("optaId")
        player.sport = sorare_data.get("sport", "FOOTBALL")
        player.subscriptions_count = sorare_data.get("subscriptionsCount", 0)
        
        # 国家队信息
        national_team = sorare_data.get("activeNationalTeam")
        if national_team:
            player.national_team = national_team.get("name")
        
        # 存储原始数据用于调试
        player.raw_sorare_data = sorare_data
        player.last_synced_at = datetime.now()
        
        return player