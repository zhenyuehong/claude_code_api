"""
Claude Code API配置管理
"""

import os
from typing import Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


@dataclass
class DatabaseConfig:
    """数据库配置"""
    host: str = os.getenv('DB_HOST', 'localhost')
    port: int = int(os.getenv('DB_PORT', '5432'))
    name: str = os.getenv('DB_NAME', 'claude_api')
    user: str = os.getenv('DB_USER', 'postgres')
    password: str = os.getenv('DB_PASSWORD', '')
    url: Optional[str] = os.getenv('DATABASE_URL')


@dataclass
class RedisConfig:
    """Redis配置"""
    host: str = os.getenv('REDIS_HOST', 'localhost')
    port: int = int(os.getenv('REDIS_PORT', '6379'))
    db: int = int(os.getenv('REDIS_DB', '0'))
    password: Optional[str] = os.getenv('REDIS_PASSWORD')
    url: Optional[str] = os.getenv('REDIS_URL')


@dataclass
class ClaudeConfig:
    """Claude Code配置"""
    api_key: str = os.getenv('CLAUDE_API_KEY', '')
    base_url: str = os.getenv('CLAUDE_BASE_URL', 'https://api.anthropic.com')
    default_timeout: int = int(os.getenv('CLAUDE_DEFAULT_TIMEOUT', '60'))
    max_retries: int = int(os.getenv('CLAUDE_MAX_RETRIES', '3'))
    retry_delay: float = float(os.getenv('CLAUDE_RETRY_DELAY', '1.0'))
    max_concurrent: int = int(os.getenv('CLAUDE_MAX_CONCURRENT', '10'))


@dataclass
class APIConfig:
    """API服务配置"""
    host: str = os.getenv('API_HOST', '0.0.0.0')
    port: int = int(os.getenv('API_PORT', '5000'))
    debug: bool = os.getenv('API_DEBUG', 'False').lower() == 'true'
    secret_key: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    max_content_length: int = int(os.getenv('MAX_CONTENT_LENGTH', str(16 * 1024 * 1024)))  # 16MB


@dataclass
class RateLimitConfig:
    """速率限制配置"""
    per_minute: int = int(os.getenv('RATE_LIMIT_PER_MINUTE', '100'))
    per_hour: int = int(os.getenv('RATE_LIMIT_PER_HOUR', '1000'))
    per_day: int = int(os.getenv('RATE_LIMIT_PER_DAY', '10000'))


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = os.getenv('LOG_LEVEL', 'INFO')
    file_path: str = os.getenv('LOG_FILE', 'logs/claude_api.log')
    max_bytes: int = int(os.getenv('LOG_MAX_BYTES', str(10 * 1024 * 1024)))  # 10MB
    backup_count: int = int(os.getenv('LOG_BACKUP_COUNT', '10'))
    encoding: str = os.getenv('LOG_ENCODING', 'utf-8')
    format: str = os.getenv(
        'LOG_FORMAT',
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    )


@dataclass
class SecurityConfig:
    """安全配置"""
    cors_origins: str = os.getenv('CORS_ORIGINS', '*')
    allowed_methods: str = os.getenv('CORS_METHODS', 'GET,POST,PUT,DELETE,OPTIONS')
    allowed_headers: str = os.getenv('CORS_HEADERS', 'Content-Type,Authorization')
    max_request_size: int = int(os.getenv('MAX_REQUEST_SIZE', str(16 * 1024 * 1024)))  # 16MB


class Config:
    """主配置类"""

    def __init__(self, env: str = 'development'):
        self.env = env
        self.load_config()

    def load_config(self):
        """加载配置"""
        # 基础配置
        self.env = os.getenv('FLASK_ENV', 'development')
        self.testing = os.getenv('TESTING', 'False').lower() == 'true'

        # 子配置
        self.database = DatabaseConfig()
        self.redis = RedisConfig()
        self.claude = ClaudeConfig()
        self.api = APIConfig()
        self.rate_limit = RateLimitConfig()
        self.logging = LoggingConfig()
        self.security = SecurityConfig()

        # 验证必需的配置
        self._validate_config()

    def _validate_config(self):
        """验证配置"""
        if self.env == 'production':
            # 生产环境必须配置
            required_vars = [
                ('CLAUDE_API_KEY', self.claude.api_key),
                ('SECRET_KEY', self.api.secret_key),
            ]

            missing_vars = [var for var, value in required_vars if not value]
            if missing_vars:
                raise ValueError(f"生产环境缺少必需的环境变量: {', '.join(missing_vars)}")

            # 检查默认值
            if self.api.secret_key == 'dev-secret-key-change-in-production':
                raise ValueError("生产环境必须设置SECRET_KEY")

        # Claude API密钥验证
        if not self.claude.api_key:
            print("警告: 未设置CLAUDE_API_KEY，部分功能可能不可用")

    def to_flask_config(self) -> Dict[str, Any]:
        """转换为Flask配置格式"""
        return {
            # Flask基础配置
            'ENV': self.env,
            'TESTING': self.testing,
            'DEBUG': self.api.debug,
            'SECRET_KEY': self.api.secret_key,
            'MAX_CONTENT_LENGTH': self.api.max_content_length,

            # API配置
            'API_HOST': self.api.host,
            'API_PORT': self.api.port,

            # Claude配置
            'CLAUDE_API_KEY': self.claude.api_key,
            'CLAUDE_BASE_URL': self.claude.base_url,
            'DEFAULT_TIMEOUT': self.claude.default_timeout,
            'MAX_RETRIES': self.claude.max_retries,
            'CLAUDE_MAX_CONCURRENT': self.claude.max_concurrent,

            # 速率限制
            'RATE_LIMIT_PER_MINUTE': self.rate_limit.per_minute,
            'RATE_LIMIT_PER_HOUR': self.rate_limit.per_hour,
            'RATE_LIMIT_PER_DAY': self.rate_limit.per_day,

            # 日志配置
            'LOG_LEVEL': self.logging.level,
            'LOG_FILE': self.logging.file_path,
            'LOG_MAX_BYTES': self.logging.max_bytes,
            'LOG_BACKUP_COUNT': self.logging.backup_count,
            'LOG_ENCODING': self.logging.encoding,
            'LOG_FORMAT': self.logging.format,

            # 安全配置
            'CORS_ORIGINS': self.security.cors_origins,
            'CORS_METHODS': self.security.allowed_methods,
            'CORS_HEADERS': self.security.allowed_headers,

            # 数据库配置
            'DATABASE_URL': self.database.url,
            'REDIS_URL': self.redis.url,
        }

    def get_database_url(self) -> str:
        """获取数据库连接URL"""
        if self.database.url:
            return self.database.url

        return (
            f"postgresql://{self.database.user}:{self.database.password}"
            f"@{self.database.host}:{self.database.port}/{self.database.name}"
        )

    def get_redis_url(self) -> str:
        """获取Redis连接URL"""
        if self.redis.url:
            return self.redis.url

        auth_part = f":{self.redis.password}@" if self.redis.password else ""
        return f"redis://{auth_part}{self.redis.host}:{self.redis.port}/{self.redis.db}"

    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.env == 'production'

    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.env == 'development'

    def is_testing(self) -> bool:
        """是否为测试环境"""
        return self.testing or self.env == 'testing'

    def print_config_summary(self):
        """打印配置摘要（隐藏敏感信息）"""
        print("=" * 50)
        print("Claude Code API 配置摘要")
        print("=" * 50)
        print(f"环境: {self.env}")
        print(f"API服务: {self.api.host}:{self.api.port}")
        print(f"调试模式: {self.api.debug}")
        print(f"Claude API密钥: {'已设置' if self.claude.api_key else '未设置'}")
        print(f"Claude Base URL: {self.claude.base_url}")
        print(f"默认超时: {self.claude.default_timeout}秒")
        print(f"最大重试: {self.claude.max_retries}次")
        print(f"速率限制: {self.rate_limit.per_minute}/分钟")
        print(f"日志级别: {self.logging.level}")
        print(f"数据库: {self.database.host}:{self.database.port}/{self.database.name}")
        print(f"Redis: {self.redis.host}:{self.redis.port}/{self.redis.db}")
        print("=" * 50)


def create_config(env: str = None) -> Config:
    """创建配置实例"""
    if env is None:
        env = os.getenv('FLASK_ENV', 'development')

    return Config(env)


# 预定义的环境配置
class DevelopmentConfig(Config):
    """开发环境配置"""
    def __init__(self):
        super().__init__('development')
        self.api.debug = True
        self.logging.level = 'DEBUG'


class TestingConfig(Config):
    """测试环境配置"""
    def __init__(self):
        super().__init__('testing')
        self.testing = True
        self.api.debug = False
        self.claude.api_key = 'test-key'
        self.logging.level = 'WARNING'


class ProductionConfig(Config):
    """生产环境配置"""
    def __init__(self):
        super().__init__('production')
        self.api.debug = False
        self.logging.level = 'INFO'


# 配置映射
config_map = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(env: str = None) -> Config:
    """获取配置实例"""
    if env is None:
        env = os.getenv('FLASK_ENV', 'development')

    config_class = config_map.get(env, config_map['default'])
    return config_class()


# 示例环境变量文件内容
EXAMPLE_ENV = """
# Claude Code API 环境变量配置示例

# 环境设置
FLASK_ENV=development
TESTING=False

# API服务配置
API_HOST=0.0.0.0
API_PORT=5000
API_DEBUG=False
SECRET_KEY=your-secret-key-here
MAX_CONTENT_LENGTH=16777216

# Claude Code配置
CLAUDE_API_KEY=your-claude-api-key-here
CLAUDE_BASE_URL=https://api.anthropic.com
CLAUDE_DEFAULT_TIMEOUT=60
CLAUDE_MAX_RETRIES=3
CLAUDE_RETRY_DELAY=1.0
CLAUDE_MAX_CONCURRENT=10

# 速率限制配置
RATE_LIMIT_PER_MINUTE=100
RATE_LIMIT_PER_HOUR=1000
RATE_LIMIT_PER_DAY=10000

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/claude_api.log
LOG_MAX_BYTES=10485760
LOG_BACKUP_COUNT=10
LOG_ENCODING=utf-8

# 安全配置
CORS_ORIGINS=*
CORS_METHODS=GET,POST,PUT,DELETE,OPTIONS
CORS_HEADERS=Content-Type,Authorization
MAX_REQUEST_SIZE=16777216

# 数据库配置（如果需要）
DB_HOST=localhost
DB_PORT=5432
DB_NAME=claude_api
DB_USER=postgres
DB_PASSWORD=your-db-password
DATABASE_URL=postgresql://postgres:your-db-password@localhost:5432/claude_api

# Redis配置（如果需要）
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=your-redis-password
REDIS_URL=redis://:your-redis-password@localhost:6379/0
"""


def create_example_env():
    """创建示例环境变量文件"""
    env_file = '.env.example'
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write(EXAMPLE_ENV.strip())
    print(f"已创建示例环境变量文件: {env_file}")