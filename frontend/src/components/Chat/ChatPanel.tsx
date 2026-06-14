// frontend/src/components/Chat/ChatPanel.tsx

import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { useAppState } from '../../hooks';

interface ChatPanelProps {
  onSendMessage: (content: string) => void;
}

export function ChatPanel({ onSendMessage }: ChatPanelProps) {
  const { currentSessionId, sessions } = useAppState();

  const currentSession = sessions.find((s) => s.id === currentSessionId);

  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* Header */}
      {currentSession && (
        <div className="px-6 py-4 bg-white border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">
            {currentSession.name}
          </h2>
          <p className="text-sm text-gray-500">
            {currentSession.type === 'personal' ? '个人空间' : '群组空间'}
          </p>
        </div>
      )}

      {/* Messages */}
      <MessageList />

      {/* Input */}
      <MessageInput onSendMessage={onSendMessage} />
    </div>
  );
}
