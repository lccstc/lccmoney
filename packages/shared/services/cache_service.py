"""
多层缓存管理服务
实现Redis缓存策略，支持不同数据类型的TTL配置
"""

import asyncio
import json
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Callable, TypeVar
from dataclasses import dataclass
import pickle

import redis.asyncio as redis
from redis.asyncio import ConnectionPool

try:
    from ..config.sorare_config import get_config
except ImportError:
    # 测试环境中的fallback
    def get_config():
        from dataclasses import dataclass
        @dataclass
        class Config:
            redis_host: str = "localhost"
            redis_port: int = 6379
            redis_db: int = 0
            redis_password: str = None
        return Config()


T = TypeVar('T')


@dataclass
class CacheStats:
    """缓存统计信息"""
    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    errors: int = 0
    
    @property
    def hit_rate(self) -> float:
        """缓存命中率"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    @property
    def total_operations(self) -> int:
        """总操作数"""
        return self.hits + self.misses + self.sets + self.deletes


@dataclass
class CacheKey:
    """缓存键配置"""
    prefix: str
    ttl: int  # 秒
    serialize_json: bool = True  # True使用JSON，False使用pickle
    
    def format_key(self, *args) -> str:
        """格式化缓存键"""
        key_parts = [self.prefix] + [str(arg) for arg in args]
        return ":".join(key_parts)


class CacheService:
    """
    缓存服务
    
    提供多层缓存管理：
    - 不同数据类型的TTL策略
    - JSON和pickle序列化支持
    - 批量操作
    - 缓存统计和监控
    - 自动键名生成
    """
    
    # 预定义缓存键配置
    CACHE_KEYS = {
        # 球员数据缓存 (5分钟)
        "player_basic": CacheKey("player:basic", 300, True),
        "player_complete": CacheKey("player:complete", 300, True),
        
        # 价格数据缓存 (1分钟，满足FR2<2分钟要求)
        "price_current": CacheKey("price:current", 60, True),
        "price_history": CacheKey("price:history", 180, True),
        "price_lowest": CacheKey("price:lowest", 60, True),
        
        # AI评分缓存 (1小时)
        "ai_scores": CacheKey("ai:scores", 3600, True),
        "ai_predictions": CacheKey("ai:predictions", 3600, True),
        
        # 市场数据缓存 (30秒)
        "market_data": CacheKey("market:data", 30, True),
        "market_trends": CacheKey("market:trends", 60, True),
        
        # 搜索结果缓存 (10分钟)
        "search_u23": CacheKey("search:u23", 600, True),
        "search_players": CacheKey("search:players", 600, True),
        
        # 俱乐部和联赛数据 (1小时)
        "club_info": CacheKey("club:info", 3600, True),
        "competition_info": CacheKey("competition:info", 3600, True),
        
        # 系统状态缓存 (5分钟)
        "system_stats": CacheKey("system:stats", 300, True),
        "api_status": CacheKey("api:status", 60, True),
    }
    
    def __init__(self, redis_url: Optional[str] = None):
        self.config = get_config()
        self.logger = logging.getLogger(__name__)
        
        # Redis连接配置
        redis_url = redis_url or self.config.get_database_url("redis")
        self.pool = ConnectionPool.from_url(
            redis_url,
            max_connections=self.config.database.redis_max_connections,
            retry_on_timeout=True,
            decode_responses=False  # 支持二进制数据
        )
        self.redis = redis.Redis(connection_pool=self.pool)
        
        # 统计信息
        self.stats = CacheStats()
        
        # 缓存预热配置
        self.warmup_tasks: List[Callable] = []
    
    async def close(self):
        """关闭Redis连接"""
        await self.redis.aclose()
        await self.pool.aclose()
    
    async def get(
        self,
        cache_type: str,
        *key_args,
        default: Any = None,
        deserializer: Optional[Callable] = None
    ) -> Any:
        """
        获取缓存值
        
        Args:
            cache_type: 缓存类型（CACHE_KEYS中的键）
            key_args: 键参数
            default: 默认值
            deserializer: 自定义反序列化函数
            
        Returns:
            缓存值或默认值
        """
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        cache_key = cache_key_config.format_key(*key_args)
        
        try:
            cached_data = await self.redis.get(cache_key)
            
            if cached_data is None:
                self.stats.misses += 1
                self.logger.debug(f"Cache miss: {cache_key}")
                return default
            
            self.stats.hits += 1
            self.logger.debug(f"Cache hit: {cache_key}")
            
            # 反序列化
            if deserializer:
                return deserializer(cached_data)
            elif cache_key_config.serialize_json:
                return json.loads(cached_data.decode('utf-8'))
            else:
                return pickle.loads(cached_data)
                
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache get error for key {cache_key}: {str(e)}")
            return default
    
    async def set(
        self,
        cache_type: str,
        *key_args,
        value: Any,
        ttl: Optional[int] = None,
        serializer: Optional[Callable] = None
    ) -> bool:
        """
        设置缓存值
        
        Args:
            cache_type: 缓存类型
            key_args: 键参数（最后一个参数是value）
            value: 要缓存的值
            ttl: 过期时间（秒），None使用默认TTL
            serializer: 自定义序列化函数
            
        Returns:
            是否设置成功
        """
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        cache_key = cache_key_config.format_key(*key_args)
        ttl = ttl or cache_key_config.ttl
        
        try:
            # 序列化
            if serializer:
                serialized_data = serializer(value)
            elif cache_key_config.serialize_json:
                serialized_data = json.dumps(value, ensure_ascii=False, default=str).encode('utf-8')
            else:
                serialized_data = pickle.dumps(value)
            
            # 设置缓存
            await self.redis.setex(cache_key, ttl, serialized_data)
            
            self.stats.sets += 1
            self.logger.debug(f"Cache set: {cache_key} (TTL: {ttl}s)")
            return True
            
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache set error for key {cache_key}: {str(e)}")
            return False
    
    async def delete(self, cache_type: str, *key_args) -> bool:
        """删除缓存"""
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        cache_key = cache_key_config.format_key(*key_args)
        
        try:
            result = await self.redis.delete(cache_key)
            self.stats.deletes += 1
            self.logger.debug(f"Cache delete: {cache_key}")
            return result > 0
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache delete error for key {cache_key}: {str(e)}")
            return False
    
    async def exists(self, cache_type: str, *key_args) -> bool:
        """检查缓存是否存在"""
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        cache_key = cache_key_config.format_key(*key_args)
        
        try:
            return await self.redis.exists(cache_key) > 0
        except Exception as e:
            self.logger.error(f"Cache exists check error for key {cache_key}: {str(e)}")
            return False
    
    async def get_or_set(
        self,
        cache_type: str,
        *key_args,
        factory: Callable,
        ttl: Optional[int] = None
    ) -> Any:
        """
        获取缓存，如果不存在则调用factory函数生成并缓存
        
        Args:
            cache_type: 缓存类型
            key_args: 键参数
            factory: 生成数据的函数（可以是async函数）
            ttl: 过期时间
            
        Returns:
            缓存值或新生成的值
        """
        # 尝试从缓存获取
        cached_value = await self.get(cache_type, *key_args)
        if cached_value is not None:
            return cached_value
        
        # 生成新值
        try:
            if asyncio.iscoroutinefunction(factory):
                new_value = await factory()
            else:
                new_value = factory()
            
            # 缓存新值
            await self.set(cache_type, *key_args, value=new_value, ttl=ttl)
            return new_value
            
        except Exception as e:
            self.logger.error(f"Factory function failed for cache type {cache_type}: {str(e)}")
            raise
    
    async def mget(
        self,
        cache_type: str,
        key_args_list: List[tuple],
        default: Any = None
    ) -> List[Any]:
        """
        批量获取缓存值
        
        Args:
            cache_type: 缓存类型
            key_args_list: 键参数列表
            default: 默认值
            
        Returns:
            值列表（顺序对应输入）
        """
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        cache_keys = [cache_key_config.format_key(*args) for args in key_args_list]
        
        try:
            cached_data_list = await self.redis.mget(cache_keys)
            results = []
            
            for i, cached_data in enumerate(cached_data_list):
                if cached_data is None:
                    self.stats.misses += 1
                    results.append(default)
                else:
                    self.stats.hits += 1
                    
                    # 反序列化
                    if cache_key_config.serialize_json:
                        results.append(json.loads(cached_data.decode('utf-8')))
                    else:
                        results.append(pickle.loads(cached_data))
            
            return results
            
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache mget error: {str(e)}")
            return [default] * len(key_args_list)
    
    async def mset(
        self,
        cache_type: str,
        key_value_pairs: List[tuple],
        ttl: Optional[int] = None
    ) -> bool:
        """
        批量设置缓存值
        
        Args:
            cache_type: 缓存类型
            key_value_pairs: (key_args, value) 元组列表
            ttl: 过期时间
            
        Returns:
            是否全部设置成功
        """
        if cache_type not in self.CACHE_KEYS:
            raise ValueError(f"Unknown cache type: {cache_type}")
        
        cache_key_config = self.CACHE_KEYS[cache_type]
        ttl = ttl or cache_key_config.ttl
        
        try:
            # 准备批量数据
            pipe = self.redis.pipeline()
            
            for key_args, value in key_value_pairs:
                cache_key = cache_key_config.format_key(*key_args)
                
                # 序列化
                if cache_key_config.serialize_json:
                    serialized_data = json.dumps(value, ensure_ascii=False, default=str).encode('utf-8')
                else:
                    serialized_data = pickle.dumps(value)
                
                pipe.setex(cache_key, ttl, serialized_data)
            
            # 执行批量操作
            await pipe.execute()
            
            self.stats.sets += len(key_value_pairs)
            self.logger.debug(f"Cache mset: {len(key_value_pairs)} keys")
            return True
            
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache mset error: {str(e)}")
            return False
    
    async def clear_pattern(self, pattern: str) -> int:
        """
        根据模式清理缓存
        
        Args:
            pattern: 缓存键模式 (支持*)
            
        Returns:
            删除的键数量
        """
        try:
            keys = await self.redis.keys(pattern)
            if not keys:
                return 0
            
            deleted_count = await self.redis.delete(*keys)
            self.stats.deletes += deleted_count
            self.logger.info(f"Cleared {deleted_count} cache keys matching pattern: {pattern}")
            return deleted_count
            
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache clear pattern error: {str(e)}")
            return 0
    
    async def flush_all(self) -> bool:
        """清空所有缓存"""
        try:
            await self.redis.flushall()
            self.logger.warning("All cache data has been flushed")
            return True
        except Exception as e:
            self.stats.errors += 1
            self.logger.error(f"Cache flush all error: {str(e)}")
            return False
    
    async def get_info(self) -> Dict[str, Any]:
        """获取Redis服务器信息"""
        try:
            info = await self.redis.info()
            return {
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed"),
                "keyspace_hits": info.get("keyspace_hits"),
                "keyspace_misses": info.get("keyspace_misses"),
                "uptime_in_seconds": info.get("uptime_in_seconds"),
            }
        except Exception as e:
            self.logger.error(f"Failed to get Redis info: {str(e)}")
            return {}
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            "hits": self.stats.hits,
            "misses": self.stats.misses,
            "sets": self.stats.sets,
            "deletes": self.stats.deletes,
            "errors": self.stats.errors,
            "hit_rate": self.stats.hit_rate,
            "total_operations": self.stats.total_operations,
        }
    
    def reset_stats(self):
        """重置统计信息"""
        self.stats = CacheStats()
    
    # 便捷方法 - 特定数据类型的缓存操作
    
    async def cache_player_data(self, player_slug: str, player_data: Dict[str, Any], complete: bool = False) -> bool:
        """缓存球员数据"""
        cache_type = "player_complete" if complete else "player_basic"
        return await self.set(cache_type, player_slug, value=player_data)
    
    async def get_player_data(self, player_slug: str, complete: bool = False) -> Optional[Dict[str, Any]]:
        """获取缓存的球员数据"""
        cache_type = "player_complete" if complete else "player_basic"
        return await self.get(cache_type, player_slug)
    
    async def cache_player_price(self, player_slug: str, rarity: str, price_data: Dict[str, Any]) -> bool:
        """缓存球员价格数据"""
        return await self.set("price_current", player_slug, rarity, value=price_data)
    
    async def get_player_price(self, player_slug: str, rarity: str) -> Optional[Dict[str, Any]]:
        """获取缓存的球员价格"""
        return await self.get("price_current", player_slug, rarity)
    
    async def cache_search_results(self, search_type: str, search_hash: str, results: List[Dict[str, Any]]) -> bool:
        """缓存搜索结果"""
        cache_key = f"search_{search_type}" if search_type in ["u23", "players"] else "search_players"
        return await self.set(cache_key, search_hash, value=results)
    
    async def get_search_results(self, search_type: str, search_hash: str) -> Optional[List[Dict[str, Any]]]:
        """获取缓存的搜索结果"""
        cache_key = f"search_{search_type}" if search_type in ["u23", "players"] else "search_players"
        return await self.get(cache_key, search_hash)
    
    def generate_search_hash(self, search_params: Dict[str, Any]) -> str:
        """生成搜索参数的哈希值用作缓存键"""
        # 排序参数确保一致性
        sorted_params = json.dumps(search_params, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(sorted_params.encode('utf-8')).hexdigest()[:16]


# 全局缓存实例
_cache_instance: Optional[CacheService] = None

async def get_cache_service(redis_url: Optional[str] = None) -> CacheService:
    """获取缓存服务实例"""
    global _cache_instance
    
    if _cache_instance is None:
        _cache_instance = CacheService(redis_url)
        
        # 测试连接
        try:
            await _cache_instance.redis.ping()
            logging.getLogger(__name__).info("Cache service connected to Redis")
        except Exception as e:
            logging.getLogger(__name__).error(f"Failed to connect to Redis: {e}")
            raise
    
    return _cache_instance


async def cleanup_cache_service():
    """清理缓存服务资源"""
    global _cache_instance
    if _cache_instance:
        await _cache_instance.close()
        _cache_instance = None