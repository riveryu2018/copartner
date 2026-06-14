# backend/agent/tools.py
from pathlib import Path
from backend.config import AGENTS_DIR, BASH_TIMEOUT, BASH_OUTPUT_LIMIT
import subprocess

# 危险命令黑名单
DANGEROUS_COMMANDS = [
    "rm -rf",
    "mkfs",
    "dd if=",
    "format",
    "> /dev",
    "chmod 777",
    "chown root",
]

def get_agent_workspace(agent_id: str) -> Path:
    """获取 Agent workspace 路径并确保存在"""
    workspace = AGENTS_DIR / agent_id / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace

def tool_read(agent_id: str, path: str) -> dict:
    """读取文件工具

    Args:
        agent_id: Agent ID
        path: 相对于 workspace 的文件路径

    Returns:
        {"success": bool, "content": str | None, "error": str | None}
    """
    workspace = get_agent_workspace(agent_id)
    file_path = workspace / path

    # 安全检查：确保解析后的路径在 workspace 内
    try:
        file_path_resolved = file_path.resolve()
        workspace_resolved = workspace.resolve()

        # 检查路径是否以 workspace 开头
        if not str(file_path_resolved).startswith(str(workspace_resolved)):
            return {
                "success": False,
                "content": None,
                "error": "路径超出 workspace 范围"
            }
    except Exception as e:
        return {
            "success": False,
            "content": None,
            "error": f"路径解析失败: {str(e)}"
        }

    # 读取文件
    try:
        content = file_path_resolved.read_text(encoding="utf-8")
        return {"success": True, "content": content, "error": None}
    except FileNotFoundError:
        return {"success": False, "content": None, "error": "文件不存在"}
    except UnicodeDecodeError:
        return {"success": False, "content": None, "error": "文件编码错误（非 UTF-8）"}
    except Exception as e:
        return {"success": False, "content": None, "error": f"读取失败: {str(e)}"}

def tool_write(agent_id: str, path: str, content: str) -> dict:
    """写入文件工具

    Args:
        agent_id: Agent ID
        path: 相对于 workspace 的文件路径
        content: 文件内容

    Returns:
        {"success": bool, "error": str | None}
    """
    workspace = get_agent_workspace(agent_id)
    file_path = workspace / path

    # 安全检查
    try:
        file_path_resolved = file_path.resolve()
        workspace_resolved = workspace.resolve()

        if not str(file_path_resolved).startswith(str(workspace_resolved)):
            return {"success": False, "error": "路径超出 workspace 范围"}
    except Exception as e:
        return {"success": False, "error": f"路径解析失败: {str(e)}"}

    # 确保父目录存在
    file_path_resolved.parent.mkdir(parents=True, exist_ok=True)

    # 写入文件
    try:
        file_path_resolved.write_text(content, encoding="utf-8")
        return {"success": True, "error": None}
    except Exception as e:
        return {"success": False, "error": f"写入失败: {str(e)}"}

def tool_bash(agent_id: str, command: str) -> dict:
    """执行 bash 命令工具

    Args:
        agent_id: Agent ID
        command: 要执行的命令

    Returns:
        {"success": bool, "output": str, "error": str | None}
    """
    # 危险命令检测
    for dangerous in DANGEROUS_COMMANDS:
        if dangerous in command:
            return {
                "success": False,
                "output": "",
                "error": f"禁止执行危险命令：{dangerous}"
            }

    workspace = get_agent_workspace(agent_id)

    # 动态导入配置以支持 monkeypatch
    from backend import config

    # 执行命令
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=config.BASH_TIMEOUT
        )

        output = result.stdout + result.stderr

        # 输出截断
        if len(output) > config.BASH_OUTPUT_LIMIT:
            output = output[:config.BASH_OUTPUT_LIMIT] + "\n... (输出已截断)"

        # 非零退出码视为失败
        if result.returncode != 0:
            return {
                "success": False,
                "output": output,
                "error": f"命令退出码: {result.returncode}"
            }

        return {"success": True, "output": output, "error": None}

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": f"命令执行超时（{config.BASH_TIMEOUT}秒）"
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": f"执行失败: {str(e)}"
        }
