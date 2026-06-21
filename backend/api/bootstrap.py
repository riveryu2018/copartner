# backend/api/bootstrap.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession
from backend.database.db import get_db_session
from backend.database import User, Agent, Session, SessionMember
from pydantic import BaseModel, ConfigDict
from typing import List, Dict

router = APIRouter()

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: str | None

class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    name: str

class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    type: str
    team_agent_id: str | None = None

class SessionMemberResponse(BaseModel):
    user_id: str
    agent_id: str

class BootstrapResponse(BaseModel):
    users: List[UserResponse]
    agents: List[AgentResponse]
    sessions: List[SessionResponse]
    session_members: Dict[str, List[SessionMemberResponse]]
    default_session_id: str

@router.get("/bootstrap", response_model=BootstrapResponse)
async def get_bootstrap(db: DBSession = Depends(get_db_session)):
    """获取前端初始化所需的所有数据

    Returns:
        - users: 所有用户列表
        - agents: 所有 Agent 列表
        - sessions: 所有 Session 列表
        - session_members: Session 成员关系（按 session_id 分组）
        - default_session_id: 默认打开的 session（思维碰撞）
    """
    # 查询所有用户
    users = db.query(User).filter(User.id != "user_team_agent").all()

    # 查询所有 Agent
    agents = db.query(Agent).all()

    # 查询所有 Session
    sessions = db.query(Session).all()

    # 查询 Session 成员关系并按 session_id 分组
    members = db.query(SessionMember).all()
    session_members_dict = {}
    for member in members:
        if member.session_id not in session_members_dict:
            session_members_dict[member.session_id] = []
        session_members_dict[member.session_id].append(
            SessionMemberResponse(user_id=member.user_id, agent_id=member.agent_id)
        )

    # 默认 session：优先"思维碰撞"，否则第一个群组 session，否则第一个 session
    default_session_id = "sess_brainstorm"
    if not any(s.id == default_session_id for s in sessions):
        group_sessions = [s for s in sessions if s.type == "group"]
        if group_sessions:
            default_session_id = group_sessions[0].id
        elif sessions:
            default_session_id = sessions[0].id
        else:
            default_session_id = ""

    return BootstrapResponse(
        users=[UserResponse.model_validate(u) for u in users],
        agents=[AgentResponse.model_validate(a) for a in agents],
        sessions=[SessionResponse.model_validate(s) for s in sessions],
        session_members=session_members_dict,
        default_session_id=default_session_id
    )
