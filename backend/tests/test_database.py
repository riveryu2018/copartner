# backend/tests/test_database.py
import pytest
from backend.database import get_db, User, Agent, Session, SessionMember, Message, SessionEvent, DiscussionOutcome, get_next_session_seq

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

def test_create_agent(temp_db, sample_user_data, sample_agent_data):
    """测试创建 Agent"""
    with get_db() as db:
        user = User(**sample_user_data)
        db.add(user)
        db.commit()

        agent = Agent(**sample_agent_data)
        db.add(agent)
        db.commit()

        retrieved = db.query(Agent).filter_by(id=sample_agent_data["id"]).first()
        assert retrieved is not None
        assert retrieved.name == sample_agent_data["name"]
        assert retrieved.user_id == sample_user_data["id"]

def test_agent_foreign_key_constraint(temp_db, sample_agent_data):
    """测试 Agent 的外键约束（必须有对应的 User）"""
    with pytest.raises(Exception):  # ForeignKey violation
        with get_db() as db:
            # 不创建 User，直接创建 Agent
            agent = Agent(**sample_agent_data)
            db.add(agent)
            db.commit()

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
    with get_db() as db:
        session_personal = Session(id="s1", name="个人", type="personal")
        session_group = Session(id="s2", name="群组", type="group")
        db.add_all([session_personal, session_group])
        db.commit()

        assert db.query(Session).filter_by(type="personal").count() == 1
        assert db.query(Session).filter_by(type="group").count() == 1

def test_create_session_member(temp_db):
    """测试创建 Session 成员关系"""
    with get_db() as db:
        user = User(id="user1", name="用户1")
        db.add(user)
        db.commit()

        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话1", type="group")
        db.add_all([agent, session])
        db.commit()

        member = SessionMember(session_id="sess1", user_id="user1", agent_id="agent1")
        db.add(member)
        db.commit()

        retrieved = db.query(SessionMember).filter_by(session_id="sess1").first()
        assert retrieved is not None
        assert retrieved.user_id == "user1"
        assert retrieved.agent_id == "agent1"

def test_create_message(temp_db):
    """测试创建消息"""
    with get_db() as db:
        session = Session(id="sess1", name="会话", type="group")
        db.add(session)
        db.commit()

        msg = Message(
            session_id="sess1",
            turn_id="turn1",
            author_type="human",
            author_id="user1",
            content="测试消息"
        )
        db.add(msg)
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
        db.add(user)
        db.commit()

        agent = Agent(id="agent1", user_id="user1", name="Agent1")
        session = Session(id="sess1", name="会话", type="group")
        db.add_all([agent, session])
        db.commit()

        outcome = DiscussionOutcome(
            session_id="sess1",
            content="## 结论\n测试内容",
            updated_by_agent_id="agent1"
        )
        db.add(outcome)
        db.commit()

        retrieved = db.query(DiscussionOutcome).filter_by(session_id="sess1").first()
        assert retrieved.content == "## 结论\n测试内容"
        assert retrieved.updated_by_agent_id == "agent1"

def test_discussion_outcome_unique_per_session(temp_db):
    """测试每个 Session 只能有一个 Discussion Outcome"""
    with pytest.raises(Exception):  # Unique constraint violation
        with get_db() as db:
            user = User(id="user1", name="用户1")
            db.add(user)
            db.commit()

            agent = Agent(id="agent1", user_id="user1", name="Agent1")
            session = Session(id="sess1", name="会话", type="group")
            db.add_all([agent, session])
            db.commit()

            outcome1 = DiscussionOutcome(
                session_id="sess1",
                content="结论1",
                updated_by_agent_id="agent1"
            )
            db.add(outcome1)
            db.commit()

            # 尝试插入第二个
            outcome2 = DiscussionOutcome(
                session_id="sess1",
                content="结论2",
                updated_by_agent_id="agent1"
            )
            db.add(outcome2)
            db.commit()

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


def test_init_db_backfills_team_agent_for_group_sessions(temp_db):
    """init_db 应为已有群聊回填 Team Agent，个人会话不需要。"""
    from backend.database import init_db

    with get_db() as db:
        db.add_all([
            Session(id="sess_group_team", name="团队群聊", type="group"),
            Session(id="sess_personal_team", name="个人会话", type="personal"),
        ])
        db.commit()

    init_db()

    with get_db() as db:
        group = db.query(Session).filter_by(id="sess_group_team").one()
        personal = db.query(Session).filter_by(id="sess_personal_team").one()
        team_agent = db.query(Agent).filter_by(id=group.team_agent_id).one()
        system_user = db.query(User).filter_by(id="user_team_agent").one()

    assert group.team_agent_id == "team_agent_sess_group_team"
    assert personal.team_agent_id is None
    assert team_agent.user_id == system_user.id
    assert team_agent.name == "团队群聊 Team Agent"
