import { useEffect, useLayoutEffect, useRef } from 'react';
import { Empty, Space, Typography } from 'antd';
import { MessageCard } from './MessageCard';
import { AgentStreamingMessageCard } from './AgentStreamingMessageCard';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

const { Text } = Typography;
const NEAR_BOTTOM_PX = 120;

function isNearBottom(element: HTMLDivElement) {
  return element.scrollHeight - element.scrollTop - element.clientHeight < NEAR_BOTTOM_PX;
}

export function MessageList() {
  const { currentSessionId, messages, setMessages, agentWork } = useAppState();
  const scrollRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const shouldStickToBottomRef = useRef(true);
  const lastSessionRef = useRef<string | null>(null);

  useEffect(() => {
    if (!currentSessionId) {
      setMessages([]);
      return;
    }

    shouldStickToBottomRef.current = true;
    apiClient.getSessionMessages(currentSessionId)
      .then(setMessages)
      .catch((error) => console.error('Failed to load messages:', error));
  }, [currentSessionId, setMessages]);

  useLayoutEffect(() => {
    const sessionChanged = lastSessionRef.current !== currentSessionId;
    if (sessionChanged) {
      lastSessionRef.current = currentSessionId;
      shouldStickToBottomRef.current = true;
    }

    if (shouldStickToBottomRef.current) {
      messagesEndRef.current?.scrollIntoView({ behavior: sessionChanged ? 'auto' : 'smooth' });
    }
  }, [currentSessionId, messages, agentWork]);

  const handleScroll = () => {
    const element = scrollRef.current;
    if (!element) return;
    shouldStickToBottomRef.current = isNearBottom(element);
  };

  const activeWork = Object.values(agentWork).filter((work) => work.isActive);

  if (!currentSessionId) {
    return <CenteredEmpty description="请选择一个会话" />;
  }

  if (messages.length === 0 && activeWork.length === 0) {
    return <CenteredEmpty description="暂无消息，开始一次数字分身协作吧" />;
  }

  return (
    <div ref={scrollRef} onScroll={handleScroll} style={{ flex: 1, minHeight: 0, overflowY: 'auto', padding: '24px 28px' }}>
      <Space direction="vertical" size={14} style={{ width: '100%', maxWidth: 920, margin: '0 auto' }}>
        {messages.map((message) => <MessageCard key={message.id} message={message} />)}
        {activeWork.map((work) => <AgentStreamingMessageCard key={`${work.agent_id}-${work.turn_id}`} work={work} />)}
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
