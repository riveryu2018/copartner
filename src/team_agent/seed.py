"""Demo seed data entry points for private memory initialization."""

from __future__ import annotations

import sqlite3

from team_agent.config import AppConfig, get_agent_for_member, load_config
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore


SEED_PRIVATE_MEMORIES = {
    "alice": "Alice 是支付模块负责人。",
    "bob": "Bob 是后端负责人。",
    "carol": "Carol 是项目或测试负责人。",
}


def seed_private_memories(
    conn: sqlite3.Connection,
    *,
    team_id: str = "demo_team",
) -> list[str]:
    """Seed demo private memories once and return newly created memory ids."""
    store = MemoryStore(conn)
    created: list[str] = []
    for member_id, content in SEED_PRIVATE_MEMORIES.items():
        # Idempotency is content-based so repeated demo setup does not create
        # duplicate private memories or public team memories.
        exists = conn.execute(
            """
            select 1
            from memories
            where scope = 'private'
              and team_id = ?
              and owner_member_id = ?
              and content = ?
              and is_deleted = 0
            """,
            (team_id, member_id, content),
        ).fetchone()
        if exists is not None:
            continue

        agent_id = get_agent_for_member(member_id).agent_id
        created.append(
            store.create_memory(
                scope="private",
                team_id=team_id,
                owner_member_id=member_id,
                content=content,
                actor_member_id=member_id,
                actor_agent_id=agent_id,
                metadata={"source": "seed"},
            ),
        )
    return created


def initialize_demo(config: AppConfig) -> None:
    """Create local demo storage, initialize schema, and seed private memories.

    This entry point is intentionally idempotent so it can be run before every
    demo without duplicating the fixed role memories or writing team memory.
    """
    config.data_dir.mkdir(parents=True, exist_ok=True)
    (config.data_dir / "sessions").mkdir(parents=True, exist_ok=True)
    (config.data_dir / "workspaces").mkdir(parents=True, exist_ok=True)

    conn = connect_db(config)
    try:
        init_schema(conn)
        seed_private_memories(conn)
    finally:
        conn.close()


def main() -> None:
    """Initialize demo data from environment configuration."""
    initialize_demo(load_config())
    print("Demo data initialized.")


if __name__ == "__main__":
    main()
