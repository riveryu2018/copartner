# Teamily AI 式多人协作多 Agent 系统的深度拆解报告

## 执行摘要

从公开资料看，Teamily AI 不是把“一个通用 Agent 装进聊天框”这么简单，而是把 **群聊、社交关系、共享上下文、长期记忆、任务编排、内容生产** 组合成一个“**social-native 的 AI Agent OS**”。它公开技术架构图反复强调的关键词不是单点自动化，而是 **Social Perception、Global Memory and Context Management、Social Brain Model、Agent Social Networks、Skills/MCPs/Tools/Networked APIs**。这意味着你如果要复刻类似产品，核心不是先做一个更强的单 Agent loop，而是先搭出一个 **消息原生协作层 + 社交感知/上下文层 + 社交大脑编排层 + Agent 社交网络与工具执行层** 的产品操作系统。

Teamily 官方公开了产品叙事、功能主张、部分安全与隐私政策，以及少量周边 skill 仓库；但 **核心后端、任务总线、数据库设计、模型训练与仲裁策略并未公开**。因此，最稳妥的工程做法不是“猜它真实实现”，而是基于其公开的产品行为去反推出 **最小可行架构**。公开材料已经足以说明它强调：多用户 × 多 Agent 群聊、跨群组记忆、任务并行、人与 Agent 同群协作、无代码创建 Agent、连接 Gmail/X/Slack/GitHub、Discover/Explore/Playbooks 分发，以及移动端常驻与主动式 Agent。

与 OpenClaw、Hermes Agent 这类通用 Agent 相比，Teamily 的真正优势，不在“底层 Agent 能力一定更强”，而在 **产品抽象层级更高**：它把 Agent 从“个人助理/命令执行器”提升为“群体协作中的一等成员”，并围绕此重构了上下文归属、权限边界、跨会话记忆、人与 Agent 的任务委派方式。相反，OpenClaw 与 Hermes 的优势则更集中在 **开放性、自托管、插件生态、可控性、可审计性与工程可扩展性**。换句话说：**Teamily 更像协作产品，OpenClaw/Hermes 更像 Agent 基础设施。**

如果你的目标是“做出可商用的 Teamily 相似品”，优先级应该是：先做 **协作语义正确**，再追求 **多 Agent 数量**；先做 **共享记忆与权限边界**，再做 **主动式 Agent**；先做 **中心化编排器 + 可解释审计**，再做 **自治 swarm**；先做 **MVP 的 Hosted SaaS**，不要一开始就试图复刻 Teamily 自称的“专有基础模型 + 强化学习”层。Teamily 公开资料虽然强调专有模型与 RL，但这更像中长期护城河，而不是早期产品落地的必要前提。

## Teamily AI 的产品定位与设计逻辑

### 产品定位与目标用户

Teamily 官方把自己描述为 “The Personal and Social AI Agent OS” 以及 “the world’s first human and AI social network”。其 About 页面强调“Group Intelligence is the next frontier”，LinkedIn 页面则明确提出“real intelligence emerges from collaboration, not isolation”，并把目标对象指向团队、家庭、朋友、社区与同事等群体场景，而不仅仅是单用户个人助理。App Store 文案进一步把目标用户扩展到专业人士、创作者、研究者、团队，甚至需要私有可定制 Agent 基础设施的企业。

这一定义很关键。OpenClaw 官方把自己定义为 “self-hosted gateway ... to AI coding agents”，面向“developers and power users”；Hermes 则把自己定义为 “the self-improving AI agent”，强调它“lives wherever you put it”，本质上仍是以 **个人 Agent / 独立代理实例** 为中心。Teamily 的切入点不同：它不是“我拥有一个很强的 Agent”，而是“**我的群体拥有一个共享的、可协作的 Agent 网络**”。这会直接改变产品的域模型、权限模型与上下文设计。

### 核心理念与交互范式

Teamily 公开资料最有区分度的表述有三条。第一，**Agent 是社交平权成员**：它们不是旁路工具，而是能被 mention、能被指派任务、能主动发言的群成员。第二，**共享上下文比单轮问答更重要**：官方强调 global memory、cross-group insights、context carryover、seamless transfer of context and memory。第三，**复杂任务的默认交互应该发生在消息流里**：它不是要求用户打开一个工作流编辑器，而是在原生群聊中把多 Agent 并行执行、内容生成、上下文追溯都做掉。

这三条意味着 Teamily 的产品逻辑，本质上是“**即时通信产品 + 协作工作台 + Agent 编排器**”的三合一，而不是传统 SaaS 中“一个聊天助手嵌到已有产品里”。它公开展示的前台信息架构也支持这一点：Web 页面中有 Chat、Discover、Explore、Contacts 等主导航，还出现了 Agents、Groups、Messages、Files、Media、Playbooks 等对象，说明其产品对象不是单纯的“会话”，而是 **会话 + 人/Agent 关系 + 内容资产 + 模板/工作流资产** 的复合图谱。

### 核心功能模块拆解

下表按“公开证据足够确认”的粒度，把 Teamily 的核心模块拆成产品落地所需的对象与能力。

| 模块 | 公开可确认的信息 | 对复刻版的工程含义 |
|---|---|---|
| 协作模型 | 人与 AI Agent 共存在同一群聊中，并支持多 Agent 并行执行 | 需要把“消息线程”设计成共享任务总线，而不是单 Agent 聊天窗 |
| 角色与权限 | Agent 可被 mention、分配任务；群主可 sponsor 组内 AI 使用；连接个人账号后可代为操作 | 至少需要 Owner/Admin/Member/Agent 四类主体，并引入资源级授权 |
| 会话管理 | 支持 Groups、Messages、Files、Media；跨群组 searchable memory；上下文跨团队移交 | 会话不能只是消息列表，必须有 session snapshot、artifact、decision log |
| 任务分配 | Social Brain Model 负责 goal decomposition 与 task distribution | 需要中心编排器或共享 blackboard 机制 |
| 知识库与记忆 | 官方强调 global memory、universal memory、cross-group insights、searchable memory | 至少要有 group memory、user memory、artifact memory、execution memory 四层 |
| 工具调用 | 可接 Gmail、X、Slack、GitHub，可发邮件、发帖、订餐、打电话 | 需要 connector 层、OAuth、动作审计与人类确认 |
| 插件/接入点 | 公开 GitHub 组织主要是 skills/集成仓库；官网称可接 OpenClaw 与 Claude Code skill 生态 | 更像兼容已有 skill 标准与外部 Agent 生态，而非完全封闭的插件体系 |

上表所列各项，分别来自 Teamily 官方 About、App Store、隐私/帮助页面、首页搜索摘要与公开 GitHub 组织页面。尤其是 “Gmail/X/Slack/GitHub” 连接、“phone calls”、“Playbooks”、“OpenClaw connection and creation limits”、“10,000+ skills via the OpenClaw and Claude Code ecosystem” 等线索，说明它公开展示的是一个 **工具-连接器-技能-内容模板** 合一的生态口径，而非只暴露聊天。

### 角色与权限设计的工程化推断

Teamily 公开资料没有给出完整权限模型，但有足够线索表明它不是简单 RBAC。原因有三点：一是 Agent 被定位为“群成员”；二是它强调跨群组上下文、跨群总结与跨团队移交；三是它又强调“balancing privacy and efficiency”，并写明会在群内与跨群交互之间设置细粒度隐私边界。单纯按角色做静态控制，会很难表达“某 Agent 可见哪些群摘要、能否读取某个连接器、能否代表谁执行动作”这类判定。

因此，复刻版应把权限模型设计为 **RBAC + ABAC/ReBAC 的混合模型**。也就是：基础操作由角色控制，资源级访问由属性与关系控制。最常见的关系包括：用户属于哪个 workspace、在哪些 group 中、是否为该 group 的 owner、该 Agent 是否由该用户创建、该连接器是否为该 workspace 授权、该 memory shard 是否被标为 group-visible 或 private-visible。这个方向与 OpenClaw/Hermes 的公开安全逻辑也一致：OpenClaw 强调 agent/profile/session 隔离、pairing、owner-only command 与 sandbox；Hermes 强调 allowlists、DM pairing、dangerous command approval、profiles 与 container isolation。只是 Teamily 需要把这些控制从“单 Agent 实例安全”扩展到“**协作网络中的信息边界**”。

## 多 Agent 协作模式与系统架构拆解

### 官方公开架构与工程映射

Teamily 公开发布的三层技术架构图更接近“消息入口 + 社交大脑 + Agent 网络执行”的产品运行时，而不是传统后端分层图。图中从左到右、从上到下包含这些关键模块：用户在 **Instant Messenger** 中发送 **Message**；系统先进入 **Social Perception**，处理 multi-modal、multi-turn、multi-agent、multi-human 语境；旁路连接 **Global Memory and Context Management**；中部由 **Social Brain Model** 承担复杂工作流决策与主动响应；下方通过 **Agent Social Networks** 调度多个 Agent；最底层依赖 **Skills, MCPs, Tools, Networked APIs**；最终经由 **Agentic Loop** 形成 **Response** 回到消息流。

因此，若按这张图校对，官方三层不宜写成“模型层、应用层、基础设施层”的泛化叙事，而应收敛为：

- **感知与上下文层**：Social Perception + Global Memory and Context Management，负责理解消息中的多模态、多轮、多 Agent、多人的协作语境，并提取可用的全局记忆与上下文。
- **社交大脑层**：Social Brain Model，面向 human & AI synergy，负责复杂工作流决策、任务规划、主动响应、提醒与预测。
- **Agent 网络与工具执行层**：Agent Social Networks + Agents + Skills/MCPs/Tools/Networked APIs，负责把计划分发给多个 Agent，并通过技能、MCP、工具和联网 API 执行。

PRNewswire 等公司层面叙事中出现的 “social network-powered super AI app”“proprietary foundation models with reinforcement learning”“multi-agent and networked harness infrastructure”，更适合作为资本/战略口径理解；与这张公开架构图并不冲突，但不应替代图中更具体的产品技术模块。也正因为如此，我不建议把 Teamily 直接类比成 AutoGen/CrewAI 那种纯编排框架。它更像“**把协作产品本身设计成 Agent 运行时**”。

### 多 Agent 协作模式

从公开描述看，Teamily 至少需要同时支持两类协作：

一类是 **同步协作**。例如群聊里 @几个 Agent 做市场调研、竞品分析和视觉设计，用户希望在同一线程中看到并行进展与回流结果。官方将其描述为 “multi-Agent parallel task execution” 与 “parallel multi-task AI with collaborative deep reasoning”。这要求系统支持 **单条用户意图 → 多个并行子任务 → 线程内连续回传**。

另一类是 **异步协作**。Teamily 强调 personal agent team “runs continuously in the background”、 “doesn’t wait to be prompted”、 “works around the clock”，还强调移动端常驻与 proactive intent detection。也就是说，Agent 不只是同步 RPC worker，还会在用户离线时继续执行、观察、提醒、汇总。

对复刻版来说，最合适的协议不是“Agent 之间自由对话”，而是 **消息事件 + 共享任务状态机**。原因很简单：一旦进入多人协作，多 Agent 之间的自由对话极易造成 token 膨胀、状态分叉与权限泄漏。相比之下，Teamily 所需要的更像一个“**群聊线程上的任务黑板**”：每个 Agent 都围绕可审计的 task、artifact、note、decision 工作，而不是随意长谈。这个方向也与 Hermes 的 Kanban 思路，以及 OpenClaw 把子 Agent/子 session 隔离出来的做法相呼应。Hermes 明确区分了 `delegate_task` 和 Kanban；OpenClaw 则强调 `sessions_spawn` 创建隔离 session 并异步回传结果。

### 仲裁、冲突解决与状态一致性

这部分在 Teamily 公开资料中 **未公开/未明确**，但你必须在设计期先定下来。下面是我建议直接纳入架构评审的抉择表。

| 维度 | 公开信息 | 方案 A | 方案 B | 利弊 |
|---|---|---|---|---|
| 通信协议 | 未公开/未明确 | **中心编排器 + 任务 DAG** | **黑板式共享状态 + agent 自主竞争** | A 简单、可解释、易审计；B 并发更强、扩展性更高，但更难控成本与一致性 |
| 同步/异步 | 官方同时支持实时群聊并行执行与后台主动执行 | **统一事件模型，前台订阅实时事件，后台跑 durable jobs** | **同步线程与异步任务分两套系统** | A 认知负担更低；B 可按团队分工独立演化，但系统更碎 |
| 冲突解决 | 未公开/未明确 | **角色优先级 + human override** | **多数投票/置信度融合** | A 最适合生产；B 适合研究型系统，但解释成本高 |
| 状态一致性 | 官方强调 global memory 与 cross-group summaries | **Postgres 事件溯源 + snapshot，记忆异步索引** | **CRDT/OT + 文档协同优先** | A 更适合任务/审计/billing；B 更适合多人共编文档，但系统复杂度高 |
| 结果合并 | 未公开/未明确 | **orchestrator summarizer** | **artifact-first merge service** | A 上线快；B 更适合复杂文档/代码/多模态产物 |

我的判断是：**MVP 必须选方案 A**。也就是把 Teamily 的“社会化多 Agent”实现成一个 **可解释、可审计的中心编排器系统**。等产品站稳后，再在文档协作、代码合并、多模态内容生产上逐步引入 CRDT/OT 或更自治的黑板式协作。理由很直接：Teamily 的价值是“协作顺滑”，不是“去中心化很酷”。对于商用产品，解释性、故障恢复、审计与权限永远优先于自治浪漫。这个判断得到 OpenClaw/Hermes 官方演化路线的间接支持：两者都强调 isolation、session store、durable state、approval、kanban/queue，而不是让 Agent 任意互聊。

### 工程化系统架构图

```mermaid
flowchart TD
    U[Human Users] --> C1[Mobile App]
    U --> C2[Web App]
    U --> C3[Desktop App]

    C1 --> GW[API Gateway / Realtime Gateway]
    C2 --> GW
    C3 --> GW

    GW --> MSG[Message Service]
    GW --> AS[Auth & Permission Service]
    GW --> NS[Notification Service]

    MSG --> SP[Social Perception]
    SP --> MEM[Global Memory and Context Management]
    SP --> SBM[Social Brain Model]
    MEM --> SBM
    SBM --> ASN[Agent Social Networks]
    SBM --> BUS[Event Bus]
    BUS --> ASN
    BUS --> BG[Background Job Runner]
    ASN --> AG1[Agent Worker Pool]
    ASN --> TOOL[Skills / MCPs / Tools / Networked APIs]

    AG1 --> LLM[Model Router]
    BG --> LLM
    TOOL --> CONN[Connector Service]
    CONN --> GMAIL[Gmail]
    CONN --> SLACK[Slack]
    CONN --> GITHUB[GitHub]
    CONN --> X[X]
    CONN --> PHONE[Phone / Voice]

    MSG --> DB[(Postgres)]
    SBM --> DB
    MSG --> CACHE[(Redis)]
    SBM --> CACHE
    AG1 --> VDB[(Vector DB)]
    BG --> VDB
    MSG --> OBJ[(Object Storage)]

    DB --> MEM
    VDB --> MEM

    OBS[Observability / Audit / Tracing] --> GW
    OBS --> SP
    OBS --> SBM
    OBS --> ASN
    OBS --> TOOL
```

上图不是 Teamily 官方公布的真实内网拓扑，而是依据其公开三层架构、共享记忆、群聊协作、连接器与多 Agent 并行执行等描述，做出的最保守且可落地的工程映射。

### 多 Agent 协作流程图

```mermaid
sequenceDiagram
    participant H as Human in Group Chat
    participant G as Gateway
    participant O as Orchestrator
    participant M as Memory Service
    participant A1 as Research Agent
    participant A2 as Analyst Agent
    participant A3 as Writer Agent
    participant T as Tool Connectors

    H->>G: @Teamily 做市场调研并生成 PRD 草稿
    G->>O: Create workflow from message
    O->>M: Retrieve group memory / related decisions
    M-->>O: Context pack + privacy-filtered memory
    O->>A1: Task 1 research competitors
    O->>A2: Task 2 analyze opportunity
    A1->>T: Web / data tools
    A2->>T: Search / spreadsheet / docs
    T-->>A1: External results
    T-->>A2: External results
    A1-->>O: Research summary
    A2-->>O: Analysis summary
    O->>A3: Draft PRD with memory + A1/A2 outputs
    A3-->>O: PRD draft
    O->>M: Write decision summary / artifact index
    O-->>G: Stream progress + final deliverable
    G-->>H: Thread updates + PRD artifact + next actions
```

这个流程图对应的是我建议的 **Planner-Worker-Synthesizer** 路线：一个中心 Orchestrator 负责拿消息、取上下文、拆任务、并行调度、合成产物、更新记忆，而不是让 Agent 之间自由互聊。它最符合 Teamily 官方描述的 Social Brain Model、global memory、parallel multi-task execution 与 seamless context handoff。

## 复刻方案与技术栈建议

### 总体建议

如果你要在商业上快速复刻 Teamily 的“体验逻辑”，我建议采用：

- **前端**：React Native + Next.js，共享 TypeScript types 与设计系统。
- **协作后端**：TypeScript 或 Go 做 realtime gateway / orchestration API；Python 做 agent workers 与模型/工具实验更快。
- **主数据库**：Postgres 作为事实源；Redis 做热状态与队列缓存。
- **向量层**：MVP 先上 pgvector；需要更强过滤/高并发语义检索时切到 Qdrant。
- **任务流**：MVP 用 NATS JetStream 或 Redis Streams；对强持久编排与补偿事务要求高时引入 Temporal。
- **模型层**：混合路线。协调器/总结器可用 API 模型，通用 worker 与检索重排可用自托管 vLLM。
- **插件/工具层**：一等连接器 + MCP + AgentSkills 三层并存。

这是因为 Teamily 的产品价值来自“协作 productization”，而不是仅仅来自模型拥有权。其公开材料虽强调专有模型、强化学习与 multi-agent harness，但公开 GitHub 组织展示出来的却主要是 skill/集成仓库，且官网还直接提到 OpenClaw 与 Claude Code skill 生态；这说明复刻者最该优先做的是 **协议兼容与编排体验**，而不是闭门重训基础模型。

### 关键方案与组件对比表

| 决策面 | 方案 | 适用阶段 | 优点 | 缺点 | 建议 |
|---|---|---|---|---|---|
| 消息传输方案 | Redis Streams | 极早期 MVP | 部署最简单，和缓存共用 | 重放、治理与多消费者管理一般 | 仅限验证期 |
| 消息传输方案 | **NATS JetStream** | **MVP 到成长期** | 延迟低、语义清晰、适合事件流与 worker fan-out | 生态小于 Kafka | **首选** |
| 消息传输方案 | Kafka | 大规模异步编排 | 重放、审计、消费者治理强 | 运维与学习成本高 | 二阶段再上 |
| 模型部署方式 | 全 API 托管 | 0→1 最快 | 无 GPU 运维，迭代快 | 成本波动大，数据出域更多 | 适合前期 |
| 模型部署方式 | **混合部署** | **推荐主线** | 协调器走高端 API，批量 worker 本地化降本 | 架构更复杂 | **最佳平衡** |
| 模型部署方式 | 全自托管 | 强隐私/成本优化后期 | 成本可控，数据边界强 | 模型质量与运维压力大 | 企业版/私有化 |
| 向量库选择 | pgvector | MVP | 架构简单，和 Postgres 一体化 | 大规模检索与隔离策略有限 | **MVP 首选** |
| 向量库选择 | Qdrant | 成长期 | 过滤、分片与多租户语义检索更舒服 | 需要单独运维 | **第二选择** |
| 向量库选择 | Milvus | 大规模 | 吞吐潜力高 | 运维最重 | 超大规模再考虑 |
| 会话存储策略 | Redis 热存 + 异步落盘 | 超早期 | 开发快 | 一致性与审计弱 | 不建议长期使用 |
| 会话存储策略 | **Postgres 事件表 + snapshot** | **推荐主线** | 审计、恢复、计费、可解释性最好 | schema 设计要认真 | **首选** |
| 会话存储策略 | 文档库主存 | 富 JSON 迭代快 | 跨会话分析与关系查询弱 | 不适合作为唯一主存 |
| 权限模型 | 纯 RBAC | 小团队单租户 | 好理解 | 无法表达“谁与谁、哪群、哪 Agent、哪连接器” | 不够用 |
| 权限模型 | **RBAC + ABAC/ReBAC** | **推荐主线** | 适合群聊、社交图谱、资源级授权 | 模型设计复杂 | **首选** |
| 权限模型 | 纯 ReBAC | 大而复杂的社交网络 | 表达力最强 | 开发与排障成本最高 | 中后期再引入 |

这张表是工程建议，不是对 Teamily 真实内部技术栈的断言。之所以推荐这种组合，是因为 Teamily 明确公开了多群组共享上下文、跨群记忆、群内 Agent 协作、主动式后台执行与连接器操作，而 OpenClaw 与 Hermes 的公开文档也都把 session isolation、durable storage、gateway、工具编排、profiles/agents 隔离、approval 与 sandbox 当作底层基本能力。你的复刻版没有理由用更弱的基础设施去承载更复杂的产品语义。

### 推荐的会话、记忆与 RAG 设计

我建议把“知识库与记忆”拆成四层，而不是笼统做一个向量库：

**工作记忆**：当前线程最近消息、当前任务 DAG、当前 artifact 草稿。  
**情景记忆**：该 group 的 summary、decision log、pending action items。  
**个体记忆**：用户偏好、连接器授权、个人 profile、长期偏好。  
**语义记忆**：文件、网页、历史任务、跨群总结的 embedding 索引。  

Teamily 官方强调的是 global memory / universal memory / cross-context memory，而不是单一 `MEMORY.md`。与之对照，OpenClaw 明确用 `MEMORY.md`、daily notes、`DREAMS.md` 作为磁盘记忆；Hermes 则用受限长度的 `MEMORY.md`、`USER.md`，并支持外部 memory providers。复刻版要想真正像 Teamily，就不能只照搬 OpenClaw/Hermes 的个人 Agent 记忆模型，而要做 **“人-群-任务-产物” 四元共享记忆**。

一个可行的 RAG 策略是：先从 Postgres 中抽 group summary、latest decisions、task context；再从向量库取 semantic neighbors；最后把 connector 中的实时数据拉成短暂 evidence pack。不要直接把所有长文本都塞进系统提示词，而要让 orchestrator 产出一个 **privacy-filtered context pack**。这比“总是多检索一些”更重要，因为 Teamily 的难点不是 recall 不够，而是 **context belongs to whom**。这个判断和它公开强调的“balancing privacy and efficiency”完全一致。

### 插件与接入点建议

Teamily 公开资料透露出一个相当重要的方向：它并不像完全封闭的生态。官网/商店文案提到了 Gmail、X、Slack、GitHub 连接，以及 10,000+ skills；公开 GitHub 组织里也是一组 skill 仓库；其中一个 skill 仓库 README 直接说明采用 Anthropic 的 skills 实现思路，phone-call skill 又引用了 `~/.openclaw/workspace/skills/phone-call`，contacts skill 则把数据存到 `~/.claude/skills/contacts/contacts.json`。**这更像“兼容层策略”，不是“自创一套封闭插件格式”。** 这是工程推断，但证据链相当强。

因此你的复刻版最好采用三层插件体系：

- **一等连接器**：Gmail、Calendar、Slack、GitHub、Notion、Drive、Phone，做强授权与动作审计。
- **MCP 层**：承接长尾工具能力，降低自研成本。
- **Skill 层**：承接“软能力”和操作说明，支持 `SKILL.md` / AgentSkills 兼容。

这样可同时兼容 OpenClaw/Hermes/Claude Code 的生态红利，又不把核心安全边界托付给第三方。Hermes 明确支持 MCP 与 agentskills.io；OpenClaw 也把 SKILL.md 作为主要技能载体。Teamily 的公开线索与这一路径高度一致。

### 实现示例代码

下面给出一个适合多人 × 多 Agent 协作产品的任务信封与编排伪代码示例。它不是 Teamily 真实 API，只是一个足够贴近产品语义的实现骨架。

```ts
// task-envelope.ts
export type Visibility = "private" | "group" | "workspace";

export interface TaskEnvelope {
  taskId: string;
  workspaceId: string;
  groupId: string;
  threadId: string;
  requesterUserId: string;
  visibility: Visibility;
  parentTaskId?: string;

  goal: string;
  requiredArtifacts?: string[];
  memoryScopes: Array<"user" | "group" | "artifact" | "global-summary">;
  toolScopes: string[];          // e.g. ["gmail.read", "github.issues.write"]
  assignedAgentRole: string;     // e.g. "researcher" | "analyst" | "writer"
  dependencies: string[];
  priority: "low" | "normal" | "high";
  deadlineAt?: string;

  policy: {
    requiresHumanApproval: boolean;
    canWriteGlobalMemory: boolean;
    canActOnBehalfOfUser: boolean;
  };
}
```

```python
# orchestrator.py
def handle_group_request(message, thread_ctx, auth_ctx):
    ctx_pack = build_privacy_filtered_context(
        thread=thread_ctx,
        memory_scopes=["group", "artifact", "user"],
        auth_ctx=auth_ctx,
    )

    plan = planner_llm.decompose(
        goal=message.text,
        context=ctx_pack,
        available_roles=["researcher", "analyst", "writer", "operator"],
    )

    dag = normalize_to_dag(plan)

    for node in dag.ready_nodes():
        publish_task(
            task_id=node.id,
            role=node.role,
            goal=node.goal,
            deps=node.deps,
            policy=derive_policy(node, auth_ctx),
        )

    partials = await_parallel_results(dag)

    merged = synthesizer_llm.merge(
        user_goal=message.text,
        partial_results=partials,
        thread_context=ctx_pack.short_summary,
    )

    if merged.requires_human_approval:
        create_approval_card(merged)
        return

    persist_artifacts(merged.artifacts)
    write_group_summary(merged.summary)
    emit_thread_reply(merged.final_reply)
```

这类实现能把“群聊消息”“共享上下文”“多 Agent 并行”“审批卡片”“记忆回写”放进同一条业务流水线里，比较符合 Teamily 所公开展示的产品行为。其精神上接近 Hermes 的 `delegate_task` / Kanban 分工与 OpenClaw 的 session/subagent 隔离，但增加了群体产品所需的权限、artifact 与 shared memory 语义。

## 安全与合规、性能与成本模型

### 安全与合规

Teamily 公开隐私政策明确说明：其服务是托管式平台；自有后端会保存账户、资料与聊天数据；请求可能被路由到 Anthropic、AWS Bedrock、OpenAI、Google、xAI 等模型提供方；某些基础设施可能运行在 Azure、AWS 或 GCP；支付使用 Stripe，移动订阅使用 RevenueCat；联系人数据在授权后会上传到其后端，并在账户删除后 30 天内清理；账户整体数据关闭账户后保留 90 天以便恢复或导出；数据可能存储和处理于美国。它还明确写出“不进行跨上下文行为广告或出售个人数据”，但 App Store 隐私页也显示其可能关联使用位置、联系人、内容、标识符、诊断数据等。

这对复刻者的启示是：如果你做 Hosted 版，就必须把“**协作产品的便利性**”与“**企业/用户对数据边界的信任**”同时设计进去。最低要求应包括：

- 连接器级最小权限授权与 token 分仓。
- group / workspace / agent / artifact 四级审计日志。
- 记忆条目可见性标签，默认不跨群可见。
- 代用户执行动作必须具备审批卡片与可撤销回执。
- 模型响应保留 evidence trace：哪些 memory shard、哪些检索结果、哪些工具结果参与了最终产出。
- 企业版支持数据驻留/专有模型路由开关。

这不是“过度设计”。OpenClaw 与 Hermes 官方都把 authorization、pairing、dangerous command approval、sandboxing、session isolation 放在显著位置；Teamily 既然是更复杂的多人协作形态，就更不应该在这些边界上做得更弱。

有一点尤其值得强调：Teamily 在官网 About 中曾把自己的 Agent 说成比 standalone assistants “more secure with your personal data”，但从公开材料可见，它本质上是托管式平台，并会把执行请求转发给多个第三方模型服务商；这一“更安全”目前只能视为 **厂商主张**，不能被当作已经独立验证的事实。相对而言，OpenClaw 和 Hermes 至少在公开层面都提供了更透明的自托管、安全审计与容器隔离能力。对于企业客户，这会直接影响信任与采购。

### 性能目标与容量规划

以下不是 Teamily 真实 SLA，而是复刻这类系统时较合理的工程目标：

- 群聊消息入站确认：**P50 < 150ms，P95 < 400ms**
- 首个 AI 进展事件返回：**P50 1.5–3s**
- 单个轻任务完成：**P50 3–8s**
- 多 Agent 并行复杂任务完成：**P50 8–25s，P95 30–90s**
- 线程内实时事件推送抖动：**< 300ms**
- 审批卡片生成：**< 1s**

这里的关键不在于把所有任务都做成“秒回”，而是要让用户在即时通信界面中始终感觉系统“还活着”：显示接收、拆解、正在研究、子任务完成、需要审批、已合成结果。OpenClaw 与 Hermes 都公开强调 gateway、队列/后台 session、slash/status、observable execution；Teamily 的群聊型产品更必须把这些“可见进展”前置到 UI 层。

容量规划上，建议按 **“并发活跃群组数”** 而不是 “注册用户数” 做核心指标。一个足够实用的计算口径是：

- `AG`：同时活跃群组数
- `HPM`：每个群组每分钟人类消息数
- `AR`：需要进入 Agent 流水线的消息占比
- `WA`：每次流水线平均触发的 worker Agent 数
- `TPC`：每次流水线总 token 消耗

则：
`每分钟 Agent 工作流数 = AG × HPM × AR`  
`每分钟 Agent 推理调用数 ≈ AG × HPM × AR × (1 + WA + 1)`  
其中 `(1 + WA + 1)` 约等于协调器 + worker + 合成器。

如果你的 MVP 目标是 1,000 个同时活跃群组，每群组 0.3 条消息/分钟，30% 进入 Agent 流程，平均 2 个 worker，那么每分钟工作流数约为 `1000 × 0.3 × 0.3 = 90`；总调用数约为 `90 × 4 = 360 次/分钟`。这个量级对单区域部署并不夸张，但对外部连接器、rate limit、审批回路和回写审计已经足够构成架构压力。

### 成本估算模型与示例计算

下面给一个**完全基于假设**的示例模型，不对应 Teamily 或任何公开供应商实际报价，只用于你在立项时做数量级判断。

假设一次“群内复杂任务”包含：

- 协调器：输入 2,000 token，输出 500 token
- 两个 worker：每个输入 1,500 token，输出 700 token
- 合成器：输入 1,000 token，输出 300 token

再假设：

- 协调器模型：输入 \$3 / 1M token，输出 \$15 / 1M token
- worker 模型：输入 \$0.8 / 1M token，输出 \$4 / 1M token
- 合成器模型：输入 \$0.3 / 1M token，输出 \$1.2 / 1M token

则单次复杂任务成本约为：

- 协调器：`2000/1e6*3 + 500/1e6*15 = $0.0135`
- 两个 worker：`2 * (1500/1e6*0.8 + 700/1e6*4) = $0.0080`
- 合成器：`1000/1e6*0.3 + 300/1e6*1.2 = $0.00066`

**单次总计 ≈ \$0.02216**

若一个高活跃群组每天触发 35 次这类复杂任务，则：

- **单群日成本 ≈ \$0.78**
- **单群月成本 ≈ \$23.3**

如果 1,000 个高活跃群组都达到这个量级，月模型成本大约就是 **\$23,300**，再叠加检索、对象存储、消息总线、连接器、可观测性与 CDN，合理会进入 **\$30k–\$45k/月** 的 SaaS 基础设施区间。再次强调，这只是示例假设，而不是公开报价。

真正的降本杠杆通常有五个：

- 把协调器和合成器保持在少数高价值位置，不要让每个 worker 都用最贵模型。
- 用检索和 summary snapshot 减少重复上下文注入。
- 把“只需一句结论”的子任务降到小模型。
- 对同一线程的相关子任务做结果缓存和 artifact reuse。
- 把主动式后台任务做事件驱动，而不是高频轮询。

## 对比 Teamily AI 与 OpenClaw、Hermes Agent

### 对比结论

如果只看“Agent 能不能调用工具、有没有记忆、能不能多平台接入”，三者都有重叠。但如果把问题放回你的目标——“复刻一个跟 Teamily AI 类似的多人 × 多 Agent 项目”——那么最有价值的比较维度其实是：**谁把协作当核心对象**。

OpenClaw 官方定位是 self-hosted gateway + personal AI assistant，重点在多通道接入、session、memory、工具、agent routing；Hermes 官方定位是 self-improving AI agent，重点在 learning loop、skills、profiles、gateway、subagents、kanban。它们都支持多通道与多代理，但其默认世界观仍然是“**先有 Agent，再有互动**”。Teamily 则相反：它的默认世界观是“**先有群体协作，再把 Agent 嵌进去**”。

### 逐项对比表

| 维度 | Teamily AI | OpenClaw | Hermes Agent | 我的判断 |
|---|---|---|---|---|
| 产品定位 | Human + AI social network / personal & social AI Agent OS；面向团队、家庭、社区、个人与企业 | Self-hosted gateway + personal AI assistant；面向开发者与 power users | Self-improving AI agent；可跑在 VPS/本地/服务端，偏个人 Agent 与可编程助手 | Teamily 最产品化，OpenClaw/Hermes 更基础设施化 |
| 协作模型 | 人与 Agent 同群协作，Agent 是群成员，可 mention、分配任务、主动参与 | 以 session 与 agent binding 为核心，支持多 agent routing 与 subagents，但不是 social-native group collaboration | 有 subagent delegation 与 Kanban 多 profile 协作，但主要是 agent orchestration，不是社交关系产品 | Teamily 在“群体协作语义”上明显领先 |
| 记忆模型 | Global / Universal Memory，跨群组、跨上下文、跨时间总结与搜索 | `MEMORY.md` + daily notes + optional dreams，核心是单 agent workspace memory | `MEMORY.md` + `USER.md` + external memory providers，强调个人画像与跨 session recall | Teamily 更像 shared memory fabric；另外两者更像 personal memory |
| 扩展性与插件 | 公开材料显示有 skills、Playbooks、OpenClaw/Claude Code skill 生态兼容线索，但核心平台未开源 | SKILL.md、bundled skills、workspace/personal/shared skill roots、plugin channels，MIT 开源 | 70+ tools、28 toolsets、MCP、skills、plugins、memory providers，MIT 开源 | OpenClaw/Hermes 的开放扩展性更强 |
| 易用性 | 无代码创建 Agent，面向非技术用户，移动优先，类 IM/社交产品 | 需要自托管、配置 gateway、pairing、skills 与 channel accounts | 安装与配置已较顺滑，但仍偏开发者/高级用户工具链 | Teamily 在 GTM 与普适 UX 上优势最大 |
| 架构透明度 | 核心后端、模型、数据库、编排未公开；仅有少量 skill 仓库公开 | docs + repo + config + security model 公开较完整 | docs + repo + architecture/session storage/security 公开很完整 | 做可控工程，OpenClaw/Hermes 更利于借鉴 |
| 安全模型 | Hosted 平台；公开了隐私政策、数据保留、第三方模型供应商，但更深企业控制未公开 | pairing、owner commands、exec approvals、sandbox、security audit 都是公开一等能力 | allowlists、DM pairing、危险命令审批、容器隔离、profile isolation 公开完整 | OpenClaw/Hermes 在可验证安全控制上更强 |
| 性能与成本 | 公开未披露；官方强调 mobile-first、always-on、后台主动式 Agent | 本地/自托管，成本取决于模型与通道配置；适合个人或小规模 agent gateway | 自托管，支持多后端与 serverless persistence，成本弹性更强 | Teamily 更像高 ARPU SaaS 形态；另两者更利于成本自治 |

### Teamily 相对通用 Agent 的核心优势

我认为 Teamily 相比 OpenClaw/Hermes 这类通用 Agent，最重要的优势有五个。

第一，**交互抽象更对**。OpenClaw/Hermes 很强，但默认仍是“我和一个 Agent 互动”；Teamily 默认是“我们这个 group 和一组 Agent 协同工作”。这会显著降低团队 adoption friction。

第二，**共享上下文是产品一等公民**。Teamily 公开展示了跨团队 PRD handoff、cross-group summaries、global memory search；这比单 agent 的“长期记忆”更贴近真实组织协作。

第三，**内容生产与分发对象更完整**。Teamily 不只是聊天，还把 playbooks、feeds、groups、agents、mini apps、slides、dashboards 等作为前台可发现对象。OpenClaw/Hermes 尽管能做更多底层事，但在“可被普通用户消费与分享的产物层”上没有 Teamily 这么产品化。

第四，**无代码 Agent 建模门槛更低**。Teamily 官方把创建 Agent 的方式描述为“just by chatting” 与自然语言定制；这比 OpenClaw/Hermes 中常见的 profile、skill、config、toolset 心智负担更低。

第五，**移动优先与主动式产品节奏更强**。这不是简单移动端适配，而是把 Agent 设计成“always-on、background、proactive”。Hermes/OpenClaw 也能跑 gateway 和 cron，但 Teamily 的整个产品叙事就是围绕“Agent 团队常驻在你的生活/工作流”。

### OpenClaw 与 Hermes 反过来的优势

但如果从“工程可控性”和“你今天就能借鉴什么”看，OpenClaw 与 Hermes 仍然有明显优势。

OpenClaw 的强点在于：**self-hosted、multi-channel gateway、session/agent isolation、skills、security audit、sandboxing**。它特别适合做“统一消息入口 + 多 Agent 路由 + 本地控制面”。

Hermes 的强点在于：**完整公开的 architecture、session storage、profiles、subagent delegation、kanban、多种 memory providers、MCP 与工具生态**。它特别适合借鉴“**如何把单 Agent 演进成 durable multi-profile agent system**”。

所以，最务实的路线不是二选一，而是：**产品思路学 Teamily，基础设施思路学 OpenClaw/Hermes。**

## 开发落地清单与优先级

### MVP 功能清单

如果你要在最短时间里做出“像 Teamily”的版本，我建议的 MVP 边界是：

| 优先级 | 必做功能 | 原因 |
|---|---|---|
| P0 | 群聊 + Agent mention + Agent 人设/角色卡 | 这是 Teamily 的核心 differentiation |
| P0 | 中心化任务编排器 | 没有编排器就只有“多个 bot”，不会形成团队协作 |
| P0 | group memory + thread summary + decision log | 没有共享记忆，跨群/跨会话体验就不成立 |
| P0 | 连接器权限与审批卡片 | 没有动作安全，无法商用 |
| P0 | artifact 系统（文档/卡片/链接/附件） | 多 Agent 结果必须可沉淀，不然只有聊天记录 |
| P1 | 背景任务与主动提醒 | 这是 Teamily 风格的重要体验差异 |
| P1 | Playbooks / workflow templates | 让协作经验可复用、可分享 |
| P1 | 搜索与 Discover/Explore | 支撑“Agent/内容/群”的可发现性 |
| P2 | 跨群知识迁移与推荐 | 有价值，但在边界没打稳前容易出安全问题 |
| P2 | RL/自我演化 | 中长期护城河，不是 MVP 必需品 |

这个优先级设置，直接对应 Teamily 公开强调的多人群聊、共享记忆、Agent 创建、群体协作与主动式后台执行，同时故意把“专有基础模型 + RL”放到了后面。对创业团队来说，这是最现实的落地方式。

### 里程碑、人员与时间估算

以下为工程估算，不是公开事实。

| 阶段 | 时间估算 | 交付物 |
|---|---|---|
| 产品内核期 | 3–5 周 | 群聊、用户/群/Agent 域模型、权限骨架、实时消息、基础 artifact |
| 协作引擎期 | 4–6 周 | orchestrator、task DAG、worker pool、thread summary、group memory |
| 工具接入期 | 3–5 周 | Gmail/GitHub/Slack/Notion 连接器、审批卡片、审计日志 |
| 体验补齐期 | 4–6 周 | 移动端、通知系统、Discover/Playbooks、搜索、后台任务 |
| 强化治理期 | 4–8 周 | ReBAC、租户隔离、成本治理、监控、告警、压测、故障演练 |

一个较稳妥的小团队配置大致是：

- 产品经理 1
- 设计师 1
- 全栈前端 2
- 后端/实时系统 2
- AI/Agent 工程师 2
- QA/测试 1
- DevOps/SRE 1（可兼职）

也就是 **6–9 人，约 3–5 个月** 可以做到“可演示、可试用、可迭代”的 Beta；如果要做到真正企业可售，通常要再加 2–4 个月治理与稳定性工程。

### 风险与缓解措施

最大的风险不是模型效果，而是 **上下文泄漏**。Teamily 的价值恰恰来自跨群与长期记忆，但这也是最容易出事故的地方。缓解方式是：默认 group-scoped memory，跨群只能读 summary，不得直接读原始消息；任何“代表用户执行”的动作都要审批；任何回写 global memory 的动作都要打 visibility tag。这个风险判断与 OpenClaw 的 DM isolation 警告、Hermes 的 authorization/approval/sandbox 设计是一致的。

第二大风险是 **多 Agent 带来的成本失控**。一旦让 planner 无上限地产生 worker，每个群都可能演变成 token 黑洞。缓解方式是设置：每任务最大 worker 数、每线程 token budget、低价值任务改用 cached summary 或小模型、工具优先于多轮推理。Hermes 官方把 subagent 并发默认限制在 3，也说明即便在强 Agent 工具链里，并发也必须被治理。

第三大风险是 **把系统做成一个“会聊天但不可信的黑盒”**。Teamily 的产品叙事很强，但其核心后端未公开；复刻者反而应该借鉴 OpenClaw/Hermes 的透明优点，在产品里内建：来源卡片、memory trace、task lineage、approval record、artifact provenance。这样即便模型不如大厂，也更可能在团队协作场景中赢得信任。

## 开放问题与信息边界

以下内容在公开资料中仍属 **未公开/未明确**，报告中的相关设计判断均基于合理工程推断，而不是已验证事实：

- Teamily 核心后端是否采用单一中心编排器、黑板式共享状态，还是更自治的 agent swarm。
- 其真实消息总线、主数据库、缓存、对象存储、向量检索方案。
- “Social Brain Model” 与 “proprietary foundation models with reinforcement learning” 的实际模型结构、训练闭环与在线学习边界。
- 其企业级权限模型是 RBAC、ABAC、ReBAC 还是混合形态。
- 其多 Agent 仲裁、冲突解决与状态一致性策略。
- 其是否支持私有化部署、VPC 部署或更严格的数据驻留方案。
- 其对 OpenClaw / Claude Code / AgentSkills 生态的整合到底是协议兼容、包装分发，还是更深层 runtime 复用。

综合来看，最可信的结论是：**Teamily 的难点不是“把多个 Agent 连起来”，而是“把协作、记忆、权限与 Agent 运行时融合成一个消息原生产品”**。如果你的目标是复刻它的用户价值，而不是模仿它可能的内部实现，那么最佳路线就是：

第一，借鉴 OpenClaw 与 Hermes 的底层经验，做出可靠的 gateway、session、profiles/agents、skills、approval 与 sandbox。  
第二，在此之上重建 Teamily 式的群体产品抽象：group memory、artifact、playbooks、discover、agent-as-member。  
第三，等协作体验与安全边界跑通之后，再决定是否投入到更重的 proprietary model / RL / 自我演化系统。
