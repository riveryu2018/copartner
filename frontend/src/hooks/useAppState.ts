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

export interface AgentWorkState {
  agent_id: string;
  turn_id: string;
  reasoningContent: string;
  answer: string;
  round_index: number;
  isActive: boolean;
  error?: string;
}

export interface SessionTaskState {
  ask_agents?: boolean;
  generate_outcome?: boolean;
}

export type SessionTaskType = keyof SessionTaskState;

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
  completedAgentReasoning: Record<number, string>;
  sessionTasks: Record<string, SessionTaskState>;

  setBootstrapData: (data: BootstrapData) => void;
  setCurrentUser: (userId: string | null) => void;
  setCurrentSession: (sessionId: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  addSession: (session: Session) => void;
  setDiscussionOutcome: (sessionId: string, content: string) => void;
  setWorkspaceFiles: (agentId: string, files: string[]) => void;
  startAgentWork: (agentId: string, turnId: string) => void;
  appendAgentReasoning: (agentId: string, turnId: string, roundIndex: number, delta: string) => void;
  appendAgentAnswer: (agentId: string, turnId: string, delta: string) => void;
  completeAgentWork: (agentId: string, turnId: string, messageId?: string) => void;
  removeAgentWork: (agentId: string) => void;
  failAgentWork: (agentId: string, message: string) => void;
  setSessionTaskActive: (sessionId: string, taskType: SessionTaskType, active: boolean) => void;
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

function emptyWork(agentId: string, turnId: string): AgentWorkState {
  return {
    agent_id: agentId,
    turn_id: turnId,
    reasoningContent: '',
    answer: '',
    round_index: 0,
    isActive: true,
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
  completedAgentReasoning: {},
  sessionTasks: {},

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
        [agentId]: emptyWork(agentId, turnId),
      },
    })),

  appendAgentReasoning: (agentId: string, turnId: string, roundIndex: number, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId] ?? emptyWork(agentId, turnId);
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            agent_id: agentId,
            turn_id: turnId,
            reasoningContent: `${current.reasoningContent}${delta}`,
            round_index: roundIndex,
            isActive: true,
          },
        },
      };
    }),

  appendAgentAnswer: (agentId: string, turnId: string, delta: string) =>
    set((state) => {
      const current = state.agentWork[agentId] ?? emptyWork(agentId, turnId);
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            agent_id: agentId,
            turn_id: turnId,
            answer: `${current.answer}${delta}`,
            isActive: true,
          },
        },
      };
    }),

  completeAgentWork: (agentId: string, turnId: string, messageId?: string) =>
    set((state) => {
      const current = state.agentWork[agentId];
      if (!current || current.turn_id !== turnId) return state;
      const numericMessageId = messageId ? Number(messageId) : NaN;
      const hasReasoning = current.reasoningContent.trim().length > 0;
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: { ...current, isActive: false },
        },
        completedAgentReasoning:
          hasReasoning && Number.isFinite(numericMessageId)
            ? { ...state.completedAgentReasoning, [numericMessageId]: current.reasoningContent }
            : state.completedAgentReasoning,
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
      const current = state.agentWork[agentId] ?? emptyWork(agentId, '');
      return {
        agentWork: {
          ...state.agentWork,
          [agentId]: {
            ...current,
            isActive: false,
            error: message,
          },
        },
      };
    }),

  setSessionTaskActive: (sessionId: string, taskType: SessionTaskType, active: boolean) =>
    set((state) => ({
      sessionTasks: {
        ...state.sessionTasks,
        [sessionId]: {
          ...state.sessionTasks[sessionId],
          [taskType]: active,
        },
      },
    })),
}));
