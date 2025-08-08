#!/usr/bin/env python3
"""
Sorare Professional Terminal - FastAPI 后端服务
集成 Sentry 监控和错误追踪
"""

import os
import sys
import time
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import sentry_sdk
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 导入 Sentry 配置
from packages.shared.services.sentry_config import init_sentry, SentryMonitoring


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    print("启动后端服务...")
    init_sentry()
    yield
    # 关闭时清理
    print("关闭后端服务...")


# 创建 FastAPI 应用
app = FastAPI(
    title="Sorare Professional Terminal API",
    description="专业足球卡牌交易终端后端服务",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
allowed_origins = [
    "http://localhost:3000",  # 开发环境
    "https://sorare.hyt66.com",  # 生产环境
    "https://hyt66.com"  # 主域名
]

# 根据环境动态配置CORS
if os.getenv('ENVIRONMENT') == 'production':
    allowed_origins = [
        "https://sorare.hyt66.com",
        "https://hyt66.com"
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def track_requests(request: Request, call_next):
    """请求追踪中间件"""
    start_time = time.time()
    
    # 设置请求上下文
    request_id = f"{int(time.time() * 1000)}-{id(request)}"
    SentryMonitoring.set_request_context(
        request_id=request_id,
        endpoint=str(request.url.path),
        method=request.method
    )
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        
        # 跟踪 API 调用
        SentryMonitoring.track_api_call(
            endpoint=request.url.path,
            method=request.method,
            status_code=response.status_code,
            duration=duration
        )
        
        return response
        
    except Exception as e:
        duration = time.time() - start_time
        
        # 跟踪错误
        SentryMonitoring.track_api_call(
            endpoint=request.url.path,
            method=request.method,
            status_code=500,
            duration=duration
        )
        
        # 重新抛出异常让 Sentry 捕获
        raise e


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Sorare Professional Terminal API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/api/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": "sorare-terminal-backend"
    }


@app.get("/sentry-debug")
async def trigger_error():
    """触发错误用于测试 Sentry（仅开发环境）"""
    if os.getenv('ENVIRONMENT') == 'production':
        raise HTTPException(status_code=404, detail="Not found")
    
    # 添加一些上下文信息
    SentryMonitoring.track_business_error(
        error_type="test_error",
        message="这是一个测试错误",
        context={
            "test_mode": True,
            "triggered_by": "manual_test"
        }
    )
    
    # 触发除零错误
    division_by_zero = 1 / 0
    return {"message": "This should never be reached"}


@app.get("/api/test/slow-endpoint")
async def slow_endpoint():
    """慢端点测试（用于性能监控测试）"""
    import asyncio
    
    # 模拟慢操作
    await asyncio.sleep(2.5)
    
    return {
        "message": "这是一个慢端点",
        "duration": "2.5秒",
        "purpose": "测试性能监控"
    }


@app.get("/api/test/database-error")
async def database_error():
    """模拟数据库错误"""
    try:
        # 模拟数据库操作
        start_time = time.time()
        
        # 假装查询失败
        raise Exception("Connection to database failed")
        
    except Exception as e:
        duration = time.time() - start_time
        
        # 跟踪数据库错误
        SentryMonitoring.track_database_query(
            query_type="SELECT",
            duration=duration,
            success=False
        )
        
        # 跟踪业务错误
        SentryMonitoring.track_business_error(
            error_type="database_connection",
            message="数据库连接失败",
            context={
                "operation": "select_players",
                "error": str(e)
            }
        )
        
        raise HTTPException(status_code=500, detail="数据库连接失败")


@app.get("/api/test/external-api-error")
async def external_api_error():
    """模拟外部API错误"""
    import random
    
    start_time = time.time()
    success = random.choice([True, False])
    duration = random.uniform(0.5, 3.0)
    
    # 模拟 API 调用延迟
    import asyncio
    await asyncio.sleep(duration)
    
    # 跟踪 Sorare API 调用
    SentryMonitoring.track_sorare_api_call(
        endpoint="/graphql/players",
        success=success,
        duration=duration
    )
    
    if not success:
        raise HTTPException(status_code=503, detail="Sorare API 不可用")
    
    return {
        "message": "Sorare API 调用成功",
        "duration": f"{duration:.2f}秒",
        "data": {
            "players_count": random.randint(10, 100)
        }
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    # Sentry 会自动捕获未处理的异常
    # 这里只需要返回用户友好的错误信息
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "message": "请稍后重试或联系技术支持",
            "request_id": f"{int(time.time() * 1000)}-{id(request)}"
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    # 开发环境配置
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )