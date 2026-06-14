# Personal Agents Demo

Personal Agents Demo 是一个「多人 × 多 Agent」协作演示项目。它展示了每个成员拥有自己的数字分身（Personal Agent），这些数字分身可以在个人空间和群组空间中代表主人参与讨论、给出观点，并沉淀群组结论。

当前实现重点服务于浏览器演示：左侧切换用户和会话，中间展示群聊消息流与 Agent 流式回复，右侧展示 Human-Agent Pair、workspace 文件列表和 Discussion Outcome。

## 功能特性

- **用户与数字分身：** 预置张三、李四、王五 3 个用户，每个用户绑定 1 个 Personal Agent。
- **个人空间与群组空间：** 预置 3 个个人会话和 2 个群组会话，默认进入「思维碰撞」。
- **实时协作：** 前端通过 WebSocket 接收消息、Agent 思考片段、Agent 回复和讨论结论更新。
- **Agent 参与讨论：** 支持群聊中 `@` 选择指定 Agent，也支持一键触发群组内多个 Agent 参与讨论。
- **真实 reasoning 展示：** 如果模型接口返回 `reasoning_content`，前端会在消息气泡内用「已思考」折叠面板展示。
- **Markdown 渲染：** 聊天消息和 Discussion Outcome 支持 Markdown。
- **演示数据初始化：** 初始化脚本会生成用户、Agent、Session、预置消息、Outcome 和 Agent workspace。

## 技术栈

### 后端

- FastAPI
- SQLAlchemy + SQLite
- WebSocket
- OpenAI-compatible Chat Completion API
- 自实现 Agent ReAct 循环和工具调用
- pytest

### 前端

- React 19
- TypeScript
- Vite 8
- Ant Design v5
- Zustand
- React Markdown + remark-gfm

## 目录结构

```text
.
├── backend/                 # FastAPI 后端、数据库模型、API、WebSocket、Agent 引擎
│   ├── agent/               # LLM 客户端、prompt 构建、ReAct 循环、工具实现
│   ├── api/                 # REST API：bootstrap、session、message、outcome、workspace
│   ├── database/            # SQLAlchemy 模型和 SQLite 连接
│   ├── tests/               # 后端测试
│   ├── websocket/           # WebSocket 连接管理和消息处理
│   ├── config.py            # 运行配置和环境变量读取
│   └── main.py              # FastAPI 入口
├── data/                    # 本地运行数据：SQLite、Agent workspace、transcript
├── docs/                    # 规格、研究和计划文档
├── frontend/                # React + Vite 前端
│   ├── src/                 # 页面、组件、hooks、API client、WebSocket client
│   └── package.json
├── scripts/
│   └── init_demo_data.py    # 演示数据初始化脚本
└── README.md
```

## 环境要求

- Python 3.11 或兼容版本
- Node.js 20+（项目当前依赖 React 19、Vite 8、TypeScript 6）
- npm
- 可选：OpenAI-compatible 模型服务（不配置时会使用本地 mock 回复，便于演示链路跑通）

本文档使用通用的 `python`、`pytest`、`npm` 和 `uvicorn` 命令示例。如果你的本地环境有自己的命令包装器，可以按需自行添加前缀。

## 快速开始

### 1. 安装依赖

后端依赖位于 `backend/requirements.txt`：

```bash
cd teamagent2
pip install -r backend/requirements.txt
```

前端依赖位于 `frontend/package.json`：

```bash
cd frontend
npm install
```

### 2. 初始化演示数据

如果你想从干净数据开始，可以先删除本地运行数据，再执行初始化脚本：

```bash
cd teamagent2
rm -f data/db.sqlite
rm -rf data/agents
PYTHONPATH=. python scripts/init_demo_data.py
```

初始化完成后会得到：

| 数据 | 数量 | 说明 |
| --- | ---: | --- |
| User | 3 | 张三、李四、王五 |
| Agent | 3 | 每个用户 1 个 Personal Agent |
| Session | 5 | 3 个个人空间，2 个群组空间 |
| SessionMember | 9 | 个人空间和群组空间成员关系 |
| Message | 5 | 「思维碰撞」预置讨论历史 |
| DiscussionOutcome | 1 | 「思维碰撞」预置结论 |
| Workspace | 3 | 每个 Agent 1 个 `memory.md` |

后端启动时也会自动调用 `init_db()` 创建表。如果数据库里没有用户，后端会自动初始化演示数据。

### 3. 配置模型服务（可选）

不配置模型服务时，后端会使用 `MockLLMClient`，确保 Demo 在本地无 API Key 的情况下也能跑通。

如果要接入真实 OpenAI-compatible 模型，在项目根目录创建 `.env`：

```dotenv
OPENAI_BASE_URL=https://api.example.com/v1
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=your-model-name
```

注意：不要把真实 API Key 提交到 Git。`.env` 只用于本地运行。

### 4. 启动后端

```bash
cd teamagent2
PYTHONPATH=. uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

后端启动后可以访问：

- 健康检查：<http://127.0.0.1:8000/>
- OpenAPI 文档：<http://127.0.0.1:8000/docs>

### 5. 启动前端

```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

浏览器打开：<http://127.0.0.1:5173/>

前端默认连接：

- REST API：`http://localhost:8000`
- WebSocket：`ws://localhost:8000/ws`

如需修改，可以在 `frontend/.env` 中配置：

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_WS_URL=ws://127.0.0.1:8000/ws
```

## 常用验证命令

### 后端测试

```bash
cd teamagent2
PYTHONPATH=. pytest backend/tests -q
```

当前测试覆盖后端数据库、API、WebSocket、LLM 客户端、Agent ReAct 循环、工具调用和 transcript 等模块。

### 前端构建

```bash
cd frontend
npm run build
```

该命令会先执行 TypeScript 项目构建，再执行 Vite 生产构建。

### API 快速检查

后端启动后，可以用下面的命令确认初始化数据：

```bash
curl http://127.0.0.1:8000/api/bootstrap
curl http://127.0.0.1:8000/api/sessions/sess_brainstorm/messages
curl http://127.0.0.1:8000/api/sessions/sess_brainstorm/outcome
```

## 使用说明

### 用户与会话

- 左栏「当前用户」用于切换张三、李四、王五。
- 左栏「个人空间」展示当前用户的一对一 Agent 会话。
- 左栏「群组空间」展示多人群聊，默认打开「思维碰撞」。

### 群聊输入

- 普通输入会发送人类消息。
- 在群聊输入框键入 `@` 会弹出可选 Agent 列表。
- 选择某个 Agent 后，发送按钮会变为 `@ Agent 名称`，发送时触发指定 Agent 回复。
- `Enter` 发送，`Shift + Enter` 换行。

### Agent 回复与思考展示

- Agent 回复会先以流式消息卡片出现在主对话区。
- 如果模型返回 `reasoning_content`，消息卡片内会出现「已思考」折叠面板。
- 最终回复使用 Markdown 渲染。
- 工具调用事件仍保留在后端协议中，但前端不展示工具状态，避免把调试过程暴露给用户。

### 群组讨论与结论

- 「让 Agent 参与讨论」会触发当前群组内所有 Agent 依次/并发参与。
- 右侧「Discussion Outcome」展示当前群组结论。
- 「整理结论」会触发当前用户的 Personal Agent 生成新的群组结论。

### Workspace 展示

右侧 Workspace 只展示当前用户 Agent 的 workspace 顶层文件名，不返回文件内容。当前初始化数据只包含 `memory.md`。

## API 与 WebSocket 概览

### REST API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/` | 后端健康检查 |
| `GET` | `/api/bootstrap` | 前端初始化数据：用户、Agent、Session、成员关系、默认会话 |
| `GET` | `/api/sessions` | Session 列表，支持 `user_id` 和 `type` 过滤 |
| `POST` | `/api/sessions` | 创建 Session |
| `GET` | `/api/sessions/{session_id}` | Session 详情和成员列表 |
| `GET` | `/api/sessions/{session_id}/messages` | Session 消息历史 |
| `GET` | `/api/sessions/{session_id}/events` | 按 `session_seq` 获取持久化事件 |
| `GET` | `/api/sessions/{session_id}/outcome` | 获取 Discussion Outcome |
| `GET` | `/api/agents/{agent_id}/workspace/files` | 获取 Agent workspace 顶层文件名 |

### WebSocket

后端支持两个 WebSocket 路径：

```text
/ws?session_id={session_id}&user_id={user_id}
/ws/sessions/{session_id}?user_id={user_id}
```

前端当前默认使用第一个路径。

常用客户端消息类型：

| type | 说明 |
| --- | --- |
| `send_message` | 发送普通消息 |
| `mention_agent` | 发送消息并指定某个 Agent 回复 |
| `ask_agents` | 让当前群组所有 Agent 参与讨论 |
| `generate_outcome` | 生成或更新 Discussion Outcome |

常用服务端事件类型：

| type | 说明 |
| --- | --- |
| `message.created` | 新消息已创建 |
| `agent.started` | Agent 开始工作 |
| `agent.thinking_delta` | 模型真实 `reasoning_content` 增量 |
| `agent.answer_delta` | Agent 最终回答增量 |
| `agent.answer_completed` | Agent 最终回答完成 |
| `agent.tool_call` | 后端真实工具调用事件（前端不展示） |
| `agent.tool_result` | 后端真实工具结果事件（前端不展示） |
| `discussion_outcome.updated` | 群组结论已更新 |
| `error` | 错误事件 |

## 数据与运行时文件

本地运行数据位于 `data/`：

```text
data/
├── db.sqlite                       # SQLite 数据库
└── agents/
    ├── agent_zhang/
    │   └── workspace/memory.md
    ├── agent_li/
    │   └── workspace/memory.md
    └── agent_wang/
        └── workspace/memory.md
```

运行 Agent 后可能新增：

- `data/agents/*/sessions/*.jsonl`：Agent transcript。
- `data/agents/*/workspace/*`：工具调用写入的 workspace 文件。
- Python `__pycache__/`、`.pytest_cache/`、前端 `dist/` 等构建或缓存目录。

这些文件属于本地运行产物，提交前需要确认是否应纳入版本控制。

## 从零验证流程

下面是一组已经按当前实现验证过的命令，可用于从空数据开始跑通项目：

```bash
# 1. 清空本地数据
cd teamagent2
rm -f data/db.sqlite
rm -rf data/agents

# 2. 初始化演示数据
PYTHONPATH=. python scripts/init_demo_data.py

# 3. 运行后端测试
PYTHONPATH=. pytest backend/tests -q

# 4. 构建前端
cd frontend
npm run build

# 5. 启动后端
cd ..
PYTHONPATH=. uvicorn backend.main:app --host 127.0.0.1 --port 8000

# 6. 另开终端启动前端
cd teamagent2/frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

浏览器打开 <http://127.0.0.1:5173/> 后，应能看到：

- 左栏 3 个用户和 5 个会话；
- 默认会话「思维碰撞」；
- 中间 5 条预置讨论消息；
- 右侧 Human-Agent Pair、Workspace 和 Discussion Outcome；
- 群聊输入框支持键入 `@` 选择 Agent。

## 常见问题

### 1. 为什么不配置模型也能回复？

后端在没有 `OPENAI_API_KEY` 时会使用 `MockLLMClient` 返回本地演示回复。这样做是为了保证 Demo 可以在离线或无模型 Key 的环境中跑通。

### 2. 如何接入 DeepSeek、OpenAI 或其他兼容服务？

只要服务兼容 OpenAI Chat Completion API，就可以通过 `.env` 设置：

```dotenv
OPENAI_BASE_URL=https://api.example.com/v1
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=your-model-name
```

如果服务使用特殊路径或模型名，请以该服务的 OpenAI-compatible 文档为准。

### 3. 为什么页面提示「建议使用桌面浏览器访问」？

当前 Demo 面向桌面三栏工作台设计。窄屏下会显示桌面访问提示，暂未实现完整移动端布局。

### 4. 为什么右侧 Workspace 只看到文件名？

这是刻意设计。`memory.md` 是 Agent 的内部记忆，不直接暴露内容。用户应该通过 Agent 的回复风格感知 persona，而不是阅读配置文件。

## 当前验证记录

本 README 重写期间，已按「从零验证流程」重新验证当前实现：

- 清空 `data/db.sqlite` 和 `data/agents/`，重新运行 `PYTHONPATH=. python scripts/init_demo_data.py`。
- 初始化结果：3 个用户、3 个 Agent、5 个 Session、9 个 SessionMember、5 条 Message、1 条 DiscussionOutcome。
- 后端测试：`PYTHONPATH=. pytest backend/tests -q`，结果为 133 passed。
- 前端构建：`npm run build`，TypeScript 构建和 Vite 生产构建均通过。
- 启动后端：`PYTHONPATH=. uvicorn backend.main:app --host 127.0.0.1 --port 8000`。
- 启动前端：`npm run dev -- --host 127.0.0.1 --port 5173`。
- 浏览器访问 <http://127.0.0.1:5173/>，确认张三、李四、王五，「思维碰撞」「产品原型评审」，Discussion Outcome 和输入区正常展示，console error 为空。

## License

仓库当前未提供独立的 `LICENSE` 文件。如需开源发布，请先补充许可证文件。
