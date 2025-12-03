"""
Claude Code API测试用例
"""

import pytest
import json
import time
from unittest.mock import Mock, patch, MagicMock
from api.app import create_app, create_flask_app, TaskManager


class TestTaskManager:
    """TaskManager测试类"""

    def setup_method(self):
        """测试前设置"""
        self.task_manager = TaskManager()
        self.task_manager.start_worker()

    def teardown_method(self):
        """测试后清理"""
        self.task_manager.stop_worker()

    def test_add_task(self):
        """测试添加任务"""
        task_data = {
            'prompt': 'Hello world',
            'options': {'format': 'json'},
            'api_key': 'test-key'
        }

        task_id = self.task_manager.add_task(task_data)

        assert task_id is not None
        assert len(task_id) > 0  # UUID格式

        # 验证任务已添加
        task = self.task_manager.get_task(task_id)
        assert task is not None
        assert task['prompt'] == 'Hello world'
        assert task['status'] == 'pending'

    def test_get_nonexistent_task(self):
        """测试获取不存在的任务"""
        task = self.task_manager.get_task('nonexistent-id')
        assert task is None

    def test_update_task(self):
        """测试更新任务"""
        task_data = {'prompt': 'Test'}
        task_id = self.task_manager.add_task(task_data)

        updates = {'status': 'completed', 'result': {'output': 'done'}}
        self.task_manager.update_task(task_id, updates)

        task = self.task_manager.get_task(task_id)
        assert task['status'] == 'completed'
        assert task['result']['output'] == 'done'

    @patch('src.claude_wrapper.ClaudeCodeWrapper')
    def test_process_task_success(self, mock_wrapper_class):
        """测试任务处理成功"""
        # 模拟Claude包装器
        mock_wrapper = Mock()
        mock_result = Mock()
        mock_result.status.value = 'success'
        mock_result.output = 'Hello response'
        mock_result.error = ''
        mock_result.return_code = 0
        mock_wrapper.to_dict.return_value = {
            'status': 'success',
            'output': 'Hello response',
            'error': '',
            'return_code': 0
        }
        mock_wrapper_class.return_value = mock_wrapper
        mock_wrapper.execute.return_value = mock_result

        # 创建任务管理器并设置包装器
        task_manager = TaskManager()
        task_manager.wrapper_class = mock_wrapper_class

        # 添加任务
        task_data = {
            'prompt': 'Hello',
            'api_key': 'test-key',
            'timeout': 30,
            'max_retries': 3
        }
        task_id = task_manager.add_task(task_data)

        # 手动处理任务（不启动工作线程）
        task = task_manager.get_task(task_id)
        task_manager._process_task(task)

        # 验证结果
        updated_task = task_manager.get_task(task_id)
        assert updated_task['status'] == 'completed'
        assert 'result' in updated_task

    def test_cleanup_old_tasks(self):
        """测试清理旧任务"""
        # 添加一些任务
        for i in range(5):
            task_data = {'prompt': f'Task {i}'}
            self.task_manager.add_task(task_data)

        # 手动设置任务时间戳为旧时间
        for task_id, task in self.task_manager.tasks.items():
            task['created_at'] = '2020-01-01T00:00:00'

        # 清理0天前的任务（应该清理所有任务）
        self.task_manager.cleanup_old_tasks(days=0)

        # 验证任务已清理
        assert len(self.task_manager.tasks) == 0


class TestAPI:
    """API测试类"""

    def setup_method(self):
        """测试前设置"""
        self.app = create_flask_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret',
            'CLAUDE_API_KEY': 'test-api-key',
            'DEFAULT_TIMEOUT': 30,
            'MAX_RETRIES': 3
        })
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def teardown_method(self):
        """测试后清理"""
        self.app_context.pop()

    def test_health_check(self):
        """测试健康检查"""
        with patch('src.claude_wrapper.ClaudeCodeWrapper.check_claude_availability') as mock_check:
            mock_check.return_value = True

            response = self.client.get('/health')
            assert response.status_code == 200

            data = json.loads(response.data)
            assert data['status'] == 'healthy'
            assert data['claude_code_available'] is True
            assert 'timestamp' in data

    def test_health_check_unavailable(self):
        """测试健康检查 - Claude不可用"""
        with patch('src.claude_wrapper.ClaudeCodeWrapper.check_claude_availability') as mock_check:
            mock_check.return_value = False

            response = self.client.get('/health')
            assert response.status_code == 200

            data = json.loads(response.data)
            assert data['claude_code_available'] is False

    def test_version(self):
        """测试版本信息"""
        with patch('src.claude_wrapper.ClaudeCodeWrapper.get_version') as mock_version:
            mock_version.return_value = 'claude version 1.0.0'

            response = self.client.get('/version')
            assert response.status_code == 200

            data = json.loads(response.data)
            assert data['claude_code_version'] == 'claude version 1.0.0'
            assert data['api_version'] == '1.0.0'

    def test_execute_claude_code_success(self):
        """测试同步执行Claude Code - 成功"""
        mock_result = Mock()
        mock_result.status.value = 'success'
        mock_result.output = 'Hello response'
        mock_result.error = ''
        mock_result.return_code = 0
        mock_result.execution_time = 1.0
        mock_result.command = ['claude', 'code']

        with patch('src.claude_wrapper.ClaudeCodeWrapper.execute') as mock_execute:
            mock_execute.return_value = mock_result

            response = self.client.post('/api/claude-code',
                                      json={
                                          'prompt': 'Hello world',
                                          'options': {'format': 'json'}
                                      })

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['result']['output'] == 'Hello response'

    def test_execute_claude_code_missing_prompt(self):
        """测试同步执行Claude Code - 缺少prompt"""
        response = self.client.post('/api/claude-code', json={})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert '缺少必需的prompt参数' in data['message']

    def test_execute_claude_code_empty_prompt(self):
        """测试同步执行Claude Code - 空prompt"""
        response = self.client.post('/api/claude-code',
                                  json={'prompt': '   '})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert 'prompt不能为空' in data['message']

    def test_execute_claude_code_async(self):
        """测试异步执行Claude Code"""
        response = self.client.post('/api/claude-code/async',
                                  json={
                                      'prompt': 'Hello world',
                                      'options': {'format': 'json'}
                                  })

        assert response.status_code == 202
        data = json.loads(response.data)
        assert 'task_id' in data
        assert data['status'] == 'pending'

    def test_get_task_result_pending(self):
        """测试获取异步任务结果 - 处理中"""
        # 先创建异步任务
        response = self.client.post('/api/claude-code/async',
                                  json={'prompt': 'Hello'})
        assert response.status_code == 202

        data = json.loads(response.data)
        task_id = data['task_id']

        # 获取任务结果
        response = self.client.get(f'/api/claude-code/task/{task_id}')
        assert response.status_code == 202

        data = json.loads(response.data)
        assert data['task_id'] == task_id
        assert data['status'] == 'pending'

    def test_get_nonexistent_task(self):
        """测试获取不存在的任务"""
        response = self.client.get('/api/claude-code/task/nonexistent-id')
        assert response.status_code == 404

        data = json.loads(response.data)
        assert '不存在' in data['message']

    def test_execute_batch_success(self):
        """测试批量执行 - 成功"""
        mock_results = []
        for i in range(3):
            mock_result = Mock()
            mock_result.status.value = 'success'
            mock_result.output = f'Response {i+1}'
            mock_result.error = ''
            mock_result.return_code = 0
            mock_results.append(mock_result)

        with patch('src.claude_wrapper.ClaudeCodeWrapper.execute_batch') as mock_execute:
            mock_execute.return_value = mock_results

            response = self.client.post('/api/claude-code/batch',
                                      json={
                                          'tasks': [
                                              {'prompt': f'Task {i+1}'}
                                              for i in range(3)
                                          ]
                                      })

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['total_tasks'] == 3
            assert data['successful_tasks'] == 3
            assert len(data['results']) == 3

    def test_execute_batch_missing_tasks(self):
        """测试批量执行 - 缺少tasks"""
        response = self.client.post('/api/claude-code/batch', json={})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert '缺少必需的tasks参数' in data['message']

    def test_execute_batch_empty_tasks(self):
        """测试批量执行 - 空tasks"""
        response = self.client.post('/api/claude-code/batch',
                                  json={'tasks': []})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert 'tasks必须是非空数组' in data['message']

    def test_execute_batch_too_many_tasks(self):
        """测试批量执行 - 任务过多"""
        tasks = [{'prompt': f'Task {i}'} for i in range(51)]
        response = self.client.post('/api/claude-code/batch',
                                  json={'tasks': tasks})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert '批量任务数量不能超过50个' in data['message']

    def test_execute_workflow_success(self):
        """测试工作流执行 - 成功"""
        mock_results = []
        for i in range(3):
            mock_result = Mock()
            mock_result.status.value = 'success'
            mock_result.output = f'Step {i+1} result'
            mock_result.error = ''
            mock_result.return_code = 0
            mock_results.append(mock_result)

        with patch('src.claude_wrapper.ClaudeCodeWrapper.execute') as mock_execute:
            mock_execute.side_effect = mock_results

            response = self.client.post('/api/claude-code/workflow',
                                      json={
                                          'workflow': [
                                              {'prompt': 'Step 1'},
                                              {'prompt': 'Step 2'},
                                              {'prompt': 'Step 3'}
                                          ]
                                      })

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['total_steps'] == 3
            assert data['completed_steps'] == 3
            assert data['successful_steps'] == 3
            assert len(data['results']) == 3

    def test_execute_workflow_missing_workflow(self):
        """测试工作流执行 - 缺少workflow"""
        response = self.client.post('/api/claude-code/workflow', json={})
        assert response.status_code == 400

        data = json.loads(response.data)
        assert '缺少必需的workflow参数' in data['message']

    def test_get_tasks(self):
        """测试获取任务列表"""
        # 先添加一些异步任务
        for i in range(3):
            self.client.post('/api/claude-code/async',
                           json={'prompt': f'Task {i+1}'})

        # 获取任务列表
        response = self.client.get('/api/tasks')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'tasks' in data
        assert 'total' in data
        assert 'limit' in data
        assert 'offset' in data

    def test_get_tasks_with_status_filter(self):
        """测试获取任务列表 - 状态过滤"""
        response = self.client.get('/api/tasks?status=pending')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert 'tasks' in data

    def test_get_tasks_with_pagination(self):
        """测试获取任务列表 - 分页"""
        response = self.client.get('/api/tasks?limit=10&offset=0')
        assert response.status_code == 200

        data = json.loads(response.data)
        assert data['limit'] == 10
        assert data['offset'] == 0

    def test_cleanup_tasks(self):
        """测试清理任务"""
        response = self.client.post('/api/tasks/cleanup',
                                  json={'days': 7})
        assert response.status_code == 200

        data = json.loads(response.data)
        assert '已清理' in data['message']
        assert '7天前的旧任务' in data['message']


class TestAPIIntegration:
    """API集成测试"""

    def setup_method(self):
        """测试前设置"""
        self.app = create_flask_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret',
            'CLAUDE_API_KEY': 'test-api-key'
        })
        self.client = self.app.test_client()

    def test_end_to_end_async_workflow(self):
        """测试端到端异步工作流"""
        # 1. 创建异步任务
        response = self.client.post('/api/claude-code/async',
                                  json={
                                      'prompt': 'Write a Python function',
                                      'options': {'format': 'json'}
                                  })
        assert response.status_code == 202

        data = json.loads(response.data)
        task_id = data['task_id']

        # 2. 检查任务状态
        response = self.client.get(f'/api/claude-code/task/{task_id}')
        assert response.status_code in [202, 200]

        # 3. 获取任务列表
        response = self.client.get('/api/tasks')
        assert response.status_code == 200

        # 4. 健康检查
        response = self.client.get('/health')
        assert response.status_code == 200

    def test_error_handling(self):
        """测试错误处理"""
        # 测试无效的JSON
        response = self.client.post('/api/claude-code',
                                  data='invalid json',
                                  content_type='application/json')
        assert response.status_code == 400

        # 测试不存在的端点
        response = self.client.get('/api/nonexistent')
        assert response.status_code == 404

        # 测试不允许的方法
        response = self.delete('/api/claude-code')
        assert response.status_code == 405


@pytest.fixture
def app():
    """创建测试应用"""
    app = create_flask_app({
        'TESTING': True,
        'SECRET_KEY': 'test-secret',
        'CLAUDE_API_KEY': 'test-api-key'
    })
    return app


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def task_manager():
    """创建测试任务管理器"""
    manager = TaskManager()
    manager.start_worker()
    yield manager
    manager.stop_worker()