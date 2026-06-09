# Team Agent MVP 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 从空仓库实现一个可本地演示的通用团队协作 ReAct Agent MVP，覆盖固定用户登录、私有/团队记忆、真实 tool-calling ReAct loop、确认型工具挂起恢复、Agent workspace、inbox、Streamlit UI 和 jsonl replay。

**架构：** 第一版是 Streamlit 单体应用，UI 直接调用不依赖 Streamlit 的 `team_agent` runtime/service 层。SQLite 是事实源，jsonl 是 append-only transcript，mem0 仅作为可重建语义索引并带 SQLite fallback。每个成员 Agent 使用同一套通用 ReAct runtime 和工具 schema，身份、权限、workspace、确认状态都由 runtime context 强制约束。

**技术栈：** Python 3.11+、uv、Streamlit、SQLite、pytest、OpenAI-compatible Chat Completions HTTP client、LangGraph 最小图包装、mem0 可选索引。

---

## 规格来源

- 设计规格：[docs/superpowers/specs/2026-06-08-team-agent-mvp-design.md](/home/y30076268/01-codeRepos/team-agent/docs/superpowers/specs/2026-06-08-team-agent-mvp-design.md)
- 当前仓库没有代码骨架，计划从零创建 Python 包。
- 计划执行开始时允许先初始化 git 仓库，用 commit 作为粗粒度审查节点。每个任务结束后提交一次，不把实现拆成过多微提交。
- 依赖统一由 `uv` 管理，所有测试和运行命令使用 `uv run ...`，避免污染本地 Python 环境。

## 执行与审查策略

- 执行方式：使用 superpowers:subagent-driven-development，由子 Agent 执行每个粗粒度任务。
- 实现节奏：每个任务由一个实现子 Agent 完成，任务完成后提交一次 commit，作为审查边界。
- 实现 Agent 可查看设计文档和实现计划，但只应读取自身任务相关章节，以及该任务直接依赖的前序接口说明，避免引入无关上下文造成认知偏差。
- 实现 Agent 必须为核心源码模块、类和函数写 docstring；关键事务、权限、路径安全、ReAct 状态流转等非显而易见逻辑必须写简洁代码注释。
- 审查节奏：每完成 3 个任务触发一次子 Agent 双审，而不是每个任务都双审。
- 第一轮双审范围：任务 0-2 的实现、设计文档、实现计划中任务 0-2 的相关内容。
- 第二轮双审范围：任务 3-5 的实现、设计文档、实现计划中任务 3-5 的相关内容。
- 最终双审范围：任务 6-7 的实现、设计文档、实现计划中任务 6-7 的相关内容。
- 审查 Agent 允许查看设计文档和实现计划，但只应读取自身审查范围相关章节，避免引入无关上下文造成认知偏差。
- 每轮双审后，先处理必须修复问题，再继续后续任务。

## 文件结构

创建以下文件：

- `pyproject.toml`：项目元数据、依赖、pytest 配置。
- `.env.example`：演示 Provider、bash 网络开关和路径配置示例。
- `README.md`：本地运行、测试、演示脚本说明。
- `src/team_agent/__init__.py`：包入口版本号。
- `src/team_agent/config.py`：配置读取、固定用户/Agent profile、路径常量。
- `src/team_agent/db.py`：SQLite 连接、schema 初始化、事务辅助。
- `src/team_agent/models.py`：dataclass/TypedDict 模型，包括 session、turn、memory、tool call、confirmation。
- `src/team_agent/transcript.py`：jsonl append、seq 分配、replay message 构造。
- `src/team_agent/memory.py`：SQLite 记忆事实源、mem0 adapter、SQLite fallback 检索。
- `src/team_agent/workspace.py`：Agent workspace 路径防逃逸、文本文件读写、bash 执行。
- `src/team_agent/tools.py`：工具 schema、工具权限、工具执行分发。
- `src/team_agent/provider.py`：OpenAI-compatible Chat Completions client 和 mock provider。
- `src/team_agent/runtime.py`：真实 ReAct loop、串行 tool_calls、pending confirmation、interrupt、resume。
- `src/team_agent/prompts.py`：基础 system prompt 和 Agent profile message 构造。
- `src/team_agent/services.py`：UI 调用的高层服务：登录、session、聊天、记忆管理、team summary、inbox。
- `src/team_agent/seed.py`：初始化 demo users、agent profiles、seed private memories。
- `app.py`：Streamlit UI。
- `tests/conftest.py`：临时数据目录、测试 DB、mock provider fixtures。
- `tests/test_transcript.py`：seq、jsonl append、replay 合法性。
- `tests/test_memory.py`：记忆隔离、软删除、fallback。
- `tests/test_workspace_tools.py`：workspace 防逃逸、读写、bash 确认模式。
- `tests/test_runtime.py`：ReAct 串行工具、挂起确认、取消、中断补齐。
- `tests/test_services.py`：登录隔离、inbox、team summary 服务。

---

### 任务 0：初始化仓库审查边界

**文件：**
- 创建：`.gitignore`

- [ ] **步骤 1：初始化 git 仓库**

运行：

```bash
git init
```

预期：输出包含 `Initialized empty Git repository`，并生成 `.git/`。

- [ ] **步骤 2：写入 `.gitignore`**

`.gitignore` 内容：

```gitignore
.env
.venv/
__pycache__/
.pytest_cache/
*.pyc
data/
```

- [ ] **步骤 3：提交规格和计划基线**

运行：

```bash
git add docs .gitignore
git commit -m "docs: add team agent mvp spec and plan"
```

预期：commit 成功。后续每个任务结束提交一次，作为审查节点。

---

### 任务 1：项目脚手架与配置

**文件：**
- 创建：`pyproject.toml`
- 创建：`.env.example`
- 创建：`README.md`
- 创建：`src/team_agent/__init__.py`
- 创建：`src/team_agent/config.py`
- 创建：`tests/conftest.py`
- 创建：`tests/test_config.py`

- [x] **步骤 1：写入项目配置和依赖**

`pyproject.toml` 需要包含以下依赖和 pytest 配置：

```toml
[project]
name = "team-agent"
version = "0.1.0"
description = "Team Agent MVP"
requires-python = ">=3.11"
dependencies = [
  "streamlit>=1.35",
  "requests>=2.31",
  "python-dotenv>=1.0",
  "langgraph>=0.2",
  "mem0ai>=0.1.0",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

`.env.example` 写入：

```bash
TEAM_AGENT_DATA_DIR=data
OPENAI_COMPAT_BASE_URL=http://localhost:8000/v1
OPENAI_COMPAT_API_KEY=replace-me
OPENAI_COMPAT_MODEL=deepseek-reasoner
PROVIDER_REPLAY_REASONING_CONTENT=true
PROVIDER_SEND_PARALLEL_TOOL_CALLS=false
BASH_NETWORK_ALLOWED=true
```

- [x] **步骤 2：定义配置模型和固定身份**

`src/team_agent/config.py` 要提供 `AppConfig`、`MemberProfile`、`AgentProfile`、`load_config()`、`get_member()`、`get_agent_for_member()`。固定配置如下：

```python
MEMBERS = {
    "alice": MemberProfile("alice", "Alice", "支付模块负责人", "alice_agent"),
    "bob": MemberProfile("bob", "Bob", "后端负责人", "bob_agent"),
    "carol": MemberProfile("carol", "Carol", "项目或测试负责人", "carol_agent"),
}

AGENTS = {
    "alice_agent": AgentProfile("alice_agent", "openclaw/hermes-agent", "alice"),
    "bob_agent": AgentProfile("bob_agent", "openclaw/hermes-agent", "bob"),
    "carol_agent": AgentProfile("carol_agent", "openclaw/hermes-agent", "carol"),
    "team_summary_agent": AgentProfile("team_summary_agent", "openclaw/hermes-agent", None),
}
```

配置读取要求：

- 默认 `data_dir = Path("data")`。
- `provider_replay_reasoning_content` 默认 `True`。
- `provider_send_parallel_tool_calls` 默认 `False`，且 runtime 默认不发送该参数。
- `bash_network_allowed` 默认 `True`。

- [x] **步骤 3：写测试 fixtures**

`tests/conftest.py` 提供临时配置：

```python
import pytest
from pathlib import Path
from team_agent.config import AppConfig

@pytest.fixture
def test_config(tmp_path: Path) -> AppConfig:
    return AppConfig(
        data_dir=tmp_path / "data",
        provider_base_url="http://test-provider/v1",
        provider_api_key="test-key",
        provider_model="test-model",
        provider_replay_reasoning_content=True,
        provider_send_parallel_tool_calls=False,
        bash_network_allowed=True,
    )
```

- [x] **步骤 4：写最小配置测试**

`tests/test_config.py` 验证固定用户、Agent 绑定和测试 fixture：

```python
from team_agent.config import get_agent_for_member, get_member


def test_fixed_member_agent_binding():
    assert get_member("alice").display_name == "Alice"
    assert get_agent_for_member("alice").agent_id == "alice_agent"
    assert get_agent_for_member("bob").agent_id == "bob_agent"
    assert get_agent_for_member("carol").agent_id == "carol_agent"


def test_config_fixture_uses_temp_data_dir(test_config):
    assert test_config.data_dir.name == "data"
    assert test_config.provider_replay_reasoning_content is True
    assert test_config.provider_send_parallel_tool_calls is False
```

- [x] **步骤 5：运行脚手架测试**

运行：

```bash
uv run pytest -q
```

预期：`tests/test_config.py` 通过。如果 pytest 因缺少依赖失败，先运行 `uv sync --extra dev` 后重跑。

提交检查点：

```bash
uv sync --extra dev
uv run pytest -q
git add pyproject.toml .env.example README.md src tests docs/superpowers/plans/2026-06-08-team-agent-mvp-implementation.md docs/superpowers/specs/2026-06-08-team-agent-mvp-design.md uv.lock
git commit -m "chore: scaffold team agent project"
```

---

### 任务 2：SQLite、记忆事实源与 transcript

**文件：**
- 创建：`src/team_agent/db.py`
- 创建：`src/team_agent/models.py`
- 创建：`src/team_agent/transcript.py`
- 创建：`src/team_agent/memory.py`
- 创建：`src/team_agent/seed.py`
- 创建：`tests/test_transcript.py`
- 创建：`tests/test_memory.py`

- [ ] **步骤 1：先写 transcript 测试**

`tests/test_transcript.py` 覆盖 seq、jsonl append、非 message 事件不参与 replay：

```python
from team_agent.db import connect_db, init_schema
from team_agent.transcript import append_event, replay_messages

def test_append_event_allocates_seq_and_replay_only_messages(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    append_event(conn, test_config, "s1", {"type": "message", "role": "user", "content": "hello"})
    append_event(conn, test_config, "s1", {"type": "memory", "action": "create", "memory_id": "m1"})
    append_event(conn, test_config, "s1", {"type": "message", "role": "assistant", "content": "hi", "reasoning_content": "thinking"})

    messages = replay_messages(test_config, "s1", include_reasoning_content=True)

    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["reasoning_content"] == "thinking"
```

- [ ] **步骤 2：先写 memory 测试**

`tests/test_memory.py` 覆盖私有隔离、团队共享、软删除、fallback：

```python
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore

def test_private_memory_is_isolated_and_team_memory_is_shared(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    store.create_memory(scope="private", team_id="demo_team", owner_member_id="alice", content="Alice 负责支付模块。", actor_member_id="alice", actor_agent_id="alice_agent")
    store.create_memory(scope="team", team_id="demo_team", owner_member_id=None, content="退款接口计划周三完成。", actor_member_id="alice", actor_agent_id="alice_agent")

    assert store.search_private("demo_team", "alice", "支付")
    assert store.search_private("demo_team", "bob", "支付") == []
    assert store.search_team("demo_team", "退款")

def test_deleted_memory_is_not_returned(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    memory_id = store.create_memory(scope="team", team_id="demo_team", owner_member_id=None, content="旧风险。", actor_member_id="alice", actor_agent_id="alice_agent")
    store.delete_memory(memory_id, actor_member_id="alice", actor_agent_id="alice_agent")

    assert store.search_team("demo_team", "旧风险") == []
```

- [ ] **步骤 3：实现 SQLite schema**

`src/team_agent/db.py` 创建以下表：

- `sessions`
- `turns`
- `transcript_events`
- `pending_tool_confirmations`
- `memories`
- `memory_events`
- `agent_messages`

关键约束：

- `sessions.next_seq` 默认 1。
- `memories.is_deleted` 默认 0。
- `pending_tool_confirmations.status` 可取 `pending | confirmed | cancelled | interrupted`。
- `agent_messages.status` 可取 `unread | read | handled`。

- [ ] **步骤 4：实现 transcript append/replay**

`src/team_agent/transcript.py` 实现：

```python
def append_event(conn, config, session_id: str, event: dict) -> dict: ...
def replay_messages(config, session_id: str, include_reasoning_content: bool = True) -> list[dict]: ...
def transcript_path(config, session_id: str) -> Path: ...
```

要求：

- `append_event` 在 SQLite 事务中读取并递增 `sessions.next_seq`。
- 如果 session 不存在，按 `session_id` 创建最小 session 索引。
- 每行 jsonl 都写入 `seq`、`session_id`、`created`。
- replay 只读取 `type == "message"`。
- replay 移除 `seq`、`session_id`、`turn_id`、`agent_id`、`model`、`finish_reason`、`usage`、`created`。
- 当 `include_reasoning_content=False` 时，从 assistant message 移除 `reasoning_content`。

- [ ] **步骤 5：实现记忆事实源和 seed**

`src/team_agent/memory.py` 实现 `MemoryStore`：

```python
class MemoryStore:
    def create_memory(self, *, scope, team_id, owner_member_id, content, actor_member_id, actor_agent_id, source_session_id=None, source_turn_id=None) -> str: ...
    def update_memory(self, memory_id, content, *, actor_member_id, actor_agent_id) -> None: ...
    def delete_memory(self, memory_id, *, actor_member_id, actor_agent_id) -> None: ...
    def search_private(self, team_id, owner_member_id, query) -> list[dict]: ...
    def search_team(self, team_id, query) -> list[dict]: ...
```

MVP 检索使用 SQLite `LIKE` fallback 即可，mem0 adapter 可实现为可选类：

```python
class Mem0Index:
    def upsert(self, memory_id: str, content: str, metadata: dict) -> None: ...
    def delete(self, memory_id: str) -> None: ...
    def search(self, query: str, filters: dict) -> list[str]: ...
```

`src/team_agent/seed.py` 初始化固定 session 之外的 seed private memories，`source_session_id` 留空，`memory_events.metadata_json` 写 `{"source": "seed"}`。

- [ ] **步骤 6：运行数据层测试**

运行：

```bash
uv run pytest tests/test_transcript.py tests/test_memory.py -q
```

预期：全部 PASS。

提交检查点：

```bash
uv run pytest tests/test_transcript.py tests/test_memory.py -q
git add src/team_agent/db.py src/team_agent/models.py src/team_agent/transcript.py src/team_agent/memory.py src/team_agent/seed.py tests/test_transcript.py tests/test_memory.py
git commit -m "feat: add persistence and memory store"
```

---

### 任务 3：工具层、workspace 与 inbox

**文件：**
- 创建：`src/team_agent/workspace.py`
- 创建：`src/team_agent/tools.py`
- 修改：`src/team_agent/memory.py`
- 创建：`tests/test_workspace_tools.py`

- [ ] **步骤 1：写 workspace 和工具权限测试**

`tests/test_workspace_tools.py` 覆盖读写、路径逃逸、信任模式、团队写确认：

```python
import pytest
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.tools import ToolContext, ToolRegistry

def make_registry(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    return conn, ToolRegistry(test_config, conn, MemoryStore(conn))

def test_workspace_read_write_is_limited_to_current_agent(test_config):
    conn, registry = make_registry(test_config)
    ctx = ToolContext(team_id="demo_team", member_id="alice", agent_id="alice_agent", session_id="s1", turn_id="t1", approval_mode="trusted_workspace")

    result = registry.execute(ctx, "write_file", {"path": "notes.txt", "content": "hello"})
    assert result["status"] == "success"
    assert registry.execute(ctx, "read_file", {"path": "notes.txt"})["content"] == "hello"

    denied = registry.execute(ctx, "read_file", {"path": "../bob_agent/notes.txt"})
    assert denied["status"] == "error"
    assert denied["error_type"] == "workspace_escape"

def test_team_memory_write_requires_confirmation(test_config):
    conn, registry = make_registry(test_config)
    ctx = ToolContext(team_id="demo_team", member_id="alice", agent_id="alice_agent", session_id="s1", turn_id="t1", approval_mode="default")

    result = registry.execute(ctx, "team_memory_write", {"content": "退款接口周三完成。"})

    assert result["status"] == "requires_confirmation"
    assert result["tool_name"] == "team_memory_write"
```

- [ ] **步骤 2：实现 workspace 工具**

`src/team_agent/workspace.py` 实现：

```python
class Workspace:
    def __init__(self, data_dir: Path, agent_id: str): ...
    def resolve(self, path: str) -> Path: ...
    def read_text(self, path: str, max_bytes: int = 65536) -> str: ...
    def write_text(self, path: str, content: str, max_bytes: int = 262144) -> None: ...
    def run_bash(self, command: str, timeout_seconds: int = 30) -> dict: ...
```

要求：

- workspace root 是 `data/workspaces/{agent_id}`。
- `resolve()` 使用 `Path.resolve()` 后确认目标路径仍在 root 下。
- `read_text()` 只读 UTF-8 文本，超限返回错误。
- `write_text()` 自动创建 workspace 内父目录。
- `run_bash()` cwd 固定 root，捕获 stdout/stderr，截断到 20KB。

- [ ] **步骤 3：实现工具 registry 和 schema**

`src/team_agent/tools.py` 实现：

```python
@dataclass
class ToolContext:
    team_id: str
    member_id: str | None
    agent_id: str
    session_id: str
    turn_id: str
    approval_mode: str = "default"
    confirmed_tool_call_id: str | None = None
    executed_arguments: dict | None = None

class ToolRegistry:
    def schemas(self) -> list[dict]: ...
    def requires_confirmation(self, tool_name: str, ctx: ToolContext) -> bool: ...
    def execute(self, ctx: ToolContext, tool_name: str, arguments: dict) -> dict: ...
```

确认规则：

- `read_file` 不确认。
- `write_file` 和 `bash` 在 `default` 下确认，在 `trusted_workspace` 下不确认。
- `team_memory_write/update/delete` 确认。
- `private_memory_delete` 确认。
- `send_message_to_agent` 确认。
- `private_memory_write` 不确认。
- `private_memory_update` 不确认。

工具执行返回结构统一：

```python
{"status": "success", ...}
{"status": "requires_confirmation", "tool_name": "...", "arguments": {...}}
{"status": "error", "error_type": "...", "message": "..."}
```

- [ ] **步骤 4：实现 inbox 工具**

在 `ToolRegistry.execute()` 中实现 `send_message_to_agent`：

- 目标只允许 `alice_agent`、`bob_agent`、`carol_agent`。
- 写入 `agent_messages` 表。
- 返回 `message_id`。
- 不自动写入团队记忆。
- 不自动触发目标 Agent。

- [ ] **步骤 5：运行工具测试**

运行：

```bash
uv run pytest tests/test_workspace_tools.py tests/test_memory.py -q
```

预期：全部 PASS。

提交检查点：

```bash
uv run pytest tests/test_workspace_tools.py tests/test_memory.py -q
git add src/team_agent/workspace.py src/team_agent/tools.py src/team_agent/memory.py tests/test_workspace_tools.py
git commit -m "feat: add tools and agent workspaces"
```

---

### 任务 4：Provider、Prompt 与 ReAct Runtime

**文件：**
- 创建：`src/team_agent/provider.py`
- 创建：`src/team_agent/prompts.py`
- 创建：`src/team_agent/runtime.py`
- 修改：`src/team_agent/tools.py`
- 创建：`tests/test_runtime.py`

- [ ] **步骤 1：写 runtime 测试**

`tests/test_runtime.py` 覆盖串行工具、确认挂起、取消、中断补齐：

```python
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.provider import MockChatProvider
from team_agent.runtime import AgentRuntime, RunRequest
from team_agent.tools import ToolRegistry
from team_agent.transcript import replay_messages

def build_runtime(test_config, responses):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = MockChatProvider(responses)
    return conn, AgentRuntime(test_config, conn, provider, tools)

def test_runtime_executes_tool_calls_serially(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "reasoning_content": "需要读写私有记忆。",
            "tool_calls": [
                {"id": "call_1", "type": "function", "function": {"name": "private_memory_read", "arguments": "{\"query\":\"支付\"}"}},
                {"id": "call_2", "type": "function", "function": {"name": "private_memory_write", "arguments": "{\"content\":\"Alice 负责支付模块。\"}"}},
            ],
            "finish_reason": "tool_calls",
        },
        {"role": "assistant", "content": "已记录。", "reasoning_content": "工具完成。", "finish_reason": "stop"},
    ]
    conn, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(RunRequest(session_id="s1", team_id="demo_team", member_id="alice", agent_id="alice_agent", user_content="我负责支付模块"))

    assert result.status == "completed"
    messages = replay_messages(test_config, "s1")
    assert [m["role"] for m in messages] == ["user", "assistant", "tool", "tool", "assistant"]

def test_runtime_pauses_on_confirmation_tool(test_config):
    responses = [
        {
            "role": "assistant",
            "content": None,
            "reasoning_content": "用户要求共享团队空间。",
            "tool_calls": [
                {"id": "call_1", "type": "function", "function": {"name": "team_memory_write", "arguments": "{\"content\":\"退款接口周三完成。\"}"}},
            ],
            "finish_reason": "tool_calls",
        }
    ]
    conn, runtime = build_runtime(test_config, responses)

    result = runtime.run_turn(RunRequest(session_id="s1", team_id="demo_team", member_id="alice", agent_id="alice_agent", user_content="同步到团队空间"))

    assert result.status == "pending_confirmation"
    pending = conn.execute("select tool_call_id, tool_name from pending_tool_confirmations where status='pending'").fetchone()
    assert tuple(pending) == ("call_1", "team_memory_write")
```

- [ ] **步骤 2：实现 Provider client 和 mock**

`src/team_agent/provider.py` 实现：

```python
class ChatProvider:
    def complete(self, *, model: str, messages: list[dict], tools: list[dict]) -> dict: ...

class OpenAICompatibleProvider(ChatProvider):
    def complete(self, *, model: str, messages: list[dict], tools: list[dict]) -> dict: ...

class MockChatProvider(ChatProvider):
    def __init__(self, responses: list[dict]): ...
    def complete(self, *, model: str, messages: list[dict], tools: list[dict]) -> dict: ...
```

要求：

- OpenAI-compatible client POST `{base_url}/chat/completions`。
- 默认请求字段只包含 `model`、`messages`、`tools`、`tool_choice: "auto"`。
- 不发送 `parallel_tool_calls`，除非配置显式为 true。
- Provider 返回原始 `usage`、`model`、`finish_reason`、`reasoning_content`。
- 失败重试 1 次。

- [ ] **步骤 3：实现 prompts**

`src/team_agent/prompts.py` 实现：

```python
def base_system_prompt() -> str: ...
def agent_profile_message(member_id: str | None, agent_id: str, team_id: str) -> dict: ...
def build_messages(profile_message: dict, replayed_messages: list[dict]) -> list[dict]: ...
```

`base_system_prompt()` 必须包含规格中的工具确认、记忆读取、权限边界、串行副作用策略。不要把长期记忆直接注入 prompt。

- [ ] **步骤 4：实现 ReAct runtime**

`src/team_agent/runtime.py` 实现：

```python
@dataclass
class RunRequest:
    session_id: str
    team_id: str
    member_id: str | None
    agent_id: str
    user_content: str
    approval_mode: str = "default"

@dataclass
class RunResult:
    status: str
    session_id: str
    turn_id: str
    pending_tool_call_id: str | None = None

class AgentRuntime:
    def run_turn(self, request: RunRequest) -> RunResult: ...
    def confirm_tool(self, session_id: str, turn_id: str, tool_call_id: str, executed_arguments: dict) -> RunResult: ...
    def cancel_tool(self, session_id: str, turn_id: str, tool_call_id: str) -> RunResult: ...
    def interrupt_turn(self, session_id: str, turn_id: str) -> RunResult: ...
```

运行规则：

- 用户消息先追加为 `type="message"`。
- 每次 Provider assistant response 原样追加为 assistant message。
- `tool_calls` 按数组顺序串行执行。
- 普通工具立即追加 tool message。
- 确认型工具写 `pending_tool_confirmations` 并返回 `pending_confirmation`。
- `confirm_tool()` 执行确认工具，tool result 记录 `confirmed_by_user`、`original_arguments`、`executed_arguments`，然后继续同一 turn。
- `cancel_tool()` 追加 `cancelled_by_user` tool result，然后继续后续 tool_calls 或下一次模型调用。
- `interrupt_turn()` 为当前及后续未执行 tool calls 补齐 `interrupted` tool result，写 checkpoint，turn 变为 `interrupted`。
- 每 turn 最多 5 次模型调用、8 次工具调用、3 次工具错误。

LangGraph 集成采用最小包装：先实现上述 deterministic runtime，随后用一个简单 graph node 调用 `run_turn` 服务，避免为了图结构牺牲 MVP 可测性。

- [ ] **步骤 5：运行 runtime 测试**

运行：

```bash
uv run pytest tests/test_runtime.py tests/test_transcript.py tests/test_workspace_tools.py -q
```

预期：全部 PASS。

提交检查点：

```bash
uv run pytest tests/test_runtime.py tests/test_transcript.py tests/test_workspace_tools.py -q
git add src/team_agent/provider.py src/team_agent/prompts.py src/team_agent/runtime.py src/team_agent/tools.py tests/test_runtime.py
git commit -m "feat: add react runtime"
```

---

### 任务 5：Service 层与 Streamlit UI

**文件：**
- 创建：`src/team_agent/services.py`
- 创建：`app.py`
- 创建：`tests/test_services.py`
- 修改：`README.md`

- [ ] **步骤 1：写 service 测试**

`tests/test_services.py` 覆盖登录隔离、session 创建、inbox 处理、团队摘要入口：

```python
from team_agent.db import connect_db, init_schema
from team_agent.memory import MemoryStore
from team_agent.services import AppServices

def test_login_returns_bound_agent_and_rejects_unknown_user(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    services = AppServices(test_config, conn)

    alice = services.login("alice", "demo")

    assert alice.member_id == "alice"
    assert alice.agent_id == "alice_agent"
    assert services.login("mallory", "demo") is None

def test_member_cannot_create_session_for_other_agent(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    services = AppServices(test_config, conn)

    session = services.create_session(member_id="bob")

    assert session.agent_id == "bob_agent"
    assert session.member_id == "bob"
```

- [ ] **步骤 2：实现 services**

`src/team_agent/services.py` 实现：

```python
class AppServices:
    def login(self, username: str, password: str): ...
    def create_session(self, member_id: str): ...
    def list_sessions(self, member_id: str): ...
    def send_user_message(self, session_id: str, member_id: str, content: str, approval_mode: str): ...
    def confirm_pending_tool(self, session_id: str, turn_id: str, tool_call_id: str, executed_arguments: dict): ...
    def cancel_pending_tool(self, session_id: str, turn_id: str, tool_call_id: str): ...
    def interrupt_turn(self, session_id: str, turn_id: str): ...
    def list_private_memories(self, member_id: str): ...
    def list_team_memories(self, team_id: str = "demo_team"): ...
    def update_memory_from_ui(self, memory_id: str, content: str, actor_member_id: str): ...
    def delete_memory_from_ui(self, memory_id: str, actor_member_id: str): ...
    def list_inbox(self, member_id: str): ...
    def handle_inbox_message(self, member_id: str, message_id: str, session_id: str): ...
    def run_team_summary(self, member_id: str): ...
```

要求：

- UI/service 不接受任意 `agent_id` 来覆盖当前用户绑定 Agent。
- 管理 UI 记忆操作写 `memory_events`，不写聊天 `type="message"`。
- `handle_inbox_message()` 只有目标 member 能处理 inbox；处理后向当前 session 追加 user message：`[Inbox from alice_agent] ...`。
- `run_team_summary()` 创建或复用 `team_summary_agent` session，只读团队记忆。

- [ ] **步骤 3：实现 Streamlit UI**

`app.py` 页面结构：

- 未登录：登录页，用户名只允许 `alice | bob | carol`，演示口令为 `demo`。
- 登录后侧边栏：当前用户、当前 Agent、approval mode 切换、new session、退出登录。
- Tabs：
  - `Chat`：消息列表、reasoning 折叠区、tools 折叠时间线、pending confirmation 卡片、普通输入框、中断按钮。
  - `My Memory`：私有记忆列表，编辑、删除、共享到团队空间。
  - `Team Space`：团队记忆列表，编辑、删除。
  - `Inbox`：inbox 列表和“用当前 Agent 处理”。
  - `Team Summary`：运行团队总结 Agent。

UI 约束：

- 不提供用户切换下拉框。
- pending confirmation 期间禁用普通输入框。
- 确认卡片允许编辑 JSON 参数；保存时传入 `executed_arguments`。
- `reasoning_content` 默认折叠展示。
- 工具轨迹默认折叠展示。
- 不做 workspace 文件浏览器。

- [ ] **步骤 4：运行 service 测试和启动 UI**

运行：

```bash
uv run pytest tests/test_services.py tests/test_runtime.py -q
uv run streamlit run app.py
```

预期：

- pytest 全部 PASS。
- Streamlit 启动后展示登录页。
- Alice 登录后不能通过 UI 切换到 Bob，只能退出再登录。

提交检查点：

```bash
uv run pytest tests/test_services.py tests/test_runtime.py -q
git add src/team_agent/services.py app.py tests/test_services.py README.md
git commit -m "feat: add streamlit app services"
```

---

### 任务 6：演示数据、端到端流程与 README

**文件：**
- 修改：`src/team_agent/seed.py`
- 修改：`src/team_agent/services.py`
- 修改：`README.md`
- 创建：`tests/test_demo_flow.py`

- [ ] **步骤 1：写 demo flow 测试**

`tests/test_demo_flow.py` 使用 mock provider 覆盖核心演示链：

```python
from team_agent.db import connect_db, init_schema
from team_agent.provider import MockChatProvider
from team_agent.runtime import AgentRuntime, RunRequest
from team_agent.memory import MemoryStore
from team_agent.tools import ToolRegistry

def test_alice_share_then_bob_reads_team_memory(test_config):
    conn = connect_db(test_config)
    init_schema(conn)
    store = MemoryStore(conn)
    tools = ToolRegistry(test_config, conn, store)
    provider = MockChatProvider([
        {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "private_memory_write", "arguments": "{\"content\":\"Alice 负责支付模块，计划周三完成退款接口。\"}"}}], "finish_reason": "tool_calls"},
        {"role": "assistant", "content": "已记入私有记忆。", "finish_reason": "stop"},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "call_2", "type": "function", "function": {"name": "team_memory_write", "arguments": "{\"content\":\"Alice 计划周三完成退款接口。\"}"}}], "finish_reason": "tool_calls"},
        {"role": "assistant", "content": "已同步团队空间。", "finish_reason": "stop"},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "call_3", "type": "function", "function": {"name": "team_memory_read", "arguments": "{\"query\":\"支付模块状态\"}"}}], "finish_reason": "tool_calls"},
        {"role": "assistant", "content": "团队空间显示 Alice 计划周三完成退款接口。", "finish_reason": "stop"},
    ])
    runtime = AgentRuntime(test_config, conn, provider, tools)

    runtime.run_turn(RunRequest("alice_s1", "demo_team", "alice", "alice_agent", "我负责支付模块，周三前完成退款接口"))
    pending = runtime.run_turn(RunRequest("alice_s1", "demo_team", "alice", "alice_agent", "帮我同步到团队空间"))
    runtime.confirm_tool("alice_s1", pending.turn_id, pending.pending_tool_call_id, {"content": "Alice 计划周三完成退款接口。"})
    bob = runtime.run_turn(RunRequest("bob_s1", "demo_team", "bob", "bob_agent", "团队里支付模块现在什么状态？"))

    assert bob.status == "completed"
    assert store.search_team("demo_team", "退款接口")
```

- [ ] **步骤 2：完善 seed 和初始化入口**

`src/team_agent/seed.py` 提供：

```python
def initialize_demo(config) -> None: ...
```

要求：

- 创建 `data/`、`data/sessions/`、`data/workspaces/`。
- 初始化 SQLite schema。
- 写入 Alice/Bob/Carol 的私有 seed memory。
- 不写公共团队记忆。
- seed 可重复运行，不重复插入相同 seed memory。

- [ ] **步骤 3：完善 README**

`README.md` 写明：

```markdown
# Team Agent MVP

## 安装
uv sync --extra dev
cp .env.example .env

## 初始化演示数据
uv run python -m team_agent.seed

## 运行
uv run streamlit run app.py

## 测试
uv run pytest -q

## 演示流程
1. Alice 登录，输入“我负责支付模块，周三前完成退款接口。”
2. Alice 要求同步团队空间，确认卡片后写入团队记忆。
3. Bob 登录询问支付模块状态。
4. Carol 登录询问团队风险。
5. 运行 Team Summary。
6. 演示 write_file/bash 默认确认和 trusted_workspace。
```

- [ ] **步骤 4：运行端到端测试**

运行：

```bash
uv run pytest tests/test_demo_flow.py tests/test_runtime.py tests/test_services.py -q
```

预期：全部 PASS。

提交检查点：

```bash
uv run pytest tests/test_demo_flow.py tests/test_runtime.py tests/test_services.py -q
git add src/team_agent/seed.py src/team_agent/services.py README.md tests/test_demo_flow.py
git commit -m "test: add demo flow coverage"
```

---

### 任务 7：最终验收与收敛

**文件：**
- 修改：`README.md`
- 修改：必要时只改前述实现文件和测试文件

- [ ] **步骤 1：运行全量自动化测试**

运行：

```bash
uv run pytest -q
```

预期：所有测试 PASS。

- [ ] **步骤 2：检查规格成功标准覆盖**

逐项核对以下命令和现象：

```bash
uv run pytest tests/test_memory.py -q
uv run pytest tests/test_runtime.py -q
uv run pytest tests/test_workspace_tools.py -q
uv run pytest tests/test_services.py -q
uv run pytest tests/test_demo_flow.py -q
```

预期：

- 记忆隔离、软删除、fallback 相关测试 PASS。
- 串行 tool_calls、pending confirmation、取消、中断补齐测试 PASS。
- workspace 防逃逸、默认确认、`trusted_workspace` 测试 PASS。
- 登录隔离、session 绑定、inbox 测试 PASS。
- Alice 共享后 Bob 读取团队记忆的 demo flow PASS。

- [ ] **步骤 3：手动启动 Streamlit 验收**

运行：

```bash
uv run python -m team_agent.seed
uv run streamlit run app.py
```

手动验收：

- Alice/Bob/Carol 可分别登录，不能用下拉框切换用户。
- Alice 私有写入后 Bob 私有检索不可见。
- Alice 团队空间写入出现确认卡片，确认后 Bob/Carol 可读。
- pending confirmation 期间普通输入框禁用。
- `reasoning_content` 和工具轨迹可折叠展示。
- `write_file`/`bash` 默认确认，切换 `trusted_workspace` 后当前 session 免确认。
- `send_message_to_agent` 需要确认，Bob inbox 可见，默认不自动执行。
- jsonl transcript 中 assistant tool call 都有对应 tool result。

- [ ] **步骤 4：检查 replay 文件**

用以下命令检查 jsonl：

```bash
find data/sessions -name "*.jsonl" -print
python - <<'PY'
from pathlib import Path
import json
for path in Path("data/sessions").rglob("*.jsonl"):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    seqs = [row["seq"] for row in rows]
    assert seqs == sorted(seqs), path
    for row in rows:
        if row.get("type") == "message" and row.get("role") == "assistant" and row.get("tool_calls"):
            ids = [c["id"] for c in row["tool_calls"]]
            for call_id in ids:
                assert any(r.get("type") == "message" and r.get("role") == "tool" and r.get("tool_call_id") == call_id for r in rows), (path, call_id)
print("jsonl transcript check passed")
PY
```

预期：输出 `jsonl transcript check passed`。

- [ ] **步骤 5：收敛 README 和运行说明**

确认 `README.md` 包含：

- 安装命令。
- `.env` 配置说明。
- 初始化 seed 命令。
- Streamlit 启动命令。
- 自动化测试命令。
- 手动演示流程。
- 说明当前不是生产级 bash 沙箱。

提交检查点：

```bash
uv run pytest -q
uv run python -m team_agent.seed
git add README.md src tests app.py pyproject.toml .env.example
git commit -m "chore: finalize mvp validation"
```

---

## 计划自检

规格覆盖：

- 用户与身份：任务 1、5 覆盖固定用户、登录、不能 UI 切换。
- 仓库审查边界：任务 0 初始化 git，并要求任务级提交。
- 技术栈：任务 1、4、5 覆盖 Streamlit、SQLite、jsonl、Provider、LangGraph 最小包装。
- 会话模型与 transcript：任务 2、4、7 覆盖 session、turn、seq、jsonl、replay、interrupt。
- 记忆模型：任务 2、3、6 覆盖私有/团队记忆、软删除、审计、SQLite fallback、seed private memory。
- ReAct runtime：任务 3、4 覆盖真实 tool_calls、串行执行、确认挂起、取消、恢复、中断补齐。
- workspace：任务 3、5、7 覆盖 `read_file`、`write_file`、`bash`、防逃逸、approval mode。
- Agent inbox：任务 3、5、6 覆盖确认型发送、inbox、用户主动处理。
- UI：任务 5、7 覆盖登录、聊天、记忆管理、团队空间、Inbox、Team Summary、reasoning/tools 折叠展示。
- 测试与验收：任务 2-7 覆盖自动化测试和手动演示。

范围控制：

- 不实现完整 FastAPI。
- 不实现完整 workspace 文件浏览器。
- 不实现生产级 bash 沙箱。
- 不实现自动 session summary 和历史会话检索。
- 不实现复杂权限、审批流或 Agent 无限自治通信。
