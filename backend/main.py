# backend/main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from backend.database import init_db, get_db, User
import sys
import logging

app = FastAPI(title="Personal Agent Demo API", version="0.1.0")
logger = logging.getLogger(__name__)

# CORS 配置（允许前端开发服务器访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],  # Vite dev server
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

# 注册路由
from backend.api import bootstrap, sessions
app.include_router(bootstrap.router, prefix="/api", tags=["bootstrap"])
app.include_router(sessions.router, prefix="/api", tags=["sessions"])


from backend.websocket.connection_manager import ConnectionManager
from backend.websocket.message_handler import MessageHandler

connection_manager = ConnectionManager()
message_handler = MessageHandler(connection_manager)


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str = Query(...),
    user_id: str = Query(...),
):
    """WebSocket session channel。"""
    await _serve_session_websocket(websocket, session_id, user_id)


@app.websocket("/ws/sessions/{session_id}")
async def websocket_session_endpoint(
    websocket: WebSocket,
    session_id: str,
    user_id: str = Query(...),
):
    """规格文档中的 WebSocket session channel 路径。"""
    await _serve_session_websocket(websocket, session_id, user_id)


async def _serve_session_websocket(websocket: WebSocket, session_id: str, user_id: str):
    await websocket.accept()
    await connection_manager.register(session_id, websocket)
    try:
        while True:
            payload = await websocket.receive_json()
            result = await message_handler.handle_message(websocket, payload)
            if not result.get("success"):
                await websocket.send_json({
                    "type": "error",
                    "error": result.get("error", "请求处理失败"),
                    "details": {},
                })
    except WebSocketDisconnect:
        await connection_manager.unregister(session_id, websocket)
    except Exception as e:
        logger.error("WebSocket error", exc_info=True)
        await connection_manager.unregister(session_id, websocket)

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
