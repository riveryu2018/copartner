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
  currentStep: AgentWorkStep;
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

const idleStep: AgentWorkStep = {
  id: 'idle',
  title: '等待开始',
  description: '',
  kind: 'thinking',
};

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
          currentStep: { id: `${turnId}-start`, title: '开始处理', description: '正在思考...', kind: 'thinking' },
        },
      },
    })),

  appendAgentStatus: (agentId: string, turnId: string, roundIndex: number, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId];
      const stepId = `${turnId}-thinking-${roundIndex}`;
      const previousDescription = current?.turn_id === turnId && current.currentStep.id === stepId
        ? current.currentStep.description
        : '';
      const description = `${previousDescription}${delta}`;
      const currentStep: AgentWorkStep = {
        id: stepId,
        title: roundIndex === 0 ? '读取上下文' : `思考阶段 ${roundIndex}`,
        description,
        kind: 'thinking',
      };
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...(current ?? { agent_id: agentId, answer: '' }),
            agent_id: agentId,
            turn_id: turnId,
            status: description,
            answer: current?.answer ?? '',
            round_index: roundIndex,
            isActive: true,
            currentStep,
          },
        },
      };
    }),

  setAgentStatus: (agentId: string, turnId: string, roundIndex: number, status: string) =>
    set((state) => {
      const kind = status.startsWith('工具执行完成')
        ? 'tool_result'
        : status.startsWith('工具：')
          ? 'tool_call'
          : 'thinking';
      const title = kind === 'tool_result' ? '工具执行完成' : kind === 'tool_call' ? '调用工具' : `阶段 ${roundIndex}`;
      const current = state.agentWork[agentId];
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...(current ?? { agent_id: agentId, answer: '', currentStep: idleStep }),
            agent_id: agentId,
            turn_id: turnId,
            status,
            answer: current?.answer ?? '',
            round_index: roundIndex,
            isActive: true,
            currentStep: { id: `${turnId}-status-${roundIndex}`, title, description: status, kind },
          },
        },
      };
    }),

  appendAgentAnswer: (agentId: string, turnId: string, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId] ?? {
        agent_id: agentId,
        turn_id: turnId,
        status: '正在生成最终回复...',
        answer: '',
        round_index: 0,
        isActive: true,
        currentStep: { id: `${turnId}-answer`, title: '生成最终回复', description: '正在生成...', kind: 'answer' as const },
      };
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            turn_id: turnId,
            status: current.answer ? current.status : '正在生成最终回复...',
            answer: `${current.answer}${delta}`,
            isActive: true,
            currentStep: current.answer
              ? current.currentStep
              : { id: `${turnId}-answer`, title: '生成最终回复', description: '正在生成...', kind: 'answer' },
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
        currentStep: idleStep,
      };
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            isActive: false,
            error: message,
            status: `出错：${message}`,
            currentStep: { id: `${current.turn_id || agentId}-error`, title: '执行失败', description: message, kind: 'error' },
          },
        },
      };
    }),
}));
