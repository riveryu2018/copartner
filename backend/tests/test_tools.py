# backend/tests/test_tools.py
import pytest
from pathlib import Path
from backend.agent.tools import tool_read, tool_write, tool_bash, get_agent_workspace

# ===== read 工具测试 =====

def test_tool_read_existing_file(temp_db):
    """测试读取存在的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)

    # 创建测试文件
    test_file = workspace / "test.txt"
    test_file.write_text("Hello, World!", encoding="utf-8")

    # 读取文件
    result = tool_read(agent_id, "test.txt")

    assert result["success"] is True
    assert result["content"] == "Hello, World!"
    assert result["error"] is None

def test_tool_read_nonexistent_file(temp_db):
    """测试读取不存在的文件"""
    result = tool_read("agent_test", "nonexistent.txt")

    assert result["success"] is False
    assert result["content"] is None
    assert "不存在" in result["error"]

def test_tool_read_path_traversal_attack(temp_db):
    """测试路径遍历攻击防护"""
    result = tool_read("agent_test", "../../../etc/passwd")

    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_read_absolute_path_rejected(temp_db):
    """测试拒绝绝对路径"""
    result = tool_read("agent_test", "/etc/passwd")

    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_read_subdirectory(temp_db):
    """测试读取子目录中的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)

    # 创建子目录和文件
    subdir = workspace / "notes"
    subdir.mkdir(exist_ok=True)
    test_file = subdir / "draft.txt"
    test_file.write_text("Draft content", encoding="utf-8")

    # 读取子目录文件
    result = tool_read(agent_id, "notes/draft.txt")

    assert result["success"] is True
    assert result["content"] == "Draft content"

# ===== write 工具测试 =====

def test_tool_write_new_file(temp_db):
    """测试写入新文件"""
    agent_id = "agent_test"

    result = tool_write(agent_id, "output.txt", "Test content")

    assert result["success"] is True
    assert result["error"] is None

    # 验证文件已创建
    workspace = get_agent_workspace(agent_id)
    assert (workspace / "output.txt").exists()
    assert (workspace / "output.txt").read_text() == "Test content"

def test_tool_write_overwrite_existing(temp_db):
    """测试覆盖已存在的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)

    # 创建原文件
    test_file = workspace / "data.txt"
    test_file.write_text("Original", encoding="utf-8")

    # 覆盖文件
    result = tool_write(agent_id, "data.txt", "Updated")

    assert result["success"] is True
    assert test_file.read_text() == "Updated"

def test_tool_write_path_traversal_attack(temp_db):
    """测试写入时的路径遍历攻击防护"""
    result = tool_write("agent_test", "../../../tmp/evil.txt", "Hacked")

    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_write_creates_parent_dirs(temp_db):
    """测试自动创建父目录"""
    agent_id = "agent_test"

    result = tool_write(agent_id, "deep/nested/file.txt", "Content")

    assert result["success"] is True

    workspace = get_agent_workspace(agent_id)
    assert (workspace / "deep" / "nested" / "file.txt").exists()

# ===== bash 工具测试 =====

def test_tool_bash_simple_command(temp_db):
    """测试执行简单命令"""
    agent_id = "agent_test"

    result = tool_bash(agent_id, "echo 'Hello'")

    assert result["success"] is True
    assert "Hello" in result["output"]
    assert result["error"] is None

def test_tool_bash_command_with_output(temp_db):
    """测试命令输出捕获"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)

    # 创建文件，然后用 bash 读取
    test_file = workspace / "data.txt"
    test_file.write_text("File content", encoding="utf-8")

    result = tool_bash(agent_id, "cat data.txt")

    assert result["success"] is True
    assert "File content" in result["output"]

def test_tool_bash_dangerous_command_rm_rf(temp_db):
    """测试危险命令拦截：rm -rf"""
    result = tool_bash("agent_test", "rm -rf /")

    assert result["success"] is False
    assert "禁止" in result["error"]

def test_tool_bash_dangerous_command_mkfs(temp_db):
    """测试危险命令拦截：mkfs"""
    result = tool_bash("agent_test", "mkfs /dev/sda")

    assert result["success"] is False
    assert "禁止" in result["error"]

def test_tool_bash_timeout(temp_db, monkeypatch):
    """测试命令超时"""
    monkeypatch.setattr("backend.config.BASH_TIMEOUT", 1)

    result = tool_bash("agent_test", "sleep 10")

    assert result["success"] is False
    assert "超时" in result["error"]

def test_tool_bash_cwd_is_workspace(temp_db):
    """测试命令的工作目录是 workspace"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)

    # 在 workspace 中创建文件
    test_file = workspace / "marker.txt"
    test_file.write_text("marker", encoding="utf-8")

    # 执行 ls 应该能看到文件
    result = tool_bash(agent_id, "ls marker.txt")

    assert result["success"] is True
    assert "marker.txt" in result["output"]

def test_tool_bash_stderr_captured(temp_db):
    """测试 stderr 也被捕获"""
    result = tool_bash("agent_test", "ls nonexistent_file_xyz")

    # ls 找不到文件会返回非零状态码
    assert result["success"] is False
    # stderr 应该在 output 中
    assert "nonexistent" in result["output"].lower() or "no such" in result["output"].lower()

def test_tool_bash_output_limit(temp_db, monkeypatch):
    """测试输出截断"""
    monkeypatch.setattr("backend.config.BASH_OUTPUT_LIMIT", 100)

    # 生成大量输出
    result = tool_bash("agent_test", "python3 -c \"print('A' * 1000)\"")

    assert len(result["output"]) <= 120  # 100 + 截断提示
    assert "截断" in result["output"]
