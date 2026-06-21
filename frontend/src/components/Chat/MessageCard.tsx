import { Avatar, Collapse, Space, Tag, Typography } from 'antd';
import { RobotOutlined, UserOutlined } from '@ant-design/icons';
import type { Message } from '../../types';
import { useAppState } from '../../hooks';
import { ExpandableMarkdown, MarkdownContent } from '../Markdown';

interface MessageCardProps {
  message: Message;
}

const { Text } = Typography;

export function MessageCard({ message }: MessageCardProps) {
  const { users, agents, sessions, currentUserId, currentSessionId, completedAgentReasoning } = useAppState();
  const isHuman = message.author_type === 'human';
  const isSelf = isHuman && message.author_id === currentUserId;
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';
  const author = isHuman
    ? users.find((user) => user.id === message.author_id)
    : agents.find((agent) => agent.id === message.author_id);
  const authorName = author?.name ?? '未知成员';
  const timestamp = new Date(message.created).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
  const reasoningContent = !isHuman ? completedAgentReasoning[message.id] : undefined;
  const hasReasoning = Boolean(reasoningContent?.trim());

  return (
    <div className={`message-row ${isSelf ? 'message-row-self' : ''}`}>
      {!isSelf && (
        <Avatar
          size={34}
          icon={isHuman ? <UserOutlined /> : <RobotOutlined />}
          className="message-avatar"
          style={{
            background: isHuman ? '#172033' : 'linear-gradient(135deg, #5B5FEF, #06B6D4)',
            boxShadow: !isHuman ? '0 8px 18px rgba(91,95,239,0.20)' : 'none',
          }}
        />
      )}
      <div className={`message-stack ${isSelf ? 'message-stack-self' : ''}`}>
        <Space size={8} wrap className="message-meta">
          {isSelf ? (
            <>
              <Tag color="cyan" style={{ marginInlineEnd: 0 }}>我</Tag>
              <Text type="secondary">{timestamp}</Text>
              <Text strong>{authorName}</Text>
            </>
          ) : (
            <>
              <Text strong>{authorName}</Text>
              <Text type="secondary">{timestamp}</Text>
              <Tag color={isHuman ? 'default' : 'blue'} style={{ marginInlineEnd: 0 }}>
                {isHuman ? 'Human' : 'Personal Agent'}
              </Tag>
            </>
          )}
        </Space>
        <div className={`message-bubble ${isSelf ? 'message-bubble-self' : ''} ${!isHuman ? 'message-bubble-agent' : ''}`}>
          {hasReasoning && (
            <Collapse
              ghost
              size="small"
              className="agent-reasoning-collapse"
              defaultActiveKey={[]}
              items={[{
                key: 'reasoning',
                label: <Text type="secondary">已思考</Text>,
                children: <Typography.Paragraph className="agent-reasoning-inline-text">{reasoningContent}</Typography.Paragraph>,
              }]}
            />
          )}
          {!isHuman && isGroup ? (
            <ExpandableMarkdown content={message.content} />
          ) : (
            <MarkdownContent content={message.content} />
          )}
        </div>
      </div>
    </div>
  );
}
