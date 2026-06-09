"""Application configuration and fixed MVP demo identities."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class MemberProfile:
    """Fixed demo member identity bound to one assistant agent."""

    member_id: str
    display_name: str
    role: str
    agent_id: str


@dataclass(frozen=True)
class AgentProfile:
    """Agent identity metadata used by runtime and service layers."""

    agent_id: str
    agent_type: str
    member_id: str | None


@dataclass(frozen=True)
class AppConfig:
    """Runtime configuration loaded from environment variables."""

    data_dir: Path = Path("data")
    provider_base_url: str = "http://localhost:8000/v1"
    provider_api_key: str = "replace-me"
    provider_model: str = "deepseek-reasoner"
    provider_replay_reasoning_content: bool = True
    provider_send_parallel_tool_calls: bool = False
    bash_network_allowed: bool = True


MEMBERS = {
    "alice": MemberProfile("alice", "Alice", "支付模块负责人", "alice_agent"),
    "bob": MemberProfile("bob", "Bob", "后端负责人", "bob_agent"),
    "carol": MemberProfile("carol", "Carol", "项目或测试负责人", "carol_agent"),
}

AGENTS = {
    "alice_agent": AgentProfile("alice_agent", "openclaw/hermes-agent", "alice"),
    "bob_agent": AgentProfile("bob_agent", "openclaw/hermes-agent", "bob"),
    "carol_agent": AgentProfile("carol_agent", "openclaw/hermes-agent", "carol"),
    "team_summary_agent": AgentProfile(
        "team_summary_agent",
        "openclaw/hermes-agent",
        None,
    ),
}


def _env_bool(name: str, default: bool) -> bool:
    """Read a boolean environment variable with common truthy values."""
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config() -> AppConfig:
    """Load environment variables and return the application config."""
    load_dotenv()
    return AppConfig(
        data_dir=Path(os.getenv("TEAM_AGENT_DATA_DIR", "data")),
        provider_base_url=os.getenv(
            "OPENAI_COMPAT_BASE_URL",
            "http://localhost:8000/v1",
        ),
        provider_api_key=os.getenv("OPENAI_COMPAT_API_KEY", "replace-me"),
        provider_model=os.getenv("OPENAI_COMPAT_MODEL", "deepseek-reasoner"),
        provider_replay_reasoning_content=_env_bool(
            "PROVIDER_REPLAY_REASONING_CONTENT",
            True,
        ),
        provider_send_parallel_tool_calls=_env_bool(
            "PROVIDER_SEND_PARALLEL_TOOL_CALLS",
            False,
        ),
        bash_network_allowed=_env_bool("BASH_NETWORK_ALLOWED", True),
    )


def get_member(member_id: str) -> MemberProfile:
    """Return a fixed demo member profile by id."""
    return MEMBERS[member_id]


def get_agent_for_member(member_id: str) -> AgentProfile:
    """Return the assistant agent profile bound to a fixed demo member."""
    member = get_member(member_id)
    return AGENTS[member.agent_id]
