# backend/tests/test_message_handler.py
import asyncio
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

    with patch.object(message_handler, "run_agent_response", new_callable=AsyncMock) as mock_run:
        result = await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0)

    assert result["success"] is True
    mock_run.assert_called_once_with("sess_1", "agent_1", "user_1")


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

    with patch.object(message_handler, "run_agent_response", new_callable=AsyncMock) as mock_run:
        result = await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0.05)

    assert result["success"] is True
    assert mock_run.call_count == 3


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

    with patch.object(message_handler, "run_discussion_outcome", new_callable=AsyncMock) as mock_run:
        result = await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0)

    assert result["success"] is True
    mock_run.assert_called_once()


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

@pytest.mark.asyncio
async def test_handle_spec_send_message_alias_broadcasts_to_sender_and_assigns_seq(message_handler, connection_manager, temp_db):
    """规格消息类型 send_message 应保存、分配 session_seq，并广播给所有端。"""
    from backend.database.db import get_db
    from backend.database.models import SessionEvent

    with get_db() as db:
        db.add(User(id="user_1", name="张三", created=datetime.utcnow()))
        db.add(Session(id="sess_1", name="群聊", type="group", created=datetime.utcnow()))
        db.commit()

    websocket = AsyncMock()
    result = await message_handler.handle_message(websocket, {
        "type": "send_message",
        "session_id": "sess_1",
        "user_id": "user_1",
        "content": "规格消息类型",
    })

    assert result["success"] is True
    connection_manager.broadcast_to_session.assert_called_once()
    assert "exclude" not in connection_manager.broadcast_to_session.call_args.kwargs

    with get_db() as db:
        event = db.query(SessionEvent).filter_by(session_id="sess_1").one()
        assert event.session_seq == 1
        assert event.event_type == "message.created"


@pytest.mark.asyncio
async def test_handle_spec_mention_and_ask_agents_aliases(message_handler, connection_manager, temp_db):
    """规格消息类型 mention_agent / ask_agents 应兼容后端处理。"""
    from backend.database.db import get_db

    with get_db() as db:
        user1 = User(id="user_1", name="张三", created=datetime.utcnow())
        user2 = User(id="user_2", name="李四", created=datetime.utcnow())
        db.add_all([user1, user2])
        db.commit()
        agent1 = Agent(id="agent_1", user_id="user_1", name="张三的 Agent", created=datetime.utcnow())
        agent2 = Agent(id="agent_2", user_id="user_2", name="李四的 Agent", created=datetime.utcnow())
        session = Session(id="sess_1", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent1, agent2, session])
        db.commit()
        db.add_all([
            SessionMember(session_id="sess_1", user_id="user_1", agent_id="agent_1"),
            SessionMember(session_id="sess_1", user_id="user_2", agent_id="agent_2"),
        ])
        db.commit()

    websocket = AsyncMock()
    with patch.object(message_handler, "run_agent_response", new_callable=AsyncMock) as mock_run:
        mention_result = await message_handler.handle_message(websocket, {
            "type": "mention_agent",
            "session_id": "sess_1",
            "user_id": "user_1",
            "agent_id": "agent_1",
            "content": "@张三的 Agent 看看范围",
        })
        ask_result = await message_handler.handle_message(websocket, {
            "type": "ask_agents",
            "session_id": "sess_1",
            "user_id": "user_1",
        })
        await asyncio.sleep(0.05)

    assert mention_result["success"] is True
    assert ask_result["success"] is True
    assert mock_run.call_count == 4

@pytest.mark.asyncio
async def test_personal_send_message_triggers_current_user_agent(message_handler, connection_manager, temp_db):
    """个人 session 发送消息后应触发当前用户自己的 Personal Agent。"""
    from backend.database.db import get_db

    with get_db() as db:
        db.add(User(id="user_1", name="张三", created=datetime.utcnow()))
        db.commit()
        db.add(Agent(id="agent_1", user_id="user_1", name="张三的 Agent", created=datetime.utcnow()))
        db.add(Session(id="sess_personal", name="张三 Agent", type="personal", created=datetime.utcnow()))
        db.commit()
        db.add(SessionMember(session_id="sess_personal", user_id="user_1", agent_id="agent_1"))
        db.commit()

    websocket = AsyncMock()
    with patch("backend.websocket.message_handler.trigger_agent_response") as mock_trigger:
        result = await message_handler.handle_message(websocket, {
            "type": "send_message",
            "session_id": "sess_personal",
            "user_id": "user_1",
            "content": "帮我记一下 Demo 范围",
        })

    assert result["success"] is True
    mock_trigger.assert_called_once()
    assert mock_trigger.call_args.args[:3] == ("sess_personal", "agent_1", "user_1")


def test_run_react_once_outcome_uses_dedicated_instruction(temp_db):
    """真实模型生成 Discussion Outcome 时应使用专用整理结论指令。"""
    from backend.database.db import get_db
    from backend.websocket import message_handler as module

    with get_db() as db:
        user = User(id="user_1", name="张三", created=datetime.utcnow())
        db.add(user)
        db.commit()

        agent = Agent(id="agent_1", user_id="user_1", name="张三的Agent", created=datetime.utcnow())
        session = Session(id="sess_outcome_prompt", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent, session])
        db.commit()

        db.add(Message(
            session_id="sess_outcome_prompt",
            turn_id="turn_old",
            author_type="human",
            author_id="user_1",
            content="@张三的 Agent 请用一句话说明真实模型是否在工作",
            created=datetime.utcnow(),
        ))
        db.commit()

    captured = {}

    class CapturingClient:
        def stream_chat_completion(self, messages, tools=None):
            raise NotImplementedError

        def chat_completion(self, messages, tools=None):
            captured["messages"] = messages
            captured["tools"] = tools
            return {
                "id": "capture",
                "object": "chat.completion",
                "created": 1,
                "model": "mock",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": "## 当前共识\n- ok\n\n## 未决问题\n- none\n\n## 下一步\n1. next"},
                    "finish_reason": "stop",
                }],
            }

    with patch.object(module, "_create_llm_client", return_value=CapturingClient()):
        result = module._run_react_once("sess_outcome_prompt", "agent_1", "group", "outcome")

    assert result["success"] is True
    assert captured["messages"][-1]["role"] == "user"
    assert "请整理当前群组讨论结论" in captured["messages"][-1]["content"]
    assert "## 当前共识" in captured["messages"][-1]["content"]
    assert "不要回复普通聊天建议" in captured["messages"][-1]["content"]


@pytest.mark.asyncio
async def test_run_agent_response_broadcasts_tool_stages(message_handler, connection_manager, temp_db):
    """Agent 工具调用应作为阶段事件广播给前端工作流。"""
    from backend.database.db import get_db

    with get_db() as db:
        user = User(id="user_tool", name="张三", created=datetime.utcnow())
        db.add(user)
        db.commit()
        agent = Agent(id="agent_tool", user_id="user_tool", name="张三的 Agent", created=datetime.utcnow())
        session = Session(id="sess_tool", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([agent, session])
        db.commit()

    def fake_run(session_id, agent_id, session_type, purpose, handler, turn_id, loop):
        import asyncio

        asyncio.run_coroutine_threadsafe(
            handler.broadcast_tool_call(session_id, agent_id, turn_id, 1, "read", {"path": "memory.md"}),
            loop,
        )
        asyncio.run_coroutine_threadsafe(
            handler.broadcast_tool_result(session_id, agent_id, turn_id, 1, {"success": True, "content": "记忆内容"}),
            loop,
        )
        return {
            "success": True,
            "final_response": "读取完成",
            "rounds": 2,
            "tool_calls": [{
                "tool": "read",
                "args": {"path": "memory.md"},
                "result": {"success": True, "content": "记忆内容"},
            }],
            "error": None,
        }

    with patch("backend.websocket.message_handler._run_react_once", side_effect=fake_run):
        await message_handler.run_agent_response("sess_tool", "agent_tool", "user_tool")

    event_types = [call.args[1]["type"] for call in connection_manager.broadcast_to_session.call_args_list]
    assert "agent.started" in event_types
    assert "agent.thinking_delta" not in event_types
    assert "agent.tool_call" in event_types
    assert "agent.tool_result" in event_types
    assert "agent.answer_delta" in event_types
    assert "agent.answer_completed" in event_types


@pytest.mark.asyncio
async def test_run_agent_response_failure_creates_agent_message_card(message_handler, connection_manager, temp_db):
    """Agent 失败时也应保存并广播一条 Agent 消息，避免群聊中无卡片。"""
    from backend.database.db import get_db

    with get_db() as db:
        db.add(User(id="user_fail", name="张三", created=datetime.utcnow()))
        db.commit()
        db.add(Agent(id="agent_fail", user_id="user_fail", name="张三的 Agent", created=datetime.utcnow()))
        db.add(Session(id="sess_fail", name="群聊", type="group", created=datetime.utcnow()))
        db.commit()

    def fake_run(*args, **kwargs):
        return {
            "success": False,
            "final_response": "",
            "rounds": 5,
            "tool_calls": [],
            "error": "超过最大轮数限制（5）",
        }

    with patch("backend.websocket.message_handler._run_react_once", side_effect=fake_run):
        await message_handler.run_agent_response("sess_fail", "agent_fail", "user_fail")

    with get_db() as db:
        message = db.query(Message).filter_by(session_id="sess_fail", author_type="agent", author_id="agent_fail").one()
        assert "执行失败" in message.content
        assert "超过最大轮数限制" in message.content

    events = [call.args[1] for call in connection_manager.broadcast_to_session.call_args_list]
    assert any(event["type"] == "message.created" and event["author_id"] == "agent_fail" for event in events)
    assert any(event["type"] == "agent.answer_completed" for event in events)


@pytest.mark.asyncio
async def test_run_agent_response_exception_creates_agent_message_card(message_handler, connection_manager, temp_db):
    """Agent 抛异常时也应保存并广播一条 Agent 错误消息。"""
    from backend.database.db import get_db

    with get_db() as db:
        db.add(User(id="user_exc", name="李四", created=datetime.utcnow()))
        db.commit()
        db.add(Agent(id="agent_exc", user_id="user_exc", name="李四的 Agent", created=datetime.utcnow()))
        db.add(Session(id="sess_exc", name="群聊", type="group", created=datetime.utcnow()))
        db.commit()

    with patch("backend.websocket.message_handler._run_react_once", side_effect=RuntimeError("模型连接失败")):
        await message_handler.run_agent_response("sess_exc", "agent_exc", "user_exc")

    with get_db() as db:
        message = db.query(Message).filter_by(session_id="sess_exc", author_type="agent", author_id="agent_exc").one()
        assert "执行失败" in message.content
        assert "模型连接失败" in message.content

    events = [call.args[1] for call in connection_manager.broadcast_to_session.call_args_list]
    assert any(event["type"] == "message.created" and event["author_id"] == "agent_exc" for event in events)
    assert any(event["type"] == "agent.answer_completed" for event in events)


@pytest.mark.asyncio
async def test_handle_generate_outcome_uses_session_team_agent(message_handler, temp_db):
    """整理结论应由群聊绑定的 Team Agent 执行，而不是当前用户自己的 Agent。"""
    from backend.database.db import get_db

    with get_db() as db:
        db.add_all([
            User(id="user_owner", name="发起人", created=datetime.utcnow()),
            User(id="user_team_agent", name="Team Agent", created=datetime.utcnow()),
        ])
        db.commit()
        db.add_all([
            Agent(id="agent_owner", user_id="user_owner", name="发起人的 Agent", created=datetime.utcnow()),
            Agent(id="team_agent_outcome", user_id="user_team_agent", name="结论 Team Agent", created=datetime.utcnow()),
            Session(id="sess_team_outcome", name="结论群聊", type="group", team_agent_id="team_agent_outcome", created=datetime.utcnow()),
        ])
        db.commit()

    websocket = AsyncMock()
    payload = {"type": "generate_outcome", "session_id": "sess_team_outcome", "user_id": "user_owner"}

    with patch.object(message_handler, "run_discussion_outcome", new_callable=AsyncMock) as mock_run:
        result = await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0)

    assert result["success"] is True
    mock_run.assert_called_once_with("sess_team_outcome", "team_agent_outcome", "user_owner")


@pytest.mark.asyncio
async def test_handle_trigger_agents_includes_team_agent(message_handler, temp_db):
    """让 Agent 参与讨论应触发个人 Agent 和群聊 Team Agent。"""
    from backend.database.db import get_db

    with get_db() as db:
        db.add_all([
            User(id="user_a", name="用户A", created=datetime.utcnow()),
            User(id="user_b", name="用户B", created=datetime.utcnow()),
            User(id="user_team_agent", name="Team Agent", created=datetime.utcnow()),
        ])
        db.commit()
        db.add_all([
            Agent(id="agent_a", user_id="user_a", name="A Agent", created=datetime.utcnow()),
            Agent(id="agent_b", user_id="user_b", name="B Agent", created=datetime.utcnow()),
            Agent(id="team_agent_discuss", user_id="user_team_agent", name="讨论 Team Agent", created=datetime.utcnow()),
            Session(id="sess_team_discuss", name="讨论群聊", type="group", team_agent_id="team_agent_discuss", created=datetime.utcnow()),
        ])
        db.commit()
        db.add_all([
            SessionMember(session_id="sess_team_discuss", user_id="user_a", agent_id="agent_a"),
            SessionMember(session_id="sess_team_discuss", user_id="user_b", agent_id="agent_b"),
        ])
        db.commit()

    websocket = AsyncMock()
    payload = {"type": "ask_agents", "session_id": "sess_team_discuss", "user_id": "user_a"}

    with patch.object(message_handler, "run_agent_response", new_callable=AsyncMock) as mock_run:
        result = await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0.05)

    assert result == {"success": True, "agent_count": 3}
    assert [call.args[:3] for call in mock_run.call_args_list] == [
        ("sess_team_discuss", "agent_a", "user_a"),
        ("sess_team_discuss", "agent_b", "user_a"),
        ("sess_team_discuss", "team_agent_discuss", "user_a"),
    ]

@pytest.mark.asyncio
async def test_handle_trigger_agents_rejects_duplicate_while_active(message_handler, connection_manager, temp_db):
    """让 Agent 参与讨论运行中时拒绝重复触发。"""
    from backend.database.db import get_db

    with get_db() as db:
        user = User(id="user_group_lock", name="张三", created=datetime.utcnow())
        session = Session(id="sess_group_lock", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([user, session])
        db.commit()
        agent = Agent(id="agent_group_lock", user_id="user_group_lock", name="张三的 Agent", created=datetime.utcnow())
        db.add(agent)
        db.commit()
        db.add(SessionMember(session_id=session.id, user_id=user.id, agent_id=agent.id))
        db.commit()

    websocket = AsyncMock()
    payload = {"type": "trigger_agents", "session_id": "sess_group_lock", "user_id": "user_group_lock"}

    can_finish = asyncio.Event()
    started = asyncio.Event()

    async def wait_until_released(session_id, agent_id, user_id, purpose="reply"):
        started.set()
        await can_finish.wait()

    with patch.object(message_handler, "run_agent_response", side_effect=wait_until_released):
        first = await message_handler.handle_message(websocket, payload)
        await asyncio.wait_for(started.wait(), timeout=1)
        second = await message_handler.handle_message(websocket, payload)
        can_finish.set()
        await asyncio.sleep(0.05)

    assert first["success"] is True
    assert second["success"] is False
    assert "Agent 正在参与讨论" in second["error"]
    broadcast_types = [call.args[1]["type"] for call in connection_manager.broadcast_to_session.call_args_list]
    assert "session_task.started" in broadcast_types
    assert "session_task.completed" in broadcast_types


@pytest.mark.asyncio
async def test_handle_generate_outcome_rejects_duplicate_while_active(message_handler, connection_manager, temp_db):
    """整理结论运行中时拒绝重复触发。"""
    from backend.database.db import get_db
    import asyncio

    with get_db() as db:
        user = User(id="user_outcome_lock", name="张三", created=datetime.utcnow())
        session = Session(id="sess_outcome_lock", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([user, session])
        db.commit()
        agent = Agent(id="agent_outcome_lock", user_id="user_outcome_lock", name="张三的 Agent", created=datetime.utcnow())
        db.add(agent)
        db.commit()
        db.add(SessionMember(session_id=session.id, user_id=user.id, agent_id=agent.id))
        db.commit()

    websocket = AsyncMock()
    payload = {"type": "generate_outcome", "session_id": "sess_outcome_lock", "user_id": "user_outcome_lock"}

    can_finish = asyncio.Event()
    started = asyncio.Event()

    async def wait_until_released(session_id, agent_id, user_id):
        started.set()
        await can_finish.wait()

    with patch.object(message_handler, "run_discussion_outcome", side_effect=wait_until_released):
        first = await message_handler.handle_message(websocket, payload)
        await asyncio.wait_for(started.wait(), timeout=1)
        second = await message_handler.handle_message(websocket, payload)
        can_finish.set()
        await asyncio.sleep(0.05)

    assert first["success"] is True
    assert second["success"] is False
    assert "结论正在整理" in second["error"]
    broadcast_types = [call.args[1]["type"] for call in connection_manager.broadcast_to_session.call_args_list]
    assert "session_task.started" in broadcast_types
    assert "session_task.completed" in broadcast_types


@pytest.mark.asyncio
async def test_at_agent_jobs_are_queued_per_session_agent(message_handler, temp_db):
    """同一 session 的同一 Agent 被重复 @ 时串行执行。"""
    from backend.database.db import get_db
    import asyncio

    with get_db() as db:
        user = User(id="user_queue", name="张三", created=datetime.utcnow())
        session = Session(id="sess_queue", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([user, session])
        db.commit()
        agent = Agent(id="agent_queue", user_id="user_queue", name="张三的 Agent", created=datetime.utcnow())
        db.add(agent)
        db.commit()
        db.add(SessionMember(session_id=session.id, user_id=user.id, agent_id=agent.id))
        db.commit()

    websocket = AsyncMock()
    payload = {
        "type": "at_agent",
        "session_id": "sess_queue",
        "user_id": "user_queue",
        "agent_id": "agent_queue",
        "content": "@张三的 Agent 处理一下",
    }
    order = []
    first_can_finish = asyncio.Event()
    first_started = asyncio.Event()

    async def fake_run(session_id, agent_id, user_id, purpose="reply"):
        order.append(f"start-{len(order)}")
        if len(order) == 1:
            first_started.set()
            await first_can_finish.wait()
        order.append(f"end-{len(order)}")

    with patch.object(message_handler, "run_agent_response", side_effect=fake_run):
        first = await message_handler.handle_message(websocket, payload)
        second = await message_handler.handle_message(websocket, payload)
        await asyncio.wait_for(first_started.wait(), timeout=1)
        await asyncio.sleep(0.05)
        assert order == ["start-0"]
        first_can_finish.set()
        await asyncio.sleep(0.1)

    assert first["success"] is True
    assert second["success"] is True
    assert order == ["start-0", "end-1", "start-2", "end-3"]


@pytest.mark.asyncio
async def test_at_agent_queue_continues_after_failure(message_handler, temp_db):
    """队列中前一个 @ 任务失败后，后一个任务继续执行。"""
    from backend.database.db import get_db
    import asyncio

    with get_db() as db:
        user = User(id="user_queue_fail", name="张三", created=datetime.utcnow())
        session = Session(id="sess_queue_fail", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([user, session])
        db.commit()
        agent = Agent(id="agent_queue_fail", user_id="user_queue_fail", name="张三的 Agent", created=datetime.utcnow())
        db.add(agent)
        db.commit()
        db.add(SessionMember(session_id=session.id, user_id=user.id, agent_id=agent.id))
        db.commit()

    websocket = AsyncMock()
    payload = {
        "type": "at_agent",
        "session_id": "sess_queue_fail",
        "user_id": "user_queue_fail",
        "agent_id": "agent_queue_fail",
        "content": "@张三的 Agent 处理一下",
    }
    calls = []

    async def fake_run(session_id, agent_id, user_id, purpose="reply"):
        calls.append(len(calls))
        if len(calls) == 1:
            raise RuntimeError("boom")

    with patch.object(message_handler, "run_agent_response", side_effect=fake_run):
        await message_handler.handle_message(websocket, payload)
        await message_handler.handle_message(websocket, payload)
        await asyncio.sleep(0.1)

    assert calls == [0, 1]
