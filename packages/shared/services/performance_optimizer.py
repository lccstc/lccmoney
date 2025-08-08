"""
性能优化服务
实现批量查询、缓存预热、查询优化等功能
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set, Tuple, Callable
from dataclasses import dataclass
import time

from .sorare_client import SorareClient, get_sorare_client
from .cache_service import CacheService, get_cache_service
from ..utils.validators import PlayerDataValidator
from ..config.sorare_config import get_config


@dataclass
class PerformanceMetrics:
    """性能指标"""
    total_queries: int = 0
    cached_queries: int = 0
    batch_queries: int = 0
    single_queries: int = 0
    average_response_time: float = 0.0
    cache_hit_rate: float = 0.0
    errors: int = 0
    
    @property
    def batch_ratio(self) -> float:
        """批量查询比例"""
        total = self.batch_queries + self.single_queries
        return self.batch_queries / total if total > 0 else 0.0


@dataclass
class BatchQueryConfig:
    """批量查询配置"""
    max_batch_size: int = 50
    batch_timeout: float = 10.0
    enable_caching: bool = True
    cache_ttl: int = 300
    retry_attempts: int = 2


class PerformanceOptimizer:
    """
    性能优化器
    
    功能：
    - 批量查询优化
    - 缓存预热和管理
    - 查询去重
    - 性能监控
    - 自动重试机制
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
        
        # 性能配置
        self.batch_config = BatchQueryConfig()
        self.metrics = PerformanceMetrics()
        
        # 批量队列
        self.pending_queries: Dict[str, List[Dict[str, Any]]] = {}
        self.query_locks: Dict[str, asyncio.Lock] = {}
        
        # 缓存预热任务
        self.warmup_tasks: List[Callable] = []
        
        # 性能监控
        self.response_times: List[float] = []
        self.last_metrics_reset = datetime.now()
    
    async def initialize(self):
        """初始化优化器"""
        if self.cache is None:
            self.cache = await get_cache_service()
        
        self.logger.info("Performance optimizer initialized")
    
    async def batch_get_players(
        self, 
        player_slugs: List[str],
        include_prices: bool = False,
        cache_duration: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        批量获取球员数据
        
        Args:
            player_slugs: 球员slug列表
            include_prices: 是否包含价格数据
            cache_duration: 自定义缓存时长
            
        Returns:
            球员数据字典 {slug: player_data}
        """
        if not player_slugs:
            return {}
        
        start_time = time.time()
        batch_size = min(len(player_slugs), self.batch_config.max_batch_size)
        results = {}
        
        try:
            # 检查缓存
            cache_type = "player_complete" if include_prices else "player_basic"
            cached_results = await self._get_cached_batch(cache_type, player_slugs)
            results.update(cached_results)
            
            # 找出未缓存的球员
            uncached_slugs = [slug for slug in player_slugs if slug not in results]
            
            if uncached_slugs:
                # 分批查询未缓存的数据
                for i in range(0, len(uncached_slugs), batch_size):
                    batch_slugs = uncached_slugs[i:i + batch_size]
                    batch_data = await self._query_player_batch(batch_slugs, include_prices)
                    results.update(batch_data)
                    
                    # 缓存新获取的数据
                    if batch_data:
                        await self._cache_player_batch(
                            cache_type, 
                            batch_data, 
                            cache_duration or self.batch_config.cache_ttl
                        )
                
                self.metrics.batch_queries += len(uncached_slugs) // batch_size + (1 if len(uncached_slugs) % batch_size else 0)
            
            self.metrics.cached_queries += len(cached_results)
            self.metrics.total_queries += 1
            
            # 记录响应时间
            response_time = time.time() - start_time
            self.response_times.append(response_time)
            self._update_performance_metrics()
            
            self.logger.info(
                f"Batch query completed: {len(player_slugs)} players, "
                f"{len(cached_results)} cached, {len(uncached_slugs)} fetched, "
                f"{response_time:.3f}s"
            )
            
            return results
            
        except Exception as e:
            self.metrics.errors += 1
            self.logger.error(f"Error in batch_get_players: {str(e)}", exc_info=True)
            raise
    
    async def _get_cached_batch(self, cache_type: str, slugs: List[str]) -> Dict[str, Any]:
        """批量获取缓存数据"""
        cached_results = {}
        
        try:
            # 并发获取所有缓存
            cache_tasks = [
                self.cache.get(cache_type, slug)
                for slug in slugs
            ]
            
            cache_values = await asyncio.gather(*cache_tasks, return_exceptions=True)
            
            for slug, value in zip(slugs, cache_values):
                if not isinstance(value, Exception) and value is not None:
                    cached_results[slug] = value
                    
        except Exception as e:
            self.logger.error(f"Error getting cached batch: {str(e)}")
        
        return cached_results
    
    async def _query_player_batch(self, slugs: List[str], include_prices: bool) -> Dict[str, Any]:
        """查询球员批量数据"""
        if not slugs:
            return {}
        
        try:
            query = self._get_bulk_player_query()
            variables = {
                "slugs": slugs,
                "includePrices": include_prices
            }
            
            response = await self.client.query(
                query=query,
                variables=variables,
                operation_name="BulkPlayerData"
            )
            
            if not response.is_success:
                self.logger.error(f"Failed to fetch player batch: {response.error_messages}")
                return {}
            
            # 解析响应数据
            players_data = response.data.get("players", [])
            results = {}
            
            for player_data in players_data:
                if player_data and "slug" in player_data:
                    slug = player_data["slug"]
                    results[slug] = player_data
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error querying player batch: {str(e)}")
            return {}
    
    async def _cache_player_batch(self, cache_type: str, player_data: Dict[str, Any], ttl: int):
        """批量缓存球员数据"""
        try:
            cache_tasks = [
                self.cache.set(cache_type, slug, data, ttl=ttl)
                for slug, data in player_data.items()
            ]
            
            await asyncio.gather(*cache_tasks, return_exceptions=True)
            
        except Exception as e:
            self.logger.error(f"Error caching player batch: {str(e)}")
    
    def _get_bulk_player_query(self) -> str:
        """获取批量球员查询"""
        return """
        query BulkPlayerData($slugs: [String!]!, $includePrices: Boolean = false) {
          players: nodes(ids: $slugs) {
            ... on Player {
              # 核心标识
              id
              slug
              displayName
              
              # 关键业务字段
              age
              u23Eligible
              anyPositions
              
              # 俱乐部信息 (轻量级)
              activeClub {
                name
                displayName
                competition {
                  name
                  slug
                }
              }
              
              # 表现概览
              averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
              appearances
              
              # 条件查询价格 (可选)
              cardPrice(rarity: LIMITED) @include(if: $includePrices)
              
              # 媒体资源
              avatarPictureUrl
              
              # 状态检查
              activeInjuries @include(if: $includePrices) {
                severity
                endDate
              }
            }
          }
        }
        """
    
    async def cache_warmup(self, warmup_config: Optional[Dict[str, Any]] = None):
        """缓存预热"""
        self.logger.info("Starting cache warmup...")
        start_time = time.time()
        
        try:
            # 默认预热配置
            config = warmup_config or {
                "popular_players": ["messi", "ronaldo", "mbappe", "haaland"],
                "u23_sample": 20,  # 预热20个U23球员
                "price_data": True
            }
            
            warmup_tasks = []
            
            # 预热热门球员
            if config.get("popular_players"):
                warmup_tasks.append(
                    self._warmup_popular_players(config["popular_players"])
                )
            
            # 预热U23球员样本
            if config.get("u23_sample", 0) > 0:
                warmup_tasks.append(
                    self._warmup_u23_sample(config["u23_sample"])
                )
            
            # 预热市场数据
            if config.get("price_data"):
                warmup_tasks.append(
                    self._warmup_market_data()
                )
            
            # 执行所有预热任务
            if warmup_tasks:
                await asyncio.gather(*warmup_tasks, return_exceptions=True)
            
            warmup_time = time.time() - start_time
            self.logger.info(f"Cache warmup completed in {warmup_time:.2f}s")
            
        except Exception as e:
            self.logger.error(f"Cache warmup failed: {str(e)}", exc_info=True)
    
    async def _warmup_popular_players(self, player_slugs: List[str]):
        """预热热门球员数据"""
        try:
            # 预热基础数据
            await self.batch_get_players(player_slugs, include_prices=False)
            
            # 预热价格数据
            await self.batch_get_players(player_slugs, include_prices=True)
            
        except Exception as e:
            self.logger.error(f"Error warming up popular players: {str(e)}")
    
    async def _warmup_u23_sample(self, sample_size: int):
        """预热U23球员样本"""
        try:
            # 这里应该查询U23球员列表，暂时跳过
            self.logger.debug(f"Would warmup {sample_size} U23 players")
            
        except Exception as e:
            self.logger.error(f"Error warming up U23 sample: {str(e)}")
    
    async def _warmup_market_data(self):
        """预热市场数据"""
        try:
            # 预热市场概览数据
            market_data = {
                "total_players": 100000,
                "active_auctions": 5000,
                "average_price": 15.5,
                "market_cap": 10000000
            }
            
            await self.cache.set("market_data", "overview", market_data, ttl=300)
            
        except Exception as e:
            self.logger.error(f"Error warming up market data: {str(e)}")
    
    def _update_performance_metrics(self):
        """更新性能指标"""
        if self.response_times:
            self.metrics.average_response_time = sum(self.response_times) / len(self.response_times)
            
            # 保留最近100个响应时间
            if len(self.response_times) > 100:
                self.response_times = self.response_times[-100:]
        
        # 计算缓存命中率
        total_queries = self.metrics.cached_queries + self.metrics.batch_queries + self.metrics.single_queries
        if total_queries > 0:
            self.metrics.cache_hit_rate = self.metrics.cached_queries / total_queries
    
    async def optimize_query_sequence(self, operations: List[Dict[str, Any]]) -> List[Any]:
        """
        优化查询序列
        
        Args:
            operations: 操作列表，每个操作包含type、params等
            
        Returns:
            优化后的结果列表
        """
        # 分组相似操作
        grouped_ops = self._group_similar_operations(operations)
        results = []
        
        for op_type, ops in grouped_ops.items():
            if op_type == "player_query" and len(ops) > 1:
                # 合并球员查询
                all_slugs = []
                for op in ops:
                    all_slugs.extend(op["params"].get("slugs", []))
                
                batch_result = await self.batch_get_players(all_slugs)
                
                # 按原始查询分割结果
                for op in ops:
                    op_slugs = op["params"].get("slugs", [])
                    op_result = {slug: batch_result.get(slug) for slug in op_slugs}
                    results.append(op_result)
            else:
                # 单独执行其他类型操作
                for op in ops:
                    result = await self._execute_single_operation(op)
                    results.append(result)
        
        return results
    
    def _group_similar_operations(self, operations: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """分组相似操作"""
        groups = {}
        
        for op in operations:
            op_type = op.get("type", "unknown")
            if op_type not in groups:
                groups[op_type] = []
            groups[op_type].append(op)
        
        return groups
    
    async def _execute_single_operation(self, operation: Dict[str, Any]) -> Any:
        """执行单个操作"""
        # 这里应该根据操作类型执行相应逻辑
        # 暂时返回空结果
        return {}
    
    async def get_performance_report(self) -> Dict[str, Any]:
        """获取性能报告"""
        return {
            "metrics": {
                "total_queries": self.metrics.total_queries,
                "cached_queries": self.metrics.cached_queries,
                "batch_queries": self.metrics.batch_queries,
                "single_queries": self.metrics.single_queries,
                "average_response_time": self.metrics.average_response_time,
                "cache_hit_rate": self.metrics.cache_hit_rate,
                "batch_ratio": self.metrics.batch_ratio,
                "errors": self.metrics.errors
            },
            "configuration": {
                "max_batch_size": self.batch_config.max_batch_size,
                "batch_timeout": self.batch_config.batch_timeout,
                "cache_enabled": self.batch_config.enable_caching,
                "default_cache_ttl": self.batch_config.cache_ttl
            },
            "recent_response_times": self.response_times[-10:] if self.response_times else [],
            "report_generated_at": datetime.now().isoformat()
        }
    
    async def reset_metrics(self):
        """重置性能指标"""
        self.metrics = PerformanceMetrics()
        self.response_times = []
        self.last_metrics_reset = datetime.now()
        
        self.logger.info("Performance metrics reset")


# 全局实例
_performance_optimizer_instance: Optional[PerformanceOptimizer] = None

async def get_performance_optimizer() -> PerformanceOptimizer:
    """获取性能优化器实例"""
    global _performance_optimizer_instance
    
    if _performance_optimizer_instance is None:
        _performance_optimizer_instance = PerformanceOptimizer()
        await _performance_optimizer_instance.initialize()
    
    return _performance_optimizer_instance