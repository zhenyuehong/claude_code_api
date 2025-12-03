#!/bin/bash

echo "启动Claude Code API服务器..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 检查环境变量文件
if [ ! -f ".env" ]; then
    echo "复制环境变量示例文件..."
    cp .env.example .env
    echo "请编辑 .env 文件设置您的配置"
fi

# 启动服务器
echo "启动服务器..."
python run.py --env development --host 0.0.0.0 --port 5000