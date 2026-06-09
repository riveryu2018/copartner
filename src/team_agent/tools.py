"""Tool schemas, confirmation policy, and execution dispatch."""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any

from team_agent.config import AGENTS, AppConfig
from team_agent.memory import MemoryStore
from team_agent.workspace import Workspace, WorkspaceError


CONFIRMED_AGENT_TARGETS = {"alice_agent", "bob_agent", "carol_agent"}
ALLOWED_APPROVAL_MODES = {"default", "trusted_workspace"}


@dataclass(frozen=True)
class ToolContext:
    """Runtime identity and approval context for a tool call."""

    team_id: str
    member_id: str | None
    agent_id: str
    session_id: str
    turn_id: str
    approval_mode: str = "default"
    confirmed_tool_call_id: str | None = None
    executed_arguments: dict[str, Any] | None = None


class ToolRegistry:
    """OpenAI-compatible tool registry with permission-enforcing executors."""

    def __init__(self, config: AppConfig, conn: sqlite3.Connection, memory_store: MemoryStore) -> None:
        """Create a registry bound to app config, SQLite, and memory store."""
        self.config = config
        self.conn = conn
        self.memory_store = memory_store

    def schemas(self) -> list[dict[str, Any]]:
        """Return OpenAI-compatible function tool schemas."""
        return [
            self._schema("private_memory_read", "Search current member private memory.", {"query": "string"}, ["query"]),
            self._schema("private_memory_write", "Write current member private memory.", {"content": "string"}, ["content"]),
            self._schema(
                "private_memory_update",
                "Update current member private memory.",
                {"memory_id": "string", "content": "string"},
                ["memory_id", "content"],
            ),
            self._schema("private_memory_delete", "Delete current member private memory.", {"memory_id": "string"}, ["memory_id"]),
            self._schema("team_memory_read", "Search current team memory.", {"query": "string"}, ["query"]),
            self._schema("team_memory_write", "Write current team memory.", {"content": "string"}, ["content"]),
            self._schema(
                "team_memory_update",
                "Update current team memory.",
                {"memory_id": "string", "content": "string"},
                ["memory_id", "content"],
            ),
            self._schema("team_memory_delete", "Delete current team memory.", {"memory_id": "string"}, ["memory_id"]),
            self._schema("read_file", "Read a UTF-8 text file from this agent workspace.", {"path": "string"}, ["path"]),
            self._schema(
                "write_file",
                "Write a UTF-8 text file in this agent workspace.",
                {"path": "string", "content": "string"},
                ["path", "content"],
            ),
            self._schema("bash", "Run a bounded bash command in this agent workspace.", {"command": "string"}, ["command"]),
            self._schema(
                "send_message_to_agent",
                "Send an inbox message to another member agent.",
                {"target_agent_id": "string", "content": "string"},
                ["target_agent_id", "content"],
            ),
        ]

    def requires_confirmation(self, tool_name: str, ctx: ToolContext) -> bool:
        """Return whether this tool call must pause for user confirmation."""
        if tool_name == "read_file":
            return False
        if tool_name in {"write_file", "bash"}:
            return ctx.approval_mode != "trusted_workspace"
        if tool_name in {"team_memory_write", "team_memory_update", "team_memory_delete"}:
            return True
        if tool_name == "private_memory_delete":
            return True
        if tool_name == "send_message_to_agent":
            return True
        if tool_name in {"private_memory_write", "private_memory_update", "private_memory_read", "team_memory_read"}:
            return False
        return False

    def execute(
        self,
        ctx: ToolContext,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        """Execute or defer a tool call with uniform result dictionaries."""
        if tool_name not in self._handlers():
            return self._error("unknown_tool", f"unknown tool: {tool_name}")
        if ctx.approval_mode not in ALLOWED_APPROVAL_MODES:
            return self._error("invalid_approval_mode", f"invalid approval_mode: {ctx.approval_mode}")
        if self.requires_confirmation(tool_name, ctx) and not confirmed:
            return {"status": "requires_confirmation", "tool_name": tool_name, "arguments": dict(arguments)}

        try:
            return self._handlers()[tool_name](ctx, dict(arguments))
        except WorkspaceError as exc:
            return self._error(exc.error_type, exc.message)
        except PermissionError as exc:
            return self._error("permission_denied", str(exc))
        except KeyError as exc:
            return self._error("not_found", str(exc))
        except ValueError as exc:
            return self._error("invalid_arguments", str(exc))
        except OSError as exc:
            return self._error("filesystem_error", str(exc))
        except sqlite3.Error as exc:
            return self._error("sqlite_error", str(exc))

    def _handlers(self) -> dict[str, Any]:
        """Return executor dispatch table keyed by tool name."""
        return {
            "private_memory_read": self._private_memory_read,
            "private_memory_write": self._private_memory_write,
            "private_memory_update": self._private_memory_update,
            "private_memory_delete": self._private_memory_delete,
            "team_memory_read": self._team_memory_read,
            "team_memory_write": self._team_memory_write,
            "team_memory_update": self._team_memory_update,
            "team_memory_delete": self._team_memory_delete,
            "read_file": self._read_file,
            "write_file": self._write_file,
            "bash": self._bash,
            "send_message_to_agent": self._send_message_to_agent,
        }

    def _private_memory_read(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Search private memory for the current context member only."""
        member_id = self._require_member(ctx)
        query = self._require_string(arguments, "query")
        return {"status": "success", "memories": self.memory_store.search_private(ctx.team_id, member_id, query)}

    def _private_memory_write(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Create private memory owned by the current context member."""
        member_id = self._require_member(ctx)
        content = self._require_string(arguments, "content")
        # The owner is derived only from ToolContext; model arguments cannot
        # switch member identity for private memory operations.
        memory_id = self.memory_store.create_memory(
            scope="private",
            team_id=ctx.team_id,
            owner_member_id=member_id,
            content=content,
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            source_session_id=ctx.session_id,
            source_turn_id=ctx.turn_id,
        )
        return {"status": "success", "memory_id": memory_id}

    def _private_memory_update(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Update private memory only when owned by the current context member."""
        member_id = self._require_member(ctx)
        self.memory_store.update_memory(
            self._require_string(arguments, "memory_id"),
            self._require_string(arguments, "content"),
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            owner_member_id=member_id,
        )
        return {"status": "success"}

    def _private_memory_delete(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Delete private memory only when owned by the current context member."""
        member_id = self._require_member(ctx)
        self.memory_store.delete_memory(
            self._require_string(arguments, "memory_id"),
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            owner_member_id=member_id,
        )
        return {"status": "success"}

    def _team_memory_read(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Search team memory for the current context team only."""
        query = self._require_string(arguments, "query")
        return {"status": "success", "memories": self.memory_store.search_team(ctx.team_id, query)}

    def _team_memory_write(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Create memory in the current context team only."""
        member_id = self._require_member(ctx)
        memory_id = self.memory_store.create_memory(
            scope="team",
            team_id=ctx.team_id,
            owner_member_id=None,
            content=self._require_string(arguments, "content"),
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            source_session_id=ctx.session_id,
            source_turn_id=ctx.turn_id,
        )
        return {"status": "success", "memory_id": memory_id}

    def _team_memory_update(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Update team memory only inside the current context team."""
        member_id = self._require_member(ctx)
        self.memory_store.update_memory(
            self._require_string(arguments, "memory_id"),
            self._require_string(arguments, "content"),
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            team_id=ctx.team_id,
        )
        return {"status": "success"}

    def _team_memory_delete(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Delete team memory only inside the current context team."""
        member_id = self._require_member(ctx)
        self.memory_store.delete_memory(
            self._require_string(arguments, "memory_id"),
            actor_member_id=member_id,
            actor_agent_id=ctx.agent_id,
            team_id=ctx.team_id,
        )
        return {"status": "success"}

    def _read_file(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Read a text file from the current agent workspace."""
        content = self._workspace(ctx).read_text(self._require_string(arguments, "path"))
        return {"status": "success", "content": content}

    def _write_file(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Write a text file in the current agent workspace."""
        self._workspace(ctx).write_text(
            self._require_string(arguments, "path"),
            self._require_string(arguments, "content"),
        )
        return {"status": "success"}

    def _bash(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a bounded bash command in the current agent workspace."""
        result = self._workspace(ctx).run_bash(
            self._require_string(arguments, "command"),
            network_allowed=self.config.bash_network_allowed,
        )
        return {"status": "success", **result}

    def _send_message_to_agent(self, ctx: ToolContext, arguments: dict[str, Any]) -> dict[str, Any]:
        """Write a confirmed message into another member agent's inbox."""
        target_agent_id = self._require_string(arguments, "target_agent_id")
        content = self._require_string(arguments, "content")
        if target_agent_id not in CONFIRMED_AGENT_TARGETS:
            raise ValueError("target_agent_id must be alice_agent, bob_agent, or carol_agent")
        target = AGENTS[target_agent_id]
        message_id = f"msg_{uuid.uuid4().hex}"
        metadata_json = json.dumps({}, ensure_ascii=False, sort_keys=True)

        # Inbox send is intentionally only a DB side effect. It does not write
        # memory or wake the target agent; later service/runtime layers decide
        # when a user handles the inbox item.
        with self.conn:
            self.conn.execute(
                """
                insert into agent_messages (
                    id,
                    team_id,
                    from_agent_id,
                    to_agent_id,
                    to_member_id,
                    content,
                    source_session_id,
                    source_turn_id,
                    metadata_json
                )
                values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,
                    ctx.team_id,
                    ctx.agent_id,
                    target_agent_id,
                    target.member_id,
                    content,
                    ctx.session_id,
                    ctx.turn_id,
                    metadata_json,
                ),
            )
        return {"status": "success", "message_id": message_id}

    def _workspace(self, ctx: ToolContext) -> Workspace:
        """Return the workspace bound to the current context agent."""
        return Workspace(self.config.data_dir, ctx.agent_id)

    @staticmethod
    def _require_member(ctx: ToolContext) -> str:
        """Return the current member id or raise for non-member agents."""
        if ctx.member_id is None:
            raise PermissionError("tool requires a member-bound agent")
        return ctx.member_id

    @staticmethod
    def _require_string(arguments: dict[str, Any], key: str) -> str:
        """Read a required string argument with consistent validation."""
        value = arguments.get(key)
        if not isinstance(value, str) or value == "":
            raise ValueError(f"{key} must be a non-empty string")
        return value

    @staticmethod
    def _error(error_type: str, message: str) -> dict[str, Any]:
        """Build a stable error result for ReAct tool feedback."""
        return {"status": "error", "error_type": error_type, "message": message}

    @staticmethod
    def _schema(name: str, description: str, properties: dict[str, str], required: list[str]) -> dict[str, Any]:
        """Build a compact Chat Completions function tool schema."""
        return {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        key: {"type": value}
                        for key, value in properties.items()
                    },
                    "required": required,
                    "additionalProperties": False,
                },
            },
        }
