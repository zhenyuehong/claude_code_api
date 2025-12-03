"""
Claude Code API启动脚本
"""

import os
import sys
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.config import create_config, create_example_env
from api.app import create_flask_app


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Claude Code API服务器')
    parser.add_argument(
        '--env',
        choices=['development', 'production', 'testing'],
        default='development',
        help='运行环境 (默认: development)'
    )
    parser.add_argument(
        '--host',
        default=None,
        help='服务器监听地址'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=None,
        help='服务器端口'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='启用调试模式'
    )
    parser.add_argument(
        '--workers',
        type=int,
        default=1,
        help='工作进程数量 (仅在生产环境使用)'
    )
    parser.add_argument(
        '--create-env-example',
        action='store_true',
        help='创建示例环境变量文件'
    )
    parser.add_argument(
        '--check-config',
        action='store_true',
        help='检查配置并显示摘要'
    )

    args = parser.parse_args()

    # 创建示例环境变量文件
    if args.create_env_example:
        create_example_env()
        return

    # 加载配置
    try:
        config = create_config(args.env)
    except Exception as e:
        print(f"配置加载失败: {e}")
        print("请检查环境变量设置或运行 --create-env-example 创建示例文件")
        sys.exit(1)

    # 显示配置摘要
    if args.check_config:
        config.print_config_summary()
        return

    # 获取Flask配置
    flask_config = config.to_flask_config()

    # 命令行参数覆盖配置
    if args.host:
        flask_config['API_HOST'] = args.host
    if args.port:
        flask_config['API_PORT'] = args.port
    if args.debug:
        flask_config['DEBUG'] = True

    # 创建Flask应用
    app = create_flask_app(flask_config)

    # 启动服务器
    host = flask_config.get('API_HOST', '0.0.0.0')
    port = flask_config.get('API_PORT', 5000)
    debug = flask_config.get('DEBUG', False)

    print(f"启动Claude Code API服务器...")
    print(f"环境: {args.env}")
    print(f"地址: http://{host}:{port}")
    print(f"调试模式: {debug}")

    if config.is_production() and args.workers > 1:
        # 生产环境使用多进程
        print(f"工作进程: {args.workers}")
        try:
            from waitress import serve
            serve(app, host=host, port=port, threads=args.workers)
        except ImportError:
            print("警告: waitress未安装，使用Flask开发服务器")
            print("生产环境建议安装: pip install waitress")
            app.run(host=host, port=port, debug=False)
    else:
        # 开发环境或单进程
        app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    main()