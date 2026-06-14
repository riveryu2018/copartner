# Team AI Collaboration Prototype

This context defines the product language for a lightweight demo of personal AI agents participating in team collaboration.

## Language

**Personal Agent**:
An AI agent that belongs to one human user, understands that user's style and habits, and keeps memory specific to that user.
_Avoid_: generic bot, worker agent, sub-agent

**Personal Context**:
The style, preferences, and persistent memories that make a Personal Agent respond like its owner would expect across sessions.
_Avoid_: session context, model training, vector database, full conversation archive

**Digital Double**:
The product metaphor for a Personal Agent when it represents its human owner in personal or group collaboration.
_Avoid_: assistant, task executor, background worker

**Agent Representation**:
The boundary that a Personal Agent may speak from its owner's style and memory, while remaining visibly labelled as the owner's agent rather than the owner.
_Avoid_: impersonation, autonomous AI coworker

**Personal Space**:
A private one-to-one space where a human works with their own Personal Agent and can ask it to handle complex tasks.
_Avoid_: command console, planner workspace

**Agent Session**:
A conversation context in which the same Personal Agent participates, either privately with its owner or publicly inside a Group Space. Agent Sessions are isolated from each other.
_Avoid_: separate agent instance, reduced demo mode

**Agent Transcript**:
A per-agent append-only record of the messages and tool-related events produced while a Personal Agent participates in an Agent Session.
_Avoid_: chat history, product message store

**Session Context**:
The in-progress conversation state visible inside one Agent Session.
_Avoid_: persistent memory, personal memory

**Persistent Memory**:
Durable user-specific knowledge that a Personal Agent may use across Agent Sessions, such as a markdown memory file.
_Avoid_: chat transcript, session context

**Markdown Memory**:
The first demo's representation of Persistent Memory as a simple markdown document for each Personal Agent, injected into the agent prompt rather than shown as a user-facing explanation.
_Avoid_: vector memory, visible reasoning panel, hidden profile store

**Agent Workspace**:
A per-agent filesystem area where a Personal Agent can read, write, and run simple commands for demo work.
_Avoid_: shared project filesystem, external connector

**Group Space**:
A shared conversation space where humans and their Personal Agents participate together, and agents are treated as people-like members of the group.
_Avoid_: task queue, agent swarm dashboard

**Session Channel**:
A realtime room-level channel for one Agent Session that accepts user actions and broadcasts ordered session events to every connected client.
_Avoid_: request-only chat API, per-client stream

**Prototype Context Sharing**:
The demo-stage simplification where all agents in a Group Space can see the group conversation context and may participate when mentioned or when they have a relevant contribution.
_Avoid_: production permission model, cross-group memory policy

**Prototype Agent Activation**:
The demo-stage rule that a Personal Agent participates when directly mentioned, or when the user explicitly asks group agents to join the discussion.
_Avoid_: Social Brain, orchestration DAG, hidden planner, background auto-listening

**Group Agent Participation**:
The first demo shows invited Personal Agents replying directly as group members, without a coordinator message or workflow status.
_Avoid_: orchestrator announcement, task progress feed

**Agent Work Stream**:
The user-facing dynamic status of an agent's visible work process, where concise thinking summaries and tool progress replace the current status while the final answer streams separately.
_Avoid_: raw transcript, full reasoning trace, backend debug log

**Live Agent Response**:
The first demo uses a real LLM to generate Personal Agent replies from persona, Markdown Memory, and current Session Context.
_Avoid_: canned transcript, tool execution, memory writeback

**Workspace Tools**:
The first demo's small tool set for Agent Workspace access: read, write, and bash.
_Avoid_: full tool ecosystem, external API connector

**Prototype Spaces**:
The first demo contains only Personal Space and Group Space, with no marketplace, discovery, playbooks, or social graph surfaces.
_Avoid_: full Teamily surface area, agent marketplace

**Demo Cast**:
The first demo uses three humans and their three Personal Agents to show the smallest credible multi-human, multi-agent group collaboration.
_Avoid_: single-user demo, large simulated organization

**Demo Identity Switch**:
The first demo changes the current human user through a simple UI switch instead of authentication, so each user can enter their own Personal Space and speak in the Group Space.
_Avoid_: login system, account management

**Human-Agent Pair**:
The visible relationship between a human user and their Personal Agent, shown clearly in member lists and message authorship.
_Avoid_: standalone role bot, anonymous AI participant

**Agent Suggestion**:
The kind of message a Personal Agent may post directly in the first demo: advice, reminders, summaries, and perspective, without approval or external action.
_Avoid_: owner commitment, external action, approval workflow

**Discussion Outcome**:
A lightweight first-demo artifact that the current user's Personal Agent creates from the Group Space to summarize consensus, open questions, and next steps.
_Avoid_: document system, file management, PRD editor
