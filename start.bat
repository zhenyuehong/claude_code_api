@echo off
echo 启动Claude Code API服务器...

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist venv (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo 安装依赖...
pip install -r requirements.txt

REM 检查环境变量文件
if not exist .env (
    echo 复制环境变量示例文件...
    copy .env.example .env
    echo 请编辑 .env 文件设置您的配置
    pause
)

REM 启动服务器
echo 启动服务器...
python run.py --env development --host 0.0.0.0 --port 5000

pause