#!/usr/bin/env python3
"""
Sentry监控配置
用于FastAPI后端的错误监控和性能追踪
"""

import os
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.asyncpg import AsyncPGIntegration
from sentry_sdk.integrations.httpx import HttpxIntegration
from sentry_sdk.integrations.logging import LoggingIntegration


def filter_sensitive_data(event, hint):
    """
    过滤敏感信息，防止泄露到Sentry
    """
    # 移除用户敏感数据
    if event.get('user'):
        event['user'].pop('email', None)
        event['user'].pop('ip_address', None)
        
    # 移除环境变量中的敏感信息
    if event.get('extra', {}).get('environ'):
        sensitive_keys = ['DATABASE_URL', 'API_KEY', 'SECRET', 'PASSWORD', 'TOKEN']
        environ = event['extra']['environ']
        for key in list(environ.keys()):
            if any(sensitive in key.upper() for sensitive in sensitive_keys):
                environ[key] = '[Filtered]'
    
    # 过滤请求体中的敏感数据
    if event.get('request', {}).get('data'):
        data = event['request']['data']
        if isinstance(data, dict):
            for key in list(data.keys()):
                if any(sensitive in key.lower() for sensitive in ['password', 'token', 'key']):
                    data[key] = '[Filtered]'
    
    return event


def init_sentry():
    """
    初始化Sentry监控
    """
    dsn = os.getenv('SENTRY_DSN')
    if not dsn:
        print("SENTRY_DSN未配置，跳过Sentry初始化")
        return
    
    environment = os.getenv('ENVIRONMENT', 'development')
    
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        
        # 性能监控配置
        traces_sample_rate=1.0 if environment == 'development' else 0.1,
        
        # 集成配置
        integrations=[
            # FastAPI集成
            FastApiIntegration(),
            
            # 日志集成
            LoggingIntegration(
                level=None,        # 不重复捕获日志
                event_level=None   # 不自动发送日志事件
            ),
        ],
        
        # 错误过滤
        before_send=filter_sensitive_data,
        
        # 采样配置
        sample_rate=1.0,
        
        # 发布信息
        release=os.getenv('APP_VERSION', 'dev')
    )
    
    print(f"Sentry已初始化 - 环境: {environment}")


class SentryMonitoring:
    """
    Sentry监控工具类
    """
    
    @staticmethod
    def track_api_call(endpoint: str, method: str, status_code: int, duration: float):
        """跟踪API调用"""
        sentry_sdk.add_breadcrumb(
            category='api',
            message=f"{method} {endpoint}",
            level='info' if status_code < 400 else 'error',
            data={
                'endpoint': endpoint,
                'method': method,
                'status_code': status_code,
                'duration_ms': round(duration * 1000, 2)
            }
        )
        
        # 慢API告警
        if duration > 2.0:
            sentry_sdk.capture_message(
                f"慢API调用: {method} {endpoint} ({duration:.2f}s)",
                level='warning'
            )
    
    @staticmethod
    def track_database_query(query_type: str, duration: float, success: bool):
        """跟踪数据库查询"""
        sentry_sdk.add_breadcrumb(
            category='database',
            message=f"DB {query_type}",
            level='info' if success else 'error',
            data={
                'query_type': query_type,
                'duration_ms': round(duration * 1000, 2),
                'success': success
            }
        )
        
        # 慢查询告警
        if duration > 1.0:
            sentry_sdk.capture_message(
                f"慢数据库查询: {query_type} ({duration:.2f}s)",
                level='warning'
            )
    
    @staticmethod
    def track_sorare_api_call(endpoint: str, success: bool, duration: float):
        """跟踪Sorare API调用"""
        sentry_sdk.add_breadcrumb(
            category='external_api',
            message=f"Sorare API: {endpoint}",
            level='info' if success else 'error',
            data={
                'endpoint': endpoint,
                'success': success,
                'duration_ms': round(duration * 1000, 2),
                'service': 'sorare'
            }
        )
    
    @staticmethod
    def track_business_error(error_type: str, message: str, context: dict = None):
        """跟踪业务错误"""
        sentry_sdk.capture_message(
            message,
            level='error',
            tags={
                'error_type': error_type,
                'component': 'business_logic'
            },
            extra=context or {}
        )
    
    @staticmethod
    def track_websocket_event(event_type: str, success: bool, data: dict = None):
        """跟踪WebSocket事件"""
        sentry_sdk.add_breadcrumb(
            category='websocket',
            message=f"WebSocket: {event_type}",
            level='info' if success else 'error',
            data={
                'event_type': event_type,
                'success': success,
                **(data or {})
            }
        )
    
    @staticmethod
    def set_user_context(user_id: str, session_id: str = None):
        """设置用户上下文"""
        sentry_sdk.set_user({
            "id": user_id,
            "session_id": session_id
        })
    
    @staticmethod
    def set_request_context(request_id: str, endpoint: str, method: str):
        """设置请求上下文"""
        sentry_sdk.set_context("request", {
            "request_id": request_id,
            "endpoint": endpoint,
            "method": method
        })