# Team Agent MVP 设计规格

## 背景

目标是构建一个最快可演示的通用团队协作 Agent MVP。系统面向团队协作场景，而不是虚拟陪伴或完全自治的多 Agent 办公系统。

MVP 重点验证：

- 每位成员拥有一个绑定的助手 Agent。
- 成员与自己的 Agent 独立对话，并形成私有长期记忆。
- 成员或 Agent 可以显式共享内容到团队公共记忆。
- 其他成员的 Agent 可以读取公共记忆回答问题。
- 团队总结 Agent 可以读取公共记忆生成团队摘要。
- 每个成员 Agent 都是真正的 ReAct Agent，基于 OpenAI-compatible Chat Completions `tool_calls` 自主规划和调用工具。
- 每个 Agent 拥有独立 workspace，并默认提供 `read_file`、`write_file`、`bash` 工具。
- 每个会话的 Agent 执行过程以 jsonl 增量记录，兼容 OpenAI-compatible Chat Completions message 格式。

当前项目根路径为 `/home/y30076268/01-codeRepos/team-agent`。当前阶段不初始化 git。

## 非目标

MVP 暂不实现以下能力：

- 复杂权限系统。
- 自动判断哪些私有记忆应该共享。
- Agent 之间无限自治聊天。
- 多层组织架构。
- 生产级用户管理和密码体系。
- 完整 trace viewer。
- 完整任务管理、审批流或项目管理系统。
- 完整 IDE、workspace 文件浏览器或文件上传系统。
- 生产级 bash 沙箱和网络隔离。

## 用户与身份

MVP 至少包含 3 个固定演示用户：

- Alice：支付模块负责人。
- Bob：后端负责人。
- Carol：项目或测试负责人。

每个用户绑定一个助手 Agent：

- `alice_agent`
- `bob_agent`
- `carol_agent`

演示版也不能通过 UI 随意切换用户。用户必须通过登录入口进入系统。第一版优先使用 Streamlit session 绑定当前 `member_id`，业务逻辑从当前登录态解析用户，不接受前端或模型工具参数直接传入 `member_id` 进行身份切换。

用户切换必须通过退出登录或新开浏览器会话完成。

MVP 使用固定用户和简单演示口令登录，不做注册、密码哈希和用户管理页面。登录成功后写入当前 Streamlit session；退出登录清除 session。

## MVP 技术选型

推荐最快演示栈：

- UI：Streamlit。
- API：FastAPI 延后。第一版由 Streamlit 直接调用 runtime/service 层，service 层不依赖 UI，便于后续挂载 FastAPI。
- Agent 编排：LangGraph。
- 长期记忆：mem0。
- 元数据存储：SQLite。
- 会话轨迹：本地 jsonl 文件。
- 模型接口：OpenAI-compatible Chat Completions Provider。
- Python 项目结构：采用标准 `src/` layout，源码位于 `src/team_agent/`，测试位于 `tests/`，Streamlit 入口保留在项目根目录 `app.py`。

选择理由：

- Streamlit 最快做出演示界面。
- LangGraph 便于实现真实 ReAct loop，并为后续扩展多 Agent 通信、handoff 和团队总结流程保留边界。
- mem0 用作长期记忆语义检索索引，SQLite 作为记忆事实源。
- SQLite 和 jsonl 足够支撑本地 MVP，避免过早引入复杂基础设施。
- `src/` layout 能避免测试时误导入项目根目录下的未安装包，目录结构也更接近常见开源 Python 项目。

Provider 配置采用保守兼容策略：

- 默认使用一个明确配置的 OpenAI-compatible Chat Completions Provider。
- Provider 必须支持 `tools`、assistant `tool_calls` 和 `role = "tool"` messages。
- 默认不发送 `parallel_tool_calls`，避免兼容 Provider 因未知字段报错。
- replay 默认携带已有 `reasoning_content`，避免 thinking 模型在连续工具调用上下文中因缺失字段报错；若 Provider 不兼容，可通过配置关闭。
- `reasoning_content` 不参与业务判断，但会记录、replay，并在 UI 中以折叠区域展示。

## 会话模型

每个用户可以创建多个会话。

会话行为：

- `new session` 会开启新的聊天上下文。
- 私有长期记忆跨 session 保留。
- 公共团队记忆跨用户、跨 session 共享。
- session 内的消息和工具调用以 jsonl 增量追加。
- MVP 暂不实现自动 session summary 和历史 session 语义检索，仅保留扩展空间。
- 同一 session 同时只能有一个 running 或 pending turn。
- 用户可以中断当前 ReAct turn；中断不回滚已写入 transcript 的消息和工具结果。

建议路径：

```text
data/sessions/{user_id}/{session_id}.jsonl
```

SQLite 同时保存 session/turn 索引状态：

- `sessions`：`id`、`team_id`、`member_id`、`agent_id`、`status`、`pending_turn_id`、`transcript_path`、`next_seq`、`created_at`、`updated_at`。
- `turns`：`id`、`session_id`、`status`、`model_call_count`、`tool_call_count`、`pending_tool_call_id`、`created_at`、`updated_at`。
- `pending_tool_confirmations`：持久化等待用户确认的工具调用，刷新页面后仍可继续确认或取消。
- `transcript_events`：为 jsonl append 提供轻量索引和恢复状态。

`seq` 由 SQLite session 状态分配。追加 transcript 时先在 SQLite 预留 `seq`，再写 jsonl 并 flush，最后标记 `jsonl_written = true`。MVP 不追求跨进程强一致，但要保证单进程演示中 session 内严格有序。

## 记忆模型

MVP 记忆分为三类：

```text
private memory
shared team memory
session summary
```

私有记忆：

- 按 user 和 agent 隔离。
- 记录成员职责、偏好、项目上下文、历史承诺。
- 其他用户和 Agent 默认不可读取。

公共团队记忆：

- 按 team 隔离。
- 由用户或 Agent 显式共享产生。
- 所有团队成员的 Agent 可读取。

会话摘要：

- 用于历史会话检索。
- 可以从 jsonl transcript 派生。
- MVP 暂不实现自动生成；后续再接入历史会话检索。

建议 namespace：

```text
private:team:{team_id}:member:{member_id}:agent:{agent_id}
shared:team:{team_id}
summary:team:{team_id}:member:{member_id}:session:{session_id}
```

共享策略：

- MVP 不做自动共享写入。
- 私有记忆可以由 Agent 自主写入，但只允许写用户明确陈述的稳定事实、偏好、承诺和项目上下文。
- 私有记忆进入公共记忆必须通过显式操作。
- 显式操作可以是 UI 按钮，也可以是用户明确指令，例如“把这条同步到团队记忆”。自然语言触发团队空间写入、编辑或删除时，模型可以产生对应 tool call，但 runtime 必须展示可编辑确认卡片，用户确认后才执行。
- 公共团队记忆和私有记忆都支持编辑、删除；删除采用软删除，检索只返回当前有效记录。

SQLite 是记忆事实源，mem0 是可重建语义检索索引。统一使用 `memories` 表承载私有和团队记忆：

```text
memories
- id
- scope              private | team
- team_id
- owner_member_id   private 必填，team 可空
- content
- version
- is_deleted
- index_status      pending | indexed | stale | failed
- index_error
- created_by_member_id
- source_agent_id
- source_session_id
- source_turn_id
- created_at
- updated_at

memory_events
- id
- memory_id
- action            create | update | delete | share
- actor_member_id
- actor_agent_id
- session_id
- turn_id
- previous_content
- new_content
- metadata_json
- created_at
```

检索流程先从 mem0 得到候选 `memory_id`，再回 SQLite 校验权限、删除状态和当前版本。mem0 不可用或同步失败时 fallback 到 SQLite 关键词检索。记忆写入以 SQLite 成功为准，mem0 同步失败只更新 `index_status`，不阻断业务。

## Agent 组成

MVP 包含：

- `alice_agent`
- `bob_agent`
- `carol_agent`
- `team_summary_agent`

成员 Agent 的职责：

- 与绑定用户对话。
- 读取自己的私有记忆。
- 在需要时读取公共团队记忆。
- 自主判断并写入当前用户明确事实到私有记忆。
- 在用户显式确认后写入、编辑或删除公共团队记忆。
- 读写当前 Agent 独立 workspace 文件，并在用户确认或信任模式下执行 bash。

团队总结 Agent 的职责：

- 读取公共团队记忆。
- 生成团队状态摘要。

`team_summary_agent` 作为独立团队摘要入口，有独立 transcript。MVP 中它只读取当前有效公共团队记忆，不读取成员私有 transcript 或私有 session summary。

所有成员 Agent 都是同一种通用 Agent 类型，例如 `openclaw/hermes-agent`。它们共享基础 system prompt；差异来自固定 agent profile、绑定成员、私有记忆、公共记忆检索结果和 workspace。Agent profile 固定配置化，长期变化信息进入私有记忆，不把完整 system prompt 存进记忆。

演示角色作为私有 seed memory 初始化：

- Alice 私有记忆：`Alice 是支付模块负责人。`
- Bob 私有记忆：`Bob 是后端负责人。`
- Carol 私有记忆：`Carol 是项目或测试负责人。`

这些 seed memory 不自动进入公共团队记忆。跨成员可见信息只来自公共团队记忆。

MVP 支持极简 Agent 间通信，但不做无限自治聊天：

- 工具：`send_message_to_agent(target_agent_id, content)`。
- 该工具是确认型工具，必须展示可编辑确认卡片。
- 目标只允许 `alice_agent`、`bob_agent`、`carol_agent`。
- 发送内容进入目标 Agent/用户 inbox，不自动触发接收方 Agent 执行。
- 接收方用户登录后可查看 inbox，并选择“用当前 Agent 处理”。
- inbox 消息默认不参与 jsonl replay；只有用户主动处理时，才作为当前 session 的用户上下文进入 transcript。

## ReAct Runtime 与工具

每个成员 Agent 都是真正的 ReAct Agent。Runtime 不伪造模型自主工具调用，只执行 Provider 返回的 assistant `tool_calls`。

默认工具集：

```text
private_memory_read(query)
private_memory_write(content)
private_memory_update(memory_id, content)
private_memory_delete(memory_id)

team_memory_read(query)
team_memory_write(content)
team_memory_update(memory_id, content)
team_memory_delete(memory_id)

read_file(path)
write_file(path, content)
bash(command)

send_message_to_agent(target_agent_id, content)
```

工具权限规则：

- `private_*` 只能操作当前登录成员自己的私有记忆，工具参数不接受 `member_id`。
- `team_*` 只能操作当前 team 的公共记忆，团队空间对整个 `demo_team` 可见，不支持选择共享范围。
- `team_memory_write/update/delete` 必须用户确认。
- `private_memory_delete` 必须用户确认。
- `private_memory_write` 可由 Agent 自主调用。
- `private_memory_update` 在当前 turn 明确要求更正私有记忆时可直接执行。
- `send_message_to_agent` 必须用户确认。

工具执行规则：

- 如果 assistant 一次返回多个 `tool_calls`，runtime 按数组顺序串行执行，不并行执行，也不重排。
- 遇到确认型工具时，当前 ReAct turn 挂起，UI 展示绑定 `turn_id + tool_call_id` 的可编辑确认卡片。
- 挂起期间当前 session 不允许发送新的普通用户消息，只能确认、编辑后确认、取消或中断当前 turn。
- 用户确认后执行工具并追加对应 `role = "tool"` result；用户取消时追加 `cancelled_by_user` tool result。
- 用户编辑确认型工具参数时，不改写原始 assistant `tool_calls[].function.arguments`，在 tool result 和审计事件中记录 `original_arguments` 与 `executed_arguments`。
- 在当前 assistant message 的全部 tool calls 都有对应 tool result 前，不发起下一次模型调用。
- 用户中断时，未执行 tool call 必须补齐 `interrupted` tool result，保证 replay 合法。

ReAct loop 边界：

- 每个 turn 创建一个 `turn_id`。
- 默认最多 5 次模型调用，最多 8 次工具调用。
- 工具错误作为 tool result 返回给模型，ReAct loop 可继续；默认最多 3 次工具错误。
- Provider 调用失败最多重试 1 次；仍失败则结束当前 turn、记录错误事件，并保留 session。

基础 system prompt 必须说明：

- Agent 是通用型 `openclaw/hermes-agent` 团队协作助手。
- Agent 绑定当前登录成员，只能代表该成员行动。
- 需要身份、偏好、历史承诺、项目上下文时，应主动调用私有记忆读取工具。
- 回答团队状态前，应调用团队记忆读取工具。
- 团队空间写入、编辑、删除，Agent 间消息和私有删除需要用户确认。
- 需要确认的工具会暂停执行；涉及副作用或依赖关系时尽量一次只调用一个工具。
- 不要尝试通过工具参数指定或冒充其他 member。
- 团队状态只能来自团队空间；没有共享信息时要明确说明团队空间暂无相关记录。

## Agent Workspace

每个 Agent 拥有独立 workspace：

```text
data/workspaces/{agent_id}/
```

workspace 工具规则：

- `read_file(path)` 只能读当前 Agent workspace 内 UTF-8 文本文件，默认不需要确认。
- `write_file(path, content)` 只能写当前 Agent workspace 内 UTF-8 文本文件。
- `bash(command)` 默认工作目录为当前 Agent workspace。
- 工具实现层必须做路径规范化和边界校验，禁止通过 `../`、绝对路径或软链接逃逸 workspace。
- `read_file` 和 `write_file` 只支持文本内容，读取和写入大小需要限制。
- `bash` 需要 timeout、stdout/stderr 截断，禁止后台长驻命令。
- bash 网络访问由配置开关控制；MVP 不承诺生产级网络沙箱。
- workspace 文件不自动进入私有记忆或团队记忆；Agent 必须通过 `read_file` 显式读取。
- MVP 不做 workspace 文件浏览器。

workspace 工具确认模式：

```text
approval_mode = default | trusted_workspace
```

- 默认模式下，`write_file` 和 `bash` 需要确认。
- `trusted_workspace` 只在当前 session 生效，不持久化为长期偏好。
- `trusted_workspace` 下，`write_file` 和 `bash` 不需要确认，但仍受 workspace 边界、timeout、输出截断和安全校验约束。
- `trusted_workspace` 不免除团队空间写/改/删、私有删除和 Agent 间消息确认。
- 模式切换写入非 message checkpoint 事件。

## jsonl 增量 Transcript 规格

会话轨迹采用 append-only jsonl。主 transcript 事件统一使用：

```json
{"type":"message"}
```

MVP 不记录完整 Chat Completions request body。下一次请求需要的 messages 可以通过读取当前 session 的 `type = "message"` 行增量 replay 得到。

### 通用字段

每一行 message 建议包含：

```json
{
  "type": "message",
  "seq": 1,
  "session_id": "s1",
  "turn_id": "t1",
  "agent_id": "alice_agent",
  "role": "user",
  "created": 1710000001
}
```

字段说明：

- `type`：主消息固定为 `message`。
- `seq`：session 内单调递增序号。
- `session_id`：会话 ID。
- `turn_id`：用户一轮输入及其后续 ReAct 步骤的关联 ID。
- `agent_id`：当前产生日志的 Agent。
- `role`：兼容 Chat Completions message role。
- `created`：Unix timestamp，秒级即可。

### User Message

```json
{
  "type": "message",
  "seq": 1,
  "session_id": "s1",
  "turn_id": "t1",
  "agent_id": "alice_agent",
  "role": "user",
  "content": "我负责支付模块，周三前完成退款接口",
  "created": 1710000001
}
```

### Assistant Message

目标 Provider 是 OpenAI-compatible Chat Completions，而不是仅限 OpenAI 官方 API。因此 assistant message 顶层允许保留兼容 Provider 的 `reasoning_content` 字段。

```json
{
  "type": "message",
  "seq": 2,
  "session_id": "s1",
  "turn_id": "t1",
  "agent_id": "alice_agent",
  "role": "assistant",
  "content": null,
  "reasoning_content": "用户提供了职责和计划信息，需要先检索私有记忆确认是否已有相关上下文。",
  "tool_calls": [
    {
      "id": "call_1",
      "type": "function",
      "function": {
        "name": "private_memory_read",
        "arguments": "{\"query\":\"支付模块 退款接口\"}"
      }
    }
  ],
  "model": "deepseek-reasoner",
  "finish_reason": "tool_calls",
  "usage": {
    "prompt_tokens": 980,
    "completion_tokens": 72,
    "total_tokens": 1052,
    "completion_tokens_details": {
      "reasoning_tokens": 24
    }
  },
  "created": 1710000002
}
```

规则：

- `content` 可以是字符串或 `null`。
- `reasoning_content` 是 OpenAI-compatible Provider 扩展字段，有则原样记录，没有则省略或设为 `null`。
- `tool_calls` 使用 Chat Completions 兼容结构。
- `usage` 使用 Provider 返回的原始 usage 字段名，例如 `prompt_tokens`、`completion_tokens`、`total_tokens`。
- `model`、`finish_reason` 来自本次 completion response。
- 不伪造 hidden thinking。

### Tool Message

```json
{
  "type": "message",
  "seq": 3,
  "session_id": "s1",
  "turn_id": "t1",
  "agent_id": "alice_agent",
  "role": "tool",
  "tool_call_id": "call_1",
  "name": "private_memory_read",
  "content": "{\"status\":\"success\",\"results\":[]}",
  "created": 1710000003
}
```

规则：

- `role` 固定为 `tool`。
- `tool_call_id` 对应 assistant message 中的 `tool_calls[].id`。
- `content` 存 JSON 字符串，保持 Chat Completions tool message 兼容。

### 完整 ReAct 示例

```jsonl
{"type":"message","seq":1,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"user","content":"我负责支付模块，周三前完成退款接口","created":1710000001}
{"type":"message","seq":2,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"assistant","content":null,"reasoning_content":"用户提供了职责和计划信息，需要先检索私有记忆确认是否已有相关上下文。","tool_calls":[{"id":"call_1","type":"function","function":{"name":"private_memory_read","arguments":"{\"query\":\"支付模块 退款接口\"}"}}],"model":"deepseek-reasoner","finish_reason":"tool_calls","usage":{"prompt_tokens":980,"completion_tokens":72,"total_tokens":1052,"completion_tokens_details":{"reasoning_tokens":24}},"created":1710000002}
{"type":"message","seq":3,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"tool","tool_call_id":"call_1","name":"private_memory_read","content":"{\"status\":\"success\",\"results\":[]}","created":1710000003}
{"type":"message","seq":4,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"assistant","content":null,"reasoning_content":"没有查到已有记忆。用户明确陈述了职责和承诺，可以写入私有长期记忆。","tool_calls":[{"id":"call_2","type":"function","function":{"name":"private_memory_write","arguments":"{\"content\":\"Alice 负责支付模块，计划在周三前完成退款接口。\"}"}}],"model":"deepseek-reasoner","finish_reason":"tool_calls","usage":{"prompt_tokens":1130,"completion_tokens":96,"total_tokens":1226,"completion_tokens_details":{"reasoning_tokens":31}},"created":1710000004}
{"type":"message","seq":5,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"tool","tool_call_id":"call_2","name":"private_memory_write","content":"{\"status\":\"success\",\"memory_id\":\"mem_1\",\"content\":\"Alice 负责支付模块，计划在周三前完成退款接口。\"}","created":1710000005}
{"type":"memory","seq":6,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","scope":"private","action":"create","memory_id":"mem_1","content":"Alice 负责支付模块，计划在周三前完成退款接口。","created":1710000005}
{"type":"message","seq":7,"session_id":"s1","turn_id":"t1","agent_id":"alice_agent","role":"assistant","content":"我已记入你的私有记忆：你负责支付模块，计划在周三前完成退款接口。","reasoning_content":"私有记忆写入成功。该信息尚未进入团队空间，其他成员 Agent 默认不可见。","tool_calls":null,"model":"deepseek-reasoner","finish_reason":"stop","usage":{"prompt_tokens":1240,"completion_tokens":80,"total_tokens":1320,"completion_tokens_details":{"reasoning_tokens":20}},"created":1710000006}
```

### Replay 规则

构造下一次 Chat Completions 请求时：

- 读取当前 session 的 `type = "message"` 行。
- 按 `seq` 排序。
- 只取 Chat Completions messages 需要的字段。
- 不把 `seq`、`session_id`、`turn_id`、`agent_id`、`model`、`finish_reason`、`usage`、`created` 放入请求 messages。

示例 replay 后的 messages：

```json
[
  {
    "role": "user",
    "content": "我负责支付模块，周三前完成退款接口"
  },
  {
    "role": "assistant",
    "content": null,
    "reasoning_content": "用户提供了职责和计划信息，需要先检索私有记忆确认是否已有相关上下文。",
    "tool_calls": [
      {
        "id": "call_1",
        "type": "function",
        "function": {
          "name": "private_memory_read",
          "arguments": "{\"query\":\"支付模块 退款接口\"}"
        }
      }
    ]
  },
  {
    "role": "tool",
    "tool_call_id": "call_1",
    "content": "{\"status\":\"success\",\"results\":[]}"
  },
  {
    "role": "assistant",
    "content": null,
    "reasoning_content": "没有查到已有记忆。用户明确陈述了职责和承诺，可以写入私有长期记忆。",
    "tool_calls": [
      {
        "id": "call_2",
        "type": "function",
        "function": {
          "name": "private_memory_write",
          "arguments": "{\"content\":\"Alice 负责支付模块，计划在周三前完成退款接口。\"}"
        }
      }
    ]
  },
  {
    "role": "tool",
    "tool_call_id": "call_2",
    "content": "{\"status\":\"success\",\"memory_id\":\"mem_1\",\"content\":\"Alice 负责支付模块，计划在周三前完成退款接口。\"}"
  },
  {
    "role": "assistant",
    "content": "我已记入你的私有记忆：你负责支付模块，计划在周三前完成退款接口。",
    "reasoning_content": "私有记忆写入成功。该信息尚未进入团队空间，其他成员 Agent 默认不可见。"
  }
]
```

默认 replay 中携带 `reasoning_content`。如果目标 Provider 不接受 replay 中的 `reasoning_content`，运行时可通过配置在发送请求前移除该字段。jsonl transcript 仍保留原始兼容字段用于审计和检索。

## 自定义打点

后续可添加非 message 类型事件，例如：

```text
metric
checkpoint
memory
agent_message
session_summary
```

这些事件不参与 Chat Completions messages replay，除非显式转换为上下文消息或记忆检索结果。

MVP 至少需要记录：

- `memory`：聊天内工具造成的记忆 create/update/delete/share。
- `checkpoint`：用户中断、approval mode 切换、pending confirmation 状态变化。
- `agent_message`：Agent 间 inbox 消息发送审计。

管理 UI 中发生的记忆编辑、删除和共享操作只写 SQLite `memory_events`，不写入聊天 transcript，避免污染 replay。

## UI 行为

MVP UI 采用 Streamlit：

- 登录页：固定 Alice、Bob、Carol 和简单演示口令。
- 聊天页：当前用户只能与绑定 Agent 对话，可以 new session。
- 团队摘要页或按钮：调用独立 `team_summary_agent`。
- 我的记忆：显示当前用户私有记忆，支持编辑、删除、共享到团队空间。
- 团队空间：显示当前有效团队记忆，支持编辑、删除，展示来源成员和更新时间。
- Inbox：展示其他 Agent 发来的消息，用户可选择用当前 Agent 处理。
- 不提供用户切换下拉框，不提供 workspace 文件浏览器。

聊天消息展示：

- assistant `content` 作为正式回答展示。
- `reasoning_content` 作为同一条 assistant message 的“思考过程”折叠区展示。
- 工具调用轨迹作为折叠时间线展示，包含工具名、参数摘要、状态和结果摘要。
- 确认型工具在工具轨迹位置展示可编辑确认卡片。
- pending confirmation 期间禁用当前 session 的普通输入框。

## MVP 演示流程

演示流程：

1. Alice 登录并创建新会话。
2. Alice 输入：“我负责支付模块，周三前完成退款接口。”
3. `alice_agent` 通过真实 `private_memory_read` / `private_memory_write` 工具链写入 Alice 私有记忆。
4. Alice 说“帮我把退款接口计划记录到团队空间”。
5. `alice_agent` 返回真实 `team_memory_write` tool call，runtime 挂起 turn 并展示可编辑确认卡片。
6. Alice 确认后，runtime 执行工具、补齐 tool result，并继续同一个 ReAct turn。
7. Bob 登录并创建新会话。
8. Bob 询问：“团队里支付模块现在什么状态？”
9. `bob_agent` 通过真实 `team_memory_read` 工具读取公共团队记忆并回答。
10. Carol 登录并询问团队当前风险。
11. `carol_agent` 读取公共团队记忆并回答。
12. Alice 让 `alice_agent` 给 `bob_agent` 发送一条确认后端依赖的 inbox 消息，确认卡片通过后 Bob inbox 可见。
13. `team_summary_agent` 生成团队摘要。
14. 演示 `write_file` 或 `bash` 在默认模式下需要确认，切换 `trusted_workspace` 后当前 session 内免确认。
15. 检查 Alice、Bob、Carol 和 team summary 各自 session jsonl 文件，确认 message 增量记录完整。

## 成功标准

MVP 完成时应满足：

- Alice、Bob、Carol 三个固定用户可以分别登录。
- UI 不能通过下拉框随意切换用户。
- 每个用户只能与自己的 Agent 对话。
- 每个用户可以 new session。
- 每个成员 Agent 都通过真实 assistant `tool_calls` 调用工具，runtime 不伪造模型工具调用。
- 如果 assistant 返回多个 `tool_calls`，runtime 按数组顺序串行执行。
- 确认型工具可以挂起并恢复同一个 ReAct turn。
- 挂起期间当前 session 不能发送新普通消息。
- 用户中断时，未执行 tool call 会补齐 interrupted tool result，replay 仍合法。
- 私有长期记忆跨 session 保留。
- 私有记忆默认不会被其他用户 Agent 读取。
- 私有记忆可以由 Agent 自主写入明确事实。
- 私有记忆支持当前用户编辑和软删除。
- 用户显式共享后，内容进入公共团队记忆。
- 自然语言共享团队空间时，需要可编辑确认卡片。
- 团队记忆支持编辑、软删除和审计事件。
- 其他用户 Agent 可以读取公共团队记忆。
- 团队总结 Agent 可以基于公共团队记忆生成摘要。
- `team_summary_agent` 不读取成员私有 transcript 或私有 session summary。
- Agent 间消息通过确认型 `send_message_to_agent` 进入目标 inbox，不自动触发接收方执行。
- 每个 Agent 有独立 workspace，`read_file`、`write_file`、`bash` 不能逃逸 workspace。
- 默认模式下 `write_file` 和 `bash` 需要确认；`trusted_workspace` 只在当前 session 内免确认 workspace 写入和 bash。
- 每个 session 都有独立 jsonl transcript。
- jsonl transcript 是增量追加，不存完整请求 body。
- 主 transcript 使用 `type = "message"`。
- assistant message 保留 `content`、`reasoning_content`、`tool_calls`、`usage`、`model`、`finish_reason`。
- UI 可折叠展示 `reasoning_content` 和工具轨迹。
- tool result 使用 `role = "tool"` 并通过 `tool_call_id` 关联。
- 可以通过 jsonl replay 重建当前 session 的 Chat Completions messages。

## 测试与验证

建议验证：

- 登录隔离：Bob 不能通过 UI、业务函数参数或工具参数访问 Alice 的当前用户身份。
- 记忆隔离：Bob 的私有记忆检索不返回 Alice 私有记忆。
- SQLite 事实源：编辑/删除后检索只返回当前有效记忆。
- mem0 fallback：mem0 不可用时可 fallback 到 SQLite 关键词检索，权限过滤仍生效。
- 公共记忆：Alice 显式共享后，Bob 和 Carol 可以检索到共享内容。
- 公共记忆确认：自然语言触发 `team_memory_write/update/delete` 时必须挂起并等待用户确认。
- new session：新 session 不带旧聊天上下文，但可读取长期私有记忆。
- jsonl 完整性：每轮对话包含 user、assistant、tool、assistant 等增量记录。
- 串行工具：mock provider 返回多个 tool calls 时按顺序执行，确认型工具阻塞后续工具。
- 中断补齐：pending tool confirmation 中断后，未执行工具有 interrupted tool result。
- replay：从 jsonl 生成的 messages 可以作为下一次 Chat Completions 请求上下文。
- usage：assistant message 中记录 Provider 返回的 usage。
- workspace 防逃逸：`read_file`、`write_file`、`bash` 不能访问当前 Agent workspace 外路径。
- approval mode：默认确认 `write_file`/`bash`，`trusted_workspace` 当前 session 生效且不影响团队空间确认。
- Agent inbox：`send_message_to_agent` 需要确认，接收方 inbox 消息默认不参与 replay。
- Provider：自动化测试使用 mock provider；真实 OpenAI-compatible Provider 只作为手动演示验收。

## 后续演进

MVP 之后可以扩展：

- 更完整的 Agent 间自治通信。
- trace viewer。
- 历史会话语义检索。
- 公共记忆审批。
- 团队记忆冲突检测。
- Postgres 和 pgvector。
- 更完整的权限模型。
- LangGraph handoff 工作流。
