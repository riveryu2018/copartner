"""High-level application services used by the Streamlit UI."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any

from team_agent.config import MEMBERS, AppConfig, get_agent_for_member
from team_agent.memory import MemoryStore
from team_agent.models import SessionRecord
from team_agent.provider import ChatProvider, OpenAICompatibleProvider
from team_agent.runtime import AgentRuntime, RunRequest, RunResult
from team_agent.tools import ToolRegistry
from team_agent.transcript import transcript_path


DEMO_TEAM_ID = "demo_team"
DEMO_PASSWORD = "demo"
TEAM_SUMMARY_PROMPT = "请基于团队空间生成团队摘要"


@dataclass(frozen=True)
class LoginIdentity:
    """Authenticated demo identity returned to the UI."""

    member_id: str
    display_name: str
    role: str
    agent_id: str


class AppServices:
    """Service facade that keeps UI identity and persistence rules together."""

    def __init__(
        self,
        config: AppConfig,
        conn: sqlite3.Connection,
        *,
        runtime: AgentRuntime | None = None,
        provider: ChatProvider | None = None,
        tools: ToolRegistry | None = None,
        memory_store: MemoryStore | None = None,
    ) -> None:
        """Create UI services using existing or default runtime dependencies."""
        self.config = config
        self.conn = conn
        self.memory_store = memory_store or MemoryStore(conn)
        self.tools = tools or ToolRegistry(config, conn, self.memory_store)
        self.provider = provider or OpenAICompatibleProvider(config)
        self._custom_runtime = runtime is not None
        self.runtime = runtime or AgentRuntime(
            config,
            conn,
            self.provider,
            self.tools,
        )

    def login(self, username: str, password: str) -> LoginIdentity | None:
        """Authenticate one fixed demo user and return its bound agent."""
        member_id = username.strip().lower()
        if password != DEMO_PASSWORD or member_id not in MEMBERS:
            return None
        member = MEMBERS[member_id]
        return LoginIdentity(member.member_id, member.display_name, member.role, member.agent_id)

    def create_session(self, member_id: str) -> SessionRecord:
        """Create a chat session for the member's configured agent only."""
        agent = get_agent_for_member(member_id)
        session_id = f"sess_{uuid.uuid4().hex}"
        path = str(transcript_path(self.config, session_id))
        with self.conn:
            self.conn.execute(
                """
                insert into sessions (id, team_id, member_id, agent_id, status, transcript_path)
                values (?, ?, ?, ?, 'active', ?)
                """,
                (session_id, DEMO_TEAM_ID, member_id, agent.agent_id, path),
            )
        return self._session_record(session_id)

    def list_sessions(self, member_id: str) -> list[SessionRecord]:
        """List active sessions owned by the current member."""
        rows = self.conn.execute(
            """
            select *
            from sessions
            where member_id = ?
            order by updated_at desc, created_at desc
            """,
            (member_id,),
        ).fetchall()
        return [self._row_to_session(row) for row in rows]

    def send_user_message(
        self,
        session_id: str,
        member_id: str,
        content: str,
        approval_mode: str,
    ) -> RunResult:
        """Send one normal user message after session ownership validation."""
        session = self._owned_session(session_id, member_id)
        if session.status == "pending_confirmation":
            raise RuntimeError("session has a pending confirmation")
        return self.runtime.run_turn(
            RunRequest(
                session_id=session.id,
                team_id=session.team_id or DEMO_TEAM_ID,
                member_id=session.member_id,
                agent_id=session.agent_id or get_agent_for_member(member_id).agent_id,
                user_content=content,
                approval_mode=approval_mode,
            ),
        )

    def send_user_message_stream(
        self,
        session_id: str,
        member_id: str,
        content: str,
        approval_mode: str,
    ):
        """Stream one user message after session ownership validation."""
        session = self._owned_session(session_id, member_id)
        if session.status == "pending_confirmation":
            raise RuntimeError("session has a pending confirmation")
        yield from self.runtime.run_turn_stream(
            RunRequest(
                session_id=session.id,
                team_id=session.team_id or DEMO_TEAM_ID,
                member_id=session.member_id,
                agent_id=session.agent_id or get_agent_for_member(member_id).agent_id,
                user_content=content,
                approval_mode=approval_mode,
            ),
        )

    def confirm_pending_tool(
        self,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
        executed_arguments: dict[str, Any],
        member_id: str,
    ) -> RunResult:
        """Confirm a pending tool only for the owner of the session."""
        self._owned_session(session_id, member_id)
        return self.runtime.confirm_tool(session_id, turn_id, tool_call_id, executed_arguments)

    def cancel_pending_tool(
        self,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
        member_id: str,
    ) -> RunResult:
        """Cancel a pending tool only for the owner of the session."""
        self._owned_session(session_id, member_id)
        return self.runtime.cancel_tool(session_id, turn_id, tool_call_id)

    def interrupt_turn(self, session_id: str, turn_id: str, member_id: str) -> RunResult:
        """Interrupt the current turn only for the owner of the session."""
        self._owned_session(session_id, member_id)
        return self.runtime.interrupt_turn(session_id, turn_id)

    def active_turn(self, session_id: str, member_id: str) -> dict[str, str] | None:
        """Return the current running or pending turn for an owned session."""
        self._owned_session(session_id, member_id)
        row = self.conn.execute(
            """
            select turns.id, turns.status
            from sessions
            join turns on turns.id = sessions.pending_turn_id
            where sessions.id = ?
              and turns.status in ('running', 'pending_confirmation')
            """,
            (session_id,),
        ).fetchone()
        return dict(row) if row is not None else None

    def list_private_memories(self, member_id: str) -> list[dict[str, Any]]:
        """Return current private memories owned by one member."""
        return self.memory_store.search_private(DEMO_TEAM_ID, member_id, "")

    def list_team_memories(self, team_id: str = DEMO_TEAM_ID) -> list[dict[str, Any]]:
        """Return current team memories for the selected team."""
        return self.memory_store.search_team(team_id, "")

    def update_memory_from_ui(
        self,
        memory_id: str,
        content: str,
        actor_member_id: str,
        *,
        team_id: str = DEMO_TEAM_ID,
    ) -> None:
        """Update a memory from management UI without writing chat messages."""
        row = self._memory_row(memory_id)
        agent_id = get_agent_for_member(actor_member_id).agent_id
        if row["scope"] == "private":
            self.memory_store.update_memory(
                memory_id,
                content,
                actor_member_id=actor_member_id,
                actor_agent_id=agent_id,
                owner_member_id=actor_member_id,
            )
            return
        self.memory_store.update_memory(
            memory_id,
            content,
            actor_member_id=actor_member_id,
            actor_agent_id=agent_id,
            team_id=team_id,
        )

    def delete_memory_from_ui(
        self,
        memory_id: str,
        actor_member_id: str,
        *,
        team_id: str = DEMO_TEAM_ID,
    ) -> None:
        """Soft-delete a memory from management UI without chat transcript writes."""
        row = self._memory_row(memory_id)
        agent_id = get_agent_for_member(actor_member_id).agent_id
        if row["scope"] == "private":
            self.memory_store.delete_memory(
                memory_id,
                actor_member_id=actor_member_id,
                actor_agent_id=agent_id,
                owner_member_id=actor_member_id,
            )
            return
        self.memory_store.delete_memory(
            memory_id,
            actor_member_id=actor_member_id,
            actor_agent_id=agent_id,
            team_id=team_id,
        )

    def share_memory_to_team(self, memory_id: str, actor_member_id: str) -> str:
        """Copy an owned private memory into the team space with audit metadata."""
        row = self._memory_row(memory_id)
        if row["scope"] != "private" or row["owner_member_id"] != actor_member_id:
            raise PermissionError("only the owner can share private memory")
        return self.memory_store.create_memory(
            scope="team",
            team_id=DEMO_TEAM_ID,
            owner_member_id=None,
            content=row["content"],
            actor_member_id=actor_member_id,
            actor_agent_id=get_agent_for_member(actor_member_id).agent_id,
            metadata={"source": "ui_share", "source_memory_id": memory_id},
        )

    def list_inbox(self, member_id: str) -> list[dict[str, Any]]:
        """List inbox messages addressed to the current member."""
        rows = self.conn.execute(
            """
            select *
            from agent_messages
            where to_member_id = ?
            order by created_at desc
            """,
            (member_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def handle_inbox_message(self, member_id: str, message_id: str, session_id: str) -> RunResult:
        """Mark a target member inbox message handled and feed it to current chat."""
        session = self._owned_session(session_id, member_id)
        message = self.conn.execute(
            "select * from agent_messages where id = ?",
            (message_id,),
        ).fetchone()
        if message is None:
            raise KeyError(message_id)
        if message["to_member_id"] != member_id:
            raise PermissionError("only the target member can handle this inbox message")

        with self.conn:
            self.conn.execute(
                """
                update agent_messages
                set status = 'handled', updated_at = current_timestamp
                where id = ?
                """,
                (message_id,),
            )
        content = f"[Inbox from {message['from_agent_id']}] {message['content']}"
        return self.runtime.run_turn(
            RunRequest(
                session_id=session.id,
                team_id=session.team_id or DEMO_TEAM_ID,
                member_id=session.member_id,
                agent_id=session.agent_id or get_agent_for_member(member_id).agent_id,
                user_content=content,
            ),
        )

    def run_team_summary(self, member_id: str) -> RunResult:
        """Run or create the independent team summary agent session."""
        if member_id not in MEMBERS:
            raise KeyError(member_id)
        session = self._team_summary_session()
        runtime = self.runtime
        if not self._custom_runtime:
            runtime = AgentRuntime(
                self.config,
                self.conn,
                self.provider,
                TeamSummaryTools(self.tools),
            )
        return runtime.run_turn(
            RunRequest(
                session_id=session.id,
                team_id=DEMO_TEAM_ID,
                member_id=None,
                agent_id="team_summary_agent",
                user_content=TEAM_SUMMARY_PROMPT,
            ),
        )

    def pending_confirmation(self, session_id: str, member_id: str) -> dict[str, Any] | None:
        """Return the current pending confirmation card for an owned session."""
        self._owned_session(session_id, member_id)
        row = self.conn.execute(
            """
            select *
            from pending_tool_confirmations
            where session_id = ? and status = 'pending'
            order by created_at desc
            limit 1
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["arguments"] = item.pop("arguments_json")
        return item

    def transcript_events(self, session_id: str, member_id: str | None = None) -> list[dict[str, Any]]:
        """Return stored transcript message events for UI rendering."""
        if member_id is not None:
            self._owned_session(session_id, member_id)
        rows = self.conn.execute(
            """
            select event_json
            from transcript_events
            where session_id = ? and jsonl_written = 1
            order by seq
            """,
            (session_id,),
        ).fetchall()
        events: list[dict[str, Any]] = []
        for row in rows:
            if row["event_json"]:
                import json

                events.append(json.loads(row["event_json"]))
        return events

    def _team_summary_session(self) -> SessionRecord:
        """Return the single active team summary session, creating it if needed."""
        row = self.conn.execute(
            """
            select *
            from sessions
            where team_id = ? and member_id is null and agent_id = 'team_summary_agent'
            order by created_at asc
            limit 1
            """,
            (DEMO_TEAM_ID,),
        ).fetchone()
        if row is not None:
            return self._row_to_session(row)

        session_id = f"sess_{uuid.uuid4().hex}"
        path = str(transcript_path(self.config, session_id))
        with self.conn:
            self.conn.execute(
                """
                insert into sessions (id, team_id, member_id, agent_id, status, transcript_path)
                values (?, ?, null, 'team_summary_agent', 'active', ?)
                """,
                (session_id, DEMO_TEAM_ID, path),
            )
        return self._session_record(session_id)

    def _owned_session(self, session_id: str, member_id: str) -> SessionRecord:
        """Return a session only when it belongs to the supplied member."""
        session = self._session_record(session_id)
        # Ownership comes from persisted session metadata, not UI-supplied agent
        # fields, so callers cannot cross into another member's transcript.
        if session.member_id != member_id:
            raise PermissionError("session does not belong to member")
        if session.agent_id != get_agent_for_member(member_id).agent_id:
            raise PermissionError("session agent is not bound to member")
        return session

    def _session_record(self, session_id: str) -> SessionRecord:
        """Load a session row as a dataclass."""
        row = self.conn.execute("select * from sessions where id = ?", (session_id,)).fetchone()
        if row is None:
            raise KeyError(session_id)
        return self._row_to_session(row)

    @staticmethod
    def _row_to_session(row: sqlite3.Row) -> SessionRecord:
        """Convert a SQLite row to SessionRecord."""
        return SessionRecord(
            id=row["id"],
            team_id=row["team_id"],
            member_id=row["member_id"],
            agent_id=row["agent_id"],
            status=row["status"],
            transcript_path=row["transcript_path"],
            next_seq=row["next_seq"],
        )

    def _memory_row(self, memory_id: str) -> sqlite3.Row:
        """Return a non-deleted memory fact row."""
        row = self.conn.execute(
            "select * from memories where id = ? and is_deleted = 0",
            (memory_id,),
        ).fetchone()
        if row is None:
            raise KeyError(memory_id)
        if row["scope"] not in {"private", "team"}:
            raise PermissionError("unknown memory scope")
        return row


class TeamSummaryTools:
    """Read-only tool wrapper for the independent team summary agent."""

    def __init__(self, inner: ToolRegistry) -> None:
        """Create a wrapper around the normal tool registry."""
        self.inner = inner

    def schemas(self) -> list[dict[str, Any]]:
        """Expose only team memory read to the summary agent."""
        return [schema for schema in self.inner.schemas() if schema["function"]["name"] == "team_memory_read"]

    def execute(
        self,
        ctx,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        """Delegate only read-only team memory calls."""
        if tool_name != "team_memory_read":
            return {"status": "error", "error_type": "permission_denied", "message": "team summary can only read team memory"}
        return self.inner.execute(ctx, tool_name, arguments, confirmed=confirmed)
