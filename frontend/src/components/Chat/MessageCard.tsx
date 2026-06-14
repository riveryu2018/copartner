// frontend/src/components/Chat/MessageCard.tsx

import type { Message } from '../../types';
import { useAppState } from '../../hooks';

interface MessageCardProps {
  message: Message;
}

export function MessageCard({ message }: MessageCardProps) {
  const { users, agents } = useAppState();

  const isHuman = message.author_type === 'human';
  const author = isHuman
    ? users.find((u) => u.id === message.author_id)
    : agents.find((a) => a.id === message.author_id);

  const authorName = author ? (isHuman ? (author as any).name : (author as any).name) : '未知';
  const timestamp = new Date(message.created).toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  });

  return (
    <div className={`flex gap-3 p-4 ${isHuman ? 'bg-white' : 'bg-blue-50'}`}>
      {/* Avatar */}
      <div className="flex-shrink-0">
        <div
          className={`w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-medium ${
            isHuman ? 'bg-gray-600' : 'bg-blue-600'
          }`}
        >
          {authorName.charAt(0)}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-baseline gap-2 mb-1">
          <span className="font-semibold text-gray-900 text-sm">{authorName}</span>
          <span className="text-xs text-gray-500">{timestamp}</span>
          {!isHuman && (
            <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded">
              Agent
            </span>
          )}
        </div>
        <div className="text-gray-800 text-sm whitespace-pre-wrap break-words">
          {message.content}
        </div>
      </div>
    </div>
  );
}
