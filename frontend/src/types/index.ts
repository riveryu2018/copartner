export interface User {
  id: string;
  name: string;
  role?: string;
}

export interface Agent {
  id: string;
  user_id: string;
  name: string;
}

export interface Session {
  id: string;
  name: string;
  type: 'personal' | 'group';
  team_agent_id?: string | null;
  created?: string;
}

export interface SessionMember {
  user_id: string;
  agent_id: string;
  user_name?: string;
  agent_name?: string;
  joined?: string;
}

export interface SessionDetail extends Session {
  members: SessionMember[];
}

export interface Message {
  id: number;
  session_id: string;
  turn_id: string;
  author_type: 'human' | 'agent';
  author_id: string;
  content: string;
  created: string;
}

export interface BootstrapData {
  users: User[];
  agents: Agent[];
  sessions: Session[];
  session_members: Record<string, SessionMember[]>;
  default_session_id: string;
}

export interface DiscussionOutcome {
  id: number;
  session_id: string;
  content: string;
  updated_by_agent_id: string;
  updated: string;
}

export type WebSocketEventType =
  | 'agent.started'
  | 'agent.thinking_delta'
  | 'agent.tool_call'
  | 'agent.tool_result'
  | 'agent.answer_delta'
  | 'agent.answer_completed'
  | 'message.created'
  | 'discussion_outcome.updated'
  | 'session_task.started'
  | 'session_task.completed'
  | 'error';

export interface BaseWebSocketEvent {
  type: WebSocketEventType;
  timestamp?: string;
}

export interface AgentStartedEvent extends BaseWebSocketEvent {
  type: 'agent.started';
  agent_id: string;
  turn_id: string;
}

export interface ThinkingDeltaEvent extends BaseWebSocketEvent {
  type: 'agent.thinking_delta';
  agent_id: string;
  turn_id: string;
  round_index: number;
  delta: string;
}

export interface ToolCallEvent extends BaseWebSocketEvent {
  type: 'agent.tool_call';
  agent_id: string;
  turn_id: string;
  round_index: number;
  tool_name: string;
  tool_args: Record<string, unknown>;
}

export interface ToolResultEvent extends BaseWebSocketEvent {
  type: 'agent.tool_result';
  agent_id: string;
  turn_id: string;
  round_index: number;
  tool_result: Record<string, unknown>;
}

export interface AnswerDeltaEvent extends BaseWebSocketEvent {
  type: 'agent.answer_delta';
  agent_id: string;
  turn_id: string;
  round_index: number;
  delta: string;
}

export interface AnswerCompletedEvent extends BaseWebSocketEvent {
  type: 'agent.answer_completed';
  agent_id: string;
  turn_id: string;
  message_id: string;
}

export interface MessageCreatedEvent extends BaseWebSocketEvent {
  type: 'message.created';
  session_id?: string;
  session_seq?: number;
  turn_id?: string;
  message_id: number;
  author_type: 'human' | 'agent';
  author_id: string;
  content: string;
  created: string;
}

export interface DiscussionOutcomeUpdatedEvent extends BaseWebSocketEvent {
  type: 'discussion_outcome.updated';
  outcome_id: string;
  content: string;
}

export interface SessionTaskEvent extends BaseWebSocketEvent {
  type: 'session_task.started' | 'session_task.completed';
  session_id: string;
  task_type: 'ask_agents' | 'generate_outcome';
}

export interface ErrorEvent extends BaseWebSocketEvent {
  type: 'error';
  error: string;
  details?: Record<string, unknown>;
}

export type WebSocketEvent =
  | AgentStartedEvent
  | ThinkingDeltaEvent
  | ToolCallEvent
  | ToolResultEvent
  | AnswerDeltaEvent
  | AnswerCompletedEvent
  | MessageCreatedEvent
  | DiscussionOutcomeUpdatedEvent
  | SessionTaskEvent
  | ErrorEvent;

export interface CreateSessionRequest {
  name: string;
  type: 'personal' | 'group';
  member_ids: string[];
}
