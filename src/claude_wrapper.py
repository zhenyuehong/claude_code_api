"""
Claude Code API包装器
提供Claude Code命令行接口的Python封装
"""

import subprocess
import json
import logging
import time
import uuid
import platform
import shutil
import os
from typing import Optional, Dict, Any, Tuple, List
from dataclasses import dataclass
from enum import Enum


class ExecutionStatus(Enum):
    """执行状态枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    ERROR = "error"


@dataclass
class ExecutionResult:
    """执行结果数据类"""
    status: ExecutionStatus
    output: str
    error: str
    return_code: int
    execution_time: float
    command: List[str]


class ClaudeCodeWrapper:
    """Claude Code命令行包装器"""

    @staticmethod
    def _get_claude_command() -> str:
        """获取正确的claude命令"""
        if platform.system() == 'Windows':
            # 在Windows上，首先尝试查找claude.cmd
            claude_cmd = shutil.which('claude.cmd')
            if claude_cmd:
                return claude_cmd

            # 尝试查找claude.exe
            claude_exe = shutil.which('claude.exe')
            if claude_exe:
                return claude_exe

            # 尝试常见的npm安装路径
            npm_paths = [
                r'C:\Users\%USERNAME%\AppData\Roaming\npm\claude.cmd',
                r'C:\Program Files\nodejs\claude.cmd',
                r'C:\Users\%USERNAME%\AppData\Local\npm\claude.cmd'
            ]

            import os
            for path in npm_paths:
                expanded_path = os.path.expandvars(path)
                if os.path.exists(expanded_path):
                    return expanded_path

            # 最后尝试直接使用'claude'
            return 'claude'
        else:
            # Linux/Mac上直接使用'claude'
            return 'claude'

    def __init__(self,
                 api_key: Optional[str] = None,
                 base_url: Optional[str] = None,
                 timeout: int = 60,
                 max_retries: int = 3,
                 retry_delay: float = 1.0):
        """
        初始化Claude Code包装器

        Args:
            api_key: Claude API密钥
            base_url: Claude API基础URL
            timeout: 命令执行超时时间（秒）
            max_retries: 最大重试次数
            retry_delay: 重试延迟时间（秒）
        """
        self.api_key = api_key
        self.base_url = base_url or "https://api.anthropic.com"
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.logger = logging.getLogger(__name__)

    def execute(self,
                prompt: str,
                **kwargs) -> ExecutionResult:
        """
        执行Claude Code命令

        Args:
            prompt: 提示词
            **kwargs: 其他命令参数

        Returns:
            ExecutionResult: 执行结果
        """
        return self._execute_with_retry(prompt, **kwargs)

    def _execute_with_retry(self,
                           prompt: str,
                           **kwargs) -> ExecutionResult:
        """带重试机制的执行"""
        last_result = None

        for attempt in range(self.max_retries):
            try:
                result = self._execute_single(prompt, **kwargs)

                if result.status == ExecutionStatus.SUCCESS:
                    self.logger.info(f"执行成功，尝试次数: {attempt + 1}")
                    return result
                else:
                    last_result = result
                    self.logger.warning(f"执行失败，尝试次数: {attempt + 1}, 错误: {result.error}")

            except Exception as e:
                last_result = ExecutionResult(
                    status=ExecutionStatus.ERROR,
                    output="",
                    error=f"执行异常: {str(e)}",
                    return_code=1,
                    execution_time=0,
                    command=[]
                )
                self.logger.error(f"执行异常，尝试次数: {attempt + 1}: {e}")

            # 如果不是最后一次尝试，等待后重试
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay * (2 ** attempt))  # 指数退避

        self.logger.error(f"所有重试均失败，返回最后一次结果")
        return last_result or ExecutionResult(
            status=ExecutionStatus.FAILED,
            output="",
            error="所有重试均失败",
            return_code=1,
            execution_time=0,
            command=[]
        )

    def _execute_single(self,
                       prompt: str,
                       **kwargs) -> ExecutionResult:
        """单次执行Claude Code命令"""
        start_time = time.time()

        # 构建命令
        cmd = self._build_command(prompt, **kwargs)

        # 记录Claude Code调用日志
        self.logger.info(f"🚀 [Claude Code API调用开始]")
        self.logger.info(f"📝 [提示词长度]: {len(prompt)} 字符")
        self.logger.info(f"⚙️ [命令参数]: {kwargs}")
        self.logger.info(f"🔧 [执行命令]: {' '.join(cmd)}")
        self.logger.info(f"🕐 [开始时间]: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))}")

        try:
            self.logger.debug(f"执行命令: {' '.join(cmd)}")

            # 在Windows上，如果命令是批处理文件，需要使用shell=True
            use_shell = platform.system() == 'Windows' and cmd[0].endswith('.cmd')

            # 设置环境变量，Claude Code通过环境变量读取API密钥和Base URL
            env = os.environ.copy()
            if self.api_key:
                env['ANTHROPIC_API_KEY'] = self.api_key
            if self.base_url and self.base_url != "https://api.anthropic.com":
                env['ANTHROPIC_BASE_URL'] = self.base_url

            if use_shell:
                # shell=True时需要传入字符串而不是列表
                cmd_string = ' '.join(cmd)
                result = subprocess.run(
                    cmd_string,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    check=False,
                    encoding='utf-8',
                    errors='replace',
                    shell=True,
                    env=env
                )
            else:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    check=False,
                    encoding='utf-8',
                    errors='replace',
                    shell=False,
                    env=env
                )

            execution_time = time.time() - start_time

            # 确定执行状态
            if result.returncode == 0:
                status = ExecutionStatus.SUCCESS
            else:
                status = ExecutionStatus.FAILED

            # 记录Claude Code调用完成日志
            self.logger.info(f"✅ [Claude Code API调用完成]")
            self.logger.info(f"📊 [执行状态]: {status.value}")
            self.logger.info(f"⏱️ [执行时间]: {execution_time:.3f} 秒")
            self.logger.info(f"📤 [输出长度]: {len(result.stdout)} 字符")
            if result.stderr:
                self.logger.info(f"⚠️ [错误输出]: {len(result.stderr)} 字符")
            self.logger.info(f"🔢 [返回代码]: {result.returncode}")
            self.logger.info(f"🕐 [完成时间]: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}")

            # 打印完整的输出内容
            if result.stdout:
                self.logger.info(f"📄 [完整输出]:\n{result.stdout}")

            # 打印错误内容（如果有）
            if result.stderr:
                self.logger.error(f"❌ [错误信息]:\n{result.stderr}")

            return ExecutionResult(
                status=status,
                output=result.stdout,
                error=result.stderr,
                return_code=result.returncode,
                execution_time=execution_time,
                command=cmd
            )

        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            self.logger.error(f"⏰ [Claude Code API调用超时]")
            self.logger.error(f"⏱️ [超时时间]: {self.timeout} 秒")
            self.logger.error(f"⏱️ [实际执行]: {execution_time:.3f} 秒")
            self.logger.error(f"🕐 [超时时间]: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}")

            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                output="",
                error=f"命令执行超时，超过 {self.timeout} 秒",
                return_code=124,  # timeout的退出码
                execution_time=execution_time,
                command=cmd
            )

        except Exception as e:
            execution_time = time.time() - start_time
            self.logger.error(f"💥 [Claude Code API调用异常]")
            self.logger.error(f"❌ [异常信息]: {str(e)}")
            self.logger.error(f"⏱️ [执行时间]: {execution_time:.3f} 秒")
            self.logger.error(f"🕐 [异常时间]: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}")

            return ExecutionResult(
                status=ExecutionStatus.ERROR,
                output="",
                error=f"命令执行异常: {str(e)}",
                return_code=1,
                execution_time=execution_time,
                command=cmd
            )

    def _build_command(self, prompt: str, **kwargs) -> List[str]:
        """构建Claude Code命令"""
        claude_cmd = self._get_claude_command()
        cmd = [claude_cmd, '--print']  # 使用--print选项获取非交互式输出

        # 注意：Claude Code不通过命令行参数传递API密钥，
        # 而是通过环境变量ANTHROPIC_API_KEY读取
        # 所以这里不需要添加--api-key参数

        # 添加提示词作为最后一个参数
        cmd.extend([prompt])

        # 添加其他参数
        param_mapping = {
            'format': '--format',
            'model': '--model',
            'max_tokens': '--max-tokens',
            'temperature': '--temperature',
            'output_file': '--output',
            'context_file': '--context',
            'project_dir': '--project-dir',
            'working_dir': '--working-dir',
            'api_url': '--api-url'
        }

        for key, value in kwargs.items():
            if key in param_mapping and value is not None:
                cmd.extend([param_mapping[key], str(value)])

        return cmd

    def execute_batch(self,
                      tasks: List[Dict[str, Any]]) -> List[ExecutionResult]:
        """
        批量执行多个任务

        Args:
            tasks: 任务列表，每个任务包含prompt和options

        Returns:
            List[ExecutionResult]: 执行结果列表
        """
        results = []

        self.logger.info(f"开始批量执行 {len(tasks)} 个任务")

        for i, task in enumerate(tasks):
            prompt = task.get('prompt', '')
            options = task.get('options', {})
            task_id = task.get('id', f"task_{i+1}")

            self.logger.info(f"执行任务 {task_id}")

            result = self.execute(prompt, **options)
            results.append(result)

            # 记录任务执行情况
            if result.status == ExecutionStatus.SUCCESS:
                self.logger.info(f"任务 {task_id} 执行成功")
            else:
                self.logger.error(f"任务 {task_id} 执行失败: {result.error}")

        self.logger.info(f"批量执行完成，成功: {sum(1 for r in results if r.status == ExecutionStatus.SUCCESS)}/{len(results)}")

        return results

    def check_claude_availability(self) -> bool:
        """检查Claude Code是否可用"""
        try:
            claude_cmd = self._get_claude_command()
            result = subprocess.run(
                [claude_cmd, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_version(self) -> Optional[str]:
        """获取Claude Code版本信息"""
        try:
            claude_cmd = self._get_claude_command()
            result = subprocess.run(
                [claude_cmd, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception as e:
            self.logger.error(f"获取版本信息失败: {e}")

        return None

    def to_dict(self, result: ExecutionResult) -> Dict[str, Any]:
        """将ExecutionResult转换为字典"""
        return {
            'status': result.status.value,
            'output': result.output,
            'error': result.error,
            'return_code': result.return_code,
            'execution_time': result.execution_time,
            'command': ' '.join(result.command),
            'success': result.status == ExecutionStatus.SUCCESS
        }