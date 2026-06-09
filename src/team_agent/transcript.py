"""Append-only jsonl transcript writer and replay utilities."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from team_agent.config import AppConfig


_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_REPLAY_REMOVED_FIELDS = {
    "type",
    "seq",
    "session_id",
    "turn_id",
    "agent_id",
    "model",
    "finish_reason",
    "usage",
    "created",
    "name",
}


def safe_session_id(session_id: str) -> str:
    """Validate and return a session id that is safe for local filenames."""
    if not session_id or not _SESSION_ID_RE.fullmatch(session_id):
        raise ValueError("session_id must contain only letters, numbers, '_' or '-'")
    return session_id


def transcript_path(config: AppConfig, session_id: str) -> Path:
    """Return the jsonl transcript path for a session."""
    safe_id = safe_session_id(session_id)
    sessions_dir = (config.data_dir / "sessions").resolve()
    path = (sessions_dir / f"{safe_id}.jsonl").resolve()
    # The explicit parent check protects future changes from accidentally
    # reintroducing path traversal through a less strict session-id policy.
    if path.parent != sessions_dir:
        raise ValueError("session_id escapes the sessions directory")
    return path


def append_event(
    conn: sqlite3.Connection,
    config: AppConfig,
    session_id: str,
    event: dict[str, Any],
) -> dict[str, Any]:
    """Append an event to the jsonl transcript and index it in SQLite.

    SQLite is the seq allocator and fact index. A transcript row is reserved
    before the jsonl write so a file failure cannot erase the allocated seq.
    """
    path = transcript_path(config, session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    stored_event = dict(event)
    stored_event["session_id"] = session_id
    stored_event.setdefault("created", int(time.time()))

    with conn:
        # Reserve seq and index row first; this creates a recoverable marker if
        # the filesystem write fails after SQLite has accepted the event.
        row = conn.execute(
            "select next_seq from sessions where id = ?",
            (session_id,),
        ).fetchone()
        if row is None:
            conn.execute(
                """
                insert into sessions (id, transcript_path)
                values (?, ?)
                """,
                (session_id, str(path)),
            )
            seq = 1
        else:
            seq = int(row["next_seq"])
            conn.execute(
                """
                update sessions
                set transcript_path = coalesce(transcript_path, ?),
                    updated_at = current_timestamp
                where id = ?
                """,
                (str(path), session_id),
            )

        stored_event["seq"] = seq
        conn.execute(
            """
            insert into transcript_events (
                session_id,
                seq,
                event_type,
                jsonl_written,
                event_json
            )
            values (?, ?, ?, 0, '')
            """,
            (
                session_id,
                seq,
                str(stored_event.get("type", "")),
            ),
        )
        conn.execute(
            """
            update sessions
            set next_seq = ?, updated_at = current_timestamp
            where id = ?
            """,
            (seq + 1, session_id),
        )

    # Keep jsonl compact but preserve non-ASCII project content verbatim.
    line = json.dumps(stored_event, ensure_ascii=False, separators=(",", ":"))
    with path.open("a", encoding="utf-8") as file:
        file.write(line + "\n")
        file.flush()

    with conn:
        conn.execute(
            """
            update transcript_events
            set jsonl_written = 1,
                event_json = ?
            where session_id = ? and seq = ?
            """,
            (
                line,
                session_id,
                seq,
            ),
        )

    return stored_event


def replay_messages(
    config: AppConfig,
    session_id: str,
    include_reasoning_content: bool = True,
) -> list[dict[str, Any]]:
    """Replay jsonl message events as Chat Completions messages."""
    path = transcript_path(config, session_id)
    if not path.exists():
        return []

    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("type") != "message":
            continue
        events.append(event)

    messages: list[dict[str, Any]] = []
    for event in sorted(events, key=lambda item: item["seq"]):
        # Replay strips audit/provider bookkeeping that is not part of the
        # Chat Completions messages payload.
        message = {
            key: value
            for key, value in event.items()
            if key not in _REPLAY_REMOVED_FIELDS
        }
        if not include_reasoning_content:
            message.pop("reasoning_content", None)
        messages.append(message)
    return messages
