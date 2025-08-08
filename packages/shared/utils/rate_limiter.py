"""
API请求限制管理器
实现令牌桶算法进行API请求频率控制
"""

import asyncio
import time
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class RateLimitConfig:
    """请求限制配置"""
    max_requests: int
    time_window: int  # 时间窗口（秒）
    burst_allowance: float = 1.2  # 突发请求允许倍数


class RateLimiter:
    """
    基于令牌桶算法的请求限制器
    
    支持：
    - 平滑的请求限制
    - 突发请求处理
    - 多个API端点独立限制
    - 异步等待机制
    """
    
    def __init__(self, max_requests: int, time_window: int, burst_allowance: float = 1.2):
        self.max_requests = max_requests
        self.time_window = time_window
        self.burst_allowance = burst_allowance
        
        # 令牌桶参数
        self.bucket_size = int(max_requests * burst_allowance)
        self.refill_rate = max_requests / time_window  # 每秒补充的令牌数
        
        # 当前状态
        self.tokens = self.bucket_size
        self.last_refill_time = time.time()
        self._lock = asyncio.Lock()
        
        # 统计信息
        self.total_requests = 0
        self.rejected_requests = 0
        self.avg_wait_time = 0.0
    
    async def acquire(self, tokens_needed: int = 1) -> bool:
        """
        获取令牌，如果不足则等待
        
        Args:
            tokens_needed: 需要的令牌数量
            
        Returns:
            True if acquired successfully
        """
        async with self._lock:
            wait_start = time.time()
            
            while True:
                self._refill_tokens()
                
                if self.tokens >= tokens_needed:
                    self.tokens -= tokens_needed
                    self.total_requests += 1
                    
                    # 更新等待时间统计
                    wait_time = time.time() - wait_start
                    if self.total_requests > 1:
                        self.avg_wait_time = (
                            (self.avg_wait_time * (self.total_requests - 1) + wait_time) 
                            / self.total_requests
                        )
                    else:
                        self.avg_wait_time = wait_time
                    
                    return True
                
                # 计算需要等待的时间
                tokens_deficit = tokens_needed - self.tokens
                wait_time = tokens_deficit / self.refill_rate
                
                # 限制最大等待时间
                wait_time = min(wait_time, 60.0)  # 最多等待60秒
                
                await asyncio.sleep(min(wait_time, 1.0))  # 每次最多等待1秒，然后重新检查
    
    def _refill_tokens(self):
        """补充令牌桶中的令牌"""
        now = time.time()
        time_passed = now - self.last_refill_time
        
        if time_passed > 0:
            tokens_to_add = time_passed * self.refill_rate
            self.tokens = min(self.bucket_size, self.tokens + tokens_to_add)
            self.last_refill_time = now
    
    def try_acquire(self, tokens_needed: int = 1) -> bool:
        """
        尝试获取令牌，不等待
        
        Args:
            tokens_needed: 需要的令牌数量
            
        Returns:
            True if acquired, False if insufficient tokens
        """
        self._refill_tokens()
        
        if self.tokens >= tokens_needed:
            self.tokens -= tokens_needed
            self.total_requests += 1
            return True
        else:
            self.rejected_requests += 1
            return False
    
    def get_remaining_requests(self) -> int:
        """获取剩余可用请求数"""
        self._refill_tokens()
        return int(self.tokens)
    
    def get_time_until_next_token(self) -> float:
        """获取下一个令牌可用的时间（秒）"""
        if self.tokens >= 1:
            return 0.0
        return (1 - self.tokens) / self.refill_rate
    
    def get_stats(self) -> Dict[str, float]:
        """获取限制器统计信息"""
        success_rate = (
            (self.total_requests - self.rejected_requests) / self.total_requests
            if self.total_requests > 0 else 1.0
        )
        
        return {
            "total_requests": self.total_requests,
            "rejected_requests": self.rejected_requests,
            "success_rate": success_rate,
            "avg_wait_time": self.avg_wait_time,
            "current_tokens": self.tokens,
            "bucket_size": self.bucket_size,
            "refill_rate": self.refill_rate,
            "time_until_next_token": self.get_time_until_next_token()
        }
    
    def reset(self):
        """重置限制器状态"""
        self.tokens = self.bucket_size
        self.last_refill_time = time.time()
        self.total_requests = 0
        self.rejected_requests = 0
        self.avg_wait_time = 0.0


class MultiEndpointRateLimiter:
    """
    多端点请求限制管理器
    
    为不同的API端点维护独立的请求限制
    """
    
    def __init__(self):
        self._limiters: Dict[str, RateLimiter] = {}
        self._default_config = RateLimitConfig(max_requests=100, time_window=60)
    
    def add_endpoint(
        self, 
        endpoint: str, 
        max_requests: int, 
        time_window: int,
        burst_allowance: float = 1.2
    ):
        """添加端点限制配置"""
        self._limiters[endpoint] = RateLimiter(
            max_requests=max_requests,
            time_window=time_window,
            burst_allowance=burst_allowance
        )
    
    async def acquire(self, endpoint: str, tokens_needed: int = 1) -> bool:
        """为指定端点获取令牌"""
        if endpoint not in self._limiters:
            # 使用默认配置
            self._limiters[endpoint] = RateLimiter(
                max_requests=self._default_config.max_requests,
                time_window=self._default_config.time_window
            )
        
        return await self._limiters[endpoint].acquire(tokens_needed)
    
    def try_acquire(self, endpoint: str, tokens_needed: int = 1) -> bool:
        """为指定端点尝试获取令牌"""
        if endpoint not in self._limiters:
            self._limiters[endpoint] = RateLimiter(
                max_requests=self._default_config.max_requests,
                time_window=self._default_config.time_window
            )
        
        return self._limiters[endpoint].try_acquire(tokens_needed)
    
    def get_stats(self) -> Dict[str, Dict[str, float]]:
        """获取所有端点的统计信息"""
        return {
            endpoint: limiter.get_stats()
            for endpoint, limiter in self._limiters.items()
        }
    
    def get_endpoint_stats(self, endpoint: str) -> Optional[Dict[str, float]]:
        """获取指定端点的统计信息"""
        if endpoint in self._limiters:
            return self._limiters[endpoint].get_stats()
        return None
    
    def reset_endpoint(self, endpoint: str):
        """重置指定端点的限制器"""
        if endpoint in self._limiters:
            self._limiters[endpoint].reset()
    
    def reset_all(self):
        """重置所有端点的限制器"""
        for limiter in self._limiters.values():
            limiter.reset()


# 全局多端点限制器实例
_global_limiter: Optional[MultiEndpointRateLimiter] = None

def get_global_rate_limiter() -> MultiEndpointRateLimiter:
    """获取全局请求限制器"""
    global _global_limiter
    if _global_limiter is None:
        _global_limiter = MultiEndpointRateLimiter()
        
        # 预配置Sorare API端点
        _global_limiter.add_endpoint("sorare_graphql", 100, 60, 1.2)
        _global_limiter.add_endpoint("sorare_auth", 10, 60, 1.0)
        
    return _global_limiter