"""
Claude Code API服务
提供REST API接口用于调用Claude Code
集成Swagger文档支持
"""

import os
import uuid
import threading
import queue
import time
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from flask import Flask, request, jsonify, g
from flask_cors import CORS
from werkzeug.exceptions import BadRequest, InternalServerError, NotFound
import logging
import io
from logging.handlers import RotatingFileHandler


class EncodingSafeRotatingFileHandler(RotatingFileHandler):
    """编码安全的轮转文件处理器，确保中文等Unicode字符正确显示"""

    def __init__(self, filename, mode='a', maxBytes=0, backupCount=0, encoding='utf-8', delay=False):
        super().__init__(filename, mode, maxBytes, backupCount, encoding, delay)
        self.encoding = encoding or 'utf-8'

    def _open(self):
        """重写_open方法确保编码正确"""
        try:
            return open(self.baseFilename, self.mode, encoding=self.encoding, errors='replace')
        except Exception as e:
            # 如果编码失败，尝试使用系统默认编码并给出警告
            import sys
            default_encoding = sys.getdefaultencoding()
            print(f"警告: 无法使用编码 {self.encoding} 打开日志文件，使用默认编码 {default_encoding}")
            return open(self.baseFilename, self.mode, encoding=default_encoding, errors='replace')

    def emit(self, record):
        """重写emit方法确保编码安全"""
        try:
            msg = self.format(record)

            # 确保消息是字符串类型并处理编码问题
            if isinstance(msg, bytes):
                msg = msg.decode('utf-8', errors='replace')
            elif not isinstance(msg, str):
                msg = str(msg)

            # 使用安全的编码处理
            stream = self.stream
            stream.write(msg + self.terminator)

            # 刷新缓冲区确保日志及时写入
            if hasattr(stream, 'flush'):
                stream.flush()

            # 检查是否需要轮转文件
            if self.shouldRollover(record):
                self.doRollover()

        except Exception as e:
            # 日志写入失败时的错误处理
            try:
                import sys
                error_msg = f"日志写入失败: {e}, 消息: {record.getMessage()}"
                print(error_msg, file=sys.stderr)
            except:
                pass  # 最后的安全网，避免递归错误

from src.claude_wrapper import ClaudeCodeWrapper, ExecutionResult, ExecutionStatus


class TaskManager:
    """任务管理器，用于异步任务处理"""

    def __init__(self):
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.task_queue = queue.Queue()
        self.worker_thread = None
        self.is_running = False
        self.logger = logging.getLogger(__name__)

    def start_worker(self):
        """启动工作线程"""
        if self.worker_thread and self.worker_thread.is_alive():
            return

        self.is_running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        self.logger.info("任务工作线程已启动")

    def stop_worker(self):
        """停止工作线程"""
        self.is_running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        self.logger.info("任务工作线程已停止")

    def add_task(self, task_data: Dict[str, Any]) -> str:
        """添加任务到队列"""
        task_id = str(uuid.uuid4())
        task = {
            'id': task_id,
            'status': 'pending',
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            **task_data
        }

        self.tasks[task_id] = task
        self.task_queue.put(task)
        self.logger.info(f"任务已添加到队列: {task_id}")

        return task_id

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务信息"""
        return self.tasks.get(task_id)

    def update_task(self, task_id: str, updates: Dict[str, Any]):
        """更新任务信息"""
        if task_id in self.tasks:
            self.tasks[task_id].update(updates)
            self.tasks[task_id]['updated_at'] = datetime.utcnow().isoformat()

    def _worker_loop(self):
        """工作线程主循环"""
        self.logger.info("任务工作线程开始运行")

        while self.is_running:
            try:
                # 从队列获取任务
                task = self.task_queue.get(timeout=1)

                # 处理任务
                self._process_task(task)

                # 标记任务完成
                self.task_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"工作线程异常: {e}")

    def _process_task(self, task: Dict[str, Any]):
        """处理单个任务"""
        task_id = task['id']
        self.logger.info(f"🔄 [API任务开始处理]")
        self.logger.info(f"🆔 [任务ID]: {task_id}")
        self.logger.info(f"📝 [任务提示词]: {task.get('prompt', '')}")
        self.logger.info(f"⚙️ [任务选项]: {task.get('options', {})}")
        self.logger.info(f"🕐 [处理开始时间]: {datetime.utcnow().isoformat()}")

        try:
            # 更新任务状态为执行中
            self.update_task(task_id, {
                'status': 'running',
                'started_at': datetime.utcnow().isoformat()
            })
            self.logger.info(f"🏃 [任务状态更新]: running")

            # 执行Claude Code命令
            self.logger.info(f"🚀 [创建Claude Code包装器]")
            wrapper = ClaudeCodeWrapper(
                api_key=task.get('api_key'),
                base_url=task.get('base_url'),
                timeout=task.get('timeout', 60),
                max_retries=task.get('max_retries', 3)
            )
            self.logger.info(f"🔧 [包装器配置]: timeout={task.get('timeout', 60)}, max_retries={task.get('max_retries', 3)}")

            self.logger.info(f"📞 [调用Claude Code API]")
            result = wrapper.execute(
                prompt=task['prompt'],
                **task.get('options', {})
            )

            # 更新任务结果
            final_status = 'completed' if result.status == ExecutionStatus.SUCCESS else 'failed'
            self.update_task(task_id, {
                'status': final_status,
                'completed_at': datetime.utcnow().isoformat(),
                'result': wrapper.to_dict(result)
            })

            self.logger.info(f"✅ [API任务处理完成]")
            self.logger.info(f"🆔 [任务ID]: {task_id}")
            self.logger.info(f"📊 [最终状态]: {final_status}")
            self.logger.info(f"⏱️ [Claude执行时间]: {result.execution_time:.3f} 秒")
            self.logger.info(f"📤 [输出长度]: {len(result.output)} 字符")
            self.logger.info(f"🕐 [完成时间]: {datetime.utcnow().isoformat()}")

        except Exception as e:
            # 处理异常
            self.update_task(task_id, {
                'status': 'failed',
                'completed_at': datetime.utcnow().isoformat(),
                'error': str(e)
            })

            self.logger.error(f"💥 [API任务处理异常]")
            self.logger.error(f"🆔 [任务ID]: {task_id}")
            self.logger.error(f"❌ [异常信息]: {str(e)}")
            self.logger.error(f"🕐 [异常时间]: {datetime.utcnow().isoformat()}")

    def cleanup_old_tasks(self, days: int = 7):
        """清理旧任务"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        old_tasks = []

        for task_id, task in self.tasks.items():
            created_at = datetime.fromisoformat(task['created_at'])
            if created_at < cutoff_date:
                old_tasks.append(task_id)

        for task_id in old_tasks:
            del self.tasks[task_id]

        self.logger.info(f"清理了 {len(old_tasks)} 个旧任务")


def create_app(config: Optional[Dict[str, Any]] = None) -> Flask:
    """创建Flask应用"""

    app = Flask(__name__)

    # 配置
    if config:
        app.config.update(config)
    else:
        app.config.update({
            'SECRET_KEY': os.getenv('SECRET_KEY', 'dev-secret-key'),
            'CLAUDE_API_KEY': os.getenv('CLAUDE_API_KEY'),
            'CLAUDE_BASE_URL': os.getenv('CLAUDE_BASE_URL', 'https://api.anthropic.com'),
            'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,  # 16MB
            'RATE_LIMIT_PER_MINUTE': int(os.getenv('RATE_LIMIT_PER_MINUTE', '100')),
            'DEFAULT_TIMEOUT': int(os.getenv('CLAUDE_DEFAULT_TIMEOUT', '60')),
            'MAX_RETRIES': int(os.getenv('CLAUDE_MAX_RETRIES', '3'))
        })

    # 启用CORS
    CORS(app)

    # 配置日志
    if not app.debug and not app.testing:
        if not os.path.exists('logs'):
            os.mkdir('logs')

        file_handler = EncodingSafeRotatingFileHandler(
            'logs/claude_api.log',
            maxBytes=10240000,  # 10MB
            backupCount=10,
            encoding=app.config.get('LOG_ENCODING', 'utf-8')
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('Claude API服务启动')

    # 初始化任务管理器
    task_manager = TaskManager()
    task_manager.start_worker()
    app.task_manager = task_manager

    # 请求前处理
    @app.before_request
    def before_request():
        g.start_time = time.time()
        g.request_id = str(uuid.uuid4())

    # 请求后处理
    @app.after_request
    def after_request(response):
        duration = time.time() - g.start_time
        app.logger.info(f"请求 {g.request_id} 完成，耗时: {duration:.3f}s")
        return response

    # 错误处理
    @app.errorhandler(BadRequest)
    def handle_bad_request(e):
        return jsonify({
            'error': 'Bad Request',
            'message': str(e.description),
            'status_code': 400
        }), 400

    @app.errorhandler(InternalServerError)
    def handle_internal_error(e):
        app.logger.error(f"内部服务器错误: {e}")
        return jsonify({
            'error': 'Internal Server Error',
            'message': '服务器内部错误，请稍后重试',
            'status_code': 500
        }), 500

    @app.errorhandler(NotFound)
    def handle_not_found(e):
        return jsonify({
            'error': 'Not Found',
            'message': '请求的资源不存在',
            'status_code': 404
        }), 404

    return app


def setup_routes(app: Flask):
    """设置API路由和Swagger文档"""

    # 导入Swagger API
    from .swagger_docs import api
    from .swagger_routes import (
        ClaudeCodeExecute, ClaudeCodeExecuteAsync,
        ClaudeCodeExecuteBatch, ClaudeCodeExecuteWorkflow,
        TaskStatus, TaskList, TaskCleanup
    )

    # 初始化Swagger API
    api.init_app(app)

    # 兼容性路由 - 保持原有API路径工作
    @app.route('/health', methods=['GET'])
    def health_check_legacy():
        """健康检查端点（兼容性路由）"""
        wrapper = ClaudeCodeWrapper()
        claude_available = wrapper.check_claude_availability()

        return jsonify({
            'status': 'healthy',
            'claude_code_available': claude_available,
            'timestamp': datetime.utcnow().isoformat(),
            'version': wrapper.get_version()
        })

    @app.route('/version', methods=['GET'])
    def get_version_legacy():
        """获取版本信息（兼容性路由）"""
        wrapper = ClaudeCodeWrapper()
        version = wrapper.get_version()

        return jsonify({
            'claude_code_version': version,
            'api_version': '1.0.0',
            'timestamp': datetime.utcnow().isoformat()
        })


def create_flask_app(config: Optional[Dict[str, Any]] = None) -> Flask:
    """创建完整的Flask应用"""
    app = create_app(config)
    setup_routes(app)
    return app


if __name__ == '__main__':
    # 直接运行时的配置
    config = {
        'DEBUG': True,
        'CLAUDE_API_KEY': os.getenv('CLAUDE_API_KEY'),
        'CLAUDE_BASE_URL': os.getenv('CLAUDE_BASE_URL', 'https://api.anthropic.com'),
        'DEFAULT_TIMEOUT': 120,
        'MAX_RETRIES': 3
    }

    app = create_flask_app(config)
    app.run(host='0.0.0.0', port=5000, debug=True)