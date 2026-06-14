import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Button, Empty, Space, Typography } from 'antd';
import { ArrowDownOutlined } from '@ant-design/icons';
import { MessageCard } from './MessageCard';
import { AgentStreamingMessageCard } from './AgentStreamingMessageCard';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

const { Text } = Typography;
const NEAR_BOTTOM_PX = 120;
const RESTORE_STICKY_PX = 8;

export function MessageList() {
  const { currentSessionId, messages, setMessages, agentWork } = useAppState();
  const scrollRef = useRef<HTMLDivElement>(null);
  const shouldStickToBottomRef = useRef(true);
  const userDetachedRef = useRef(false);
  const lastSessionRef = useRef<string | null>(null);
  const [hasNewActivity, setHasNewActivity] = useState(false);
  const activeWork = Object.values(agentWork).filter((work) => work.isActive);
  const activityToken = useMemo(
    () => [
      messages.length,
      activeWork.map((work) => `${work.agent_id}:${work.turn_id}:${work.reasoningContent.length}:${work.answer.length}`).join('|'),
    ].join('::'),
    [activeWork, messages.length],
  );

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
    const element = scrollRef.current;
    if (!element) return;

    const sessionChanged = lastSessionRef.current !== currentSessionId;
    if (sessionChanged) {
      lastSessionRef.current = currentSessionId;
      shouldStickToBottomRef.current = true;
      userDetachedRef.current = false;
      setHasNewActivity(false);
    }

    if (shouldStickToBottomRef.current) {
      element.scrollTop = element.scrollHeight;
      setHasNewActivity(false);
    } else if (!sessionChanged) {
      setHasNewActivity(true);
    }
  }, [activityToken, currentSessionId]);

  const handleScroll = () => {
    const element = scrollRef.current;
    if (!element) return;
    const bottomDistance = element.scrollHeight - element.scrollTop - element.clientHeight;
    const atBottom = bottomDistance < RESTORE_STICKY_PX;
    if (atBottom) {
      userDetachedRef.current = false;
      shouldStickToBottomRef.current = true;
      setHasNewActivity(false);
      return;
    }

    if (userDetachedRef.current) {
      shouldStickToBottomRef.current = false;
      return;
    }

    shouldStickToBottomRef.current = bottomDistance < NEAR_BOTTOM_PX;
  };

  const handleWheel = (event: React.WheelEvent<HTMLDivElement>) => {
    if (event.deltaY < 0) {
      userDetachedRef.current = true;
      shouldStickToBottomRef.current = false;
    }
  };

  const scrollToBottom = () => {
    const element = scrollRef.current;
    if (!element) return;
    userDetachedRef.current = false;
    shouldStickToBottomRef.current = true;
    element.scrollTop = element.scrollHeight;
    setHasNewActivity(false);
  };

  if (!currentSessionId) {
    return <CenteredEmpty description="请选择一个会话" />;
  }

  if (messages.length === 0 && activeWork.length === 0) {
    return <CenteredEmpty description="暂无消息，开始一次数字分身协作吧" />;
  }

  return (
    <div className="message-list-shell">
      <div ref={scrollRef} onScroll={handleScroll} onWheel={handleWheel} className="message-list-scroll">
        <Space direction="vertical" size={14} style={{ width: '100%', maxWidth: 920, margin: '0 auto' }}>
          {messages.map((message) => <MessageCard key={message.id} message={message} />)}
          {activeWork.map((work) => <AgentStreamingMessageCard key={`${work.agent_id}-${work.turn_id}`} work={work} />)}
        </Space>
      </div>
      {hasNewActivity && (
        <Button type="primary" shape="round" icon={<ArrowDownOutlined />} className="message-list-jump" onClick={scrollToBottom}>
          查看新回复
        </Button>
      )}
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
