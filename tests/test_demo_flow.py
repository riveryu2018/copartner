import json

from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.provider import MockChatProvider
from team_agent.runtime import AgentRuntime, RunRequest
from team_agent.seed import initialize_demo
from team_agent.tools import ToolRegistry
from team_agent.transcript import replay_messages


def build_demo_runtime(test_config, responses):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = MockChatProvider(responses)
    return conn, store, provider, AgentRuntime(test_config, conn, provider, tools)


def test_alice_share_then_bob_reads_team_memory_via_real_runtime_tools(test_config):
    conn, store, provider, runtime = build_demo_runtime(
        test_config,
        [
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "private_memory_write",
                            "arguments": json.dumps(
                                {"content": "Alice 负责支付模块，计划周三完成退款接口。"},
                                ensure_ascii=False,
                            ),
                        },
                    },
                ],
                "finish_reason": "tool_calls",
            },
            {"role": "assistant", "content": "已记入私有记忆。", "finish_reason": "stop"},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_2",
                        "type": "function",
                        "function": {
                            "name": "team_memory_write",
                            "arguments": json.dumps(
                                {"content": "Alice 计划周三完成退款接口。"},
                                ensure_ascii=False,
                            ),
                        },
                    },
                ],
                "finish_reason": "tool_calls",
            },
            {"role": "assistant", "content": "已同步团队空间。", "finish_reason": "stop"},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_3",
                        "type": "function",
                        "function": {
                            "name": "team_memory_read",
                            "arguments": json.dumps({"query": "退款接口"}, ensure_ascii=False),
                        },
                    },
                ],
                "finish_reason": "tool_calls",
            },
            {
                "role": "assistant",
                "content": "团队空间显示 Alice 计划周三完成退款接口。",
                "finish_reason": "stop",
            },
        ],
    )

    alice_private = runtime.run_turn(
        RunRequest(
            "alice_s1",
            "demo_team",
            "alice",
            "alice_agent",
            "我负责支付模块，周三前完成退款接口",
        ),
    )
    pending = runtime.run_turn(
        RunRequest(
            "alice_s1",
            "demo_team",
            "alice",
            "alice_agent",
            "帮我同步到团队空间",
        ),
    )

    assert alice_private.status == "completed"
    assert pending.status == "pending_confirmation"
    assert pending.pending_tool_call_id == "call_2"
    assert store.search_team("demo_team", "退款接口") == []

    confirmed = runtime.confirm_tool(
        "alice_s1",
        pending.turn_id,
        pending.pending_tool_call_id,
        {"content": "Alice 计划周三完成退款接口。"},
    )
    bob = runtime.run_turn(
        RunRequest(
            "bob_s1",
            "demo_team",
            "bob",
            "bob_agent",
            "团队里支付模块现在什么状态？",
        ),
    )

    assert confirmed.status == "completed"
    assert bob.status == "completed"
    assert provider.call_count == 6
    assert store.search_private("demo_team", "alice", "退款接口")
    assert store.search_private("demo_team", "bob", "退款接口") == []
    assert store.search_team("demo_team", "退款接口")

    alice_messages = replay_messages(test_config, "alice_s1")
    bob_messages = replay_messages(test_config, "bob_s1")
    assert [message["role"] for message in alice_messages] == [
        "user",
        "assistant",
        "tool",
        "assistant",
        "user",
        "assistant",
        "tool",
        "assistant",
    ]
    assert json.loads(alice_messages[6]["content"])["confirmed_by_user"] is True
    assert [message["role"] for message in bob_messages] == ["user", "assistant", "tool", "assistant"]
    assert json.loads(bob_messages[2]["content"])["memories"][0]["scope"] == "team"
    assert conn.execute("select count(*) from memories where scope = 'team'").fetchone()[0] == 1


def test_initialize_demo_creates_directories_schema_and_idempotent_private_seed_memories(test_config):
    initialize_demo(test_config)
    initialize_demo(test_config)

    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)

    assert test_config.data_dir.exists()
    assert (test_config.data_dir / "sessions").is_dir()
    assert (test_config.data_dir / "workspaces").is_dir()
    assert store.search_private("demo_team", "alice", "支付模块负责人")[0]["content"] == "Alice 是支付模块负责人。"
    assert store.search_private("demo_team", "bob", "后端负责人")[0]["content"] == "Bob 是后端负责人。"
    assert store.search_private("demo_team", "carol", "项目或测试负责人")[0]["content"] == "Carol 是项目或测试负责人。"
    assert store.search_team("demo_team", "") == []

    rows = conn.execute(
        """
        select owner_member_id, content, count(*) as memory_count
        from memories
        where scope = 'private'
        group by owner_member_id, content
        """,
    ).fetchall()
    assert {(row["owner_member_id"], row["content"], row["memory_count"]) for row in rows} == {
        ("alice", "Alice 是支付模块负责人。", 1),
        ("bob", "Bob 是后端负责人。", 1),
        ("carol", "Carol 是项目或测试负责人。", 1),
    }
