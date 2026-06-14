import type { AgentWorkState } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';

interface AgentWorkStreamProps {
  agentId?: string;
  work?: AgentWorkState;
  compact?: boolean;
}

export function AgentWorkStream({ agentId, work, compact = false }: AgentWorkStreamProps) {
  const { agentWork, agents } = useAppState();
  const currentWork = work ?? (agentId ? agentWork[agentId] : undefined);
  const agent = agents.find((item) => item.id === currentWork?.agent_id || item.id === agentId);

  if (!currentWork) {
    return (
      <div className="p-4 text-center text-slate-500 text-sm">
        等待 Agent 工作...
      </div>
    );
  }

  return (
    <div className={compact ? 'space-y-3' : 'p-4 space-y-3'}>
      {!compact && (
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-700">Agent Work Stream</h3>
          {currentWork.isActive && <span className="text-xs text-emerald-600">工作中</span>}
        </div>
      )}

      {agent && compact && (
        <div className="text-xs font-semibold text-indigo-700">{agent.name}</div>
      )}

      <div className="rounded-xl border border-indigo-100 bg-indigo-50/70 p-3">
        <div className="mb-1 text-xs font-medium text-indigo-700">工作状态</div>
        <div className="text-sm text-slate-700 whitespace-pre-wrap">
          {currentWork.status || '正在思考...'}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="mb-1 text-xs font-medium text-slate-500">最终回复</div>
        <div className="text-sm text-slate-800 whitespace-pre-wrap">
          {currentWork.answer || (currentWork.isActive ? '正在生成...' : '暂无最终回复')}
        </div>
      </div>
    </div>
  );
}
