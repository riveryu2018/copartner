# backend/tests/test_prompt_builder.py
import pytest
from backend.agent.prompt_builder import load_memory, build_system_prompt, build_messages
from backend.database import get_db, User, Agent, Session, Message
from backend.agent.tools import get_agent_workspace


def test_load_memory_exists(temp_db):
    """测试加载存在的 memory.md"""
    agent_id = "agent_test_mem_exists"
    workspace = get_agent_workspace(agent_id)
    memory_path = workspace / "memory.md"
    memory_path.write_text("# Memory\n\nSome context here", encoding="utf-8")

    content = load_memory(agent_id)
    assert content == "# Memory\n\nSome context here"


def test_load_memory_not_exists(temp_db):
    """测试加载不存在的 memory.md 返回空字符串"""
    agent_id = "agent_test_mem_not_exists"

    content = load_memory(agent_id)
    assert content == ""


def test_load_memory_empty_file(temp_db):
    """测试加载空 memory.md"""
    agent_id = "agent_test_mem_empty"
    workspace = get_agent_workspace(agent_id)
    memory_path = workspace / "memory.md"
    memory_path.write_text("", encoding="utf-8")

    content = load_memory(agent_id)
    assert content == ""


def test_build_system_prompt_personal_with_memory(temp_db):
    """测试个人会话 system prompt 包含 memory"""
    agent_id = "agent_test_prompt_personal"
    workspace = get_agent_workspace(agent_id)
    memory_path = workspace / "memory.md"
    memory_path.write_text("# My Memory\n\nI like Python", encoding="utf-8")

    prompt = build_system_prompt(agent_id, "personal")

    assert "# My Memory" in prompt
    assert "I like Python" in prompt
    assert "不要修改 memory.md" not in prompt


def test_build_system_prompt_group_readonly_instruction(temp_db):
    """测试群组会话 system prompt 包含只读指令"""
    agent_id = "agent_test_prompt_group"
    workspace = get_agent_workspace(agent_id)
    memory_path = workspace / "memory.md"
    memory_path.write_text("# Shared Memory", encoding="utf-8")

    prompt = build_system_prompt(agent_id, "group")

    assert "# Shared Memory" in prompt
    assert "不要修改 memory.md" in prompt


def test_build_system_prompt_no_memory(temp_db):
    """测试无 memory 时的 system prompt"""
    agent_id = "agent_test_prompt_no_mem"

    prompt = build_system_prompt(agent_id, "personal")

    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "智能助手" in prompt


def test_build_messages_empty(temp_db):
    """测试空消息历史"""
    with get_db() as db:
        session = Session(id="sess_empty", name="空会话", type="personal")
        db.add(session)
        db.commit()

    messages = build_messages("sess_empty")
    assert messages == []


def test_build_messages_user_assistant(temp_db):
    """测试用户-助手消息转换"""
    with get_db() as db:
        user = User(id="user1", name="用户1")
        db.add(user)
        db.commit()

        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess_conv", name="对话", type="personal")
        db.add_all([agent, session])
        db.commit()

        msg1 = Message(
            session_id="sess_conv",
            turn_id="turn1",
            author_type="human",
            author_id="user1",
            content="Hello"
        )
        msg2 = Message(
            session_id="sess_conv",
            turn_id="turn2",
            author_type="agent",
            author_id="agent1",
            content="Hi there!"
        )
        db.add_all([msg1, msg2])
        db.commit()

    messages = build_messages("sess_conv")

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hi there!"


def test_build_messages_limit(temp_db):
    """测试消息数量限制"""
    with get_db() as db:
        session = Session(id="sess_limit", name="限制测试", type="personal")
        db.add(session)
        db.commit()

        # 创建10条消息
        for i in range(10):
            msg = Message(
                session_id="sess_limit",
                turn_id=f"turn{i}",
                author_type="human",
                author_id="user1",
                content=f"Message {i}"
            )
            db.add(msg)
        db.commit()

    # 只获取前5条
    messages = build_messages("sess_limit", limit=5)
    assert len(messages) == 5
    assert messages[0]["content"] == "Message 0"
    assert messages[4]["content"] == "Message 4"


def test_build_messages_group_includes_precise_time_and_speaker(temp_db):
    """群聊上下文应标注每条消息的精确时间和发言者。"""
    from datetime import datetime

    with get_db() as db:
        user = User(id="user_group_ctx", name="上下文用户")
        db.add(user)
        db.commit()

        agent = Agent(id="agent_group_ctx", user_id="user_group_ctx", name="上下文 Agent")
        session = Session(id="sess_group_ctx", name="上下文群聊", type="group")
        db.add_all([agent, session])
        db.commit()

        db.add_all([
            Message(
                session_id="sess_group_ctx",
                turn_id="turn_human",
                author_type="human",
                author_id="user_group_ctx",
                content="大家看这个方案",
                created=datetime(2026, 6, 21, 12, 30, 45, 123456),
            ),
            Message(
                session_id="sess_group_ctx",
                turn_id="turn_agent",
                author_type="agent",
                author_id="agent_group_ctx",
                content="我建议保留核心范围",
                created=datetime(2026, 6, 21, 12, 31, 1, 654321),
            ),
        ])
        db.commit()

    messages = build_messages("sess_group_ctx")

    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "[2026-06-21T12:30:45.123456Z] 上下文用户 (human:user_group_ctx): 大家看这个方案"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "[2026-06-21T12:31:01.654321Z] 上下文 Agent (agent:agent_group_ctx): 我建议保留核心范围"
