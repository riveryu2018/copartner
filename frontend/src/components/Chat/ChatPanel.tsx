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

const { Text } = Typography;

export function ChatPanel({ onSendMessage, onMentionAgent, onAskAgents }: ChatPanelProps) {
  const { currentSessionId, sessions, sessionTasks } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';
  const isAskAgentsActive = Boolean(currentSessionId && sessionTasks[currentSessionId]?.ask_agents);

  return (
    <div className="chat-panel">
      <header className="chat-header">
        <Space align="center" style={{ width: '100%', justifyContent: 'space-between' }}>
          <Space size={10} align="center">
            <div className="chat-header-icon">
              {isGroup ? <BranchesOutlined /> : <CommentOutlined />}
            </div>
            <div>
              <Space size={8} align="center">
                <Text strong className="chat-header-title">{currentSession?.name ?? '选择会话'}</Text>
                {currentSession && <Tag color={isGroup ? 'cyan' : 'geekblue'}>{isGroup ? '群组空间' : '个人空间'}</Tag>}
              </Space>
              <div>
                <Text type="secondary" className="chat-header-subtitle">
                  {isGroup ? '多个 Personal Agent 以数字分身身份直接参与讨论' : '与你自己的 Personal Agent 一对一协作'}
                </Text>
              </div>
            </div>
          </Space>
          {isGroup && (
            <Button type="primary" icon={<ThunderboltOutlined />} disabled={isAskAgentsActive} onClick={onAskAgents}>
              {isAskAgentsActive ? 'Agent 讨论中…' : '让 Agent 参与讨论'}
            </Button>
          )}
        </Space>
      </header>

      <MessageList />
      <MessageInput onSendMessage={onSendMessage} onMentionAgent={onMentionAgent} />
    </div>
  );
}
