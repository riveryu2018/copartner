from typing import Dict, Any, Optional, List, Tuple
from fastapi import WebSocket
from datetime import datetime
import asyncio
import json
import logging
import uuid

from backend.websocket.connection_manager import ConnectionManager
from backend.database.db import get_db, get_next_session_seq
from backend.database.models import Message, SessionEvent, Session, SessionMember, Agent, DiscussionOutcome
from backend.database.team_agent import ensure_team_agent_for_session
from backend.agent.prompt_builder import build_system_prompt, build_messages
from backend.agent.react_engine import react_loop
from backend.agent.llm_client import OpenAIClient, MockLLMClient

logger = logging.getLogger(__name__)


class MessageHandler:
    """处理 WebSocket 消息的核心处理器"""

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
        self.active_group_triggers: set[str] = set()
        self.active_outcomes: set[str] = set()
        self.agent_queues: Dict[Tuple[str, str], asyncio.Queue] = {}
        self.agent_queue_running: set[Tuple[str, str]] = set()

    async def handle_message(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理收到的 WebSocket 消息。"""
        try:
            message_type = payload.get("type")

            if message_type in {"user_message", "send_message"}:
                return await self._handle_user_message(websocket, payload)
            if message_type in {"at_agent", "mention_agent"}:
                return await self._handle_at_agent(websocket, payload)
            if message_type in {"trigger_agents", "ask_agents"}:
                return await self._handle_trigger_agents(websocket, payload)
            if message_type == "generate_outcome":
                return await self._handle_generate_outcome(websocket, payload)

            return {"success": False, "error": f"不支持的消息类型: {message_type}"}

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def _handle_user_message(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")
        content = payload.get("content")

        if not all([session_id, user_id, content]):
            return {"success": False, "error": "缺少必需字段: session_id, user_id, content"}

        message_data = self._save_message(session_id, "human", user_id, content)
        if payload.get("type") == "user_message":
            await self.connection_manager.broadcast_to_session(session_id, message_data, exclude=websocket)
        else:
            await self.connection_manager.broadcast_to_session(session_id, message_data)

        agent_id = self._personal_agent_for_session(session_id, user_id)
        if agent_id:
            trigger_agent_response(session_id, agent_id, user_id, self)
        return {"success": True, "message_id": message_data["message_id"]}

    async def _handle_at_agent(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")
        agent_id = payload.get("agent_id")
        content = payload.get("content")

        if not all([session_id, user_id, agent_id, content]):
            return {"success": False, "error": "缺少必需字段"}

        message_data = self._save_message(session_id, "human", user_id, content)
        await self.connection_manager.broadcast_to_session(session_id, message_data)

        self.enqueue_agent_response(session_id, agent_id, user_id)
        return {"success": True, "message_id": message_data["message_id"]}

    async def _handle_trigger_agents(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")

        if not all([session_id, user_id]):
            return {"success": False, "error": "缺少必需字段"}

        with get_db() as db:
            session = db.query(Session).filter_by(id=session_id).first()
            members = (
                db.query(SessionMember)
                .filter_by(session_id=session_id)
                .order_by(SessionMember.id.asc())
                .all()
            )
            agent_ids = [m.agent_id for m in members if m.agent_id]
            if session and session.type == "group":
                team_agent = ensure_team_agent_for_session(db, session)
                if team_agent and team_agent.id not in agent_ids:
                    agent_ids.append(team_agent.id)
                db.commit()

        if session_id in self.active_group_triggers:
            return {"success": False, "error": "Agent 正在参与讨论，请等待完成"}

        self.active_group_triggers.add(session_id)
        await self.broadcast_session_task_started(session_id, "ask_agents")
        asyncio.create_task(self._run_group_trigger_batch(session_id, agent_ids, user_id))

        return {"success": True, "agent_count": len(agent_ids)}

    async def _handle_generate_outcome(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")

        if not all([session_id, user_id]):
            return {"success": False, "error": "缺少必需字段"}

        with get_db() as db:
            session = db.query(Session).filter_by(id=session_id).first()
            if not session or session.type != "group":
                return {"success": False, "error": "仅群组会话支持整理结论"}
            agent = ensure_team_agent_for_session(db, session)
            db.commit()

        if session_id in self.active_outcomes:
            return {"success": False, "error": "结论正在整理，请等待完成"}

        self.active_outcomes.add(session_id)
        await self.broadcast_session_task_started(session_id, "generate_outcome")
        asyncio.create_task(self._run_outcome_task(session_id, agent.id, user_id))
        return {"success": True}

    def _save_message(self, session_id: str, author_type: str, author_id: str, content: str, turn_id: Optional[str] = None) -> Dict[str, Any]:
        with get_db() as db:
            turn_id = turn_id or f"turn_{uuid.uuid4().hex[:12]}"
            message = Message(
                session_id=session_id,
                turn_id=turn_id,
                author_type=author_type,
                author_id=author_id,
                content=content,
                created=datetime.utcnow(),
            )
            db.add(message)
            db.flush()

            event_payload = {
                "message_id": message.id,
                "author_type": author_type,
                "author_id": author_id,
                "content": content,
                "created": message.created.isoformat(),
            }
            event = SessionEvent(
                session_id=session_id,
                session_seq=get_next_session_seq(db, session_id),
                event_type="message.created",
                payload=json.dumps(event_payload, ensure_ascii=False),
                created=datetime.utcnow(),
            )
            db.add(event)
            db.commit()
            db.refresh(message)

            return {
                "type": "message.created",
                "session_id": session_id,
                "session_seq": event.session_seq,
                "turn_id": turn_id,
                "message_id": message.id,
                "author_type": author_type,
                "author_id": author_id,
                "content": content,
                "created": message.created.isoformat(),
                "timestamp": event.created.isoformat(),
            }

    def _personal_agent_for_session(self, session_id: str, user_id: str) -> Optional[str]:
        with get_db() as db:
            session = db.query(Session).filter_by(id=session_id).first()
            if not session or session.type != "personal":
                return None

            member = db.query(SessionMember).filter_by(
                session_id=session_id,
                user_id=user_id,
            ).first()
            return member.agent_id if member else None

    def enqueue_agent_response(self, session_id: str, agent_id: str, user_id: str):
        key = (session_id, agent_id)
        queue = self.agent_queues.setdefault(key, asyncio.Queue())
        queue.put_nowait({"session_id": session_id, "agent_id": agent_id, "user_id": user_id})
        if key not in self.agent_queue_running:
            self.agent_queue_running.add(key)
            asyncio.create_task(self._drain_agent_queue(key))

    async def _drain_agent_queue(self, key: Tuple[str, str]):
        queue = self.agent_queues[key]
        try:
            while not queue.empty():
                job = await queue.get()
                try:
                    await self.run_agent_response(job["session_id"], job["agent_id"], job["user_id"])
                except Exception:
                    logger.error("Queued agent response failed", exc_info=True)
                finally:
                    queue.task_done()
        finally:
            self.agent_queue_running.discard(key)
            if queue.empty():
                self.agent_queues.pop(key, None)
            else:
                self.agent_queue_running.add(key)
                asyncio.create_task(self._drain_agent_queue(key))

    async def _run_group_trigger_batch(self, session_id: str, agent_ids: List[str], user_id: str):
        try:
            await asyncio.gather(*[
                self.run_agent_response(session_id, agent_id, user_id)
                for agent_id in agent_ids
            ])
        finally:
            self.active_group_triggers.discard(session_id)
            await self.broadcast_session_task_completed(session_id, "ask_agents")

    async def _run_outcome_task(self, session_id: str, agent_id: str, user_id: str):
        try:
            await self.run_discussion_outcome(session_id, agent_id, user_id)
        finally:
            self.active_outcomes.discard(session_id)
            await self.broadcast_session_task_completed(session_id, "generate_outcome")

    async def run_agent_response(self, session_id: str, agent_id: str, user_id: str, purpose: str = "reply"):
        turn_id = f"turn_{uuid.uuid4().hex[:12]}"
        await self.broadcast_agent_started(session_id, agent_id, turn_id)

        try:
            with get_db() as db:
                session = db.query(Session).filter_by(id=session_id).first()
                session_type = session.type if session else "group"

            loop = asyncio.get_running_loop()
            result = await asyncio.to_thread(_run_react_once, session_id, agent_id, session_type, purpose, self, turn_id, loop)
            if not result["success"]:
                error_content = _format_agent_error(result.get("error") or "Agent 执行失败")
                await self._broadcast_agent_failure_message(session_id, agent_id, turn_id, error_content)
                await self.broadcast_error(session_id, error_content, {"agent_id": agent_id, "turn_id": turn_id})
                return

            final_response = result["final_response"]
            if not result.get("streamed_answer"):
                for chunk in _chunk_text(final_response, 24):
                    await self.broadcast_answer_delta(session_id, agent_id, turn_id, 0, chunk)
                    await asyncio.sleep(0)

            message_data = self._save_message(session_id, "agent", agent_id, final_response, turn_id=turn_id)
            _append_transcript(session_id, agent_id, turn_id, "assistant", final_response)
            await self.connection_manager.broadcast_to_session(session_id, message_data)
            await self.broadcast_answer_completed(session_id, agent_id, turn_id, str(message_data["message_id"]))
        except Exception as e:
            logger.error("Agent response failed", exc_info=True)
            error_content = _format_agent_error(str(e))
            await self._broadcast_agent_failure_message(session_id, agent_id, turn_id, error_content)
            await self.broadcast_error(session_id, error_content, {"agent_id": agent_id, "turn_id": turn_id})

    async def run_discussion_outcome(self, session_id: str, agent_id: str, user_id: str):
        turn_id = f"turn_{uuid.uuid4().hex[:12]}"
        await self.broadcast_agent_started(session_id, agent_id, turn_id)

        try:
            loop = asyncio.get_running_loop()
            result = await asyncio.to_thread(_run_react_once, session_id, agent_id, "group", "outcome", self, turn_id, loop)
            if not result["success"]:
                error_content = _format_agent_error(result.get("error") or "整理结论失败")
                await self._broadcast_agent_failure_message(session_id, agent_id, turn_id, error_content)
                await self.broadcast_error(session_id, error_content, {"agent_id": agent_id, "turn_id": turn_id})
                return

            content = result["final_response"]
            if not result.get("streamed_answer"):
                for chunk in _chunk_text(content, 24):
                    await self.broadcast_answer_delta(session_id, agent_id, turn_id, 0, chunk)
                    await asyncio.sleep(0)

            with get_db() as db:
                outcome = db.query(DiscussionOutcome).filter_by(session_id=session_id).first()
                if outcome:
                    outcome.content = content
                    outcome.updated_by_agent_id = agent_id
                    outcome.updated = datetime.utcnow()
                else:
                    outcome = DiscussionOutcome(
                        session_id=session_id,
                        content=content,
                        updated_by_agent_id=agent_id,
                        updated=datetime.utcnow(),
                    )
                    db.add(outcome)
                db.commit()
                db.refresh(outcome)
                outcome_id = str(outcome.id)

            message_data = self._save_message(session_id, "agent", agent_id, content, turn_id=turn_id)
            _append_transcript(session_id, agent_id, turn_id, "assistant", content)
            await self.connection_manager.broadcast_to_session(session_id, message_data)
            await self.broadcast_discussion_outcome_updated(session_id, outcome_id, content)
            await self.broadcast_answer_completed(session_id, agent_id, turn_id, str(message_data["message_id"]))
        except Exception as e:
            logger.error("Discussion outcome failed", exc_info=True)
            error_content = _format_agent_error(f"整理结论失败: {e}")
            await self._broadcast_agent_failure_message(session_id, agent_id, turn_id, error_content)
            await self.broadcast_error(session_id, error_content, {"agent_id": agent_id, "turn_id": turn_id})

    async def _broadcast_agent_failure_message(self, session_id: str, agent_id: str, turn_id: str, content: str):
        message_data = self._save_message(session_id, "agent", agent_id, content, turn_id=turn_id)
        _append_transcript(session_id, agent_id, turn_id, "assistant", content)
        await self.connection_manager.broadcast_to_session(session_id, message_data)
        await self.broadcast_answer_completed(session_id, agent_id, turn_id, str(message_data["message_id"]))

    async def broadcast_agent_started(self, session_id: str, agent_id: str, turn_id: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.started", "agent_id": agent_id, "turn_id": turn_id, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_thinking_delta(self, session_id: str, agent_id: str, turn_id: str, round_index: int, delta: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.thinking_delta", "agent_id": agent_id, "turn_id": turn_id, "round_index": round_index, "delta": delta, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_tool_call(self, session_id: str, agent_id: str, turn_id: str, round_index: int, tool_name: str, tool_args: Dict[str, Any]):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.tool_call", "agent_id": agent_id, "turn_id": turn_id, "round_index": round_index, "tool_name": tool_name, "tool_args": tool_args, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_tool_result(self, session_id: str, agent_id: str, turn_id: str, round_index: int, tool_result: Dict[str, Any]):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.tool_result", "agent_id": agent_id, "turn_id": turn_id, "round_index": round_index, "tool_result": tool_result, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_answer_delta(self, session_id: str, agent_id: str, turn_id: str, round_index: int, delta: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.answer_delta", "agent_id": agent_id, "turn_id": turn_id, "round_index": round_index, "delta": delta, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_answer_completed(self, session_id: str, agent_id: str, turn_id: str, message_id: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "agent.answer_completed", "agent_id": agent_id, "turn_id": turn_id, "message_id": message_id, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_discussion_outcome_updated(self, session_id: str, outcome_id: str, content: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "discussion_outcome.updated", "outcome_id": outcome_id, "content": content, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_session_task_started(self, session_id: str, task_type: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "session_task.started", "session_id": session_id, "task_type": task_type, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_session_task_completed(self, session_id: str, task_type: str):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "session_task.completed", "session_id": session_id, "task_type": task_type, "timestamp": datetime.utcnow().isoformat()})

    async def broadcast_error(self, session_id: str, error_message: str, details: Dict[str, Any] = None):
        await self.connection_manager.broadcast_to_session(session_id, {"type": "error", "error": error_message, "details": details or {}, "timestamp": datetime.utcnow().isoformat()})


def _format_agent_error(error: str) -> str:
    return error if error.startswith("执行失败") else f"执行失败：{error}"


def _run_react_once(
    session_id: str,
    agent_id: str,
    session_type: str,
    purpose: str,
    handler: Optional[MessageHandler] = None,
    turn_id: Optional[str] = None,
    loop: Optional[asyncio.AbstractEventLoop] = None,
) -> Dict[str, Any]:
    system_prompt = build_system_prompt(agent_id, session_type)
    messages = build_messages(session_id)

    if purpose == "outcome":
        system_prompt += (
            "\n\n你现在不是在回复某个用户或扮演普通聊天成员，而是在生成群组共享的 Discussion Outcome。"
            "不要回复普通聊天建议，不要解释你的工作过程。"
        )
        messages.append({
            "role": "user",
            "content": (
                "请整理当前群组讨论结论，只输出以下 Markdown 结构：\n\n"
                "## 当前共识\n- 用 2-4 条 bullet 总结已经达成的共识。\n\n"
                "## 未决问题\n- 用 1-3 条 bullet 总结仍需确认的问题；没有则写：暂无。\n\n"
                "## 下一步\n1. 用 1-3 条编号列表给出下一步行动。\n\n"
                "不要回复普通聊天建议，不要添加上述三个标题之外的章节。"
            ),
        })
    else:
        system_prompt += "\n\n请以你的主人视角给出简洁、具体、可演示的观点。"

    client = _create_llm_client(agent_id, purpose)

    def emit(coro):
        if handler and loop and turn_id:
            asyncio.run_coroutine_threadsafe(coro, loop)

    return react_loop(
        agent_id,
        system_prompt,
        messages,
        client,
        on_tool_call=lambda round_index, tool_name, tool_args: emit(
            handler.broadcast_tool_call(session_id, agent_id, turn_id, round_index, tool_name, tool_args)
        ),
        on_tool_result=lambda round_index, tool_name, tool_result: emit(
            handler.broadcast_tool_result(session_id, agent_id, turn_id, round_index, tool_result)
        ),
        on_reasoning_delta=lambda round_index, delta: emit(
            handler.broadcast_thinking_delta(session_id, agent_id, turn_id, round_index, delta)
        ),
        on_answer_delta=lambda round_index, delta: emit(
            handler.broadcast_answer_delta(session_id, agent_id, turn_id, round_index, delta)
        ),
    )

def _create_llm_client(agent_id: str, purpose: str):
    from backend.config import OPENAI_API_KEY, OPENAI_BASE_URL

    if OPENAI_API_KEY:
        return OpenAIClient()

    # 本地无密钥时保持 Demo 可交互；配置 OPENAI_API_KEY 后自动走真实 OpenAI-compatible API。
    client = MockLLMClient()
    content = _demo_response(agent_id, purpose)
    client.set_mock_response({
        "id": "demo-local-response",
        "object": "chat.completion",
        "created": int(datetime.utcnow().timestamp()),
        "model": "local-demo-fallback",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
    })
    return client


def _demo_response(agent_id: str, purpose: str) -> str:
    if purpose == "outcome":
        return "## 当前共识\n- Demo 要聚焦每人一个 Personal Agent 在个人空间和群组空间延续同一风格。\n- 群组内直接展示三个数字分身的不同观点，并沉淀轻量结论。\n\n## 未决问题\n- 真实 LLM 配置和演示网络环境需要在展示前确认。\n\n## 下一步\n1. 保持范围克制，只修关键演示链路。\n2. 用浏览器验证用户切换、群聊、@ Agent、整理结论和多窗口广播。"
    responses = {
        "agent_zhang": "我建议继续压范围：个人空间、群组空间、@ Agent、三人并行发言和结论沉淀这五件事必须稳定。Social Brain、权限和复杂编排先不要碰，保证 Demo 可运行、可解释、可验证。",
        "agent_li": "从产品叙事看，核心不是“很多 bot 聊天”，而是“每个人都有自己的数字分身进入群组”。演示时要让观众先看到同一个 Agent 在私聊和群聊里保持风格，再看到三位 Agent 给出不同视角。",
        "agent_wang": "体验上要保护信息层级：左栏负责身份和空间，中栏只承载对话主线，右栏展示成员配对、workspace 文件名和结论。Agent 工作状态要像状态槽，不要把调试日志堆给用户。",
    }
    return responses.get(agent_id, "我会基于当前 session context 给出简洁建议，并保持个人记忆与群组上下文边界清晰。")


def _chunk_text(text: str, size: int) -> List[str]:
    return [text[i:i + size] for i in range(0, len(text), size)] or [""]


def _append_transcript(session_id: str, agent_id: str, turn_id: str, role: str, content: str):
    try:
        from backend.config import AGENTS_DIR

        sessions_dir = AGENTS_DIR / agent_id / "sessions"
        sessions_dir.mkdir(parents=True, exist_ok=True)
        path = sessions_dir / f"{session_id}.jsonl"
        existing = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        record = {
            "type": "message",
            "seq": len(existing) + 1,
            "session_id": session_id,
            "turn_id": turn_id,
            "agent_id": agent_id,
            "role": role,
            "content": content,
            "created": datetime.utcnow().isoformat(),
        }
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        logger.warning("Failed to append transcript", exc_info=True)


def _schedule(coro):
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(coro)
    except RuntimeError:
        asyncio.run(coro)


def trigger_agent_response(session_id: str, agent_id: str, user_id: str, handler: Optional[MessageHandler] = None):
    logger.info(f"Triggering agent {agent_id} response for session {session_id}")
    if handler is not None:
        _schedule(handler.run_agent_response(session_id, agent_id, user_id))


def generate_discussion_outcome(session_id: str, agent_id: str, user_id: str, handler: Optional[MessageHandler] = None):
    logger.info(f"Generating discussion outcome for session {session_id} by agent {agent_id}")
    if handler is not None:
        _schedule(handler.run_discussion_outcome(session_id, agent_id, user_id))
