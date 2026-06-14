# Personal Agent Demo

多人 × 多Agent 协作原型系统

## 功能特性

- ✅ 用户管理和切换
- ✅ 个人/群组会话
- ✅ 实时消息通信（WebSocket）
- ✅ Agent 自动参与对话
- ✅ 会话成员管理
- ✅ 讨论结论生成（群组）

## 技术栈

### 后端
- FastAPI
- SQLAlchemy + SQLite
- WebSocket
- OpenAI-compatible LLM API
- 118个测试用例全部通过

### 前端
- React 18 + TypeScript
- Vite
- Tailwind CSS v4
- Zustand (状态管理)
- React Router

## 快速开始

### 1. 安装依赖

```bash
# 后端依赖
pip install -r requirements.txt

# 前端依赖
cd frontend
npm install
```

### 2. 初始化数据库

```bash
python scripts/init_demo_data.py
```

这将创建：
- 3个用户 (Alice, Bob, Carol)
- 3个 Agent (PersonalAssistant-Alice, PersonalAssistant-Bob, PersonalAssistant-Carol)
- 4个会话 (3个个人空间 + 1个群组空间)

### 3. 配置环境变量

创建 `.env` 文件：

```bash
# LLM API 配置
LLM_API_BASE=http://localhost:11434/v1
LLM_MODEL=qwen2.5:7b
LLM_API_KEY=dummy

# 前端配置（frontend/.env）
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
```

### 4. 启动服务

**后端（终端1）：**
```bash
# 从项目根目录启动
python -m backend.main

# 或使用 uvicorn
uvicorn backend.main:app --reload --port 8000
```

**前端（终端2）：**
```bash
cd frontend
npm run dev
```

访问：http://localhost:5173

## 运行测试

### 后端测试
```bash
# 运行所有测试
pytest

# 详细输出
pytest -v

# 覆盖率报告
pytest --cov=app --cov-report=html
```

### 前端构建测试
```bash
cd frontend
npm run build
```

## 使用说明

1. **选择用户**：左上角下拉菜单选择当前用户
2. **选择会话**：左侧栏点击个人空间或群组空间
3. **发送消息**：在中间输入框输入消息并点击"发送"
4. **查看成员**：右侧栏显示当前会话的成员列表
5. **生成结论**：群组会话右侧栏可生成讨论结论

## 项目结构

```
.
├── app/                    # 后端代码
│   ├── models/            # 数据库模型
│   ├── api/               # API 路由
│   ├── agent/             # Agent 引擎
│   ├── llm/               # LLM 客户端
│   └── websocket/         # WebSocket 管理
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── components/    # React 组件
│   │   ├── hooks/         # 自定义 hooks
│   │   ├── api/           # API 客户端
│   │   ├── websocket/     # WebSocket 客户端
│   │   └── types/         # TypeScript 类型
│   └── public/
├── tests/                 # 后端测试
├── scripts/               # 初始化脚本
└── README.md
```

## API 文档

启动后端后访问：http://localhost:8000/docs

主要端点：
- `GET /api/bootstrap` - 获取初始化数据
- `GET /api/sessions` - 获取会话列表
- `GET /api/sessions/{id}` - 获取会话详情
- `GET /api/sessions/{id}/messages` - 获取会话消息
- `WS /ws?session_id=xxx&user_id=xxx` - WebSocket 连接

## 开发状态

- ✅ 后端完整实现（13个任务，118个测试通过）
- ✅ 前端核心功能（UI + WebSocket）
- ⚠️  待完善：Agent Work Stream 可视化

## License

MIT
