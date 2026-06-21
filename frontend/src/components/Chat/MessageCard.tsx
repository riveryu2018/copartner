import { Avatar, Card, Collapse, Space, Tag, Typography } from 'antd';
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
      <Card
        className={`panel-card message-card ${isSelf ? 'message-card-self' : ''}`}
        styles={{ body: { padding: 18 } }}
        style={{ borderColor: isHuman ? 'rgba(224,230,242,0.92)' : 'rgba(91,95,239,0.18)' }}
      >
        <Space align="start" size={14} style={{ width: isSelf ? 'auto' : '100%', flexDirection: isSelf ? 'row-reverse' : 'row' }}>
          <Avatar
            size={42}
            icon={isHuman ? <UserOutlined /> : <RobotOutlined />}
            style={{
              flex: '0 0 auto',
              background: isHuman ? (isSelf ? 'linear-gradient(135deg, #14B8A6, #5B5FEF)' : '#172033') : 'linear-gradient(135deg, #5B5FEF, #06B6D4)',
              boxShadow: isSelf || !isHuman ? '0 10px 24px rgba(91,95,239,0.22)' : 'none',
            }}
          />
          <div style={{ minWidth: 0, maxWidth: 620, flex: isSelf ? '0 1 auto' : 1, textAlign: isSelf ? 'right' : 'left' }}>
            <Space size={8} wrap style={{ marginBottom: 8, justifyContent: isSelf ? 'flex-end' : 'flex-start', width: '100%' }}>
              {isSelf ? (
                <>
                  <Tag color="cyan" style={{ marginInlineEnd: 0 }}>我</Tag>
                  <Text type="secondary" style={{ fontSize: 12 }}>{timestamp}</Text>
                  <Text strong style={{ color: '#172033' }}>{authorName}</Text>
                </>
              ) : (
                <>
                  <Text strong style={{ color: '#172033' }}>{authorName}</Text>
                  <Text type="secondary" style={{ fontSize: 12 }}>{timestamp}</Text>
                  <Tag color={isHuman ? 'default' : 'blue'} style={{ marginInlineEnd: 0 }}>
                    {isHuman ? 'Human' : 'Personal Agent'}
                  </Tag>
                </>
              )}
            </Space>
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
        </Space>
      </Card>
    </div>
  );
}
