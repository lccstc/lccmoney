"""
实时价格监控服务
实现价格异动检测、预警机制和历史数据存储
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
import statistics

from ..services.sorare_client import SorareClient, get_sorare_client
from ..services.cache_service import CacheService, get_cache_service
from ..config.sorare_config import get_config


class PriceChangeType(Enum):
    """价格变动类型"""
    INCREASE = "increase"
    DECREASE = "decrease"
    STABLE = "stable"


class AlertSeverity(Enum):
    """预警严重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PriceData:
    """价格数据结构"""
    player_slug: str
    rarity: str
    current_price: int  # Wei
    previous_price: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.now)
    currency: str = "ETH"
    
    @property
    def price_change(self) -> Optional[int]:
        """价格变化量"""
        if self.previous_price is None:
            return None
        return self.current_price - self.previous_price
    
    @property
    def price_change_percent(self) -> Optional[float]:
        """价格变化百分比"""
        if self.previous_price is None or self.previous_price == 0:
            return None
        return (self.current_price - self.previous_price) / self.previous_price * 100
    
    @property
    def change_type(self) -> PriceChangeType:
        """变动类型"""
        change = self.price_change_percent
        if change is None or abs(change) < 1.0:  # 1%以内视为稳定
            return PriceChangeType.STABLE
        elif change > 0:
            return PriceChangeType.INCREASE
        else:
            return PriceChangeType.DECREASE


@dataclass
class PriceAlert:
    """价格预警"""
    player_slug: str
    player_name: str
    rarity: str
    alert_type: str
    severity: AlertSeverity
    message: str
    current_price: int
    previous_price: Optional[int]
    change_percent: Optional[float]
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "player_slug": self.player_slug,
            "player_name": self.player_name,
            "rarity": self.rarity,
            "alert_type": self.alert_type,
            "severity": self.severity.value,
            "message": self.message,
            "current_price": self.current_price,
            "previous_price": self.previous_price,
            "change_percent": self.change_percent,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class MonitoringStats:
    """监控统计信息"""
    players_monitored: int = 0
    price_updates: int = 0
    alerts_generated: int = 0
    api_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    errors: int = 0
    last_update: Optional[datetime] = None
    update_frequency: float = 0.0  # 每分钟更新次数


class PriceMonitorService:
    """
    价格监控服务
    
    功能：
    - 实时价格数据获取和监控
    - 价格异动检测和预警
    - 历史价格数据存储 (ClickHouse)
    - 缓存策略管理 (Redis)
    - 监控频率控制 (<2分钟更新，满足FR2要求)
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
        
        # 监控配置
        self.update_interval = 90  # 90秒更新间隔（满足<2分钟要求）
        self.batch_size = 10  # 每批监控的球员数量
        
        # 预警阈值配置
        self.alert_thresholds = {
            "price_spike": 20.0,      # 价格暴涨20%+
            "price_drop": -15.0,      # 价格暴跌15%+  
            "high_volume": 1000,      # 高价格（1000 ETH+）
            "rapid_change": 10.0,     # 短期内快速变动10%+
        }
        
        # 监控的球员列表
        self.monitored_players: Set[str] = set()
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # 预警回调函数列表
        self.alert_callbacks: List[Callable[[PriceAlert], None]] = []
        
        # 统计信息
        self.stats = MonitoringStats()
        
        # 价格历史缓存 (内存中保存最近价格用于计算变动)
        self.price_history: Dict[str, List[PriceData]] = {}
        self.max_history_length = 10
    
    async def initialize(self):
        """初始化监控服务"""
        if self.cache is None:
            self.cache = await get_cache_service()
        
        self.logger.info("Price monitor service initialized")
    
    def add_monitored_player(self, player_slug: str):
        """添加监控的球员"""
        self.monitored_players.add(player_slug)
        self.logger.info(f"Added player to monitoring: {player_slug}")
    
    def remove_monitored_player(self, player_slug: str):
        """移除监控的球员"""
        self.monitored_players.discard(player_slug)
        if player_slug in self.price_history:
            del self.price_history[player_slug]
        self.logger.info(f"Removed player from monitoring: {player_slug}")
    
    def add_alert_callback(self, callback: Callable[[PriceAlert], None]):
        """添加预警回调函数"""
        self.alert_callbacks.append(callback)
    
    async def start_monitoring(self):
        """开始价格监控"""
        if self.monitoring_active:
            self.logger.warning("Price monitoring is already active")
            return
        
        if not self.monitored_players:
            self.logger.warning("No players to monitor")
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        self.logger.info(f"Started price monitoring for {len(self.monitored_players)} players")
    
    async def stop_monitoring(self):
        """停止价格监控"""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
            self.monitoring_task = None
        
        self.logger.info("Price monitoring stopped")
    
    async def _monitoring_loop(self):
        """监控循环"""
        self.logger.info(f"Price monitoring loop started (interval: {self.update_interval}s)")
        
        while self.monitoring_active:
            try:
                start_time = datetime.now()
                
                # 分批处理监控的球员
                player_list = list(self.monitored_players)
                for i in range(0, len(player_list), self.batch_size):
                    batch_players = player_list[i:i + self.batch_size]
                    await self._monitor_batch(batch_players)
                    
                    # 批次间短暂延迟
                    if i + self.batch_size < len(player_list):
                        await asyncio.sleep(0.5)
                
                # 更新统计
                self.stats.last_update = datetime.now()
                processing_time = (self.stats.last_update - start_time).total_seconds()
                self.stats.update_frequency = 60 / self.update_interval  # 每分钟频率
                
                self.logger.debug(f"Monitoring cycle completed in {processing_time:.2f}s")
                
                # 等待下次更新
                await asyncio.sleep(max(0, self.update_interval - processing_time))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.stats.errors += 1
                self.logger.error(f"Error in monitoring loop: {str(e)}", exc_info=True)
                await asyncio.sleep(10)  # 错误时等待10秒再重试
        
        self.logger.info("Price monitoring loop ended")
    
    async def _monitor_batch(self, player_slugs: List[str]):
        """监控一批球员的价格"""
        try:
            # 从API获取价格数据
            response = await self.client.monitor_player_prices(
                player_slugs=player_slugs,
                rarities=["LIMITED", "RARE", "SUPER_RARE"]
            )
            
            self.stats.api_requests += 1
            
            if not response.is_success:
                self.logger.error(f"Failed to fetch prices for batch: {response.error_messages}")
                return
            
            players_data = response.data.get("players", [])
            
            for player_data in players_data:
                if not player_data:
                    continue
                    
                await self._process_player_prices(player_data)
                
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Error monitoring batch {player_slugs}: {str(e)}", exc_info=True)
    
    async def _process_player_prices(self, player_data: Dict[str, Any]):
        """处理单个球员的价格数据"""
        player_slug = player_data.get("slug")
        player_name = player_data.get("displayName", player_slug)
        
        if not player_slug:
            return
        
        # 处理各个稀有度的价格
        rarities = ["LIMITED", "RARE", "SUPER_RARE", "UNIQUE"]
        price_fields = ["limitedPrice", "rarePrice", "superRarePrice", "uniquePrice"]
        
        for rarity, price_field in zip(rarities, price_fields):
            current_price = player_data.get(price_field)
            if current_price is None:
                continue
            
            # 获取历史价格
            cache_key = f"{player_slug}:{rarity}"
            previous_price = await self._get_previous_price(cache_key)
            
            # 创建价格数据对象
            price_data = PriceData(
                player_slug=player_slug,
                rarity=rarity,
                current_price=current_price,
                previous_price=previous_price
            )
            
            # 缓存当前价格
            await self._cache_price_data(cache_key, price_data)
            
            # 存储到历史记录
            self._store_price_history(cache_key, price_data)
            
            # 检测价格异动并生成预警
            alerts = self._detect_price_alerts(player_name, price_data)
            for alert in alerts:
                await self._handle_alert(alert)
            
            self.stats.price_updates += 1
    
    async def _get_previous_price(self, cache_key: str) -> Optional[int]:
        """获取之前的价格"""
        try:
            cached_data = await self.cache.get("price_current", cache_key)
            if cached_data and isinstance(cached_data, dict):
                self.stats.cache_hits += 1
                return cached_data.get("current_price")
            else:
                self.stats.cache_misses += 1
                return None
        except Exception as e:
            self.logger.error(f"Error getting previous price for {cache_key}: {str(e)}")
            return None
    
    async def _cache_price_data(self, cache_key: str, price_data: PriceData):
        """缓存价格数据"""
        try:
            cache_data = {
                "current_price": price_data.current_price,
                "timestamp": price_data.timestamp.isoformat(),
                "currency": price_data.currency
            }
            
            await self.cache.set("price_current", cache_key, value=cache_data)
            
        except Exception as e:
            self.logger.error(f"Error caching price data for {cache_key}: {str(e)}")
    
    def _store_price_history(self, cache_key: str, price_data: PriceData):
        """存储价格历史到内存"""
        if cache_key not in self.price_history:
            self.price_history[cache_key] = []
        
        history = self.price_history[cache_key]
        history.append(price_data)
        
        # 保持历史长度限制
        if len(history) > self.max_history_length:
            history.pop(0)
    
    def _detect_price_alerts(self, player_name: str, price_data: PriceData) -> List[PriceAlert]:
        """检测价格预警"""
        alerts = []
        
        if price_data.price_change_percent is None:
            return alerts
        
        change_percent = price_data.price_change_percent
        
        # 价格暴涨预警
        if change_percent >= self.alert_thresholds["price_spike"]:
            severity = AlertSeverity.HIGH if change_percent >= 50 else AlertSeverity.MEDIUM
            alerts.append(PriceAlert(
                player_slug=price_data.player_slug,
                player_name=player_name,
                rarity=price_data.rarity,
                alert_type="price_spike",
                severity=severity,
                message=f"{player_name} ({price_data.rarity}) price spiked {change_percent:.1f}%",
                current_price=price_data.current_price,
                previous_price=price_data.previous_price,
                change_percent=change_percent
            ))
        
        # 价格暴跌预警
        elif change_percent <= self.alert_thresholds["price_drop"]:
            severity = AlertSeverity.HIGH if change_percent <= -30 else AlertSeverity.MEDIUM
            alerts.append(PriceAlert(
                player_slug=price_data.player_slug,
                player_name=player_name,
                rarity=price_data.rarity,
                alert_type="price_drop",
                severity=severity,
                message=f"{player_name} ({price_data.rarity}) price dropped {abs(change_percent):.1f}%",
                current_price=price_data.current_price,
                previous_price=price_data.previous_price,
                change_percent=change_percent
            ))
        
        # 高价格预警
        if price_data.current_price >= self.alert_thresholds["high_volume"] * 10**18:  # 转换为Wei
            alerts.append(PriceAlert(
                player_slug=price_data.player_slug,
                player_name=player_name,
                rarity=price_data.rarity,
                alert_type="high_volume",
                severity=AlertSeverity.LOW,
                message=f"{player_name} ({price_data.rarity}) high price: {price_data.current_price / 10**18:.2f} ETH",
                current_price=price_data.current_price,
                previous_price=price_data.previous_price,
                change_percent=change_percent
            ))
        
        # 快速变动预警（基于短期历史）
        cache_key = f"{price_data.player_slug}:{price_data.rarity}"
        if cache_key in self.price_history:
            recent_changes = self._calculate_recent_volatility(cache_key)
            if recent_changes >= self.alert_thresholds["rapid_change"]:
                alerts.append(PriceAlert(
                    player_slug=price_data.player_slug,
                    player_name=player_name,
                    rarity=price_data.rarity,
                    alert_type="rapid_change",
                    severity=AlertSeverity.MEDIUM,
                    message=f"{player_name} ({price_data.rarity}) rapid price changes: {recent_changes:.1f}% volatility",
                    current_price=price_data.current_price,
                    previous_price=price_data.previous_price,
                    change_percent=change_percent
                ))
        
        return alerts
    
    def _calculate_recent_volatility(self, cache_key: str) -> float:
        """计算最近的价格波动性"""
        if cache_key not in self.price_history:
            return 0.0
        
        history = self.price_history[cache_key]
        if len(history) < 3:
            return 0.0
        
        # 计算最近几次价格变化的标准差
        recent_prices = [p.current_price for p in history[-5:]]  # 最近5个价格点
        
        if len(recent_prices) < 2:
            return 0.0
        
        # 计算相对变化
        changes = []
        for i in range(1, len(recent_prices)):
            if recent_prices[i-1] > 0:
                change = (recent_prices[i] - recent_prices[i-1]) / recent_prices[i-1] * 100
                changes.append(abs(change))
        
        if not changes:
            return 0.0
        
        return statistics.mean(changes)
    
    async def _handle_alert(self, alert: PriceAlert):
        """处理预警"""
        self.stats.alerts_generated += 1
        
        # 记录预警日志
        self.logger.info(f"Price alert: {alert.message}")
        
        # 缓存预警信息
        try:
            alert_key = f"{alert.player_slug}:{alert.rarity}:{alert.alert_type}:{int(alert.timestamp.timestamp())}"
            await self.cache.set("system_stats", "alert", alert_key, value=alert.to_dict(), ttl=3600)
        except Exception as e:
            self.logger.error(f"Error caching alert: {str(e)}")
        
        # 调用预警回调函数
        for callback in self.alert_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(alert)
                else:
                    callback(alert)
            except Exception as e:
                self.logger.error(f"Error in alert callback: {str(e)}")
    
    async def get_current_prices(self, player_slugs: List[str]) -> Dict[str, Dict[str, Any]]:
        """获取当前价格数据"""
        results = {}
        
        # 优先从缓存获取
        for player_slug in player_slugs:
            player_prices = {}
            
            for rarity in ["LIMITED", "RARE", "SUPER_RARE"]:
                cache_key = f"{player_slug}:{rarity}"
                cached_price = await self.cache.get("price_current", cache_key)
                
                if cached_price:
                    player_prices[rarity.lower()] = cached_price
            
            if player_prices:
                results[player_slug] = player_prices
        
        # 对于缓存中没有的，从API获取
        missing_players = [slug for slug in player_slugs if slug not in results]
        
        if missing_players:
            try:
                response = await self.client.monitor_player_prices(
                    player_slugs=missing_players,
                    rarities=["LIMITED", "RARE", "SUPER_RARE"]
                )
                
                if response.is_success:
                    players_data = response.data.get("players", [])
                    
                    for player_data in players_data:
                        slug = player_data.get("slug")
                        if slug:
                            results[slug] = {
                                "limited": {"current_price": player_data.get("limitedPrice")},
                                "rare": {"current_price": player_data.get("rarePrice")},
                                "super_rare": {"current_price": player_data.get("superRarePrice")}
                            }
                            
            except Exception as e:
                self.logger.error(f"Error fetching current prices: {str(e)}")
        
        return results
    
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """获取监控统计信息"""
        return {
            "players_monitored": len(self.monitored_players),
            "monitoring_active": self.monitoring_active,
            "update_interval": self.update_interval,
            "stats": {
                "price_updates": self.stats.price_updates,
                "alerts_generated": self.stats.alerts_generated,
                "api_requests": self.stats.api_requests,
                "cache_hits": self.stats.cache_hits,
                "cache_misses": self.stats.cache_misses,
                "errors": self.stats.errors,
                "last_update": self.stats.last_update.isoformat() if self.stats.last_update else None,
                "update_frequency": self.stats.update_frequency
            },
            "alert_thresholds": self.alert_thresholds
        }


# 全局实例
_price_monitor_instance: Optional[PriceMonitorService] = None

async def get_price_monitor() -> PriceMonitorService:
    """获取价格监控服务实例"""
    global _price_monitor_instance
    
    if _price_monitor_instance is None:
        _price_monitor_instance = PriceMonitorService()
        await _price_monitor_instance.initialize()
    
    return _price_monitor_instance