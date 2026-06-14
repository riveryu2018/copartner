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
