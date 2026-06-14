import { Avatar, Card, Space, Tag, Typography } from 'antd';
import { RobotOutlined, UserOutlined } from '@ant-design/icons';
import type { Message } from '../../types';
import { useAppState } from '../../hooks';

interface MessageCardProps {
  message: Message;
}

const { Text } = Typography;

export function MessageCard({ message }: MessageCardProps) {
  const { users, agents } = useAppState();
  const isHuman = message.author_type === 'human';
  const author = isHuman
    ? users.find((user) => user.id === message.author_id)
    : agents.find((agent) => agent.id === message.author_id);
  const authorName = author?.name ?? '未知成员';
  const timestamp = new Date(message.created).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });

  return (
    <Card
      className="panel-card"
      styles={{ body: { padding: 18 } }}
      style={{ borderColor: isHuman ? 'rgba(224,230,242,0.92)' : 'rgba(91,95,239,0.18)' }}
    >
      <Space align="start" size={14} style={{ width: '100%' }}>
        <Avatar
          size={42}
          icon={isHuman ? <UserOutlined /> : <RobotOutlined />}
          style={{
            flex: '0 0 auto',
            background: isHuman ? '#172033' : 'linear-gradient(135deg, #5B5FEF, #06B6D4)',
            boxShadow: isHuman ? 'none' : '0 10px 24px rgba(91,95,239,0.24)',
          }}
        />
        <div style={{ minWidth: 0, flex: 1 }}>
          <Space size={8} wrap style={{ marginBottom: 8 }}>
            <Text strong style={{ color: '#172033' }}>{authorName}</Text>
            <Text type="secondary" style={{ fontSize: 12 }}>{timestamp}</Text>
            <Tag color={isHuman ? 'default' : 'blue'} style={{ marginInlineEnd: 0 }}>
              {isHuman ? 'Human' : 'Personal Agent'}
            </Tag>
          </Space>
          <div style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', color: '#2B354E', lineHeight: 1.75, fontSize: 14 }}>
            {message.content}
          </div>
        </div>
      </Space>
    </Card>
  );
}
