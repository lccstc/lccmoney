"""
Sorare API配置管理
包含环境变量读取、配置验证和默认值设置
"""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import logging


class Environment(Enum):
    """环境类型枚举"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


@dataclass
class DatabaseConfig:
    """数据库配置"""
    # PostgreSQL配置
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "sorare_terminal"
    postgres_user: str = "postgres"
    postgres_password: str = ""
    postgres_max_connections: int = 20
    
    # ClickHouse配置
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 8123
    clickhouse_db: str = "sorare_analytics"
    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    
    # Redis配置
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    redis_max_connections: int = 10


@dataclass
class SorareAPIConfig:
    """Sorare API配置"""
    api_url: str = "https://api.sorare.com/graphql"
    api_key: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    
    # 请求限制配置
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # 秒
    burst_allowance: float = 1.2
    
    # 缓存配置
    enable_caching: bool = True
    cache_ttl_default: int = 300  # 5分钟
    
    # 特定数据的缓存TTL
    cache_ttl_player: int = 300    # 球员基础数据: 5分钟
    cache_ttl_price: int = 60      # 价格数据: 1分钟 (满足FR2<2分钟要求)
    cache_ttl_ai_scores: int = 3600  # AI评分: 1小时
    cache_ttl_market: int = 30     # 市场数据: 30秒


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: Optional[str] = None
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    
    # 特定logger配置
    disable_urllib3_warnings: bool = True
    api_request_logging: bool = True


@dataclass
class PerformanceConfig:
    """性能配置"""
    # 并发配置
    max_concurrent_requests: int = 10
    max_concurrent_players: int = 50
    
    # 超时配置
    http_connect_timeout: int = 5
    http_read_timeout: int = 30
    
    # 批处理配置
    batch_size_players: int = 20
    batch_size_prices: int = 10
    
    # 内存管理
    max_cache_size_mb: int = 100
    enable_memory_monitoring: bool = True


@dataclass
class AppConfig:
    """应用总配置"""
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    app_name: str = "Sorare Professional Terminal"
    app_version: str = "2.1.0"
    
    # 子配置
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    sorare_api: SorareAPIConfig = field(default_factory=SorareAPIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    
    # 功能开关
    features: Dict[str, bool] = field(default_factory=lambda: {
        "u23_discovery": True,
        "price_monitoring": True,
        "performance_analytics": True,
        "ai_predictions": True,
        "real_time_updates": True,
        "advanced_caching": True,
    })
    
    def __post_init__(self):
        """配置后处理"""
        # 根据环境调整配置
        if self.environment == Environment.DEVELOPMENT:
            self.debug = True
            self.logging.level = "DEBUG"
            self.sorare_api.enable_caching = True
        elif self.environment == Environment.PRODUCTION:
            self.debug = False
            self.logging.level = "INFO"
            self.logging.file_path = "/var/log/sorare-terminal.log"
    
    def validate(self) -> bool:
        """验证配置有效性"""
        errors = []
        
        # 验证API密钥
        if not self.sorare_api.api_key:
            if self.environment == Environment.PRODUCTION:
                errors.append("API key is required in production environment")
            else:
                logging.warning("No Sorare API key provided - some features may not work")
        
        # 验证数据库连接信息
        if not self.database.postgres_host:
            errors.append("PostgreSQL host is required")
        
        if not self.database.redis_host:
            errors.append("Redis host is required")
        
        # 验证性能配置
        if self.performance.max_concurrent_requests < 1:
            errors.append("max_concurrent_requests must be at least 1")
        
        if self.sorare_api.rate_limit_requests < 1:
            errors.append("rate_limit_requests must be at least 1")
        
        if errors:
            for error in errors:
                logging.error(f"Configuration error: {error}")
            return False
        
        return True
    
    def get_database_url(self, db_type: str = "postgres") -> str:
        """获取数据库连接URL"""
        if db_type == "postgres":
            return (
                f"postgresql://{self.database.postgres_user}:{self.database.postgres_password}"
                f"@{self.database.postgres_host}:{self.database.postgres_port}"
                f"/{self.database.postgres_db}"
            )
        elif db_type == "clickhouse":
            return (
                f"clickhouse://{self.database.clickhouse_user}:{self.database.clickhouse_password}"
                f"@{self.database.clickhouse_host}:{self.database.clickhouse_port}"
                f"/{self.database.clickhouse_db}"
            )
        elif db_type == "redis":
            auth_part = f":{self.database.redis_password}@" if self.database.redis_password else ""
            return (
                f"redis://{auth_part}{self.database.redis_host}:{self.database.redis_port}"
                f"/{self.database.redis_db}"
            )
        else:
            raise ValueError(f"Unknown database type: {db_type}")


class ConfigLoader:
    """配置加载器"""
    
    @staticmethod
    def from_environment() -> AppConfig:
        """从环境变量加载配置"""
        config = AppConfig()
        
        # 环境设置
        env_name = os.getenv("ENVIRONMENT", "development").lower()
        try:
            config.environment = Environment(env_name)
        except ValueError:
            logging.warning(f"Invalid environment '{env_name}', using development")
            config.environment = Environment.DEVELOPMENT
        
        config.debug = os.getenv("DEBUG", "false").lower() in ("true", "1", "yes")
        
        # Sorare API配置
        config.sorare_api.api_key = os.getenv("SORARE_API_KEY")
        config.sorare_api.api_url = os.getenv("SORARE_API_URL", config.sorare_api.api_url)
        config.sorare_api.timeout = int(os.getenv("SORARE_API_TIMEOUT", config.sorare_api.timeout))
        config.sorare_api.max_retries = int(os.getenv("SORARE_MAX_RETRIES", config.sorare_api.max_retries))
        
        # 请求限制配置
        config.sorare_api.rate_limit_requests = int(os.getenv("SORARE_RATE_LIMIT", config.sorare_api.rate_limit_requests))
        config.sorare_api.rate_limit_window = int(os.getenv("SORARE_RATE_WINDOW", config.sorare_api.rate_limit_window))
        
        # 数据库配置
        config.database.postgres_host = os.getenv("POSTGRES_HOST", config.database.postgres_host)
        config.database.postgres_port = int(os.getenv("POSTGRES_PORT", config.database.postgres_port))
        config.database.postgres_db = os.getenv("POSTGRES_DB", config.database.postgres_db)
        config.database.postgres_user = os.getenv("POSTGRES_USER", config.database.postgres_user)
        config.database.postgres_password = os.getenv("POSTGRES_PASSWORD", config.database.postgres_password)
        
        config.database.clickhouse_host = os.getenv("CLICKHOUSE_HOST", config.database.clickhouse_host)
        config.database.clickhouse_port = int(os.getenv("CLICKHOUSE_PORT", config.database.clickhouse_port))
        config.database.clickhouse_db = os.getenv("CLICKHOUSE_DB", config.database.clickhouse_db)
        config.database.clickhouse_user = os.getenv("CLICKHOUSE_USER", config.database.clickhouse_user)
        config.database.clickhouse_password = os.getenv("CLICKHOUSE_PASSWORD", config.database.clickhouse_password)
        
        config.database.redis_host = os.getenv("REDIS_HOST", config.database.redis_host)
        config.database.redis_port = int(os.getenv("REDIS_PORT", config.database.redis_port))
        config.database.redis_db = int(os.getenv("REDIS_DB", config.database.redis_db))
        config.database.redis_password = os.getenv("REDIS_PASSWORD")
        
        # 日志配置
        config.logging.level = os.getenv("LOG_LEVEL", config.logging.level).upper()
        config.logging.file_path = os.getenv("LOG_FILE_PATH")
        
        # 性能配置
        config.performance.max_concurrent_requests = int(os.getenv("MAX_CONCURRENT_REQUESTS", config.performance.max_concurrent_requests))
        config.performance.batch_size_players = int(os.getenv("BATCH_SIZE_PLAYERS", config.performance.batch_size_players))
        
        # 功能开关
        config.features["u23_discovery"] = os.getenv("ENABLE_U23_DISCOVERY", "true").lower() in ("true", "1", "yes")
        config.features["price_monitoring"] = os.getenv("ENABLE_PRICE_MONITORING", "true").lower() in ("true", "1", "yes")
        config.features["real_time_updates"] = os.getenv("ENABLE_REAL_TIME", "true").lower() in ("true", "1", "yes")
        
        return config
    
    @staticmethod
    def from_file(file_path: str) -> AppConfig:
        """从配置文件加载配置"""
        # 这里可以实现从JSON/YAML文件加载配置
        # 暂时返回环境变量配置
        return ConfigLoader.from_environment()


# 全局配置实例
_config_instance: Optional[AppConfig] = None

def get_config() -> AppConfig:
    """获取全局配置实例"""
    global _config_instance
    
    if _config_instance is None:
        _config_instance = ConfigLoader.from_environment()
        
        # 验证配置
        if not _config_instance.validate():
            raise RuntimeError("Configuration validation failed")
        
        # 设置日志
        setup_logging(_config_instance.logging)
    
    return _config_instance


def setup_logging(logging_config: LoggingConfig):
    """设置日志配置"""
    import logging as python_logging
    from logging.handlers import RotatingFileHandler
    
    # 设置根logger级别
    python_logging.getLogger().setLevel(logging_config.level)
    
    # 创建格式化器
    formatter = python_logging.Formatter(logging_config.format)
    
    # 控制台handler
    console_handler = python_logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging_config.level)
    
    # 获取根logger
    root_logger = python_logging.getLogger()
    root_logger.addHandler(console_handler)
    
    # 文件handler (如果配置了文件路径)
    if logging_config.file_path:
        file_handler = RotatingFileHandler(
            logging_config.file_path,
            maxBytes=logging_config.max_file_size,
            backupCount=logging_config.backup_count
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging_config.level)
        root_logger.addHandler(file_handler)
    
    # 禁用urllib3警告 (如果配置)
    if logging_config.disable_urllib3_warnings:
        python_logging.getLogger("urllib3").setLevel(python_logging.ERROR)
    
    # API请求日志
    if logging_config.api_request_logging:
        api_logger = python_logging.getLogger("sorare_api")
        api_logger.setLevel("DEBUG" if logging_config.level == "DEBUG" else "INFO")


def reload_config():
    """重新加载配置"""
    global _config_instance
    _config_instance = None
    return get_config()