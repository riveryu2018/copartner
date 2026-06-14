// frontend/src/components/RightPanel/DiscussionOutcome.tsx

import { useState } from 'react';
import { useAppState } from '../../hooks';

export function DiscussionOutcome() {
  const { currentSessionId, sessions } = useAppState();
  const [outcome] = useState<string>('');

  const currentSession = sessions.find((s) => s.id === currentSessionId);
  const isGroupSession = currentSession?.type === 'group';

  const handleGenerateOutcome = () => {
    // TODO: Implement in task 25
    console.log('Generate outcome for session:', currentSessionId);
  };

  if (!currentSessionId) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        请选择一个会话
      </div>
    );
  }

  if (!isGroupSession) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        仅群组空间支持讨论结论
      </div>
    );
  }

  return (
    <div className="p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-700">讨论结论</h3>
        <button
          onClick={handleGenerateOutcome}
          className="px-3 py-1 text-xs bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
        >
          生成结论
        </button>
      </div>

      {outcome ? (
        <div className="bg-blue-50 border border-blue-200 rounded-md p-3">
          <div className="text-sm text-gray-800 whitespace-pre-wrap">
            {outcome}
          </div>
        </div>
      ) : (
        <div className="bg-gray-50 border border-gray-200 rounded-md p-3 text-center">
          <p className="text-sm text-gray-500">暂无结论</p>
          <p className="text-xs text-gray-400 mt-1">
            点击"生成结论"按钮，由 Agent 整理讨论内容
          </p>
        </div>
      )}
    </div>
  );
}
