# backend/websocket/connection_manager.py
from typing import Dict, List, Any, Optional
from fastapi import WebSocket
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """管理 WebSocket 连接的中心管理器

    维护 session_id → WebSocket 连接列表的映射，用于实时消息广播
    """

    def __init__(self):
        # session_id -> List[WebSocket]
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def register(self, session_id: str, websocket: WebSocket):
        """注册一个 WebSocket 连接到指定 session

        Args:
            session_id: Session ID
            websocket: WebSocket 连接对象
        """
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []

        self.active_connections[session_id].append(websocket)
        logger.info(f"Registered connection for session {session_id}. Total: {len(self.active_connections[session_id])}")

    async def unregister(self, session_id: str, websocket: WebSocket):
        """从指定 session 注销一个 WebSocket 连接

        Args:
            session_id: Session ID
            websocket: WebSocket 连接对象
        """
        if session_id in self.active_connections:
            if websocket in self.active_connections[session_id]:
                self.active_connections[session_id].remove(websocket)
                logger.info(f"Unregistered connection from session {session_id}. Remaining: {len(self.active_connections[session_id])}")

            # 如果 session 没有连接了，清理字典
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]
                logger.info(f"Removed empty session {session_id}")

    async def send_to_connection(self, websocket: WebSocket, message: Dict[str, Any]):
        """向单个 WebSocket 连接发送消息

        Args:
            websocket: WebSocket 连接对象
            message: 要发送的消息（字典格式）
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending to connection: {e}")

    async def broadcast_to_session(
        self,
        session_id: str,
        message: Dict[str, Any],
        exclude: Optional[WebSocket] = None
    ):
        """向指定 session 的所有连接广播消息

        Args:
            session_id: Session ID
            message: 要广播的消息（字典格式）
            exclude: 可选，排除此连接（通常是消息发送者）
        """
        if session_id not in self.active_connections:
            logger.debug(f"No active connections for session {session_id}")
            return

        # 复制列表，避免在迭代时修改
        connections = self.active_connections[session_id].copy()

        for websocket in connections:
            # 跳过被排除的连接
            if exclude and websocket == exclude:
                continue

            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to connection in session {session_id}: {e}")

    def get_connection_count(self, session_id: str) -> int:
        """获取指定 session 的连接数

        Args:
            session_id: Session ID

        Returns:
            连接数量
        """
        return len(self.active_connections.get(session_id, []))

    def get_all_session_ids(self) -> List[str]:
        """获取所有活跃的 session ID

        Returns:
            Session ID 列表
        """
        return list(self.active_connections.keys())
