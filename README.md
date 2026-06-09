# Team Agent MVP

本仓库是一个本地演示版团队协作 ReAct Agent。源码采用 `src/` layout，核心包位于 `src/team_agent/`，Streamlit 入口为 `app.py`，测试位于 `tests/`。

## 安装

```bash
uv sync --extra dev
cp .env.example .env
```

按本地 OpenAI-compatible Chat Completions Provider 修改 `.env` 中的地址、API Key 和模型名。自动化测试使用 `MockChatProvider`，不需要真实模型服务。

`.env` 常用配置：

- `TEAM_AGENT_DATA_DIR`：本地 SQLite、jsonl transcript 和 workspace 数据目录，默认 `data`。
- `OPENAI_COMPAT_BASE_URL`、`OPENAI_COMPAT_API_KEY`、`OPENAI_COMPAT_MODEL`：OpenAI-compatible Chat Completions Provider 配置。
- `PROVIDER_REPLAY_REASONING_CONTENT`：replay 时是否带回 `reasoning_content`，默认 `true`。
- `PROVIDER_SEND_PARALLEL_TOOL_CALLS`：是否向 Provider 显式发送 `parallel_tool_calls`，默认 `false`。
- `BASH_NETWORK_ALLOWED`：是否允许 bash 工具执行明显的网络命令，默认 `true`。

## 初始化演示数据

```bash
uv run python -m team_agent.seed
```

初始化会创建 `data/`、`data/sessions/`、`data/workspaces/`，初始化 SQLite schema，并写入 Alice、Bob、Carol 的私有 seed memory。该命令可重复运行，不会重复插入相同 seed memory，也不会写入公共团队记忆。

## 运行

```bash
uv run python -m team_agent.seed
uv run streamlit run app.py
```

登录用户固定为 `alice`、`bob`、`carol`，演示口令为 `demo`。每个用户只能进入自己绑定的 Agent；切换用户需要退出登录或新开浏览器会话。

注意：当前 MVP 只做本地演示级 workspace 边界、命令超时、输出截断和若干危险命令拦截；`bash` 工具不是生产级沙箱，也不提供生产级进程、文件系统或网络隔离。

## 测试

```bash
uv run pytest -q
```

任务 6 相关验证：

```bash
uv run pytest tests/test_demo_flow.py tests/test_runtime.py tests/test_services.py -q
```

## 演示流程

1. Alice 登录并创建新会话，输入“我负责支付模块，周三前完成退款接口。”
2. Alice 要求“帮我把退款接口计划记录到团队空间”。
3. `alice_agent` 返回 `team_memory_write` tool call，确认卡片出现后确认写入团队记忆。
4. Bob 登录并创建新会话，询问“团队里支付模块现在什么状态？”
5. Carol 登录并询问团队当前风险。
6. 运行 Team Summary，查看基于团队空间的摘要。
7. 让 Alice 给 `bob_agent` 发送一条 inbox 消息，确认后在 Bob 的 Inbox 中查看并处理。
8. 演示 `write_file` 或 `bash` 默认需要确认；切换 `trusted_workspace` 后，当前 session 内 workspace 写入和 bash 免确认。
9. 在 pending confirmation 期间确认普通输入框不可继续发送新消息；确认、取消或中断后再继续。
10. 展开聊天记录中的 reasoning 和 tool trace 折叠区，确认工具调用和结果已增量写入会话轨迹。

## MVP 页面

- Chat：当前用户绑定 Agent 的会话、工具确认卡片、reasoning 和工具轨迹折叠展示。
- My Memory：当前用户私有记忆编辑、删除、共享到团队空间。
- Team Space：团队记忆编辑和删除。
- Inbox：处理其他 Agent 发给当前用户的消息。
- Team Summary：运行独立 `team_summary_agent` 生成团队摘要。
