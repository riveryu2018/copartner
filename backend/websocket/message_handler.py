# backend/websocket/message_handler.py
from typing import Dict, Any
from fastapi import WebSocket
from datetime import datetime
import logging
import uuid
import json

from backend.websocket.connection_manager import ConnectionManager
from backend.database.db import get_db
from backend.database.models import Message, SessionEvent

logger = logging.getLogger(__name__)


class MessageHandler:
    """处理 WebSocket 消息的核心处理器"""

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def handle_message(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理收到的 WebSocket 消息

        Args:
            websocket: WebSocket 连接对象
            payload: 消息负载

        Returns:
            处理结果 {"success": bool, ...}
        """
        try:
            message_type = payload.get("type")

            if message_type == "user_message":
                return await self._handle_user_message(websocket, payload)
            elif message_type == "at_agent":
                return await self._handle_at_agent(websocket, payload)
            elif message_type == "trigger_agents":
                return await self._handle_trigger_agents(websocket, payload)
            elif message_type == "generate_outcome":
                return await self._handle_generate_outcome(websocket, payload)
            else:
                return {"success": False, "error": f"不支持的消息类型: {message_type}"}

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    async def _handle_user_message(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理用户消息

        Args:
            websocket: WebSocket 连接
            payload: {"session_id", "user_id", "content"}

        Returns:
            {"success": bool, "message_id": str}
        """
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")
        content = payload.get("content")

        if not all([session_id, user_id, content]):
            return {"success": False, "error": "缺少必需字段: session_id, user_id, content"}

        # 保存消息到数据库
        with get_db() as db:
            message_id = f"msg_{uuid.uuid4().hex[:12]}"
            turn_id = f"turn_{uuid.uuid4().hex[:12]}"
            message = Message(
                session_id=session_id,
                turn_id=turn_id,
                author_type="human",
                author_id=user_id,
                content=content,
                created=datetime.utcnow()
            )
            db.add(message)

            # 创建 session event
            event = SessionEvent(
                session_id=session_id,
                session_seq=0,  # TODO: 使用 get_next_session_seq
                event_type="message.created",
                payload=json.dumps({
                    "message_id": message.id,
                    "author_type": "human",
                    "author_id": user_id,
                    "content": content
                }),
                created=datetime.utcnow()
            )
            db.add(event)
            db.commit()

            # 获取自动生成的 message.id
            db.refresh(message)
            message_id = message.id

        # 广播消息到 session（排除发送者）
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "message.created",
                "message_id": message_id,
                "author_type": "human",
                "author_id": user_id,
                "content": content,
                "created": message.created.isoformat()
            },
            exclude=websocket
        )

        return {"success": True, "message_id": message_id}

    async def _handle_at_agent(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理 @Agent 消息

        Args:
            payload: {"session_id", "user_id", "agent_id", "content"}
        """
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")
        agent_id = payload.get("agent_id")
        content = payload.get("content")

        if not all([session_id, user_id, agent_id, content]):
            return {"success": False, "error": "缺少必需字段"}

        # 保存用户消息
        with get_db() as db:
            turn_id = f"turn_{uuid.uuid4().hex[:12]}"
            message = Message(
                session_id=session_id,
                turn_id=turn_id,
                author_type="human",
                author_id=user_id,
                content=content,
                created=datetime.utcnow()
            )
            db.add(message)
            db.commit()
            db.refresh(message)
            message_id = message.id

        # 广播用户消息
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "message.created",
                "message_id": message_id,
                "author_type": "human",
                "author_id": user_id,
                "content": content,
                "created": message.created.isoformat()
            },
            exclude=websocket
        )

        # 触发 Agent 响应（异步，不等待）
        trigger_agent_response(session_id, agent_id, user_id)

        return {"success": True, "message_id": message_id}

    async def _handle_trigger_agents(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理触发所有 Agent 参与讨论

        Args:
            payload: {"session_id", "user_id"}
        """
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")

        if not all([session_id, user_id]):
            return {"success": False, "error": "缺少必需字段"}

        # 获取 session 中的所有 Agent
        from backend.database.models import SessionMember

        with get_db() as db:
            members = db.query(SessionMember).filter_by(session_id=session_id).all()
            agent_ids = [m.agent_id for m in members if m.agent_id]

        # 触发所有 Agent 响应
        for agent_id in agent_ids:
            trigger_agent_response(session_id, agent_id, user_id)

        return {"success": True, "agent_count": len(agent_ids)}

    async def _handle_generate_outcome(self, websocket: WebSocket, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理生成讨论结论

        Args:
            payload: {"session_id", "user_id"}
        """
        session_id = payload.get("session_id")
        user_id = payload.get("user_id")

        if not all([session_id, user_id]):
            return {"success": False, "error": "缺少必需字段"}

        # 获取用户的 Agent
        from backend.database.models import Agent

        with get_db() as db:
            agent = db.query(Agent).filter_by(user_id=user_id).first()
            if not agent:
                return {"success": False, "error": "未找到用户的 Agent"}

        # 触发生成讨论结论（异步）
        generate_discussion_outcome(session_id, agent.id, user_id)

        return {"success": True}

    # ========== 广播方法 ==========

    async def broadcast_agent_started(self, session_id: str, agent_id: str, turn_id: str):
        """广播 Agent 开始工作"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.started",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_thinking_delta(
        self,
        session_id: str,
        agent_id: str,
        turn_id: str,
        round_index: int,
        delta: str
    ):
        """广播思考增量"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.thinking_delta",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "round_index": round_index,
                "delta": delta,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_tool_call(
        self,
        session_id: str,
        agent_id: str,
        turn_id: str,
        round_index: int,
        tool_name: str,
        tool_args: Dict[str, Any]
    ):
        """广播工具调用"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.tool_call",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "round_index": round_index,
                "tool_name": tool_name,
                "tool_args": tool_args,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_tool_result(
        self,
        session_id: str,
        agent_id: str,
        turn_id: str,
        round_index: int,
        tool_result: Dict[str, Any]
    ):
        """广播工具结果"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.tool_result",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "round_index": round_index,
                "tool_result": tool_result,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_answer_delta(
        self,
        session_id: str,
        agent_id: str,
        turn_id: str,
        round_index: int,
        delta: str
    ):
        """广播回答增量"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.answer_delta",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "round_index": round_index,
                "delta": delta,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_answer_completed(
        self,
        session_id: str,
        agent_id: str,
        turn_id: str,
        message_id: str
    ):
        """广播回答完成"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "agent.answer_completed",
                "agent_id": agent_id,
                "turn_id": turn_id,
                "message_id": message_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_discussion_outcome_updated(
        self,
        session_id: str,
        outcome_id: str,
        content: str
    ):
        """广播讨论结论更新"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "discussion_outcome.updated",
                "outcome_id": outcome_id,
                "content": content,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    async def broadcast_error(
        self,
        session_id: str,
        error_message: str,
        details: Dict[str, Any] = None
    ):
        """广播错误"""
        await self.connection_manager.broadcast_to_session(
            session_id,
            {
                "type": "error",
                "error": error_message,
                "details": details or {},
                "timestamp": datetime.utcnow().isoformat()
            }
        )


# ========== 辅助函数（后续实现） ==========

def trigger_agent_response(session_id: str, agent_id: str, user_id: str):
    """触发 Agent 响应（异步任务）

    后续任务中实现完整的 Agent 执行逻辑
    """
    logger.info(f"Triggering agent {agent_id} response for session {session_id}")
    # TODO: 实现 Agent ReAct 循环调用


def generate_discussion_outcome(session_id: str, agent_id: str, user_id: str):
    """生成讨论结论（异步任务）

    后续任务中实现
    """
    logger.info(f"Generating discussion outcome for session {session_id} by agent {agent_id}")
    # TODO: 实现讨论结论生成逻辑
