"""
Sorare GraphQL API客户端服务
实现与Sorare官方GraphQL API的集成，包含认证、请求限制和错误处理
"""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta

import httpx
import json
from dataclasses import dataclass, field

from ..utils.rate_limiter import RateLimiter
from ..utils.validators import validate_graphql_response


@dataclass
class SorareClientConfig:
    """Sorare API客户端配置"""
    api_url: str = "https://api.sorare.com/graphql"
    api_key: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    rate_limit_requests: int = 100
    rate_limit_window: int = 60
    enable_caching: bool = True
    cache_ttl: int = 300


@dataclass
class GraphQLRequest:
    """GraphQL请求结构"""
    query: str
    variables: Optional[Dict[str, Any]] = None
    operation_name: Optional[str] = None


@dataclass 
class GraphQLResponse:
    """GraphQL响应结构"""
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[Dict[str, Any]]] = None
    extensions: Optional[Dict[str, Any]] = None
    
    @property
    def is_success(self) -> bool:
        """检查请求是否成功"""
        return self.errors is None and self.data is not None
    
    @property
    def error_messages(self) -> List[str]:
        """获取错误消息列表"""
        if not self.errors:
            return []
        return [error.get("message", "Unknown error") for error in self.errors]


class SorareAPIError(Exception):
    """Sorare API异常基类"""
    pass


class SorareRateLimitError(SorareAPIError):
    """API请求限制异常"""
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after


class SorareAuthenticationError(SorareAPIError):
    """API认证异常"""
    pass


class SorareClient:
    """
    Sorare GraphQL API客户端
    
    提供与Sorare官方API的完整集成，包含：
    - GraphQL查询执行
    - 认证管理
    - 请求限制控制
    - 自动重试机制
    - 错误处理和日志记录
    """
    
    def __init__(self, config: SorareClientConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.rate_limiter = RateLimiter(
            max_requests=config.rate_limit_requests,
            time_window=config.rate_limit_window
        )
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(config.timeout),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=50)
        )
        
        # 请求统计
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "cache_hits": 0,
            "last_request_time": None,
            "avg_response_time": 0.0
        }
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """关闭HTTP客户端连接"""
        await self.client.aclose()
    
    def _get_headers(self) -> Dict[str, str]:
        """构建请求头部"""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "SorareTerminal/2.1.0"
        }
        
        if self.config.api_key:
            headers["APIKEY"] = self.config.api_key
        
        return headers
    
    async def _execute_request(
        self, 
        request: GraphQLRequest
    ) -> GraphQLResponse:
        """执行GraphQL请求"""
        start_time = time.time()
        
        # 检查请求限制
        await self.rate_limiter.acquire()
        
        # 构建请求载荷
        payload = {
            "query": request.query,
            "variables": request.variables or {},
        }
        if request.operation_name:
            payload["operationName"] = request.operation_name
        
        try:
            response = await self.client.post(
                self.config.api_url,
                json=payload,
                headers=self._get_headers()
            )
            
            # 更新统计信息
            response_time = time.time() - start_time
            self._update_stats(response_time, success=True)
            
            # 解析响应
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                raise SorareRateLimitError(
                    "API rate limit exceeded", 
                    retry_after=retry_after
                )
            
            if response.status_code == 401:
                raise SorareAuthenticationError("Invalid API key or authentication failed")
            
            response.raise_for_status()
            response_data = response.json()
            
            # 验证响应格式
            validate_graphql_response(response_data)
            
            return GraphQLResponse(
                data=response_data.get("data"),
                errors=response_data.get("errors"),
                extensions=response_data.get("extensions")
            )
            
        except httpx.HTTPStatusError as e:
            self._update_stats(time.time() - start_time, success=False)
            self.logger.error(f"HTTP error during GraphQL request: {e}")
            raise SorareAPIError(f"HTTP {e.response.status_code}: {e.response.text}")
        
        except httpx.RequestError as e:
            self._update_stats(time.time() - start_time, success=False)  
            self.logger.error(f"Request error during GraphQL request: {e}")
            raise SorareAPIError(f"Request failed: {str(e)}")
        
        except json.JSONDecodeError as e:
            self._update_stats(time.time() - start_time, success=False)
            self.logger.error(f"Failed to decode JSON response: {e}")
            raise SorareAPIError("Invalid JSON response from API")
    
    async def query(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None,
        operation_name: Optional[str] = None,
        retry_count: int = 0
    ) -> GraphQLResponse:
        """
        执行GraphQL查询，包含重试机制
        
        Args:
            query: GraphQL查询字符串
            variables: 查询变量
            operation_name: 操作名称
            retry_count: 当前重试次数
        
        Returns:
            GraphQLResponse对象
        """
        request = GraphQLRequest(
            query=query,
            variables=variables,
            operation_name=operation_name
        )
        
        try:
            response = await self._execute_request(request)
            
            # 检查GraphQL错误
            if response.errors:
                error_msg = f"GraphQL query returned errors: {response.error_messages}"
                self.logger.warning(error_msg)
                
                # 检查是否有致命错误
                fatal_errors = ["Authentication failed", "Invalid API key", "Rate limit exceeded"]
                if any(fatal_error in str(response.errors) for fatal_error in fatal_errors):
                    raise SorareAPIError(f"Fatal GraphQL error: {response.error_messages}")
                
                # 非致命的错误返回响应让调用者处理
            
            return response
            
        except (SorareRateLimitError, SorareAPIError) as e:
            if retry_count < self.config.max_retries:
                delay = self.config.retry_delay * (2 ** retry_count)  # 指数退避
                
                if isinstance(e, SorareRateLimitError) and e.retry_after:
                    delay = max(delay, e.retry_after)
                
                self.logger.warning(
                    f"Request failed, retrying in {delay}s (attempt {retry_count + 1}/{self.config.max_retries}): {e}"
                )
                await asyncio.sleep(delay)
                return await self.query(query, variables, operation_name, retry_count + 1)
            else:
                self.logger.error(f"Request failed after {self.config.max_retries} retries: {e}")
                raise
    
    def _update_stats(self, response_time: float, success: bool):
        """更新请求统计信息"""
        self.stats["total_requests"] += 1
        if success:
            self.stats["successful_requests"] += 1
        else:
            self.stats["failed_requests"] += 1
        
        # 更新平均响应时间
        total_successful = self.stats["successful_requests"]
        if total_successful > 0:
            current_avg = self.stats["avg_response_time"]
            self.stats["avg_response_time"] = (
                (current_avg * (total_successful - 1)) + response_time
            ) / total_successful
        
        self.stats["last_request_time"] = datetime.now()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取客户端统计信息"""
        return {
            **self.stats,
            "success_rate": (
                self.stats["successful_requests"] / self.stats["total_requests"]
                if self.stats["total_requests"] > 0 else 0.0
            ),
            "rate_limit_remaining": self.rate_limiter.get_remaining_requests(),
        }
    
    # 便捷方法：常用查询
    
    async def get_player_complete(self, slug: str) -> GraphQLResponse:
        """获取完整球员信息"""
        from ..utils.graphql_queries import PLAYER_COMPLETE_QUERY
        return await self.query(
            PLAYER_COMPLETE_QUERY,
            {"slug": slug},
            "GetPlayerComplete"
        )
    
    async def get_player_price_history(
        self, 
        slug: str, 
        rarity: str = "LIMITED", 
        first: int = 50
    ) -> GraphQLResponse:
        """获取球员价格历史"""
        from ..utils.graphql_queries import PLAYER_PRICE_HISTORY_QUERY
        return await self.query(
            PLAYER_PRICE_HISTORY_QUERY,
            {"slug": slug, "rarity": rarity, "first": first},
            "GetPlayerPriceHistory"
        )
    
    async def discover_u23_players(
        self,
        competition_slugs: List[str],
        positions: Optional[List[str]] = None,
        max_age: int = 23,
        first: int = 20
    ) -> GraphQLResponse:
        """发现U23球员"""
        from ..utils.graphql_queries import DISCOVER_U23_PLAYERS_QUERY
        return await self.query(
            DISCOVER_U23_PLAYERS_QUERY,
            {
                "competitionSlugs": competition_slugs,
                "positions": positions,
                "maxAge": max_age,
                "first": first
            },
            "DiscoverU23Players"
        )
    
    async def monitor_player_prices(
        self,
        player_slugs: List[str],
        rarities: List[str] = None
    ) -> GraphQLResponse:
        """监控球员价格"""
        from ..utils.graphql_queries import MONITOR_PLAYER_PRICES_QUERY
        rarities = rarities or ["LIMITED", "RARE", "SUPER_RARE"]
        return await self.query(
            MONITOR_PLAYER_PRICES_QUERY,
            {
                "playerSlugs": player_slugs,
                "rarities": rarities
            },
            "MonitorPlayerPrices"
        )
    
    async def bulk_player_data(
        self,
        slugs: List[str],
        include_prices: bool = False
    ) -> GraphQLResponse:
        """批量获取球员数据"""
        from ..utils.graphql_queries import BULK_PLAYER_DATA_QUERY
        return await self.query(
            BULK_PLAYER_DATA_QUERY,
            {
                "slugs": slugs,
                "includePrices": include_prices
            },
            "BulkPlayerData"
        )


# 全局客户端实例（单例模式）
_client_instance: Optional[SorareClient] = None

def get_sorare_client(config: Optional[SorareClientConfig] = None) -> SorareClient:
    """获取Sorare客户端实例（单例模式）"""
    global _client_instance
    
    if _client_instance is None:
        if config is None:
            config = SorareClientConfig()
        _client_instance = SorareClient(config)
    
    return _client_instance


async def cleanup_sorare_client():
    """清理客户端资源"""
    global _client_instance
    if _client_instance:
        await _client_instance.close()
        _client_instance = None