"""
Claude Code API Swagger文档定义
使用Flask-RESTX构建RESTful API文档
"""

from flask import request, g
from flask_restx import Api, Resource, Namespace, fields
from datetime import datetime
from typing import Dict, Any, Optional

from src.claude_wrapper import ClaudeCodeWrapper, ExecutionResult, ExecutionStatus
from werkzeug.exceptions import BadRequest, NotFound


# 创建API实例
api = Api(
    version='1.0',
    title='Claude Code API',
    description='Claude Code命令行接口的RESTful API服务',
    doc='/docs/',
    prefix='/api'
)

# 创建命名空间
health_ns = Namespace('health', description='健康检查相关接口')
claude_ns = Namespace('claude-code', description='Claude Code执行相关接口')
task_ns = Namespace('tasks', description='任务管理相关接口')

# 注册命名空间
api.add_namespace(health_ns)
api.add_namespace(claude_ns)
api.add_namespace(task_ns)


# ===============================
# 数据模型定义
# ===============================

# 执行选项模型
execution_options = api.model('ExecutionOptions', {
    'timeout': fields.Integer(
        description='执行超时时间（秒）',
        example=60,
        default=60
    ),
    'max_retries': fields.Integer(
        description='最大重试次数',
        example=3,
        default=3
    )
})

# Claude Code执行请求模型
claude_execute_request = api.model('ClaudeExecuteRequest', {
    'prompt': fields.String(
        required=True,
        description='要执行的Claude Code命令或提示词',
        example='创建一个Python Hello World程序'
    ),
    'options': fields.Nested(
        execution_options,
        description='执行选项',
        skip_none=True
    )
})

# 执行结果模型
execution_result = api.model('ExecutionResult', {
    'status': fields.String(
        description='执行状态',
        enum=['success', 'failed', 'timeout', 'error'],
        example='success'
    ),
    'output': fields.String(
        description='执行输出结果',
        example='Hello, World!'
    ),
    'error': fields.String(
        description='错误信息（如果有）',
        example=None,
        allow_null=True
    ),
    'return_code': fields.Integer(
        description='命令返回码',
        example=0
    ),
    'execution_time': fields.Float(
        description='执行耗时（秒）',
        example=2.5
    ),
    'command': fields.List(
        fields.String(),
        description='执行的命令',
        example=['python', '-c', 'print("Hello")']
    )
})

# Claude Code执行响应模型
claude_execute_response = api.model('ClaudeExecuteResponse', {
    'success': fields.Boolean(
        description='执行是否成功',
        example=True
    ),
    'result': fields.Raw(
        description='执行结果详情',
        example={
            'status': 'success',
            'output': 'Hello, World!',
            'error': None,
            'return_code': 0,
            'execution_time': 2.5,
            'command': ['python', '-c', 'print("Hello")']
        }
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 异步任务响应模型
async_task_response = api.model('AsyncTaskResponse', {
    'task_id': fields.String(
        description='任务ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    ),
    'status': fields.String(
        description='任务状态',
        enum=['pending', 'running', 'completed', 'failed'],
        example='pending'
    ),
    'message': fields.String(
        description='状态消息',
        example='任务已提交，请使用task_id查询结果'
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 任务状态响应模型
task_status_response = api.model('TaskStatusResponse', {
    'task_id': fields.String(
        description='任务ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    ),
    'status': fields.String(
        description='任务状态',
        enum=['pending', 'running', 'completed', 'failed'],
        example='completed'
    ),
    'created_at': fields.String(
        description='创建时间（ISO格式）',
        example='2023-12-01T10:30:00.000000'
    ),
    'updated_at': fields.String(
        description='更新时间（ISO格式）',
        example='2023-12-01T10:32:15.123456'
    ),
    'started_at': fields.String(
        description='开始执行时间（ISO格式）',
        example='2023-12-01T10:30:05.000000'
    ),
    'completed_at': fields.String(
        description='完成时间（ISO格式）',
        example='2023-12-01T10:32:15.123456'
    ),
    'result': fields.Nested(
        execution_result,
        description='执行结果（任务完成时）',
        allow_null=True
    ),
    'error': fields.String(
        description='错误信息（任务失败时）',
        example=None
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 批量执行任务模型
batch_task = api.model('BatchTask', {
    'prompt': fields.String(
        required=True,
        description='要执行的命令或提示词',
        example='创建一个Python Hello World程序'
    ),
    'options': fields.Nested(
        execution_options,
        description='执行选项',
        skip_none=True
    )
})

# 批量执行请求模型
batch_execute_request = api.model('BatchExecuteRequest', {
    'tasks': fields.List(
        fields.Nested(batch_task),
        required=True,
        description='要批量执行的任务列表（最多50个）',
        example=[{
            'prompt': '创建一个Hello World程序',
            'options': {'timeout': 30}
        }]
    ),
    'timeout': fields.Integer(
        description='默认超时时间（秒）',
        example=60,
        default=60
    ),
    'max_retries': fields.Integer(
        description='默认最大重试次数',
        example=3,
        default=3
    )
})

# 批量执行响应模型
batch_execute_response = api.model('BatchExecuteResponse', {
    'success': fields.Boolean(
        description='批量执行是否成功',
        example=True
    ),
    'total_tasks': fields.Integer(
        description='总任务数',
        example=5
    ),
    'successful_tasks': fields.Integer(
        description='成功任务数',
        example=4
    ),
    'failed_tasks': fields.Integer(
        description='失败任务数',
        example=1
    ),
    'results': fields.List(
        fields.Nested(execution_result),
        description='所有任务的执行结果'
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 工作流步骤模型
workflow_step = api.model('WorkflowStep', {
    'name': fields.String(
        description='步骤名称',
        example='create_file'
    ),
    'prompt': fields.String(
        required=True,
        description='步骤执行的命令或提示词',
        example='创建一个名为hello.py的文件'
    ),
    'options': fields.Nested(
        execution_options,
        description='执行选项',
        skip_none=True
    ),
    'critical': fields.Boolean(
        description='是否为关键步骤（失败时停止工作流）',
        example=False,
        default=False
    ),
    'use_context': fields.Boolean(
        description='是否使用之前步骤的上下文',
        example=True,
        default=True
    )
})

# 工作流执行请求模型
workflow_execute_request = api.model('WorkflowExecuteRequest', {
    'workflow': fields.List(
        fields.Nested(workflow_step),
        required=True,
        description='工作流步骤列表',
        example=[{
            'name': 'create_file',
            'prompt': '创建hello.py文件',
            'critical': True
        }]
    ),
    'timeout': fields.Integer(
        description='默认超时时间（秒）',
        example=60,
        default=60
    ),
    'max_retries': fields.Integer(
        description='默认最大重试次数',
        example=3,
        default=3
    )
})

# 工作流步骤结果模型
workflow_step_result = api.model('WorkflowStepResult', {
    'step_name': fields.String(
        description='步骤名称',
        example='create_file'
    ),
    'step_number': fields.Integer(
        description='步骤序号',
        example=1
    ),
    'success': fields.Boolean(
        description='步骤是否成功',
        example=True
    ),
    'result': fields.Nested(
        execution_result,
        description='步骤执行结果'
    ),
    'stopped': fields.Boolean(
        description='是否在此步骤停止工作流',
        example=False
    )
})

# 工作流执行响应模型
workflow_execute_response = api.model('WorkflowExecuteResponse', {
    'success': fields.Boolean(
        description='工作流是否成功',
        example=True
    ),
    'total_steps': fields.Integer(
        description='总步骤数',
        example=3
    ),
    'completed_steps': fields.Integer(
        description='已完成步骤数',
        example=3
    ),
    'successful_steps': fields.Integer(
        description='成功步骤数',
        example=2
    ),
    'failed_steps': fields.Integer(
        description='失败步骤数',
        example=1
    ),
    'results': fields.List(
        fields.Nested(workflow_step_result),
        description='所有步骤的执行结果'
    ),
    'final_context': fields.Raw(
        description='最终上下文信息',
        example={'create_file': '文件创建成功'}
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 任务信息模型（用于列表）
task_info = api.model('TaskInfo', {
    'task_id': fields.String(
        description='任务ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    ),
    'status': fields.String(
        description='任务状态',
        enum=['pending', 'running', 'completed', 'failed'],
        example='completed'
    ),
    'created_at': fields.String(
        description='创建时间（ISO格式）',
        example='2023-12-01T10:30:00.000000'
    ),
    'updated_at': fields.String(
        description='更新时间（ISO格式）',
        example='2023-12-01T10:32:15.123456'
    )
})

# 任务列表响应模型
task_list_response = api.model('TaskListResponse', {
    'tasks': fields.List(
        fields.Nested(task_info),
        description='任务列表'
    ),
    'total': fields.Integer(
        description='总任务数',
        example=25
    ),
    'limit': fields.Integer(
        description='返回限制',
        example=10
    ),
    'offset': fields.Integer(
        description='偏移量',
        example=0
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})

# 清理任务请求模型
cleanup_tasks_request = api.model('CleanupTasksRequest', {
    'days': fields.Integer(
        description='清理多少天前的任务',
        example=7,
        default=7
    )
})

# 清理任务响应模型
cleanup_tasks_response = api.model('CleanupTasksResponse', {
    'message': fields.String(
        description='清理结果消息',
        example='已清理 7 天前的旧任务'
    ),
    'request_id': fields.String(
        description='请求ID',
        example='123e4567-e89b-12d3-a456-426614174000'
    )
})


# ===============================
# 通用错误模型
# ===============================

error_response = api.model('ErrorResponse', {
    'error': fields.String(
        description='错误类型',
        example='Bad Request'
    ),
    'message': fields.String(
        description='错误详情',
        example='缺少必需的prompt参数'
    ),
    'status_code': fields.Integer(
        description='HTTP状态码',
        example=400
    )
})


# ===============================
# 健康检查接口
# ===============================

@health_ns.route('/check')
class HealthCheck(Resource):
    @health_ns.doc('health_check')
    @health_ns.marshal_with(api.model('HealthCheckResponse', {
        'status': fields.String(description='服务状态', example='healthy'),
        'claude_code_available': fields.Boolean(description='Claude Code是否可用', example=True),
        'timestamp': fields.String(description='时间戳', example='2023-12-01T10:30:00.000000'),
        'version': fields.String(description='版本信息', example='1.0.0', allow_null=True)
    }))
    def get(self):
        """健康检查"""
        wrapper = ClaudeCodeWrapper()
        claude_available = wrapper.check_claude_availability()

        return {
            'status': 'healthy',
            'claude_code_available': claude_available,
            'timestamp': datetime.utcnow().isoformat(),
            'version': wrapper.get_version()
        }


@health_ns.route('/version')
class VersionInfo(Resource):
    @health_ns.doc('version_info')
    @health_ns.marshal_with(api.model('VersionInfoResponse', {
        'claude_code_version': fields.String(description='Claude Code版本', example='1.0.0', allow_null=True),
        'api_version': fields.String(description='API版本', example='1.0.0'),
        'timestamp': fields.String(description='时间戳', example='2023-12-01T10:30:00.000000')
    }))
    def get(self):
        """获取版本信息"""
        wrapper = ClaudeCodeWrapper()
        version = wrapper.get_version()

        return {
            'claude_code_version': version,
            'api_version': '1.0.0',
            'timestamp': datetime.utcnow().isoformat()
        }