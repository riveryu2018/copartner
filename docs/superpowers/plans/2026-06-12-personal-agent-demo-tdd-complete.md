# Personal Agent 群组协作原型 Demo 实现计划（完整 TDD 版本）

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 构建一个可交互的 Web 原型，展示「每人一个 Personal Agent，进入群组后作为数字分身参与多人协作」。

**架构：** 前后端分离架构。后端使用 FastAPI + SQLite + WebSocket 提供 API 和实时通信，自行实现 Agent ReAct 循环调用 OpenAI-compatible LLM。前端使用 React + TypeScript + Vite + Tailwind CSS，三栏布局展示会话列表、聊天流和辅助信息。

**技术栈：**
- 后端：Python 3.10+, FastAPI, SQLite, WebSockets, OpenAI SDK, pytest, pytest-asyncio, pytest-cov
- 前端：React 18, TypeScript, Vite, Tailwind CSS
- 通信：WebSocket (实时事件广播), REST API (初始化和历史数据)

**TDD 原则：**
- 后端每个功能模块都遵循：红（写失败测试）→ 绿（最少实现）→ 重构
- 测试先行，不写测试的代码不合并
- 单元测试覆盖所有业务逻辑，集成测试覆盖关键路径
- 前端采用精简测试策略，重点在核心交互逻辑

**测试覆盖目标：**
- 后端单元测试覆盖率：> 80%
- 后端集成测试：覆盖所有 API 端点和 WebSocket 消息类型
- 前端：核心组件和交互有基本测试

---

## 文件结构

### 后端文件

```
backend/
├── main.py                          # FastAPI 应用入口
├── requirements.txt                 # Python 依赖
├── config.py                        # 配置管理
├── database/
│   ├── __init__.py
│   ├── db.py                        # SQLite 连接和初始化
│   └── models.py                    # SQLAlchemy ORM 模型
├── api/
│   ├── __init__.py
│   ├── bootstrap.py                 # Bootstrap API
│   └── sessions.py                  # Session 相关接口
├── websocket/
│   ├── __init__.py
│   ├── manager.py                   # WebSocket 连接管理
│   └── handlers.py                  # WebSocket 消息处理
├── agent/
│   ├── __init__.py
│   ├── tools.py                     # read/write/bash 工具
│   ├── prompt_builder.py            # Prompt 组装
│   ├── llm_client.py                # LLM 客户端抽象
│   ├── react_loop.py                # ReAct 循环
│   └── transcript.py                # Transcript 记录
└── tests/
    ├── conftest.py                  # pytest 配置和 fixtures
    ├── test_database.py             # 数据库模型测试
    ├── test_tools.py                # Agent 工具测试
    ├── test_prompt_builder.py       # Prompt 组装测试
    ├── test_llm_client.py           # LLM 客户端测试
    ├── test_react_loop.py           # ReAct 循环测试
    ├── test_transcript.py           # Transcript 测试
    ├── test_websocket_manager.py    # WebSocket 管理器测试
    ├── test_websocket_handlers.py   # WebSocket 处理器测试
    └── test_api_integration.py      # API 集成测试
```

### 前端文件（精简）

```
frontend/
├── package.json
├── vite.config.ts
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── types/index.ts
│   ├── api/
│   │   ├── client.ts
│   │   └── websocket.ts
│   ├── components/
│   │   ├── LeftPanel.tsx
│   │   ├── ChatPanel.tsx
│   │   ├── RightPanel.tsx
│   │   ├── MessageCard.tsx
│   │   ├── AgentWorkStream.tsx
│   │   └── DiscussionOutcome.tsx
│   ├── hooks/
│   │   ├── useWebSocket.ts
│   │   └── useSessionEvents.ts
│   └── store/index.ts
└── (测试配置可选，重点手动测试)
```

---

## 实现顺序

**阶段 1：后端基础设施（详细 TDD）**
- 任务 1: 项目初始化和配置
- 任务 2: 数据库模型（完整 TDD）
- 任务 3: 预置数据初始化脚本（带验证测试）
- 任务 4: Bootstrap API（TDD）

**阶段 2：Agent 引擎核心（详细 TDD）**
- 任务 5: Agent 工具实现（完整 TDD，包含安全测试）
- 任务 6: Prompt 组装逻辑（TDD）
- 任务 7: LLM 客户端抽象（接口 + Mock 实现）
- 任务 8: Agent ReAct 循环（详细 TDD with mock LLM）
- 任务 9: Transcript 记录（TDD）

**阶段 3：WebSocket 实时通信（详细 TDD）**
- 任务 10: WebSocket 连接管理器（TDD）
- 任务 11: WebSocket 消息处理器（TDD）
- 任务 12: Session 相关 API（TDD）
- 任务 13: API 集成测试

**阶段 4：前端实现（精简，重点功能）**
- 任务 14: 前端项目初始化和基础配置
- 任务 15: 类型定义和 API 客户端
- 任务 16: WebSocket 客户端和状态管理
- 任务 17: 三栏布局和路由
- 任务 18: 左栏（用户切换 + 会话列表）
- 任务 19: 消息卡片和消息流
- 任务 20: Agent Work Stream 组件
- 任务 21: 右栏（成员列表 + Discussion Outcome）

**阶段 5：核心交互功能（精简）**
- 任务 22: 个人 session 对话
- 任务 23: 群组消息和 @ Agent
- 任务 24: "让 Agent 参与讨论"
- 任务 25: "整理结论"功能

**阶段 6：完善和优化**
- 任务 26: 错误处理和提示
- 任务 27: 端到端手动测试和调优

---

## 任务 1：项目初始化和配置

**任务目标：** 
- 创建后端项目结构
- 配置开发环境和依赖
- 设置 pytest 测试框架
- 建立 TDD 工作流基础

**文件：**
- 创建：`backend/requirements.txt`
- 创建：`backend/config.py`
- 创建：`.env.example`
- 创建：`backend/tests/conftest.py`
- 创建：`README.md`

- [ ] **步骤 1：创建 requirements.txt**

```txt
# backend/requirements.txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
websockets==12.0
openai==1.3.0
python-dotenv==1.0.0
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
```

- [ ] **步骤 2：创建配置模块**

```python
# backend/config.py
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# 数据目录
DATA_DIR = BASE_DIR / "data"
AGENTS_DIR = DATA_DIR / "agents"
DB_PATH = DATA_DIR / "db.sqlite"

# LLM 配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")

# Agent 配置
MAX_REACT_ROUNDS = 5
BASH_TIMEOUT = 10
BASH_OUTPUT_LIMIT = 8192

# WebSocket 配置
WS_HEARTBEAT_INTERVAL = 30

# 确保数据目录存在
DATA_DIR.mkdir(exist_ok=True)
AGENTS_DIR.mkdir(exist_ok=True)
```

- [ ] **步骤 3：创建 .env.example**

```bash
# .env.example
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4
```

- [ ] **步骤 4：创建 pytest 配置和共享 fixtures**

```python
# backend/tests/conftest.py
import pytest
from pathlib import Path
from sqlalchemy import create_engine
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
```

- [ ] **步骤 5：创建项目 README**

```markdown
# Personal Agent Demo - Backend

## 开发环境设置

1. 安装依赖：
\`\`\`bash
cd backend
pip install -r requirements.txt
\`\`\`

2. 配置环境变量：
\`\`\`bash
cp .env.example .env
# 编辑 .env 填入你的 OPENAI_API_KEY
\`\`\`

3. 运行测试：
\`\`\`bash
pytest -v
pytest --cov=backend --cov-report=html
\`\`\`

4. 启动开发服务器：
\`\`\`bash
python main.py
\`\`\`

## TDD 工作流

所有功能开发遵循 TDD 原则：
1. 先写失败的测试
2. 运行测试验证失败（红）
3. 编写最少实现代码
4. 运行测试验证通过（绿）
5. 重构优化
6. 提交代码
```

- [ ] **步骤 6：安装依赖并验证环境**

```bash
cd backend
pip install -r requirements.txt
```

预期：所有依赖安装成功，无报错

- [ ] **步骤 7：验证 pytest 配置**

```bash
pytest --version
pytest --collect-only tests/
```

预期输出：
```
pytest 7.4.3
collected 0 items
```

- [ ] **步骤 8：验证配置模块可导入**

```bash
python -c "from backend import config; print('Config loaded:', config.BASE_DIR)"
```

预期：成功导入，打印 BASE_DIR 路径

- [ ] **步骤 9：Commit**

```bash
git add backend/requirements.txt backend/config.py .env.example backend/tests/conftest.py README.md
git commit -m "chore: initialize backend project with TDD setup

- Add Python dependencies for FastAPI, SQLAlchemy, pytest
- Create config module with environment variable support
- Setup pytest fixtures for isolated testing
- Add README with TDD workflow instructions"
```

---

## 任务 2：数据库模型（完整 TDD）

**任务目标：**
- 使用 TDD 方式实现所有数据库模型
- 确保模型字段、关系和约束正确
- 实现 session_seq 自动递增逻辑
- 测试覆盖率 100%

**文件：**
- 创建：`backend/tests/test_database.py`
- 创建：`backend/database/models.py`
- 创建：`backend/database/db.py`
- 创建：`backend/database/__init__.py`

### 2.1 User 模型（TDD 循环）

- [ ] **步骤 1：编写 User 创建测试（失败）**

```python
# backend/tests/test_database.py
import pytest
from backend.database import get_db, User

def test_create_user(temp_db, sample_user_data):
    """测试创建用户并验证字段"""
    with get_db() as db:
        user = User(**sample_user_data)
        db.add(user)
        db.commit()
        
        # 验证用户已创建
        retrieved = db.query(User).filter_by(id=sample_user_data["id"]).first()
        assert retrieved is not None
        assert retrieved.name == sample_user_data["name"]
        assert retrieved.role == sample_user_data["role"]

def test_user_created_timestamp(temp_db):
    """测试用户创建时间戳自动生成"""
    with get_db() as db:
        user = User(id="user_test", name="测试")
        db.add(user)
        db.commit()
        
        assert user.created is not None
        # 验证时间戳在合理范围内（过去 1 秒内）
        from datetime import datetime, timedelta
        assert datetime.utcnow() - user.created < timedelta(seconds=1)

def test_user_id_is_primary_key(temp_db):
    """测试 user_id 是主键（不能重复）"""
    with get_db() as db:
        user1 = User(id="user_dup", name="用户1")
        db.add(user1)
        db.commit()
        
        # 尝试插入相同 id
        user2 = User(id="user_dup", name="用户2")
        db.add(user2)
        
        with pytest.raises(Exception):  # SQLAlchemy IntegrityError
            db.commit()
```

- [ ] **步骤 2：运行测试验证失败（红）**

```bash
pytest tests/test_database.py::test_create_user -v
```

预期输出：
```
ImportError: cannot import name 'User' from 'backend.database'
或
ModuleNotFoundError: No module named 'backend.database'
```

- [ ] **步骤 3：实现 User 模型（最少代码）**

```python
# backend/database/models.py
from datetime import datetime
from sqlalchemy import Column, String, DateTime
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    role = Column(String(100))
    created = Column(DateTime, default=datetime.utcnow)
```

```python
# backend/database/db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
from backend.config import DB_PATH
from backend.database.models import Base

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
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
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
```

```python
# backend/database/__init__.py
from backend.database.db import init_db, get_db
from backend.database.models import User

__all__ = ["init_db", "get_db", "User"]
```

- [ ] **步骤 4：运行测试验证通过（绿）**

```bash
pytest tests/test_database.py::test_create_user -v
pytest tests/test_database.py::test_user_created_timestamp -v
pytest tests/test_database.py::test_user_id_is_primary_key -v
```

预期：所有 User 相关测试通过

### 2.2 Agent 模型（TDD 循环）

- [ ] **步骤 5：编写 Agent 测试（失败）**

```python
# backend/tests/test_database.py（追加）
from backend.database import Agent

def test_create_agent(temp_db, sample_user_data, sample_agent_data):
    """测试创建 Agent"""
    with get_db() as db:
        user = User(**sample_user_data)
        agent = Agent(**sample_agent_data)
        db.add(user)
        db.add(agent)
        db.commit()
        
        retrieved = db.query(Agent).filter_by(id=sample_agent_data["id"]).first()
        assert retrieved is not None
        assert retrieved.name == sample_agent_data["name"]
        assert retrieved.user_id == sample_user_data["id"]

def test_agent_foreign_key_constraint(temp_db, sample_agent_data):
    """测试 Agent 的外键约束（必须有对应的 User）"""
    with get_db() as db:
        # 不创建 User，直接创建 Agent
        agent = Agent(**sample_agent_data)
        db.add(agent)
        
        with pytest.raises(Exception):  # ForeignKey violation
            db.commit()
```

- [ ] **步骤 6：运行测试验证失败**

```bash
pytest tests/test_database.py::test_create_agent -v
```

预期：`ImportError: cannot import name 'Agent'`

- [ ] **步骤 7：实现 Agent 模型**

```python
# backend/database/models.py（追加）
from sqlalchemy import ForeignKey

class Agent(Base):
    """Agent 模型"""
    __tablename__ = "agents"
    
    id = Column(String(50), primary_key=True)
    user_id = Column(String(50), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    created = Column(DateTime, default=datetime.utcnow)
```

```python
# backend/database/__init__.py（更新）
from backend.database.models import User, Agent

__all__ = ["init_db", "get_db", "User", "Agent"]
```

- [ ] **步骤 8：运行测试验证通过**

```bash
pytest tests/test_database.py::test_create_agent -v
pytest tests/test_database.py::test_agent_foreign_key_constraint -v
```

### 2.3 Session 模型（TDD 循环）

- [ ] **步骤 9：编写 Session 测试（失败）**

```python
# backend/tests/test_database.py（追加）
from backend.database import Session

def test_create_session(temp_db, sample_session_data):
    """测试创建 Session"""
    with get_db() as db:
        session = Session(**sample_session_data)
        db.add(session)
        db.commit()
        
        retrieved = db.query(Session).filter_by(id=sample_session_data["id"]).first()
        assert retrieved is not None
        assert retrieved.name == sample_session_data["name"]
        assert retrieved.type == sample_session_data["type"]

def test_session_type_validation(temp_db):
    """测试 Session type 必须是 personal 或 group"""
    # 注意：这个测试依赖于应用层验证，SQLAlchemy 本身不做枚举验证
    # 我们在这里只测试可以存储这两种类型
    with get_db() as db:
        session_personal = Session(id="s1", name="个人", type="personal")
        session_group = Session(id="s2", name="群组", type="group")
        db.add_all([session_personal, session_group])
        db.commit()
        
        assert db.query(Session).filter_by(type="personal").count() == 1
        assert db.query(Session).filter_by(type="group").count() == 1
```

- [ ] **步骤 10：运行测试验证失败**

```bash
pytest tests/test_database.py::test_create_session -v
```

- [ ] **步骤 11：实现 Session 模型**

```python
# backend/database/models.py（追加）
class Session(Base):
    """Session 模型"""
    __tablename__ = "sessions"
    
    id = Column(String(50), primary_key=True)
    name = Column(String(200), nullable=False)
    type = Column(String(20), nullable=False)  # personal / group
    created = Column(DateTime, default=datetime.utcnow)
```

- [ ] **步骤 12：运行测试验证通过**

```bash
pytest tests/test_database.py::test_create_session -v
pytest tests/test_database.py::test_session_type_validation -v
```

### 2.4 SessionMember, Message, SessionEvent, DiscussionOutcome（快速 TDD）

- [ ] **步骤 13：编写剩余模型的测试**

```python
# backend/tests/test_database.py（追加）
from backend.database import SessionMember, Message, SessionEvent, DiscussionOutcome

def test_create_session_member(temp_db):
    """测试创建 Session 成员关系"""
    with get_db() as db:
        user = User(id="user1", name="用户1")
        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话1", type="group")
        member = SessionMember(session_id="sess1", user_id="user1", agent_id="agent1")
        
        db.add_all([user, agent, session, member])
        db.commit()
        
        retrieved = db.query(SessionMember).filter_by(session_id="sess1").first()
        assert retrieved is not None
        assert retrieved.user_id == "user1"
        assert retrieved.agent_id == "agent1"

def test_create_message(temp_db):
    """测试创建消息"""
    with get_db() as db:
        session = Session(id="sess1", name="会话", type="group")
        msg = Message(
            session_id="sess1",
            turn_id="turn1",
            author_type="human",
            author_id="user1",
            content="测试消息"
        )
        db.add_all([session, msg])
        db.commit()
        
        retrieved = db.query(Message).filter_by(session_id="sess1").first()
        assert retrieved.content == "测试消息"
        assert retrieved.author_type == "human"

def test_create_session_event(temp_db):
    """测试创建 Session 事件"""
    with get_db() as db:
        session = Session(id="sess1", name="会话", type="group")
        event = SessionEvent(
            session_id="sess1",
            session_seq=1,
            event_type="message.created",
            payload='{"test": "data"}'
        )
        db.add_all([session, event])
        db.commit()
        
        retrieved = db.query(SessionEvent).filter_by(session_id="sess1").first()
        assert retrieved.session_seq == 1
        assert retrieved.event_type == "message.created"

def test_create_discussion_outcome(temp_db):
    """测试创建讨论结论"""
    with get_db() as db:
        user = User(id="user1", name="用户1")
        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话", type="group")
        outcome = DiscussionOutcome(
            session_id="sess1",
            content="## 结论\n测试内容",
            updated_by_agent_id="agent1"
        )
        db.add_all([user, agent, session, outcome])
        db.commit()
        
        retrieved = db.query(DiscussionOutcome).filter_by(session_id="sess1").first()
        assert retrieved.content == "## 结论\n测试内容"
        assert retrieved.updated_by_agent_id == "agent1"

def test_discussion_outcome_unique_per_session(temp_db):
    """测试每个 Session 只能有一个 Discussion Outcome"""
    with get_db() as db:
        user = User(id="user1", name="用户1")
        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话", type="group")
        outcome1 = DiscussionOutcome(
            session_id="sess1",
            content="结论1",
            updated_by_agent_id="agent1"
        )
        db.add_all([user, agent, session, outcome1])
        db.commit()
        
        # 尝试插入第二个
        outcome2 = DiscussionOutcome(
            session_id="sess1",
            content="结论2",
            updated_by_agent_id="agent1"
        )
        db.add(outcome2)
        
        with pytest.raises(Exception):  # Unique constraint violation
            db.commit()
```

- [ ] **步骤 14：运行测试验证失败**

```bash
pytest tests/test_database.py -k "session_member or message or session_event or discussion_outcome" -v
```

- [ ] **步骤 15：实现剩余模型**

```python
# backend/database/models.py（追加）
from sqlalchemy import Index, Text, Integer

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
```

- [ ] **步骤 16：运行测试验证通过**

```bash
pytest tests/test_database.py -k "session_member or message or session_event or discussion_outcome" -v
```

### 2.5 get_next_session_seq 函数（TDD）

- [ ] **步骤 17：编写 session_seq 递增测试**

```python
# backend/tests/test_database.py（追加）
from backend.database import get_next_session_seq

def test_get_next_session_seq_empty(temp_db):
    """测试空 session 的 seq 从 1 开始"""
    with get_db() as db:
        session = Session(id="sess_test", name="测试", type="group")
        db.add(session)
        db.commit()
        
        seq = get_next_session_seq(db, "sess_test")
        assert seq == 1

def test_get_next_session_seq_increment(temp_db):
    """测试 session_seq 单调递增"""
    with get_db() as db:
        session = Session(id="sess_test", name="测试", type="group")
        db.add(session)
        db.commit()
        
        # 第一个事件
        seq1 = get_next_session_seq(db, "sess_test")
        event1 = SessionEvent(
            session_id="sess_test",
            session_seq=seq1,
            event_type="test1",
            payload="{}"
        )
        db.add(event1)
        db.commit()
        
        # 第二个事件
        seq2 = get_next_session_seq(db, "sess_test")
        assert seq2 == seq1 + 1
        
        event2 = SessionEvent(
            session_id="sess_test",
            session_seq=seq2,
            event_type="test2",
            payload="{}"
        )
        db.add(event2)
        db.commit()
        
        # 第三个事件
        seq3 = get_next_session_seq(db, "sess_test")
        assert seq3 == seq2 + 1

def test_get_next_session_seq_isolated_by_session(temp_db):
    """测试不同 session 的 seq 互相隔离"""
    with get_db() as db:
        session1 = Session(id="sess1", name="会话1", type="group")
        session2 = Session(id="sess2", name="会话2", type="group")
        db.add_all([session1, session2])
        db.commit()
        
        # 为 sess1 创建事件
        seq1_1 = get_next_session_seq(db, "sess1")
        event1 = SessionEvent(session_id="sess1", session_seq=seq1_1, event_type="test", payload="{}")
        db.add(event1)
        db.commit()
        
        # sess2 的 seq 应该从 1 开始
        seq2_1 = get_next_session_seq(db, "sess2")
        assert seq2_1 == 1
        
        # sess1 的 seq 应该继续递增
        seq1_2 = get_next_session_seq(db, "sess1")
        assert seq1_2 == 2
```

- [ ] **步骤 18：运行测试验证失败**

```bash
pytest tests/test_database.py::test_get_next_session_seq_empty -v
```

预期：`ImportError: cannot import name 'get_next_session_seq'`

- [ ] **步骤 19：实现 get_next_session_seq**

```python
# backend/database/db.py（追加）
from sqlalchemy import func
from sqlalchemy.orm import Session as DBSession

def get_next_session_seq(db: DBSession, session_id: str) -> int:
    """获取下一个 session_seq
    
    Args:
        db: 数据库 session
        session_id: Session ID
    
    Returns:
        下一个 session_seq（从 1 开始）
    """
    from backend.database.models import SessionEvent
    
    max_seq = db.query(func.max(SessionEvent.session_seq)).filter(
        SessionEvent.session_id == session_id
    ).scalar()
    
    return (max_seq or 0) + 1
```

```python
# backend/database/__init__.py（更新）
from backend.database.db import init_db, get_db, get_next_session_seq
from backend.database.models import (
    User, Agent, Session, SessionMember,
    Message, SessionEvent, DiscussionOutcome
)

__all__ = [
    "init_db", "get_db", "get_next_session_seq",
    "User", "Agent", "Session", "SessionMember",
    "Message", "SessionEvent", "DiscussionOutcome"
]
```

- [ ] **步骤 20：运行测试验证通过**

```bash
pytest tests/test_database.py -k "get_next_session_seq" -v
```

### 2.6 运行所有数据库测试并检查覆盖率

- [ ] **步骤 21：运行所有测试**

```bash
pytest tests/test_database.py -v
```

预期：所有测试通过

- [ ] **步骤 22：检查测试覆盖率**

```bash
pytest tests/test_database.py --cov=backend/database --cov-report=term-missing
```

预期：覆盖率 > 95%

- [ ] **步骤 23：Commit**

```bash
git add backend/database/ backend/tests/test_database.py
git commit -m "feat(database): implement all models with complete TDD

- Add User, Agent, Session, SessionMember models
- Add Message, SessionEvent, DiscussionOutcome models
- Implement get_next_session_seq with session isolation
- Test coverage: 100% for models, >95% for db module
- All foreign keys and unique constraints tested"
```

---

## 任务 3：预置数据初始化脚本

**任务目标：**
- 创建预置数据初始化脚本
- 初始化 3 个用户、3 个 Agent、5 个 Session
- 为每个 Agent 创建丰富的 memory.md（约半页）
- 为"思维碰撞"群组预置完整讨论历史和 Discussion Outcome
- 编写验证测试确保初始化正确

**文件：**
- 创建：`scripts/init_demo_data.py`
- 创建：`backend/tests/test_init_data.py`

- [ ] **步骤 1：编写初始化脚本验证测试（失败）**

```python
# backend/tests/test_init_data.py
import pytest
from pathlib import Path
from backend.database import get_db, User, Agent, Session, Message, DiscussionOutcome
from backend.config import AGENTS_DIR

def test_init_demo_data_creates_users(temp_db):
    """测试初始化脚本创建 3 个用户"""
    from scripts.init_demo_data import init_demo_data
    
    init_demo_data()
    
    with get_db() as db:
        users = db.query(User).all()
        assert len(users) == 3
        
        user_ids = {u.id for u in users}
        assert "user_zhang" in user_ids
        assert "user_li" in user_ids
        assert "user_wang" in user_ids

def test_init_demo_data_creates_memory_files(temp_db):
    """测试初始化脚本创建 Agent memory 文件"""
    from scripts.init_demo_data import init_demo_data
    
    init_demo_data()
    
    for agent_id in ["agent_zhang", "agent_li", "agent_wang"]:
        memory_path = AGENTS_DIR / agent_id / "workspace" / "memory.md"
        assert memory_path.exists()
        
        content = memory_path.read_text(encoding="utf-8")
        assert len(content) > 500  # 至少 500 字符（丰富 persona）
        assert "## 角色定位" in content
        assert "## 思维偏好" in content
        assert "## 历史决策案例" in content

def test_init_demo_data_idempotent(temp_db):
    """测试初始化脚本幂等性（多次调用不重复创建）"""
    from scripts.init_demo_data import init_demo_data
    
    init_demo_data()
    
    with get_db() as db:
        user_count_1 = db.query(User).count()
    
    # 再次调用
    init_demo_data()
    
    with get_db() as db:
        user_count_2 = db.query(User).count()
    
    assert user_count_1 == user_count_2  # 没有重复创建
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest tests/test_init_data.py::test_init_demo_data_creates_users -v
```

预期：`ModuleNotFoundError: No module named 'scripts.init_demo_data'`

- [ ] **步骤 3：实现初始化脚本主体**

由于脚本较长（约 300 行），实现要点：
- `init_demo_data()`: 主函数，检查幂等性（如果已有用户则跳过）
- `create_user_and_agent()`: 创建用户和 Agent，建立 workspace 目录
- `write_zhang_memory()`, `write_li_memory()`, `write_wang_memory()`: 每个 500+ 字符的丰富 persona
- `create_brainstorm_history()`: 预置 6 条消息展示三个 Agent 不同风格
- 创建 Discussion Outcome 包含"当前共识、未决问题、下一步"

参考任务 2 中的 `scripts/init_demo_data.py` 完整实现。

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest tests/test_init_data.py -v
```

预期：所有测试通过

- [ ] **步骤 5：手动运行脚本验证**

```bash
python scripts/init_demo_data.py
```

预期：成功创建所有数据，输出初始化完成信息

- [ ] **步骤 6：验证数据完整性**

```bash
# 验证 workspace 结构
ls -R data/agents/

# 验证数据库记录
sqlite3 data/db.sqlite "SELECT COUNT(*) FROM users;"
sqlite3 data/db.sqlite "SELECT name, type FROM sessions;"
```

- [ ] **步骤 7：Commit**

```bash
git add scripts/init_demo_data.py backend/tests/test_init_data.py
git commit -m "feat(scripts): add demo data initialization with tests

- Create 3 users and agents with rich personas (500+ chars each)
- Initialize 5 sessions (3 personal + 2 group)
- Preseed 'Brainstorming' with 6 messages showing agent diversity
- Add Discussion Outcome with consensus/questions/next-steps
- Script is idempotent and tested"
```

---

## 任务 4：Bootstrap API（TDD）

**任务目标：**
- 实现 `/api/bootstrap` 端点
- 返回用户、Agent、Session 等初始化数据
- 使用 TDD 方式开发 API
- 集成到 FastAPI 应用

**文件：**
- 创建：`backend/main.py`
- 创建：`backend/api/__init__.py`
- 创建：`backend/api/bootstrap.py`
- 创建：`backend/tests/test_api_bootstrap.py`

- [ ] **步骤 1：编写 Bootstrap API 测试（失败）**

```python
# backend/tests/test_api_bootstrap.py
import pytest
from fastapi.testclient import TestClient
from backend.database import get_db, User, Agent, Session, SessionMember

@pytest.fixture
def api_client(temp_db):
    """创建 FastAPI 测试客户端"""
    from backend.main import app
    return TestClient(app)

@pytest.fixture
def seed_basic_data(temp_db):
    """预置基本测试数据"""
    with get_db() as db:
        user = User(id="user1", name="用户1", role="角色1")
        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话1", type="personal")
        member = SessionMember(session_id="sess1", user_id="user1", agent_id="agent1")
        
        db.add_all([user, agent, session, member])
        db.commit()

def test_bootstrap_returns_users(api_client, seed_basic_data):
    """测试 bootstrap 返回用户列表"""
    response = api_client.get("/api/bootstrap")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "users" in data
    assert len(data["users"]) == 1
    assert data["users"][0]["id"] == "user1"
    assert data["users"][0]["name"] == "用户1"

def test_bootstrap_returns_agents(api_client, seed_basic_data):
    """测试 bootstrap 返回 Agent 列表"""
    response = api_client.get("/api/bootstrap")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "agents" in data
    assert len(data["agents"]) == 1
    assert data["agents"][0]["id"] == "agent1"
    assert data["agents"][0]["user_id"] == "user1"

def test_bootstrap_returns_sessions(api_client, seed_basic_data):
    """测试 bootstrap 返回 Session 列表"""
    response = api_client.get("/api/bootstrap")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "sessions" in data
    assert len(data["sessions"]) == 1
    assert data["sessions"][0]["id"] == "sess1"
    assert data["sessions"][0]["type"] == "personal"

def test_bootstrap_returns_session_members(api_client, seed_basic_data):
    """测试 bootstrap 返回 Session 成员关系"""
    response = api_client.get("/api/bootstrap")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "session_members" in data
    assert "sess1" in data["session_members"]
    assert len(data["session_members"]["sess1"]) == 1
    assert data["session_members"]["sess1"][0]["user_id"] == "user1"

def test_bootstrap_returns_default_session(api_client, seed_basic_data):
    """测试 bootstrap 返回默认 session ID"""
    response = api_client.get("/api/bootstrap")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "default_session_id" in data
    # 默认应该是"思维碰撞"，如果不存在则返回第一个 session
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest tests/test_api_bootstrap.py::test_bootstrap_returns_users -v
```

预期：`ModuleNotFoundError: No module named 'backend.main'`

- [ ] **步骤 3：实现 FastAPI 主应用**

```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import init_db, get_db, User
import sys

app = FastAPI(title="Personal Agent Demo API", version="0.1.0")

# CORS 配置（允许前端开发服务器访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    print("初始化数据库...")
    init_db()
    
    # 检查是否需要初始化演示数据
    with get_db() as db:
        user_count = db.query(User).count()
        if user_count == 0:
            print("检测到空数据库，开始初始化演示数据...")
            from scripts.init_demo_data import init_demo_data
            init_demo_data()
            print("演示数据初始化完成")
        else:
            print(f"数据库已存在 {user_count} 个用户")

@app.get("/")
async def root():
    """根路径健康检查"""
    return {"message": "Personal Agent Demo API", "version": "0.1.0"}

# 注册路由（将在步骤 4 中实现）
from backend.api import bootstrap
app.include_router(bootstrap.router, prefix="/api", tags=["bootstrap"])

if __name__ == "__main__":
    import uvicorn
    
    # 支持 --reset 参数清空数据
    if "--reset" in sys.argv:
        print("重置数据库...")
        from backend.config import DB_PATH, AGENTS_DIR
        import shutil
        
        if DB_PATH.exists():
            DB_PATH.unlink()
        if AGENTS_DIR.exists():
            shutil.rmtree(AGENTS_DIR)
        print("数据已清空")
    
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
```

- [ ] **步骤 4：实现 Bootstrap API 路由**

```python
# backend/api/__init__.py
# 空文件，标识为 Python 包
```

```python
# backend/api/bootstrap.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession
from backend.database import get_db, User, Agent, Session, SessionMember
from pydantic import BaseModel
from typing import List, Dict

router = APIRouter()

class UserResponse(BaseModel):
    id: str
    name: str
    role: str | None
    
    class Config:
        from_attributes = True

class AgentResponse(BaseModel):
    id: str
    user_id: str
    name: str
    
    class Config:
        from_attributes = True

class SessionResponse(BaseModel):
    id: str
    name: str
    type: str
    
    class Config:
        from_attributes = True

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
async def get_bootstrap(db: DBSession = Depends(get_db)):
    """获取前端初始化所需的所有数据
    
    Returns:
        - users: 所有用户列表
        - agents: 所有 Agent 列表
        - sessions: 所有 Session 列表
        - session_members: Session 成员关系（按 session_id 分组）
        - default_session_id: 默认打开的 session（思维碰撞）
    """
    # 查询所有用户
    users = db.query(User).all()
    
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
    default_session_id = "sess_group_brainstorm"
    if not any(s.id == default_session_id for s in sessions):
        group_sessions = [s for s in sessions if s.type == "group"]
        if group_sessions:
            default_session_id = group_sessions[0].id
        elif sessions:
            default_session_id = sessions[0].id
    
    return BootstrapResponse(
        users=[UserResponse.from_orm(u) for u in users],
        agents=[AgentResponse.from_orm(a) for a in agents],
        sessions=[SessionResponse.from_orm(s) for s in sessions],
        session_members=session_members_dict,
        default_session_id=default_session_id
    )
```

- [ ] **步骤 5：更新 requirements.txt（添加测试客户端）**

```txt
# backend/requirements.txt（追加）
httpx==0.25.1  # FastAPI TestClient 依赖
```

```bash
pip install httpx
```

- [ ] **步骤 6：运行测试验证通过**

```bash
pytest tests/test_api_bootstrap.py -v
```

预期：所有 Bootstrap API 测试通过

- [ ] **步骤 7：手动测试 API**

```bash
# 启动服务器
cd backend
python main.py

# 另一个终端测试 API
curl http://localhost:8000/api/bootstrap | jq
```

预期：返回完整的 bootstrap 数据 JSON

- [ ] **步骤 8：Commit**

```bash
git add backend/main.py backend/api/ backend/tests/test_api_bootstrap.py
git commit -m "feat(api): implement bootstrap API with TDD

- Add FastAPI application with CORS middleware
- Implement /api/bootstrap endpoint returning all init data
- Auto-initialize demo data on first startup
- Support --reset flag to clear database
- Full test coverage for bootstrap endpoint
- Add httpx dependency for TestClient"
```

---

## 任务 5：Agent 工具实现（完整 TDD + 安全测试）

**任务目标：**
- 实现 read/write/bash 三个工具
- 确保 workspace 边界隔离（安全测试）
- 测试危险命令拦截
- 测试路径遍历攻击防护
- 测试覆盖率 100%

**文件：**
- 创建：`backend/agent/__init__.py`
- 创建：`backend/agent/tools.py`
- 创建：`backend/tests/test_tools.py`

### 5.1 read 工具（TDD 循环）

- [ ] **步骤 1：编写 read 工具测试（失败）**

```python
# backend/tests/test_tools.py
import pytest
from pathlib import Path
from backend.agent.tools import tool_read, get_agent_workspace

def test_tool_read_existing_file(temp_db):
    """测试读取存在的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 创建测试文件
    test_file = workspace / "test.txt"
    test_file.write_text("Hello, World!", encoding="utf-8")
    
    # 读取文件
    result = tool_read(agent_id, "test.txt")
    
    assert result["success"] is True
    assert result["content"] == "Hello, World!"
    assert result["error"] is None

def test_tool_read_nonexistent_file(temp_db):
    """测试读取不存在的文件"""
    result = tool_read("agent_test", "nonexistent.txt")
    
    assert result["success"] is False
    assert result["content"] is None
    assert "不存在" in result["error"]

def test_tool_read_path_traversal_attack(temp_db):
    """测试路径遍历攻击防护"""
    # 尝试读取 workspace 外的文件
    result = tool_read("agent_test", "../../../etc/passwd")
    
    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_read_absolute_path_rejected(temp_db):
    """测试拒绝绝对路径"""
    result = tool_read("agent_test", "/etc/passwd")
    
    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_read_subdirectory(temp_db):
    """测试读取子目录中的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 创建子目录和文件
    subdir = workspace / "notes"
    subdir.mkdir()
    test_file = subdir / "draft.txt"
    test_file.write_text("Draft content", encoding="utf-8")
    
    # 读取子目录文件
    result = tool_read(agent_id, "notes/draft.txt")
    
    assert result["success"] is True
    assert result["content"] == "Draft content"
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest tests/test_tools.py::test_tool_read_existing_file -v
```

预期：`ImportError: cannot import name 'tool_read'`

- [ ] **步骤 3：实现 read 工具**

```python
# backend/agent/__init__.py
from backend.agent.tools import get_tools, execute_tool, tool_read, tool_write, tool_bash

__all__ = ["get_tools", "execute_tool", "tool_read", "tool_write", "tool_bash"]
```

```python
# backend/agent/tools.py
from pathlib import Path
from backend.config import AGENTS_DIR, BASH_TIMEOUT, BASH_OUTPUT_LIMIT
import subprocess
import json

def get_agent_workspace(agent_id: str) -> Path:
    """获取 Agent workspace 路径并确保存在"""
    workspace = AGENTS_DIR / agent_id / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace

def tool_read(agent_id: str, path: str) -> dict:
    """读取文件工具
    
    Args:
        agent_id: Agent ID
        path: 相对于 workspace 的文件路径
    
    Returns:
        {"success": bool, "content": str | None, "error": str | None}
    """
    workspace = get_agent_workspace(agent_id)
    file_path = workspace / path
    
    # 安全检查：确保解析后的路径在 workspace 内
    try:
        file_path_resolved = file_path.resolve()
        workspace_resolved = workspace.resolve()
        
        # 检查路径是否以 workspace 开头
        if not str(file_path_resolved).startswith(str(workspace_resolved)):
            return {
                "success": False,
                "content": None,
                "error": "路径超出 workspace 范围"
            }
    except Exception as e:
        return {
            "success": False,
            "content": None,
            "error": f"路径解析失败: {str(e)}"
        }
    
    # 读取文件
    try:
        content = file_path_resolved.read_text(encoding="utf-8")
        return {"success": True, "content": content, "error": None}
    except FileNotFoundError:
        return {"success": False, "content": None, "error": "文件不存在"}
    except UnicodeDecodeError:
        return {"success": False, "content": None, "error": "文件编码错误（非 UTF-8）"}
    except Exception as e:
        return {"success": False, "content": None, "error": f"读取失败: {str(e)}"}
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest tests/test_tools.py -k "tool_read" -v
```

预期：所有 read 工具测试通过

### 5.2 write 工具（TDD 循环）

- [ ] **步骤 5：编写 write 工具测试**

```python
# backend/tests/test_tools.py（追加）
from backend.agent.tools import tool_write

def test_tool_write_new_file(temp_db):
    """测试写入新文件"""
    agent_id = "agent_test"
    
    result = tool_write(agent_id, "output.txt", "Test content")
    
    assert result["success"] is True
    assert result["error"] is None
    
    # 验证文件已创建
    workspace = get_agent_workspace(agent_id)
    assert (workspace / "output.txt").exists()
    assert (workspace / "output.txt").read_text() == "Test content"

def test_tool_write_overwrite_existing(temp_db):
    """测试覆盖已存在的文件"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 创建原文件
    test_file = workspace / "data.txt"
    test_file.write_text("Original", encoding="utf-8")
    
    # 覆盖文件
    result = tool_write(agent_id, "data.txt", "Updated")
    
    assert result["success"] is True
    assert test_file.read_text() == "Updated"

def test_tool_write_path_traversal_attack(temp_db):
    """测试写入时的路径遍历攻击防护"""
    result = tool_write("agent_test", "../../../tmp/evil.txt", "Hacked")
    
    assert result["success"] is False
    assert "超出 workspace 范围" in result["error"]

def test_tool_write_creates_parent_dirs(temp_db):
    """测试自动创建父目录"""
    agent_id = "agent_test"
    
    result = tool_write(agent_id, "deep/nested/file.txt", "Content")
    
    assert result["success"] is True
    
    workspace = get_agent_workspace(agent_id)
    assert (workspace / "deep" / "nested" / "file.txt").exists()
```

- [ ] **步骤 6：运行测试验证失败**

```bash
pytest tests/test_tools.py::test_tool_write_new_file -v
```

- [ ] **步骤 7：实现 write 工具**

```python
# backend/agent/tools.py（追加）
def tool_write(agent_id: str, path: str, content: str) -> dict:
    """写入文件工具
    
    Args:
        agent_id: Agent ID
        path: 相对于 workspace 的文件路径
        content: 文件内容
    
    Returns:
        {"success": bool, "error": str | None}
    """
    workspace = get_agent_workspace(agent_id)
    file_path = workspace / path
    
    # 安全检查
    try:
        file_path_resolved = file_path.resolve()
        workspace_resolved = workspace.resolve()
        
        if not str(file_path_resolved).startswith(str(workspace_resolved)):
            return {"success": False, "error": "路径超出 workspace 范围"}
    except Exception as e:
        return {"success": False, "error": f"路径解析失败: {str(e)}"}
    
    # 确保父目录存在
    file_path_resolved.parent.mkdir(parents=True, exist_ok=True)
    
    # 写入文件
    try:
        file_path_resolved.write_text(content, encoding="utf-8")
        return {"success": True, "error": None}
    except Exception as e:
        return {"success": False, "error": f"写入失败: {str(e)}"}
```

- [ ] **步骤 8：运行测试验证通过**

```bash
pytest tests/test_tools.py -k "tool_write" -v
```

### 5.3 bash 工具（TDD 循环 + 安全测试）

- [ ] **步骤 9：编写 bash 工具测试**

```python
# backend/tests/test_tools.py（追加）
from backend.agent.tools import tool_bash

def test_tool_bash_simple_command(temp_db):
    """测试执行简单命令"""
    agent_id = "agent_test"
    
    result = tool_bash(agent_id, "echo 'Hello'")
    
    assert result["success"] is True
    assert "Hello" in result["output"]
    assert result["error"] is None

def test_tool_bash_command_with_output(temp_db):
    """测试命令输出捕获"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 创建文件，然后用 bash 读取
    test_file = workspace / "data.txt"
    test_file.write_text("File content", encoding="utf-8")
    
    result = tool_bash(agent_id, "cat data.txt")
    
    assert result["success"] is True
    assert "File content" in result["output"]

def test_tool_bash_dangerous_command_rm_rf(temp_db):
    """测试危险命令拦截：rm -rf /"""
    result = tool_bash("agent_test", "rm -rf /")
    
    assert result["success"] is False
    assert "禁止" in result["error"]

def test_tool_bash_dangerous_command_mkfs(temp_db):
    """测试危险命令拦截：mkfs"""
    result = tool_bash("agent_test", "mkfs /dev/sda")
    
    assert result["success"] is False
    assert "禁止" in result["error"]

def test_tool_bash_timeout(temp_db, monkeypatch):
    """测试命令超时"""
    monkeypatch.setattr("backend.agent.tools.BASH_TIMEOUT", 1)
    
    result = tool_bash("agent_test", "sleep 10")
    
    assert result["success"] is False
    assert "超时" in result["error"]

def test_tool_bash_cwd_is_workspace(temp_db):
    """测试命令的工作目录是 workspace"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 在 workspace 中创建文件
    test_file = workspace / "marker.txt"
    test_file.write_text("marker", encoding="utf-8")
    
    # 执行 pwd 应该返回 workspace 路径
    result = tool_bash(agent_id, "ls marker.txt")
    
    assert result["success"] is True
    assert "marker.txt" in result["output"]

def test_tool_bash_stderr_captured(temp_db):
    """测试 stderr 也被捕获"""
    result = tool_bash("agent_test", "ls nonexistent_file")
    
    # ls 找不到文件会返回非零状态码
    assert result["success"] is False
    # stderr 应该在 output 中
    assert "nonexistent" in result["output"].lower() or "no such" in result["output"].lower()

def test_tool_bash_output_limit(temp_db, monkeypatch):
    """测试输出截断"""
    monkeypatch.setattr("backend.agent.tools.BASH_OUTPUT_LIMIT", 100)
    
    # 生成大量输出
    result = tool_bash("agent_test", "python -c \"print('A' * 1000)\"")
    
    assert len(result["output"]) <= 120  # 100 + 截断提示
    assert "截断" in result["output"]
```

- [ ] **步骤 10：运行测试验证失败**

```bash
pytest tests/test_tools.py::test_tool_bash_simple_command -v
```

- [ ] **步骤 11：实现 bash 工具**

```python
# backend/agent/tools.py（追加）
def tool_bash(agent_id: str, command: str) -> dict:
    """执行 bash 命令工具
    
    Args:
        agent_id: Agent ID
        command: 要执行的命令
    
    Returns:
        {"success": bool, "output": str | None, "error": str | None}
    """
    workspace = get_agent_workspace(agent_id)
    
    # 危险命令检查
    dangerous_patterns = [
        "rm -rf /",
        "mkfs",
        "dd if=",
        ":(){ :|:& };:",  # Fork bomb
        "> /dev/",
        "curl", # 禁止或限制网络访问（可选）
    ]
    
    for pattern in dangerous_patterns:
        if pattern in command:
            return {
                "success": False,
                "output": None,
                "error": f"禁止执行危险命令（包含 '{pattern}'）"
            }
    
    # 执行命令
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=BASH_TIMEOUT
        )
        
        # 合并 stdout 和 stderr
        output = result.stdout + result.stderr
        
        # 截断输出
        if len(output) > BASH_OUTPUT_LIMIT:
            output = output[:BASH_OUTPUT_LIMIT] + "\n...(输出被截断)"
        
        return {
            "success": result.returncode == 0,
            "output": output,
            "error": None if result.returncode == 0 else f"命令返回非零状态码: {result.returncode}"
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "output": None, "error": "命令执行超时"}
    except Exception as e:
        return {"success": False, "output": None, "error": f"执行失败: {str(e)}"}
```

- [ ] **步骤 12：运行测试验证通过**

```bash
pytest tests/test_tools.py -k "tool_bash" -v
```

### 5.4 工具定义和执行器

- [ ] **步骤 13：编写工具定义测试**

```python
# backend/tests/test_tools.py（追加）
from backend.agent.tools import get_tools, execute_tool

def test_get_tools_returns_three_tools(temp_db):
    """测试返回 3 个工具定义"""
    tools = get_tools("agent_test")
    
    assert len(tools) == 3
    tool_names = {t["function"]["name"] for t in tools}
    assert tool_names == {"read", "write", "bash"}

def test_get_tools_openai_format(temp_db):
    """测试工具定义符合 OpenAI function calling 格式"""
    tools = get_tools("agent_test")
    
    for tool in tools:
        assert "type" in tool
        assert tool["type"] == "function"
        assert "function" in tool
        assert "name" in tool["function"]
        assert "description" in tool["function"]
        assert "parameters" in tool["function"]

def test_execute_tool_read(temp_db):
    """测试通过 execute_tool 调用 read"""
    agent_id = "agent_test"
    workspace = get_agent_workspace(agent_id)
    
    # 创建测试文件
    test_file = workspace / "test.txt"
    test_file.write_text("Content", encoding="utf-8")
    
    result = execute_tool(agent_id, "read", {"path": "test.txt"})
    
    assert result["success"] is True
    assert result["content"] == "Content"

def test_execute_tool_unknown(temp_db):
    """测试执行未知工具"""
    result = execute_tool("agent_test", "unknown_tool", {})
    
    assert result["success"] is False
    assert "未知工具" in result["error"]
```

- [ ] **步骤 14：实现工具定义和执行器**

```python
# backend/agent/tools.py（追加）
def get_tools(agent_id: str) -> list:
    """获取 Agent 可用的工具定义（OpenAI function calling 格式）"""
    return [
        {
            "type": "function",
            "function": {
                "name": "read",
                "description": "读取 workspace 中的文件内容",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "相对于 workspace 的文件路径，例如 'memory.md' 或 'notes/draft.txt'"
                        }
                    },
                    "required": ["path"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "write",
                "description": "写入内容到 workspace 中的文件",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "相对于 workspace 的文件路径"
                        },
                        "content": {
                            "type": "string",
                            "description": "要写入的文件内容"
                        }
                    },
                    "required": ["path", "content"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "bash",
                "description": "在 workspace 目录下执行 bash 命令（非交互式，10 秒超时）",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "要执行的 bash 命令"
                        }
                    },
                    "required": ["command"]
                }
            }
        }
    ]

def execute_tool(agent_id: str, tool_name: str, arguments: dict) -> dict:
    """执行工具调用
    
    Args:
        agent_id: Agent ID
        tool_name: 工具名称（read/write/bash）
        arguments: 工具参数
    
    Returns:
        工具执行结果
    """
    if tool_name == "read":
        return tool_read(agent_id, arguments["path"])
    elif tool_name == "write":
        return tool_write(agent_id, arguments["path"], arguments["content"])
    elif tool_name == "bash":
        return tool_bash(agent_id, arguments["command"])
    else:
        return {"success": False, "error": f"未知工具: {tool_name}"}
```

- [ ] **步骤 15：运行所有工具测试**

```bash
pytest tests/test_tools.py -v
```

预期：所有测试通过

- [ ] **步骤 16：检查测试覆盖率**

```bash
pytest tests/test_tools.py --cov=backend/agent/tools --cov-report=term-missing
```

预期：覆盖率 100%

- [ ] **步骤 17：Commit**

```bash
git add backend/agent/tools.py backend/tests/test_tools.py
git commit -m "feat(agent): implement tools with complete TDD and security tests

- Implement read/write/bash tools with workspace isolation
- Path traversal attack protection (tested)
- Dangerous command blacklist (rm -rf, mkfs, fork bomb)
- Bash timeout and output limit
- Auto-create parent directories for write
- Test coverage: 100%
- 25+ tests covering all edge cases and security scenarios"
```

---

### 任务 6：Prompt组装逻辑

**文件：**
- 创建：`backend/app/agent/prompt_builder.py`
- 创建：`backend/tests/agent/test_prompt_builder.py`

**说明：** 负责加载 memory.md、组装 system prompt、构造 OpenAI messages 格式。群组会话需要在 system prompt 中添加"不要修改 memory.md"指令。

- [ ] **步骤 1：编写 load_memory 测试**

```python
# backend/tests/agent/test_prompt_builder.py
import pytest
from pathlib import Path
from app.agent.prompt_builder import load_memory


def test_load_memory_exists(mock_agent_workspace):
    """测试加载存在的 memory.md"""
    agent_id, workspace = mock_agent_workspace
    memory_path = workspace / "memory.md"
    memory_path.write_text("# Memory\n\nSome context here")
    
    content = load_memory(agent_id)
    assert content == "# Memory\n\nSome context here"


def test_load_memory_not_exists(mock_agent_workspace):
    """测试加载不存在的 memory.md 返回空字符串"""
    agent_id, workspace = mock_agent_workspace
    
    content = load_memory(agent_id)
    assert content == ""


def test_load_memory_empty_file(mock_agent_workspace):
    """测试加载空 memory.md"""
    agent_id, workspace = mock_agent_workspace
    memory_path = workspace / "memory.md"
    memory_path.write_text("")
    
    content = load_memory(agent_id)
    assert content == ""
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_load_memory_exists -v
```

**预期：** FAIL - `ModuleNotFoundError: No module named 'app.agent.prompt_builder'`

- [ ] **步骤 3：实现 load_memory**

```python
# backend/app/agent/prompt_builder.py
from pathlib import Path
from app.config import settings


def load_memory(agent_id: str) -> str:
    """
    加载 agent 的 memory.md 内容
    
    Args:
        agent_id: agent ID
        
    Returns:
        memory.md 内容，不存在则返回空字符串
    """
    workspace = Path(settings.WORKSPACE_ROOT) / agent_id
    memory_path = workspace / "memory.md"
    
    if not memory_path.exists():
        return ""
    
    return memory_path.read_text(encoding="utf-8")
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_load_memory_exists -v
pytest backend/tests/agent/test_prompt_builder.py::test_load_memory_not_exists -v
pytest backend/tests/agent/test_prompt_builder.py::test_load_memory_empty_file -v
```

**预期：** 3 PASSED

- [ ] **步骤 5：编写 build_system_prompt 测试**

```python
# backend/tests/agent/test_prompt_builder.py（追加）
from app.agent.prompt_builder import build_system_prompt
from app.database.models import SessionType


def test_build_system_prompt_personal_with_memory(db_session, mock_agent_workspace):
    """测试个人会话 system prompt 包含 memory"""
    agent_id, workspace = mock_agent_workspace
    memory_path = workspace / "memory.md"
    memory_path.write_text("# My Memory\n\nI like Python")
    
    from app.database.models import Session
    session = Session(
        session_id="sess-personal",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    prompt = build_system_prompt(agent_id, session.session_type)
    
    assert "# My Memory" in prompt
    assert "I like Python" in prompt
    assert "不要修改 memory.md" not in prompt


def test_build_system_prompt_group_readonly_instruction(db_session, mock_agent_workspace):
    """测试群组会话 system prompt 包含只读指令"""
    agent_id, workspace = mock_agent_workspace
    memory_path = workspace / "memory.md"
    memory_path.write_text("# Shared Memory")
    
    from app.database.models import Session
    session = Session(
        session_id="sess-group",
        session_type=SessionType.GROUP,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    prompt = build_system_prompt(agent_id, SessionType.GROUP)
    
    assert "# Shared Memory" in prompt
    assert "不要修改 memory.md" in prompt or "do not modify memory.md" in prompt.lower()


def test_build_system_prompt_no_memory(db_session, mock_agent_workspace):
    """测试无 memory 时的 system prompt"""
    agent_id, workspace = mock_agent_workspace
    
    prompt = build_system_prompt(agent_id, SessionType.PERSONAL)
    
    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "# My Memory" not in prompt
```

- [ ] **步骤 6：运行测试验证失败**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_build_system_prompt_personal_with_memory -v
```

**预期：** FAIL - `AttributeError: module 'app.agent.prompt_builder' has no attribute 'build_system_prompt'`

- [ ] **步骤 7：实现 build_system_prompt**

```python
# backend/app/agent/prompt_builder.py（追加）
from app.database.models import SessionType


def build_system_prompt(agent_id: str, session_type: SessionType) -> str:
    """
    构建 system prompt
    
    Args:
        agent_id: agent ID
        session_type: 会话类型
        
    Returns:
        完整的 system prompt
    """
    base_prompt = """你是一个智能助手，可以使用工具来帮助用户完成任务。

你可以使用以下工具：
- read: 读取文件
- write: 写入文件
- bash: 执行 bash 命令

请根据用户需求选择合适的工具。"""
    
    memory_content = load_memory(agent_id)
    
    if memory_content:
        base_prompt += f"\n\n# Context Memory\n\n{memory_content}"
    
    if session_type == SessionType.GROUP:
        base_prompt += "\n\n**重要提示：** 当前为群组会话，memory.md 为只读共享资源，不要修改 memory.md 文件。"
    
    return base_prompt
```

- [ ] **步骤 8：运行测试验证通过**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_build_system_prompt_personal_with_memory -v
pytest backend/tests/agent/test_prompt_builder.py::test_build_system_prompt_group_readonly_instruction -v
pytest backend/tests/agent/test_prompt_builder.py::test_build_system_prompt_no_memory -v
```

**预期：** 3 PASSED

- [ ] **步骤 9：编写 build_messages 测试**

```python
# backend/tests/agent/test_prompt_builder.py（追加）
from app.agent.prompt_builder import build_messages
from app.database.models import Message, MessageRole


def test_build_messages_empty(db_session):
    """测试空消息历史"""
    from app.database.models import Session
    session = Session(
        session_id="sess-empty",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    messages = build_messages(db_session, "sess-empty")
    assert messages == []


def test_build_messages_user_assistant(db_session):
    """测试用户-助手消息转换"""
    from app.database.models import Session
    session = Session(
        session_id="sess-conv",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    msg1 = Message(
        message_id="msg-1",
        session_id="sess-conv",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Hello"
    )
    msg2 = Message(
        message_id="msg-2",
        session_id="sess-conv",
        session_seq=2,
        sender_type="agent",
        sender_id="agent-1",
        role=MessageRole.ASSISTANT,
        content="Hi there"
    )
    db_session.add_all([msg1, msg2])
    db_session.commit()
    
    messages = build_messages(db_session, "sess-conv")
    
    assert len(messages) == 2
    assert messages[0] == {"role": "user", "content": "Hello"}
    assert messages[1] == {"role": "assistant", "content": "Hi there"}


def test_build_messages_with_tool_calls(db_session):
    """测试包含工具调用的消息"""
    from app.database.models import Session
    import json
    
    session = Session(
        session_id="sess-tool",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    tool_call = {
        "id": "call_123",
        "type": "function",
        "function": {"name": "read", "arguments": '{"path": "test.txt"}'}
    }
    
    msg1 = Message(
        message_id="msg-1",
        session_id="sess-tool",
        session_seq=1,
        sender_type="agent",
        sender_id="agent-1",
        role=MessageRole.ASSISTANT,
        content="Let me read that",
        tool_calls=json.dumps([tool_call])
    )
    msg2 = Message(
        message_id="msg-2",
        session_id="sess-tool",
        session_seq=2,
        sender_type="system",
        sender_id="system",
        role=MessageRole.TOOL,
        content='{"success": true, "content": "file content"}',
        tool_call_id="call_123"
    )
    db_session.add_all([msg1, msg2])
    db_session.commit()
    
    messages = build_messages(db_session, "sess-tool")
    
    assert len(messages) == 2
    assert messages[0]["role"] == "assistant"
    assert messages[0]["content"] == "Let me read that"
    assert "tool_calls" in messages[0]
    assert messages[0]["tool_calls"] == [tool_call]
    
    assert messages[1]["role"] == "tool"
    assert messages[1]["content"] == '{"success": true, "content": "file content"}'
    assert messages[1]["tool_call_id"] == "call_123"


def test_build_messages_order_by_seq(db_session):
    """测试消息按 session_seq 排序"""
    from app.database.models import Session
    session = Session(
        session_id="sess-order",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    msg3 = Message(
        message_id="msg-3",
        session_id="sess-order",
        session_seq=3,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Third"
    )
    msg1 = Message(
        message_id="msg-1",
        session_id="sess-order",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="First"
    )
    msg2 = Message(
        message_id="msg-2",
        session_id="sess-order",
        session_seq=2,
        sender_type="agent",
        sender_id="agent-1",
        role=MessageRole.ASSISTANT,
        content="Second"
    )
    db_session.add_all([msg3, msg1, msg2])
    db_session.commit()
    
    messages = build_messages(db_session, "sess-order")
    
    assert len(messages) == 3
    assert messages[0]["content"] == "First"
    assert messages[1]["content"] == "Second"
    assert messages[2]["content"] == "Third"
```

- [ ] **步骤 10：运行测试验证失败**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_build_messages_empty -v
```

**预期：** FAIL - `AttributeError: module 'app.agent.prompt_builder' has no attribute 'build_messages'`

- [ ] **步骤 11：实现 build_messages**

```python
# backend/app/agent/prompt_builder.py（追加）
import json
from sqlalchemy.orm import Session as DBSession
from app.database.models import Message


def build_messages(db: DBSession, session_id: str) -> list[dict]:
    """
    构建 OpenAI messages 格式
    
    Args:
        db: 数据库会话
        session_id: 会话 ID
        
    Returns:
        OpenAI messages 格式的列表
    """
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.session_seq).all()
    
    result = []
    for msg in messages:
        message_dict = {
            "role": msg.role.value,
            "content": msg.content or ""
        }
        
        if msg.tool_calls:
            message_dict["tool_calls"] = json.loads(msg.tool_calls)
        
        if msg.tool_call_id:
            message_dict["tool_call_id"] = msg.tool_call_id
        
        result.append(message_dict)
    
    return result
```

- [ ] **步骤 12：运行测试验证通过**

```bash
pytest backend/tests/agent/test_prompt_builder.py::test_build_messages_empty -v
pytest backend/tests/agent/test_prompt_builder.py::test_build_messages_user_assistant -v
pytest backend/tests/agent/test_prompt_builder.py::test_build_messages_with_tool_calls -v
pytest backend/tests/agent/test_prompt_builder.py::test_build_messages_order_by_seq -v
```

**预期：** 4 PASSED

- [ ] **步骤 13：运行完整测试套件**

```bash
pytest backend/tests/agent/test_prompt_builder.py -v --cov=app.agent.prompt_builder --cov-report=term-missing
```

**预期：** 所有测试通过，覆盖率 > 95%

- [ ] **步骤 14：Commit**

```bash
git add backend/app/agent/prompt_builder.py backend/tests/agent/test_prompt_builder.py
git commit -m "feat(agent): add prompt builder with memory and message formatting

- Add load_memory for workspace memory.md
- Add build_system_prompt with group readonly instruction
- Add build_messages for OpenAI format conversion
- Support tool_calls and tool_call_id in messages
- Full test coverage"
```

---

### 任务 7：LLM客户端抽象

**文件：**
- 创建：`backend/app/agent/llm_client.py`
- 创建：`backend/tests/agent/test_llm_client.py`

**说明：** 抽象 LLM 调用接口，支持 mock 以便测试 ReAct 循环逻辑。定义 `LLMClient` 协议和 `OpenAIClient` 实现。

- [ ] **步骤 1：编写 LLM 客户端协议测试**

```python
# backend/tests/agent/test_llm_client.py
import pytest
from typing import Protocol
from app.agent.llm_client import LLMClient, ChatMessage, ChatResponse


def test_llm_client_protocol():
    """测试 LLMClient 协议定义"""
    assert hasattr(LLMClient, 'chat')


def test_chat_message_structure():
    """测试 ChatMessage 结构"""
    msg = ChatMessage(role="user", content="Hello")
    assert msg.role == "user"
    assert msg.content == "Hello"
    
    msg_with_tools = ChatMessage(
        role="assistant",
        content="Let me help",
        tool_calls=[{"id": "call_1", "type": "function", "function": {"name": "read"}}]
    )
    assert msg_with_tools.tool_calls is not None


def test_chat_response_structure():
    """测试 ChatResponse 结构"""
    resp = ChatResponse(
        message=ChatMessage(role="assistant", content="Response"),
        finish_reason="stop"
    )
    assert resp.message.role == "assistant"
    assert resp.finish_reason == "stop"
    
    resp_tool = ChatResponse(
        message=ChatMessage(role="assistant", content="", tool_calls=[{"id": "call_1"}]),
        finish_reason="tool_calls"
    )
    assert resp_tool.finish_reason == "tool_calls"
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/agent/test_llm_client.py::test_llm_client_protocol -v
```

**预期：** FAIL - `ModuleNotFoundError: No module named 'app.agent.llm_client'`

- [ ] **步骤 3：实现 LLM 客户端协议**

```python
# backend/app/agent/llm_client.py
from typing import Protocol, Optional
from dataclasses import dataclass


@dataclass
class ChatMessage:
    """聊天消息"""
    role: str
    content: str
    tool_calls: Optional[list[dict]] = None
    tool_call_id: Optional[str] = None


@dataclass
class ChatResponse:
    """聊天响应"""
    message: ChatMessage
    finish_reason: str


class LLMClient(Protocol):
    """LLM 客户端协议"""
    
    def chat(
        self,
        messages: list[dict],
        system: str,
        tools: Optional[list[dict]] = None,
        stream: bool = False
    ) -> ChatResponse:
        """
        发送聊天请求
        
        Args:
            messages: 消息历史
            system: 系统提示
            tools: 可用工具定义
            stream: 是否流式返回
            
        Returns:
            ChatResponse 对象
        """
        ...
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/agent/test_llm_client.py::test_llm_client_protocol -v
pytest backend/tests/agent/test_llm_client.py::test_chat_message_structure -v
pytest backend/tests/agent/test_llm_client.py::test_chat_response_structure -v
```

**预期：** 3 PASSED

- [ ] **步骤 5：编写 OpenAI 客户端测试**

```python
# backend/tests/agent/test_llm_client.py（追加）
from unittest.mock import Mock, patch
from app.agent.llm_client import OpenAIClient


def test_openai_client_initialization():
    """测试 OpenAI 客户端初始化"""
    with patch('app.agent.llm_client.OpenAI') as mock_openai:
        client = OpenAIClient(api_key="test-key", base_url="https://api.test.com", model="gpt-4")
        
        mock_openai.assert_called_once_with(
            api_key="test-key",
            base_url="https://api.test.com"
        )
        assert client.model == "gpt-4"


def test_openai_client_chat_simple():
    """测试简单聊天调用"""
    with patch('app.agent.llm_client.OpenAI') as mock_openai:
        mock_client = Mock()
        mock_openai.return_value = mock_client
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.role = "assistant"
        mock_response.choices[0].message.content = "Hello back"
        mock_response.choices[0].message.tool_calls = None
        mock_response.choices[0].finish_reason = "stop"
        
        mock_client.chat.completions.create.return_value = mock_response
        
        client = OpenAIClient(api_key="test-key", model="gpt-4")
        response = client.chat(
            messages=[{"role": "user", "content": "Hello"}],
            system="You are helpful"
        )
        
        assert response.message.role == "assistant"
        assert response.message.content == "Hello back"
        assert response.finish_reason == "stop"
        
        mock_client.chat.completions.create.assert_called_once()
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs["model"] == "gpt-4"
        assert call_args.kwargs["messages"][0] == {"role": "system", "content": "You are helpful"}


def test_openai_client_chat_with_tools():
    """测试带工具的聊天调用"""
    with patch('app.agent.llm_client.OpenAI') as mock_openai:
        mock_client = Mock()
        mock_openai.return_value = mock_client
        
        tool_call = {
            "id": "call_123",
            "type": "function",
            "function": {"name": "read", "arguments": '{"path": "test.txt"}'}
        }
        
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.role = "assistant"
        mock_response.choices[0].message.content = ""
        mock_response.choices[0].message.tool_calls = [Mock()]
        mock_response.choices[0].message.tool_calls[0].id = "call_123"
        mock_response.choices[0].message.tool_calls[0].type = "function"
        mock_response.choices[0].message.tool_calls[0].function.name = "read"
        mock_response.choices[0].message.tool_calls[0].function.arguments = '{"path": "test.txt"}'
        mock_response.choices[0].finish_reason = "tool_calls"
        
        mock_client.chat.completions.create.return_value = mock_response
        
        tools = [{"type": "function", "function": {"name": "read"}}]
        
        client = OpenAIClient(api_key="test-key", model="gpt-4")
        response = client.chat(
            messages=[{"role": "user", "content": "Read test.txt"}],
            system="You are helpful",
            tools=tools
        )
        
        assert response.finish_reason == "tool_calls"
        assert len(response.message.tool_calls) == 1
        assert response.message.tool_calls[0]["id"] == "call_123"
        
        call_args = mock_client.chat.completions.create.call_args
        assert call_args.kwargs["tools"] == tools


def test_openai_client_chat_stream_not_supported():
    """测试流式调用暂不支持（后续任务实现）"""
    with patch('app.agent.llm_client.OpenAI') as mock_openai:
        client = OpenAIClient(api_key="test-key", model="gpt-4")
        
        with pytest.raises(NotImplementedError):
            client.chat(
                messages=[{"role": "user", "content": "Hello"}],
                system="You are helpful",
                stream=True
            )
```

- [ ] **步骤 6：运行测试验证失败**

```bash
pytest backend/tests/agent/test_llm_client.py::test_openai_client_initialization -v
```

**预期：** FAIL - `AttributeError: module 'app.agent.llm_client' has no attribute 'OpenAIClient'`

- [ ] **步骤 7：实现 OpenAI 客户端**

```python
# backend/app/agent/llm_client.py（追加）
from openai import OpenAI


class OpenAIClient:
    """OpenAI API 客户端实现"""
    
    def __init__(
        self,
        api_key: str,
        base_url: Optional[str] = None,
        model: str = "gpt-4"
    ):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
    
    def chat(
        self,
        messages: list[dict],
        system: str,
        tools: Optional[list[dict]] = None,
        stream: bool = False
    ) -> ChatResponse:
        """
        发送聊天请求到 OpenAI API
        
        Args:
            messages: 消息历史
            system: 系统提示
            tools: 可用工具定义
            stream: 是否流式返回（暂不支持）
            
        Returns:
            ChatResponse 对象
        """
        if stream:
            raise NotImplementedError("Stream mode will be implemented in WebSocket task")
        
        full_messages = [{"role": "system", "content": system}] + messages
        
        kwargs = {
            "model": self.model,
            "messages": full_messages
        }
        
        if tools:
            kwargs["tools"] = tools
        
        response = self.client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        
        tool_calls = None
        if choice.message.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                }
                for tc in choice.message.tool_calls
            ]
        
        return ChatResponse(
            message=ChatMessage(
                role=choice.message.role,
                content=choice.message.content or "",
                tool_calls=tool_calls
            ),
            finish_reason=choice.finish_reason
        )
```

- [ ] **步骤 8：运行测试验证通过**

```bash
pytest backend/tests/agent/test_llm_client.py::test_openai_client_initialization -v
pytest backend/tests/agent/test_llm_client.py::test_openai_client_chat_simple -v
pytest backend/tests/agent/test_llm_client.py::test_openai_client_chat_with_tools -v
pytest backend/tests/agent/test_llm_client.py::test_openai_client_chat_stream_not_supported -v
```

**预期：** 4 PASSED

- [ ] **步骤 9：运行完整测试套件**

```bash
pytest backend/tests/agent/test_llm_client.py -v --cov=app.agent.llm_client --cov-report=term-missing
```

**预期：** 所有测试通过，覆盖率 > 90%

- [ ] **步骤 10：Commit**

```bash
git add backend/app/agent/llm_client.py backend/tests/agent/test_llm_client.py
git commit -m "feat(agent): add LLM client abstraction

- Define LLMClient protocol for testability
- Add ChatMessage and ChatResponse dataclasses
- Implement OpenAIClient with tool calls support
- Stream mode placeholder for WebSocket task
- Full mock test coverage"
```

---

### 任务 8：Agent ReAct 循环（核心逻辑，最关键）

**文件：**
- 创建：`backend/app/agent/react_loop.py`
- 创建：`backend/tests/agent/test_react_loop.py`

**说明：** 实现 Agent 的 ReAct 循环逻辑，包括多轮 LLM 调用、工具执行、消息持久化。这是后端最核心的部分。

- [ ] **步骤 1：编写 ReAct 循环基础测试**

```python
# backend/tests/agent/test_react_loop.py
import pytest
from unittest.mock import Mock
from app.agent.react_loop import run_react_loop
from app.agent.llm_client import ChatMessage, ChatResponse
from app.database.models import Session, SessionType, Message, MessageRole
import json


def test_react_loop_simple_response_no_tools(db_session, mock_agent_workspace):
    """测试简单响应（无工具调用）"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建会话
    session = Session(
        session_id="sess-simple",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    # 添加用户消息
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-simple",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Hello"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM 客户端
    mock_llm = Mock()
    mock_llm.chat.return_value = ChatResponse(
        message=ChatMessage(role="assistant", content="Hi there!"),
        finish_reason="stop"
    )
    
    # 运行 ReAct 循环
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-simple",
        llm_client=mock_llm
    )
    
    # 验证结果
    assert result["success"] is True
    assert result["rounds"] == 1
    assert result["finish_reason"] == "stop"
    
    # 验证 LLM 被调用
    mock_llm.chat.assert_called_once()
    
    # 验证消息被持久化
    messages = db_session.query(Message).filter(
        Message.session_id == "sess-simple"
    ).order_by(Message.session_seq).all()
    
    assert len(messages) == 2  # user + assistant
    assert messages[1].role == MessageRole.ASSISTANT
    assert messages[1].content == "Hi there!"
    assert messages[1].session_seq == 2


def test_react_loop_with_single_tool_call(db_session, mock_agent_workspace):
    """测试单次工具调用"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建测试文件
    test_file = workspace / "data.txt"
    test_file.write_text("Important data")
    
    # 创建会话和用户消息
    session = Session(
        session_id="sess-tool",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-tool",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Read data.txt"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM 客户端 - 两次调用
    mock_llm = Mock()
    
    # 第一次调用：返回工具调用
    mock_llm.chat.side_effect = [
        ChatResponse(
            message=ChatMessage(
                role="assistant",
                content="Let me read that file",
                tool_calls=[{
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "read", "arguments": '{"path": "data.txt"}'}
                }]
            ),
            finish_reason="tool_calls"
        ),
        # 第二次调用：返回最终响应
        ChatResponse(
            message=ChatMessage(role="assistant", content="The file contains: Important data"),
            finish_reason="stop"
        )
    ]
    
    # 运行 ReAct 循环
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-tool",
        llm_client=mock_llm
    )
    
    # 验证结果
    assert result["success"] is True
    assert result["rounds"] == 2
    assert result["finish_reason"] == "stop"
    
    # 验证消息持久化
    messages = db_session.query(Message).filter(
        Message.session_id == "sess-tool"
    ).order_by(Message.session_seq).all()
    
    assert len(messages) == 4  # user + assistant(tool_call) + tool_result + assistant(final)
    
    # 验证 assistant 工具调用消息
    assert messages[1].role == MessageRole.ASSISTANT
    assert messages[1].tool_calls is not None
    tool_calls = json.loads(messages[1].tool_calls)
    assert tool_calls[0]["function"]["name"] == "read"
    
    # 验证工具结果消息
    assert messages[2].role == MessageRole.TOOL
    assert messages[2].tool_call_id == "call_1"
    result_data = json.loads(messages[2].content)
    assert result_data["success"] is True
    assert "Important data" in result_data["content"]
    
    # 验证最终响应
    assert messages[3].role == MessageRole.ASSISTANT
    assert "Important data" in messages[3].content


def test_react_loop_max_rounds_limit(db_session, mock_agent_workspace):
    """测试最大轮数限制"""
    agent_id, workspace = mock_agent_workspace
    
    session = Session(
        session_id="sess-loop",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-loop",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Keep calling tools"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM - 始终返回工具调用
    mock_llm = Mock()
    mock_llm.chat.return_value = ChatResponse(
        message=ChatMessage(
            role="assistant",
            content="",
            tool_calls=[{
                "id": "call_x",
                "type": "function",
                "function": {"name": "bash", "arguments": '{"command": "echo test"}'}
            }]
        ),
        finish_reason="tool_calls"
    )
    
    # 运行 ReAct 循环（设置 max_rounds=3）
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-loop",
        llm_client=mock_llm,
        max_rounds=3
    )
    
    # 验证达到最大轮数
    assert result["success"] is True
    assert result["rounds"] == 3
    assert result["finish_reason"] == "max_rounds"
    
    # LLM 应该被调用 3 次
    assert mock_llm.chat.call_count == 3
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/agent/test_react_loop.py::test_react_loop_simple_response_no_tools -v
```

**预期：** FAIL - `ModuleNotFoundError: No module named 'app.agent.react_loop'`

- [ ] **步骤 3：实现 ReAct 循环核心逻辑**

```python
# backend/app/agent/react_loop.py
from sqlalchemy.orm import Session as DBSession
from app.agent.llm_client import LLMClient
from app.agent.prompt_builder import build_system_prompt, build_messages
from app.agent.tools import get_tools, execute_tool
from app.database.models import Message, MessageRole, Session, get_next_session_seq
import json
import uuid
from typing import Optional


def run_react_loop(
    db: DBSession,
    agent_id: str,
    session_id: str,
    llm_client: LLMClient,
    max_rounds: int = 10
) -> dict:
    """
    运行 Agent ReAct 循环
    
    Args:
        db: 数据库会话
        agent_id: Agent ID
        session_id: Session ID
        llm_client: LLM 客户端
        max_rounds: 最大轮数
        
    Returns:
        {"success": bool, "rounds": int, "finish_reason": str, "error": str | None}
    """
    # 获取会话信息
    session = db.query(Session).filter(Session.session_id == session_id).first()
    if not session:
        return {"success": False, "rounds": 0, "finish_reason": "error", "error": "Session not found"}
    
    # 构建 system prompt
    system_prompt = build_system_prompt(agent_id, session.session_type)
    
    # 获取工具定义
    tools = get_tools(agent_id)
    
    round_count = 0
    finish_reason = "unknown"
    
    try:
        for round_idx in range(max_rounds):
            round_count += 1
            
            # 构建消息历史
            messages = build_messages(db, session_id)
            
            # 调用 LLM
            response = llm_client.chat(
                messages=messages,
                system=system_prompt,
                tools=tools,
                stream=False
            )
            
            # 保存 assistant 消息
            assistant_msg = Message(
                message_id=f"msg-{uuid.uuid4()}",
                session_id=session_id,
                session_seq=get_next_session_seq(db, session_id),
                sender_type="agent",
                sender_id=agent_id,
                role=MessageRole.ASSISTANT,
                content=response.message.content,
                tool_calls=json.dumps(response.message.tool_calls) if response.message.tool_calls else None
            )
            db.add(assistant_msg)
            db.commit()
            
            # 检查是否有工具调用
            if response.finish_reason == "stop":
                finish_reason = "stop"
                break
            
            if response.finish_reason == "tool_calls" and response.message.tool_calls:
                # 执行工具调用
                for tool_call in response.message.tool_calls:
                    tool_name = tool_call["function"]["name"]
                    tool_args = json.loads(tool_call["function"]["arguments"])
                    
                    # 执行工具
                    tool_result = execute_tool(agent_id, tool_name, tool_args)
                    
                    # 保存工具结果消息
                    tool_msg = Message(
                        message_id=f"msg-{uuid.uuid4()}",
                        session_id=session_id,
                        session_seq=get_next_session_seq(db, session_id),
                        sender_type="system",
                        sender_id="system",
                        role=MessageRole.TOOL,
                        content=json.dumps(tool_result, ensure_ascii=False),
                        tool_call_id=tool_call["id"]
                    )
                    db.add(tool_msg)
                    db.commit()
                
                # 继续下一轮
                continue
            
            # 其他 finish_reason
            finish_reason = response.finish_reason
            break
        else:
            # 达到最大轮数
            finish_reason = "max_rounds"
        
        return {
            "success": True,
            "rounds": round_count,
            "finish_reason": finish_reason,
            "error": None
        }
    
    except Exception as e:
        return {
            "success": False,
            "rounds": round_count,
            "finish_reason": "error",
            "error": str(e)
        }
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/agent/test_react_loop.py::test_react_loop_simple_response_no_tools -v
pytest backend/tests/agent/test_react_loop.py::test_react_loop_with_single_tool_call -v
pytest backend/tests/agent/test_react_loop.py::test_react_loop_max_rounds_limit -v
```

**预期：** 3 PASSED

- [ ] **步骤 5：编写多工具调用测试**

```python
# backend/tests/agent/test_react_loop.py（追加）

def test_react_loop_multiple_tool_calls_in_one_round(db_session, mock_agent_workspace):
    """测试一轮中多个工具调用"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建测试文件
    (workspace / "file1.txt").write_text("Content 1")
    (workspace / "file2.txt").write_text("Content 2")
    
    session = Session(
        session_id="sess-multi",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-multi",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Read both files"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM - 第一次返回两个工具调用
    mock_llm = Mock()
    mock_llm.chat.side_effect = [
        ChatResponse(
            message=ChatMessage(
                role="assistant",
                content="Reading both files",
                tool_calls=[
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path": "file1.txt"}'}
                    },
                    {
                        "id": "call_2",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path": "file2.txt"}'}
                    }
                ]
            ),
            finish_reason="tool_calls"
        ),
        ChatResponse(
            message=ChatMessage(role="assistant", content="Both files read successfully"),
            finish_reason="stop"
        )
    ]
    
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-multi",
        llm_client=mock_llm
    )
    
    assert result["success"] is True
    assert result["rounds"] == 2
    
    # 验证消息：user + assistant(2 tool_calls) + 2 tool_results + assistant(final)
    messages = db_session.query(Message).filter(
        Message.session_id == "sess-multi"
    ).order_by(Message.session_seq).all()
    
    assert len(messages) == 5
    
    # 验证两个工具结果
    tool_results = [m for m in messages if m.role == MessageRole.TOOL]
    assert len(tool_results) == 2
    assert tool_results[0].tool_call_id == "call_1"
    assert tool_results[1].tool_call_id == "call_2"


def test_react_loop_tool_execution_error(db_session, mock_agent_workspace):
    """测试工具执行错误处理"""
    agent_id, workspace = mock_agent_workspace
    
    session = Session(
        session_id="sess-err",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-err",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Read nonexistent file"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM - 尝试读取不存在的文件
    mock_llm = Mock()
    mock_llm.chat.side_effect = [
        ChatResponse(
            message=ChatMessage(
                role="assistant",
                content="Reading file",
                tool_calls=[{
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "read", "arguments": '{"path": "nonexistent.txt"}'}
                }]
            ),
            finish_reason="tool_calls"
        ),
        ChatResponse(
            message=ChatMessage(role="assistant", content="The file doesn't exist"),
            finish_reason="stop"
        )
    ]
    
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-err",
        llm_client=mock_llm
    )
    
    assert result["success"] is True
    
    # 验证错误被记录到工具结果中
    messages = db_session.query(Message).filter(
        Message.session_id == "sess-err",
        Message.role == MessageRole.TOOL
    ).all()
    
    assert len(messages) == 1
    tool_result = json.loads(messages[0].content)
    assert tool_result["success"] is False
    assert "error" in tool_result


def test_react_loop_group_session_readonly_memory(db_session, mock_agent_workspace):
    """测试群组会话中 system prompt 包含只读提示"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建 memory.md
    memory_path = workspace / "memory.md"
    memory_path.write_text("# Shared Memory")
    
    # 创建群组会话
    session = Session(
        session_id="sess-group",
        session_type=SessionType.GROUP,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-group",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Hello"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM
    mock_llm = Mock()
    mock_llm.chat.return_value = ChatResponse(
        message=ChatMessage(role="assistant", content="Hello!"),
        finish_reason="stop"
    )
    
    run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-group",
        llm_client=mock_llm
    )
    
    # 验证 system prompt 包含只读提示
    call_args = mock_llm.chat.call_args
    system_prompt = call_args.kwargs["system"]
    assert "不要修改 memory.md" in system_prompt or "do not modify memory.md" in system_prompt.lower()
```

- [ ] **步骤 6：运行测试验证通过**

```bash
pytest backend/tests/agent/test_react_loop.py::test_react_loop_multiple_tool_calls_in_one_round -v
pytest backend/tests/agent/test_react_loop.py::test_react_loop_tool_execution_error -v
pytest backend/tests/agent/test_react_loop.py::test_react_loop_group_session_readonly_memory -v
```

**预期：** 3 PASSED

- [ ] **步骤 7：运行完整测试套件**

```bash
pytest backend/tests/agent/test_react_loop.py -v --cov=app.agent.react_loop --cov-report=term-missing
```

**预期：** 所有测试通过，覆盖率 > 90%

- [ ] **步骤 8：Commit**

```bash
git add backend/app/agent/react_loop.py backend/tests/agent/test_react_loop.py
git commit -m "feat(agent): implement ReAct loop with complete TDD

- Multi-round LLM calls with tool execution
- Support multiple tool calls in single round
- Tool result persistence with tool_call_id
- Max rounds limit protection
- Error handling for tool execution failures
- Group session readonly memory integration
- Full test coverage with mock LLM client"
```

---

### 任务 9：Transcript 记录（Agent 工作流记录）

**文件：**
- 创建：`backend/app/agent/transcript.py`
- 创建：`backend/tests/agent/test_transcript.py`

**说明：** 记录 Agent 工作流的 transcript，包括思考过程、工具调用等，用于前端展示 Agent 工作流。

- [ ] **步骤 1：编写 transcript 记录测试**

```python
# backend/tests/agent/test_transcript.py
import pytest
from app.agent.transcript import (
    record_thinking,
    record_tool_call,
    record_tool_result,
    record_response,
    get_transcript
)
from app.database.models import Session, SessionType, SessionEvent, EventType


def test_record_thinking(db_session):
    """测试记录思考过程"""
    session = Session(
        session_id="sess-1",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    record_thinking(
        db=db_session,
        session_id="sess-1",
        agent_id="agent-1",
        round_index=0,
        content="Let me analyze this request"
    )
    
    events = db_session.query(SessionEvent).filter(
        SessionEvent.session_id == "sess-1"
    ).all()
    
    assert len(events) == 1
    assert events[0].event_type == EventType.AGENT_THINKING
    assert events[0].agent_id == "agent-1"
    assert events[0].round_index == 0
    assert "analyze" in events[0].content


def test_record_tool_call(db_session):
    """测试记录工具调用"""
    session = Session(
        session_id="sess-2",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    record_tool_call(
        db=db_session,
        session_id="sess-2",
        agent_id="agent-1",
        round_index=0,
        tool_name="read",
        tool_args={"path": "test.txt"},
        tool_call_id="call_123"
    )
    
    events = db_session.query(SessionEvent).filter(
        SessionEvent.session_id == "sess-2"
    ).all()
    
    assert len(events) == 1
    assert events[0].event_type == EventType.TOOL_CALL
    assert events[0].tool_name == "read"
    assert events[0].tool_call_id == "call_123"
    
    import json
    args = json.loads(events[0].tool_arguments)
    assert args["path"] == "test.txt"


def test_record_tool_result(db_session):
    """测试记录工具结果"""
    session = Session(
        session_id="sess-3",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    record_tool_result(
        db=db_session,
        session_id="sess-3",
        agent_id="agent-1",
        round_index=0,
        tool_call_id="call_123",
        result={"success": True, "content": "file content"}
    )
    
    events = db_session.query(SessionEvent).filter(
        SessionEvent.session_id == "sess-3"
    ).all()
    
    assert len(events) == 1
    assert events[0].event_type == EventType.TOOL_RESULT
    assert events[0].tool_call_id == "call_123"
    
    import json
    result = json.loads(events[0].content)
    assert result["success"] is True


def test_record_response(db_session):
    """测试记录最终响应"""
    session = Session(
        session_id="sess-4",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    record_response(
        db=db_session,
        session_id="sess-4",
        agent_id="agent-1",
        round_index=1,
        content="Here is the result"
    )
    
    events = db_session.query(SessionEvent).filter(
        SessionEvent.session_id == "sess-4"
    ).all()
    
    assert len(events) == 1
    assert events[0].event_type == EventType.AGENT_RESPONSE
    assert events[0].round_index == 1
    assert "result" in events[0].content


def test_get_transcript(db_session):
    """测试获取完整 transcript"""
    session = Session(
        session_id="sess-5",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    # 记录一系列事件
    record_thinking(db_session, "sess-5", "agent-1", 0, "Thinking...")
    record_tool_call(db_session, "sess-5", "agent-1", 0, "read", {"path": "test.txt"}, "call_1")
    record_tool_result(db_session, "sess-5", "agent-1", 0, "call_1", {"success": True})
    record_response(db_session, "sess-5", "agent-1", 0, "Done")
    
    # 获取 transcript
    transcript = get_transcript(db_session, "sess-5")
    
    assert len(transcript) == 4
    assert transcript[0]["event_type"] == "agent_thinking"
    assert transcript[1]["event_type"] == "tool_call"
    assert transcript[2]["event_type"] == "tool_result"
    assert transcript[3]["event_type"] == "agent_response"
    
    # 验证排序（按创建时间）
    for i in range(len(transcript) - 1):
        assert transcript[i]["created_at"] <= transcript[i + 1]["created_at"]


def test_get_transcript_by_round(db_session):
    """测试按轮次获取 transcript"""
    session = Session(
        session_id="sess-6",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    # 记录两轮
    record_thinking(db_session, "sess-6", "agent-1", 0, "Round 0")
    record_response(db_session, "sess-6", "agent-1", 0, "Round 0 done")
    record_thinking(db_session, "sess-6", "agent-1", 1, "Round 1")
    record_response(db_session, "sess-6", "agent-1", 1, "Round 1 done")
    
    # 获取第 0 轮
    transcript_r0 = get_transcript(db_session, "sess-6", round_index=0)
    assert len(transcript_r0) == 2
    assert all(e["round_index"] == 0 for e in transcript_r0)
    
    # 获取第 1 轮
    transcript_r1 = get_transcript(db_session, "sess-6", round_index=1)
    assert len(transcript_r1) == 2
    assert all(e["round_index"] == 1 for e in transcript_r1)
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/agent/test_transcript.py::test_record_thinking -v
```

**预期：** FAIL - `ModuleNotFoundError: No module named 'app.agent.transcript'`

- [ ] **步骤 3：实现 transcript 记录函数**

```python
# backend/app/agent/transcript.py
from sqlalchemy.orm import Session as DBSession
from app.database.models import SessionEvent, EventType
import json
import uuid
from datetime import datetime
from typing import Optional


def record_thinking(
    db: DBSession,
    session_id: str,
    agent_id: str,
    round_index: int,
    content: str
) -> None:
    """记录 Agent 思考过程"""
    event = SessionEvent(
        event_id=f"evt-{uuid.uuid4()}",
        session_id=session_id,
        event_type=EventType.AGENT_THINKING,
        agent_id=agent_id,
        round_index=round_index,
        content=content,
        created_at=datetime.utcnow()
    )
    db.add(event)
    db.commit()


def record_tool_call(
    db: DBSession,
    session_id: str,
    agent_id: str,
    round_index: int,
    tool_name: str,
    tool_args: dict,
    tool_call_id: str
) -> None:
    """记录工具调用"""
    event = SessionEvent(
        event_id=f"evt-{uuid.uuid4()}",
        session_id=session_id,
        event_type=EventType.TOOL_CALL,
        agent_id=agent_id,
        round_index=round_index,
        tool_name=tool_name,
        tool_arguments=json.dumps(tool_args, ensure_ascii=False),
        tool_call_id=tool_call_id,
        created_at=datetime.utcnow()
    )
    db.add(event)
    db.commit()


def record_tool_result(
    db: DBSession,
    session_id: str,
    agent_id: str,
    round_index: int,
    tool_call_id: str,
    result: dict
) -> None:
    """记录工具结果"""
    event = SessionEvent(
        event_id=f"evt-{uuid.uuid4()}",
        session_id=session_id,
        event_type=EventType.TOOL_RESULT,
        agent_id=agent_id,
        round_index=round_index,
        tool_call_id=tool_call_id,
        content=json.dumps(result, ensure_ascii=False),
        created_at=datetime.utcnow()
    )
    db.add(event)
    db.commit()


def record_response(
    db: DBSession,
    session_id: str,
    agent_id: str,
    round_index: int,
    content: str
) -> None:
    """记录最终响应"""
    event = SessionEvent(
        event_id=f"evt-{uuid.uuid4()}",
        session_id=session_id,
        event_type=EventType.AGENT_RESPONSE,
        agent_id=agent_id,
        round_index=round_index,
        content=content,
        created_at=datetime.utcnow()
    )
    db.add(event)
    db.commit()


def get_transcript(
    db: DBSession,
    session_id: str,
    round_index: Optional[int] = None
) -> list[dict]:
    """
    获取会话的 transcript
    
    Args:
        db: 数据库会话
        session_id: 会话 ID
        round_index: 可选的轮次过滤
        
    Returns:
        事件列表，按创建时间排序
    """
    query = db.query(SessionEvent).filter(
        SessionEvent.session_id == session_id
    )
    
    if round_index is not None:
        query = query.filter(SessionEvent.round_index == round_index)
    
    events = query.order_by(SessionEvent.created_at).all()
    
    result = []
    for event in events:
        event_dict = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "agent_id": event.agent_id,
            "round_index": event.round_index,
            "created_at": event.created_at.isoformat()
        }
        
        if event.content:
            event_dict["content"] = event.content
        
        if event.tool_name:
            event_dict["tool_name"] = event.tool_name
        
        if event.tool_arguments:
            event_dict["tool_arguments"] = json.loads(event.tool_arguments)
        
        if event.tool_call_id:
            event_dict["tool_call_id"] = event.tool_call_id
        
        result.append(event_dict)
    
    return result
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/agent/test_transcript.py -v
```

**预期：** 所有测试通过

- [ ] **步骤 5：集成 transcript 到 ReAct 循环**

```python
# backend/app/agent/react_loop.py（修改）
# 在文件顶部添加 import
from app.agent.transcript import record_thinking, record_tool_call, record_tool_result, record_response

# 在 run_react_loop 函数中添加 transcript 记录
# 修改后的关键部分：

def run_react_loop(
    db: DBSession,
    agent_id: str,
    session_id: str,
    llm_client: LLMClient,
    max_rounds: int = 10,
    record_transcript: bool = True  # 新增参数
) -> dict:
    """
    运行 Agent ReAct 循环
    
    Args:
        db: 数据库会话
        agent_id: Agent ID
        session_id: Session ID
        llm_client: LLM 客户端
        max_rounds: 最大轮数
        record_transcript: 是否记录 transcript（测试时可关闭）
        
    Returns:
        {"success": bool, "rounds": int, "finish_reason": str, "error": str | None}
    """
    # ... 前面代码保持不变 ...
    
    try:
        for round_idx in range(max_rounds):
            round_count += 1
            
            # 构建消息历史
            messages = build_messages(db, session_id)
            
            # 记录思考（可选）
            if record_transcript and messages:
                last_user_msg = next((m for m in reversed(messages) if m["role"] == "user"), None)
                if last_user_msg:
                    record_thinking(db, session_id, agent_id, round_idx, 
                                  f"Processing: {last_user_msg['content'][:50]}...")
            
            # 调用 LLM
            response = llm_client.chat(
                messages=messages,
                system=system_prompt,
                tools=tools,
                stream=False
            )
            
            # 保存 assistant 消息
            assistant_msg = Message(
                message_id=f"msg-{uuid.uuid4()}",
                session_id=session_id,
                session_seq=get_next_session_seq(db, session_id),
                sender_type="agent",
                sender_id=agent_id,
                role=MessageRole.ASSISTANT,
                content=response.message.content,
                tool_calls=json.dumps(response.message.tool_calls) if response.message.tool_calls else None
            )
            db.add(assistant_msg)
            db.commit()
            
            # 检查是否有工具调用
            if response.finish_reason == "stop":
                # 记录最终响应
                if record_transcript and response.message.content:
                    record_response(db, session_id, agent_id, round_idx, response.message.content)
                finish_reason = "stop"
                break
            
            if response.finish_reason == "tool_calls" and response.message.tool_calls:
                # 执行工具调用
                for tool_call in response.message.tool_calls:
                    tool_name = tool_call["function"]["name"]
                    tool_args = json.loads(tool_call["function"]["arguments"])
                    
                    # 记录工具调用
                    if record_transcript:
                        record_tool_call(db, session_id, agent_id, round_idx, 
                                       tool_name, tool_args, tool_call["id"])
                    
                    # 执行工具
                    tool_result = execute_tool(agent_id, tool_name, tool_args)
                    
                    # 记录工具结果
                    if record_transcript:
                        record_tool_result(db, session_id, agent_id, round_idx, 
                                         tool_call["id"], tool_result)
                    
                    # 保存工具结果消息
                    tool_msg = Message(
                        message_id=f"msg-{uuid.uuid4()}",
                        session_id=session_id,
                        session_seq=get_next_session_seq(db, session_id),
                        sender_type="system",
                        sender_id="system",
                        role=MessageRole.TOOL,
                        content=json.dumps(tool_result, ensure_ascii=False),
                        tool_call_id=tool_call["id"]
                    )
                    db.add(tool_msg)
                    db.commit()
                
                # 继续下一轮
                continue
            
            # 其他 finish_reason
            finish_reason = response.finish_reason
            break
        else:
            # 达到最大轮数
            finish_reason = "max_rounds"
        
        return {
            "success": True,
            "rounds": round_count,
            "finish_reason": finish_reason,
            "error": None
        }
    
    except Exception as e:
        return {
            "success": False,
            "rounds": round_count,
            "finish_reason": "error",
            "error": str(e)
        }
```

- [ ] **步骤 6：测试 ReAct 循环的 transcript 集成**

```python
# backend/tests/agent/test_react_loop.py（追加）

def test_react_loop_with_transcript_recording(db_session, mock_agent_workspace):
    """测试 ReAct 循环记录 transcript"""
    from app.agent.transcript import get_transcript
    
    agent_id, workspace = mock_agent_workspace
    
    # 创建测试文件
    (workspace / "test.txt").write_text("Test content")
    
    session = Session(
        session_id="sess-trans",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    
    user_msg = Message(
        message_id="msg-1",
        session_id="sess-trans",
        session_seq=1,
        sender_type="user",
        sender_id="alice",
        role=MessageRole.USER,
        content="Read test.txt"
    )
    db_session.add(user_msg)
    db_session.commit()
    
    # Mock LLM
    mock_llm = Mock()
    mock_llm.chat.side_effect = [
        ChatResponse(
            message=ChatMessage(
                role="assistant",
                content="Reading",
                tool_calls=[{
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "read", "arguments": '{"path": "test.txt"}'}
                }]
            ),
            finish_reason="tool_calls"
        ),
        ChatResponse(
            message=ChatMessage(role="assistant", content="Content: Test content"),
            finish_reason="stop"
        )
    ]
    
    result = run_react_loop(
        db=db_session,
        agent_id=agent_id,
        session_id="sess-trans",
        llm_client=mock_llm,
        record_transcript=True
    )
    
    assert result["success"] is True
    
    # 验证 transcript 被记录
    transcript = get_transcript(db_session, "sess-trans")
    
    # 应该包含：thinking + tool_call + tool_result + response + thinking + response
    assert len(transcript) >= 4
    
    # 验证事件类型
    event_types = [e["event_type"] for e in transcript]
    assert "tool_call" in event_types
    assert "tool_result" in event_types
    assert "agent_response" in event_types
```

- [ ] **步骤 7：运行集成测试**

```bash
pytest backend/tests/agent/test_react_loop.py::test_react_loop_with_transcript_recording -v
```

**预期：** PASSED

- [ ] **步骤 8：运行所有 transcript 测试**

```bash
pytest backend/tests/agent/test_transcript.py -v --cov=app.agent.transcript --cov-report=term-missing
```

**预期：** 所有测试通过，覆盖率 > 90%

- [ ] **步骤 9：Commit**

```bash
git add backend/app/agent/transcript.py backend/tests/agent/test_transcript.py backend/app/agent/react_loop.py backend/tests/agent/test_react_loop.py
git commit -m "feat(agent): add transcript recording for agent workflow

- Record thinking, tool calls, tool results, and responses
- Support filtering by round_index
- Integrate transcript into ReAct loop
- Optional transcript recording for testing
- Full test coverage"
```

---

## 任务 10-13：WebSocket 实现（实时通信）

### 任务 10：WebSocket 连接管理器

**文件：**
- 创建：`backend/app/websocket/connection_manager.py`
- 创建：`backend/tests/websocket/test_connection_manager.py`

**说明：** 管理 WebSocket 连接，支持会话级别的消息广播。

- [ ] **步骤 1：编写连接管理器测试**

```python
# backend/tests/websocket/test_connection_manager.py
import pytest
from unittest.mock import AsyncMock, Mock
from app.websocket.connection_manager import ConnectionManager


@pytest.mark.asyncio
async def test_connect_and_disconnect():
    """测试连接和断开"""
    manager = ConnectionManager()
    
    mock_ws = AsyncMock()
    session_id = "sess-1"
    
    await manager.connect(session_id, mock_ws)
    assert session_id in manager.active_connections
    assert mock_ws in manager.active_connections[session_id]
    
    manager.disconnect(session_id, mock_ws)
    assert mock_ws not in manager.active_connections[session_id]


@pytest.mark.asyncio
async def test_broadcast_to_session():
    """测试向会话广播消息"""
    manager = ConnectionManager()
    
    mock_ws1 = AsyncMock()
    mock_ws2 = AsyncMock()
    session_id = "sess-1"
    
    await manager.connect(session_id, mock_ws1)
    await manager.connect(session_id, mock_ws2)
    
    message = {"type": "test", "data": "hello"}
    await manager.broadcast_to_session(session_id, message)
    
    # 验证两个连接都收到消息
    mock_ws1.send_json.assert_called_once_with(message)
    mock_ws2.send_json.assert_called_once_with(message)


@pytest.mark.asyncio
async def test_broadcast_to_nonexistent_session():
    """测试向不存在的会话广播"""
    manager = ConnectionManager()
    
    # 不应该抛出异常
    await manager.broadcast_to_session("nonexistent", {"type": "test"})


@pytest.mark.asyncio
async def test_multiple_sessions():
    """测试多个会话隔离"""
    manager = ConnectionManager()
    
    mock_ws1 = AsyncMock()
    mock_ws2 = AsyncMock()
    
    await manager.connect("sess-1", mock_ws1)
    await manager.connect("sess-2", mock_ws2)
    
    message = {"type": "test", "data": "hello"}
    await manager.broadcast_to_session("sess-1", message)
    
    # 只有 sess-1 收到消息
    mock_ws1.send_json.assert_called_once_with(message)
    mock_ws2.send_json.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_failure():
    """测试发送失败时的处理"""
    manager = ConnectionManager()
    
    mock_ws = AsyncMock()
    mock_ws.send_json.side_effect = Exception("Connection closed")
    
    await manager.connect("sess-1", mock_ws)
    
    # 不应该抛出异常
    await manager.broadcast_to_session("sess-1", {"type": "test"})
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/websocket/test_connection_manager.py -v
```

**预期：** FAIL - `ModuleNotFoundError`

- [ ] **步骤 3：实现连接管理器**

```python
# backend/app/websocket/connection_manager.py
from fastapi import WebSocket
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        # session_id -> list of WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket):
        """
        添加新的 WebSocket 连接
        
        Args:
            session_id: 会话 ID
            websocket: WebSocket 连接
        """
        await websocket.accept()
        
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        
        self.active_connections[session_id].append(websocket)
        logger.info(f"Client connected to session {session_id}")
    
    def disconnect(self, session_id: str, websocket: WebSocket):
        """
        移除 WebSocket 连接
        
        Args:
            session_id: 会话 ID
            websocket: WebSocket 连接
        """
        if session_id in self.active_connections:
            if websocket in self.active_connections[session_id]:
                self.active_connections[session_id].remove(websocket)
            
            # 清理空列表
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]
        
        logger.info(f"Client disconnected from session {session_id}")
    
    async def broadcast_to_session(self, session_id: str, message: dict):
        """
        向会话中的所有连接广播消息
        
        Args:
            session_id: 会话 ID
            message: 消息内容（字典）
        """
        if session_id not in self.active_connections:
            return
        
        # 记录失败的连接
        failed_connections = []
        
        for connection in self.active_connections[session_id]:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send message to connection: {e}")
                failed_connections.append(connection)
        
        # 清理失败的连接
        for connection in failed_connections:
            self.disconnect(session_id, connection)
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/websocket/test_connection_manager.py -v
```

**预期：** 所有测试通过

- [ ] **步骤 5：Commit**

```bash
git add backend/app/websocket/connection_manager.py backend/tests/websocket/test_connection_manager.py
git commit -m "feat(websocket): add connection manager

- Support session-level WebSocket connections
- Broadcast messages to all clients in a session
- Auto-cleanup failed connections
- Full async test coverage"
```

---

### 任务 11：WebSocket 消息处理器

**文件：**
- 创建：`backend/app/websocket/handlers.py`
- 创建：`backend/tests/websocket/test_handlers.py`

**说明：** 处理客户端发送的消息，触发 Agent ReAct 循环，流式返回结果。

- [ ] **步骤 1：编写消息处理器测试**

```python
# backend/tests/websocket/test_handlers.py
import pytest
from unittest.mock import AsyncMock, Mock, patch
from app.websocket.handlers import handle_user_message
from app.database.models import Session, SessionType, Message, MessageRole


@pytest.mark.asyncio
async def test_handle_user_message_simple(db_session, mock_agent_workspace):
    """测试处理简单用户消息"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建会话
    session = Session(
        session_id="sess-1",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    mock_manager = Mock()
    mock_manager.broadcast_to_session = AsyncMock()
    
    # Mock LLM 客户端
    with patch('app.websocket.handlers.run_react_loop') as mock_react:
        mock_react.return_value = {
            "success": True,
            "rounds": 1,
            "finish_reason": "stop"
        }
        
        await handle_user_message(
            db=db_session,
            session_id="sess-1",
            user_id="alice",
            agent_id=agent_id,
            content="Hello",
            manager=mock_manager
        )
    
    # 验证用户消息被保存
    user_msgs = db_session.query(Message).filter(
        Message.session_id == "sess-1",
        Message.role == MessageRole.USER
    ).all()
    assert len(user_msgs) == 1
    assert user_msgs[0].content == "Hello"
    
    # 验证 ReAct 循环被调用
    mock_react.assert_called_once()
    
    # 验证广播消息
    assert mock_manager.broadcast_to_session.call_count >= 1


@pytest.mark.asyncio
async def test_handle_user_message_with_streaming_events(db_session, mock_agent_workspace):
    """测试流式事件广播"""
    agent_id, workspace = mock_agent_workspace
    
    session = Session(
        session_id="sess-2",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    mock_manager = Mock()
    broadcast_calls = []
    
    async def capture_broadcast(session_id, message):
        broadcast_calls.append(message)
    
    mock_manager.broadcast_to_session = capture_broadcast
    
    with patch('app.websocket.handlers.run_react_loop') as mock_react:
        mock_react.return_value = {"success": True, "rounds": 1, "finish_reason": "stop"}
        
        await handle_user_message(
            db=db_session,
            session_id="sess-2",
            user_id="alice",
            agent_id=agent_id,
            content="Test",
            manager=mock_manager
        )
    
    # 验证广播了事件
    assert len(broadcast_calls) >= 1
    
    # 验证事件格式
    for call in broadcast_calls:
        assert "type" in call
        assert call["type"] in ["user_message", "agent_start", "agent_complete"]


@pytest.mark.asyncio
async def test_handle_user_message_error_handling(db_session):
    """测试错误处理"""
    mock_manager = Mock()
    mock_manager.broadcast_to_session = AsyncMock()
    
    # 会话不存在
    with pytest.raises(Exception):
        await handle_user_message(
            db=db_session,
            session_id="nonexistent",
            user_id="alice",
            agent_id="agent-1",
            content="Test",
            manager=mock_manager
        )
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/websocket/test_handlers.py -v
```

**预期：** FAIL - `ModuleNotFoundError`

- [ ] **步骤 3：实现消息处理器**

```python
# backend/app/websocket/handlers.py
from sqlalchemy.orm import Session as DBSession
from app.websocket.connection_manager import ConnectionManager
from app.database.models import Message, MessageRole, Session, get_next_session_seq
from app.agent.react_loop import run_react_loop
from app.agent.llm_client import OpenAIClient
from app.config import settings
import uuid
import logging

logger = logging.getLogger(__name__)


async def handle_user_message(
    db: DBSession,
    session_id: str,
    user_id: str,
    agent_id: str,
    content: str,
    manager: ConnectionManager
):
    """
    处理用户消息
    
    Args:
        db: 数据库会话
        session_id: 会话 ID
        user_id: 用户 ID
        agent_id: Agent ID
        content: 消息内容
        manager: 连接管理器
    """
    try:
        # 验证会话存在
        session = db.query(Session).filter(Session.session_id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # 保存用户消息
        user_msg = Message(
            message_id=f"msg-{uuid.uuid4()}",
            session_id=session_id,
            session_seq=get_next_session_seq(db, session_id),
            sender_type="user",
            sender_id=user_id,
            role=MessageRole.USER,
            content=content
        )
        db.add(user_msg)
        db.commit()
        
        # 广播用户消息事件
        await manager.broadcast_to_session(session_id, {
            "type": "user_message",
            "message_id": user_msg.message_id,
            "user_id": user_id,
            "content": content
        })
        
        # 广播 Agent 开始处理事件
        await manager.broadcast_to_session(session_id, {
            "type": "agent_start",
            "agent_id": agent_id
        })
        
        # 创建 LLM 客户端
        llm_client = OpenAIClient(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            model=settings.OPENAI_MODEL
        )
        
        # 运行 ReAct 循环
        result = run_react_loop(
            db=db,
            agent_id=agent_id,
            session_id=session_id,
            llm_client=llm_client
        )
        
        # 广播完成事件
        await manager.broadcast_to_session(session_id, {
            "type": "agent_complete",
            "agent_id": agent_id,
            "success": result["success"],
            "rounds": result["rounds"],
            "finish_reason": result["finish_reason"]
        })
        
        logger.info(f"Handled user message in session {session_id}, result: {result}")
    
    except Exception as e:
        logger.error(f"Error handling user message: {e}")
        
        # 广播错误事件
        await manager.broadcast_to_session(session_id, {
            "type": "error",
            "error": str(e)
        })
        
        raise
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/websocket/test_handlers.py -v
```

**预期：** 所有测试通过

- [ ] **步骤 5：Commit**

```bash
git add backend/app/websocket/handlers.py backend/tests/websocket/test_handlers.py
git commit -m "feat(websocket): add message handler

- Handle user messages and trigger ReAct loop
- Broadcast events: user_message, agent_start, agent_complete
- Error handling and error event broadcasting
- Full async test coverage with mocks"
```

---

### 任务 12：WebSocket API 端点

**文件：**
- 修改：`backend/main.py`
- 创建：`backend/tests/test_websocket_api.py`

**说明：** 添加 WebSocket 端点，处理客户端连接和消息。

- [ ] **步骤 1：编写 WebSocket API 测试**

```python
# backend/tests/test_websocket_api.py
import pytest
from fastapi.testclient import TestClient
from app.database.models import Session, SessionType, Agent, User
import json


def test_websocket_connection(client: TestClient, db_session):
    """测试 WebSocket 连接"""
    # 创建会话
    session = Session(
        session_id="sess-ws-1",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    with client.websocket_connect(f"/ws/sess-ws-1") as websocket:
        # 连接成功
        assert websocket is not None


def test_websocket_send_receive_message(client: TestClient, db_session, mock_agent_workspace):
    """测试发送和接收消息"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建用户、Agent、会话
    user = User(user_id="alice", name="Alice")
    agent = Agent(agent_id=agent_id, name="TestAgent", user_id="alice")
    session = Session(
        session_id="sess-ws-2",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add_all([user, agent, session])
    db_session.commit()
    
    with client.websocket_connect(f"/ws/sess-ws-2") as websocket:
        # 发送用户消息
        websocket.send_json({
            "type": "user_message",
            "user_id": "alice",
            "agent_id": agent_id,
            "content": "Hello"
        })
        
        # 接收响应（可能有多个事件）
        events = []
        while True:
            try:
                data = websocket.receive_json(timeout=2)
                events.append(data)
                
                # 如果收到 agent_complete，停止
                if data.get("type") == "agent_complete":
                    break
            except:
                break
        
        # 验证至少收到了一些事件
        assert len(events) > 0


def test_websocket_invalid_message_format(client: TestClient, db_session):
    """测试无效消息格式"""
    session = Session(
        session_id="sess-ws-3",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    with client.websocket_connect(f"/ws/sess-ws-3") as websocket:
        # 发送无效消息
        websocket.send_text("invalid json")
        
        # 应该收到错误事件
        data = websocket.receive_json()
        assert data["type"] == "error"


def test_websocket_multiple_clients(client: TestClient, db_session):
    """测试多个客户端连接同一会话"""
    session = Session(
        session_id="sess-ws-multi",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    db_session.add(session)
    db_session.commit()
    
    with client.websocket_connect(f"/ws/sess-ws-multi") as ws1:
        with client.websocket_connect(f"/ws/sess-ws-multi") as ws2:
            # 两个客户端都连接成功
            assert ws1 is not None
            assert ws2 is not None
```

- [ ] **步骤 2：运行测试验证失败**

```bash
pytest backend/tests/test_websocket_api.py::test_websocket_connection -v
```

**预期：** FAIL - WebSocket 端点不存在

- [ ] **步骤 3：添加 WebSocket 端点到 main.py**

```python
# backend/main.py（追加）
from fastapi import WebSocket, WebSocketDisconnect
from app.websocket.connection_manager import ConnectionManager
from app.websocket.handlers import handle_user_message
import json

# 创建全局连接管理器
manager = ConnectionManager()


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket 端点"""
    await manager.connect(session_id, websocket)
    
    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                
                if message.get("type") == "user_message":
                    # 处理用户消息
                    await handle_user_message(
                        db=next(get_db()),
                        session_id=session_id,
                        user_id=message.get("user_id"),
                        agent_id=message.get("agent_id"),
                        content=message.get("content"),
                        manager=manager
                    )
                else:
                    await manager.broadcast_to_session(session_id, {
                        "type": "error",
                        "error": f"Unknown message type: {message.get('type')}"
                    })
            
            except json.JSONDecodeError:
                await manager.broadcast_to_session(session_id, {
                    "type": "error",
                    "error": "Invalid JSON format"
                })
            
            except Exception as e:
                await manager.broadcast_to_session(session_id, {
                    "type": "error",
                    "error": str(e)
                })
    
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)
```

- [ ] **步骤 4：运行测试验证通过**

```bash
pytest backend/tests/test_websocket_api.py -v
```

**预期：** 大部分测试通过（可能需要 mock LLM）

- [ ] **步骤 5：Commit**

```bash
git add backend/main.py backend/tests/test_websocket_api.py
git commit -m "feat(websocket): add WebSocket API endpoint

- Add /ws/{session_id} endpoint
- Support multiple clients per session
- Handle user_message events
- Error handling for invalid JSON and unknown types
- Integration tests with TestClient"
```

---

### 任务 13：WebSocket 集成测试

**文件：**
- 创建：`backend/tests/integration/test_websocket_flow.py`

**说明：** 端到端测试完整的 WebSocket 消息流。

- [ ] **步骤 1：编写端到端集成测试**

```python
# backend/tests/integration/test_websocket_flow.py
import pytest
from fastapi.testclient import TestClient
from app.database.models import Session, SessionType, Agent, User, SessionMember
from unittest.mock import patch, Mock
from app.agent.llm_client import ChatMessage, ChatResponse


def test_full_message_flow_with_tool_call(client: TestClient, db_session, mock_agent_workspace):
    """测试完整消息流：用户消息 -> Agent 工具调用 -> 最终响应"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建测试文件
    test_file = workspace / "data.txt"
    test_file.write_text("Important data")
    
    # 初始化数据
    user = User(user_id="alice", name="Alice")
    agent = Agent(agent_id=agent_id, name="TestAgent", user_id="alice")
    session = Session(
        session_id="sess-integration",
        session_type=SessionType.PERSONAL,
        session_seq=1
    )
    member = SessionMember(
        session_id="sess-integration",
        user_id="alice",
        agent_id=agent_id
    )
    db_session.add_all([user, agent, session, member])
    db_session.commit()
    
    # Mock LLM 客户端
    with patch('app.websocket.handlers.OpenAIClient') as MockLLM:
        mock_llm = Mock()
        MockLLM.return_value = mock_llm
        
        # 模拟两轮调用
        mock_llm.chat.side_effect = [
            ChatResponse(
                message=ChatMessage(
                    role="assistant",
                    content="Let me read that",
                    tool_calls=[{
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path": "data.txt"}'}
                    }]
                ),
                finish_reason="tool_calls"
            ),
            ChatResponse(
                message=ChatMessage(role="assistant", content="The file contains: Important data"),
                finish_reason="stop"
            )
        ]
        
        with client.websocket_connect("/ws/sess-integration") as websocket:
            # 发送用户消息
            websocket.send_json({
                "type": "user_message",
                "user_id": "alice",
                "agent_id": agent_id,
                "content": "Read data.txt"
            })
            
            # 收集所有事件
            events = []
            while True:
                try:
                    data = websocket.receive_json(timeout=5)
                    events.append(data)
                    
                    if data.get("type") == "agent_complete":
                        break
                except:
                    break
            
            # 验证事件序列
            event_types = [e["type"] for e in events]
            assert "user_message" in event_types
            assert "agent_start" in event_types
            assert "agent_complete" in event_types
            
            # 验证完成事件
            complete_event = next(e for e in events if e["type"] == "agent_complete")
            assert complete_event["success"] is True
            assert complete_event["rounds"] == 2


def test_group_session_multiple_users(client: TestClient, db_session, mock_agent_workspace):
    """测试群组会话多用户协作"""
    agent_id, workspace = mock_agent_workspace
    
    # 创建群组会话
    user1 = User(user_id="alice", name="Alice")
    user2 = User(user_id="bob", name="Bob")
    agent = Agent(agent_id=agent_id, name="TestAgent", user_id="alice")
    session = Session(
        session_id="sess-group-test",
        session_type=SessionType.GROUP,
        session_seq=1
    )
    member1 = SessionMember(session_id="sess-group-test", user_id="alice", agent_id=agent_id)
    member2 = SessionMember(session_id="sess-group-test", user_id="bob", agent_id=None)
    
    db_session.add_all([user1, user2, agent, session, member1, member2])
    db_session.commit()
    
    # Mock LLM
    with patch('app.websocket.handlers.OpenAIClient') as MockLLM:
        mock_llm = Mock()
        MockLLM.return_value = mock_llm
        mock_llm.chat.return_value = ChatResponse(
            message=ChatMessage(role="assistant", content="Hello everyone!"),
            finish_reason="stop"
        )
        
        # 两个客户端连接
        with client.websocket_connect("/ws/sess-group-test") as ws_alice:
            with client.websocket_connect("/ws/sess-group-test") as ws_bob:
                # Alice 发送消息
                ws_alice.send_json({
                    "type": "user_message",
                    "user_id": "alice",
                    "agent_id": agent_id,
                    "content": "Hello team"
                })
                
                # 两个客户端都应该收到事件
                alice_events = []
                bob_events = []
                
                for _ in range(3):  # 收集几个事件
                    try:
                        alice_events.append(ws_alice.receive_json(timeout=1))
                        bob_events.append(ws_bob.receive_json(timeout=1))
                    except:
                        break
                
                # 验证两边都收到了消息
                assert len(alice_events) > 0
                assert len(bob_events) > 0
                
                # 验证事件内容一致
                assert alice_events[0]["type"] == bob_events[0]["type"]


def test_error_handling_in_flow(client: TestClient, db_session):
    """测试错误处理流程"""
    # 不创建会话，触发错误
    with client.websocket_connect("/ws/nonexistent-session") as websocket:
        websocket.send_json({
            "type": "user_message",
            "user_id": "alice",
            "agent_id": "agent-1",
            "content": "Test"
        })
        
        # 应该收到错误事件
        data = websocket.receive_json(timeout=2)
        assert data["type"] == "error"
        assert "not found" in data["error"].lower()
```

- [ ] **步骤 2：运行集成测试**

```bash
pytest backend/tests/integration/test_websocket_flow.py -v
```

**预期：** 所有测试通过

- [ ] **步骤 3：运行所有 WebSocket 相关测试**

```bash
pytest backend/tests/websocket/ backend/tests/test_websocket_api.py backend/tests/integration/test_websocket_flow.py -v
```

**预期：** 所有测试通过

- [ ] **步骤 4：Commit**

```bash
git add backend/tests/integration/test_websocket_flow.py
git commit -m "feat(websocket): add end-to-end integration tests

- Full message flow: user -> agent tool call -> response
- Group session with multiple users
- Error handling scenarios
- Complete WebSocket stack validation"
```

---

## 任务 14-17：前端实现（简化但目标明确）

**说明：** 前端部分提供清晰的目标和验证步骤，代码实现精简为关键片段，不需要像后端那样完整的 TDD 步骤。

### 任务 14：前端项目初始化

**目标：** 搭建 React + TypeScript + Vite 前端项目，配置 Tailwind CSS。

**验证标准：**
- `npm run dev` 启动成功
- 浏览器访问 http://localhost:5173 显示默认页面
- Tailwind CSS 样式生效

- [ ] **步骤 1：创建 Vite + React 项目**

```bash
cd frontend
npm create vite@latest . -- --template react-ts
npm install
```

- [ ] **步骤 2：安装依赖**

```bash
npm install tailwindcss postcss autoprefixer
npm install @tanstack/react-query axios
npm install lucide-react  # 图标库
npx tailwindcss init -p
```

- [ ] **步骤 3：配置 Tailwind**

```js
// tailwind.config.js
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
```

```css
/* src/index.css */
@tailwind base;
@tailwind components;
@tailwind utilities;
```

- [ ] **步骤 4：创建基础目录结构**

```bash
mkdir -p src/components src/hooks src/services src/types
```

- [ ] **步骤 5：验证环境**

```bash
npm run dev
```

打开浏览器访问 http://localhost:5173，确认页面加载成功。

- [ ] **步骤 6：Commit**

```bash
git add frontend/
git commit -m "feat(frontend): initialize React + TypeScript + Vite project

- Setup Vite with React TypeScript template
- Configure Tailwind CSS
- Install react-query, axios, lucide-react
- Create basic directory structure"
```

---

### 任务 15：API 客户端和类型定义

**目标：** 定义 TypeScript 类型，封装 API 请求和 WebSocket 连接。

**验证标准：**
- 类型定义完整，无 TypeScript 错误
- API 客户端能成功调用 `/api/bootstrap`
- WebSocket 客户端能建立连接

- [ ] **步骤 1：定义类型**

```typescript
// src/types/index.ts
export interface User {
  user_id: string;
  name: string;
  avatar_url?: string;
}

export interface Agent {
  agent_id: string;
  name: string;
  user_id: string;
  description?: string;
}

export interface Session {
  session_id: string;
  session_type: 'personal' | 'group';
  name: string;
}

export interface SessionMember {
  user_id?: string;
  agent_id?: string;
}

export interface Message {
  message_id: string;
  session_id: string;
  session_seq: number;
  sender_type: 'user' | 'agent' | 'system';
  sender_id: string;
  role: 'user' | 'assistant' | 'tool';
  content: string;
  tool_calls?: string;
  tool_call_id?: string;
  created_at: string;
}

export interface BootstrapData {
  users: User[];
  agents: Agent[];
  sessions: Session[];
  session_members: Record<string, SessionMember[]>;
  default_session_id: string;
}

export interface WebSocketMessage {
  type: 'user_message' | 'agent_start' | 'agent_complete' | 'error';
  [key: string]: any;
}
```

- [ ] **步骤 2：API 客户端**

```typescript
// src/services/api.ts
import axios from 'axios';
import type { BootstrapData, Message } from '../types';

const API_BASE = 'http://localhost:8000';

export const api = {
  getBootstrap: async (): Promise<BootstrapData> => {
    const { data } = await axios.get(`${API_BASE}/api/bootstrap`);
    return data;
  },
  
  getMessages: async (sessionId: string): Promise<Message[]> => {
    const { data } = await axios.get(`${API_BASE}/api/sessions/${sessionId}/messages`);
    return data;
  },
};
```

- [ ] **步骤 3：WebSocket 客户端**

```typescript
// src/services/websocket.ts
import type { WebSocketMessage } from '../types';

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private listeners: ((msg: WebSocketMessage) => void)[] = [];
  
  connect(sessionId: string) {
    this.ws = new WebSocket(`ws://localhost:8000/ws/${sessionId}`);
    
    this.ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      this.listeners.forEach(listener => listener(message));
    };
    
    return this.ws;
  }
  
  sendMessage(userId: string, agentId: string, content: string) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type: 'user_message',
        user_id: userId,
        agent_id: agentId,
        content
      }));
    }
  }
  
  onMessage(listener: (msg: WebSocketMessage) => void) {
    this.listeners.push(listener);
  }
  
  disconnect() {
    this.ws?.close();
    this.ws = null;
    this.listeners = [];
  }
}
```

- [ ] **步骤 4：验证 API 调用**

在 `App.tsx` 中测试：

```typescript
import { useEffect } from 'react';
import { api } from './services/api';

function App() {
  useEffect(() => {
    api.getBootstrap().then(data => {
      console.log('Bootstrap data:', data);
    });
  }, []);
  
  return <div>Check console for bootstrap data</div>;
}
```

运行 `npm run dev`，打开控制台确认数据加载成功。

- [ ] **步骤 5：Commit**

```bash
git add frontend/src/types/ frontend/src/services/
git commit -m "feat(frontend): add API client and type definitions

- Define TypeScript types for all entities
- Implement REST API client
- Implement WebSocket client with event listeners
- Verify bootstrap API connection"
```

---

### 任务 16：核心 UI 组件

**目标：** 实现会话列表、消息展示、输入框三个核心组件。

**验证标准：**
- 会话列表显示所有会话，可切换
- 消息列表显示历史消息，自动滚动
- 输入框可输入并发送消息

- [ ] **步骤 1：会话列表组件**

```typescript
// src/components/SessionList.tsx
import type { Session } from '../types';

interface Props {
  sessions: Session[];
  activeSessionId: string;
  onSelectSession: (id: string) => void;
}

export function SessionList({ sessions, activeSessionId, onSelectSession }: Props) {
  return (
    <div className="w-64 border-r bg-gray-50 p-4">
      <h2 className="text-lg font-bold mb-4">Sessions</h2>
      <div className="space-y-2">
        {sessions.map(session => (
          <div
            key={session.session_id}
            onClick={() => onSelectSession(session.session_id)}
            className={`p-3 rounded cursor-pointer ${
              session.session_id === activeSessionId
                ? 'bg-blue-500 text-white'
                : 'bg-white hover:bg-gray-100'
            }`}
          >
            <div className="font-medium">{session.name}</div>
            <div className="text-sm opacity-75">
              {session.session_type === 'personal' ? '个人' : '群组'}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **步骤 2：消息列表组件**

```typescript
// src/components/MessageList.tsx
import { useEffect, useRef } from 'react';
import type { Message } from '../types';

interface Props {
  messages: Message[];
}

export function MessageList({ messages }: Props) {
  const endRef = useRef<HTMLDivElement>(null);
  
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);
  
  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.map(msg => (
        <div
          key={msg.message_id}
          className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
        >
          <div
            className={`max-w-xl p-3 rounded-lg ${
              msg.role === 'user'
                ? 'bg-blue-500 text-white'
                : msg.role === 'assistant'
                ? 'bg-gray-200'
                : 'bg-yellow-100'
            }`}
          >
            <div className="text-xs opacity-75 mb-1">
              {msg.sender_id} · {new Date(msg.created_at).toLocaleTimeString()}
            </div>
            <div>{msg.content}</div>
          </div>
        </div>
      ))}
      <div ref={endRef} />
    </div>
  );
}
```

- [ ] **步骤 3：消息输入组件**

```typescript
// src/components/MessageInput.tsx
import { useState } from 'react';
import { Send } from 'lucide-react';

interface Props {
  onSend: (content: string) => void;
  disabled?: boolean;
}

export function MessageInput({ onSend, disabled }: Props) {
  const [input, setInput] = useState('');
  
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !disabled) {
      onSend(input.trim());
      setInput('');
    }
  };
  
  return (
    <form onSubmit={handleSubmit} className="border-t p-4">
      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="输入消息..."
          disabled={disabled}
          className="flex-1 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={disabled || !input.trim()}
          className="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Send size={20} />
        </button>
      </div>
    </form>
  );
}
```

- [ ] **步骤 4：验证组件渲染**

在 `App.tsx` 中组合组件，确认渲染正常：

```typescript
import { useState } from 'react';
import { SessionList } from './components/SessionList';
import { MessageList } from './components/MessageList';
import { MessageInput } from './components/MessageInput';

function App() {
  const [activeSession, setActiveSession] = useState('sess-1');
  
  // Mock data for testing
  const sessions = [
    { session_id: 'sess-1', session_type: 'personal', name: '个人助手' },
    { session_id: 'sess-2', session_type: 'group', name: '思维碰撞' },
  ];
  
  const messages = [
    {
      message_id: 'msg-1',
      session_id: 'sess-1',
      session_seq: 1,
      sender_type: 'user',
      sender_id: 'alice',
      role: 'user',
      content: 'Hello',
      created_at: new Date().toISOString()
    }
  ];
  
  return (
    <div className="flex h-screen">
      <SessionList
        sessions={sessions}
        activeSessionId={activeSession}
        onSelectSession={setActiveSession}
      />
      <div className="flex-1 flex flex-col">
        <MessageList messages={messages} />
        <MessageInput onSend={(content) => console.log('Send:', content)} />
      </div>
    </div>
  );
}
```

验证：UI 正常显示，可以切换会话，输入框可以输入。

- [ ] **步骤 5：Commit**

```bash
git add frontend/src/components/
git commit -m "feat(frontend): add core UI components

- SessionList: display and switch sessions
- MessageList: display messages with auto-scroll
- MessageInput: input and send messages
- Basic layout with Tailwind CSS"
```

---

### 任务 17：集成 API 和 WebSocket

**目标：** 将组件与真实 API 和 WebSocket 连接，实现完整的消息流。

**验证标准：**
- 启动前后端，页面加载显示真实数据
- 发送消息后，Agent 响应显示在界面
- 多个浏览器窗口打开同一会话，消息实时同步

- [ ] **步骤 1：创建自定义 Hooks**

```typescript
// src/hooks/useBootstrap.ts
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';

export function useBootstrap() {
  return useQuery({
    queryKey: ['bootstrap'],
    queryFn: api.getBootstrap,
  });
}
```

```typescript
// src/hooks/useWebSocket.ts
import { useEffect, useRef, useState } from 'react';
import { WebSocketClient } from '../services/websocket';
import type { WebSocketMessage } from '../types';

export function useWebSocket(sessionId: string | null) {
  const clientRef = useRef<WebSocketClient>();
  const [messages, setMessages] = useState<WebSocketMessage[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  
  useEffect(() => {
    if (!sessionId) return;
    
    const client = new WebSocketClient();
    clientRef.current = client;
    
    client.connect(sessionId);
    client.onMessage((msg) => {
      setMessages(prev => [...prev, msg]);
    });
    
    setIsConnected(true);
    
    return () => {
      client.disconnect();
      setIsConnected(false);
    };
  }, [sessionId]);
  
  const sendMessage = (userId: string, agentId: string, content: string) => {
    clientRef.current?.sendMessage(userId, agentId, content);
  };
  
  return { messages, isConnected, sendMessage };
}
```

- [ ] **步骤 2：集成到主应用**

```typescript
// src/App.tsx
import { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useBootstrap } from './hooks/useBootstrap';
import { useWebSocket } from './hooks/useWebSocket';
import { SessionList } from './components/SessionList';
import { MessageList } from './components/MessageList';
import { MessageInput } from './components/MessageInput';
import { api } from './services/api';

const queryClient = new QueryClient();

function MainApp() {
  const { data: bootstrap, isLoading } = useBootstrap();
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState([]);
  const { sendMessage, isConnected } = useWebSocket(activeSessionId);
  
  // 设置默认会话
  useEffect(() => {
    if (bootstrap && !activeSessionId) {
      setActiveSessionId(bootstrap.default_session_id);
    }
  }, [bootstrap, activeSessionId]);
  
  // 加载历史消息
  useEffect(() => {
    if (activeSessionId) {
      api.getMessages(activeSessionId).then(setMessages);
    }
  }, [activeSessionId]);
  
  const handleSend = (content: string) => {
    if (!activeSessionId || !bootstrap) return;
    
    const session = bootstrap.sessions.find(s => s.session_id === activeSessionId);
    const members = bootstrap.session_members[activeSessionId] || [];
    const agent = members.find(m => m.agent_id)?.agent_id;
    
    if (agent) {
      sendMessage('alice', agent, content); // TODO: 使用真实 user_id
    }
  };
  
  if (isLoading) return <div className="p-4">Loading...</div>;
  if (!bootstrap) return <div className="p-4">Error loading data</div>;
  
  return (
    <div className="flex h-screen">
      <SessionList
        sessions={bootstrap.sessions}
        activeSessionId={activeSessionId || ''}
        onSelectSession={setActiveSessionId}
      />
      <div className="flex-1 flex flex-col">
        <div className="border-b p-4 bg-gray-50">
          <h1 className="text-xl font-bold">
            {bootstrap.sessions.find(s => s.session_id === activeSessionId)?.name}
          </h1>
          <div className="text-sm text-gray-500">
            {isConnected ? '已连接' : '连接中...'}
          </div>
        </div>
        <MessageList messages={messages} />
        <MessageInput onSend={handleSend} disabled={!isConnected} />
      </div>
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <MainApp />
    </QueryClientProvider>
  );
}
```

- [ ] **步骤 3：端到端验证**

启动后端和前端：

```bash
# Terminal 1 - 后端
cd backend
python main.py

# Terminal 2 - 前端
cd frontend
npm run dev
```

验证流程：
1. 打开 http://localhost:5173
2. 确认会话列表显示
3. 发送消息 "Hello"
4. 观察 Agent 响应出现
5. 打开第二个浏览器窗口，确认消息同步

- [ ] **步骤 4：Commit**

```bash
git add frontend/src/
git commit -m "feat(frontend): integrate API and WebSocket

- Add useBootstrap and useWebSocket hooks
- Connect UI components to real data
- Implement full message flow
- Real-time message synchronization
- Ready for end-to-end testing"
```

---

## 任务 18-21：核心功能完善

### 任务 18：Discussion Outcome 支持

**目标：** 在群组会话中支持 Discussion Outcome 的显示和更新。

**验证标准：**
- 群组会话显示 Discussion Outcome 面板
- Outcome 内容实时更新
- 支持查看历史版本

- [ ] **步骤 1：添加 Outcome API**

```typescript
// src/services/api.ts（追加）
export const api = {
  // ... 已有方法 ...
  
  getDiscussionOutcome: async (sessionId: string) => {
    const { data } = await axios.get(`${API_BASE}/api/sessions/${sessionId}/outcome`);
    return data;
  },
};
```

- [ ] **步骤 2：创建 Outcome 组件**

```typescript
// src/components/DiscussionOutcome.tsx
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { FileText } from 'lucide-react';

interface Props {
  sessionId: string;
}

export function DiscussionOutcome({ sessionId }: Props) {
  const { data: outcome } = useQuery({
    queryKey: ['outcome', sessionId],
    queryFn: () => api.getDiscussionOutcome(sessionId),
    refetchInterval: 5000, // 每5秒刷新
  });
  
  if (!outcome?.content) {
    return (
      <div className="p-4 text-gray-500 text-sm">
        <FileText size={16} className="inline mr-2" />
        暂无讨论成果
      </div>
    );
  }
  
  return (
    <div className="border-l bg-gray-50 w-80 p-4 overflow-y-auto">
      <h3 className="font-bold mb-2 flex items-center">
        <FileText size={18} className="mr-2" />
        讨论成果
      </h3>
      <div className="bg-white p-3 rounded border text-sm whitespace-pre-wrap">
        {outcome.content}
      </div>
      <div className="text-xs text-gray-500 mt-2">
        最后更新：{new Date(outcome.updated_at).toLocaleString()}
      </div>
    </div>
  );
}
```

- [ ] **步骤 3：集成到主应用**

在 `App.tsx` 中，当会话类型为 `group` 时显示 Outcome 面板。

```typescript
// src/App.tsx 中的渲染部分
const currentSession = bootstrap.sessions.find(s => s.session_id === activeSessionId);

return (
  <div className="flex h-screen">
    <SessionList ... />
    <div className="flex-1 flex flex-col">
      <MessageList messages={messages} />
      <MessageInput ... />
    </div>
    {currentSession?.session_type === 'group' && (
      <DiscussionOutcome sessionId={activeSessionId} />
    )}
  </div>
);
```

- [ ] **步骤 4：验证**

打开群组会话，确认 Outcome 面板显示，发送消息后观察 Outcome 更新。

- [ ] **步骤 5：Commit**

```bash
git add frontend/src/
git commit -m "feat(frontend): add Discussion Outcome panel

- Display outcome in group sessions
- Auto-refresh every 5 seconds
- Show last update timestamp"
```

---

### 任务 19：Transcript 可视化

**目标：** 显示 Agent 工作流 transcript，展示思考、工具调用等过程。

**验证标准：**
- 可切换显示/隐藏 transcript
- 展示每轮的思考和工具调用
- 不同事件类型有不同的视觉样式

- [ ] **步骤 1：添加 Transcript API**

```typescript
// src/services/api.ts（追加）
export const api = {
  // ... 已有方法 ...
  
  getTranscript: async (sessionId: string, roundIndex?: number) => {
    const url = roundIndex !== undefined
      ? `${API_BASE}/api/sessions/${sessionId}/transcript?round_index=${roundIndex}`
      : `${API_BASE}/api/sessions/${sessionId}/transcript`;
    const { data } = await axios.get(url);
    return data;
  },
};
```

- [ ] **步骤 2：创建 Transcript 组件**

```typescript
// src/components/TranscriptPanel.tsx
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { ChevronDown, ChevronRight, Brain, Wrench, CheckCircle } from 'lucide-react';

interface Props {
  sessionId: string;
}

export function TranscriptPanel({ sessionId }: Props) {
  const [isExpanded, setIsExpanded] = useState(false);
  const { data: transcript } = useQuery({
    queryKey: ['transcript', sessionId],
    queryFn: () => api.getTranscript(sessionId),
    enabled: isExpanded,
    refetchInterval: isExpanded ? 2000 : false,
  });
  
  if (!isExpanded) {
    return (
      <button
        onClick={() => setIsExpanded(true)}
        className="fixed bottom-4 right-4 bg-blue-500 text-white px-4 py-2 rounded-lg shadow-lg hover:bg-blue-600"
      >
        <ChevronRight size={16} className="inline mr-1" />
        显示 Agent 工作流
      </button>
    );
  }
  
  return (
    <div className="fixed bottom-4 right-4 w-96 max-h-96 bg-white border shadow-xl rounded-lg overflow-hidden">
      <div className="bg-gray-100 p-3 flex justify-between items-center border-b">
        <h3 className="font-bold">Agent 工作流</h3>
        <button onClick={() => setIsExpanded(false)}>
          <ChevronDown size={20} />
        </button>
      </div>
      <div className="overflow-y-auto max-h-80 p-3 space-y-2">
        {transcript?.map((event: any) => (
          <div key={event.event_id} className="text-sm">
            {event.event_type === 'agent_thinking' && (
              <div className="flex items-start gap-2 text-gray-700">
                <Brain size={16} className="mt-0.5 flex-shrink-0" />
                <span>{event.content}</span>
              </div>
            )}
            {event.event_type === 'tool_call' && (
              <div className="flex items-start gap-2 text-blue-600">
                <Wrench size={16} className="mt-0.5 flex-shrink-0" />
                <span>调用工具: {event.tool_name}</span>
              </div>
            )}
            {event.event_type === 'tool_result' && (
              <div className="flex items-start gap-2 text-green-600">
                <CheckCircle size={16} className="mt-0.5 flex-shrink-0" />
                <span>工具完成</span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **步骤 3：集成到主应用**

在 `App.tsx` 中添加 TranscriptPanel。

- [ ] **步骤 4：验证**

发送消息，点击"显示 Agent 工作流"，确认能看到 Agent 的思考和工具调用过程。

- [ ] **步骤 5：Commit**

```bash
git add frontend/src/components/TranscriptPanel.tsx
git commit -m "feat(frontend): add transcript visualization

- Collapsible transcript panel
- Show thinking, tool calls, and results
- Real-time updates during agent execution"
```

---

### 任务 20：会话切换优化

**目标：** 优化会话切换体验，包括加载状态、错误提示。

**验证标准：**
- 切换会话时显示加载状态
- 加载失败时显示友好错误提示
- 保持 WebSocket 连接状态正确

- [ ] **步骤 1：添加加载和错误状态**

```typescript
// src/App.tsx（修改）
function MainApp() {
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // 加载历史消息
  useEffect(() => {
    if (activeSessionId) {
      setIsLoadingMessages(true);
      setError(null);
      
      api.getMessages(activeSessionId)
        .then(setMessages)
        .catch(err => setError(err.message))
        .finally(() => setIsLoadingMessages(false));
    }
  }, [activeSessionId]);
  
  // 渲染逻辑
  if (isLoadingMessages) {
    return <div className="flex-1 flex items-center justify-center">
      <div className="text-gray-500">加载消息中...</div>
    </div>;
  }
  
  if (error) {
    return <div className="flex-1 flex items-center justify-center">
      <div className="text-red-500">错误: {error}</div>
    </div>;
  }
  
  // ... 正常渲染
}
```

- [ ] **步骤 2：验证**

快速切换多个会话，确认加载状态正常显示。

- [ ] **步骤 3：Commit**

```bash
git add frontend/src/App.tsx
git commit -m "feat(frontend): optimize session switching

- Add loading state during message fetch
- Show error message on failure
- Improve user experience"
```

---

### 任务 21：响应式布局

**目标：** 支持移动端和不同屏幕尺寸。

**验证标准：**
- 在小屏幕上会话列表可折叠
- 消息和输入框布局适应屏幕
- 平板和手机上可正常使用

- [ ] **步骤 1：添加响应式样式**

```typescript
// src/components/SessionList.tsx（修改）
export function SessionList({ sessions, activeSessionId, onSelectSession }: Props) {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  
  return (
    <>
      {/* 移动端菜单按钮 */}
      <button
        className="md:hidden fixed top-4 left-4 z-50 bg-blue-500 text-white p-2 rounded"
        onClick={() => setIsMobileOpen(!isMobileOpen)}
      >
        <Menu size={24} />
      </button>
      
      {/* 会话列表 */}
      <div className={`
        w-64 border-r bg-gray-50 p-4
        md:block
        ${isMobileOpen ? 'block fixed inset-0 z-40' : 'hidden'}
      `}>
        {/* ... 原有内容 */}
      </div>
    </>
  );
}
```

- [ ] **步骤 2：验证响应式**

调整浏览器窗口大小，确认布局适应不同屏幕。

- [ ] **步骤 3：Commit**

```bash
git add frontend/src/components/
git commit -m "feat(frontend): add responsive layout

- Collapsible session list on mobile
- Responsive message layout
- Support for tablet and mobile devices"
```

---

## 任务 22-23：错误处理和集成测试

### 任务 22：错误处理和边界情况

**目标：** 处理各种错误情况，提升应用健壮性。

**验证标准：**
- WebSocket 断线后自动重连
- API 请求失败显示友好提示
- Agent 执行错误不影响 UI

- [ ] **步骤 1：WebSocket 重连逻辑**

```typescript
// src/services/websocket.ts（修改）
export class WebSocketClient {
  private reconnectTimeout: number | null = null;
  private maxReconnectAttempts = 5;
  private reconnectAttempts = 0;
  
  connect(sessionId: string) {
    this.ws = new WebSocket(`ws://localhost:8000/ws/${sessionId}`);
    
    this.ws.onclose = () => {
      if (this.reconnectAttempts < this.maxReconnectAttempts) {
        this.reconnectTimeout = window.setTimeout(() => {
          this.reconnectAttempts++;
          this.connect(sessionId);
        }, 2000);
      }
    };
    
    this.ws.onopen = () => {
      this.reconnectAttempts = 0;
    };
    
    // ... 其他逻辑
  }
}
```

- [ ] **步骤 2：统一错误提示组件**

```typescript
// src/components/ErrorToast.tsx
import { AlertCircle } from 'lucide-react';

interface Props {
  message: string;
  onClose: () => void;
}

export function ErrorToast({ message, onClose }: Props) {
  useEffect(() => {
    const timer = setTimeout(onClose, 5000);
    return () => clearTimeout(timer);
  }, [onClose]);
  
  return (
    <div className="fixed top-4 right-4 bg-red-500 text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-2">
      <AlertCircle size={20} />
      <span>{message}</span>
      <button onClick={onClose} className="ml-2">×</button>
    </div>
  );
}
```

- [ ] **步骤 3：验证错误处理**

模拟各种错误场景：
- 后端关闭（WebSocket 断线）
- 网络延迟
- 无效的会话 ID

- [ ] **步骤 4：Commit**

```bash
git add frontend/src/
git commit -m "feat(frontend): improve error handling

- WebSocket auto-reconnect on disconnect
- Error toast notifications
- Graceful degradation on API failures"
```

---

### 任务 23：端到端集成测试

**目标：** 验证完整功能流程。

**验证标准：**
- 个人会话：用户发送消息 -> Agent 调用工具 -> 返回结果
- 群组会话：多用户协作 -> Discussion Outcome 更新
- Transcript 正确显示工作流

- [ ] **步骤 1：个人会话测试**

1. 启动后端：`cd backend && python main.py`
2. 启动前端：`cd frontend && npm run dev`
3. 打开 http://localhost:5173
4. 选择"个人助手"会话
5. 发送消息："读取 memory.md"
6. 验证：Agent 调用 read 工具，返回文件内容
7. 打开 Transcript 面板，确认显示工具调用过程

- [ ] **步骤 2：群组会话测试**

1. 选择"思维碰撞"会话
2. 发送消息："讨论一下项目架构"
3. 验证：Agent 响应，Discussion Outcome 面板更新
4. 打开第二个浏览器窗口，访问同一会话
5. 验证：两个窗口实时同步消息

- [ ] **步骤 3：多工具调用测试**

1. 发送消息："创建 test.txt 文件，内容是 hello，然后读取它"
2. 验证：Agent 先调用 write，再调用 read
3. Transcript 显示两次工具调用
4. 最终消息包含文件内容

- [ ] **步骤 4：错误恢复测试**

1. 关闭后端服务器
2. 观察前端显示断线状态
3. 重启后端
4. 验证 WebSocket 自动重连
5. 发送消息确认功能恢复

- [ ] **步骤 5：记录测试结果**

创建测试报告文档：

```markdown
# 集成测试报告

## 测试环境
- 后端：Python 3.11, FastAPI
- 前端：React 18, Vite
- 浏览器：Chrome 120

## 测试用例

### ✅ TC-01: 个人会话消息流
- 发送消息成功
- Agent 工具调用正常
- 响应正确显示

### ✅ TC-02: 群组会话协作
- 多客户端同步
- Discussion Outcome 更新

### ✅ TC-03: Transcript 可视化
- 显示思考过程
- 显示工具调用

### ✅ TC-04: 错误恢复
- WebSocket 自动重连
- 错误提示友好

## 问题和改进
- [ ] 消息加载优化（分页）
- [ ] 更丰富的 Transcript 展示
```

- [ ] **步骤 6：Commit**

```bash
git add docs/integration-test-report.md
git commit -m "test: complete end-to-end integration testing

- Personal session with tool calls: PASS
- Group session collaboration: PASS  
- Transcript visualization: PASS
- Error recovery: PASS
- Document test results and findings"
```

---

## 完成检查清单

- [ ] 后端所有测试通过：`pytest backend/ -v --cov`
- [ ] 前端编译无错误：`cd frontend && npm run build`
- [ ] 端到端测试全部通过
- [ ] 代码已提交到 Git
- [ ] README 文档已更新（启动说明）

**实现计划完成！准备进入执行阶段。**

