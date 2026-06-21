import hashlib

from backend.database.models import Agent, Session, User

TEAM_AGENT_USER_ID = "user_team_agent"
TEAM_AGENT_USER_NAME = "Team Agent"


def team_agent_id_for_session(session_id: str) -> str:
    prefix = "team_agent_"
    candidate = f"{prefix}{session_id}"
    if len(candidate) <= 50:
        return candidate
    digest = hashlib.sha1(session_id.encode("utf-8")).hexdigest()[:8]
    return f"{prefix}{session_id[:30]}_{digest}"


def ensure_team_agent_system_user(db) -> User:
    user = db.query(User).filter_by(id=TEAM_AGENT_USER_ID).first()
    if user:
        return user

    user = User(id=TEAM_AGENT_USER_ID, name=TEAM_AGENT_USER_NAME, role="团队 Agent")
    db.add(user)
    db.flush()
    return user


def ensure_team_agent_for_session(db, session: Session) -> Agent | None:
    if session.type != "group":
        return None

    if session.team_agent_id:
        existing = db.query(Agent).filter_by(id=session.team_agent_id).first()
        if existing:
            return existing

    system_user = ensure_team_agent_system_user(db)
    agent_id = team_agent_id_for_session(session.id)
    agent = db.query(Agent).filter_by(id=agent_id).first()
    if not agent:
        agent = Agent(
            id=agent_id,
            user_id=system_user.id,
            name=f"{session.name} Team Agent",
        )
        db.add(agent)
        db.flush()

    session.team_agent_id = agent.id
    db.flush()
    return agent


def ensure_team_agents_for_group_sessions(db) -> None:
    group_sessions = db.query(Session).filter_by(type="group").all()
    for session in group_sessions:
        ensure_team_agent_for_session(db, session)
