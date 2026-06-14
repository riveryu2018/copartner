// frontend/src/api/client.ts

import type {
  BootstrapData,
  Session,
  SessionDetail,
  Message,
  SessionMember,
  CreateSessionRequest,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options?: RequestInit
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;

    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`);
    }

    return response.json();
  }

  // ========== Bootstrap API ==========

  async getBootstrap(): Promise<BootstrapData> {
    return this.request<BootstrapData>('/api/bootstrap');
  }

  // ========== Sessions API ==========

  async listSessions(params?: {
    user_id?: string;
    type?: 'personal' | 'group';
  }): Promise<Session[]> {
    const searchParams = new URLSearchParams();
    if (params?.user_id) searchParams.set('user_id', params.user_id);
    if (params?.type) searchParams.set('type', params.type);

    const query = searchParams.toString();
    return this.request<Session[]>(`/api/sessions${query ? `?${query}` : ''}`);
  }

  async getSession(sessionId: string): Promise<SessionDetail> {
    return this.request<SessionDetail>(`/api/sessions/${sessionId}`);
  }

  async getSessionMessages(
    sessionId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<Message[]> {
    const searchParams = new URLSearchParams();
    if (params?.limit) searchParams.set('limit', String(params.limit));
    if (params?.offset) searchParams.set('offset', String(params.offset));

    const query = searchParams.toString();
    return this.request<Message[]>(
      `/api/sessions/${sessionId}/messages${query ? `?${query}` : ''}`
    );
  }

  async getSessionMembers(sessionId: string): Promise<SessionMember[]> {
    return this.request<SessionMember[]>(`/api/sessions/${sessionId}/members`);
  }

  async createSession(data: CreateSessionRequest): Promise<Session> {
    return this.request<Session>('/api/sessions', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }
}

export const apiClient = new ApiClient();
export default apiClient;
