// frontend/src/components/Sidebar/SessionList.tsx

import { useAppState } from '../../hooks';

export function SessionList() {
  const { sessions, currentUserId, currentSessionId, setCurrentSession } = useAppState();

  const personalSessions = sessions.filter((s) => s.type === 'personal');
  const groupSessions = sessions.filter((s) => s.type === 'group');

  const handleSessionClick = (sessionId: string) => {
    setCurrentSession(sessionId);
  };

  if (!currentUserId) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        请先选择用户
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto">
      {/* Personal Sessions */}
      {personalSessions.length > 0 && (
        <div className="p-4">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
            个人空间
          </h3>
          <div className="space-y-1">
            {personalSessions.map((session) => (
              <button
                key={session.id}
                onClick={() => handleSessionClick(session.id)}
                className={`w-full text-left px-3 py-2 rounded-md transition-colors ${
                  currentSessionId === session.id
                    ? 'bg-blue-50 text-blue-700 font-medium'
                    : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <div className="text-sm">{session.name}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Group Sessions */}
      {groupSessions.length > 0 && (
        <div className="p-4">
          <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
            群组空间
          </h3>
          <div className="space-y-1">
            {groupSessions.map((session) => (
              <button
                key={session.id}
                onClick={() => handleSessionClick(session.id)}
                className={`w-full text-left px-3 py-2 rounded-md transition-colors ${
                  currentSessionId === session.id
                    ? 'bg-blue-50 text-blue-700 font-medium'
                    : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                <div className="text-sm">{session.name}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      {sessions.length === 0 && (
        <div className="p-4 text-center text-gray-500 text-sm">
          暂无会话
        </div>
      )}
    </div>
  );
}
