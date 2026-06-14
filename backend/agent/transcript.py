# backend/agent/transcript.py
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from backend.config import AGENTS_DIR


def save_transcript(
    agent_id: str,
    session_id: str,
    turn_id: str,
    user_message: str,
    system_prompt: str,
    messages_history: List[Dict[str, str]],
    tool_calls: List[Dict[str, Any]],
    final_response: str,
    rounds: int,
    success: bool,
    error: str = None
) -> Path:
    """保存 Agent 执行的 transcript

    Args:
        agent_id: Agent ID
        session_id: Session ID
        turn_id: Turn ID
        user_message: 用户消息
        system_prompt: System prompt
        messages_history: 消息历史
        tool_calls: 工具调用历史
        final_response: 最终回复
        rounds: 执行轮数
        success: 是否成功
        error: 错误信息

    Returns:
        transcript 文件路径
    """
    workspace = AGENTS_DIR / agent_id / "workspace"
    transcripts_dir = workspace / "transcripts"
    transcripts_dir.mkdir(parents=True, exist_ok=True)

    # 生成文件名：session_id_turn_id.json
    filename = f"{session_id}_{turn_id}.json"
    filepath = transcripts_dir / filename

    # 构建 transcript 数据
    transcript = {
        "agent_id": agent_id,
        "session_id": session_id,
        "turn_id": turn_id,
        "timestamp": datetime.utcnow().isoformat(),
        "user_message": user_message,
        "system_prompt": system_prompt,
        "messages_history": messages_history,
        "tool_calls": tool_calls,
        "final_response": final_response,
        "rounds": rounds,
        "success": success,
        "error": error
    }

    # 保存到文件
    filepath.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")

    return filepath


def load_transcript(agent_id: str, session_id: str, turn_id: str) -> Dict[str, Any]:
    """加载 transcript

    Args:
        agent_id: Agent ID
        session_id: Session ID
        turn_id: Turn ID

    Returns:
        Transcript 数据，不存在则返回 None
    """
    workspace = AGENTS_DIR / agent_id / "workspace"
    transcripts_dir = workspace / "transcripts"
    filename = f"{session_id}_{turn_id}.json"
    filepath = transcripts_dir / filename

    if not filepath.exists():
        return None

    content = filepath.read_text(encoding="utf-8")
    return json.loads(content)


def list_transcripts(agent_id: str, session_id: str = None) -> List[str]:
    """列出 transcript 文件

    Args:
        agent_id: Agent ID
        session_id: 可选，只列出指定 session 的 transcripts

    Returns:
        Transcript 文件名列表（不含扩展名）
    """
    workspace = AGENTS_DIR / agent_id / "workspace"
    transcripts_dir = workspace / "transcripts"

    if not transcripts_dir.exists():
        return []

    pattern = f"{session_id}_*.json" if session_id else "*.json"
    files = sorted(transcripts_dir.glob(pattern))

    # 返回文件名（不含 .json）
    return [f.stem for f in files]
