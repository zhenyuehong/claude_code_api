"""
Claude Code API Swagger路由实现
"""

from flask import request, g, current_app
from flask_restx import Resource
from werkzeug.exceptions import BadRequest, NotFound

from .swagger_docs import (
    api, health_ns, claude_ns, task_ns,
    claude_execute_request, claude_execute_response,
    async_task_response, task_status_response,
    batch_execute_request, batch_execute_response,
    workflow_execute_request, workflow_execute_response,
    task_list_response, cleanup_tasks_request, cleanup_tasks_response,
    error_response
)
from src.claude_wrapper import ClaudeCodeWrapper, ExecutionResult, ExecutionStatus
from datetime import datetime


# ===============================
# Claude Code执行接口
# ===============================

@claude_ns.route('/execute')
class ClaudeCodeExecute(Resource):
    @claude_ns.doc('claude_code_execute')
    @claude_ns.expect(claude_execute_request)
    @claude_ns.marshal_with(claude_execute_response)
    @claude_ns.response(400, 'Bad Request', error_response)
    @claude_ns.response(500, 'Internal Server Error', error_response)
    def post(self):
        """同步执行Claude Code命令"""
        current_app.logger.info(f"🌐 [同步API调用开始]")
        current_app.logger.info(f"🆔 [请求ID]: {g.request_id}")

        data = request.get_json()

        if not data or 'prompt' not in data:
            current_app.logger.error(f"❌ [参数错误]: 缺少必需的prompt参数")
            raise BadRequest('缺少必需的prompt参数')

        prompt = data['prompt']
        options = data.get('options', {})

        # 参数验证
        if not prompt.strip():
            current_app.logger.error(f"❌ [参数错误]: prompt不能为空")
            raise BadRequest('prompt不能为空')

        current_app.logger.info(f"📝 [提示词长度]: {len(prompt)} 字符")
        current_app.logger.info(f"📝 [提示词内容]: {prompt}")
        current_app.logger.info(f"⚙️ [执行选项]: {options}")
        current_app.logger.info(f"🕐 [请求开始时间]: {datetime.utcnow().isoformat()}")

        # 执行Claude Code，使用.env配置
        current_app.logger.info(f"🚀 [创建Claude Code包装器]")
        wrapper = ClaudeCodeWrapper(
            api_key=current_app.config.get('CLAUDE_API_KEY'),
            base_url=current_app.config.get('CLAUDE_BASE_URL'),
            timeout=options.get('timeout', current_app.config.get('DEFAULT_TIMEOUT', 60)),
            max_retries=options.get('max_retries', current_app.config.get('MAX_RETRIES', 3))
        )

        current_app.logger.info(f"🔧 [包装器配置]: timeout={options.get('timeout', current_app.config.get('DEFAULT_TIMEOUT', 60))}, max_retries={options.get('max_retries', current_app.config.get('MAX_RETRIES', 3))}")
        current_app.logger.info(f"📞 [开始调用Claude Code]")

        result = wrapper.execute(prompt, **options)

        current_app.logger.info(f"✅ [同步API调用完成]")
        current_app.logger.info(f"🆔 [请求ID]: {g.request_id}")
        current_app.logger.info(f"📊 [执行状态]: {result.status.value}")
        current_app.logger.info(f"⏱️ [总执行时间]: {result.execution_time:.3f} 秒")
        current_app.logger.info(f"📤 [输出长度]: {len(result.output)} 字符")
        current_app.logger.info(f"🕐 [完成时间]: {datetime.utcnow().isoformat()}")

        return {
            'success': result.status == ExecutionStatus.SUCCESS,
            'result': wrapper.to_dict(result),
            'request_id': g.request_id
        }


@claude_ns.route('/execute/async')
class ClaudeCodeExecuteAsync(Resource):
    @claude_ns.doc('claude_code_execute_async')
    @claude_ns.expect(claude_execute_request)
    @claude_ns.marshal_with(async_task_response)
    @claude_ns.response(400, 'Bad Request', error_response)
    @claude_ns.response(500, 'Internal Server Error', error_response)
    def post(self):
        """异步执行Claude Code命令"""
        data = request.get_json()

        if not data or 'prompt' not in data:
            raise BadRequest('缺少必需的prompt参数')

        prompt = data['prompt']
        options = data.get('options', {})

        # 参数验证
        if not prompt.strip():
            raise BadRequest('prompt不能为空')

        # 创建异步任务，使用.env配置
        task_data = {
            'prompt': prompt,
            'options': options,
            'api_key': current_app.config.get('CLAUDE_API_KEY'),
            'base_url': current_app.config.get('CLAUDE_BASE_URL'),
            'timeout': options.get('timeout', current_app.config.get('DEFAULT_TIMEOUT', 60)),
            'max_retries': options.get('max_retries', current_app.config.get('MAX_RETRIES', 3))
        }

        task_id = current_app.task_manager.add_task(task_data)

        return {
            'task_id': task_id,
            'status': 'pending',
            'message': '任务已提交，请使用task_id查询结果',
            'request_id': g.request_id
        }, 202


@claude_ns.route('/execute/batch')
class ClaudeCodeExecuteBatch(Resource):
    @claude_ns.doc('claude_code_execute_batch')
    @claude_ns.expect(batch_execute_request)
    @claude_ns.marshal_with(batch_execute_response)
    @claude_ns.response(400, 'Bad Request', error_response)
    @claude_ns.response(500, 'Internal Server Error', error_response)
    def post(self):
        """批量执行Claude Code命令"""
        data = request.get_json()

        if not data or 'tasks' not in data:
            raise BadRequest('缺少必需的tasks参数')

        tasks = data['tasks']

        if not isinstance(tasks, list) or len(tasks) == 0:
            raise BadRequest('tasks必须是非空数组')

        if len(tasks) > 50:  # 限制批量大小
            raise BadRequest('批量任务数量不能超过50个')

        # 验证每个任务
        for i, task in enumerate(tasks):
            if not isinstance(task, dict) or 'prompt' not in task:
                raise BadRequest(f'任务 {i+1} 缺少必需的prompt参数')

            if not task['prompt'].strip():
                raise BadRequest(f'任务 {i+1} 的prompt不能为空')

        # 执行批量任务，使用.env配置
        wrapper = ClaudeCodeWrapper(
            api_key=current_app.config.get('CLAUDE_API_KEY'),
            base_url=current_app.config.get('CLAUDE_BASE_URL'),
            timeout=data.get('timeout', current_app.config.get('DEFAULT_TIMEOUT', 60)),
            max_retries=data.get('max_retries', current_app.config.get('MAX_RETRIES', 3))
        )

        results = wrapper.execute_batch(tasks)

        return {
            'success': True,
            'total_tasks': len(tasks),
            'successful_tasks': sum(1 for r in results if r.status == ExecutionStatus.SUCCESS),
            'failed_tasks': sum(1 for r in results if r.status != ExecutionStatus.SUCCESS),
            'results': [wrapper.to_dict(result) for result in results],
            'request_id': g.request_id
        }


@claude_ns.route('/execute/workflow')
class ClaudeCodeExecuteWorkflow(Resource):
    @claude_ns.doc('claude_code_execute_workflow')
    @claude_ns.expect(workflow_execute_request)
    @claude_ns.marshal_with(workflow_execute_response)
    @claude_ns.response(400, 'Bad Request', error_response)
    @claude_ns.response(500, 'Internal Server Error', error_response)
    def post(self):
        """执行Claude Code工作流"""
        data = request.get_json()

        if not data or 'workflow' not in data:
            raise BadRequest('缺少必需的workflow参数')

        workflow = data['workflow']

        if not isinstance(workflow, list) or len(workflow) == 0:
            raise BadRequest('workflow必须是非空数组')

        # 执行工作流，使用.env配置
        wrapper = ClaudeCodeWrapper(
            api_key=current_app.config.get('CLAUDE_API_KEY'),
            base_url=current_app.config.get('CLAUDE_BASE_URL'),
            timeout=data.get('timeout', current_app.config.get('DEFAULT_TIMEOUT', 60)),
            max_retries=data.get('max_retries', current_app.config.get('MAX_RETRIES', 3))
        )

        results = []
        context = {}

        for i, step in enumerate(workflow):
            if not isinstance(step, dict) or 'prompt' not in step:
                raise BadRequest(f'步骤 {i+1} 缺少必需的prompt参数')

            step_name = step.get('name', f'step_{i+1}')
            prompt = step['prompt']
            options = step.get('options', {})

            # 构建带上下文的提示词
            if context and step.get('use_context', True):
                context_str = '\n'.join([
                    f"之前步骤 '{name}':\n{ctx_output}"
                    for name, ctx_output in context.items()
                ])
                prompt = f"上下文信息:\n{context_str}\n\n当前任务:\n{prompt}"

            # 执行步骤
            result = wrapper.execute(prompt, **options)

            step_result = {
                'step_name': step_name,
                'step_number': i + 1,
                'success': result.status == ExecutionStatus.SUCCESS,
                'result': wrapper.to_dict(result)
            }
            results.append(step_result)

            # 更新上下文
            if result.status == ExecutionStatus.SUCCESS and result.output.strip():
                context[step_name] = result.output

            # 如果是关键步骤失败，停止执行
            if result.status != ExecutionStatus.SUCCESS and step.get('critical', False):
                step_result['stopped'] = True
                break

        return {
            'success': True,
            'total_steps': len(workflow),
            'completed_steps': len(results),
            'successful_steps': sum(1 for r in results if r['success']),
            'failed_steps': sum(1 for r in results if not r['success']),
            'results': results,
            'final_context': context,
            'request_id': g.request_id
        }


# ===============================
# 任务管理接口
# ===============================

@task_ns.route('/<string:task_id>')
class TaskStatus(Resource):
    @task_ns.doc('get_task_status')
    @task_ns.marshal_with(task_status_response)
    @task_ns.response(404, 'Not Found', error_response)
    def get(self, task_id):
        """获取异步任务执行结果"""
        task = current_app.task_manager.get_task(task_id)

        if not task:
            raise NotFound(f'任务 {task_id} 不存在')

        response_data = {
            'task_id': task_id,
            'status': task['status'],
            'created_at': task['created_at'],
            'updated_at': task['updated_at'],
            'request_id': g.request_id
        }

        # 添加结果信息（如果任务已完成）
        if task['status'] in ['completed', 'failed']:
            if 'result' in task:
                response_data['result'] = task['result']
            if 'error' in task:
                response_data['error'] = task['error']

        # 添加时间信息
        if 'started_at' in task:
            response_data['started_at'] = task['started_at']
        if 'completed_at' in task:
            response_data['completed_at'] = task['completed_at']

        status_code = 200 if task['status'] == 'completed' else 202

        return response_data, status_code


@task_ns.route('')
class TaskList(Resource):
    @task_ns.doc('list_tasks')
    @task_ns.marshal_with(task_list_response)
    def get(self):
        """获取任务列表"""
        status = request.args.get('status')
        limit = min(int(request.args.get('limit', 50)), 100)  # 最大100个
        offset = int(request.args.get('offset', 0))

        # 过滤任务
        tasks = list(current_app.task_manager.tasks.values())
        if status:
            tasks = [t for t in tasks if t['status'] == status]

        # 按创建时间倒序排序
        tasks.sort(key=lambda x: x['created_at'], reverse=True)

        # 分页
        total = len(tasks)
        tasks = tasks[offset:offset + limit]

        # 移除敏感信息
        for task in tasks:
            if 'api_key' in task:
                del task['api_key']

        return {
            'tasks': tasks,
            'total': total,
            'limit': limit,
            'offset': offset,
            'request_id': g.request_id
        }


@task_ns.route('/cleanup')
class TaskCleanup(Resource):
    @task_ns.doc('cleanup_tasks')
    @task_ns.expect(cleanup_tasks_request)
    @task_ns.marshal_with(cleanup_tasks_response)
    def post(self):
        """清理旧任务"""
        data = request.get_json() or {}
        days = data.get('days', 7)

        current_app.task_manager.cleanup_old_tasks(days)

        return {
            'message': f'已清理 {days} 天前的旧任务',
            'request_id': g.request_id
        }