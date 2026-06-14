# backend/tests/test_connection_manager.py
import pytest
from unittest.mock import AsyncMock
from backend.websocket.connection_manager import ConnectionManager


@pytest.fixture
def manager():
    """创建 ConnectionManager 实例"""
    return ConnectionManager()


@pytest.mark.asyncio
async def test_register_connection(manager):
    """测试注册连接"""
    session_id = "sess_123"
    websocket = AsyncMock()

    await manager.register(session_id, websocket)

    # 验证连接已注册
    assert session_id in manager.active_connections
    assert websocket in manager.active_connections[session_id]


@pytest.mark.asyncio
async def test_register_multiple_connections_same_session(manager):
    """测试同一 session 注册多个连接"""
    session_id = "sess_123"
    ws1 = AsyncMock()
    ws2 = AsyncMock()

    await manager.register(session_id, ws1)
    await manager.register(session_id, ws2)

    # 验证两个连接都在同一 session
    assert len(manager.active_connections[session_id]) == 2
    assert ws1 in manager.active_connections[session_id]
    assert ws2 in manager.active_connections[session_id]


@pytest.mark.asyncio
async def test_unregister_connection(manager):
    """测试注销连接"""
    session_id = "sess_123"
    websocket = AsyncMock()

    await manager.register(session_id, websocket)
    await manager.unregister(session_id, websocket)

    # 验证连接已移除
    assert websocket not in manager.active_connections.get(session_id, [])


@pytest.mark.asyncio
async def test_unregister_removes_empty_session(manager):
    """测试注销最后一个连接时清空 session"""
    session_id = "sess_123"
    websocket = AsyncMock()

    await manager.register(session_id, websocket)
    await manager.unregister(session_id, websocket)

    # 验证 session 已从字典中移除
    assert session_id not in manager.active_connections


@pytest.mark.asyncio
async def test_unregister_keeps_other_connections(manager):
    """测试注销一个连接不影响其他连接"""
    session_id = "sess_123"
    ws1 = AsyncMock()
    ws2 = AsyncMock()

    await manager.register(session_id, ws1)
    await manager.register(session_id, ws2)
    await manager.unregister(session_id, ws1)

    # 验证 ws2 仍然存在
    assert ws2 in manager.active_connections[session_id]
    assert ws1 not in manager.active_connections[session_id]


@pytest.mark.asyncio
async def test_send_to_connection(manager):
    """测试向单个连接发送消息"""
    websocket = AsyncMock()
    message = {"type": "test", "data": "hello"}

    await manager.send_to_connection(websocket, message)

    # 验证调用了 send_json
    websocket.send_json.assert_called_once_with(message)


@pytest.mark.asyncio
async def test_send_to_connection_handles_error(manager):
    """测试发送失败时不抛出异常"""
    websocket = AsyncMock()
    websocket.send_json.side_effect = Exception("Connection closed")
    message = {"type": "test", "data": "hello"}

    # 不应抛出异常
    await manager.send_to_connection(websocket, message)


@pytest.mark.asyncio
async def test_broadcast_to_session(manager):
    """测试向 session 广播消息"""
    session_id = "sess_123"
    ws1 = AsyncMock()
    ws2 = AsyncMock()

    await manager.register(session_id, ws1)
    await manager.register(session_id, ws2)

    message = {"type": "broadcast", "data": "test"}
    await manager.broadcast_to_session(session_id, message)

    # 验证两个连接都收到消息
    ws1.send_json.assert_called_once_with(message)
    ws2.send_json.assert_called_once_with(message)


@pytest.mark.asyncio
async def test_broadcast_to_nonexistent_session(manager):
    """测试向不存在的 session 广播不报错"""
    message = {"type": "test", "data": "hello"}

    # 不应抛出异常
    await manager.broadcast_to_session("nonexistent_session", message)


@pytest.mark.asyncio
async def test_broadcast_excludes_sender(manager):
    """测试广播时排除发送者"""
    session_id = "sess_123"
    ws_sender = AsyncMock()
    ws_receiver = AsyncMock()

    await manager.register(session_id, ws_sender)
    await manager.register(session_id, ws_receiver)

    message = {"type": "broadcast", "data": "test"}
    await manager.broadcast_to_session(session_id, message, exclude=ws_sender)

    # 验证只有 receiver 收到消息
    ws_sender.send_json.assert_not_called()
    ws_receiver.send_json.assert_called_once_with(message)


@pytest.mark.asyncio
async def test_broadcast_continues_on_connection_error(manager):
    """测试广播时某个连接失败不影响其他连接"""
    session_id = "sess_123"
    ws1 = AsyncMock()
    ws2 = AsyncMock()
    ws1.send_json.side_effect = Exception("Connection error")

    await manager.register(session_id, ws1)
    await manager.register(session_id, ws2)

    message = {"type": "broadcast", "data": "test"}
    await manager.broadcast_to_session(session_id, message)

    # 验证 ws2 仍然收到消息
    ws2.send_json.assert_called_once_with(message)


@pytest.mark.asyncio
async def test_get_connection_count(manager):
    """测试获取 session 的连接数"""
    session_id = "sess_123"
    ws1 = AsyncMock()
    ws2 = AsyncMock()

    # 初始为 0
    assert manager.get_connection_count(session_id) == 0

    await manager.register(session_id, ws1)
    assert manager.get_connection_count(session_id) == 1

    await manager.register(session_id, ws2)
    assert manager.get_connection_count(session_id) == 2

    await manager.unregister(session_id, ws1)
    assert manager.get_connection_count(session_id) == 1


@pytest.mark.asyncio
async def test_get_all_session_ids(manager):
    """测试获取所有活跃 session ID"""
    await manager.register("sess_1", AsyncMock())
    await manager.register("sess_2", AsyncMock())
    await manager.register("sess_2", AsyncMock())

    session_ids = manager.get_all_session_ids()

    assert len(session_ids) == 2
    assert "sess_1" in session_ids
    assert "sess_2" in session_ids
