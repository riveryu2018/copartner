"""SQLite-backed memory store and optional semantic-index adapter."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Any

from team_agent.models import MemoryScope


class Mem0Index:
    """Placeholder semantic index adapter.

    SQLite remains the memory source of truth for the MVP. This adapter defines
    the extension point later tasks can replace without changing MemoryStore's
    public API.
    """

    def upsert(self, memory_id: str, content: str, metadata: dict[str, Any]) -> None:
        """Insert or refresh a memory in the optional semantic index."""
        return None

    def delete(self, memory_id: str) -> None:
        """Remove a memory from the optional semantic index."""
        return None

    def search(self, query: str, filters: dict[str, Any]) -> list[str]:
        """Search the optional semantic index and return candidate memory ids."""
        return []


class MemoryStore:
    """SQLite-backed memory fact source with LIKE fallback search."""

    def __init__(self, conn: sqlite3.Connection, index: Mem0Index | None = None) -> None:
        """Create a store bound to a SQLite connection and optional index."""
        self.conn = conn
        self.index = index

    def create_memory(
        self,
        *,
        scope: MemoryScope,
        team_id: str,
        owner_member_id: str | None,
        content: str,
        actor_member_id: str,
        actor_agent_id: str,
        source_session_id: str | None = None,
        source_turn_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Create a private or team memory and write a create audit event.

        Private memories may only be created by their owner. Team memories are
        scoped by ``team_id`` and are visible to the whole team.
        """
        if scope == "private" and owner_member_id is None:
            raise ValueError("private memory requires owner_member_id")
        if scope == "private" and owner_member_id != actor_member_id:
            raise PermissionError("private memory can only be created by its owner")
        if scope == "team":
            owner_member_id = None

        memory_id = f"mem_{uuid.uuid4().hex}"
        event_id = f"mev_{uuid.uuid4().hex}"
        metadata_json = json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True)

        # Memory writes and their audit records are committed together because
        # SQLite is the fact source; index sync is intentionally best-effort.
        with self.conn:
            self.conn.execute(
                """
                insert into memories (
                    id,
                    scope,
                    team_id,
                    owner_member_id,
                    content,
                    created_by_member_id,
                    source_agent_id,
                    source_session_id,
                    source_turn_id
                )
                values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    memory_id,
                    scope,
                    team_id,
                    owner_member_id,
                    content,
                    actor_member_id,
                    actor_agent_id,
                    source_session_id,
                    source_turn_id,
                ),
            )
            self.conn.execute(
                """
                insert into memory_events (
                    id,
                    memory_id,
                    action,
                    actor_member_id,
                    actor_agent_id,
                    session_id,
                    turn_id,
                    previous_content,
                    new_content,
                    metadata_json
                )
                values (?, ?, 'create', ?, ?, ?, ?, null, ?, ?)
                """,
                (
                    event_id,
                    memory_id,
                    actor_member_id,
                    actor_agent_id,
                    source_session_id,
                    source_turn_id,
                    content,
                    metadata_json,
                ),
            )

        if self.index is not None:
            self._sync_index_upsert(
                memory_id,
                content,
                {"scope": scope, "team_id": team_id, "owner_member_id": owner_member_id},
            )
        return memory_id

    def update_memory(
        self,
        memory_id: str,
        content: str,
        *,
        actor_member_id: str,
        actor_agent_id: str,
        team_id: str | None = None,
        owner_member_id: str | None = None,
    ) -> None:
        """Update current memory content after enforcing write ownership.

        Private updates are authorized from the stored owner and actor. Team
        updates must include the caller's current ``team_id`` so missing tool
        context cannot silently widen write access.
        """
        row = self._get_memory(memory_id)
        self._check_write_permission(row, actor_member_id, team_id, owner_member_id)
        event_id = f"mev_{uuid.uuid4().hex}"

        with self.conn:
            self.conn.execute(
                """
                update memories
                set content = ?,
                    version = version + 1,
                    index_status = 'stale',
                    updated_at = current_timestamp
                where id = ? and is_deleted = 0
                """,
                (content, memory_id),
            )
            self.conn.execute(
                """
                insert into memory_events (
                    id,
                    memory_id,
                    action,
                    actor_member_id,
                    actor_agent_id,
                    previous_content,
                    new_content
                )
                values (?, ?, 'update', ?, ?, ?, ?)
                """,
                (
                    event_id,
                    memory_id,
                    actor_member_id,
                    actor_agent_id,
                    row["content"],
                    content,
                ),
            )

        if self.index is not None:
            self._sync_index_upsert(
                memory_id,
                content,
                {
                    "scope": row["scope"],
                    "team_id": row["team_id"],
                    "owner_member_id": row["owner_member_id"],
                },
            )

    def delete_memory(
        self,
        memory_id: str,
        *,
        actor_member_id: str,
        actor_agent_id: str,
        team_id: str | None = None,
        owner_member_id: str | None = None,
    ) -> None:
        """Soft-delete a memory after enforcing write ownership.

        Private deletes are authorized from the stored owner and actor. Team
        deletes must include the caller's current ``team_id`` so missing tool
        context cannot silently widen write access.
        """
        row = self._get_memory(memory_id)
        self._check_write_permission(row, actor_member_id, team_id, owner_member_id)
        event_id = f"mev_{uuid.uuid4().hex}"

        with self.conn:
            self.conn.execute(
                """
                update memories
                set is_deleted = 1,
                    index_status = 'stale',
                    updated_at = current_timestamp
                where id = ? and is_deleted = 0
                """,
                (memory_id,),
            )
            self.conn.execute(
                """
                insert into memory_events (
                    id,
                    memory_id,
                    action,
                    actor_member_id,
                    actor_agent_id,
                    previous_content,
                    new_content
                )
                values (?, ?, 'delete', ?, ?, ?, null)
                """,
                (
                    event_id,
                    memory_id,
                    actor_member_id,
                    actor_agent_id,
                    row["content"],
                ),
            )

        if self.index is not None:
            self._sync_index_delete(memory_id)

    def search_private(
        self,
        team_id: str,
        owner_member_id: str,
        query: str,
    ) -> list[dict[str, Any]]:
        """Search non-deleted private memories scoped to one team member."""
        rows = self.conn.execute(
            """
            select *
            from memories
            where scope = 'private'
              and team_id = ?
              and owner_member_id = ?
              and is_deleted = 0
              and content like ?
            order by updated_at desc, created_at desc
            """,
            (team_id, owner_member_id, self._like_query(query)),
        ).fetchall()
        return [dict(row) for row in rows]

    def search_team(self, team_id: str, query: str) -> list[dict[str, Any]]:
        """Search non-deleted team memories shared across team members."""
        rows = self.conn.execute(
            """
            select *
            from memories
            where scope = 'team'
              and team_id = ?
              and is_deleted = 0
              and content like ?
            order by updated_at desc, created_at desc
            """,
            (team_id, self._like_query(query)),
        ).fetchall()
        return [dict(row) for row in rows]

    def _get_memory(self, memory_id: str) -> sqlite3.Row:
        """Return a current memory row or raise KeyError for absent/deleted rows."""
        row = self.conn.execute(
            "select * from memories where id = ? and is_deleted = 0",
            (memory_id,),
        ).fetchone()
        if row is None:
            raise KeyError(memory_id)
        return row

    def _check_write_permission(
        self,
        row: sqlite3.Row,
        actor_member_id: str,
        team_id: str | None,
        owner_member_id: str | None,
    ) -> None:
        """Validate caller write boundaries against the SQLite fact row."""
        if team_id is not None and row["team_id"] != team_id:
            raise PermissionError("memory can only be changed within its team")
        if row["scope"] == "private":
            # Do not trust optional owner_member_id for authorization. The
            # stored owner is the source of truth, so omitting the owner cannot
            # let another actor mutate a private memory.
            if actor_member_id != row["owner_member_id"]:
                raise PermissionError("private memory can only be changed by its owner")
            if owner_member_id is not None and owner_member_id != row["owner_member_id"]:
                raise PermissionError("private memory can only be changed by its owner")
            return
        if row["scope"] == "team":
            # Team writes must carry explicit caller team context. A missing
            # team_id is a tool/runtime bug, not a reason to skip isolation.
            if team_id is None:
                raise PermissionError("team memory changes require team_id")
            return
        raise PermissionError("unknown memory scope")

    def _sync_index_upsert(
        self,
        memory_id: str,
        content: str,
        metadata: dict[str, Any],
    ) -> None:
        """Best-effort upsert into the optional semantic index."""
        if self.index is None:
            return
        try:
            self.index.upsert(memory_id, content, metadata)
        except Exception as exc:
            self._mark_index_failed(memory_id, exc)
        else:
            self._mark_index_synced(memory_id)

    def _sync_index_delete(self, memory_id: str) -> None:
        """Best-effort delete from the optional semantic index."""
        if self.index is None:
            return
        try:
            self.index.delete(memory_id)
        except Exception as exc:
            self._mark_index_failed(memory_id, exc)
        else:
            self._mark_index_synced(memory_id)

    def _mark_index_failed(self, memory_id: str, exc: Exception) -> None:
        """Record semantic-index sync failure without undoing SQLite writes."""
        with self.conn:
            self.conn.execute(
                """
                update memories
                set index_status = 'failed',
                    index_error = ?,
                    updated_at = current_timestamp
                where id = ?
                """,
                (str(exc), memory_id),
            )

    def _mark_index_synced(self, memory_id: str) -> None:
        """Record that the optional semantic index matches the SQLite row."""
        with self.conn:
            self.conn.execute(
                """
                update memories
                set index_status = 'indexed',
                    index_error = null,
                    updated_at = current_timestamp
                where id = ?
                """,
                (memory_id,),
            )

    @staticmethod
    def _like_query(query: str) -> str:
        """Build the MVP SQLite LIKE pattern for keyword fallback search."""
        return f"%{query}%"
