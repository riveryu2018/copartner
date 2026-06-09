"""SQLite connection helpers and MVP schema initialization."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from team_agent.config import AppConfig


def db_path(config: AppConfig) -> Path:
    """Return the SQLite database path for the configured data directory."""
    return config.data_dir / "team_agent.sqlite3"


def connect_db(config: AppConfig) -> sqlite3.Connection:
    """Open a SQLite connection configured for row access and foreign keys."""
    config.data_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path(config))
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Run a block in a SQLite transaction."""
    with conn:
        yield


def init_schema(conn: sqlite3.Connection) -> None:
    """Create the MVP persistence schema if it does not already exist."""
    # CHECK constraints keep the task-2 lifecycle enums enforceable at the DB layer.
    conn.executescript(
        """
        create table if not exists sessions (
            id text primary key,
            team_id text,
            member_id text,
            agent_id text,
            status text not null default 'active',
            pending_turn_id text,
            transcript_path text,
            next_seq integer not null default 1,
            created_at text not null default current_timestamp,
            updated_at text not null default current_timestamp
        );

        create table if not exists turns (
            id text primary key,
            session_id text not null references sessions(id) on delete cascade,
            status text not null default 'pending',
            model_call_count integer not null default 0,
            tool_call_count integer not null default 0,
            pending_tool_call_id text,
            created_at text not null default current_timestamp,
            updated_at text not null default current_timestamp
        );

        create table if not exists transcript_events (
            id integer primary key autoincrement,
            session_id text not null references sessions(id) on delete cascade,
            seq integer not null,
            event_type text not null,
            jsonl_written integer not null default 0,
            event_json text not null,
            created_at text not null default current_timestamp,
            unique(session_id, seq)
        );

        create table if not exists pending_tool_confirmations (
            id text primary key,
            session_id text not null references sessions(id) on delete cascade,
            turn_id text,
            tool_call_id text not null,
            tool_name text not null,
            arguments_json text not null,
            status text not null default 'pending'
                check (status in ('pending', 'confirmed', 'cancelled', 'interrupted')),
            created_at text not null default current_timestamp,
            updated_at text not null default current_timestamp
        );

        create table if not exists memories (
            id text primary key,
            scope text not null check (scope in ('private', 'team')),
            team_id text not null,
            owner_member_id text,
            content text not null,
            version integer not null default 1,
            is_deleted integer not null default 0,
            index_status text not null default 'pending'
                check (index_status in ('pending', 'indexed', 'stale', 'failed')),
            index_error text,
            created_by_member_id text not null,
            source_agent_id text not null,
            source_session_id text,
            source_turn_id text,
            created_at text not null default current_timestamp,
            updated_at text not null default current_timestamp,
            check (
                (scope = 'private' and owner_member_id is not null)
                or (scope = 'team')
            )
        );

        create table if not exists memory_events (
            id text primary key,
            memory_id text not null references memories(id) on delete cascade,
            action text not null check (action in ('create', 'update', 'delete', 'share')),
            actor_member_id text not null,
            actor_agent_id text not null,
            session_id text,
            turn_id text,
            previous_content text,
            new_content text,
            metadata_json text not null default '{}',
            created_at text not null default current_timestamp
        );

        create table if not exists agent_messages (
            id text primary key,
            team_id text not null,
            from_agent_id text not null,
            to_agent_id text,
            to_member_id text,
            content text not null,
            status text not null default 'unread'
                check (status in ('unread', 'read', 'handled')),
            source_session_id text,
            source_turn_id text,
            metadata_json text not null default '{}',
            created_at text not null default current_timestamp,
            updated_at text not null default current_timestamp
        );
        """
    )
    conn.commit()
