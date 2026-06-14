// frontend/src/hooks/useAppState.ts

import { create } from 'zustand';
import type {
  User,
  Agent,
  Session,
  SessionMember,
  Message,
  BootstrapData,
} from '../types';

export interface AgentWorkStep {
  id: string;
  title: string;
  description: string;
  kind: 'thinking' | 'tool_call' | 'tool_result' | 'answer' | 'error';
}

export interface AgentWorkState {
  agent_id: string;
  turn_id: string;
  status: string;
  answer: string;
  round_index: number;
  isActive: boolean;
  steps: AgentWorkStep[];
  error?: string;
}

interface AppState {
  users: User[];
  agents: Agent[];
  sessions: Session[];
  sessionMembers: Record<string, SessionMember[]>;
  defaultSessionId: string;
  currentUserId: string | null;
  currentSessionId: string | null;
  messages: Message[];
  discussionOutcomes: Record<string, string>;
  workspaceFiles: Record<string, string[]>;
  agentWork: Record<string, AgentWorkState>;

  setBootstrapData: (data: BootstrapData) => void;
  setCurrentUser: (userId: string | null) => void;
  setCurrentSession: (sessionId: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  addSession: (session: Session) => void;
  setDiscussionOutcome: (sessionId: string, content: string) => void;
  setWorkspaceFiles: (agentId: string, files: string[]) => void;
  startAgentWork: (agentId: string, turnId: string) => void;
  appendAgentStatus: (agentId: string, turnId: string, roundIndex: number, delta: string) => void;
  setAgentStatus: (agentId: string, turnId: string, roundIndex: number, status: string) => void;
  appendAgentAnswer: (agentId: string, turnId: string, delta: string) => void;
  completeAgentWork: (agentId: string, turnId: string) => void;
  removeAgentWork: (agentId: string) => void;
  failAgentWork: (agentId: string, message: string) => void;
}

function defaultPersonalSessionForUser(data: BootstrapData, userId: string | null): string | null {
  if (!userId) return null;
  const personal = data.sessions.find((session) => (
    session.type === 'personal' &&
    data.session_members[session.id]?.some((member) => member.user_id === userId)
  ));
  return personal?.id ?? null;
}

function currentStateAsBootstrap(state: AppState): BootstrapData {
  return {
    users: state.users,
    agents: state.agents,
    sessions: state.sessions,
    session_members: state.sessionMembers,
    default_session_id: state.defaultSessionId,
  };
}

export const useAppState = create<AppState>((set) => ({
  users: [],
  agents: [],
  sessions: [],
  sessionMembers: {},
  defaultSessionId: '',
  currentUserId: null,
  currentSessionId: null,
  messages: [],
  discussionOutcomes: {},
  workspaceFiles: {},
  agentWork: {},

  setBootstrapData: (data: BootstrapData) => {
    const firstUserId = data.users[0]?.id ?? null;
    set({
      users: data.users,
      agents: data.agents,
      sessions: data.sessions,
      sessionMembers: data.session_members,
      defaultSessionId: data.default_session_id,
      currentUserId: firstUserId,
      currentSessionId: data.default_session_id || defaultPersonalSessionForUser(data, firstUserId),
      messages: [],
    });
  },

  setCurrentUser: (userId: string | null) =>
    set((state) => ({
      currentUserId: userId,
      currentSessionId:
        state.sessions.find((s) => s.id === state.currentSessionId)?.type === 'group'
          ? state.currentSessionId
          : defaultPersonalSessionForUser(currentStateAsBootstrap(state), userId),
      messages: [],
    })),

  setCurrentSession: (sessionId: string | null) =>
    set({ currentSessionId: sessionId, messages: [] }),

  setMessages: (messages: Message[]) =>
    set({ messages }),

  addMessage: (message: Message) =>
    set((state) => {
      if (state.messages.some((existing) => existing.id === message.id)) {
        return state;
      }
      return { messages: [...state.messages, message] };
    }),

  addSession: (session: Session) =>
    set((state) => ({ sessions: [...state.sessions, session] })),

  setDiscussionOutcome: (sessionId: string, content: string) =>
    set((state) => ({
      discussionOutcomes: { ...state.discussionOutcomes, [sessionId]: content },
    })),

  setWorkspaceFiles: (agentId: string, files: string[]) =>
    set((state) => ({
      workspaceFiles: { ...state.workspaceFiles, [agentId]: files },
    })),

  startAgentWork: (agentId: string, turnId: string) =>
    set((state) => ({
      agentWork: {
        ...state.agentWork,
        [agentId]: {
          agent_id: agentId,
          turn_id: turnId,
          status: '正在思考...',
          answer: '',
          round_index: 0,
          isActive: true,
          steps: [{ id: `${turnId}-start`, title: '开始处理', description: '正在思考...', kind: 'thinking' }],
        },
      },
    })),

  appendAgentStatus: (agentId: string, turnId: string, roundIndex: number, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId];
      const shouldReplace = !current || current.turn_id !== turnId || current.round_index !== roundIndex;
      const step = {
        id: `${turnId}-thinking-${roundIndex}-${Date.now()}`,
        title: roundIndex === 0 ? '读取上下文' : `思考阶段 ${roundIndex}`,
        description: delta,
        kind: 'thinking' as const,
      };
      const next: AgentWorkState = shouldReplace
        ? {
            agent_id: agentId,
            turn_id: turnId,
            status: delta,
            answer: current?.answer ?? '',
            round_index: roundIndex,
            isActive: true,
            steps: [...(current?.steps ?? []), step],
          }
        : {
            ...current,
            status: `${current.status}${delta}`,
            isActive: true,
            steps: [...(current.steps ?? []), step],
          };
      return { agentWork: { ...state.agentWork, [agentId]: next } };
    }),

  setAgentStatus: (agentId: string, turnId: string, roundIndex: number, status: string) =>
    set((state) => ({
      agentWork: {
        ...state.agentWork,
        [agentId]: {
          ...(state.agentWork[agentId] ?? { agent_id: agentId, answer: '', steps: [] }),
          agent_id: agentId,
          turn_id: turnId,
          status,
          round_index: roundIndex,
          isActive: true,
          steps: [
            ...(state.agentWork[agentId]?.steps ?? []),
            {
              id: `${turnId}-status-${roundIndex}-${Date.now()}`,
              title: status.startsWith('工具执行完成') ? '工具执行完成' : status.startsWith('工具：') ? '调用工具' : `阶段 ${roundIndex}`,
              description: status,
              kind: status.startsWith('工具执行完成') ? 'tool_result' : status.startsWith('工具：') ? 'tool_call' : 'thinking',
            },
          ],
        },
      },
    })),

  appendAgentAnswer: (agentId: string, turnId: string, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId] ?? {
        agent_id: agentId,
        turn_id: turnId,
        status: '正在生成最终回复...',
        answer: '',
        round_index: 0,
        isActive: true,
        steps: [],
      };
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            turn_id: turnId,
            answer: `${current.answer}${delta}`,
            isActive: true,
            steps: current.answer
              ? current.steps
              : [...(current.steps ?? []), { id: `${turnId}-answer`, title: '生成最终回复', description: '正在生成...', kind: 'answer' }],
          },
        },
      };
    }),

  completeAgentWork: (agentId: string, turnId: string) =>
    set((state) => {
      const current = state.agentWork[agentId];
      if (!current || current.turn_id !== turnId) return state;
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: { ...current, isActive: false, status: current.status || '完成回答' },
        },
      };
    }),

  removeAgentWork: (agentId: string) =>
    set((state) => {
      const next = { ...state.agentWork };
      delete next[agentId];
      return { agentWork: next };
    }),

  failAgentWork: (agentId: string, message: string) =>
    set((state) => {
      const current = state.agentWork[agentId] ?? {
        agent_id: agentId,
        turn_id: '',
        status: '',
        answer: '',
        round_index: 0,
        isActive: false,
        steps: [],
      };
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            isActive: false,
            error: message,
            status: `出错：${message}`,
            steps: [...(current.steps ?? []), { id: `${current.turn_id || agentId}-error`, title: '执行失败', description: message, kind: 'error' }],
          },
        },
      };
    }),
}));
