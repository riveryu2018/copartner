"""Prompt construction helpers for member-bound ReAct agents."""

from __future__ import annotations

from typing import Any

from team_agent.config import AGENTS, MEMBERS


def base_system_prompt() -> str:
    """Return the shared system prompt for all MVP ReAct agents."""
    return (
        "You are openclaw/hermes-agent, a general team collaboration assistant. "
        "You are bound to the currently logged-in member and may act only for that member. "
        "When you need identity details, preferences, historical commitments, or project context, "
        "actively call private_memory_read before relying on memory. "
        "Before answering team status, call team_memory_read; team status must come only from the team space, "
        "and when no shared records exist say that the team space has no relevant record. "
        "Do not use tool arguments to specify, impersonate, or switch to another member. "
        "Private memory tools operate only on the current member; team memory tools operate only on the current team. "
        "Team memory writes, updates, deletes, agent-to-agent messages, workspace writes/bash in default mode, "
        "and private memory deletes require user confirmation and will pause execution. "
        "When tools have side effects or depend on each other, prefer one tool call at a time; "
        "the runtime executes tool calls serially and never in parallel. "
        "Do not treat long-term memory as already present in the prompt; read it with tools when needed."
    )


def agent_profile_message(member_id: str | None, agent_id: str, team_id: str) -> dict[str, str]:
    """Build a fixed identity/profile message without injecting long-term memory."""
    agent = AGENTS.get(agent_id)
    member = MEMBERS.get(member_id) if member_id is not None else None
    lines = [
        f"team_id: {team_id}",
        f"agent_id: {agent_id}",
        f"agent_type: {agent.agent_type if agent else 'openclaw/hermes-agent'}",
    ]
    if member is None:
        lines.append("member_id: none")
        lines.append("profile: team summary agent")
    else:
        lines.append(f"member_id: {member.member_id}")
        lines.append(f"display_name: {member.display_name}")
        lines.append(f"profile: {member.role}")
    return {"role": "system", "content": "\n".join(lines)}


def build_messages(
    profile_message: dict[str, Any],
    replayed_messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Construct Chat Completions messages with shared system and fixed profile."""
    return [
        {"role": "system", "content": base_system_prompt()},
        dict(profile_message),
        *[dict(message) for message in replayed_messages],
    ]
