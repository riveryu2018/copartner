# backend/agent/prompt_builder.py
from pathlib import Path
from backend.config import AGENTS_DIR
from backend.database import get_db, Agent, Message, Session, User


def load_memory(agent_id: str) -> str:
    """加载 Agent 的 memory.md 内容

    Args:
        agent_id: Agent ID

    Returns:
        memory.md 内容，不存在则返回空字符串
    """
    workspace = AGENTS_DIR / agent_id / "workspace"
    memory_path = workspace / "memory.md"

    if not memory_path.exists():
        return ""

    return memory_path.read_text(encoding="utf-8")


def build_system_prompt(agent_id: str, session_type: str) -> str:
    """构建 system prompt

    Args:
        agent_id: Agent ID
        session_type: 会话类型（personal/group）

    Returns:
        完整的 system prompt
    """
    base_prompt = """你是一个智能助手，可以使用工具来帮助用户完成任务。

你可以使用以下工具：
- read: 读取 workspace 中的文件
- write: 写入文件到 workspace
- bash: 在 workspace 目录下执行 bash 命令

请根据用户需求选择合适的工具完成任务。"""

    memory_content = load_memory(agent_id)

    if memory_content:
        base_prompt += f"\n\n# 你的记忆和上下文\n\n{memory_content}"

    if session_type == "group":
        base_prompt += "\n\n**重要提示：** 当前为群组会话，memory.md 为只读资源，不要修改 memory.md 文件。"

    return base_prompt


def build_messages(session_id: str, limit: int = 50) -> list:
    """构建 OpenAI messages 格式的消息历史

    Args:
        session_id: Session ID
        limit: 最多加载多少条消息

    Returns:
        OpenAI messages 格式的列表
    """
    with get_db() as db:
        session = db.query(Session).filter_by(id=session_id).first()
        messages = db.query(Message).filter_by(
            session_id=session_id
        ).order_by(Message.created).limit(limit).all()

        result = []
        for msg in messages:
            # 转换为 OpenAI messages 格式
            role = "user" if msg.author_type == "human" else "assistant"
            content = msg.content
            if session and session.type == "group":
                speaker_name = _speaker_name(db, msg)
                created = msg.created.isoformat() + "Z"
                content = f"[{created}] {speaker_name} ({msg.author_type}:{msg.author_id}): {msg.content}"
            result.append({
                "role": role,
                "content": content
            })

        return result


def _speaker_name(db, msg: Message) -> str:
    if msg.author_type == "human":
        user = db.query(User).filter_by(id=msg.author_id).first()
        return user.name if user else msg.author_id

    agent = db.query(Agent).filter_by(id=msg.author_id).first()
    return agent.name if agent else msg.author_id
