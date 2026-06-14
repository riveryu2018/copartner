import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { useAppState } from '../../hooks';

interface ChatPanelProps {
  onSendMessage: (content: string) => void;
  onMentionAgent: (agentId: string, content: string) => void;
  onAskAgents: () => void;
}

export function ChatPanel({ onSendMessage, onMentionAgent, onAskAgents }: ChatPanelProps) {
  const { currentSessionId, sessions } = useAppState();
  const currentSession = sessions.find((s) => s.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  return (
    <div className="flex h-full flex-col bg-slate-50">
      {currentSession && (
        <div className="border-b border-slate-200 bg-white/90 px-6 py-4 backdrop-blur">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-slate-950">{currentSession.name}</h2>
              <p className="text-sm text-slate-500">{isGroup ? '群组空间 · 多个 Personal Agent 直接参与' : '个人空间 · 与自己的 Agent 一对一协作'}</p>
            </div>
            {isGroup && (
              <button
                type="button"
                onClick={onAskAgents}
                className="rounded-full bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700"
              >
                让 Agent 参与讨论
              </button>
            )}
          </div>
        </div>
      )}
      <MessageList />
      <MessageInput onSendMessage={onSendMessage} onMentionAgent={onMentionAgent} />
    </div>
  );
}
