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

interface AppState {
  // Bootstrap data
  users: User[];
  agents: Agent[];
  sessions: Session[];
  sessionMembers: Record<string, SessionMember[]>;
  defaultSessionId: string;

  // Current state
  currentUserId: string | null;
  currentSessionId: string | null;
  messages: Message[];

  // Actions
  setBootstrapData: (data: BootstrapData) => void;
  setCurrentUser: (userId: string | null) => void;
  setCurrentSession: (sessionId: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  addSession: (session: Session) => void;
}

export const useAppState = create<AppState>((set) => ({
  // Initial state
  users: [],
  agents: [],
  sessions: [],
  sessionMembers: {},
  defaultSessionId: '',
  currentUserId: null,
  currentSessionId: null,
  messages: [],

  // Actions
  setBootstrapData: (data: BootstrapData) =>
    set({
      users: data.users,
      agents: data.agents,
      sessions: data.sessions,
      sessionMembers: data.session_members,
      defaultSessionId: data.default_session_id,
    }),

  setCurrentUser: (userId: string | null) =>
    set({ currentUserId: userId }),

  setCurrentSession: (sessionId: string | null) =>
    set({ currentSessionId: sessionId, messages: [] }),

  setMessages: (messages: Message[]) =>
    set({ messages }),

  addMessage: (message: Message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  addSession: (session: Session) =>
    set((state) => ({
      sessions: [...state.sessions, session],
    })),
}));
