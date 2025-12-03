# Claude Code API 使用文档

## 概述

Claude Code API 提供了完整的 REST API 接口，允许您通过 HTTP 请求调用 Claude Code 命令行工具的所有功能。

## 基础配置

### 环境变量

```bash
# 必需配置
CLAUDE_API_KEY=your-claude-api-key-here        # Claude API 密钥
CLAUDE_BASE_URL=https://api.anthropic.com     # Claude API 基础URL（可选）

# 可选配置
CLAUDE_DEFAULT_TIMEOUT=60                     # 默认超时时间（秒）
CLAUDE_MAX_RETRIES=3                          # 最大重试次数
```

### API 端点配置

所有 API 请求都支持以下配置参数：

| 参数 | 类型 | 必需 | 默认值 | 说明 |
|------|------|--------|--------|------|
| `api_key` | string | 否 | 环境变量值 | Claude API 密钥 |
| `base_url` | string | 否 | `https://api.anthropic.com` | Claude API 基础URL |

## API 端点

### 1. 健康检查

**端点**: `GET /health`

检查服务健康状态和 Claude Code 可用性。

```bash
curl -X GET http://localhost:5000/health
```

**响应**:
```json
{
  "status": "healthy",
  "claude_code_available": true,
  "timestamp": "2024-01-01T12:00:00",
  "version": "claude version 1.0.0"
}
```

### 2. 同步执行

**端点**: `POST /api/claude-code`

立即执行 Claude Code 命令并返回结果。

```bash
curl -X POST http://localhost:5000/api/claude-code \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "写一个Python函数计算斐波那契数列",
    "options": {
      "format": "python",
      "model": "claude-3",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    "api_key": "your-api-key",
    "base_url": "https://api.anthropic.com"
  }'
```

**请求参数**:
```json
{
  "prompt": "string",           // 必需，提示词
  "options": {               // 可选，命令选项
    "format": "text",         // 输出格式: text/json/markdown/python
    "model": "claude-3",      // 模型名称
    "max_tokens": 1000,       // 最大输出token数
    "temperature": 0.7,      // 温度参数 (0.0-1.0)
    "timeout": 60,           // 超时时间（秒）
    "max_retries": 3,        // 最大重试次数
    "output_file": "output.txt",     // 输出文件路径
    "context_file": "context.txt",    // 上下文文件路径
    "project_dir": "/path/to/project", // 项目目录
    "working_dir": "/path/to/work"    // 工作目录
  },
  "api_key": "string",       // 可选，API密钥
  "base_url": "string"      // 可选，API基础URL
}
```

**响应**:
```json
{
  "success": true,
  "result": {
    "status": "success",
    "output": "def fibonacci(n): ...",
    "error": "",
    "return_code": 0,
    "execution_time": 2.3,
    "command": "claude code --api-key *** --prompt ...",
    "success": true
  },
  "request_id": "uuid-here"
}
```

### 3. 异步执行

**端点**: `POST /api/claude-code/async`

提交异步任务，返回任务ID用于后续查询结果。

```bash
curl -X POST http://localhost:5000/api/claude-code/async \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "分析这个Python代码的性能问题",
    "options": {
      "format": "markdown",
      "timeout": 120
    }
  }'
```

**响应** (202 Accepted):
```json
{
  "task_id": "uuid-here",
  "status": "pending",
  "message": "任务已提交，请使用task_id查询结果",
  "request_id": "uuid-here"
}
```

### 4. 查询异步任务

**端点**: `GET /api/claude-code/task/{task_id}`

查询异步任务的执行状态和结果。

```bash
curl -X GET http://localhost:5000/api/claude-code/task/{task_id}
```

**响应** (处理中):
```json
{
  "task_id": "uuid-here",
  "status": "pending",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00",
  "request_id": "uuid-here"
}
```

**响应** (已完成):
```json
{
  "task_id": "uuid-here",
  "status": "completed",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:01:00",
  "started_at": "2024-01-01T12:00:05",
  "completed_at": "2024-01-01T12:01:00",
  "result": {
    "status": "success",
    "output": "性能分析结果...",
    "error": "",
    "return_code": 0,
    "execution_time": 55.2
  },
  "request_id": "uuid-here"
}
```

### 5. 批量执行

**端点**: `POST /api/claude-code/batch`

批量执行多个 Claude Code 任务。

```bash
curl -X POST http://localhost:5000/api/claude-code/batch \
  -H "Content-Type: application/json" \
  -d '{
    "tasks": [
      {
        "prompt": "写一个冒泡排序算法",
        "options": {"format": "python"}
      },
      {
        "prompt": "解释冒泡排序的时间复杂度",
        "options": {"format": "markdown"}
      }
    ],
    "timeout": 60,
    "max_retries": 3,
    "base_url": "https://api.anthropic.com"
  }'
```

**响应**:
```json
{
  "success": true,
  "total_tasks": 2,
  "successful_tasks": 2,
  "failed_tasks": 0,
  "results": [
    {
      "status": "success",
      "output": "def bubble_sort(...)",
      "success": true
    },
    {
      "status": "success",
      "output": "冒泡排序的时间复杂度为...",
      "success": true
    }
  ],
  "request_id": "uuid-here"
}
```

### 6. 工作流执行

**端点**: `POST /api/claude-code/workflow`

执行复杂的多步骤工作流，支持步骤间上下文传递。

```bash
curl -X POST http://localhost:5000/api/claude-code/workflow \
  -H "Content-Type: application/json" \
  -d '{
    "workflow": [
      {
        "name": "code_generation",
        "prompt": "写一个快速排序算法",
        "options": {"format": "python"},
        "critical": true
      },
      {
        "name": "code_analysis",
        "prompt": "分析前面代码的时间复杂度和空间复杂度",
        "options": {"format": "markdown"},
        "use_context": true
      },
      {
        "name": "optimization",
        "prompt": "基于前面的分析，提供优化建议",
        "options": {"format": "markdown"},
        "use_context": true
      }
    ],
    "base_url": "https://api.anthropic.com"
  }'
```

**请求参数**:
```json
{
  "workflow": [
    {
      "name": "string",           // 步骤名称
      "prompt": "string",         // 必需，提示词
      "options": {},              // 可选，命令选项
      "critical": false,          // 可选，是否为关键步骤
      "use_context": true         // 可选，是否使用上下文
    }
  ],
  "timeout": 60,               // 可选，超时时间
  "api_key": "string",         // 可选，API密钥
  "base_url": "string"        // 可选，API基础URL
}
```

**响应**:
```json
{
  "success": true,
  "total_steps": 3,
  "completed_steps": 3,
  "successful_steps": 3,
  "failed_steps": 0,
  "results": [
    {
      "step_name": "code_generation",
      "step_number": 1,
      "success": true,
      "result": {
        "status": "success",
        "output": "def quick_sort(...)"
      }
    }
  ],
  "final_context": {
    "code_generation": "def quick_sort(...)",
    "code_analysis": "时间复杂度: O(n log n)..."
  },
  "request_id": "uuid-here"
}
```

### 7. 任务管理

**获取任务列表**: `GET /api/tasks`

```bash
curl -X GET "http://localhost:5000/api/tasks?status=pending&limit=10&offset=0"
```

**清理旧任务**: `POST /api/tasks/cleanup`

```bash
curl -X POST http://localhost:5000/api/tasks/cleanup \
  -H "Content-Type: application/json" \
  -d '{"days": 7}'
```

## 错误处理

### HTTP 状态码

- `200`: 成功
- `202`: 异步任务已接受
- `400`: 请求参数错误
- `404`: 资源不存在
- `429`: 速率限制
- `500`: 服务器内部错误

### 错误响应格式

```json
{
  "error": "Bad Request",
  "message": "缺少必需的prompt参数",
  "status_code": 400
}
```

## 使用示例

### Python 示例

```python
import requests
import json

# API 基础URL
BASE_URL = "http://localhost:5000"

def execute_claude_sync(prompt, api_key, base_url=None):
    """同步执行 Claude Code"""
    url = f"{BASE_URL}/api/claude-code"
    data = {
        "prompt": prompt,
        "options": {
            "format": "json",
            "temperature": 0.7
        }
    }

    if api_key:
        data["api_key"] = api_key
    if base_url:
        data["base_url"] = base_url

    response = requests.post(url, json=data)
    return response.json()

def execute_claude_async(prompt, api_key, base_url=None):
    """异步执行 Claude Code"""
    url = f"{BASE_URL}/api/claude-code/async"
    data = {
        "prompt": prompt,
        "options": {
            "timeout": 120
        }
    }

    if api_key:
        data["api_key"] = api_key
    if base_url:
        data["base_url"] = base_url

    response = requests.post(url, json=data)
    return response.json()

def check_task_status(task_id):
    """检查异步任务状态"""
    url = f"{BASE_URL}/api/claude-code/task/{task_id}"
    response = requests.get(url)
    return response.json()

# 使用示例
if __name__ == "__main__":
    # 同步执行
    result = execute_claude_sync(
        "写一个Python函数来反转字符串",
        api_key="your-api-key"
    )
    print("同步结果:", result)

    # 异步执行
    task = execute_claude_async(
        "分析这个算法的性能",
        api_key="your-api-key"
    )
    print("异步任务:", task)

    # 查询任务状态
    if "task_id" in task:
        status = check_task_status(task["task_id"])
        print("任务状态:", status)
```

### JavaScript 示例

```javascript
// 同步执行
async function executeClaude(prompt, options = {}) {
    const response = await fetch('http://localhost:5000/api/claude-code', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            prompt: prompt,
            options: options
        })
    });

    return await response.json();
}

// 异步执行
async function executeClaudeAsync(prompt, options = {}) {
    const response = await fetch('http://localhost:5000/api/claude-code/async', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            prompt: prompt,
            options: options
        })
    });

    return await response.json();
}

// 查询任务状态
async function checkTaskStatus(taskId) {
    const response = await fetch(`http://localhost:5000/api/claude-code/task/${taskId}`);
    return await response.json();
}

// 使用示例
(async () => {
    // 同步执行
    const syncResult = await executeClaude('写一个排序算法', {
        format: 'python',
        temperature: 0.5
    });
    console.log('同步结果:', syncResult);

    // 异步执行
    const asyncTask = await executeClaudeAsync('分析代码性能', {
        timeout: 180
    });
    console.log('异步任务:', asyncTask);

    // 查询状态
    if (asyncTask.task_id) {
        const status = await checkTaskStatus(asyncTask.task_id);
        console.log('任务状态:', status);
    }
})();
```

## 配置说明

### Base URL 配置

您可以通过以下方式配置 Claude API 的基础URL：

1. **环境变量** (推荐)：
   ```bash
   export CLAUDE_BASE_URL="https://your-custom-api.com"
   ```

2. **请求参数**：
   ```bash
   curl -X POST http://localhost:5000/api/claude-code \
     -H "Content-Type: application/json" \
     -d '{
       "prompt": "Hello",
       "base_url": "https://your-custom-api.com"
     }'
   ```

3. **Python 代码**：
   ```python
   response = requests.post(url, json={
       "prompt": "Hello",
       "base_url": "https://your-custom-api.com"
   })
   ```

### 常见 Base URL 配置

- **官方 API**: `https://api.anthropic.com` (默认)
- **企业版**: `https://api.enterprise.anthropic.com`
- **自定义代理**: `https://your-proxy.com/v1`
- **本地测试**: `http://localhost:8080`

## 最佳实践

1. **使用异步执行**：对于长时间运行的任务，建议使用异步API
2. **设置合理的超时**：根据任务复杂度设置适当的超时时间
3. **错误处理**：始终检查响应中的 `success` 字段
4. **速率限制**：遵守API速率限制，避免被限流
5. **密钥安全**：不要在代码中硬编码API密钥，使用环境变量
6. **Base URL配置**：在需要使用自定义API端点时正确配置base_url

## 故障排除

### 常见问题

1. **Claude Code未安装**：
   ```
   错误: claude: command not found
   解决: 安装Claude Code CLI工具
   ```

2. **API密钥无效**：
   ```
   错误: Authentication failed
   解决: 检查CLAUDE_API_KEY环境变量
   ```

3. **网络连接问题**：
   ```
   错误: Connection timeout
   解决: 检查base_url配置和网络连接
   ```

4. **任务超时**：
   ```
   错误: Command timed out
   解决: 增加timeout参数值
   ```

### 调试技巧

1. **启用调试模式**：
   ```bash
   python run.py --debug
   ```

2. **检查日志**：
   ```bash
   tail -f logs/claude_api.log
   ```

3. **测试健康检查**：
   ```bash
   curl http://localhost:5000/health
   ```