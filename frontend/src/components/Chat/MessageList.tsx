import { useEffect, useRef } from 'react';
import { MessageCard } from './MessageCard';
import { AgentWorkStream } from '../Agent';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

export function MessageList() {
  const { currentSessionId, messages, setMessages, agentWork } = useAppState();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!currentSessionId) {
      setMessages([]);
      return;
    }

    apiClient.getSessionMessages(currentSessionId)
      .then(setMessages)
      .catch((error) => console.error('Failed to load messages:', error));
  }, [currentSessionId, setMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, agentWork]);

  if (!currentSessionId) {
    return <div className="flex flex-1 items-center justify-center text-slate-500">请选择一个会话</div>;
  }

  const activeWork = Object.values(agentWork).filter((work) => work.isActive);

  if (messages.length === 0 && activeWork.length === 0) {
    return <div className="flex flex-1 items-center justify-center text-slate-500">暂无消息，开始对话吧</div>;
  }

  return (
    <div className="flex-1 overflow-y-auto px-6 py-5">
      <div className="mx-auto max-w-4xl space-y-4">
        {messages.map((message) => <MessageCard key={message.id} message={message} />)}
        {activeWork.map((work) => (
          <div key={`${work.agent_id}-${work.turn_id}`} className="rounded-3xl border border-indigo-100 bg-white p-4 shadow-sm">
            <AgentWorkStream work={work} compact />
          </div>
        ))}
      </div>
      <div ref={messagesEndRef} />
    </div>
  );
}
