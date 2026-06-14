import { useEffect } from 'react';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

interface DiscussionOutcomeProps {
  onGenerateOutcome: () => void;
}

export function DiscussionOutcome({ onGenerateOutcome }: DiscussionOutcomeProps) {
  const { currentSessionId, sessions, discussionOutcomes, setDiscussionOutcome } = useAppState();
  const currentSession = sessions.find((s) => s.id === currentSessionId);
  const isGroupSession = currentSession?.type === 'group';
  const outcome = currentSessionId ? discussionOutcomes[currentSessionId] : '';

  useEffect(() => {
    if (!currentSessionId || !isGroupSession) return;
    apiClient.getDiscussionOutcome(currentSessionId)
      .then((data) => {
        if (data?.content) setDiscussionOutcome(currentSessionId, data.content);
      })
      .catch((error) => console.error('Failed to load discussion outcome:', error));
  }, [currentSessionId, isGroupSession, setDiscussionOutcome]);

  if (!currentSessionId) return <div className="p-4 text-center text-sm text-slate-500">请选择一个会话</div>;
  if (!isGroupSession) return <div className="p-4 text-center text-sm text-slate-500">仅群组空间支持讨论结论</div>;

  return (
    <div className="p-4">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-700">Discussion Outcome</h3>
        <button
          type="button"
          onClick={onGenerateOutcome}
          className="rounded-full bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-indigo-700"
        >
          整理结论
        </button>
      </div>
      {outcome ? (
        <div className="rounded-2xl border border-indigo-100 bg-indigo-50/70 p-3 text-sm leading-6 text-slate-800 whitespace-pre-wrap">{outcome}</div>
      ) : (
        <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-center text-sm text-slate-500">暂无结论</div>
      )}
    </div>
  );
}
