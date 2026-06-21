# backend/database/models.py
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Index, Text, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    role = Column(String(100))
    created = Column(DateTime, default=datetime.utcnow)

class Agent(Base):
    """Agent 模型"""
    __tablename__ = "agents"

    id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    created = Column(DateTime, default=datetime.utcnow)

class Session(Base):
    """Session 模型"""
    __tablename__ = "sessions"

    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    type = Column(String(20), nullable=False)  # personal / group
    team_agent_id = Column(String(50), ForeignKey("agents.id"), nullable=True)
    created = Column(DateTime, default=datetime.utcnow)

class SessionMember(Base):
    """Session 成员关系"""
    __tablename__ = "session_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), ForeignKey("sessions.id"), nullable=False)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False)
    agent_id = Column(String(50), ForeignKey("agents.id"), nullable=False)
    joined = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_session_members", "session_id", "user_id"),
    )

class Message(Base):
    """消息模型"""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), ForeignKey("sessions.id"), nullable=False)
    turn_id = Column(String(50), nullable=False)
    author_type = Column(String(20), nullable=False)  # human / agent
    author_id = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_messages_session", "session_id", "created"),
    )

class SessionEvent(Base):
    """Session 事件模型"""
    __tablename__ = "session_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), ForeignKey("sessions.id"), nullable=False)
    session_seq = Column(Integer, nullable=False)
    event_type = Column(String(50), nullable=False)
    payload = Column(Text, nullable=False)
    created = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_session_events", "session_id", "session_seq"),
    )

class DiscussionOutcome(Base):
    """讨论结论模型"""
    __tablename__ = "discussion_outcomes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(50), ForeignKey("sessions.id"), nullable=False, unique=True)
    content = Column(Text, nullable=False)
    updated_by_agent_id = Column(String(50), ForeignKey("agents.id"), nullable=False)
    updated = Column(DateTime, default=datetime.utcnow)
