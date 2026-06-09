import os
from dataclasses import replace

import pytest

from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.tools import ToolContext, ToolRegistry
from team_agent.workspace import Workspace


def make_registry(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    return conn, ToolRegistry(test_config, conn, MemoryStore(conn))


def tool_context(member_id="alice", agent_id="alice_agent", approval_mode="default"):
    return ToolContext(
        team_id="demo_team",
        member_id=member_id,
        agent_id=agent_id,
        session_id="s1",
        turn_id="t1",
        approval_mode=approval_mode,
    )


def test_workspace_read_write_is_limited_to_current_agent(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "write_file", {"path": "notes.txt", "content": "hello"})

    assert result["status"] == "success"
    assert registry.execute(ctx, "read_file", {"path": "notes.txt"})["content"] == "hello"

    denied = registry.execute(ctx, "read_file", {"path": "../bob_agent/notes.txt"})
    assert denied["status"] == "error"
    assert denied["error_type"] == "workspace_escape"


def test_workspace_rejects_absolute_paths_and_symlink_escape(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")
    outside = test_config.data_dir / "outside.txt"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("secret", encoding="utf-8")

    absolute = registry.execute(ctx, "read_file", {"path": str(outside)})
    assert absolute["status"] == "error"
    assert absolute["error_type"] == "workspace_escape"

    workspace_root = test_config.data_dir / "workspaces" / "alice_agent"
    workspace_root.mkdir(parents=True, exist_ok=True)
    os.symlink(outside, workspace_root / "escape-link")

    symlink = registry.execute(ctx, "read_file", {"path": "escape-link"})
    assert symlink["status"] == "error"
    assert symlink["error_type"] == "workspace_escape"


def test_team_memory_write_requires_confirmation(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context()

    result = registry.execute(ctx, "team_memory_write", {"content": "退款接口周三完成。"})

    assert result["status"] == "requires_confirmation"
    assert result["tool_name"] == "team_memory_write"


def test_write_file_confirmation_depends_on_approval_mode(test_config):
    _, registry = make_registry(test_config)
    default_ctx = tool_context()
    trusted_ctx = tool_context(approval_mode="trusted_workspace")

    pending = registry.execute(default_ctx, "write_file", {"path": "notes.txt", "content": "hello"})
    success = registry.execute(trusted_ctx, "write_file", {"path": "notes.txt", "content": "hello"})

    assert pending["status"] == "requires_confirmation"
    assert success["status"] == "success"


def test_bash_confirmation_depends_on_approval_mode(test_config):
    _, registry = make_registry(test_config)
    default_ctx = tool_context()
    trusted_ctx = tool_context(approval_mode="trusted_workspace")

    pending = registry.execute(default_ctx, "bash", {"command": "printf hello"})
    success = registry.execute(trusted_ctx, "bash", {"command": "printf hello"})

    assert pending["status"] == "requires_confirmation"
    assert success["status"] == "success"
    assert success["stdout"] == "hello"
    assert success["stderr"] == ""
    assert success["returncode"] == 0


@pytest.mark.parametrize(
    "command",
    [
        "cat ../secret.txt",
        "cd .. && pwd",
        "cat /etc/passwd",
        "ls /home",
        "printf hi > /tmp/out.txt",
        "cd / && pwd",
        "cd / && cat etc/passwd | head -n 1",
    ],
)
def test_bash_rejects_obvious_workspace_escape_commands(test_config, command):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "bash", {"command": command})

    assert result["status"] == "error"
    assert result["error_type"] == "workspace_escape"


@pytest.mark.parametrize(
    "command",
    [
        "curl https://example.com",
        "wget https://example.com/file",
        "git clone https://example.com/repo.git",
        "git fetch origin",
        "git pull",
        "pip install requests",
        "pip3 install requests",
        "python -m pip install requests",
        "uv add requests",
        "npm install lodash",
        "pnpm install",
        "yarn add lodash",
    ],
)
def test_bash_rejects_network_commands_when_network_is_disabled(test_config, command):
    no_network_config = replace(test_config, bash_network_allowed=False)
    _, registry = make_registry(no_network_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "bash", {"command": command})

    assert result["status"] == "error"
    assert result["error_type"] == "network_disabled"


def test_bash_allows_simple_local_command_when_network_is_disabled(test_config):
    no_network_config = replace(test_config, bash_network_allowed=False)
    _, registry = make_registry(no_network_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "bash", {"command": "printf local"})

    assert result["status"] == "success"
    assert result["stdout"] == "local"


def test_bash_allows_and_sequence_operator(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "bash", {"command": "printf ok && printf done"})

    assert result["status"] == "success"
    assert result["stdout"] == "okdone"


def test_bash_rejects_workspace_symlink_escape(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")
    outside = test_config.data_dir / "outside.txt"
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_text("secret", encoding="utf-8")
    workspace_root = test_config.data_dir / "workspaces" / "alice_agent"
    workspace_root.mkdir(parents=True, exist_ok=True)
    os.symlink(outside, workspace_root / "escape-link")

    result = registry.execute(ctx, "bash", {"command": "cat escape-link"})

    assert result["status"] == "error"
    assert result["error_type"] == "workspace_escape"


def test_bash_rejects_background_or_long_running_patterns(test_config):
    _, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")

    result = registry.execute(ctx, "bash", {"command": "true & echo ok"})

    assert result["status"] == "error"
    assert result["error_type"] == "background_command"
    assert Workspace._looks_like_background_command("sleep 60 & echo ok")
    assert Workspace._looks_like_background_command("nohup python server.py")
    assert Workspace._looks_like_background_command("tail -f app.log")
    assert Workspace._looks_like_background_command("while true; do date; done")


def test_private_memory_tools_cannot_cross_member_boundaries(test_config):
    _, registry = make_registry(test_config)
    alice_ctx = tool_context(member_id="alice", agent_id="alice_agent")
    bob_ctx = tool_context(member_id="bob", agent_id="bob_agent")

    created = registry.execute(alice_ctx, "private_memory_write", {"content": "Alice 负责支付。"})
    assert created["status"] == "success"
    assert registry.execute(bob_ctx, "private_memory_read", {"query": "支付"})["memories"] == []

    update = registry.execute(
        bob_ctx,
        "private_memory_update",
        {"memory_id": created["memory_id"], "content": "Bob 尝试覆盖。"},
    )
    assert update["status"] == "error"
    assert update["error_type"] == "permission_denied"


def test_team_update_and_delete_use_context_team_id(test_config):
    conn, registry = make_registry(test_config)
    ctx = tool_context(approval_mode="trusted_workspace")
    other_memory_id = MemoryStore(conn).create_memory(
        scope="team",
        team_id="other_team",
        owner_member_id=None,
        content="其他团队事项。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    own_memory_id = MemoryStore(conn).create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="当前团队事项。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    update = registry.execute(
        ctx,
        "team_memory_update",
        {"memory_id": other_memory_id, "content": "不应跨团队修改。"},
        confirmed=True,
    )
    delete = registry.execute(ctx, "team_memory_delete", {"memory_id": other_memory_id}, confirmed=True)
    own_update = registry.execute(
        ctx,
        "team_memory_update",
        {"memory_id": own_memory_id, "content": "当前团队事项已更新。"},
        confirmed=True,
    )

    assert update["status"] == "error"
    assert update["error_type"] == "permission_denied"
    assert delete["status"] == "error"
    assert delete["error_type"] == "permission_denied"
    assert own_update["status"] == "success"
    assert MemoryStore(conn).search_team("other_team", "其他团队事项")
    assert MemoryStore(conn).search_team("demo_team", "已更新")


def test_send_message_to_agent_requires_confirmation_and_writes_inbox_when_confirmed(test_config):
    conn, registry = make_registry(test_config)
    ctx = tool_context()

    pending = registry.execute(
        ctx,
        "send_message_to_agent",
        {"target_agent_id": "bob_agent", "content": "请确认后端依赖。"},
    )
    success = registry.execute(
        ctx,
        "send_message_to_agent",
        {"target_agent_id": "bob_agent", "content": "请确认后端依赖。"},
        confirmed=True,
    )

    assert pending["status"] == "requires_confirmation"
    assert pending["tool_name"] == "send_message_to_agent"
    assert success["status"] == "success"
    assert success["message_id"].startswith("msg_")
    row = conn.execute("select * from agent_messages where id = ?", (success["message_id"],)).fetchone()
    assert row["team_id"] == "demo_team"
    assert row["from_agent_id"] == "alice_agent"
    assert row["to_agent_id"] == "bob_agent"
    assert row["to_member_id"] == "bob"
    assert row["content"] == "请确认后端依赖。"
    assert row["status"] == "unread"
