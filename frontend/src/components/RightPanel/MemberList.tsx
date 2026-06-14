import { useEffect, useState } from 'react';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';
import type { SessionMember } from '../../types';

export function MemberList() {
  const { currentSessionId, sessions, users, agents } = useAppState();
  const [members, setMembers] = useState<SessionMember[]>([]);
  const currentSession = sessions.find((session) => session.id === currentSessionId);

  useEffect(() => {
    if (!currentSessionId) {
      setMembers([]);
      return;
    }
    apiClient.getSessionMembers(currentSessionId)
      .then(setMembers)
      .catch((error) => console.error('Failed to load members:', error));
  }, [currentSessionId]);

  if (!currentSessionId) return <div className="p-4 text-center text-sm text-slate-500">请选择一个会话</div>;

  return (
    <div className="p-4">
      <h3 className="mb-3 text-sm font-semibold text-slate-700">
        {currentSession?.type === 'group' ? '群组成员 / Human-Agent Pair' : '当前 Agent'} ({members.length})
      </h3>
      <div className="space-y-2">
        {members.map((member) => {
          const userName = member.user_name ?? users.find((user) => user.id === member.user_id)?.name ?? member.user_id;
          const agentName = member.agent_name ?? agents.find((agent) => agent.id === member.agent_id)?.name ?? member.agent_id;
          return (
            <div key={`${member.user_id}-${member.agent_id}`} className="rounded-2xl border border-slate-100 bg-slate-50 p-3">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-2xl bg-slate-700 text-sm font-bold text-white">{userName.charAt(0)}</div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-semibold text-slate-900">{userName}</div>
                  <div className="truncate text-xs text-indigo-600">↳ {agentName}</div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
