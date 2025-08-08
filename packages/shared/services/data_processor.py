"""
数据处理和转换服务
处理从Sorare API获取的数据，进行验证、转换和存储
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_
from sqlalchemy.orm import selectinload

from ..models.player import Player, PlayerSearchFilters
from ..services.sorare_client import SorareClient, get_sorare_client
from ..utils.validators import PlayerDataValidator, validate_player_data
from ..config.sorare_config import get_config


@dataclass
class DataProcessingStats:
    """数据处理统计"""
    players_processed: int = 0
    players_created: int = 0
    players_updated: int = 0
    players_failed: int = 0
    processing_time: float = 0.0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


@dataclass
class BatchProcessingResult:
    """批处理结果"""
    success: bool
    stats: DataProcessingStats
    failed_players: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.failed_players is None:
            self.failed_players = []


class PlayerDataProcessor:
    """
    球员数据处理器
    
    负责：
    - 从Sorare API批量获取球员数据
    - 数据验证和清理
    - 数据库存储和更新
    - U23球员发现
    - 价格数据同步
    """
    
    def __init__(self, db_session: AsyncSession, sorare_client: Optional[SorareClient] = None):
        self.db_session = db_session
        self.client = sorare_client or get_sorare_client()
        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        self.validator = PlayerDataValidator(strict=False)
        
        # 处理统计
        self.total_stats = DataProcessingStats()
    
    async def bulk_fetch_players(
        self,
        player_slugs: List[str],
        include_prices: bool = True,
        batch_size: Optional[int] = None
    ) -> BatchProcessingResult:
        """
        批量获取球员数据
        
        Args:
            player_slugs: 球员slug列表
            include_prices: 是否包含价格信息
            batch_size: 批次大小，默认从配置读取
            
        Returns:
            批处理结果
        """
        start_time = datetime.now()
        batch_size = batch_size or self.config.performance.batch_size_players
        stats = DataProcessingStats()
        failed_players = []
        
        self.logger.info(f"开始批量获取 {len(player_slugs)} 个球员数据")
        
        # 分批处理
        for i in range(0, len(player_slugs), batch_size):
            batch_slugs = player_slugs[i:i + batch_size]
            
            try:
                # 调用GraphQL API
                response = await self.client.bulk_player_data(
                    slugs=batch_slugs,
                    include_prices=include_prices
                )
                
                if not response.is_success:
                    error_msg = f"GraphQL errors in batch {i//batch_size + 1}: {response.error_messages}"
                    stats.errors.append(error_msg)
                    self.logger.error(error_msg)
                    continue
                
                # 处理响应数据
                players_data = response.data.get("players", [])
                batch_result = await self._process_players_batch(players_data)
                
                # 合并统计
                stats.players_processed += batch_result.stats.players_processed
                stats.players_created += batch_result.stats.players_created
                stats.players_updated += batch_result.stats.players_updated
                stats.players_failed += batch_result.stats.players_failed
                stats.errors.extend(batch_result.stats.errors)
                failed_players.extend(batch_result.failed_players)
                
                # 添加延迟避免请求过于频繁
                if i + batch_size < len(player_slugs):
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                error_msg = f"Batch {i//batch_size + 1} failed: {str(e)}"
                stats.errors.append(error_msg)
                self.logger.error(error_msg, exc_info=True)
                
                # 将整个批次标记为失败
                for slug in batch_slugs:
                    failed_players.append({"slug": slug, "error": str(e)})
                stats.players_failed += len(batch_slugs)
        
        # 计算总耗时
        stats.processing_time = (datetime.now() - start_time).total_seconds()
        
        success = stats.players_failed < len(player_slugs) / 2  # 超过一半失败则认为整体失败
        
        self.logger.info(
            f"批量获取完成: 处理 {stats.players_processed}, "
            f"创建 {stats.players_created}, 更新 {stats.players_updated}, "
            f"失败 {stats.players_failed}, 耗时 {stats.processing_time:.2f}s"
        )
        
        return BatchProcessingResult(
            success=success,
            stats=stats,
            failed_players=failed_players
        )
    
    async def _process_players_batch(self, players_data: List[Dict[str, Any]]) -> BatchProcessingResult:
        """处理单个批次的球员数据"""
        stats = DataProcessingStats()
        failed_players = []
        
        for player_data in players_data:
            try:
                if not player_data:  # 跳过空数据
                    continue
                
                stats.players_processed += 1
                
                # 数据验证
                if not self.validator.validate_complete_player(player_data):
                    validation_errors = [err.message for err in self.validator.get_errors()]
                    error_msg = f"Validation failed for player {player_data.get('slug', 'unknown')}: {'; '.join(validation_errors)}"
                    stats.errors.append(error_msg)
                    failed_players.append({
                        "data": player_data,
                        "error": error_msg
                    })
                    stats.players_failed += 1
                    continue
                
                # 创建或更新球员
                was_created = await self._upsert_player(player_data)
                
                if was_created:
                    stats.players_created += 1
                else:
                    stats.players_updated += 1
                    
            except Exception as e:
                error_msg = f"Failed to process player {player_data.get('slug', 'unknown')}: {str(e)}"
                stats.errors.append(error_msg)
                failed_players.append({
                    "data": player_data,
                    "error": error_msg
                })
                stats.players_failed += 1
                self.logger.error(error_msg, exc_info=True)
        
        return BatchProcessingResult(
            success=stats.players_failed == 0,
            stats=stats,
            failed_players=failed_players
        )
    
    async def _upsert_player(self, player_data: Dict[str, Any]) -> bool:
        """
        创建或更新球员数据
        
        Returns:
            True if created, False if updated
        """
        sorare_id = player_data.get("id")
        slug = player_data.get("slug")
        
        if not sorare_id or not slug:
            raise ValueError("Player data missing id or slug")
        
        # 检查是否已存在
        stmt = select(Player).where(
            or_(Player.sorare_id == sorare_id, Player.slug == slug)
        )
        result = await self.db_session.execute(stmt)
        existing_player = result.scalar_one_or_none()
        
        if existing_player:
            # 更新现有球员
            updated_player = Player.from_sorare_data(player_data)
            
            # 保留原有的ID和创建时间
            updated_player.id = existing_player.id
            updated_player.created_at = existing_player.created_at
            
            # 合并到session
            await self.db_session.merge(updated_player)
            
            self.logger.debug(f"Updated player: {slug}")
            return False
        else:
            # 创建新球员
            new_player = Player.from_sorare_data(player_data)
            self.db_session.add(new_player)
            
            self.logger.debug(f"Created player: {slug}")
            return True
    
    async def discover_u23_players(
        self,
        competition_slugs: List[str],
        positions: Optional[List[str]] = None,
        max_age: int = 23,
        min_score: Optional[float] = None,
        limit: int = 50
    ) -> BatchProcessingResult:
        """
        发现U23球员
        
        Args:
            competition_slugs: 联赛slug列表
            positions: 位置过滤列表
            max_age: 最大年龄
            min_score: 最小评分
            limit: 返回数量限制
            
        Returns:
            发现的球员处理结果
        """
        start_time = datetime.now()
        self.logger.info(f"开始发现U23球员: 联赛 {competition_slugs}, 位置 {positions}")
        
        try:
            # 调用U23发现查询
            response = await self.client.discover_u23_players(
                competition_slugs=competition_slugs,
                positions=positions,
                max_age=max_age,
                first=limit
            )
            
            if not response.is_success:
                error_msg = f"U23 discovery failed: {response.error_messages}"
                self.logger.error(error_msg)
                return BatchProcessingResult(
                    success=False,
                    stats=DataProcessingStats(errors=[error_msg])
                )
            
            # 提取球员数据
            search_results = response.data.get("searchPlayers", {})
            players_nodes = search_results.get("nodes", [])
            players_data = [node.get("player") for node in players_nodes if node.get("player")]
            
            # 过滤评分
            if min_score is not None:
                players_data = [
                    p for p in players_data 
                    if p.get("averageScore") and p["averageScore"] >= min_score
                ]
            
            self.logger.info(f"发现 {len(players_data)} 个U23候选球员")
            
            # 处理发现的球员
            result = await self._process_players_batch(players_data)
            result.stats.processing_time = (datetime.now() - start_time).total_seconds()
            
            return result
            
        except Exception as e:
            error_msg = f"U23 discovery failed: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            return BatchProcessingResult(
                success=False,
                stats=DataProcessingStats(
                    errors=[error_msg],
                    processing_time=(datetime.now() - start_time).total_seconds()
                )
            )
    
    async def update_player_prices(
        self,
        player_slugs: Optional[List[str]] = None,
        rarities: List[str] = None,
        batch_size: Optional[int] = None
    ) -> BatchProcessingResult:
        """
        更新球员价格数据
        
        Args:
            player_slugs: 球员slug列表，None则更新所有活跃球员
            rarities: 稀有度列表
            batch_size: 批处理大小
            
        Returns:
            价格更新结果
        """
        start_time = datetime.now()
        rarities = rarities or ["LIMITED", "RARE", "SUPER_RARE"]
        batch_size = batch_size or self.config.performance.batch_size_prices
        
        # 如果没有指定球员，获取需要更新价格的球员
        if player_slugs is None:
            # 获取价格数据较旧的活跃球员
            price_update_threshold = datetime.now() - timedelta(
                seconds=self.config.sorare_api.cache_ttl_price * 2
            )
            
            stmt = select(Player.slug).where(
                and_(
                    Player.is_active == True,
                    or_(
                        Player.price_updated_at == None,
                        Player.price_updated_at < price_update_threshold
                    )
                )
            ).limit(100)  # 限制数量避免过多请求
            
            result = await self.db_session.execute(stmt)
            player_slugs = [row[0] for row in result.fetchall()]
            
            if not player_slugs:
                self.logger.info("没有需要更新价格的球员")
                return BatchProcessingResult(
                    success=True,
                    stats=DataProcessingStats(processing_time=0.0)
                )
        
        self.logger.info(f"开始更新 {len(player_slugs)} 个球员的价格数据")
        
        stats = DataProcessingStats()
        failed_updates = []
        
        # 分批更新价格
        for i in range(0, len(player_slugs), batch_size):
            batch_slugs = player_slugs[i:i + batch_size]
            
            try:
                # 获取价格数据
                response = await self.client.monitor_player_prices(
                    player_slugs=batch_slugs,
                    rarities=rarities
                )
                
                if not response.is_success:
                    error_msg = f"Price update batch {i//batch_size + 1} failed: {response.error_messages}"
                    stats.errors.append(error_msg)
                    continue
                
                # 处理价格数据
                players_data = response.data.get("players", [])
                
                for player_data in players_data:
                    if not player_data:
                        continue
                        
                    try:
                        slug = player_data.get("slug")
                        if not slug:
                            continue
                        
                        # 更新价格字段
                        update_data = {
                            "limited_price": player_data.get("limitedPrice"),
                            "rare_price": player_data.get("rarePrice"),
                            "super_rare_price": player_data.get("superRarePrice"),
                            "unique_price": player_data.get("uniquePrice"),
                            "price_updated_at": datetime.now()
                        }
                        
                        # 过滤掉None值
                        update_data = {k: v for k, v in update_data.items() if v is not None}
                        
                        # 执行更新
                        stmt = update(Player).where(Player.slug == slug).values(**update_data)
                        result = await self.db_session.execute(stmt)
                        
                        if result.rowcount > 0:
                            stats.players_updated += 1
                        else:
                            self.logger.warning(f"Player not found for price update: {slug}")
                        
                        stats.players_processed += 1
                        
                    except Exception as e:
                        error_msg = f"Failed to update price for {player_data.get('slug', 'unknown')}: {str(e)}"
                        stats.errors.append(error_msg)
                        failed_updates.append({
                            "slug": player_data.get("slug"),
                            "error": error_msg
                        })
                        stats.players_failed += 1
                
                # 提交批次
                await self.db_session.commit()
                
                # 添加延迟
                if i + batch_size < len(player_slugs):
                    await asyncio.sleep(0.3)
                    
            except Exception as e:
                error_msg = f"Price update batch {i//batch_size + 1} failed: {str(e)}"
                stats.errors.append(error_msg)
                self.logger.error(error_msg, exc_info=True)
                
                # 回滚批次
                await self.db_session.rollback()
                
                for slug in batch_slugs:
                    failed_updates.append({"slug": slug, "error": str(e)})
                stats.players_failed += len(batch_slugs)
        
        stats.processing_time = (datetime.now() - start_time).total_seconds()
        
        self.logger.info(
            f"价格更新完成: 处理 {stats.players_processed}, "
            f"更新 {stats.players_updated}, 失败 {stats.players_failed}, "
            f"耗时 {stats.processing_time:.2f}s"
        )
        
        return BatchProcessingResult(
            success=stats.players_failed == 0,
            stats=stats,
            failed_players=failed_updates
        )
    
    async def search_players(
        self,
        filters: PlayerSearchFilters
    ) -> List[Player]:
        """
        根据条件搜索球员
        
        Args:
            filters: 搜索过滤条件
            
        Returns:
            匹配的球员列表
        """
        stmt = select(Player).where(Player.is_active == True)
        
        # 应用过滤条件
        if filters.u23_eligible is not None:
            stmt = stmt.where(Player.u23_eligible == filters.u23_eligible)
        
        if filters.positions:
            # JSON数组包含查询（PostgreSQL特有）
            position_conditions = []
            for pos in filters.positions:
                position_conditions.append(Player.any_positions.contains([pos]))
                position_conditions.append(Player.primary_position == pos)
            
            if position_conditions:
                stmt = stmt.where(or_(*position_conditions))
        
        if filters.min_age is not None:
            stmt = stmt.where(Player.age >= filters.min_age)
        
        if filters.max_age is not None:
            stmt = stmt.where(Player.age <= filters.max_age)
        
        if filters.min_score is not None:
            stmt = stmt.where(Player.average_score >= filters.min_score)
        
        if filters.max_score is not None:
            stmt = stmt.where(Player.average_score <= filters.max_score)
        
        if filters.competition_slugs:
            # 这里需要联合查询或者通过俱乐部信息过滤
            pass  # 暂时跳过复杂查询
        
        if filters.has_active_injuries is not None:
            stmt = stmt.where(Player.has_active_injuries == filters.has_active_injuries)
        
        if filters.contract_ending_soon is not None:
            if filters.contract_ending_soon:
                six_months_later = datetime.now().date() + timedelta(days=180)
                stmt = stmt.where(Player.membership_end_date <= six_months_later)
        
        # 排序和限制
        stmt = stmt.order_by(Player.average_score.desc().nulls_last())
        stmt = stmt.offset(filters.offset).limit(filters.limit)
        
        result = await self.db_session.execute(stmt)
        return result.scalars().all()
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """获取数据同步状态"""
        # 统计各种状态的球员数量
        total_stmt = select(func.count(Player.id))
        active_stmt = select(func.count(Player.id)).where(Player.is_active == True)
        u23_stmt = select(func.count(Player.id)).where(Player.u23_eligible == True)
        injured_stmt = select(func.count(Player.id)).where(Player.has_active_injuries == True)
        
        # 获取最近同步时间
        latest_sync_stmt = select(func.max(Player.last_synced_at))
        oldest_sync_stmt = select(func.min(Player.last_synced_at))
        
        # 执行查询
        total_count = (await self.db_session.execute(total_stmt)).scalar()
        active_count = (await self.db_session.execute(active_stmt)).scalar()
        u23_count = (await self.db_session.execute(u23_stmt)).scalar()
        injured_count = (await self.db_session.execute(injured_stmt)).scalar()
        
        latest_sync = (await self.db_session.execute(latest_sync_stmt)).scalar()
        oldest_sync = (await self.db_session.execute(oldest_sync_stmt)).scalar()
        
        return {
            "total_players": total_count,
            "active_players": active_count,
            "u23_players": u23_count,
            "injured_players": injured_count,
            "latest_sync_time": latest_sync.isoformat() if latest_sync else None,
            "oldest_sync_time": oldest_sync.isoformat() if oldest_sync else None,
            "sync_coverage": {
                "last_24h": await self._count_synced_since(datetime.now() - timedelta(hours=24)),
                "last_week": await self._count_synced_since(datetime.now() - timedelta(days=7)),
                "last_month": await self._count_synced_since(datetime.now() - timedelta(days=30))
            }
        }
    
    async def _count_synced_since(self, since: datetime) -> int:
        """统计指定时间以来同步的球员数量"""
        stmt = select(func.count(Player.id)).where(Player.last_synced_at >= since)
        return (await self.db_session.execute(stmt)).scalar()