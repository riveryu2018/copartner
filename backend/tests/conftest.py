# backend/tests/conftest.py
import pytest
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from backend.database.models import Base
from typing import Generator

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """临时测试数据库 fixture

    提供一个隔离的 SQLite 数据库用于测试，测试结束后自动清理
    """
    db_path = tmp_path / "test.db"
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()

    # Monkey patch 配置路径
    monkeypatch.setattr("backend.config.DB_PATH", db_path)
    monkeypatch.setattr("backend.config.AGENTS_DIR", agents_dir)
    monkeypatch.setattr("backend.config.DATA_DIR", tmp_path)

    # 创建测试数据库引擎
    engine = create_engine(f"sqlite:///{db_path}", echo=False)

    # 启用 SQLite 外键约束
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)

    # Monkey patch database session factory
    from backend.database import db
    TestSessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    original_session_local = db.SessionLocal
    monkeypatch.setattr(db, "SessionLocal", TestSessionLocal)

    yield

    # 清理
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

@pytest.fixture
def sample_user_data():
    """示例用户数据"""
    return {
        "id": "user_test",
        "name": "测试用户",
        "role": "测试角色"
    }

@pytest.fixture
def sample_agent_data():
    """示例 Agent 数据"""
    return {
        "id": "agent_test",
        "user_id": "user_test",
        "name": "测试 Agent"
    }

@pytest.fixture
def sample_session_data():
    """示例 Session 数据"""
    return {
        "id": "sess_test",
        "name": "测试会话",
        "type": "group"
    }
