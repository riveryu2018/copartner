"""Shared lightweight model types for persistence and replay."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict


MemoryScope = Literal["private", "team"]
MemoryAction = Literal["create", "update", "delete", "share"]
ConfirmationStatus = Literal["pending", "confirmed", "cancelled", "interrupted"]
AgentMessageStatus = Literal["unread", "read", "handled"]


class ChatMessage(TypedDict, total=False):
    """Chat Completions compatible replay message."""

    role: str
    content: str | None
    reasoning_content: str | None
    tool_calls: list[dict]
    tool_call_id: str
    name: str


@dataclass(frozen=True)
class SessionRecord:
    """Lightweight session row used by service/runtime layers."""

    id: str
    team_id: str | None
    member_id: str | None
    agent_id: str | None
    status: str
    transcript_path: str | None
    next_seq: int


@dataclass(frozen=True)
class MemoryRecord:
    """Current SQLite memory fact row."""

    id: str
    scope: MemoryScope
    team_id: str
    owner_member_id: str | None
    content: str
    version: int
    is_deleted: bool
    index_status: str
