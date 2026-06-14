# backend/tests/test_message_handler.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from backend.websocket.message_handler import MessageHandler
from backend.websocket.connection_manager import ConnectionManager
from backend.database.models import User, Agent, Session, SessionMember, Message


@pytest.fixture
def connection_manager():
    """创建 ConnectionManager mock"""
    return AsyncMock(spec=ConnectionManager)


@pytest.fixture
def message_handler(connection_manager):
    """创建 MessageHandler 实例"""
    return MessageHandler(connection_manager)


@pytest.mark.asyncio
async def test_handle_user_message(message_handler, connection_manager, temp_db):
    """测试处理用户消息"""
    from backend.database.db import get_db

    # 创建测试数据
    with get_db() as db:
        user = User(id="user_1", name="张三", created=datetime.utcnow())
        session = Session(id="sess_1", name="测试会话", type="personal", created=datetime.utcnow())
        db.add_all([user, session])
        db.commit()

    # 构造 WebSocket 消息
    websocket = AsyncMock()
    payload = {
        "type": "user_message",
        "session_id": "sess_1",
        "user_id": "user_1",
        "content": "你好"
    }

    result = await message_handler.handle_message(websocket, payload)

    # 验证返回成功
    assert result["success"] is True
    assert "message_id" in result

    # 验证消息已保存到数据库
    with get_db() as db:
        message = db.query(Message).filter_by(content="你好").first()
        assert message is not None
        assert message.author_id == "user_1"
        assert message.author_type == "human"
        assert message.session_id == "sess_1"

    # 验证广播了消息
    connection_manager.broadcast_to_session.assert_called_once()
    broadcast_call = connection_manager.broadcast_to_session.call_args
    assert broadcast_call[0][0] == "sess_1"  # session_id
    assert broadcast_call[1]["exclude"] == websocket  # 排除发送者


@pytest.mark.asyncio
async def test_handle_user_message_missing_fields(message_handler):
    """测试处理缺少必需字段的用户消息"""
    websocket = AsyncMock()
    payload = {
        "type": "user_message",
        "session_id": "sess_1"
        # 缺少 user_id 和 content
    }

    result = await message_handler.handle_message(websocket, payload)

    # 验证返回错误
    assert result["success"] is False
    assert "error" in result


@pytest.mark.asyncio
async def test_handle_at_agent(message_handler, connection_manager, temp_db):
    """测试处理 @Agent 消息"""
    from backend.database.db import get_db

    # 创建测试数据
    with get_db() as db:
        user = User(id="user_1", name="张三", created=datetime.utcnow())
        db.add(user)
        db.commit()

        agent = Agent(id="agent_1", user_id="user_1", name="张三的Agent", created=datetime.utcnow())
        session = Session(id="sess_1", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent, session])
        db.commit()

        member = SessionMember(session_id="sess_1", user_id="user_1", agent_id="agent_1")
        db.add(member)
        db.commit()

    websocket = AsyncMock()
    payload = {
        "type": "at_agent",
        "session_id": "sess_1",
        "user_id": "user_1",
        "agent_id": "agent_1",
        "content": "@张三的Agent 你好"
    }

    # Mock Agent 执行
    with patch("backend.websocket.message_handler.trigger_agent_response") as mock_trigger:
        mock_trigger.return_value = None

        result = await message_handler.handle_message(websocket, payload)

        # 验证返回成功
        assert result["success"] is True

        # 验证触发了 Agent 响应
        mock_trigger.assert_called_once()


@pytest.mark.asyncio
async def test_handle_trigger_agents(message_handler, connection_manager, temp_db):
    """测试处理触发所有 Agent 参与讨论"""
    from backend.database.db import get_db

    # 创建测试数据
    with get_db() as db:
        user1 = User(id="user_1", name="张三", created=datetime.utcnow())
        user2 = User(id="user_2", name="李四", created=datetime.utcnow())
        db.add_all([user1, user2])
        db.commit()

        agent1 = Agent(id="agent_1", user_id="user_1", name="张三的Agent", created=datetime.utcnow())
        agent2 = Agent(id="agent_2", user_id="user_2", name="李四的Agent", created=datetime.utcnow())
        session = Session(id="sess_1", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent1, agent2, session])
        db.commit()

        member1 = SessionMember(session_id="sess_1", user_id="user_1", agent_id="agent_1")
        member2 = SessionMember(session_id="sess_1", user_id="user_2", agent_id="agent_2")
        db.add_all([member1, member2])
        db.commit()

    websocket = AsyncMock()
    payload = {
        "type": "trigger_agents",
        "session_id": "sess_1",
        "user_id": "user_1"
    }

    # Mock Agent 执行
    with patch("backend.websocket.message_handler.trigger_agent_response") as mock_trigger:
        mock_trigger.return_value = None

        result = await message_handler.handle_message(websocket, payload)

        # 验证返回成功
        assert result["success"] is True

        # 验证触发了所有 Agent（2个）
        assert mock_trigger.call_count == 2


@pytest.mark.asyncio
async def test_handle_generate_outcome(message_handler, connection_manager, temp_db):
    """测试处理生成讨论结论"""
    from backend.database.db import get_db

    # 创建测试数据
    with get_db() as db:
        user = User(id="user_1", name="张三", created=datetime.utcnow())
        db.add(user)
        db.commit()

        agent = Agent(id="agent_1", user_id="user_1", name="张三的Agent", created=datetime.utcnow())
        session = Session(id="sess_1", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent, session])
        db.commit()

        member = SessionMember(session_id="sess_1", user_id="user_1", agent_id="agent_1")
        db.add(member)
        db.commit()

    websocket = AsyncMock()
    payload = {
        "type": "generate_outcome",
        "session_id": "sess_1",
        "user_id": "user_1"
    }

    # Mock 生成结论
    with patch("backend.websocket.message_handler.generate_discussion_outcome") as mock_generate:
        mock_generate.return_value = None

        result = await message_handler.handle_message(websocket, payload)

        # 验证返回成功
        assert result["success"] is True

        # 验证调用了生成结论
        mock_generate.assert_called_once()


@pytest.mark.asyncio
async def test_handle_unknown_message_type(message_handler):
    """测试处理未知消息类型"""
    websocket = AsyncMock()
    payload = {
        "type": "unknown_type",
        "data": "test"
    }

    result = await message_handler.handle_message(websocket, payload)

    # 验证返回错误
    assert result["success"] is False
    assert "不支持的消息类型" in result["error"]


@pytest.mark.asyncio
async def test_handle_message_with_exception(message_handler):
    """测试处理消息时发生异常"""
    websocket = AsyncMock()
    payload = {
        "type": "user_message",
        "session_id": "nonexistent_session",
        "user_id": "nonexistent_user",
        "content": "test"
    }

    result = await message_handler.handle_message(websocket, payload)

    # 验证返回错误
    assert result["success"] is False
    assert "error" in result


@pytest.mark.asyncio
async def test_broadcast_agent_started(message_handler, connection_manager):
    """测试广播 Agent 开始工作事件"""
    session_id = "sess_1"
    agent_id = "agent_1"
    turn_id = "turn_1"

    await message_handler.broadcast_agent_started(session_id, agent_id, turn_id)

    # 验证调用了广播
    connection_manager.broadcast_to_session.assert_called_once()
    broadcast_call = connection_manager.broadcast_to_session.call_args
    assert broadcast_call[0][0] == session_id

    message = broadcast_call[0][1]
    assert message["type"] == "agent.started"
    assert message["agent_id"] == agent_id
    assert message["turn_id"] == turn_id


@pytest.mark.asyncio
async def test_broadcast_thinking_delta(message_handler, connection_manager):
    """测试广播思考增量"""
    session_id = "sess_1"
    agent_id = "agent_1"
    turn_id = "turn_1"
    round_index = 0
    delta = "正在分析问题..."

    await message_handler.broadcast_thinking_delta(
        session_id, agent_id, turn_id, round_index, delta
    )

    connection_manager.broadcast_to_session.assert_called_once()
    broadcast_call = connection_manager.broadcast_to_session.call_args
    message = broadcast_call[0][1]

    assert message["type"] == "agent.thinking_delta"
    assert message["agent_id"] == agent_id
    assert message["round_index"] == round_index
    assert message["delta"] == delta


@pytest.mark.asyncio
async def test_broadcast_tool_call(message_handler, connection_manager):
    """测试广播工具调用"""
    session_id = "sess_1"
    agent_id = "agent_1"
    turn_id = "turn_1"
    round_index = 1
    tool_name = "read"
    tool_args = {"path": "test.txt"}

    await message_handler.broadcast_tool_call(
        session_id, agent_id, turn_id, round_index, tool_name, tool_args
    )

    connection_manager.broadcast_to_session.assert_called_once()
    message = connection_manager.broadcast_to_session.call_args[0][1]

    assert message["type"] == "agent.tool_call"
    assert message["tool_name"] == tool_name
    assert message["tool_args"] == tool_args


@pytest.mark.asyncio
async def test_broadcast_answer_delta(message_handler, connection_manager):
    """测试广播回答增量"""
    session_id = "sess_1"
    agent_id = "agent_1"
    turn_id = "turn_1"
    round_index = 2
    delta = "根据分析"

    await message_handler.broadcast_answer_delta(
        session_id, agent_id, turn_id, round_index, delta
    )

    connection_manager.broadcast_to_session.assert_called_once()
    message = connection_manager.broadcast_to_session.call_args[0][1]

    assert message["type"] == "agent.answer_delta"
    assert message["delta"] == delta


@pytest.mark.asyncio
async def test_broadcast_answer_completed(message_handler, connection_manager):
    """测试广播回答完成"""
    session_id = "sess_1"
    agent_id = "agent_1"
    turn_id = "turn_1"
    message_id = "msg_123"

    await message_handler.broadcast_answer_completed(
        session_id, agent_id, turn_id, message_id
    )

    connection_manager.broadcast_to_session.assert_called_once()
    message = connection_manager.broadcast_to_session.call_args[0][1]

    assert message["type"] == "agent.answer_completed"
    assert message["message_id"] == message_id
