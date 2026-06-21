# backend/tests/test_api_sessions.py
import pytest
from fastapi.testclient import TestClient
from datetime import datetime

from backend.main import app
from backend.database.db import get_db
from backend.database.models import User, Agent, Session, SessionMember, Message


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def test_data(temp_db):
    """创建测试数据"""
    with get_db() as db:
        # 创建用户
        user1 = User(id="user_1", name="张三", created=datetime.utcnow())
        user2 = User(id="user_2", name="李四", created=datetime.utcnow())
        db.add_all([user1, user2])
        db.commit()

        # 创建Agent
        agent1 = Agent(id="agent_1", user_id="user_1", name="张三的Agent", created=datetime.utcnow())
        agent2 = Agent(id="agent_2", user_id="user_2", name="李四的Agent", created=datetime.utcnow())
        db.add_all([agent1, agent2])
        db.commit()

        # 创建sessions
        session_personal = Session(id="sess_personal", name="个人空间", type="personal", created=datetime.utcnow())
        session_group = Session(id="sess_group", name="群聊", type="group", created=datetime.utcnow())
        db.add_all([session_personal, session_group])
        db.commit()

        # 创建成员关系
        member1 = SessionMember(session_id="sess_personal", user_id="user_1", agent_id="agent_1")
        member2 = SessionMember(session_id="sess_group", user_id="user_1", agent_id="agent_1")
        member3 = SessionMember(session_id="sess_group", user_id="user_2", agent_id="agent_2")
        db.add_all([member1, member2, member3])
        db.commit()

        # 创建消息
        msg1 = Message(
            session_id="sess_group",
            turn_id="turn_1",
            author_type="human",
            author_id="user_1",
            content="大家好",
            created=datetime.utcnow()
        )
        msg2 = Message(
            session_id="sess_group",
            turn_id="turn_1",
            author_type="agent",
            author_id="agent_1",
            content="你好",
            created=datetime.utcnow()
        )
        db.add_all([msg1, msg2])
        db.commit()


def test_list_sessions(client, test_data):
    """测试获取session列表"""
    response = client.get("/api/sessions")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    session_ids = [s["id"] for s in data]
    assert "sess_personal" in session_ids
    assert "sess_group" in session_ids

    # 验证字段
    for session in data:
        assert "id" in session
        assert "name" in session
        assert "type" in session
        assert "created" in session


def test_list_sessions_by_user(client, test_data):
    """测试获取特定用户的session列表"""
    response = client.get("/api/sessions?user_id=user_1")

    assert response.status_code == 200
    data = response.json()

    # user_1 参与了2个session
    assert len(data) == 2


def test_list_sessions_by_type(client, test_data):
    """测试按类型过滤session"""
    response = client.get("/api/sessions?type=personal")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["type"] == "personal"


def test_get_session_detail(client, test_data):
    """测试获取session详情"""
    response = client.get("/api/sessions/sess_group")

    assert response.status_code == 200
    data = response.json()

    assert data["id"] == "sess_group"
    assert data["name"] == "群聊"
    assert data["type"] == "group"

    # 验证成员列表
    assert "members" in data
    assert len(data["members"]) == 2

    # 验证成员字段
    member = data["members"][0]
    assert "user_id" in member
    assert "agent_id" in member
    assert "user_name" in member
    assert "agent_name" in member


def test_get_session_detail_not_found(client, test_data):
    """测试获取不存在的session"""
    response = client.get("/api/sessions/nonexistent")

    assert response.status_code == 404
    assert "detail" in response.json()


def test_get_session_messages(client, test_data):
    """测试获取session消息历史"""
    response = client.get("/api/sessions/sess_group/messages")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2

    # 验证消息字段
    message = data[0]
    assert "id" in message
    assert "session_id" in message
    assert "turn_id" in message
    assert "author_type" in message
    assert "author_id" in message
    assert "content" in message
    assert "created" in message


def test_get_session_messages_with_limit(client, test_data):
    """测试限制消息数量"""
    response = client.get("/api/sessions/sess_group/messages?limit=1")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1


def test_get_session_messages_with_offset(client, test_data):
    """测试消息分页"""
    response = client.get("/api/sessions/sess_group/messages?limit=1&offset=1")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1


def test_get_session_messages_empty_session(client, test_data):
    """测试获取空session的消息"""
    response = client.get("/api/sessions/sess_personal/messages")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 0


def test_get_session_messages_not_found(client, test_data):
    """测试获取不存在session的消息"""
    response = client.get("/api/sessions/nonexistent/messages")

    assert response.status_code == 404


def test_create_session(client, test_data):
    """测试创建新session"""
    payload = {
        "name": "新会话",
        "type": "group",
        "member_ids": ["user_1", "user_2"]
    }

    response = client.post("/api/sessions", json=payload)

    assert response.status_code == 201
    data = response.json()

    assert data["name"] == "新会话"
    assert data["type"] == "group"
    assert "id" in data

    # 验证成员已添加
    session_id = data["id"]
    with get_db() as db:
        members = db.query(SessionMember).filter_by(session_id=session_id).all()
        assert len(members) == 2


def test_create_session_missing_fields(client, test_data):
    """测试创建session缺少必需字段"""
    payload = {
        "name": "新会话"
        # 缺少 type 和 member_ids
    }

    response = client.post("/api/sessions", json=payload)

    assert response.status_code == 422  # Validation error


def test_create_session_invalid_type(client, test_data):
    """测试创建session使用无效类型"""
    payload = {
        "name": "新会话",
        "type": "invalid_type",
        "member_ids": ["user_1"]
    }

    response = client.post("/api/sessions", json=payload)

    assert response.status_code == 422


def test_get_session_members(client, test_data):
    """测试获取session成员列表"""
    response = client.get("/api/sessions/sess_group/members")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2

    # 验证成员信息
    member = data[0]
    assert "user_id" in member
    assert "agent_id" in member
    assert "user_name" in member
    assert "agent_name" in member


def test_get_session_members_not_found(client, test_data):
    """测试获取不存在session的成员"""
    response = client.get("/api/sessions/nonexistent/members")

    assert response.status_code == 404


def test_get_discussion_outcome(client, test_data):
    """右栏应能读取群组共享 Discussion Outcome。"""
    from backend.database.models import DiscussionOutcome

    with get_db() as db:
        db.add(DiscussionOutcome(
            session_id="sess_group",
            content="## 共识\n- 保持 Demo 聚焦",
            updated_by_agent_id="agent_1",
            updated=datetime.utcnow(),
        ))
        db.commit()

    response = client.get("/api/sessions/sess_group/outcome")
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "sess_group"
    assert "保持 Demo 聚焦" in data["content"]


def test_get_session_events_after_seq(client, test_data):
    """断线补拉接口应返回指定 seq 之后的持久化事件。"""
    from backend.database.models import SessionEvent
    import json

    with get_db() as db:
        db.add_all([
            SessionEvent(session_id="sess_group", session_seq=1, event_type="message.created", payload=json.dumps({"content": "one"}), created=datetime.utcnow()),
            SessionEvent(session_id="sess_group", session_seq=2, event_type="message.created", payload=json.dumps({"content": "two"}), created=datetime.utcnow()),
        ])
        db.commit()

    response = client.get("/api/sessions/sess_group/events?after_seq=1")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["session_seq"] == 2
    assert data[0]["payload"]["content"] == "two"


def test_get_agent_workspace_files(client, test_data, tmp_path, monkeypatch):
    """右栏 workspace 文件列表只返回文件名，不返回 memory 原文。"""
    import backend.api.sessions as sessions_api

    agents_dir = tmp_path / "agents"
    workspace = agents_dir / "agent_1" / "workspace"
    workspace.mkdir(parents=True)
    (workspace / "memory.md").write_text("SECRET MEMORY", encoding="utf-8")
    (workspace / "demo-notes.md").write_text("notes", encoding="utf-8")
    monkeypatch.setattr(sessions_api, "AGENTS_DIR", agents_dir)

    response = client.get("/api/agents/agent_1/workspace/files")
    assert response.status_code == 200
    data = response.json()
    assert data == {"files": ["demo-notes.md", "memory.md"]}
    assert "SECRET MEMORY" not in response.text


def test_spec_websocket_session_path_accepts_messages(client, test_data):
    """规格路径 /ws/sessions/{session_id} 应可建立 session channel。"""
    with client.websocket_connect("/ws/sessions/sess_group?user_id=user_1") as websocket:
        websocket.send_json({"type": "unknown_type"})
        data = websocket.receive_json()
        assert data["type"] == "error"
        assert "不支持的消息类型" in data["error"]


def test_create_group_session_assigns_team_agent(client, test_data):
    """创建群聊时应自动绑定 Team Agent。"""
    response = client.post("/api/sessions", json={
        "name": "带 Team Agent 的群聊",
        "type": "group",
        "member_ids": ["user_1", "user_2"],
    })

    assert response.status_code == 201
    data = response.json()
    assert data["team_agent_id"].startswith("team_agent_")

    with get_db() as db:
        session = db.query(Session).filter_by(id=data["id"]).one()
        agent = db.query(Agent).filter_by(id=data["team_agent_id"]).one()

    assert session.team_agent_id == data["team_agent_id"]
    assert agent.user_id == "user_team_agent"


def test_create_personal_session_does_not_assign_team_agent(client, test_data):
    """创建个人会话时不绑定 Team Agent。"""
    response = client.post("/api/sessions", json={
        "name": "个人会话",
        "type": "personal",
        "member_ids": ["user_1"],
    })

    assert response.status_code == 201
    assert response.json()["team_agent_id"] is None
