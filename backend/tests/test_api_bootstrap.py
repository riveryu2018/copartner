# backend/tests/test_api_bootstrap.py
import pytest
from fastapi.testclient import TestClient
from backend.database import get_db, User, Agent, Session, SessionMember

@pytest.fixture
def api_client(temp_db):
    """创建 FastAPI 测试客户端"""
    from backend.main import app
    return TestClient(app)

@pytest.fixture
def seed_basic_data(temp_db):
    """预置基本测试数据"""
    with get_db() as db:
        user = User(id="user1", name="用户1", role="角色1")
        db.add(user)
        db.commit()

        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话1", type="personal")
        db.add_all([agent, session])
        db.commit()

        member = SessionMember(session_id="sess1", user_id="user1", agent_id="agent1")
        db.add(member)
        db.commit()

def test_bootstrap_returns_users(api_client, seed_basic_data):
    """测试 bootstrap 返回用户列表"""
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    data = response.json()

    assert "users" in data
    assert len(data["users"]) == 1
    assert data["users"][0]["id"] == "user1"
    assert data["users"][0]["name"] == "用户1"

def test_bootstrap_returns_agents(api_client, seed_basic_data):
    """测试 bootstrap 返回 Agent 列表"""
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    data = response.json()

    assert "agents" in data
    assert len(data["agents"]) == 1
    assert data["agents"][0]["id"] == "agent1"
    assert data["agents"][0]["user_id"] == "user1"

def test_bootstrap_returns_sessions(api_client, seed_basic_data):
    """测试 bootstrap 返回 Session 列表"""
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    data = response.json()

    assert "sessions" in data
    assert len(data["sessions"]) == 1
    assert data["sessions"][0]["id"] == "sess1"
    assert data["sessions"][0]["type"] == "personal"

def test_bootstrap_returns_session_members(api_client, seed_basic_data):
    """测试 bootstrap 返回 Session 成员关系"""
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    data = response.json()

    assert "session_members" in data
    assert "sess1" in data["session_members"]
    assert len(data["session_members"]["sess1"]) == 1
    assert data["session_members"]["sess1"][0]["user_id"] == "user1"

def test_bootstrap_returns_default_session(api_client, seed_basic_data):
    """测试 bootstrap 返回默认 session ID"""
    response = api_client.get("/api/bootstrap")

    assert response.status_code == 200
    data = response.json()

    assert "default_session_id" in data
    # 默认应该是第一个 session（因为没有思维碰撞）
    assert data["default_session_id"] == "sess1"
