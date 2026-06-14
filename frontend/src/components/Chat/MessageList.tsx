import { useEffect, useRef } from 'react';
import { Empty, Space, Typography } from 'antd';
import { MessageCard } from './MessageCard';
import { AgentWorkStream } from '../Agent';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

const { Text } = Typography;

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

  const activeWork = Object.values(agentWork).filter((work) => work.isActive);

  if (!currentSessionId) {
    return <CenteredEmpty description="请选择一个会话" />;
  }

  if (messages.length === 0 && activeWork.length === 0) {
    return <CenteredEmpty description="暂无消息，开始一次数字分身协作吧" />;
  }

  return (
    <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', padding: '24px 28px' }}>
      <Space direction="vertical" size={14} style={{ width: '100%', maxWidth: 920, margin: '0 auto' }}>
        {messages.map((message) => <MessageCard key={message.id} message={message} />)}
        {activeWork.map((work) => <AgentWorkStream key={`${work.agent_id}-${work.turn_id}`} work={work} compact />)}
        <div ref={messagesEndRef} />
      </Space>
    </div>
  );
}

function CenteredEmpty({ description }: { description: string }) {
  return (
    <div style={{ flex: 1, display: 'grid', placeItems: 'center', padding: 32 }}>
      <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={<Text type="secondary">{description}</Text>} />
    </div>
  );
}
