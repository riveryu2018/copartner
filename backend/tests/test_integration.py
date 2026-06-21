# backend/tests/test_integration.py
import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def demo_data(temp_db):
    """初始化演示数据"""
    from scripts.init_demo_data import init_demo_data
    init_demo_data()


def test_bootstrap_to_session_flow(client, demo_data):
    """测试从 bootstrap 到获取 session 的完整流程"""
    # 1. 获取 bootstrap 数据
    response = client.get("/api/bootstrap")
    assert response.status_code == 200
    bootstrap = response.json()

    assert len(bootstrap["users"]) > 0
    assert len(bootstrap["agents"]) > 0
    assert len(bootstrap["sessions"]) > 0
    assert "default_session_id" in bootstrap

    # 2. 使用 default_session_id 获取 session 详情
    default_session_id = bootstrap["default_session_id"]
    response = client.get(f"/api/sessions/{default_session_id}")
    assert response.status_code == 200
    session = response.json()

    assert session["id"] == default_session_id
    assert "members" in session
    assert len(session["members"]) > 0

    # 3. 获取该 session 的消息历史
    response = client.get(f"/api/sessions/{default_session_id}/messages")
    assert response.status_code == 200
    messages = response.json()

    # 预置数据应该有消息
    assert len(messages) > 0


def test_create_session_and_query_flow(client, demo_data):
    """测试创建 session 并查询的流程"""
    # 1. 先获取 bootstrap 获取用户信息
    response = client.get("/api/bootstrap")
    bootstrap = response.json()

    user_ids = [u["id"] for u in bootstrap["users"][:2]]  # 取前2个用户

    # 2. 创建新的 group session
    payload = {
        "name": "集成测试会话",
        "type": "group",
        "member_ids": user_ids
    }
    response = client.post("/api/sessions", json=payload)
    assert response.status_code == 201
    new_session = response.json()

    session_id = new_session["id"]
    assert new_session["name"] == "集成测试会话"
    assert new_session["type"] == "group"

    # 3. 获取新创建的 session 详情
    response = client.get(f"/api/sessions/{session_id}")
    assert response.status_code == 200
    session_detail = response.json()

    assert len(session_detail["members"]) == 2

    # 4. 获取该 session 的成员列表
    response = client.get(f"/api/sessions/{session_id}/members")
    assert response.status_code == 200
    members = response.json()

    assert len(members) == 2
    member_user_ids = [m["user_id"] for m in members]
    assert set(member_user_ids) == set(user_ids)

    # 5. 获取该 session 的消息（应该为空）
    response = client.get(f"/api/sessions/{session_id}/messages")
    assert response.status_code == 200
    messages = response.json()

    assert len(messages) == 0


def test_user_sessions_filter(client, demo_data):
    """测试用户 session 过滤功能"""
    # 1. 获取 bootstrap 数据
    response = client.get("/api/bootstrap")
    bootstrap = response.json()

    first_user_id = bootstrap["users"][0]["id"]

    # 2. 获取该用户参与的所有 sessions
    response = client.get(f"/api/sessions?user_id={first_user_id}")
    assert response.status_code == 200
    user_sessions = response.json()

    # 3. 验证所有返回的 session 都包含该用户
    for session in user_sessions:
        response = client.get(f"/api/sessions/{session['id']}/members")
        members = response.json()
        member_user_ids = [m["user_id"] for m in members]
        assert first_user_id in member_user_ids


def test_session_type_filter(client, temp_db):
    """测试 session 类型过滤功能"""
    # 1. 获取所有 personal sessions
    response = client.get("/api/sessions?type=personal")
    assert response.status_code == 200
    personal_sessions = response.json()

    for session in personal_sessions:
        assert session["type"] == "personal"

    # 2. 获取所有 group sessions
    response = client.get("/api/sessions?type=group")
    assert response.status_code == 200
    group_sessions = response.json()

    for session in group_sessions:
        assert session["type"] == "group"


def test_message_pagination(client, temp_db):
    """测试消息分页功能"""
    # 1. 获取 bootstrap 数据找到有消息的 session
    response = client.get("/api/bootstrap")
    bootstrap = response.json()
    default_session_id = bootstrap["default_session_id"]

    # 2. 获取该 session 的所有消息
    response = client.get(f"/api/sessions/{default_session_id}/messages")
    all_messages = response.json()
    total_count = len(all_messages)

    if total_count < 2:
        pytest.skip("需要至少2条消息来测试分页")

    # 3. 测试 limit
    response = client.get(f"/api/sessions/{default_session_id}/messages?limit=1")
    limited_messages = response.json()
    assert len(limited_messages) == 1

    # 4. 测试 offset
    response = client.get(f"/api/sessions/{default_session_id}/messages?offset=1")
    offset_messages = response.json()
    assert len(offset_messages) == total_count - 1

    # 5. 测试 limit + offset
    response = client.get(f"/api/sessions/{default_session_id}/messages?limit=1&offset=1")
    page_messages = response.json()
    assert len(page_messages) == 1

    # 验证分页的消息与完整列表的对应位置匹配
    if total_count >= 2:
        assert page_messages[0]["id"] == all_messages[1]["id"]


def test_bootstrap_consistency(client, demo_data):
    """测试 bootstrap 数据的一致性"""
    # 1. 获取 bootstrap
    response = client.get("/api/bootstrap")
    bootstrap = response.json()

    # 2. 验证用户和 agent 的对应关系；Team Agent 使用隐藏系统用户，不出现在用户切换列表中
    user_ids = {u["id"] for u in bootstrap["users"]}
    assert "user_team_agent" not in user_ids
    for agent in bootstrap["agents"]:
        if agent["user_id"] != "user_team_agent":
            assert agent["user_id"] in user_ids

    # 3. 验证 session_members 的关系
    session_ids = {s["id"] for s in bootstrap["sessions"]}
    agent_ids = {a["id"] for a in bootstrap["agents"]}

    for session_id, members in bootstrap["session_members"].items():
        assert session_id in session_ids
        for member in members:
            assert member["user_id"] in user_ids
            assert member["agent_id"] in agent_ids

    # 4. 验证 default_session_id 存在
    assert bootstrap["default_session_id"] in session_ids


def test_error_handling_404(client, temp_db):
    """测试 404 错误处理"""
    # 1. 获取不存在的 session
    response = client.get("/api/sessions/nonexistent_session")
    assert response.status_code == 404
    assert "detail" in response.json()

    # 2. 获取不存在 session 的消息
    response = client.get("/api/sessions/nonexistent_session/messages")
    assert response.status_code == 404

    # 3. 获取不存在 session 的成员
    response = client.get("/api/sessions/nonexistent_session/members")
    assert response.status_code == 404


def test_error_handling_validation(client, temp_db):
    """测试请求验证错误处理"""
    # 1. 创建 session 缺少必需字段
    response = client.post("/api/sessions", json={
        "name": "测试"
        # 缺少 type 和 member_ids
    })
    assert response.status_code == 422

    # 2. 创建 session 使用无效的 type
    response = client.post("/api/sessions", json={
        "name": "测试",
        "type": "invalid_type",
        "member_ids": ["user_1"]
    })
    assert response.status_code == 422

    # 3. 创建 session 使用空的 member_ids
    response = client.post("/api/sessions", json={
        "name": "测试",
        "type": "group",
        "member_ids": []
    })
    assert response.status_code == 422


def test_multiple_users_multiple_sessions(client, temp_db):
    """测试多用户多 session 场景"""
    # 1. 获取 bootstrap
    response = client.get("/api/bootstrap")
    bootstrap = response.json()

    users = bootstrap["users"]
    if len(users) < 3:
        pytest.skip("需要至少3个用户来测试多用户场景")

    # 2. 创建多个不同组合的 sessions
    session_configs = [
        {"name": "Session A", "type": "group", "member_ids": [users[0]["id"], users[1]["id"]]},
        {"name": "Session B", "type": "group", "member_ids": [users[1]["id"], users[2]["id"]]},
        {"name": "Session C", "type": "group", "member_ids": [users[0]["id"], users[2]["id"]]},
    ]

    created_sessions = []
    for config in session_configs:
        response = client.post("/api/sessions", json=config)
        assert response.status_code == 201
        created_sessions.append(response.json())

    # 3. 验证每个用户参与的 sessions
    # 用户0应该参与 Session A 和 Session C
    response = client.get(f"/api/sessions?user_id={users[0]['id']}")
    user0_sessions = response.json()
    user0_session_names = {s["name"] for s in user0_sessions}
    assert "Session A" in user0_session_names
    assert "Session C" in user0_session_names

    # 用户1应该参与 Session A 和 Session B
    response = client.get(f"/api/sessions?user_id={users[1]['id']}")
    user1_sessions = response.json()
    user1_session_names = {s["name"] for s in user1_sessions}
    assert "Session A" in user1_session_names
    assert "Session B" in user1_session_names

    # 用户2应该参与 Session B 和 Session C
    response = client.get(f"/api/sessions?user_id={users[2]['id']}")
    user2_sessions = response.json()
    user2_session_names = {s["name"] for s in user2_sessions}
    assert "Session B" in user2_session_names
    assert "Session C" in user2_session_names


def test_health_check(client, temp_db):
    """测试健康检查端点"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()

    assert "message" in data
    assert "version" in data
