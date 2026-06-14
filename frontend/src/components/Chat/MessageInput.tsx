import { useMemo, useState } from 'react';
import { useAppState } from '../../hooks';

interface MessageInputProps {
  onSendMessage: (content: string) => void;
  onMentionAgent: (agentId: string, content: string) => void;
  disabled?: boolean;
}

export function MessageInput({ onSendMessage, onMentionAgent, disabled }: MessageInputProps) {
  const [input, setInput] = useState('');
  const { currentUserId, currentSessionId, sessions, agents } = useAppState();
  const currentSession = sessions.find((s) => s.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  const mentionTarget = useMemo(() => {
    if (!isGroup) return null;
    const trimmed = input.trim();
    const target = agents.find((agent) => trimmed.startsWith(`@${agent.name}`));
    if (target) return target;
    if (trimmed.startsWith('@我的 Agent') && currentUserId) {
      return agents.find((agent) => agent.user_id === currentUserId) ?? null;
    }
    return null;
  }, [agents, currentUserId, input, isGroup]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const content = input.trim();
    if (!content || !currentUserId || !currentSessionId || disabled) return;

    if (mentionTarget) {
      onMentionAgent(mentionTarget.id, content);
    } else {
      onSendMessage(content);
    }
    setInput('');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const isDisabled = disabled || !currentUserId || !currentSessionId;
  const placeholder = isDisabled
    ? '请先选择用户和会话'
    : isGroup
      ? '输入群聊消息，或 @张三的 Agent / @李四的 Agent / @王五的 Agent / @我的 Agent'
      : '输入消息，与你的 Personal Agent 对话';

  return (
    <form onSubmit={handleSubmit} className="border-t border-slate-200 bg-white p-4">
      <div className="flex gap-3">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={isDisabled}
          rows={3}
          className="flex-1 resize-none rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-800 shadow-inner outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-100 disabled:bg-slate-100 disabled:text-slate-400"
        />
        <button
          type="submit"
          disabled={isDisabled || !input.trim()}
          className="self-end rounded-2xl bg-slate-950 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          {mentionTarget ? `@ ${mentionTarget.name}` : '发送'}
        </button>
      </div>
    </form>
  );
}
