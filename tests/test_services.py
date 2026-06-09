import json

import pytest

from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.provider import MockChatProvider
from team_agent.runtime import RunResult
from team_agent.services import AppServices
from team_agent.tools import ToolRegistry
from team_agent.transcript import replay_messages


class RecordingRuntime:
    def __init__(self):
        self.run_requests = []
        self.confirm_calls = []
        self.cancel_calls = []
        self.interrupt_calls = []

    def run_turn(self, request):
        self.run_requests.append(request)
        return RunResult("completed", request.session_id, "turn_recorded")

    def run_turn_stream(self, request):
        self.run_requests.append(request)
        yield {"type": "assistant_delta", "content": "ok"}
        yield {"type": "completed", "result": RunResult("completed", request.session_id, "turn_recorded")}

    def confirm_tool(self, session_id, turn_id, tool_call_id, executed_arguments):
        self.confirm_calls.append((session_id, turn_id, tool_call_id, executed_arguments))
        return RunResult("completed", session_id, turn_id)

    def cancel_tool(self, session_id, turn_id, tool_call_id):
        self.cancel_calls.append((session_id, turn_id, tool_call_id))
        return RunResult("completed", session_id, turn_id)

    def interrupt_turn(self, session_id, turn_id):
        self.interrupt_calls.append((session_id, turn_id))
        return RunResult("interrupted", session_id, turn_id)


class FailingStreamRuntime(RecordingRuntime):
    """Runtime double that records a provider error through real runtime code."""

    def __init__(self, config, conn):
        """Create a failing stream runtime bound to the test database."""
        super().__init__()
        self.config = config
        self.conn = conn

    def run_turn_stream(self, request):
        """Delegate to a real runtime configured to fail during streaming."""
        from team_agent.memory import MemoryStore
        from team_agent.runtime import AgentRuntime
        from team_agent.tools import ToolRegistry

        class BrokenProvider:
            def complete(self, *, model, messages, tools):
                raise AssertionError("not used")

            def stream_complete(self, *, model, messages, tools):
                raise RuntimeError("provider unavailable")
                yield  # pragma: no cover

        runtime = AgentRuntime(
            self.config,
            self.conn,
            BrokenProvider(),
            ToolRegistry(self.config, self.conn, MemoryStore(self.conn)),
        )
        yield from runtime.run_turn_stream(request)


def make_services(test_config, *, runtime=None):
    conn = connect_db(test_config)
    init_schema(conn)
    services = AppServices(test_config, conn, runtime=runtime)
    return conn, services


def test_login_returns_bound_agent_and_rejects_unknown_user_or_wrong_password(test_config):
    _, services = make_services(test_config)

    alice = services.login("alice", "demo")

    assert alice is not None
    assert alice.member_id == "alice"
    assert alice.agent_id == "alice_agent"
    assert services.login("mallory", "demo") is None
    assert services.login("alice", "wrong") is None


def test_bob_create_session_binds_bob_agent_and_does_not_accept_agent_override(test_config):
    _, services = make_services(test_config)

    session = services.create_session(member_id="bob")

    assert session.agent_id == "bob_agent"
    assert session.member_id == "bob"
    assert session.team_id == "demo_team"
    with pytest.raises(TypeError):
        services.create_session(member_id="bob", agent_id="alice_agent")


def test_member_cannot_send_or_confirm_tools_for_another_member_session(test_config):
    runtime = RecordingRuntime()
    _, services = make_services(test_config, runtime=runtime)
    session = services.create_session("alice")

    with pytest.raises(PermissionError):
        services.send_user_message(session.id, "bob", "越权消息", "default")
    with pytest.raises(PermissionError):
        services.confirm_pending_tool(session.id, "turn_1", "call_1", {"content": "x"}, member_id="bob")
    with pytest.raises(PermissionError):
        services.cancel_pending_tool(session.id, "turn_1", "call_1", member_id="bob")
    with pytest.raises(PermissionError):
        services.interrupt_turn(session.id, "turn_1", member_id="bob")

    result = services.send_user_message(session.id, "alice", "正常消息", "default")

    assert result.status == "completed"
    assert runtime.run_requests[-1].member_id == "alice"
    assert runtime.run_requests[-1].agent_id == "alice_agent"


def test_send_user_message_stream_uses_owned_session_and_bound_agent(test_config):
    runtime = RecordingRuntime()
    _, services = make_services(test_config, runtime=runtime)
    session = services.create_session("alice")

    events = list(services.send_user_message_stream(session.id, "alice", "你好", "default"))

    assert [event["type"] for event in events] == ["assistant_delta", "completed"]
    assert events[0]["content"] == "ok"
    assert runtime.run_requests[-1].member_id == "alice"
    assert runtime.run_requests[-1].agent_id == "alice_agent"
    with pytest.raises(PermissionError):
        list(services.send_user_message_stream(session.id, "bob", "越权", "default"))


def test_stream_provider_error_is_visible_in_transcript_events(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    runtime = FailingStreamRuntime(test_config, conn)
    services = AppServices(test_config, conn, runtime=runtime)
    session = services.create_session("alice")

    events = list(services.send_user_message_stream(session.id, "alice", "你好", "default"))

    assert events[-1]["type"] == "error"
    transcript = services.transcript_events(session.id, "alice")
    assert [event["type"] for event in transcript] == ["checkpoint", "message", "provider_error"]
    assert transcript[-1]["error"] == "provider unavailable"


def test_active_turn_returns_running_turn_for_owned_session(test_config):
    conn, services = make_services(test_config)
    session = services.create_session("alice")
    conn.execute(
        "insert into turns (id, session_id, status) values ('turn_running', ?, 'running')",
        (session.id,),
    )
    conn.execute(
        "update sessions set status = 'running', pending_turn_id = 'turn_running' where id = ?",
        (session.id,),
    )
    conn.commit()

    assert services.active_turn(session.id, "alice") == {"id": "turn_running", "status": "running"}
    with pytest.raises(PermissionError):
        services.active_turn(session.id, "bob")


def test_private_memory_list_returns_only_current_members_memories(test_config):
    conn, services = make_services(test_config)
    store = MemoryStore(conn)
    store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责支付模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="bob",
        content="Bob 负责后端模块。",
        actor_member_id="bob",
        actor_agent_id="bob_agent",
    )

    memories = services.list_private_memories("alice")

    assert [memory["owner_member_id"] for memory in memories] == ["alice"]
    assert memories[0]["content"] == "Alice 负责支付模块。"


def test_team_memory_ui_update_and_delete_require_matching_team_context(test_config):
    conn, services = make_services(test_config)
    store = MemoryStore(conn)
    demo_memory_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="退款接口计划周三完成。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    other_memory_id = store.create_memory(
        scope="team",
        team_id="other_team",
        owner_member_id=None,
        content="其他团队事项。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    services.update_memory_from_ui(demo_memory_id, "退款接口计划周四完成。", "alice", team_id="demo_team")
    with pytest.raises(PermissionError):
        services.update_memory_from_ui(other_memory_id, "不应跨团队更新。", "alice", team_id="demo_team")
    with pytest.raises(PermissionError):
        services.delete_memory_from_ui(other_memory_id, "alice", team_id="demo_team")
    services.delete_memory_from_ui(demo_memory_id, "alice", team_id="demo_team")

    assert store.search_team("demo_team", "周四") == []
    events = conn.execute("select action from memory_events where memory_id = ? order by created_at", (demo_memory_id,)).fetchall()
    assert [row["action"] for row in events] == ["create", "update", "delete"]
    assert replay_messages(test_config, "ui_management") == []


def test_inbox_only_target_member_can_handle_and_appends_current_session_user_message(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    services = AppServices(
        test_config,
        conn,
        provider=MockChatProvider([{"role": "assistant", "content": "已收到 inbox。", "finish_reason": "stop"}]),
    )
    session = services.create_session("bob")
    conn.execute(
        """
        insert into agent_messages (
            id, team_id, from_agent_id, to_agent_id, to_member_id, content, status
        )
        values ('msg_1', 'demo_team', 'alice_agent', 'bob_agent', 'bob', '请确认后端依赖。', 'unread')
        """,
    )
    conn.commit()

    with pytest.raises(PermissionError):
        services.handle_inbox_message("alice", "msg_1", session.id)

    result = services.handle_inbox_message("bob", "msg_1", session.id)

    assert result.status == "completed"
    messages = replay_messages(test_config, session.id)
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "[Inbox from alice_agent] 请确认后端依赖。"
    row = conn.execute("select status from agent_messages where id = 'msg_1'").fetchone()
    assert row["status"] == "handled"


def test_team_summary_uses_team_summary_agent_session_and_no_private_member_session(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = MockChatProvider(
        [
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "team_memory_read", "arguments": "{\"query\":\"\"}"},
                    },
                ],
                "finish_reason": "tool_calls",
            },
            {"role": "assistant", "content": "团队摘要。", "finish_reason": "stop"},
        ],
    )
    services = AppServices(test_config, conn, provider=provider, tools=tools)
    member_session = services.create_session("alice")
    store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 私有事项。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    result = services.run_team_summary("alice")

    assert result.status == "completed"
    summary_session = conn.execute("select * from sessions where agent_id = 'team_summary_agent'").fetchone()
    assert summary_session["member_id"] is None
    assert summary_session["id"] != member_session.id
    assert provider.requests[0]["messages"][1]["content"].splitlines() == [
        "team_id: demo_team",
        "agent_id: team_summary_agent",
        "agent_type: openclaw/hermes-agent",
        "member_id: none",
        "profile: team summary agent",
    ]
    assert replay_messages(test_config, summary_session["id"])[0]["content"] == "请基于团队空间生成团队摘要"
    assert replay_messages(test_config, member_session.id) == []
