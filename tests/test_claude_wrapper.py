"""
Claude Code包装器测试用例
"""

import pytest
import subprocess
import time
from unittest.mock import Mock, patch, MagicMock
from src.claude_wrapper import ClaudeCodeWrapper, ExecutionResult, ExecutionStatus


class TestClaudeCodeWrapper:
    """ClaudeCodeWrapper测试类"""

    def setup_method(self):
        """测试前设置"""
        self.wrapper = ClaudeCodeWrapper(
            api_key="test-api-key",
            timeout=30,
            max_retries=2
        )

    def test_init(self):
        """测试初始化"""
        assert self.wrapper.api_key == "test-api-key"
        assert self.wrapper.timeout == 30
        assert self.wrapper.max_retries == 2
        assert self.wrapper.retry_delay == 1.0

    def test_build_command_basic(self):
        """测试基础命令构建"""
        cmd = self.wrapper._build_command("Hello world")
        expected = ['claude', 'code', '--api-key', 'test-api-key', '--prompt', 'Hello world']
        assert cmd == expected

    def test_build_command_with_options(self):
        """测试带选项的命令构建"""
        cmd = self.wrapper._build_command(
            "Hello world",
            format="json",
            model="claude-3",
            max_tokens=1000,
            temperature=0.7
        )

        expected = [
            'claude', 'code',
            '--api-key', 'test-api-key',
            '--prompt', 'Hello world',
            '--format', 'json',
            '--model', 'claude-3',
            '--max-tokens', '1000',
            '--temperature', '0.7'
        ]
        assert cmd == expected

    def test_build_command_no_api_key(self):
        """测试无API密钥的命令构建"""
        wrapper = ClaudeCodeWrapper(api_key=None)
        cmd = wrapper._build_command("Hello world")
        expected = ['claude', 'code', '--prompt', 'Hello world']
        assert cmd == expected

    @patch('subprocess.run')
    def test_execute_single_success(self, mock_run):
        """测试单次执行成功"""
        # 模拟成功的subprocess结果
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "Hello response"
        mock_result.stderr = ""
        mock_run.return_value = mock_result

        result = self.wrapper._execute_single("Hello")

        assert result.status == ExecutionStatus.SUCCESS
        assert result.output == "Hello response"
        assert result.error == ""
        assert result.return_code == 0
        assert result.execution_time > 0

        # 验证调用参数
        mock_run.assert_called_once()
        args, kwargs = mock_run.call_args
        assert args[0][0] == 'claude'
        assert kwargs['timeout'] == 30

    @patch('subprocess.run')
    def test_execute_single_failure(self, mock_run):
        """测试单次执行失败"""
        # 模拟失败的subprocess结果
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Error occurred"
        mock_run.return_value = mock_result

        result = self.wrapper._execute_single("Hello")

        assert result.status == ExecutionStatus.FAILED
        assert result.output == ""
        assert result.error == "Error occurred"
        assert result.return_code == 1

    @patch('subprocess.run')
    def test_execute_single_timeout(self, mock_run):
        """测试单次执行超时"""
        # 模拟超时异常
        mock_run.side_effect = subprocess.TimeoutExpired('claude', 30)

        result = self.wrapper._execute_single("Hello")

        assert result.status == ExecutionStatus.TIMEOUT
        assert "超时" in result.error
        assert result.return_code == 124

    @patch('subprocess.run')
    def test_execute_single_exception(self, mock_run):
        """测试单次执行异常"""
        # 模拟一般异常
        mock_run.side_effect = Exception("System error")

        result = self.wrapper._execute_single("Hello")

        assert result.status == ExecutionStatus.ERROR
        assert "System error" in result.error
        assert result.return_code == 1

    @patch.object(ClaudeCodeWrapper, '_execute_single')
    def test_execute_with_retry_success_first_attempt(self, mock_execute):
        """测试重试机制 - 第一次尝试成功"""
        mock_result = ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            output="Success",
            error="",
            return_code=0,
            execution_time=1.0,
            command=[]
        )
        mock_execute.return_value = mock_result

        result = self.wrapper._execute_with_retry("Hello")

        assert result.status == ExecutionStatus.SUCCESS
        assert mock_execute.call_count == 1

    @patch.object(ClaudeCodeWrapper, '_execute_single')
    def test_execute_with_retry_success_after_retry(self, mock_execute):
        """测试重试机制 - 重试后成功"""
        # 第一次失败，第二次成功
        mock_execute.side_effect = [
            ExecutionResult(
                status=ExecutionStatus.FAILED,
                output="",
                error="First attempt failed",
                return_code=1,
                execution_time=1.0,
                command=[]
            ),
            ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                output="Success",
                error="",
                return_code=0,
                execution_time=1.0,
                command=[]
            )
        ]

        result = self.wrapper._execute_with_retry("Hello")

        assert result.status == ExecutionStatus.SUCCESS
        assert mock_execute.call_count == 2

    @patch.object(ClaudeCodeWrapper, '_execute_single')
    def test_execute_with_retry_all_failed(self, mock_execute):
        """测试重试机制 - 所有尝试都失败"""
        mock_result = ExecutionResult(
            status=ExecutionStatus.FAILED,
            output="",
            error="All attempts failed",
            return_code=1,
            execution_time=1.0,
            command=[]
        )
        mock_execute.return_value = mock_result

        result = self.wrapper._execute_with_retry("Hello")

        assert result.status == ExecutionStatus.FAILED
        assert mock_execute.call_count == 3  # 初始尝试 + 2次重试

    @patch.object(ClaudeCodeWrapper, '_execute_with_retry')
    def test_execute(self, mock_retry):
        """测试主执行方法"""
        mock_result = ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            output="Hello response",
            error="",
            return_code=0,
            execution_time=1.0,
            command=[]
        )
        mock_retry.return_value = mock_result

        result = self.wrapper.execute("Hello", format="json")

        assert result.status == ExecutionStatus.SUCCESS
        mock_retry.assert_called_once_with("Hello", format="json")

    def test_execute_batch_empty_list(self):
        """测试批量执行 - 空列表"""
        results = self.wrapper.execute_batch([])
        assert results == []

    @patch.object(ClaudeCodeWrapper, 'execute')
    def test_execute_batch_success(self, mock_execute):
        """测试批量执行 - 成功"""
        mock_execute.side_effect = [
            ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                output="Response 1",
                error="",
                return_code=0,
                execution_time=1.0,
                command=[]
            ),
            ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                output="Response 2",
                error="",
                return_code=0,
                execution_time=1.0,
                command=[]
            )
        ]

        tasks = [
            {"prompt": "Hello 1", "options": {}},
            {"prompt": "Hello 2", "options": {}}
        ]

        results = self.wrapper.execute_batch(tasks)

        assert len(results) == 2
        assert results[0].status == ExecutionStatus.SUCCESS
        assert results[1].status == ExecutionStatus.SUCCESS
        assert results[0].output == "Response 1"
        assert results[1].output == "Response 2"

    @patch.object(ClaudeCodeWrapper, 'execute')
    def test_execute_batch_mixed_results(self, mock_execute):
        """测试批量执行 - 混合结果"""
        mock_execute.side_effect = [
            ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                output="Success",
                error="",
                return_code=0,
                execution_time=1.0,
                command=[]
            ),
            ExecutionResult(
                status=ExecutionStatus.FAILED,
                output="",
                error="Failed",
                return_code=1,
                execution_time=1.0,
                command=[]
            )
        ]

        tasks = [
            {"prompt": "Success task", "options": {}},
            {"prompt": "Failed task", "options": {}}
        ]

        results = self.wrapper.execute_batch(tasks)

        assert len(results) == 2
        assert results[0].status == ExecutionStatus.SUCCESS
        assert results[1].status == ExecutionStatus.FAILED

    @patch('subprocess.run')
    def test_check_claude_availability_success(self, mock_run):
        """测试Claude可用性检查 - 成功"""
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result

        assert self.wrapper.check_claude_availability() is True
        mock_run.assert_called_with(['claude', '--version'], capture_output=True, text=True, timeout=10)

    @patch('subprocess.run')
    def test_check_claude_availability_failure(self, mock_run):
        """测试Claude可用性检查 - 失败"""
        mock_result = Mock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result

        assert self.wrapper.check_claude_availability() is False

    @patch('subprocess.run')
    def test_check_claude_availability_exception(self, mock_run):
        """测试Claude可用性检查 - 异常"""
        mock_run.side_effect = Exception("Command not found")

        assert self.wrapper.check_claude_availability() is False

    @patch('subprocess.run')
    def test_get_version_success(self, mock_run):
        """测试获取版本信息 - 成功"""
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "claude version 1.0.0\n"
        mock_run.return_value = mock_result

        version = self.wrapper.get_version()
        assert version == "claude version 1.0.0"

    @patch('subprocess.run')
    def test_get_version_failure(self, mock_run):
        """测试获取版本信息 - 失败"""
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_run.return_value = mock_result

        version = self.wrapper.get_version()
        assert version is None

    def test_to_dict(self):
        """测试结果转换为字典"""
        result = ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            output="Hello response",
            error="",
            return_code=0,
            execution_time=1.5,
            command=['claude', 'code', '--prompt', 'Hello']
        )

        result_dict = self.wrapper.to_dict(result)

        expected = {
            'status': 'success',
            'output': 'Hello response',
            'error': '',
            'return_code': 0,
            'execution_time': 1.5,
            'command': 'claude code --prompt Hello',
            'success': True
        }

        assert result_dict == expected


class TestExecutionResult:
    """ExecutionResult测试类"""

    def test_execution_result_creation(self):
        """测试ExecutionResult创建"""
        result = ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            output="Test output",
            error="",
            return_code=0,
            execution_time=2.0,
            command=["test", "command"]
        )

        assert result.status == ExecutionStatus.SUCCESS
        assert result.output == "Test output"
        assert result.error == ""
        assert result.return_code == 0
        assert result.execution_time == 2.0
        assert result.command == ["test", "command"]


class TestExecutionStatus:
    """ExecutionStatus测试类"""

    def test_execution_status_values(self):
        """测试ExecutionStatus枚举值"""
        assert ExecutionStatus.SUCCESS.value == "success"
        assert ExecutionStatus.FAILED.value == "failed"
        assert ExecutionStatus.TIMEOUT.value == "timeout"
        assert ExecutionStatus.ERROR.value == "error"


@pytest.fixture
def mock_wrapper():
    """创建模拟的ClaudeCodeWrapper"""
    return Mock(spec=ClaudeCodeWrapper)


@pytest.fixture
def sample_execution_result():
    """创建示例ExecutionResult"""
    return ExecutionResult(
        status=ExecutionStatus.SUCCESS,
        output="Sample response",
        error="",
        return_code=0,
        execution_time=1.0,
        command=["claude", "code", "--prompt", "test"]
    )