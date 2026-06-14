# Personal Agent 群组协作原型 Demo 设计规格

**文档版本：** v0.1  
**创建日期：** 2026-06-11  
**状态：** Draft  
**适用阶段：** 原型演示 Demo，不是 MVP，不是完整 Teamily 复刻。

## 1. 背景

此前的设计文档 [团队 AI 协作平台 - 产品设计规格](./2026-06-09-team-ai-collaboration-platform-design.md) 偏向完整产品和长期架构，包含较多当前阶段不需要的能力，例如复杂权限、Social Brain、Agent 市场、Playbooks、跨群记忆治理和完整协作编排。

本规格只服务一个目标：快速搭建一个可交互的 Web 原型，展示「每人一个 Personal Agent，进入群组后作为数字分身参与多人协作」这一核心亮点。

## 2. 产品定义

本 Demo 的产品定义是：

> 每个用户拥有一个 Personal Agent。这个 Agent 理解用户的风格、习惯和长期记忆；在个人空间中与用户一对一协作；进入群组后，它作为该用户的数字分身参与讨论。

这个定义刻意避开两个方向：

- 不是完整 Teamily 式 AI 社交网络。
- 不是传统 planner 拆任务给隐藏 sub-agent 的工作流产品。

第一版重点展示：

- 每人一个 Agent，而不是一组通用 bot。
- 私聊和群聊中是同一个 Agent，只是处在不同 session。
- session context 隔离，persistent memory 可跨 session 注入。
- 群组中 Agent 像成员一样直接发言，而不是通过协调者汇报结果。

## 3. 成功标准

演示成功的标准如下：

- 观众能在 1 分钟内理解：每个人都有自己的数字分身。
- 观众能看到同一个 Agent 在个人空间和群组空间中延续相同风格。
- 观众能看到 3 个 Agent 在群组中基于各自主人的风格给出不同观点。
- 观众能看到群组讨论可以沉淀为轻量讨论结论。
- 原型可以真实调用 LLM，而不是静态脚本或纯 mock。

## 4. 非目标

第一版明确不做：

- Social Brain。
- Social Brain 面板。
- planner、orchestration DAG、hidden sub-agent。
- 后台自动监听和自动插话。
- 权限系统、审批流、登录系统。
- Agent marketplace、Discover、Playbooks。
- 跨群记忆治理。
- 外部连接器，例如 Gmail、GitHub、Slack。
- 生产级 sandbox。
- 群组共享 workspace。
- 生产级性能优化。Demo 支持 10 人并发、单 session 500 条消息以内的场景。
- 响应式设计。界面针对桌面浏览器设计，建议最小宽度 1280px。
- Docker 容器化部署。Demo 阶段采用前后端分离本地运行。

## 5. 核心概念

### 5.1 Personal Agent

Personal Agent 是属于某个用户的 Agent。它有稳定身份、persona、Markdown Memory 和私有 workspace。

示例：

- 张三的 Agent：偏工程实现，关注复杂度和可运行性。
- 李四的 Agent：偏产品表达，关注用户价值和魔力时刻。
- 王五的 Agent：偏设计体验，关注界面节奏和演示观感。

### 5.2 Digital Double

Digital Double 是 Personal Agent 在产品叙事中的隐喻。它可以代表用户的风格和视角参与讨论，但不能伪装成用户本人。

UI 中必须明确显示：

- 人类消息作者：`张三`
- Agent 消息作者：`张三的 Agent`

### 5.3 Agent Session

Agent Session 是同一个 Personal Agent 参与的某个会话上下文。

第一版有两类 session：

- 个人 session：用户与自己的 Agent 一对一对话。
- 群组 session：多个人和多个 Personal Agent 同处一个群聊。

不同 session 的上下文隔离。私聊原文不会自动进入群聊上下文，群聊原文也不会自动进入私聊上下文。

### 5.4 Persistent Memory

Persistent Memory 是 Agent 的持久个人记忆。第一版用 Markdown 文件表达：

```text
data/agents/{agent_id}/workspace/memory.md
```

该文件注入 Agent prompt，不在 UI 中展示，也不展示「为什么这么说」的解释面板。

Memory 本质属于个人资产，放在 workspace 下由 Agent 通过 `read`/`write` 工具管理。规则：
- **个人 session**：Agent 可以通过 `write` 工具更新 `memory.md`（自动回写）
- **群组 session**：Agent 只读 `memory.md`，不能修改（避免群组讨论污染个人记忆）

这样既支持 Agent 在个人空间中学习和演进，又保持了群组空间的记忆边界。

### 5.5 Agent Workspace

每个 Agent 有一个私有 workspace：

```text
data/agents/{agent_id}/workspace/
```

Agent 的工具只能访问自己的 workspace。即使 Agent 在群组 session 中发言，也不能访问其他 Agent 的 workspace。

## 6. 信息架构

第一版采用三栏布局，使用 Tailwind CSS 实现。界面需要现代、美观、有设计感，不使用浏览器默认样式或组件库默认观感。

### 6.1 左栏：用户与会话列表

左栏包含当前用户切换和按空间分组的会话列表。

示例：

```text
当前用户：张三 ▼

--- 个人空间 ---
张三 Agent

--- 群组空间 ---
思维碰撞
产品原型评审
```

交互规则：

- 切换当前用户后，个人空间只显示该用户自己的 Agent。
- 群组空间显示共享群组 session。
- 点击会话卡片进入对应 session。
- 不做显式「切换个人空间 / 群组空间」按钮。

### 6.2 中栏：聊天主区域

中栏展示当前 session 的消息流和输入区。

个人 session 中：

- 当前用户可以和自己的 Agent 对话。
- Agent 可以调用自己的 workspace tools。
- Agent 工作时展示 Agent Work Stream，包括动态切换的简短思考摘要、工具调用意图、工具执行进度，以及独立的最终回复区域。

群组 session 中：

- 当前用户可以发送普通群聊消息。
- 用户可以 `@张三的 Agent`、`@李四的 Agent`、`@王五的 Agent` 或 `@我的 Agent`。
- 用户可以点击「让 Agent 参与讨论」。
- 用户可以点击「整理结论」。

### 6.3 右栏：辅助信息

右栏展示当前上下文的辅助信息。

个人 session 中：

- 当前 Agent 信息。
- 当前 Agent workspace 文件列表（只读，仅显示文件名）。

群组 session 中：

- 群组成员列表。
- Human-Agent Pair。
- 当前用户 Agent 的 workspace 文件列表（只读，仅显示文件名）。
- Discussion Outcome（群组共享状态，展示最新版本）。

右栏不展示：

- transcript。
- memory 原文。
- Social Brain。
- 原始 reasoning trace。

## 7. 预置角色

第一版预置 3 个用户和 3 个 Personal Agent。

| 用户 | 人类角色 | Agent 风格 | Agent memory 重点 |
|---|---|---|---|
| 张三 | 工程负责人 | 务实、压复杂度、关注实现路径 | 优先可运行 Demo，避免过早做 Social Brain、权限系统和复杂编排 |
| 李四 | 产品负责人 | 关注用户价值、叙事和魔力时刻 | 强调「每人一个数字分身进入群组协作」，避免做成普通 bot 群聊 |
| 王五 | 设计/体验负责人 | 关注界面节奏、可演示性和信息层级 | 三栏布局、会话列表、Tailwind CSS，避免把调试信息暴露给用户 |

每个 Agent 的 `workspace/memory.md` 需要包含丰富的 persona 描述和历史决策案例（约半页篇幅），确保 Agent 回复时能体现明显的风格差异。Memory 结构建议：
- **角色定位**（1-2 句）
- **思维偏好**（3-5 条具体倾向）
- **历史决策案例**（2-3 个具体场景）

## 8. 预置会话

第一版预置 2 个群组 session：

- `思维碰撞`：主演示 session，预置一次完整讨论（5-10 条消息 + 一个 Discussion Outcome），展示三个 Agent 的风格差异和协作流程。
- `产品原型评审`：辅助 session，保持空白，供演示时即兴互动。

`思维碰撞` 的预置消息主题围绕：

> 我们要快速做一个多人 × 多 Agent 协作 Demo，核心应该展示什么？

这样设计：
- 观众打开"思维碰撞"能立即看到三个 Agent 的不同风格、工具调用、讨论结论
- 观众切换到"产品原型评审"可以自己输入、@ Agent，体验互动
- 降低了"不知道该说什么"的演示门槛

## 9. 核心操作

第一版只支持以下核心操作：

1. 切换当前用户。
2. 从左侧会话列表进入个人 session 或群组 session。
3. 在个人 session 中和自己的 Agent 对话。
4. 在群组 session 中发送人类消息。
5. 在群组 session 中 @ 指定 Agent。
6. 在群组 session 中点击「让 Agent 参与讨论」。
7. 在群组 session 中点击「整理结论」。

### 9.1 个人 session 对话

当前用户进入个人空间后，可以直接和自己的 Agent 对话。

Agent 回复时使用：

- persona。
- Markdown Memory。
- 当前个人 session context。
- 必要时使用自己的 workspace tools。

### 9.2 群组 @ Agent

用户在群组中 @ 指定 Agent 时，只触发被 @ 的 Agent 回复。

示例：

```text
@张三的 Agent 你觉得这个 Demo 范围会不会太大？
```

`@我的 Agent` 始终指向当前用户自己的 Agent。

### 9.3 让 Agent 参与讨论

用户点击「让 Agent 参与讨论」后，群里的 3 个 Agent 直接各自发言。

不插入协调者消息，不展示 workflow 状态，不显示 Social Brain。

**UI 展示策略：预分配位置，并行展示**
- 点击触发时，立即在消息流中按顺序（张三 → 李四 → 王五）插入三个 Agent 消息卡片占位
- 每个卡片内有两个区域：工作状态区（动态）+ 最终回复区（追加）
- 卡片位置固定，不会因 Agent 完成顺序而改变
- WebSocket 事件通过 `agent_id` 路由到对应卡片

每个 Agent 工作时展示动态 Agent Work Stream，而不是只展示「正在输入」。短思考和工具进度不拼接成日志，而是在同一个状态区域中流式输出并随下一段状态切换。

```text
张三的 Agent
工作状态：我先判断当前讨论是否已经偏离原型目标。
↓
工作状态：读取 workspace 中已有的 demo-notes.md。
↓
工作状态：已找到上次记录的范围约束，正在整理建议。

最终回复：我建议先保留个人空间和群组空间，暂不做 Social Brain。
```

### 9.4 整理结论

用户点击「整理结论」后，由当前用户的 Personal Agent 基于当前群组 session context 生成 Discussion Outcome。

Discussion Outcome 包含：

- 当前共识。
- 未决问题。
- 下一步。

Discussion Outcome 是轻量产物，不是完整文档系统。

**存储与可见性：**
- Discussion Outcome 是**群组共享状态**，存储在 SQLite `discussion_outcomes` 表中
- 通过 WebSocket 广播 `discussion_outcome.updated` 事件，所有群组成员可见
- 右栏展示最新版本的 Discussion Outcome
- 生成的 Outcome 同时作为 Agent 消息追加到群聊消息流中（历史记录）

**多人同时整理结论：**
- 采用覆盖式更新（last-write-wins）
- 每次生成都追加一条消息到消息流
- `discussion_outcomes` 表只保留最新版本

## 10. Agent 运行规则

### 10.1 Prompt 输入

每次 Agent 回复时，后端组装以下信息：

- Agent persona。
- Agent 的 `workspace/memory.md`。
- 当前 session 的消息上下文。
- 当前用户和当前 session 元信息。
- 可用工具说明：`read`、`write`、`bash`（群组 session 中不允许 Agent 修改 `memory.md`）。

### 10.2 Session context

session context 只来自当前 session。

规则：

- 个人 session 只使用该个人 session 的消息。
- 群组 session 只使用该群组 session 的消息。
- 不把其他 session 的聊天原文混入当前 prompt。
- Persistent Memory 可以跨 session 注入。

### 10.3 群组上下文共享

第一版简化为：群组内所有 Agent 都能看到当前群组 session 的消息上下文。

不做复杂上下文权限管理。

### 10.4 Agent Work Stream

Agent 回复过程中需要展示可公开的工作过程，而不是只显示 typing 状态。

Agent Work Stream 分为两个区域：

- **工作状态区：** 展示当前短思考、工具调用意图或工具执行进度。该区域是动态状态槽，同一阶段内的 delta 流式追加（如思考蹦字效果），切换阶段时整体替换内容。
- **最终回复区：** 展示 Agent 面向用户的最终回答。该区域可以按文本 delta 流式追加。

工作状态区可以包含：

- 简短思考摘要：用自然语言概括当前判断，不展示完整底层推理链。
- 工具调用意图：说明准备读取、写入或运行什么命令。
- 工具执行进度：展示工具开始、成功或失败。

Agent Work Stream 是面向用户的工作过程展示，不等同于 Agent Transcript。Transcript 仍然作为调试和回放数据写入 JSONL，不在 UI 中直接暴露。

### 10.5 Agent ReAct 实现

Agent ReAct 循环自行实现，不依赖 LangChain/LangGraph 等框架。使用 OpenAI SDK 进行 LLM 调用，手动处理工具调用循环和流式事件广播。

核心流程：
1. 组装 prompt（persona + memory + session context）
2. 调用 LLM（流式）
3. 处理流式响应：thinking → tool_calls → 执行工具 → 下一轮
4. 每轮调用分配 `round_index`，用于前端判断工作状态区的替换/追加逻辑
5. 最多执行 N 轮（如 5 轮），防止无限循环

实现量估算约 400 行核心代码。

## 11. 工具设计

第一版支持 3 个 workspace tools：

- `read`
- `write`
- `bash`

### 11.1 工具边界

所有工具只作用于当前 Agent 的 workspace：

```text
data/agents/{agent_id}/workspace/
```

规则：

- `read` 只能读取当前 Agent workspace 内文件（包括 `memory.md`）。
- `write` 只能写入当前 Agent workspace 内文件。在个人 session 中可以写 `memory.md`，在群组 session 中不应写 `memory.md`（通过 prompt 指令约束）。
- `bash` 的 cwd 固定为当前 Agent workspace。
- 群组 session 中调用工具也只操作当前 Agent workspace。
- 第一版不做 group workspace。
- 第一版不做外部 API connector。

### 11.2 bash 限制

第一版 `bash` 只支持短命令。

建议限制：

- 非交互式命令。
- 默认 timeout 为 10 秒。
- 输出截断到 8 KB。
- 禁止访问 workspace 外路径。
- 禁止明显危险命令。

该限制是 Demo 级保护，不是生产级 sandbox。

保留 `bash` 的理由：支持 `curl` 获取外部信息、`python` 执行计算、`jq` 解析 JSON 等场景，增强 Demo 的真实感和灵活性。

### 11.3 工具调用展示

工具调用发生时，前端展示简洁的工作过程信息。

示例：

```text
工具：read
目标：demo-notes.md
状态：读取完成
```

工具参数、完整返回值和错误堆栈写入 Agent Transcript。UI 只展示对用户有帮助的摘要。

## 12. 数据设计

### 12.1 SQLite

SQLite 存产品层状态。建议表：

- `users`
- `agents`
- `sessions`
- `session_members`
- `messages`
- `session_events`
- `discussion_outcomes`

SQLite 负责 UI 需要的产品状态、消息和 session 事件时序，不存完整 Agent loop。

`session_events` 是 IM 语义的事实表。每个 session 内事件由后端分配单调递增的 `session_seq`，用于保证消息时序、断线补拉和多端一致展示。

### 12.2 文件系统

Agent 数据分区如下：

```text
data/
  agents/
    {agent_id}/
      sessions/
        {session_id}.jsonl
      workspace/
        memory.md
        (其他工作文件)
```

同一个群组 session 中，多个 Agent 共享同一个 `session_id`，但分别写入自己的 transcript 文件。

示例：

```text
data/agents/agent_zhang/sessions/sess_group_brainstorm.jsonl
data/agents/agent_li/sessions/sess_group_brainstorm.jsonl
data/agents/agent_wang/sessions/sess_group_brainstorm.jsonl
```

## 13. Agent Transcript

Agent Transcript 是每个 Agent 的 append-only JSONL 轨迹文件。

它不作为 UI 消息主存，也不在界面中展示。它用于调试、回放和后续演进。

### 13.1 记录原则

transcript 本质是 OpenAI-compatible message event。一次完整的模型返回才算一条 message，流式的 `thinking_delta` 只在 WebSocket 中广播，不写入 Transcript。

固定的外层追踪字段：

- `type`
- `seq`
- `session_id`
- `turn_id`
- `agent_id`
- `created`

其余字段尽量按模型或 SDK 返回结构原样记录，例如：

- `role`
- `content`
- `reasoning_content`
- `tool_calls`
- `tool_call_id`
- `name`
- `model`
- `finish_reason`
- `usage`

工具参数不建业务 schema，作为 opaque JSON 记录。

### 13.2 示例

```jsonl
{"type":"message","seq":1,"session_id":"s1","turn_id":"t1","agent_id":"agent_zhang","role":"user","content":"我们要快速做一个多人 × 多 Agent 协作 Demo，核心应该展示什么？","created":1710000001}
{"type":"message","seq":2,"session_id":"s1","turn_id":"t1","agent_id":"agent_zhang","role":"assistant","content":"我建议先压到可运行 Web Demo：个人空间、群组空间、3 个数字分身和一个讨论结论面板。","model":"openai-compatible-model","finish_reason":"stop","usage":{"prompt_tokens":980,"completion_tokens":120,"total_tokens":1100},"created":1710000002}
```

如后续发生工具调用，直接记录 assistant message、tool message 和工具返回，不为具体工具单独设计 schema。

## 14. 技术栈

### 14.1 前端

- React。
- TypeScript。
- Vite。
- Tailwind CSS。

前端不使用 Ant Design。

### 14.1.1 前端视觉要求

界面需要像一个真实产品原型，而不是默认管理后台或普通聊天样例。

设计要求：

- 三栏布局稳定清晰，左栏用于身份和会话，中栏用于主要对话，右栏用于辅助信息。
- 使用自定义色彩、间距、阴影、边框和状态样式，不使用浏览器默认控件观感。
- Human 和 Personal Agent 的消息需要有清晰视觉区分。
- Human-Agent Pair 在成员列表中要一眼可见。
- Agent Work Stream 的工作状态区需要和最终回复区分开。工作状态区动态切换，不拼接成日志；最终回复区才承载面向用户的结论。
- 页面信息密度适中，优先服务演示和理解，不做营销式落地页。
- 界面针对桌面浏览器设计，建议最小宽度 1280px。窄屏或移动端访问时显示提示："建议使用桌面浏览器访问以获得最佳体验"。

### 14.2 后端

- Python。
- FastAPI。
- SQLite。
- OpenAI-compatible LLM API。
- WebSocket session channel。

### 14.3 实时会话通道

第一版做 WebSocket session channel。用户进入某个 session 时，前端建立对应房间的 WebSocket 连接。

**连接策略：**
- 每个 tab 独立建立 WebSocket 连接到 `ws:///.../sessions/{session_id}`
- 切换 session 时关闭旧连接，建立新连接
- 后端维护 `session_id → WebSocket 连接列表` 的映射，用于广播

**架构设计：实时桥接**
```
LLM 流式响应
  ↓
后端接收每个 delta/chunk
  ↓
  ├─→ 立即 WebSocket 广播（agent.thinking_delta / tool_call / answer_delta）
  └─→ 内存缓冲累积
      ↓
  Agent 回复完成后
      ├─→ 写入 messages 表（完整消息）
      ├─→ 写入 session_events 表（带 session_seq）
      └─→ 追加写入 Transcript JSONL
```

交互规则：

- 人类消息、@ Agent、让 Agent 参与讨论、整理结论等动作都通过 WebSocket 发送。
- 后端接收动作后，写入 SQLite，并为该 session 生成有序 session event。
- 后端将 session event 广播给该 session 的所有在线客户端。
- Agent 回复时展示 Agent Work Stream。
- 后端通过 WebSocket 广播工作过程事件和文本 delta。
- 前端将 `agent.thinking_delta` 流式输出到当前工作状态槽。
- 前端收到新的 `agent.thinking_delta`、`agent.tool_call` 或 `agent.tool_result` 片段时，根据 `round_index` 判断是替换还是追加当前工作状态。
- 前端只在最终回复区追加 `agent.answer_delta`。
- 完成后写入 SQLite message、session event 和 Agent transcript。

建议 session event 类型：

- `agent.started`（Agent 开始工作，前端立即显示占位状态）
- `message.created`
- `agent.thinking_delta`（带 `round_index`）
- `agent.tool_call`（带 `round_index`）
- `agent.tool_result`（带 `round_index`）
- `agent.answer_delta`（带 `round_index`）
- `agent.answer_completed`
- `discussion_outcome.updated`
- `error`

**流式事件与持久化：**
- 流式事件（`thinking_delta`、`tool_call` 等）不立即写入 `session_events` 表，只在内存中广播
- 流式事件使用 `turn_id` 标识，不分配 `session_seq`
- 只有完成后的 `message.created` 才分配 `session_seq` 并写入 DB
- `round_index` 由后端在每次新的模型调用时递增，用于前端判断工作状态区的替换/追加逻辑

**断线重连：**
- `GET /api/sessions/{session_id}/events?after_seq=N` 只能补拉已完成的消息
- 如果用户断线时某个 Agent 正在回复中，重连后看到的是占位状态，而不是恢复到具体的思考/工具进度
- Demo 阶段可以接受这个简化

### 14.4 事件时序与广播

每个 session event 必须包含：

- `session_id`
- `session_seq`（仅持久化的消息事件有，流式事件无）
- `turn_id`（所有事件都有，用于关联同一次 Agent 回复的多个流式事件）
- `round_index`（Agent 流式事件有，标识第几轮模型调用）
- `event_type`
- `payload`
- `created`

`session_seq` 由后端在写入 SQLite 时分配。前端按 `session_seq` 应用持久化消息事件，避免多 Agent 并发回复时出现乱序展示。

流式事件（`agent.thinking_delta`、`agent.tool_call` 等）使用 `turn_id` 和 `round_index` 标识，不分配 `session_seq`。

同一个 session 同时打开多个浏览器窗口时，任一窗口发出的消息和触发的 Agent 事件都必须广播到其他窗口。

## 15. 接口草案

以下接口仅用于指导实现，字段可在实现计划中继续收敛。REST 只负责初始化、历史拉取和辅助资源；进入 session 后的互动动作统一走 WebSocket。

### 15.1 获取初始化数据

```http
GET /api/bootstrap
```

返回：

- users。
- agents。
- sessions。
- 当前默认 session。

### 15.2 获取 session 消息

```http
GET /api/sessions/{session_id}/messages
```

返回 UI 消息列表。

### 15.3 获取 session 事件

```http
GET /api/sessions/{session_id}/events?after_seq=0
```

用途：断线重连或初次进入 session 时补拉事件。

### 15.4 建立 session channel

```http
WebSocket /ws/sessions/{session_id}
```

用途：进入 session 后建立实时房间连接。

客户端通过该 WebSocket 发送动作：

- `send_message`
- `mention_agent`
- `ask_agents`
- `generate_outcome`

服务端通过该 WebSocket 广播 session event：

- `message.created`
- `agent.thinking_delta`
- `agent.tool_call`
- `agent.tool_result`
- `agent.answer_delta`
- `agent.answer_completed`
- `discussion_outcome.updated`
- `error`

### 15.5 获取 workspace 文件列表

```http
GET /api/agents/{agent_id}/workspace/files
```

返回当前 Agent workspace 文件列表。

## 16. 验收标准

第一版完成后，应满足以下验收标准：

- 可以在浏览器中打开 Web UI。
- 可以切换张三、李四、王五。
- 左栏按「个人空间」和「群组空间」分组展示 session。
- 切换用户后，个人空间显示对应用户自己的 Agent。
- 可以在个人 session 中和自己的 Agent 进行真实 LLM 对话。
- 可以进入 `思维碰撞` 群组 session，看到预置的完整讨论历史和 Discussion Outcome。
- 可以进入 `产品原型评审` 群组 session，看到空白群组。
- 进入 session 时建立 WebSocket session channel。
- 可以发送群组消息。
- 可以 @ 指定 Agent，并收到真实 LLM 回复。
- 可以点击「让 Agent 参与讨论」，3 个 Agent 的消息卡片立即按顺序插入，各自独立工作并流式展示。
- Agent 工作时首先收到 `agent.started` 事件，立即显示"正在思考..."占位状态。
- Agent 工作时可以动态展示当前短思考和工具调用状态；同一轮次内的 `thinking_delta` 流式追加，不同轮次（`round_index` 变化）时工作状态区整体替换。
- Agent 最终回复在独立区域流式追加。
- 可以点击「整理结论」，生成 Discussion Outcome，同时作为消息追加到消息流，并在右栏显示最新版本。
- 每个 Agent 的 transcript 写入 `data/agents/{agent_id}/sessions/{session_id}.jsonl`，只记录完整的 messages，不记录流式 delta。
- Agent 的 `read`、`write`、`bash` 只作用于自己的 workspace。
- Agent 的 `memory.md` 位于 `workspace/memory.md`，个人 session 中可以通过 `write` 工具修改。
- 同一个群组 session 同时打开两个浏览器窗口时，一个窗口产生的消息、Agent 工作状态、最终回复和 Discussion Outcome 会实时广播到另一个窗口。
- session event 按后端分配的 `session_seq` 展示持久化消息，保证同一 session 内时序一致。
- Agent 遇到错误时，在消息卡片的工作状态区显示错误信息。
- UI 不展示 transcript、Markdown Memory、Social Brain 或原始 reasoning trace。
- 右栏的 workspace 文件列表只显示文件名（只读）。
- 窄屏访问时显示提示："建议使用桌面浏览器访问以获得最佳体验"。
- 前端使用 React、TypeScript、Vite 和 Tailwind CSS。
- 界面具备现代产品原型质感，不使用默认样式。
- 后端使用 Python、FastAPI、SQLite、OpenAI-compatible LLM API。
- Agent ReAct 循环自行实现，不依赖 LangChain/LangGraph。
- 提供 `scripts/init_demo_data.py` 初始化脚本，后端启动时自动检测并初始化预置数据。

## 17. 开发与部署

### 17.1 项目目录结构

采用 Monorepo 结构：

```
teamagent2/
├── frontend/          # React + TypeScript + Vite
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── backend/           # FastAPI + SQLite
│   ├── main.py
│   ├── requirements.txt
│   └── app/
├── data/              # 运行时数据（gitignore）
│   ├── agents/
│   └── db.sqlite
├── scripts/           # 初始化脚本
│   └── init_demo_data.py
├── docs/              # 设计文档
│   └── superpowers/specs/
└── README.md
```

### 17.2 开发方式

前后端分离开发：

**前端开发：**
```bash
cd frontend
npm install
npm run dev  # Vite dev server，默认端口 5173
```

配置 Vite proxy：
```js
// vite.config.ts
server: {
  proxy: {
    '/api': 'http://localhost:8000',
    '/ws': { target: 'ws://localhost:8000', ws: true }
  }
}
```

**后端开发：**
```bash
cd backend
pip install -r requirements.txt
python main.py  # FastAPI，默认端口 8000
```

### 17.3 数据初始化

提供 Python 初始化脚本 `scripts/init_demo_data.py`：
- 创建 3 个用户和 3 个 Agent
- 初始化每个 Agent 的 `workspace/memory.md`（丰富 persona）
- 创建 2 个群组 session
- 为"思维碰撞"预置完整讨论历史和 Discussion Outcome

后端启动时自动检测：
```python
# main.py
if not db.table_exists('users') or db.users.count() == 0:
    from scripts.init_demo_data import init_demo_data
    init_demo_data()
```

支持重置：
```bash
python main.py --reset  # 清空数据并重新初始化
```

### 17.4 部署方式

Demo 阶段采用前后端分离运行，不做 Docker 容器化：

```bash
# 终端 1：启动后端
cd backend && python main.py

# 终端 2：启动前端
cd frontend && npm run dev
```

访问 `http://localhost:5173` 进行演示。

## 18. 后续可选扩展

这些能力不进入第一版：

- 可视化 memory 编辑。
- group workspace。
- Social Brain。
- Agent 主动后台监听。
- 外部 connector。
- 权限和审批。
- 多群组记忆治理。
- Playbooks 和 Discover。
- 生产级 sandbox 和安全加固。
- 响应式设计和移动端适配。
- Docker 容器化部署。
- 断线重连时的流式状态恢复。
