import { MemberList } from './MemberList';
import { DiscussionOutcome } from './DiscussionOutcome';
import { AgentWorkStream } from '../Agent';
import { useAppState } from '../../hooks';
import { useEffect } from 'react';
import { apiClient } from '../../api';

interface RightPanelProps {
  onGenerateOutcome: () => void;
}

export function RightPanel({ onGenerateOutcome }: RightPanelProps) {
  const { currentUserId, currentSessionId, agents, workspaceFiles, setWorkspaceFiles } = useAppState();
  const currentAgent = agents.find((agent) => agent.user_id === currentUserId);

  useEffect(() => {
    if (!currentAgent) return;
    apiClient.getWorkspaceFiles(currentAgent.id)
      .then((files) => setWorkspaceFiles(currentAgent.id, files))
      .catch((error) => console.error('Failed to load workspace files:', error));
  }, [currentAgent, currentSessionId, setWorkspaceFiles]);

  return (
    <div className="flex h-full flex-col overflow-y-auto bg-white">
      <MemberList />
      <section className="border-t border-slate-200 p-4">
        <h3 className="mb-3 text-sm font-semibold text-slate-700">当前用户 Agent Workspace</h3>
        {currentAgent ? (
          <div className="space-y-2">
            <div className="rounded-2xl bg-slate-50 p-3 text-sm font-medium text-slate-800">{currentAgent.name}</div>
            <div className="space-y-1">
              {(workspaceFiles[currentAgent.id] ?? []).map((file) => (
                <div key={file} className="rounded-xl border border-slate-100 px-3 py-2 text-xs text-slate-600">{file}</div>
              ))}
              {(workspaceFiles[currentAgent.id] ?? []).length === 0 && <div className="text-sm text-slate-400">暂无文件</div>}
            </div>
          </div>
        ) : <div className="text-sm text-slate-400">请选择用户</div>}
      </section>
      <section className="border-t border-slate-200">
        <AgentWorkStream agentId={currentAgent?.id} />
      </section>
      <section className="border-t border-slate-200">
        <DiscussionOutcome onGenerateOutcome={onGenerateOutcome} />
      </section>
    </div>
  );
}
