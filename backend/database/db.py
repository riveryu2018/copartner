# backend/database/db.py
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from backend.config import DB_PATH
from backend.database.models import Base

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)

# 启用 SQLite 外键约束
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db():
    """初始化数据库表"""
    Base.metadata.create_all(bind=engine)

@contextmanager
def get_db():
    """获取数据库 session 的上下文管理器"""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def get_db_session():
    """获取数据库 session 用于 FastAPI Depends"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_next_session_seq(db, session_id: str) -> int:
    """获取下一个 session_seq

    Args:
        db: 数据库 session
        session_id: Session ID

    Returns:
        下一个 session_seq（从 1 开始）
    """
    from sqlalchemy import func
    from backend.database.models import SessionEvent

    max_seq = db.query(func.max(SessionEvent.session_seq)).filter(
        SessionEvent.session_id == session_id
    ).scalar()

    return (max_seq or 0) + 1
