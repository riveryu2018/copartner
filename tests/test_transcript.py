import json

import pytest

from team_agent.db import connect_db, init_schema
from team_agent.transcript import append_event, replay_messages, transcript_path


def test_append_event_allocates_seq_and_replay_only_messages(test_config):
    conn = connect_db(test_config)
    init_schema(conn)

    first = append_event(
        conn,
        test_config,
        "s1",
        {"type": "message", "role": "user", "content": "hello"},
    )
    memory = append_event(
        conn,
        test_config,
        "s1",
        {"type": "memory", "action": "create", "memory_id": "m1"},
    )
    third = append_event(
        conn,
        test_config,
        "s1",
        {
            "type": "message",
            "role": "assistant",
            "content": "hi",
            "reasoning_content": "thinking",
        },
    )

    assert [first["seq"], memory["seq"], third["seq"]] == [1, 2, 3]
    path = transcript_path(test_config, "s1")
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    assert [line["seq"] for line in lines] == [1, 2, 3]
    assert lines[0]["session_id"] == "s1"
    assert "created" in lines[0]

    indexed = conn.execute(
        "select seq, event_type, jsonl_written from transcript_events order by seq",
    ).fetchall()
    assert [(row["seq"], row["event_type"], row["jsonl_written"]) for row in indexed] == [
        (1, "message", 1),
        (2, "memory", 1),
        (3, "message", 1),
    ]

    messages = replay_messages(test_config, "s1", include_reasoning_content=True)

    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["reasoning_content"] == "thinking"


def test_replay_removes_non_chat_completion_fields(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    append_event(
        conn,
        test_config,
        "s1",
        {
            "type": "message",
            "turn_id": "t1",
            "agent_id": "alice_agent",
            "role": "assistant",
            "content": None,
            "reasoning_content": "thinking",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "noop", "arguments": "{}"},
                },
            ],
            "model": "test-model",
            "finish_reason": "tool_calls",
            "usage": {"total_tokens": 1},
        },
    )

    message = replay_messages(test_config, "s1")[0]

    assert message == {
        "role": "assistant",
        "content": None,
        "reasoning_content": "thinking",
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "noop", "arguments": "{}"},
            },
        ],
    }


def test_replay_can_remove_reasoning_content(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    append_event(
        conn,
        test_config,
        "s1",
        {
            "type": "message",
            "role": "assistant",
            "content": "done",
            "reasoning_content": "thinking",
        },
    )

    messages = replay_messages(test_config, "s1", include_reasoning_content=False)

    assert messages == [{"role": "assistant", "content": "done"}]


def test_append_event_reserves_seq_before_jsonl_write(test_config, monkeypatch):
    conn = connect_db(test_config)
    init_schema(conn)

    path = transcript_path(test_config, "s1")
    original_open = type(path).open

    def fail_open(self, *args, **kwargs):
        if self == path:
            raise OSError("disk full")
        return original_open(self, *args, **kwargs)

    monkeypatch.setattr(type(path), "open", fail_open)

    with pytest.raises(OSError, match="disk full"):
        append_event(
            conn,
            test_config,
            "s1",
            {"type": "message", "role": "user", "content": "hello"},
        )

    session = conn.execute("select next_seq from sessions where id = 's1'").fetchone()
    event = conn.execute(
        "select seq, jsonl_written, event_json from transcript_events where session_id = 's1'",
    ).fetchone()

    assert session["next_seq"] == 2
    assert event["seq"] == 1
    assert event["jsonl_written"] == 0
    assert event["event_json"] == ""


def test_transcript_rejects_unsafe_session_id(test_config):
    conn = connect_db(test_config)
    init_schema(conn)

    for session_id in ("", "../escape", "nested/session", r"nested\\session", "."):
        with pytest.raises(ValueError):
            append_event(
                conn,
                test_config,
                session_id,
                {"type": "message", "role": "user", "content": "hello"},
            )
