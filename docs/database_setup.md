# 数据库和Redis配置指南

## 配置说明

本API项目支持PostgreSQL数据库和Redis缓存，以下是详细的配置说明。

## PostgreSQL 配置

### 基础配置参数

| 参数 | 环境变量 | 默认值 | 说明 |
|------|------------|----------|------|
| 主机 | `DB_HOST` | `localhost` | 数据库服务器地址 |
| 端口 | `DB_PORT` | `5432` | 数据库端口 |
| 数据库名 | `DB_NAME` | `claude_api` | 数据库名称 |
| 用户名 | `DB_USER` | `postgres` | 数据库用户名 |
| 密码 | `DB_PASSWORD` | - | 数据库密码 |
| 连接URL | `DATABASE_URL` | - | 完整的数据库连接URL |

### 环境变量配置

```bash
# 方式1: 分别配置参数
DB_HOST=localhost
DB_PORT=5432
DB_NAME=claude_api
DB_USER=postgres
DB_PASSWORD=your-secure-password

# 方式2: 使用完整URL（推荐）
DATABASE_URL=postgresql://postgres:your-secure-password@localhost:5432/claude_api
```

### 配置优先级

1. **DATABASE_URL** (最高优先级)
2. **DB_HOST**, **DB_PORT**, **DB_NAME**, **DB_USER**, **DB_PASSWORD**

如果设置了`DATABASE_URL`，其他参数将被忽略。

### 连接URL格式

```bash
# 标准格式
postgresql://username:password@host:port/database

# 带SSL
postgresql://username:password@host:port/database?sslmode=require

# 连接池配置
postgresql://username:password@host:port/database?pool_size=20&max_overflow=30

# 完整示例
postgresql://claude_user:secure_pass_123@db.example.com:5432/claude_production?sslmode=require&pool_size=20
```

## Redis 配置

### 基础配置参数

| 参数 | 环境变量 | 默认值 | 说明 |
|------|------------|----------|------|
| 主机 | `REDIS_HOST` | `localhost` | Redis服务器地址 |
| 端口 | `REDIS_PORT` | `6379` | Redis端口 |
| 数据库号 | `REDIS_DB` | `0` | Redis数据库编号 |
| 密码 | `REDIS_PASSWORD` | - | Redis密码 |
| 连接URL | `REDIS_URL` | - | 完整的Redis连接URL |

### 环境变量配置

```bash
# 方式1: 分别配置参数
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=1
REDIS_PASSWORD=your-redis-password

# 方式2: 使用完整URL（推荐）
REDIS_URL=redis://:your-redis-password@localhost:6379/1
```

### 配置优先级

1. **REDIS_URL** (最高优先级)
2. **REDIS_HOST**, **REDIS_PORT**, **REDIS_DB**, **REDIS_PASSWORD**

### 连接URL格式

```bash
# 基本格式
redis://password@host:port/db

# 无密码
redis://localhost:6379/0

# 有密码
redis://:mypassword@localhost:6379/1

# 带SSL
rediss://:mypassword@secure-redis.example.com:6380/0

# 带数据库选择
redis://:mypassword@localhost:6379/2

# 完整示例
redis://:redis_secure_pass_123@redis.example.com:6379/2
```

## 开发环境配置

### 快速启动

```bash
# 1. 复制示例配置
cp .env.example .env

# 2. 编辑配置文件
nano .env
```

### 开发环境推荐配置

```bash
# .env 文件内容
# 数据库配置
DB_HOST=localhost
DB_PORT=5432
DB_NAME=claude_api_dev
DB_USER=postgres
DB_PASSWORD=dev_password_123
DATABASE_URL=postgresql://postgres:dev_password_123@localhost:5432/claude_api_dev

# Redis配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=1
REDIS_PASSWORD=dev_redis_123
REDIS_URL=redis://:dev_redis_123@localhost:6379/1
```

## 生产环境配置

### 生产环境推荐配置

```bash
# .env.production 文件内容
# 数据库配置
DB_HOST=your-production-db-host.com
DB_PORT=5432
DB_NAME=claude_api_prod
DB_USER=claude_prod_user
DB_PASSWORD=very_secure_production_password_456
DATABASE_URL=postgresql://claude_prod_user:very_secure_production_password_456@your-production-db-host.com:5432/claude_api_prod?sslmode=require&pool_size=50&max_overflow=100

# Redis配置
REDIS_HOST=your-production-redis.com
REDIS_PORT=6380
REDIS_DB=0
REDIS_PASSWORD=prod_redis_secure_789
REDIS_URL=rediss://:prod_redis_secure_789@your-production-redis.com:6380/0
```

### 安全建议

1. **使用强密码**：至少12位，包含大小写字母、数字和特殊字符
2. **启用SSL**：生产环境务必使用SSL连接
3. **连接池**：配置合适的连接池大小
4. **网络隔离**：数据库和Redis应部署在私有网络
5. **定期轮换**：定期更换数据库和Redis密码

## Docker配置

### docker-compose.yml 配置

```yaml
version: '3.8'

services:
  claude-code-api:
    build: .
    environment:
      - DATABASE_URL=postgresql://postgres:secure_password_123@postgres:5432/claude_api
      - REDIS_URL=redis://:redis_password_456@redis:6379/0
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=claude_api
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=secure_password_123
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass redis_password_456
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

volumes:
  postgres_data:
  redis_data:
```

## 数据库初始化

### 创建数据库和用户

```sql
-- 连接到PostgreSQL
psql -U postgres

-- 创建数据库
CREATE DATABASE claude_api;

-- 创建用户
CREATE USER claude_api_user WITH PASSWORD 'secure_password_123';

-- 授权
GRANT ALL PRIVILEGES ON DATABASE claude_api TO claude_api_user;

-- 退出
\q
```

### 表结构初始化（可选）

```sql
-- 任务表（如果需要持久化任务）
CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status VARCHAR(20) NOT NULL,
    prompt TEXT NOT NULL,
    options JSONB,
    result JSONB,
    error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_by VARCHAR(255)
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
```

## 配置验证

### 数据库连接测试

```python
import psycopg2
from urllib.parse import urlparse

def test_database_connection():
    # 从配置获取数据库URL
    db_url = os.getenv('DATABASE_URL')

    if not db_url:
        print("错误: 未设置DATABASE_URL")
        return False

    try:
        # 解析URL
        parsed = urlparse(db_url)

        # 连接数据库
        conn = psycopg2.connect(
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=parsed.path[1:],  # 去掉开头的 /
            user=parsed.username,
            password=parsed.password
        )

        # 测试查询
        with conn.cursor() as cursor:
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            print(f"数据库连接成功: {version[0]}")

        conn.close()
        return True

    except Exception as e:
        print(f"数据库连接失败: {e}")
        return False

# 运行测试
test_database_connection()
```

### Redis连接测试

```python
import redis
from urllib.parse import urlparse

def test_redis_connection():
    # 从配置获取Redis URL
    redis_url = os.getenv('REDIS_URL')

    if not redis_url:
        print("错误: 未设置REDIS_URL")
        return False

    try:
        # 解析URL
        parsed = urlparse(redis_url)

        # 连接Redis
        r = redis.Redis(
            host=parsed.hostname,
            port=parsed.port or 6379,
            password=parsed.password,
            db=int(parsed.path[1:]) if parsed.path else 0,
            decode_responses=True
        )

        # 测试连接
        result = r.ping()
        if result:
            print("Redis连接成功")

        r.close()
        return True

    except Exception as e:
        print(f"Redis连接失败: {e}")
        return False

# 运行测试
test_redis_connection()
```

## 故障排除

### 常见问题

1. **数据库连接被拒绝**
   ```
   错误: FATAL: password authentication failed for user "postgres"
   解决: 检查DB_USER和DB_PASSWORD配置
   ```

2. **数据库不存在**
   ```
   错误: FATAL: database "claude_api" does not exist
   解决: 创建数据库或检查DB_NAME配置
   ```

3. **Redis连接超时**
   ```
   错误: Connection timeout
   解决: 检查REDIS_HOST和REDIS_PORT配置
   ```

4. **URL格式错误**
   ```
   错误: invalid connection string
   解决: 检查DATABASE_URL和REDIS_URL格式
   ```

### 调试命令

```bash
# 测试数据库连接
psql $DATABASE_URL -c "SELECT version();"

# 测试Redis连接
redis-cli -u $REDIS_URL ping

# 查看当前配置
python -c "
from config.config import create_config
config = create_config()
config.print_config_summary()
"
```

## 性能优化

### PostgreSQL优化

```sql
-- 创建优化配置
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = '0.9';
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = '100';

-- 重启PostgreSQL使配置生效
SELECT pg_reload_conf();
```

### Redis优化

```bash
# Redis配置文件 redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

现在您的环境配置已经完整，可以正常使用数据库和Redis功能了！