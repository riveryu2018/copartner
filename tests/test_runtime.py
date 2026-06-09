import json

import pytest

from team_agent.config import AppConfig
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.provider import MockChatProvider, OpenAICompatibleProvider
from team_agent.runtime import AgentRuntime, RunRequest
from team_agent.tools import ToolRegistry
from team_agent.transcript import replay_messages


def build_runtime(test_config, responses):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = MockChatProvider(responses)
    return conn, provider, AgentRuntime(test_config, conn, provider, tools)


class ExternalStop(BaseException):
    """Synthetic script-stop signal used to verify runtime cleanup."""


class StoppingProvider(MockChatProvider):
    """Provider that simulates Streamlit stopping the running script."""

    def complete(self, *, model, messages, tools):
        """Raise a non-Exception signal like UI runtimes can do on stop."""
        raise ExternalStop("script stopped")


class StreamingMockChatProvider(MockChatProvider):
    """Mock provider that yields configured streaming events."""

    def stream_complete(self, *, model, messages, tools):
        """Record request and yield streaming responses."""
        self.requests.append({"model": model, "messages": messages, "tools": tools})
        self.call_count += 1
        if not self.responses:
            raise RuntimeError("mock provider response queue exhausted")
        for event in self.responses.pop(0):
            yield event


def assert_legal_replayed_tool_call(tool_call, *, expected_name=None):
    assert isinstance(tool_call["id"], str)
    assert tool_call["id"]
    assert tool_call["type"] == "function"
    assert isinstance(tool_call["function"], dict)
    assert isinstance(tool_call["function"]["name"], str)
    assert tool_call["function"]["name"]
    if expected_name is not None:
        assert tool_call["function"]["name"] == expected_name
    decoded = json.loads(tool_call["function"]["arguments"])
    assert isinstance(decoded, dict)


def assert_all_tool_calls_have_results(messages, assistant_index=1):
    assistant_tool_ids = [tool_call["id"] for tool_call in messages[assistant_index]["tool_calls"]]
    result_ids = [
        message["tool_call_id"]
        for message in messages[assistant_index + 1 :]
        if message["role"] == "tool"
    ]
    assert result_ids == assistant_tool_ids


def test_runtime_executes_tool_calls_serially(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "reasoning_content": "需要读写私有记忆。",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "private_memory_read", "arguments": "{\"query\":\"支付\"}"},
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {"name": "private_memory_write", "arguments": "{\"content\":\"Alice 负责支付模块。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已记录。", "reasoning_content": "工具完成。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="我负责支付模块",
        ),
    )

    assert result.status == "completed"
    assert provider.call_count == 2
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "tool", "assistant"]
    assert messages[1]["reasoning_content"] == "需要读写私有记忆。"


def test_runtime_streams_assistant_deltas_and_records_final_message(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = StreamingMockChatProvider(
        [
            [
                {"type": "assistant_delta", "content": "你"},
                {"type": "assistant_delta", "content": "好"},
                {
                    "type": "assistant_complete",
                    "response": {
                        "message": {"role": "assistant", "content": "你好"},
                        "model": "test-model",
                        "finish_reason": "stop",
                        "usage": None,
                        "reasoning_content": None,
                    },
                },
            ],
        ],
    )
    runtime = AgentRuntime(test_config, conn, provider, tools)

    events = list(
        runtime.run_turn_stream(
            RunRequest(
                session_id="s1",
                team_id="demo_team",
                member_id="alice",
                agent_id="alice_agent",
                user_content="你好",
            ),
        ),
    )

    assert [event["type"] for event in events] == ["user_message", "assistant_delta", "assistant_delta", "completed"]
    assert [event["content"] for event in events[1:3]] == ["你", "好"]
    assert events[-1]["result"].status == "completed"
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["content"] == "你好"


def test_runtime_stream_executes_tools_and_streams_followup_answer(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = StreamingMockChatProvider(
        [
            [
                {
                    "type": "assistant_complete",
                    "response": {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {"name": "private_memory_write", "arguments": "{\"content\":\"Alice 负责支付模块。\"}"},
                                },
                            ],
                        },
                        "model": "test-model",
                        "finish_reason": "tool_calls",
                        "usage": None,
                        "reasoning_content": None,
                    },
                },
            ],
            [
                {"type": "assistant_delta", "content": "已"},
                {"type": "assistant_delta", "content": "记录"},
                {
                    "type": "assistant_complete",
                    "response": {
                        "message": {"role": "assistant", "content": "已记录"},
                        "model": "test-model",
                        "finish_reason": "stop",
                        "usage": None,
                        "reasoning_content": None,
                    },
                },
            ],
        ],
    )
    runtime = AgentRuntime(test_config, conn, provider, tools)

    events = list(
        runtime.run_turn_stream(
            RunRequest(
                session_id="s1",
                team_id="demo_team",
                member_id="alice",
                agent_id="alice_agent",
                user_content="记住我负责支付模块",
            ),
        ),
    )

    assert [event["type"] for event in events] == ["user_message", "assistant_delta", "assistant_delta", "completed"]
    assert provider.call_count == 2
    assert store.search_private("demo_team", "alice", "支付模块")
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[-1]["content"] == "已记录"


def test_runtime_stream_pauses_on_confirmation_tool(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = StreamingMockChatProvider(
        [
            [
                {
                    "type": "assistant_complete",
                    "response": {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"团队进展。\"}"},
                                },
                                {
                                    "id": "call_2",
                                    "type": "function",
                                    "function": {"name": "private_memory_write", "arguments": "{\"content\":\"不应先执行。\"}"},
                                },
                            ],
                        },
                        "model": "test-model",
                        "finish_reason": "tool_calls",
                        "usage": None,
                        "reasoning_content": None,
                    },
                },
            ],
        ],
    )
    runtime = AgentRuntime(test_config, conn, provider, tools)

    events = list(
        runtime.run_turn_stream(
            RunRequest(
                session_id="s1",
                team_id="demo_team",
                member_id="alice",
                agent_id="alice_agent",
                user_content="同步团队进展",
            ),
        ),
    )

    assert events[-1]["type"] == "pending_confirmation"
    assert events[-1]["result"].pending_tool_call_id == "call_1"
    assert store.search_private("demo_team", "alice", "不应先执行") == []
    pending = conn.execute("select tool_call_id from pending_tool_confirmations where status = 'pending'").fetchone()
    assert pending["tool_call_id"] == "call_1"


def test_runtime_pauses_on_confirmation_tool_and_records_pending(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "reasoning_content": "用户要求共享团队空间。",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"退款接口周三完成。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
    ]
    conn, _, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="同步到团队空间",
        ),
    )

    assert result.status == "pending_confirmation"
    assert result.pending_tool_call_id == "call_1"
    pending = conn.execute(
        "select tool_call_id, tool_name, arguments_json from pending_tool_confirmations where status = 'pending'",
    ).fetchone()
    assert (pending["tool_call_id"], pending["tool_name"]) == ("call_1", "team_memory_write")
    assert json.loads(pending["arguments_json"]) == {"content": "退款接口周三完成。"}


def test_confirm_tool_completes_result_continues_turn_and_writes_team_memory(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"退款接口周三完成。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已同步团队空间。", "reasoning_content": "共享完成。", "finish_reason": "stop"},
    ]
    conn, provider, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="共享团队进展",
        ),
    )

    result = runtime.confirm_tool(
        session_id="s1",
        turn_id=pending.turn_id,
        tool_call_id="call_1",
        executed_arguments={"content": "退款接口周五完成。"},
    )

    assert result.status == "completed"
    assert provider.call_count == 2
    assert MemoryStore(conn).search_team("demo_team", "周五")
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    tool_result = json.loads(messages[2]["content"])
    assert tool_result["status"] == "success"
    assert tool_result["confirmed_by_user"] is True
    assert tool_result["original_arguments"] == {"content": "退款接口周三完成。"}
    assert tool_result["executed_arguments"] == {"content": "退款接口周五完成。"}


def test_cancel_tool_writes_cancelled_result_and_continues_legal_replay(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"退款接口周三完成。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已取消共享。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="共享团队进展",
        ),
    )

    result = runtime.cancel_tool("s1", pending.turn_id, "call_1")

    assert result.status == "completed"
    assert provider.call_count == 2
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert json.loads(messages[2]["content"]) == {
        "status": "cancelled_by_user",
        "tool_name": "team_memory_write",
        "original_arguments": {"content": "退款接口周三完成。"},
    }


def test_interrupt_turn_fills_pending_and_later_tool_calls(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"共享进展。\"}"},
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {"name": "private_memory_write", "arguments": "{\"content\":\"私有记录。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
    ]
    conn, provider, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="先共享再记录",
        ),
    )

    result = runtime.interrupt_turn("s1", pending.turn_id)

    assert result.status == "interrupted"
    assert provider.call_count == 1
    row = conn.execute("select status from turns where id = ?", (pending.turn_id,)).fetchone()
    assert row["status"] == "interrupted"
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "tool"]
    assert [json.loads(message["content"])["status"] for message in messages[2:]] == ["interrupted", "interrupted"]


def test_provider_parallel_tool_calls_only_sent_when_configured(test_config, monkeypatch):
    requests = []

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "model": "test-model",
                "choices": [{"message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
                "usage": {"total_tokens": 1},
            }

    def fake_post(url, **kwargs):
        requests.append(kwargs["json"])
        return Response()

    monkeypatch.setattr("team_agent.provider.OpenAICompatibleProvider._post", staticmethod(fake_post))
    provider = OpenAICompatibleProvider(test_config)

    provider.complete(model="test-model", messages=[{"role": "user", "content": "hi"}], tools=[])
    enabled_config = AppConfig(
        data_dir=test_config.data_dir,
        provider_base_url=test_config.provider_base_url,
        provider_api_key=test_config.provider_api_key,
        provider_model=test_config.provider_model,
        provider_replay_reasoning_content=test_config.provider_replay_reasoning_content,
        provider_send_parallel_tool_calls=True,
        bash_network_allowed=test_config.bash_network_allowed,
    )
    OpenAICompatibleProvider(enabled_config).complete(
        model="test-model",
        messages=[{"role": "user", "content": "hi"}],
        tools=[],
    )

    assert "parallel_tool_calls" not in requests[0]
    assert requests[1]["parallel_tool_calls"] is True


def test_replay_preserves_reasoning_content_by_default(test_config):
    responses = [
        {"role": "assistant", "content": "完成。", "reasoning_content": "保留推理字段。", "finish_reason": "stop"},
    ]
    _, _, runtime = build_runtime(test_config, responses)

    runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="测试 reasoning",
        ),
    )

    assert replay_messages(test_config, "s1")[1]["reasoning_content"] == "保留推理字段。"


def test_external_stop_marks_running_turn_interrupted_and_allows_retry(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    runtime = AgentRuntime(test_config, conn, StoppingProvider([]), tools)

    with pytest.raises(ExternalStop):
        runtime.run_turn(
            RunRequest(
                session_id="s1",
                team_id="demo_team",
                member_id="alice",
                agent_id="alice_agent",
                user_content="你好",
            ),
        )

    interrupted = conn.execute("select * from turns where session_id = 's1'").fetchone()
    session = conn.execute("select status, pending_turn_id from sessions where id = 's1'").fetchone()
    assert interrupted["status"] == "interrupted"
    assert session["status"] == "interrupted"
    assert session["pending_turn_id"] == interrupted["id"]

    retry_provider = MockChatProvider([{"role": "assistant", "content": "你好！", "finish_reason": "stop"}])
    retry_runtime = AgentRuntime(test_config, conn, retry_provider, tools)
    retry = retry_runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="你好",
        ),
    )

    assert retry.status == "completed"


def test_confirm_tool_preserves_trusted_workspace_for_later_tool_calls(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"团队进展。\"}"},
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {"name": "write_file", "arguments": "{\"path\":\"notes.txt\",\"content\":\"done\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已处理。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="共享并写文件",
            approval_mode="trusted_workspace",
        ),
    )

    result = runtime.confirm_tool("s1", pending.turn_id, "call_1", {"content": "团队进展。"})

    assert result.status == "completed"
    assert provider.call_count == 2
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "tool", "assistant"]
    assert (test_config.data_dir / "workspaces" / "alice_agent" / "notes.txt").read_text(encoding="utf-8") == "done"


def test_cancel_tool_preserves_trusted_workspace_for_later_tool_calls(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"团队进展。\"}"},
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {"name": "write_file", "arguments": "{\"path\":\"notes.txt\",\"content\":\"cancelled then done\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已处理。", "finish_reason": "stop"},
    ]
    _, _, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="取消共享但写文件",
            approval_mode="trusted_workspace",
        ),
    )

    result = runtime.cancel_tool("s1", pending.turn_id, "call_1")

    assert result.status == "completed"
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "tool", "assistant"]
    assert (test_config.data_dir / "workspaces" / "alice_agent" / "notes.txt").read_text(encoding="utf-8") == "cancelled then done"


def test_run_turn_rejects_new_message_while_session_has_pending_turn(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"团队进展。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
    ]
    _, _, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="共享团队进展",
        ),
    )

    with pytest.raises(RuntimeError, match="active turn"):
        runtime.run_turn(
            RunRequest(
                session_id="s1",
                team_id="demo_team",
                member_id="alice",
                agent_id="alice_agent",
                user_content="不应插入的新消息",
            ),
        )

    assert pending.status == "pending_confirmation"
    assert [message["role"] for message in replay_messages(test_config, "s1")] == ["user", "assistant"]


def test_bad_json_tool_arguments_append_error_result_and_continue(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_bad",
                    "type": "function",
                    "function": {"name": "private_memory_read", "arguments": "{"},
                },
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "参数错误已处理。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发坏参数",
        ),
    )

    assert result.status == "completed"
    assert provider.call_count == 2
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    tool_result = json.loads(messages[2]["content"])
    assert tool_result["status"] == "error"
    assert tool_result["error_type"] == "invalid_arguments"
    assert messages[2]["tool_call_id"] == "call_bad"


def test_missing_tool_call_id_is_normalized_and_interrupt_stays_legal(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "type": "function",
                    "function": {"name": "team_memory_write", "arguments": "{\"content\":\"团队进展。\"}"},
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {"name": "private_memory_write", "arguments": "{\"content\":\"私有记录。\"}"},
                },
            ],
            "finish_reason": "tool_calls",
        },
    ]
    _, _, runtime = build_runtime(test_config, responses)
    pending = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="坏 tool call 后中断",
        ),
    )

    result = runtime.interrupt_turn("s1", pending.turn_id)

    assert result.status == "interrupted"
    messages = replay_messages(test_config, "s1")
    assistant_tool_ids = [tool_call["id"] for tool_call in messages[1]["tool_calls"]]
    result_tool_ids = [message["tool_call_id"] for message in messages[2:]]
    assert assistant_tool_ids == result_tool_ids
    assert [json.loads(message["content"])["status"] for message in messages[2:]] == ["interrupted", "interrupted"]


def test_non_list_tool_calls_becomes_error_tool_result_and_replay_is_legal(test_config):
    responses = [
        {"role": "assistant", "content": None, "tool_calls": "not-a-list", "finish_reason": "tool_calls"},
        {"role": "assistant", "content": "已收到工具调用格式错误。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发顶层坏 tool_calls",
        ),
    )

    assert result.status == "completed"
    assert provider.call_count == 2
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert isinstance(messages[1]["tool_calls"], list)
    assert_legal_replayed_tool_call(messages[1]["tool_calls"][0], expected_name="invalid_tool_call")
    tool_result = json.loads(messages[2]["content"])
    assert tool_result["status"] == "error"
    assert tool_result["error_type"] == "invalid_tool_call"
    assert provider.requests[1]["messages"][3]["tool_calls"] == messages[1]["tool_calls"]


def test_missing_function_tool_call_replay_to_next_provider_is_legal(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [{"id": "call_missing_function", "type": "function"}],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已处理缺失 function。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发缺 function",
        ),
    )

    assert result.status == "completed"
    replayed_assistant = provider.requests[1]["messages"][3]
    assert_legal_replayed_tool_call(replayed_assistant["tool_calls"][0], expected_name="invalid_tool_call")
    tool_result = json.loads(replay_messages(test_config, "s1")[2]["content"])
    assert tool_result["status"] == "error"
    assert tool_result["error_type"] == "invalid_tool_call"


def test_missing_function_name_and_non_object_arguments_keep_replay_legal(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {"id": "call_missing_name", "type": "function", "function": {"arguments": "{\"query\":\"支付\"}"}},
                {"id": "call_bad_args", "type": "function", "function": {"name": "private_memory_read", "arguments": "[\"支付\"]"}},
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已处理两个格式错误。", "finish_reason": "stop"},
    ]
    _, provider, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发坏 name 和坏 args",
        ),
    )

    assert result.status == "completed"
    replayed_tool_calls = provider.requests[1]["messages"][3]["tool_calls"]
    assert_legal_replayed_tool_call(replayed_tool_calls[0], expected_name="invalid_tool_call")
    assert_legal_replayed_tool_call(replayed_tool_calls[1], expected_name="private_memory_read")
    tool_results = [json.loads(message["content"]) for message in replay_messages(test_config, "s1")[2:4]]
    assert [(result["status"], result["error_type"]) for result in tool_results] == [
        ("error", "invalid_tool_call"),
        ("error", "invalid_arguments"),
    ]


def test_tool_call_limit_fills_remaining_tool_results(test_config):
    tool_calls = [
        {
            "id": f"call_{index}",
            "type": "function",
            "function": {"name": "private_memory_read", "arguments": "{\"query\":\"支付\"}"},
        }
        for index in range(1, 10)
    ]
    responses = [
        {"role": "assistant", "content": None, "tool_calls": tool_calls, "finish_reason": "tool_calls"},
    ]
    conn, _, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发工具调用上限",
        ),
    )

    assert result.status == "error"
    assert conn.execute("select status from turns where id = ?", (result.turn_id,)).fetchone()["status"] == "error"
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages] == ["user", "assistant", *["tool"] * 9]
    assert_all_tool_calls_have_results(messages)
    final_result = json.loads(messages[-1]["content"])
    assert final_result["status"] == "error"
    assert final_result["error_type"] == "tool_call_limit"


def test_tool_error_limit_fills_remaining_results_and_next_turn_replay_is_legal(test_config):
    tool_calls = [
        {
            "id": f"call_bad_{index}",
            "type": "function",
            "function": {"name": "private_memory_read", "arguments": "{"},
        }
        for index in range(1, 5)
    ]
    responses = [
        {"role": "assistant", "content": None, "tool_calls": tool_calls, "finish_reason": "tool_calls"},
        {"role": "assistant", "content": "下一轮可以读取合法 replay。", "finish_reason": "stop"},
    ]
    conn, provider, runtime = build_runtime(test_config, responses)

    failed = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="触发工具错误上限",
        ),
    )
    next_turn = runtime.run_turn(
        RunRequest(
            session_id="s1",
            team_id="demo_team",
            member_id="alice",
            agent_id="alice_agent",
            user_content="继续下一轮",
        ),
    )

    assert failed.status == "error"
    assert next_turn.status == "completed"
    assert conn.execute("select status from turns where id = ?", (failed.turn_id,)).fetchone()["status"] == "error"
    messages = replay_messages(test_config, "s1")
    assert [message["role"] for message in messages[:6]] == ["user", "assistant", "tool", "tool", "tool", "tool"]
    assert_all_tool_calls_have_results(messages)
    error_types = [json.loads(message["content"])["error_type"] for message in messages[2:6]]
    assert error_types == ["invalid_arguments", "invalid_arguments", "invalid_arguments", "tool_error_limit"]
    replay_sent_to_next_turn = provider.requests[1]["messages"]
    replayed_failed_assistant = next(message for message in replay_sent_to_next_turn if message.get("role") == "assistant" and message.get("tool_calls"))
    assert len(replayed_failed_assistant["tool_calls"]) == 4
