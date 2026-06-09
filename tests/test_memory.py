import pytest

from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.seed import seed_private_memories


class FailingIndex:
    def __init__(self, *, fail_upsert: bool = False, fail_delete: bool = False) -> None:
        self.fail_upsert = fail_upsert
        self.fail_delete = fail_delete

    def upsert(self, memory_id, content, metadata):
        if self.fail_upsert:
            raise RuntimeError("index upsert failed")

    def delete(self, memory_id):
        if self.fail_delete:
            raise RuntimeError("index delete failed")


def test_private_memory_is_isolated_and_team_memory_is_shared(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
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
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="退款接口计划周三完成。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    assert store.search_private("demo_team", "alice", "支付")
    assert store.search_private("demo_team", "bob", "支付") == []
    assert store.search_team("demo_team", "退款")


def test_deleted_memory_is_not_returned(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    memory_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="旧风险。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    store.delete_memory(
        memory_id,
        actor_member_id="alice",
        actor_agent_id="alice_agent",
        team_id="demo_team",
    )

    assert store.search_team("demo_team", "旧风险") == []


def test_private_memory_create_requires_actor_to_own_memory(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)

    with pytest.raises(PermissionError):
        store.create_memory(
            scope="private",
            team_id="demo_team",
            owner_member_id="bob",
            content="Bob 的私有事项。",
            actor_member_id="alice",
            actor_agent_id="alice_agent",
        )

    assert store.search_private("demo_team", "bob", "私有事项") == []


def test_update_changes_content_and_version(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    memory_id = store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责支付模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    store.update_memory(
        memory_id,
        "Alice 负责支付和退款模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    memory = store.search_private("demo_team", "alice", "退款")[0]
    assert memory["id"] == memory_id
    assert memory["content"] == "Alice 负责支付和退款模块。"
    assert memory["version"] == 2


def test_private_memory_update_and_delete_require_actor_owner_even_when_owner_omitted(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    memory_id = store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责支付模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    with pytest.raises(PermissionError):
        store.update_memory(
            memory_id,
            "Bob 省略 owner 后尝试修改。",
            actor_member_id="bob",
            actor_agent_id="bob_agent",
        )
    with pytest.raises(PermissionError):
        store.delete_memory(
            memory_id,
            actor_member_id="bob",
            actor_agent_id="bob_agent",
        )

    assert store.search_private("demo_team", "alice", "支付")


def test_private_memory_update_and_delete_allow_actor_owner_when_owner_omitted(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    update_id = store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责支付模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    delete_id = store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责旧模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    store.update_memory(
        update_id,
        "Alice 负责退款模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    store.delete_memory(
        delete_id,
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    assert store.search_private("demo_team", "alice", "退款")
    assert store.search_private("demo_team", "alice", "旧模块") == []


def test_team_memory_update_and_delete_require_explicit_matching_team(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    update_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="退款接口计划周三完成。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    delete_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="旧风险需要删除。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    with pytest.raises(PermissionError):
        store.update_memory(
            update_id,
            "省略团队尝试修改。",
            actor_member_id="alice",
            actor_agent_id="alice_agent",
        )
    with pytest.raises(PermissionError):
        store.update_memory(
            update_id,
            "错误团队尝试修改。",
            actor_member_id="alice",
            actor_agent_id="alice_agent",
            team_id="other_team",
        )
    with pytest.raises(PermissionError):
        store.delete_memory(
            delete_id,
            actor_member_id="alice",
            actor_agent_id="alice_agent",
        )
    with pytest.raises(PermissionError):
        store.delete_memory(
            delete_id,
            actor_member_id="alice",
            actor_agent_id="alice_agent",
            team_id="other_team",
        )

    assert store.search_team("demo_team", "退款")
    assert store.search_team("demo_team", "旧风险")


def test_team_memory_update_and_delete_allow_explicit_matching_team(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    update_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="退款接口计划周三完成。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    delete_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="旧风险需要删除。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    store.update_memory(
        update_id,
        "退款接口计划周四完成。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
        team_id="demo_team",
    )
    store.delete_memory(
        delete_id,
        actor_member_id="alice",
        actor_agent_id="alice_agent",
        team_id="demo_team",
    )

    assert store.search_team("demo_team", "周四")
    assert store.search_team("demo_team", "旧风险") == []


def test_index_upsert_failure_does_not_block_sqlite_update(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn, index=FailingIndex(fail_upsert=True))
    memory_id = store.create_memory(
        scope="private",
        team_id="demo_team",
        owner_member_id="alice",
        content="Alice 负责支付模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    store.update_memory(
        memory_id,
        "Alice 负责退款模块。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )

    row = conn.execute("select content, index_status, index_error from memories where id = ?", (memory_id,)).fetchone()
    assert row["content"] == "Alice 负责退款模块。"
    assert row["index_status"] == "failed"
    assert "index upsert failed" in row["index_error"]


def test_index_delete_failure_does_not_block_sqlite_delete(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    memory_id = store.create_memory(
        scope="team",
        team_id="demo_team",
        owner_member_id=None,
        content="旧风险。",
        actor_member_id="alice",
        actor_agent_id="alice_agent",
    )
    store.index = FailingIndex(fail_delete=True)

    store.delete_memory(
        memory_id,
        actor_member_id="alice",
        actor_agent_id="alice_agent",
        team_id="demo_team",
    )

    row = conn.execute("select is_deleted, index_status, index_error from memories where id = ?", (memory_id,)).fetchone()
    assert row["is_deleted"] == 1
    assert row["index_status"] == "failed"
    assert "index delete failed" in row["index_error"]


def test_seed_private_memories_is_idempotent_and_does_not_write_team_memory(test_config):
    conn = connect_db(test_config)
    init_schema(conn)

    first = seed_private_memories(conn)
    second = seed_private_memories(conn)

    assert first
    assert second == []
    assert conn.execute("select count(*) from memories where scope = 'private'").fetchone()[0] == len(first)
    assert conn.execute("select count(*) from memories where scope = 'team'").fetchone()[0] == 0

    events = conn.execute(
        "select metadata_json from memory_events where action = 'create'",
    ).fetchall()
    assert events
    assert all('"source": "seed"' in row["metadata_json"] for row in events)


def test_schema_enforces_defaults_and_status_enums(test_config):
    conn = connect_db(test_config)
    init_schema(conn)

    conn.execute("insert into sessions (id) values ('s1')")
    conn.execute(
        """
        insert into memories (
            id,
            scope,
            team_id,
            owner_member_id,
            content,
            created_by_member_id,
            source_agent_id
        )
        values ('m1', 'private', 'demo_team', 'alice', '事实', 'alice', 'alice_agent')
        """,
    )

    assert conn.execute("select next_seq from sessions where id = 's1'").fetchone()[0] == 1
    assert conn.execute("select is_deleted from memories where id = 'm1'").fetchone()[0] == 0

    conn.execute(
        """
        insert into pending_tool_confirmations (
            id,
            session_id,
            tool_call_id,
            tool_name,
            arguments_json,
            status
        )
        values ('c1', 's1', 'call_1', 'noop', '{}', 'interrupted')
        """,
    )
    conn.execute(
        """
        insert into agent_messages (
            id,
            team_id,
            from_agent_id,
            content,
            status
        )
        values ('am1', 'demo_team', 'alice_agent', 'hello', 'handled')
        """,
    )

    with pytest.raises(Exception):
        conn.execute(
            """
            insert into pending_tool_confirmations (
                id,
                session_id,
                tool_call_id,
                tool_name,
                arguments_json,
                status
            )
            values ('c2', 's1', 'call_2', 'noop', '{}', 'done')
            """,
        )
    with pytest.raises(Exception):
        conn.execute(
            """
            insert into agent_messages (
                id,
                team_id,
                from_agent_id,
                content,
                status
            )
            values ('am2', 'demo_team', 'alice_agent', 'hello', 'done')
            """,
        )
