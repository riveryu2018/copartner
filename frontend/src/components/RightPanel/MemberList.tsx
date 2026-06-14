// frontend/src/components/RightPanel/MemberList.tsx

import { useEffect, useState } from 'react';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';
import type { SessionMember } from '../../types';

export function MemberList() {
  const { currentSessionId } = useAppState();
  const [members, setMembers] = useState<SessionMember[]>([]);

  useEffect(() => {
    if (!currentSessionId) {
      setMembers([]);
      return;
    }

    apiClient
      .getSessionMembers(currentSessionId)
      .then((data) => {
        setMembers(data);
      })
      .catch((error) => {
        console.error('Failed to load members:', error);
      });
  }, [currentSessionId]);

  if (!currentSessionId) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        请选择一个会话
      </div>
    );
  }

  if (members.length === 0) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        暂无成员
      </div>
    );
  }

  return (
    <div className="p-4">
      <h3 className="text-sm font-semibold text-gray-700 mb-3">
        成员 ({members.length})
      </h3>
      <div className="space-y-2">
        {members.map((member, index) => (
          <div
            key={index}
            className="flex items-center gap-3 p-2 rounded-md hover:bg-gray-50"
          >
            <div className="w-8 h-8 bg-gray-600 rounded-full flex items-center justify-center text-white text-xs font-medium">
              {member.user_name.charAt(0)}
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-sm font-medium text-gray-900 truncate">
                {member.user_name}
              </div>
              <div className="text-xs text-gray-500 truncate">
                Agent: {member.agent_name}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
