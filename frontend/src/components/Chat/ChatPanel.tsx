import { Button, Space, Tag, Typography } from 'antd';
import { BranchesOutlined, CommentOutlined, ThunderboltOutlined } from '@ant-design/icons';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { useAppState } from '../../hooks';

interface ChatPanelProps {
  onSendMessage: (content: string) => void;
  onMentionAgent: (agentId: string, content: string) => void;
  onAskAgents: () => void;
}

const { Text, Title } = Typography;

export function ChatPanel({ onSendMessage, onMentionAgent, onAskAgents }: ChatPanelProps) {
  const { currentSessionId, sessions } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
      <header style={{ padding: '24px 28px 18px', borderBottom: '1px solid rgba(220,226,240,0.88)', background: 'rgba(255,255,255,0.54)' }}>
        <Space align="center" style={{ width: '100%', justifyContent: 'space-between' }}>
          <Space size={14}>
            <div className="gradient-brand" style={{ width: 46, height: 46, borderRadius: 18, display: 'grid', placeItems: 'center', color: '#fff', fontSize: 20 }}>
              {isGroup ? <BranchesOutlined /> : <CommentOutlined />}
            </div>
            <div>
              <Space size={8} align="center">
                <Title level={3} style={{ margin: 0, letterSpacing: -0.6 }}>{currentSession?.name ?? '选择会话'}</Title>
                {currentSession && <Tag color={isGroup ? 'cyan' : 'geekblue'}>{isGroup ? '群组空间' : '个人空间'}</Tag>}
              </Space>
              <Text type="secondary">
                {isGroup ? '多个 Personal Agent 以数字分身身份直接参与讨论' : '与你自己的 Personal Agent 一对一协作'}
              </Text>
            </div>
          </Space>
          {isGroup && (
            <Button type="primary" size="large" icon={<ThunderboltOutlined />} onClick={onAskAgents}>
              让 Agent 参与讨论
            </Button>
          )}
        </Space>
      </header>

      <MessageList />
      <MessageInput onSendMessage={onSendMessage} onMentionAgent={onMentionAgent} />
    </div>
  );
}
