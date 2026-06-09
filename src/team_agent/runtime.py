"""Deterministic ReAct runtime with serial tool execution and resume support."""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from dataclasses import dataclass
from typing import Any

from team_agent.config import AppConfig
from team_agent.prompts import agent_profile_message, build_messages
from team_agent.provider import ChatProvider
from team_agent.tools import ToolContext, ToolRegistry
from team_agent.transcript import append_event, replay_messages, transcript_path


MAX_MODEL_CALLS_PER_TURN = 5
MAX_TOOL_CALLS_PER_TURN = 8
MAX_TOOL_ERRORS_PER_TURN = 3
ACTIVE_TURN_STATUSES = {"running", "pending_confirmation"}
DEFAULT_APPROVAL_MODE = "default"
INVALID_TOOL_NAME = "invalid_tool_call"


@dataclass(frozen=True)
class RunRequest:
    """User request that starts one ReAct turn."""

    session_id: str
    team_id: str
    member_id: str | None
    agent_id: str
    user_content: str
    approval_mode: str = "default"


@dataclass(frozen=True)
class RunResult:
    """Runtime result returned to service/UI callers."""

    status: str
    session_id: str
    turn_id: str
    pending_tool_call_id: str | None = None


class AgentRuntime:
    """Run one member-bound ReAct loop over a ChatProvider and ToolRegistry."""

    def __init__(
        self,
        config: AppConfig,
        conn: sqlite3.Connection,
        provider: ChatProvider,
        tools: ToolRegistry,
    ) -> None:
        """Create a runtime bound to persistence, provider, and tools."""
        self.config = config
        self.conn = conn
        self.provider = provider
        self.tools = tools

    def run_turn(self, request: RunRequest) -> RunResult:
        """Append a user message and run the ReAct loop until completion or pause."""
        turn_id = f"turn_{uuid.uuid4().hex}"
        self._reject_active_turn(request.session_id)
        self._ensure_session(request.session_id, request.team_id, request.member_id, request.agent_id)
        self._create_turn(request.session_id, turn_id)
        self._append_checkpoint(
            request.session_id,
            turn_id,
            request.agent_id,
            "approval_mode",
            {"approval_mode": request.approval_mode},
        )
        append_event(
            self.conn,
            self.config,
            request.session_id,
            {
                "type": "message",
                "turn_id": turn_id,
                "agent_id": request.agent_id,
                "role": "user",
                "content": request.user_content,
            },
        )
        try:
            return self._continue_loop(
                session_id=request.session_id,
                turn_id=turn_id,
                team_id=request.team_id,
                member_id=request.member_id,
                agent_id=request.agent_id,
                approval_mode=request.approval_mode,
            )
        except BaseException:
            # Streamlit's stop button can abort the script with a non-Exception
            # signal while the provider call is in flight. Persist interruption
            # before re-raising so the session does not remain stuck running.
            self._append_checkpoint(request.session_id, turn_id, request.agent_id, "interrupted", {})
            self._finish_turn(request.session_id, turn_id, "interrupted", None)
            raise

    def run_turn_stream(self, request: RunRequest):
        """Stream one ReAct turn while preserving normal transcript semantics."""
        turn_id = f"turn_{uuid.uuid4().hex}"
        self._reject_active_turn(request.session_id)
        self._ensure_session(request.session_id, request.team_id, request.member_id, request.agent_id)
        self._create_turn(request.session_id, turn_id)
        self._append_checkpoint(
            request.session_id,
            turn_id,
            request.agent_id,
            "approval_mode",
            {"approval_mode": request.approval_mode},
        )
        append_event(
            self.conn,
            self.config,
            request.session_id,
            {
                "type": "message",
                "turn_id": turn_id,
                "agent_id": request.agent_id,
                "role": "user",
                "content": request.user_content,
            },
        )
        yield {"type": "user_message", "content": request.user_content, "turn_id": turn_id}
        try:
            result = yield from self._continue_loop_stream(
                session_id=request.session_id,
                turn_id=turn_id,
                team_id=request.team_id,
                member_id=request.member_id,
                agent_id=request.agent_id,
                approval_mode=request.approval_mode,
            )
            yield {"type": result.status, "result": result}
        except BaseException:
            self._append_checkpoint(request.session_id, turn_id, request.agent_id, "interrupted", {})
            self._finish_turn(request.session_id, turn_id, "interrupted", None)
            raise

    def confirm_tool(
        self,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
        executed_arguments: dict[str, Any],
    ) -> RunResult:
        """Execute a pending confirmation tool, record audit data, and resume."""
        pending = self._pending_confirmation(session_id, turn_id, tool_call_id)
        request = self._resume_request(session_id, turn_id)
        original_arguments = json.loads(pending["arguments_json"])
        tool_name = pending["tool_name"]
        approval_mode = self._approval_mode_for_turn(session_id, turn_id)
        self._mark_pending(session_id, turn_id, tool_call_id, "confirmed")
        ctx = ToolContext(
            team_id=request["team_id"],
            member_id=request["member_id"],
            agent_id=request["agent_id"],
            session_id=session_id,
            turn_id=turn_id,
            approval_mode=approval_mode,
            confirmed_tool_call_id=tool_call_id,
            executed_arguments=dict(executed_arguments),
        )
        result = self.tools.execute(ctx, tool_name, dict(executed_arguments), confirmed=True)
        result = {
            **result,
            "confirmed_by_user": True,
            "original_arguments": original_arguments,
            "executed_arguments": dict(executed_arguments),
        }
        self._increment_tool_count(turn_id)
        self._append_tool_message(session_id, turn_id, request["agent_id"], tool_call_id, tool_name, result)
        return self._continue_after_tool_result(
            session_id=session_id,
            turn_id=turn_id,
            tool_call_id=tool_call_id,
            approval_mode=approval_mode,
        )

    def cancel_tool(self, session_id: str, turn_id: str, tool_call_id: str) -> RunResult:
        """Cancel a pending confirmation tool and resume the same turn."""
        pending = self._pending_confirmation(session_id, turn_id, tool_call_id)
        request = self._resume_request(session_id, turn_id)
        original_arguments = json.loads(pending["arguments_json"])
        approval_mode = self._approval_mode_for_turn(session_id, turn_id)
        self._mark_pending(session_id, turn_id, tool_call_id, "cancelled")
        self._increment_tool_count(turn_id)
        self._append_tool_message(
            session_id,
            turn_id,
            request["agent_id"],
            tool_call_id,
            pending["tool_name"],
            {
                "status": "cancelled_by_user",
                "tool_name": pending["tool_name"],
                "original_arguments": original_arguments,
            },
        )
        return self._continue_after_tool_result(
            session_id=session_id,
            turn_id=turn_id,
            tool_call_id=tool_call_id,
            approval_mode=approval_mode,
        )

    def interrupt_turn(self, session_id: str, turn_id: str) -> RunResult:
        """Fill remaining tool results with interrupted and stop the turn."""
        request = self._resume_request(session_id, turn_id)
        result_ids = self._tool_result_ids(session_id, turn_id)
        # Interrupt must leave replay legal for the active assistant message:
        # every tool_call without a result receives an interrupted tool message.
        for tool_call in self._unresolved_tool_calls(session_id, turn_id, result_ids):
            tool_ref = self._tool_call_ref(tool_call)
            parsed = self._parse_tool_call(tool_call)
            self._append_tool_message(
                session_id,
                turn_id,
                request["agent_id"],
                tool_ref.tool_call_id,
                parsed.tool_name,
                {
                    "status": "interrupted",
                    "tool_name": parsed.tool_name,
                    "original_arguments": parsed.arguments,
                },
            )
            self._increment_tool_count(turn_id)
        self._mark_all_pending_for_turn(session_id, turn_id, "interrupted")
        self._append_checkpoint(session_id, turn_id, request["agent_id"], "interrupted", {})
        self._finish_turn(session_id, turn_id, "interrupted", None)
        return RunResult("interrupted", session_id, turn_id)

    def _continue_loop(
        self,
        *,
        session_id: str,
        turn_id: str,
        team_id: str,
        member_id: str | None,
        agent_id: str,
        approval_mode: str,
    ) -> RunResult:
        """Continue model calls until stop, confirmation, interrupt, or limits."""
        while True:
            if self._model_call_count(turn_id) >= MAX_MODEL_CALLS_PER_TURN:
                return self._error_result(session_id, turn_id, agent_id, "model_call_limit")

            messages = build_messages(
                agent_profile_message(member_id, agent_id, team_id),
                replay_messages(
                    self.config,
                    session_id,
                    include_reasoning_content=self.config.provider_replay_reasoning_content,
                ),
            )
            try:
                response = self.provider.complete(
                    model=self.config.provider_model,
                    messages=messages,
                    tools=self.tools.schemas(),
                )
            except Exception as exc:
                append_event(
                    self.conn,
                    self.config,
                    session_id,
                    {
                        "type": "provider_error",
                        "turn_id": turn_id,
                        "agent_id": agent_id,
                        "error": str(exc),
                    },
                )
                self._finish_turn(session_id, turn_id, "error", None)
                return RunResult("error", session_id, turn_id)

            self._increment_model_call_count(turn_id)
            assistant = self._append_assistant_message(session_id, turn_id, agent_id, response)
            tool_calls = assistant.get("tool_calls") if isinstance(assistant.get("tool_calls"), list) else []
            pending = self._execute_tool_calls(
                session_id=session_id,
                turn_id=turn_id,
                team_id=team_id,
                member_id=member_id,
                agent_id=agent_id,
                approval_mode=approval_mode,
                tool_calls=tool_calls,
                start_after_tool_call_id=None,
            )
            if pending is not None:
                return pending
            if not tool_calls:
                self._finish_turn(session_id, turn_id, "completed", None)
                return RunResult("completed", session_id, turn_id)

    def _continue_loop_stream(
        self,
        *,
        session_id: str,
        turn_id: str,
        team_id: str,
        member_id: str | None,
        agent_id: str,
        approval_mode: str,
    ):
        """Continue model calls while forwarding provider stream events."""
        while True:
            if self._model_call_count(turn_id) >= MAX_MODEL_CALLS_PER_TURN:
                return self._error_result(session_id, turn_id, agent_id, "model_call_limit")

            messages = build_messages(
                agent_profile_message(member_id, agent_id, team_id),
                replay_messages(
                    self.config,
                    session_id,
                    include_reasoning_content=self.config.provider_replay_reasoning_content,
                ),
            )
            final_response: dict[str, Any] | None = None
            try:
                for event in self.provider.stream_complete(
                    model=self.config.provider_model,
                    messages=messages,
                    tools=self.tools.schemas(),
                ):
                    if event.get("type") == "assistant_complete":
                        final_response = event["response"]
                    else:
                        yield event
            except Exception as exc:
                append_event(
                    self.conn,
                    self.config,
                    session_id,
                    {
                        "type": "provider_error",
                        "turn_id": turn_id,
                        "agent_id": agent_id,
                        "error": str(exc),
                    },
                )
                self._finish_turn(session_id, turn_id, "error", None)
                return RunResult("error", session_id, turn_id)

            if final_response is None:
                self._finish_turn(session_id, turn_id, "error", None)
                return RunResult("error", session_id, turn_id)

            self._increment_model_call_count(turn_id)
            assistant = self._append_assistant_message(session_id, turn_id, agent_id, final_response)
            tool_calls = assistant.get("tool_calls") if isinstance(assistant.get("tool_calls"), list) else []
            pending = self._execute_tool_calls(
                session_id=session_id,
                turn_id=turn_id,
                team_id=team_id,
                member_id=member_id,
                agent_id=agent_id,
                approval_mode=approval_mode,
                tool_calls=tool_calls,
                start_after_tool_call_id=None,
            )
            if pending is not None:
                return pending
            if not tool_calls:
                self._finish_turn(session_id, turn_id, "completed", None)
                return RunResult("completed", session_id, turn_id)

    def _continue_after_tool_result(
        self,
        *,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
        approval_mode: str,
    ) -> RunResult:
        """Continue pending assistant tool_calls before making another model call."""
        request = self._resume_request(session_id, turn_id)
        assistant = self._assistant_for_tool_call(session_id, turn_id, tool_call_id)
        tool_calls = assistant.get("tool_calls") if isinstance(assistant.get("tool_calls"), list) else []
        pending = self._execute_tool_calls(
            session_id=session_id,
            turn_id=turn_id,
            team_id=request["team_id"],
            member_id=request["member_id"],
            agent_id=request["agent_id"],
            approval_mode=approval_mode,
            tool_calls=tool_calls,
            start_after_tool_call_id=tool_call_id,
        )
        if pending is not None:
            return pending
        return self._continue_loop(
            session_id=session_id,
            turn_id=turn_id,
            team_id=request["team_id"],
            member_id=request["member_id"],
            agent_id=request["agent_id"],
            approval_mode=approval_mode,
        )

    def _execute_tool_calls(
        self,
        *,
        session_id: str,
        turn_id: str,
        team_id: str,
        member_id: str | None,
        agent_id: str,
        approval_mode: str,
        tool_calls: list[dict[str, Any]],
        start_after_tool_call_id: str | None,
    ) -> RunResult | None:
        """Execute tool calls in provider order, pausing at confirmations."""
        should_run = start_after_tool_call_id is None
        result_ids = self._tool_result_ids(session_id, turn_id)
        for tool_call in tool_calls:
            tool_ref = self._tool_call_ref(tool_call)
            if tool_ref.tool_call_id == start_after_tool_call_id:
                should_run = True
                continue
            if not should_run or tool_ref.tool_call_id in result_ids:
                continue
            if self._tool_call_count(turn_id) >= MAX_TOOL_CALLS_PER_TURN:
                self._fill_remaining_tool_results(
                    session_id,
                    turn_id,
                    agent_id,
                    tool_calls,
                    "tool_call_limit",
                    "tool call limit reached; remaining tool calls were not executed",
                )
                return self._error_result(session_id, turn_id, agent_id, "tool_call_limit")

            parsed = self._parse_tool_call(tool_call)
            if parsed.error is None:
                ctx = ToolContext(
                    team_id=team_id,
                    member_id=member_id,
                    agent_id=agent_id,
                    session_id=session_id,
                    turn_id=turn_id,
                    approval_mode=approval_mode,
                )
                result = self.tools.execute(ctx, parsed.tool_name, parsed.arguments)
            else:
                result = parsed.error
            if result.get("status") == "requires_confirmation":
                self._store_pending_confirmation(session_id, turn_id, tool_ref.tool_call_id, parsed.tool_name, parsed.arguments)
                self._finish_turn(session_id, turn_id, "pending_confirmation", tool_ref.tool_call_id)
                return RunResult("pending_confirmation", session_id, turn_id, tool_ref.tool_call_id)

            self._increment_tool_count(turn_id)
            self._append_tool_message(session_id, turn_id, agent_id, tool_ref.tool_call_id, parsed.tool_name, result)
            if result.get("status") == "error":
                self._increment_tool_error_count(turn_id)
                if self._tool_error_count(turn_id) >= MAX_TOOL_ERRORS_PER_TURN:
                    self._fill_remaining_tool_results(
                        session_id,
                        turn_id,
                        agent_id,
                        tool_calls,
                        "tool_error_limit",
                        "tool error limit reached; remaining tool calls were not executed",
                    )
                    return self._error_result(session_id, turn_id, agent_id, "tool_error_limit")
        return None

    def _ensure_session(
        self,
        session_id: str,
        team_id: str,
        member_id: str | None,
        agent_id: str,
    ) -> None:
        """Create or refresh the session metadata needed for resume."""
        path = str(transcript_path(self.config, session_id))
        with self.conn:
            self.conn.execute(
                """
                insert into sessions (id, team_id, member_id, agent_id, status, transcript_path)
                values (?, ?, ?, ?, 'active', ?)
                on conflict(id) do update set
                    team_id = excluded.team_id,
                    member_id = excluded.member_id,
                    agent_id = excluded.agent_id,
                    status = 'active',
                    transcript_path = coalesce(sessions.transcript_path, excluded.transcript_path),
                    updated_at = current_timestamp
                """,
                (session_id, team_id, member_id, agent_id, path),
            )

    def _reject_active_turn(self, session_id: str) -> None:
        """Reject a normal user message while the session has an active turn."""
        row = self.conn.execute(
            """
            select sessions.pending_turn_id, turns.status as turn_status
            from sessions
            left join turns on turns.id = sessions.pending_turn_id
            where sessions.id = ?
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            return
        if row["pending_turn_id"] and row["turn_status"] in ACTIVE_TURN_STATUSES:
            raise RuntimeError(f"session has an active turn: {row['pending_turn_id']}")

    def _create_turn(self, session_id: str, turn_id: str) -> None:
        """Insert a new running turn and mark it as current for the session."""
        with self.conn:
            self.conn.execute(
                "insert into turns (id, session_id, status) values (?, ?, 'running')",
                (turn_id, session_id),
            )
            self.conn.execute(
                """
                update sessions
                set pending_turn_id = ?, status = 'running', updated_at = current_timestamp
                where id = ?
                """,
                (turn_id, session_id),
            )

    def _finish_turn(
        self,
        session_id: str,
        turn_id: str,
        status: str,
        pending_tool_call_id: str | None,
    ) -> None:
        """Persist the current turn/session lifecycle status."""
        session_status = "active" if status == "completed" else status
        with self.conn:
            self.conn.execute(
                """
                update turns
                set status = ?,
                    pending_tool_call_id = ?,
                    updated_at = current_timestamp
                where id = ?
                """,
                (status, pending_tool_call_id, turn_id),
            )
            self.conn.execute(
                """
                update sessions
                set status = ?,
                    pending_turn_id = ?,
                    updated_at = current_timestamp
                where id = ?
                """,
                (session_status, None if status == "completed" else turn_id, session_id),
            )

    def _append_assistant_message(
        self,
        session_id: str,
        turn_id: str,
        agent_id: str,
        response: dict[str, Any],
    ) -> dict[str, Any]:
        """Append the provider assistant message with provider metadata."""
        message = dict(response["message"])
        self._normalize_message_tool_calls(message)
        message["type"] = "message"
        message["turn_id"] = turn_id
        message["agent_id"] = agent_id
        message["role"] = "assistant"
        message["model"] = response.get("model")
        message["finish_reason"] = response.get("finish_reason")
        message["usage"] = response.get("usage")
        if response.get("reasoning_content") is not None:
            message["reasoning_content"] = response["reasoning_content"]
        return append_event(self.conn, self.config, session_id, message)

    def _append_checkpoint(
        self,
        session_id: str,
        turn_id: str,
        agent_id: str,
        status: str,
        metadata: dict[str, Any],
    ) -> None:
        """Append a non-message checkpoint event for lifecycle metadata."""
        append_event(
            self.conn,
            self.config,
            session_id,
            {
                "type": "checkpoint",
                "turn_id": turn_id,
                "agent_id": agent_id,
                "status": status,
                **metadata,
            },
        )

    def _append_tool_message(
        self,
        session_id: str,
        turn_id: str,
        agent_id: str,
        tool_call_id: str,
        tool_name: str,
        result: dict[str, Any],
    ) -> None:
        """Append a Chat Completions-compatible tool result message."""
        append_event(
            self.conn,
            self.config,
            session_id,
            {
                "type": "message",
                "turn_id": turn_id,
                "agent_id": agent_id,
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": tool_name,
                "content": json.dumps(result, ensure_ascii=False, sort_keys=True),
            },
        )

    def _store_pending_confirmation(
        self,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> None:
        """Persist a confirmation card so UI/service can resume the turn."""
        with self.conn:
            self.conn.execute(
                """
                insert into pending_tool_confirmations (
                    id,
                    session_id,
                    turn_id,
                    tool_call_id,
                    tool_name,
                    arguments_json,
                    status
                )
                values (?, ?, ?, ?, ?, ?, 'pending')
                """,
                (
                    f"ptc_{uuid.uuid4().hex}",
                    session_id,
                    turn_id,
                    tool_call_id,
                    tool_name,
                    json.dumps(arguments, ensure_ascii=False, sort_keys=True),
                ),
            )

    def _pending_confirmation(self, session_id: str, turn_id: str, tool_call_id: str) -> sqlite3.Row:
        """Return a pending confirmation row or raise for invalid resume."""
        row = self.conn.execute(
            """
            select *
            from pending_tool_confirmations
            where session_id = ? and turn_id = ? and tool_call_id = ? and status = 'pending'
            order by created_at desc
            limit 1
            """,
            (session_id, turn_id, tool_call_id),
        ).fetchone()
        if row is None:
            raise KeyError(f"pending confirmation not found: {tool_call_id}")
        return row

    def _mark_pending(self, session_id: str, turn_id: str, tool_call_id: str, status: str) -> None:
        """Update one pending confirmation status in its session/turn scope."""
        with self.conn:
            self.conn.execute(
                """
                update pending_tool_confirmations
                set status = ?, updated_at = current_timestamp
                where session_id = ? and turn_id = ? and tool_call_id = ? and status = 'pending'
                """,
                (status, session_id, turn_id, tool_call_id),
            )

    def _mark_all_pending_for_turn(self, session_id: str, turn_id: str, status: str) -> None:
        """Update all pending confirmations in a turn to the supplied status."""
        with self.conn:
            self.conn.execute(
                """
                update pending_tool_confirmations
                set status = ?, updated_at = current_timestamp
                where session_id = ? and turn_id = ? and status = 'pending'
                """,
                (status, session_id, turn_id),
            )

    def _resume_request(self, session_id: str, turn_id: str) -> dict[str, Any]:
        """Return session identity metadata for a resumable turn."""
        row = self.conn.execute(
            """
            select sessions.team_id, sessions.member_id, sessions.agent_id
            from turns
            join sessions on sessions.id = turns.session_id
            where sessions.id = ? and turns.id = ?
            """,
            (session_id, turn_id),
        ).fetchone()
        if row is None:
            raise KeyError(f"turn not found: {turn_id}")
        return dict(row)

    def _message_events(self, session_id: str, turn_id: str) -> list[dict[str, Any]]:
        """Read raw jsonl message events for one turn."""
        return [
            event
            for event in self._turn_events(session_id, turn_id)
            if event.get("type") == "message"
        ]

    def _turn_events(self, session_id: str, turn_id: str) -> list[dict[str, Any]]:
        """Read raw jsonl events for one turn."""
        path = transcript_path(self.config, session_id)
        if not path.exists():
            return []
        events: list[dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("turn_id") == turn_id:
                events.append(event)
        return sorted(events, key=lambda item: item["seq"])

    def _approval_mode_for_turn(self, session_id: str, turn_id: str) -> str:
        """Return the approval mode captured when the turn started."""
        for event in reversed(self._turn_events(session_id, turn_id)):
            if event.get("type") == "checkpoint" and event.get("status") == "approval_mode":
                value = event.get("approval_mode")
                return str(value) if value else DEFAULT_APPROVAL_MODE
        return DEFAULT_APPROVAL_MODE

    def _tool_result_ids(self, session_id: str, turn_id: str) -> set[str]:
        """Return tool_call ids that already have role=tool messages."""
        return {
            event["tool_call_id"]
            for event in self._message_events(session_id, turn_id)
            if event.get("role") == "tool" and event.get("tool_call_id")
        }

    def _assistant_for_tool_call(
        self,
        session_id: str,
        turn_id: str,
        tool_call_id: str,
    ) -> dict[str, Any]:
        """Return the assistant event containing a tool call id."""
        for event in self._message_events(session_id, turn_id):
            if event.get("role") != "assistant":
                continue
            if any(self._tool_call_ref(call).tool_call_id == tool_call_id for call in event.get("tool_calls") or []):
                return event
        raise KeyError(f"assistant tool call not found: {tool_call_id}")

    def _unresolved_tool_calls(
        self,
        session_id: str,
        turn_id: str,
        result_ids: set[str],
    ) -> list[dict[str, Any]]:
        """Return tool calls in assistant order that do not yet have results."""
        unresolved: list[dict[str, Any]] = []
        for event in self._message_events(session_id, turn_id):
            if event.get("role") != "assistant":
                continue
            for tool_call in event.get("tool_calls") or []:
                if self._tool_call_ref(tool_call).tool_call_id not in result_ids:
                    unresolved.append(tool_call)
        return unresolved

    def _fill_remaining_tool_results(
        self,
        session_id: str,
        turn_id: str,
        agent_id: str,
        tool_calls: list[dict[str, Any]],
        error_type: str,
        message: str,
    ) -> None:
        """Append error results for current assistant tool_calls missing results.

        Chat Completions requires every assistant tool_call to be followed by a
        corresponding tool message before any later model call can replay it.
        """
        result_ids = self._tool_result_ids(session_id, turn_id)
        for tool_call in tool_calls:
            tool_ref = self._tool_call_ref(tool_call)
            if tool_ref.tool_call_id in result_ids:
                continue
            parsed = self._parse_tool_call(tool_call)
            self._append_tool_message(
                session_id,
                turn_id,
                agent_id,
                tool_ref.tool_call_id,
                parsed.tool_name,
                {
                    "status": "error",
                    "error_type": error_type,
                    "message": message,
                    "tool_name": parsed.tool_name,
                },
            )
            self._increment_tool_count(turn_id)
            result_ids.add(tool_ref.tool_call_id)

    def _normalize_message_tool_calls(self, message: dict[str, Any]) -> None:
        """Normalize assistant tool_calls to Chat Completions-compatible shapes."""
        tool_calls = message.get("tool_calls")
        if not isinstance(tool_calls, list):
            if tool_calls is None:
                return
            message["tool_calls"] = [
                self._invalid_tool_call(
                    1,
                    "invalid_tool_call",
                    "assistant tool_calls must be a list",
                ),
            ]
            return
        for index, tool_call in enumerate(list(tool_calls), start=1):
            if not isinstance(tool_call, dict):
                tool_call = self._invalid_tool_call(
                    index,
                    "invalid_tool_call",
                    "tool_call must be an object",
                )
                tool_calls[index - 1] = tool_call
                continue
            if not isinstance(tool_call.get("id"), str) or tool_call.get("id") == "":
                tool_call["id"] = f"invalid_tool_call_{index}_{uuid.uuid4().hex}"
            if tool_call.get("type") != "function":
                self._mark_invalid_tool_call(tool_call, "invalid_tool_call", "tool_call.type must be function")
                tool_call["type"] = "function"
            function = tool_call.get("function")
            if not isinstance(function, dict):
                function = {}
                tool_call["function"] = function
                self._mark_invalid_tool_call(tool_call, "invalid_tool_call", "tool_call.function must be an object")
            if not isinstance(function.get("name"), str) or function.get("name") == "":
                self._mark_invalid_tool_call(tool_call, "invalid_tool_call", "tool_call.function.name is required")
            raw_arguments = function.get("arguments")
            if isinstance(raw_arguments, dict):
                function["arguments"] = json.dumps(raw_arguments, ensure_ascii=False, sort_keys=True)
            elif not isinstance(raw_arguments, str) or raw_arguments == "":
                function["arguments"] = "{}"
            elif self._decode_arguments(raw_arguments) is None:
                self._mark_invalid_tool_call(
                    tool_call,
                    "invalid_arguments",
                    "tool_call.function.arguments must be a JSON object string",
                    original_tool_name=function.get("name"),
                    preserve_original_name=True,
                )

    @staticmethod
    def _invalid_tool_call(index: int, error_type: str, message: str) -> dict[str, Any]:
        """Build a legal placeholder tool call that carries internal error metadata."""
        return {
            "id": f"invalid_tool_call_{index}_{uuid.uuid4().hex}",
            "type": "function",
            "function": {
                "name": INVALID_TOOL_NAME,
                "arguments": json.dumps({"error_type": error_type, "message": message}, sort_keys=True),
            },
        }

    @staticmethod
    def _mark_invalid_tool_call(
        tool_call: dict[str, Any],
        error_type: str,
        message: str,
        *,
        original_tool_name: Any = None,
        preserve_original_name: bool = False,
    ) -> None:
        """Rewrite a malformed call into a legal placeholder function call."""
        payload: dict[str, Any] = {"__runtime_error": True, "error_type": error_type, "message": message}
        if isinstance(original_tool_name, str) and original_tool_name:
            payload["original_tool_name"] = original_tool_name
        function_name = INVALID_TOOL_NAME
        if preserve_original_name and isinstance(original_tool_name, str) and original_tool_name:
            function_name = original_tool_name
        tool_call["type"] = "function"
        tool_call["function"] = {
            "name": function_name,
            "arguments": json.dumps(payload, ensure_ascii=False, sort_keys=True),
        }

    @staticmethod
    def _tool_call_ref(tool_call: Any) -> "_ToolCallRef":
        """Return a stable tool_call id/name pair even for malformed structures."""
        if not isinstance(tool_call, dict):
            return _ToolCallRef(f"invalid_tool_call_{uuid.uuid4().hex}", "")
        tool_call_id = tool_call.get("id")
        if not isinstance(tool_call_id, str) or tool_call_id == "":
            tool_call_id = f"invalid_tool_call_{uuid.uuid4().hex}"
            tool_call["id"] = tool_call_id
        function = tool_call.get("function")
        tool_name = INVALID_TOOL_NAME
        if isinstance(function, dict) and isinstance(function.get("name"), str):
            tool_name = function["name"]
        return _ToolCallRef(tool_call_id, tool_name)

    @staticmethod
    def _parse_tool_call(tool_call: Any) -> "_ParsedToolCall":
        """Parse a tool call, returning an error payload instead of raising."""
        ref = AgentRuntime._tool_call_ref(tool_call)
        if not isinstance(tool_call, dict):
            return _ParsedToolCall(
                INVALID_TOOL_NAME,
                {},
                {"status": "error", "error_type": "invalid_tool_call", "message": "tool_call must be an object"},
            )
        function = tool_call.get("function")
        if not isinstance(function, dict):
            return _ParsedToolCall(
                INVALID_TOOL_NAME,
                {},
                {"status": "error", "error_type": "invalid_tool_call", "message": "tool_call.function must be an object"},
            )
        arguments = AgentRuntime._decode_arguments(function.get("arguments") or "{}")
        if ref.tool_name == INVALID_TOOL_NAME:
            arguments = arguments or {}
            return _ParsedToolCall(
                ref.tool_name,
                {},
                {
                    "status": "error",
                    "error_type": str(arguments.get("error_type") or "invalid_tool_call"),
                    "message": str(arguments.get("message") or "invalid tool call"),
                    "tool_name": ref.tool_name,
                },
            )
        if isinstance(arguments, dict) and arguments.get("__runtime_error") is True:
            return _ParsedToolCall(
                ref.tool_name,
                {},
                {
                    "status": "error",
                    "error_type": str(arguments.get("error_type") or "invalid_tool_call"),
                    "message": str(arguments.get("message") or "invalid tool call"),
                    "tool_name": ref.tool_name,
                },
            )
        if arguments is None:
            return _ParsedToolCall(
                ref.tool_name,
                {},
                {"status": "error", "error_type": "invalid_arguments", "message": "tool arguments must decode to an object"},
            )
        return _ParsedToolCall(ref.tool_name, arguments, None)

    @staticmethod
    def _decode_arguments(raw_arguments: Any) -> dict[str, Any] | None:
        """Decode function arguments only when they are a JSON object."""
        if isinstance(raw_arguments, dict):
            return raw_arguments
        try:
            arguments = json.loads(str(raw_arguments))
        except json.JSONDecodeError:
            return None
        if not isinstance(arguments, dict):
            return None
        return arguments

    def _error_result(
        self,
        session_id: str,
        turn_id: str,
        agent_id: str,
        error_type: str,
    ) -> RunResult:
        """Record a runtime limit/error event and finish the turn with error."""
        append_event(
            self.conn,
            self.config,
            session_id,
            {
                "type": "runtime_error",
                "turn_id": turn_id,
                "agent_id": agent_id,
                "error_type": error_type,
                "created": int(time.time()),
            },
        )
        self._finish_turn(session_id, turn_id, "error", None)
        return RunResult("error", session_id, turn_id)

    def _increment_model_call_count(self, turn_id: str) -> None:
        """Increment model call count for the turn."""
        with self.conn:
            self.conn.execute(
                "update turns set model_call_count = model_call_count + 1, updated_at = current_timestamp where id = ?",
                (turn_id,),
            )

    def _increment_tool_count(self, turn_id: str) -> None:
        """Increment tool call count for the turn."""
        with self.conn:
            self.conn.execute(
                "update turns set tool_call_count = tool_call_count + 1, updated_at = current_timestamp where id = ?",
                (turn_id,),
            )

    def _increment_tool_error_count(self, turn_id: str) -> None:
        """Increment tool error count for the turn."""
        # Task 2 schema has no dedicated tool_error_count. Store the count in
        # transcript-derived form to keep the DB migration surface unchanged.
        return None

    def _model_call_count(self, turn_id: str) -> int:
        """Return current model call count."""
        row = self.conn.execute("select model_call_count from turns where id = ?", (turn_id,)).fetchone()
        return int(row["model_call_count"]) if row is not None else 0

    def _tool_call_count(self, turn_id: str) -> int:
        """Return current tool call count."""
        row = self.conn.execute("select tool_call_count from turns where id = ?", (turn_id,)).fetchone()
        return int(row["tool_call_count"]) if row is not None else 0

    def _tool_error_count(self, turn_id: str) -> int:
        """Count error tool results from jsonl for the current turn."""
        errors = 0
        for event in self._message_events_for_all_sessions(turn_id):
            if event.get("role") != "tool":
                continue
            try:
                content = json.loads(event.get("content") or "{}")
            except json.JSONDecodeError:
                continue
            if content.get("status") == "error":
                errors += 1
        return errors

    def _message_events_for_all_sessions(self, turn_id: str) -> list[dict[str, Any]]:
        """Return raw message events for a turn using its owning session."""
        row = self.conn.execute("select session_id from turns where id = ?", (turn_id,)).fetchone()
        if row is None:
            return []
        return self._message_events(row["session_id"], turn_id)


@dataclass(frozen=True)
class _ToolCallRef:
    """Stable tool call reference used while handling malformed provider output."""

    tool_call_id: str
    tool_name: str


@dataclass(frozen=True)
class _ParsedToolCall:
    """Parsed tool call or a tool-result error payload."""

    tool_name: str
    arguments: dict[str, Any]
    error: dict[str, Any] | None
