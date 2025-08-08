"""
转会监控服务
监控球员合同状态、转会新闻和风险评估
"""

import asyncio
import logging
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum

from ..services.sorare_client import SorareClient, get_sorare_client
from ..services.cache_service import CacheService, get_cache_service
from ..models.player import Player
from ..utils.validators import PlayerDataValidator
from ..config.sorare_config import get_config


class TransferRiskLevel(Enum):
    """转会风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ContractStatus(Enum):
    """合同状态"""
    ACTIVE = "active"
    EXPIRING_SOON = "expiring_soon"  # 6个月内到期
    EXPIRED = "expired"
    UNKNOWN = "unknown"


@dataclass
class TransferRisk:
    """转会风险评估"""
    player_slug: str
    risk_level: TransferRiskLevel
    risk_score: float  # 0-100
    risk_factors: List[str]
    contract_expires: Optional[date] = None
    injury_status: Optional[str] = None
    club_financial_status: Optional[str] = None
    recent_news_sentiment: Optional[str] = None
    
    @property
    def is_high_risk(self) -> bool:
        """是否高风险"""
        return self.risk_level in [TransferRiskLevel.HIGH, TransferRiskLevel.CRITICAL]
    
    @property
    def days_to_contract_expiry(self) -> Optional[int]:
        """合同到期天数"""
        if not self.contract_expires:
            return None
        return (self.contract_expires - date.today()).days


@dataclass
class TransferNews:
    """转会新闻"""
    id: str
    player_slug: str
    headline: str
    summary: str
    source: str
    published_at: datetime
    sentiment: str  # positive, negative, neutral
    reliability_score: float  # 0-100
    mentioned_clubs: List[str]
    transfer_probability: Optional[float] = None  # 0-100
    
    def is_recent(self, hours: int = 24) -> bool:
        """是否为最近的新闻"""
        return (datetime.now() - self.published_at).total_seconds() < hours * 3600
    
    @property
    def is_reliable(self) -> bool:
        """是否可靠"""
        return self.reliability_score >= 70.0


@dataclass
class MembershipAnalysis:
    """会员合同分析"""
    player_slug: str
    current_club: str
    contract_start: Optional[date] = None
    contract_end: Optional[date] = None
    contract_type: Optional[str] = None
    is_loan: bool = False
    loan_parent_club: Optional[str] = None
    transfer_history: List[Dict[str, Any]] = None
    
    @property
    def contract_status(self) -> ContractStatus:
        """合同状态"""
        if not self.contract_end:
            return ContractStatus.UNKNOWN
        
        days_left = (self.contract_end - date.today()).days
        
        if days_left < 0:
            return ContractStatus.EXPIRED
        elif days_left <= 180:  # 6个月内
            return ContractStatus.EXPIRING_SOON
        else:
            return ContractStatus.ACTIVE
    
    @property
    def is_free_agent_soon(self) -> bool:
        """是否即将成为自由球员"""
        return self.contract_status in [ContractStatus.EXPIRING_SOON, ContractStatus.EXPIRED]


class TransferMonitor:
    """
    转会监控器
    
    功能：
    - 监控球员合同状态
    - 评估转会风险
    - 收集转会新闻和传言
    - 生成风险预警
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
        
        # 监控配置
        self.monitoring_interval = 7200  # 2小时检查一次
        self.risk_threshold_days = 180   # 合同6个月内到期算高风险
        
        # 监控状态
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # 风险评估权重
        self.risk_weights = {
            "contract_expiry": 0.4,
            "injury_status": 0.25,
            "news_sentiment": 0.2,
            "club_financial": 0.15
        }
    
    async def initialize(self):
        """初始化监控服务"""
        if self.cache is None:
            self.cache = await get_cache_service()
        
        self.logger.info("Transfer monitor initialized")
    
    async def start_monitoring(self):
        """开始自动监控"""
        if self.monitoring_active:
            self.logger.warning("Transfer monitoring is already active")
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        self.logger.info("Started automatic transfer monitoring")
    
    async def stop_monitoring(self):
        """停止监控"""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
            self.monitoring_task = None
        
        self.logger.info("Transfer monitoring stopped")
    
    async def _monitoring_loop(self):
        """监控循环"""
        self.logger.info(f"Transfer monitoring loop started (interval: {self.monitoring_interval}s)")
        
        while self.monitoring_active:
            try:
                start_time = datetime.now()
                
                # 检查合同状态
                await self.check_contract_status()
                
                # 收集转会新闻
                await self.collect_transfer_news()
                
                # 评估转会风险
                await self.assess_transfer_risks()
                
                processing_time = (datetime.now() - start_time).total_seconds()
                self.logger.info(f"Transfer monitoring cycle completed in {processing_time:.2f}s")
                
                # 等待下次检查
                await asyncio.sleep(max(0, self.monitoring_interval - processing_time))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in transfer monitoring loop: {str(e)}", exc_info=True)
                await asyncio.sleep(300)  # 错误时等待5分钟
        
        self.logger.info("Transfer monitoring loop ended")
    
    async def get_player_membership_details(self, player_slug: str) -> Optional[MembershipAnalysis]:
        """获取球员合同详情"""
        cache_key = f"membership:{player_slug}"
        
        # 尝试从缓存获取
        cached_data = await self.cache.get("player_data", cache_key)
        if cached_data:
            return MembershipAnalysis(**cached_data)
        
        try:
            # 查询球员合同信息
            response = await self.client.query(
                query=self._get_membership_query(),
                variables={"slug": player_slug},
                operation_name="GetPlayerMembership"
            )
            
            if not response.is_success:
                self.logger.error(f"Failed to fetch membership for {player_slug}: {response.error_messages}")
                return None
            
            player_data = response.data.get("player")
            if not player_data:
                return None
            
            # 解析合同信息
            membership = self._parse_membership_data(player_data, player_slug)
            
            # 缓存结果
            if membership:
                await self.cache.set(
                    "player_data", 
                    cache_key, 
                    value=membership.__dict__,
                    ttl=3600  # 1小时缓存
                )
            
            return membership
            
        except Exception as e:
            self.logger.error(f"Error getting membership details for {player_slug}: {str(e)}")
            return None
    
    def _parse_membership_data(self, player_data: Dict[str, Any], player_slug: str) -> MembershipAnalysis:
        """解析合同数据"""
        active_club = player_data.get("activeClub", {})
        active_membership = player_data.get("activeClubMembership", {})
        
        membership = MembershipAnalysis(
            player_slug=player_slug,
            current_club=active_club.get("name", "Unknown")
        )
        
        # 合同日期
        if active_membership.get("startDate"):
            try:
                membership.contract_start = datetime.fromisoformat(
                    active_membership["startDate"].replace("Z", "+00:00")
                ).date()
            except:
                pass
        
        if active_membership.get("endDate"):
            try:
                membership.contract_end = datetime.fromisoformat(
                    active_membership["endDate"].replace("Z", "+00:00")
                ).date()
            except:
                pass
        
        # 合同类型
        membership.contract_type = active_membership.get("contractType")
        
        # 租借信息
        loan_details = active_membership.get("loanDetails")
        if loan_details:
            membership.is_loan = True
            parent_club = loan_details.get("parentClub", {})
            membership.loan_parent_club = parent_club.get("name")
        
        # 转会历史
        memberships = player_data.get("memberships", [])
        membership.transfer_history = []
        
        for hist_membership in memberships:
            club = hist_membership.get("club", {})
            transfer_record = {
                "club": club.get("name"),
                "start_date": hist_membership.get("startDate"),
                "end_date": hist_membership.get("endDate"),
                "contract_type": hist_membership.get("contractType"),
                "transfer_fee": hist_membership.get("transferFee")
            }
            membership.transfer_history.append(transfer_record)
        
        return membership
    
    async def assess_transfer_risk(self, player_slug: str) -> TransferRisk:
        """评估单个球员的转会风险"""
        # 获取合同信息
        membership = await self.get_player_membership_details(player_slug)
        if not membership:
            return TransferRisk(
                player_slug=player_slug,
                risk_level=TransferRiskLevel.MEDIUM,
                risk_score=50.0,
                risk_factors=["合同信息不可用"]
            )
        
        risk_factors = []
        risk_score = 0.0
        
        # 1. 合同到期风险 (权重40%)
        contract_risk = 0.0
        if membership.contract_end:
            days_left = (membership.contract_end - date.today()).days
            if days_left < 0:
                contract_risk = 100.0
                risk_factors.append("合同已到期")
            elif days_left <= 90:  # 3个月内
                contract_risk = 90.0
                risk_factors.append(f"合同{days_left}天后到期")
            elif days_left <= 180:  # 6个月内
                contract_risk = 60.0
                risk_factors.append(f"合同{days_left}天后到期")
            elif days_left <= 365:  # 1年内
                contract_risk = 30.0
                risk_factors.append("合同1年内到期")
        else:
            contract_risk = 40.0  # 未知合同信息
            risk_factors.append("合同信息未知")
        
        risk_score += contract_risk * self.risk_weights["contract_expiry"]
        
        # 2. 伤病状态风险 (权重25%)
        injury_risk = await self._assess_injury_risk(player_slug)
        if injury_risk > 20:
            risk_factors.append("存在伤病风险")
        risk_score += injury_risk * self.risk_weights["injury_status"]
        
        # 3. 新闻情绪风险 (权重20%) 
        news_risk = await self._assess_news_sentiment_risk(player_slug)
        if news_risk > 30:
            risk_factors.append("转会传言频繁")
        risk_score += news_risk * self.risk_weights["news_sentiment"]
        
        # 4. 俱乐部财务风险 (权重15%)
        financial_risk = await self._assess_club_financial_risk(membership.current_club)
        if financial_risk > 40:
            risk_factors.append("俱乐部财务状况堪忧")
        risk_score += financial_risk * self.risk_weights["club_financial"]
        
        # 确定风险等级
        if risk_score >= 80:
            risk_level = TransferRiskLevel.CRITICAL
        elif risk_score >= 60:
            risk_level = TransferRiskLevel.HIGH
        elif risk_score >= 40:
            risk_level = TransferRiskLevel.MEDIUM
        else:
            risk_level = TransferRiskLevel.LOW
        
        return TransferRisk(
            player_slug=player_slug,
            risk_level=risk_level,
            risk_score=risk_score,
            risk_factors=risk_factors,
            contract_expires=membership.contract_end,
            injury_status=await self._get_injury_status(player_slug),
            club_financial_status=await self._get_club_financial_status(membership.current_club),
            recent_news_sentiment=await self._get_news_sentiment(player_slug)
        )
    
    async def _assess_injury_risk(self, player_slug: str) -> float:
        """评估伤病风险"""
        try:
            # 查询球员伤病信息
            response = await self.client.query(
                query=self._get_injury_query(),
                variables={"slug": player_slug},
                operation_name="GetPlayerInjuries"
            )
            
            if not response.is_success:
                return 20.0  # 默认低风险
            
            player_data = response.data.get("player", {})
            active_injuries = player_data.get("activeInjuries", [])
            
            if not active_injuries:
                return 10.0  # 无伤病
            
            # 根据伤病数量和严重程度评估风险
            risk = len(active_injuries) * 25.0  # 每个伤病25分
            return min(risk, 100.0)
            
        except Exception as e:
            self.logger.error(f"Error assessing injury risk for {player_slug}: {str(e)}")
            return 20.0
    
    async def _assess_news_sentiment_risk(self, player_slug: str) -> float:
        """评估新闻情绪风险"""
        # 这里应该集成新闻数据源
        # 由于没有实际新闻API，返回模拟值
        return 25.0
    
    async def _assess_club_financial_risk(self, club_name: str) -> float:
        """评估俱乐部财务风险"""
        # 这里应该集成俱乐部财务数据
        # 由于没有实际数据源，返回模拟值
        return 20.0
    
    async def _get_injury_status(self, player_slug: str) -> str:
        """获取伤病状态"""
        return "健康"  # 模拟值
    
    async def _get_club_financial_status(self, club_name: str) -> str:
        """获取俱乐部财务状况"""
        return "稳定"  # 模拟值
    
    async def _get_news_sentiment(self, player_slug: str) -> str:
        """获取新闻情绪"""
        return "中性"  # 模拟值
    
    async def check_contract_status(self):
        """检查合同状态"""
        # 这里应该查询需要监控的球员列表
        monitored_players = ["messi", "ronaldo", "mbappe"]  # 示例
        
        for player_slug in monitored_players:
            try:
                membership = await self.get_player_membership_details(player_slug)
                if membership and membership.is_free_agent_soon:
                    self.logger.warning(f"Player {player_slug} contract expires soon: {membership.contract_end}")
                    
                    # 发送预警通知（这里应该集成通知系统）
                    await self._send_contract_alert(player_slug, membership)
                    
            except Exception as e:
                self.logger.error(f"Error checking contract for {player_slug}: {str(e)}")
    
    async def collect_transfer_news(self):
        """收集转会新闻"""
        # 这里应该集成新闻数据源
        # 由于没有实际新闻API，这里只记录日志
        self.logger.debug("Collecting transfer news...")
    
    async def assess_transfer_risks(self):
        """评估转会风险"""
        # 这里应该对所有监控球员进行风险评估
        self.logger.debug("Assessing transfer risks...")
    
    async def _send_contract_alert(self, player_slug: str, membership: MembershipAnalysis):
        """发送合同预警"""
        # 这里应该集成通知系统 (email, webhook等)
        self.logger.info(f"Contract alert: {player_slug} at {membership.current_club}")
    
    def _get_membership_query(self) -> str:
        """获取会员合同查询"""
        return """
        query GetPlayerMembership($slug: String!) {
          player(slug: $slug) {
            id
            slug
            displayName
            
            # 当前俱乐部
            activeClub {
              id
              name
              displayName
              slug
              country {
                name
                code
              }
            }
            
            # 当前合同
            activeClubMembership {
              id
              startDate
              endDate
              contractType
              
              # 租借详情
              loanDetails {
                id
                startDate
                endDate
                loanType
                parentClub {
                  id
                  name
                  displayName
                }
                destinationClub {
                  id
                  name
                  displayName
                }
              }
              
              # 转会费信息
              transferFee {
                amount
                currency
              }
            }
            
            # 完整合同历史
            memberships {
              id
              startDate
              endDate
              contractType
              
              club {
                id
                name
                displayName
                slug
              }
              
              # 转会详情
              transferFee {
                amount
                currency
              }
              loanDetails {
                startDate
                endDate
                parentClub {
                  name
                }
              }
            }
          }
        }
        """
    
    def _get_injury_query(self) -> str:
        """获取伤病信息查询"""
        return """
        query GetPlayerInjuries($slug: String!) {
          player(slug: $slug) {
            id
            slug
            displayName
            
            # 当前伤病
            activeInjuries {
              id
              startDate
              endDate
              injuryType
              severity
            }
            
            # 伤病历史
            injuries {
              id
              startDate
              endDate
              injuryType
            }
            
            # 停赛信息
            activeSuspensions {
              id
              startDate
              endDate
              reason
            }
          }
        }
        """


# 全局实例
_transfer_monitor_instance: Optional[TransferMonitor] = None

async def get_transfer_monitor() -> TransferMonitor:
    """获取转会监控器实例"""
    global _transfer_monitor_instance
    
    if _transfer_monitor_instance is None:
        _transfer_monitor_instance = TransferMonitor()
        await _transfer_monitor_instance.initialize()
    
    return _transfer_monitor_instance