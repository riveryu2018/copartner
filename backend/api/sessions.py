# backend/api/sessions.py
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid
import json

from backend.database.db import get_db
from backend.database.models import Session, SessionMember, Message, User, Agent, SessionEvent, DiscussionOutcome
from backend.database.team_agent import ensure_team_agent_for_session
from backend.config import AGENTS_DIR

router = APIRouter()


# ========== Pydantic 模型 ==========

class SessionMemberResponse(BaseModel):
    user_id: str
    agent_id: str
    user_name: str
    agent_name: str
    joined: str

    model_config = {"from_attributes": True}


class SessionListResponse(BaseModel):
    id: str
    name: str
    type: str
    team_agent_id: Optional[str] = None
    created: str

    model_config = {"from_attributes": True}


class SessionDetailResponse(BaseModel):
    id: str
    name: str
    type: str
    team_agent_id: Optional[str] = None
    created: str
    members: List[SessionMemberResponse]

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: int
    session_id: str
    turn_id: str
    author_type: str
    author_id: str
    content: str
    created: str

    model_config = {"from_attributes": True}


class SessionEventResponse(BaseModel):
    id: int
    session_id: str
    session_seq: int
    event_type: str
    payload: Dict[str, Any]
    created: str


class DiscussionOutcomeResponse(BaseModel):
    id: int
    session_id: str
    content: str
    updated_by_agent_id: str
    updated: str


class WorkspaceFilesResponse(BaseModel):
    files: List[str]


class CreateSessionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    type: str = Field(..., pattern="^(personal|group)$")
    member_ids: List[str] = Field(..., min_length=1)


class CreateSessionResponse(BaseModel):
    id: str
    name: str
    type: str
    team_agent_id: Optional[str] = None
    created: str

    model_config = {"from_attributes": True}


# ========== API 端点 ==========

@router.get("/sessions", response_model=List[SessionListResponse])
def list_sessions(
    user_id: Optional[str] = Query(None),
    type: Optional[str] = Query(None, pattern="^(personal|group)$")
):
    """获取session列表

    Args:
        user_id: 可选，过滤指定用户参与的sessions
        type: 可选，过滤指定类型的sessions (personal/group)
    """
    with get_db() as db:
        query = db.query(Session)

        # 按用户过滤
        if user_id:
            query = query.join(SessionMember).filter(SessionMember.user_id == user_id)

        # 按类型过滤
        if type:
            query = query.filter(Session.type == type)

        sessions = query.order_by(Session.created.desc()).all()

        return [
            SessionListResponse(
                id=s.id,
                name=s.name,
                type=s.type,
                team_agent_id=s.team_agent_id,
                created=s.created.isoformat()
            )
            for s in sessions
        ]


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session_detail(session_id: str):
    """获取session详情，包含成员列表"""
    with get_db() as db:
        session = db.query(Session).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # 获取成员信息
        members = (
            db.query(SessionMember, User, Agent)
            .join(User, SessionMember.user_id == User.id)
            .join(Agent, SessionMember.agent_id == Agent.id)
            .filter(SessionMember.session_id == session_id)
            .all()
        )

        member_list = [
            SessionMemberResponse(
                user_id=member.SessionMember.user_id,
                agent_id=member.SessionMember.agent_id,
                user_name=member.User.name,
                agent_name=member.Agent.name,
                joined=member.SessionMember.joined.isoformat()
            )
            for member in members
        ]

        return SessionDetailResponse(
            id=session.id,
            name=session.name,
            type=session.type,
            team_agent_id=session.team_agent_id,
            created=session.created.isoformat(),
            members=member_list
        )


@router.get("/sessions/{session_id}/messages", response_model=List[MessageResponse])
def get_session_messages(
    session_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0)
):
    """获取session的消息历史

    Args:
        session_id: Session ID
        limit: 返回的最大消息数量（默认50，最大200）
        offset: 跳过的消息数量（用于分页）
    """
    with get_db() as db:
        # 验证session存在
        session = db.query(Session).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # 获取消息
        messages = (
            db.query(Message)
            .filter_by(session_id=session_id)
            .order_by(Message.created.asc())
            .limit(limit)
            .offset(offset)
            .all()
        )

        return [
            MessageResponse(
                id=m.id,
                session_id=m.session_id,
                turn_id=m.turn_id,
                author_type=m.author_type,
                author_id=m.author_id,
                content=m.content,
                created=m.created.isoformat()
            )
            for m in messages
        ]


@router.get("/sessions/{session_id}/events", response_model=List[SessionEventResponse])
def get_session_events(session_id: str, after_seq: int = Query(0, ge=0)):
    """获取指定 session_seq 之后的持久化 session events。"""
    with get_db() as db:
        session = db.query(Session).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        events = (
            db.query(SessionEvent)
            .filter(SessionEvent.session_id == session_id, SessionEvent.session_seq > after_seq)
            .order_by(SessionEvent.session_seq.asc())
            .all()
        )

        return [
            SessionEventResponse(
                id=e.id,
                session_id=e.session_id,
                session_seq=e.session_seq,
                event_type=e.event_type,
                payload=json.loads(e.payload),
                created=e.created.isoformat(),
            )
            for e in events
        ]


@router.get("/sessions/{session_id}/outcome", response_model=Optional[DiscussionOutcomeResponse])
def get_discussion_outcome(session_id: str):
    """获取群组共享 Discussion Outcome 最新版本。"""
    with get_db() as db:
        session = db.query(Session).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        outcome = db.query(DiscussionOutcome).filter_by(session_id=session_id).first()
        if not outcome:
            return None

        return DiscussionOutcomeResponse(
            id=outcome.id,
            session_id=outcome.session_id,
            content=outcome.content,
            updated_by_agent_id=outcome.updated_by_agent_id,
            updated=outcome.updated.isoformat(),
        )


@router.get("/agents/{agent_id}/workspace/files", response_model=WorkspaceFilesResponse)
def get_agent_workspace_files(agent_id: str):
    """列出 Agent workspace 顶层文件名，不返回文件内容。"""
    with get_db() as db:
        agent = db.query(Agent).filter_by(id=agent_id).first()
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

    workspace = AGENTS_DIR / agent_id / "workspace"
    if not workspace.exists():
        return WorkspaceFilesResponse(files=[])

    files = sorted(path.name for path in workspace.iterdir() if path.is_file())
    return WorkspaceFilesResponse(files=files)


@router.post("/sessions", response_model=CreateSessionResponse, status_code=201)
def create_session(request: CreateSessionRequest):
    """创建新的session

    Args:
        request: 包含name、type和member_ids的请求体
    """
    with get_db() as db:
        # 验证所有成员的user_id存在
        users = db.query(User).filter(User.id.in_(request.member_ids)).all()
        if len(users) != len(request.member_ids):
            raise HTTPException(status_code=400, detail="Some user IDs not found")

        # 创建session
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        session = Session(
            id=session_id,
            name=request.name,
            type=request.type,
            created=datetime.utcnow()
        )
        db.add(session)
        db.flush()
        if request.type == "group":
            ensure_team_agent_for_session(db, session)
        db.commit()

        # 添加成员
        for user_id in request.member_ids:
            # 获取用户的agent
            agent = db.query(Agent).filter_by(user_id=user_id).first()
            if agent:
                member = SessionMember(
                    session_id=session_id,
                    user_id=user_id,
                    agent_id=agent.id
                )
                db.add(member)

        db.commit()

        return CreateSessionResponse(
            id=session.id,
            name=session.name,
            type=session.type,
            team_agent_id=session.team_agent_id,
            created=session.created.isoformat()
        )


@router.get("/sessions/{session_id}/members", response_model=List[SessionMemberResponse])
def get_session_members(session_id: str):
    """获取session的成员列表"""
    with get_db() as db:
        # 验证session存在
        session = db.query(Session).filter_by(id=session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # 获取成员
        members = (
            db.query(SessionMember, User, Agent)
            .join(User, SessionMember.user_id == User.id)
            .join(Agent, SessionMember.agent_id == Agent.id)
            .filter(SessionMember.session_id == session_id)
            .all()
        )

        return [
            SessionMemberResponse(
                user_id=member.SessionMember.user_id,
                agent_id=member.SessionMember.agent_id,
                user_name=member.User.name,
                agent_name=member.Agent.name,
                joined=member.SessionMember.joined.isoformat()
            )
            for member in members
        ]
