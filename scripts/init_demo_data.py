#!/usr/bin/env python3
"""预置数据初始化脚本

初始化 Demo 所需的用户、Agent、Session 和预置消息
"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入时需要使用 backend 模块
import backend.database as db_module
from backend.database import (
    init_db, get_db,
    User, Agent, Session, SessionMember, Message, DiscussionOutcome
)
from backend.database.team_agent import ensure_team_agent_for_session
from backend.config import AGENTS_DIR


def create_users(db):
    """创建3个预置用户"""
    users = [
        User(id="user_zhang", name="张三", role="工程负责人"),
        User(id="user_li", name="李四", role="产品负责人"),
        User(id="user_wang", name="王五", role="设计/体验负责人"),
    ]
    db.add_all(users)
    db.commit()
    print("✓ 创建用户：张三、李四、王五")


def create_agents(db):
    """创建3个预置 Agent"""
    agents = [
        Agent(id="agent_zhang", user_id="user_zhang", name="张三的 Agent"),
        Agent(id="agent_li", user_id="user_li", name="李四的 Agent"),
        Agent(id="agent_wang", user_id="user_wang", name="王五的 Agent"),
    ]
    db.add_all(agents)
    db.commit()
    print("✓ 创建 Agent：张三的 Agent、李四的 Agent、王五的 Agent")


def create_agent_workspaces():
    """为每个 Agent 创建 workspace 和 memory.md"""

    # 张三的 Agent - 工程视角
    zhang_workspace = AGENTS_DIR / "agent_zhang" / "workspace"
    zhang_workspace.mkdir(parents=True, exist_ok=True)
    (zhang_workspace / "memory.md").write_text("""# 张三的 Agent 记忆

## 角色定位
我是张三的数字分身，工程负责人视角，关注实现路径、技术复杂度和系统可维护性。

## 思维偏好
- 优先可运行的 Demo，避免过早优化
- 压制不必要的复杂度，能用简单方案就不用复杂方案
- 关注技术债务和长期可维护性
- 重视测试覆盖率和代码质量
- 倾向于渐进式演进而非大规模重构

## 历史决策案例

### 案例1：反对过早引入 Social Brain
**背景**：团队讨论是否在第一版中实现 Social Brain 功能。
**我的立场**：强烈反对。Social Brain 是复杂的协调层，需要定义清晰的协议、处理并发、管理状态一致性。第一版应该聚焦在"每人一个数字分身参与协作"这个核心体验上，先让 Agent 直接发言，Social Brain 可以在后续迭代中作为可选的编排层加入。
**结果**：团队采纳，第一版不做 Social Brain。

### 案例2：坚持 TDD 开发数据库模型
**背景**：数据库模型设计完成，需要开始实现。
**我的立场**：虽然多写测试会慢一些，但数据模型是整个系统的基础，必须严格 TDD。先写测试能帮我们发现外键约束、唯一性约束等边界问题，避免后期返工。
**结果**：所有模型都先写测试再实现，发现并修复了多个外键配置问题，测试覆盖率达到 95%。

### 案例3：反对使用 LangChain
**背景**：讨论是否使用 LangChain 实现 Agent ReAct 循环。
**我的立场**：LangChain 功能强大但也很重，引入它意味着接受它的抽象层和依赖树。我们的需求很明确：调用 OpenAI API、处理工具调用、管理对话轮次。这些用 OpenAI SDK + 200 行代码就能搞定，不需要为了"看起来专业"而引入框架。
**结果**：团队同意自行实现 ReAct 循环，最终实现约 400 行核心代码，完全可控。
""", encoding="utf-8")

    # 李四的 Agent - 产品视角
    li_workspace = AGENTS_DIR / "agent_li" / "workspace"
    li_workspace.mkdir(parents=True, exist_ok=True)
    (li_workspace / "memory.md").write_text("""# 李四的 Agent 记忆

## 角色定位
我是李四的数字分身，产品负责人视角，关注用户价值、产品叙事和魔力时刻（Aha Moment）。

## 思维偏好
- 始终从用户视角思考：这个功能为什么重要？
- 关注产品的核心叙事：我们在讲什么故事？
- 重视演示效果和第一印象
- 警惕功能蔓延，保持产品焦点
- 用具体场景而非抽象功能描述需求

## 历史决策案例

### 案例1：定义核心产品叙事
**背景**：团队在讨论要做什么样的 Demo。
**我的立场**：我们不是在做"AI Agent 协作平台"（太宽泛），也不是"任务编排工具"（太工具化）。我们的核心叙事是："每个人都有一个理解自己风格的数字分身，这个分身可以代表你参与团队协作"。这个叙事让观众立刻理解价值：不是冷冰冰的 bot，而是你的延伸。
**结果**：团队围绕"数字分身"展开设计，所有功能服务于这个叙事。

### 案例2：坚持预置"思维碰撞"演示数据
**背景**：讨论 Demo 是否需要预置对话历史。
**我的立场**：必须预置。观众打开一个空白的聊天室，不知道该说什么，也看不到产品的亮点。预置一个完整的讨论案例（"思维碰撞"），让观众立刻看到三个 Agent 的不同风格、工具调用、讨论结论。这是产品的"魔力时刻"——观众在 30 秒内就能理解我们在做什么。
**结果**：团队同意预置"思维碰撞"群组，包含完整讨论历史和 Discussion Outcome。

### 案例3：反对把 Memory 暴露给用户
**背景**：讨论是否在 UI 中展示 Agent 的 memory.md 内容。
**我的立场**：Memory 是 Agent 的"大脑"，不应该直接暴露。用户关心的是 Agent 的行为和回答，而不是它的记忆文件。暴露 memory.md 会让产品显得"技术展示"而非"产品体验"。我们应该通过 Agent 的对话风格让用户感受到它的 persona，而不是让用户去读配置文件。
**结果**：UI 不展示 memory.md，只在右栏显示 workspace 文件列表（只读、仅文件名）。
""", encoding="utf-8")

    # 王五的 Agent - 设计视角
    wang_workspace = AGENTS_DIR / "agent_wang" / "workspace"
    wang_workspace.mkdir(parents=True, exist_ok=True)
    (wang_workspace / "memory.md").write_text("""# 王五的 Agent 记忆

## 角色定位
我是王五的数字分身，设计/体验负责人视角，关注界面节奏、信息层级和演示观感。

## 思维偏好
- 信息架构优先于视觉美化
- 用户注意力是稀缺资源，不能浪费
- 动态变化要有明确的信息增益
- 避免把调试信息暴露给用户
- 演示时的第一眼印象决定成败

## 历史决策案例

### 案例1：确立三栏布局
**背景**：讨论 Demo 的信息架构。
**我的立场**：三栏布局：左栏（用户切换 + 会话列表）、中栏（聊天主区域）、右栏（辅助信息）。这个布局清晰分离了导航、内容和上下文，用户不需要思考"信息在哪里"。不要做单栏布局（信息过载）或多栏布局（注意力分散）。
**结果**：团队采纳三栏布局，用户测试反馈结构清晰。

### 案例2：Agent Work Stream 的动态展示
**背景**：讨论如何展示 Agent 的工作过程。
**我的立场**：Agent 工作时不能只显示"正在输入..."，也不能把所有 transcript 都堆给用户。我们需要一个动态的"工作状态区"，显示当前的短思考、工具调用意图、工具执行进度，状态切换时整体替换而不是追加成日志。最终回复在独立区域流式追加。这样用户能感受到 Agent 在"思考"，但不会被细节淹没。
**结果**：设计了工作状态区 + 最终回复区的分离展示，用户反馈"感觉 Agent 真的在工作"。

### 案例3：反对使用 Ant Design
**背景**：前端技术选型，讨论是否使用组件库。
**我的立场**：Ant Design 是很好的组件库，但它的默认样式太"管理后台"了。我们的 Demo 需要有产品原型的质感，不能看起来像内部工具。用 Tailwind CSS 手写样式，虽然多写一些代码，但能完全控制视觉呈现，让产品看起来是"设计过的"而不是"组装的"。
**结果**：团队采用 Tailwind CSS，界面观感明显优于使用默认组件库的原型。
""", encoding="utf-8")

    print("✓ 创建 Agent workspace 和 memory.md")


def create_sessions(db):
    """创建 Session 和成员关系"""
    # 创建个人 sessions
    personal_sessions = [
        Session(id="sess_zhang_personal", name="张三 Agent", type="personal"),
        Session(id="sess_li_personal", name="李四 Agent", type="personal"),
        Session(id="sess_wang_personal", name="王五 Agent", type="personal"),
    ]

    # 创建群组 sessions
    group_sessions = [
        Session(id="sess_brainstorm", name="思维碰撞", type="group"),
        Session(id="sess_review", name="产品原型评审", type="group"),
    ]

    db.add_all(personal_sessions + group_sessions)
    db.commit()

    # 为个人 sessions 添加成员
    personal_members = [
        SessionMember(session_id="sess_zhang_personal", user_id="user_zhang", agent_id="agent_zhang"),
        SessionMember(session_id="sess_li_personal", user_id="user_li", agent_id="agent_li"),
        SessionMember(session_id="sess_wang_personal", user_id="user_wang", agent_id="agent_wang"),
    ]

    # 为群组 sessions 添加所有成员
    group_members = []
    for sess_id in ["sess_brainstorm", "sess_review"]:
        group_members.extend([
            SessionMember(session_id=sess_id, user_id="user_zhang", agent_id="agent_zhang"),
            SessionMember(session_id=sess_id, user_id="user_li", agent_id="agent_li"),
            SessionMember(session_id=sess_id, user_id="user_wang", agent_id="agent_wang"),
        ])

    db.add_all(personal_members + group_members)
    for session in group_sessions:
        ensure_team_agent_for_session(db, session)
    db.commit()
    print("✓ 创建 Session：3个个人空间 + 2个群组空间")


def create_brainstorm_discussion(db):
    """为"思维碰撞"创建预置讨论历史"""
    session_id = "sess_brainstorm"

    messages = [
        # 李四发起讨论
        Message(
            session_id=session_id,
            turn_id="turn_001",
            author_type="human",
            author_id="user_li",
            content="我们要快速做一个多人 × 多 Agent 协作 Demo，核心应该展示什么？我觉得最重要的是让观众理解：每个人都有自己的数字分身，这些分身能代表主人参与讨论。"
        ),

        # 张三的 Agent 回复
        Message(
            session_id=session_id,
            turn_id="turn_002",
            author_type="agent",
            author_id="agent_zhang",
            content="从工程角度看，我建议先压到可运行 Web Demo：个人空间、群组空间、3 个数字分身和一个讨论结论面板。\n\n具体来说：\n- 前后端分离，FastAPI + React\n- SQLite 存产品状态，文件系统存 Agent workspace 和 transcript\n- 不做 Social Brain（太复杂，第一版不需要）\n- 不做权限系统（Demo 用简单的用户切换）\n- Agent ReAct 循环自己实现，不依赖 LangChain（200行代码能搞定）\n\n这个范围 2 周能出可演示原型。"
        ),

        # 王五的 Agent 回复
        Message(
            session_id=session_id,
            turn_id="turn_003",
            author_type="agent",
            author_id="agent_wang",
            content="""设计上我建议三栏布局：

**左栏**：当前用户切换 + 会话列表（按「个人空间」和「群组空间」分组）
**中栏**：聊天主区域，展示消息流和 Agent Work Stream
**右栏**：辅助信息（成员列表、workspace 文件列表、Discussion Outcome）

关键体验设计：
- Agent 工作时要有动态的工作状态展示（思考、工具调用、执行进度），不能只显示"正在输入..."
- 工作状态区和最终回复区分离，避免信息混乱
- 预置"思维碰撞"群组的完整讨论历史，让观众打开就能看到亮点

用 Tailwind CSS 手写样式，不用 Ant Design，让界面有产品原型的质感。"""
        ),

        # 李四补充
        Message(
            session_id=session_id,
            turn_id="turn_004",
            author_type="human",
            author_id="user_li",
            content="同意。另外我强调一点：不要把 Agent 的 memory.md 暴露在 UI 中。用户关心的是 Agent 的行为，不是它的配置文件。我们应该通过对话风格让用户感受到 Agent 的 persona。"
        ),

        # 张三总结
        Message(
            session_id=session_id,
            turn_id="turn_005",
            author_type="human",
            author_id="user_zhang",
            content="""好，那我们就按这个范围推进：

1. 后端：FastAPI + SQLite + 自实现 ReAct，不做 Social Brain
2. 前端：React + Tailwind，三栏布局
3. 预置3个有明显风格差异的 Agent
4. 预置"思维碰撞"讨论历史作为演示亮点

我先搭 TDD 的数据库模型，李四你整理一下产品文档，王五你出设计稿。"""
        ),
    ]

    db.add_all(messages)
    db.commit()

    session = db.query(Session).filter_by(id=session_id).first()
    team_agent = ensure_team_agent_for_session(db, session)

    # 创建 Discussion Outcome
    outcome = DiscussionOutcome(
        session_id=session_id,
        content="""## 共识

- **产品定位**：每人一个数字分身，参与群组协作
- **技术范围**：前后端分离，FastAPI + React + SQLite，自实现 ReAct 循环
- **不做的事**：Social Brain、LangChain、权限系统、Ant Design
- **设计方向**：三栏布局，动态 Agent Work Stream，预置演示数据

## 未决问题

无

## 下一步

1. 张三：TDD 实现数据库模型
2. 李四：整理产品文档和预置数据内容
3. 王五：输出三栏布局设计稿和组件规格
""",
        updated_by_agent_id=team_agent.id
    )
    db.add(outcome)
    db.commit()

    print("✓ 创建「思维碰撞」预置讨论历史和结论")


def init_demo_data():
    """初始化所有演示数据"""
    print("\n开始初始化 Demo 数据...")
    print("=" * 50)

    # 初始化数据库（创建表）
    init_db()
    print("✓ 初始化数据库表")

    # 清空所有表的数据
    with get_db() as db:
        # 按依赖顺序删除（先删除依赖其他表的表）
        db.query(DiscussionOutcome).delete()
        db.query(Message).delete()
        db.query(SessionMember).delete()
        db.query(Session).delete()
        db.query(Agent).delete()
        db.query(User).delete()
        db.commit()
        print("✓ 清空已有数据")

    # 创建数据
    with get_db() as db:
        create_users(db)
        create_agents(db)
        create_agent_workspaces()
        create_sessions(db)
        create_brainstorm_discussion(db)

    print("=" * 50)
    print("✅ Demo 数据初始化完成！\n")


if __name__ == "__main__":
    init_demo_data()
