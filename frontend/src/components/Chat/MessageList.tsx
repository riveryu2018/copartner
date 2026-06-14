// frontend/src/components/Chat/MessageList.tsx

import { useEffect, useRef } from 'react';
import { MessageCard } from './MessageCard';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

export function MessageList() {
  const { currentSessionId, messages, setMessages } = useAppState();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load messages when session changes
  useEffect(() => {
    if (!currentSessionId) {
      setMessages([]);
      return;
    }

    apiClient
      .getSessionMessages(currentSessionId)
      .then((data) => {
        setMessages(data);
      })
      .catch((error) => {
        console.error('Failed to load messages:', error);
      });
  }, [currentSessionId, setMessages]);

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  if (!currentSessionId) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        请选择一个会话
      </div>
    );
  }

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        暂无消息，开始对话吧
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="divide-y divide-gray-200">
        {messages.map((message) => (
          <MessageCard key={message.id} message={message} />
        ))}
      </div>
      <div ref={messagesEndRef} />
    </div>
  );
}
