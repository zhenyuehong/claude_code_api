# Claude Code API Docker配置
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装Claude Code (假设可以通过pip安装，或使用其他方式)
# 注意：这里需要根据Claude Code的实际安装方式调整
RUN echo "注意：请根据Claude Code的实际安装方式调整此步骤" && \
    # 示例：如果Claude Code可以通过npm安装
    # npm install -g @anthropic-ai/claude-code
    # 或者如果需要手动下载安装
    # curl -fsSL https://claude.ai/install.sh | sh
    echo "Claude Code安装占位符"

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建日志目录
RUN mkdir -p logs

# 创建非root用户
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN chown -R appuser:appuser /app
USER appuser

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# 暴露端口
EXPOSE 5000

# 启动命令
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "api.app:create_flask_app()"]