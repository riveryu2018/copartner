import { useMemo, useState } from 'react';
import { Button, Card, Input, Space, Tag, Typography } from 'antd';
import { SendOutlined, AimOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';

interface MessageInputProps {
  onSendMessage: (content: string) => void;
  onMentionAgent: (agentId: string, content: string) => void;
  disabled?: boolean;
}

const { TextArea } = Input;
const { Text } = Typography;

export function MessageInput({ onSendMessage, onMentionAgent, disabled }: MessageInputProps) {
  const [input, setInput] = useState('');
  const { currentUserId, currentSessionId, sessions, agents } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  const mentionTarget = useMemo(() => {
    if (!isGroup) return null;
    const trimmed = input.trim();
    const target = agents.find((agent) => trimmed.startsWith(`@${agent.name}`));
    if (target) return target;
    if (trimmed.startsWith('@我的 Agent') && currentUserId) {
      return agents.find((agent) => agent.user_id === currentUserId) ?? null;
    }
    return null;
  }, [agents, currentUserId, input, isGroup]);

  const handleSubmit = () => {
    const content = input.trim();
    if (!content || !currentUserId || !currentSessionId || disabled) return;

    if (mentionTarget) {
      onMentionAgent(mentionTarget.id, content);
    } else {
      onSendMessage(content);
    }
    setInput('');
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSubmit();
    }
  };

  const isDisabled = disabled || !currentUserId || !currentSessionId;
  const placeholder = isDisabled
    ? '请先选择用户和会话'
    : isGroup
      ? '输入群聊消息，或 @张三的 Agent / @李四的 Agent / @王五的 Agent / @我的 Agent'
      : '输入消息，与你的 Personal Agent 对话';

  return (
    <div style={{ padding: '16px 28px 24px', borderTop: '1px solid rgba(220,226,240,0.88)', background: 'rgba(255,255,255,0.62)' }}>
      <Card className="panel-card" styles={{ body: { padding: 12 } }}>
        <Space direction="vertical" size={10} style={{ width: '100%' }}>
          <TextArea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            disabled={isDisabled}
            autoSize={{ minRows: 3, maxRows: 6 }}
            variant="borderless"
            style={{ resize: 'none', fontSize: 14, lineHeight: 1.7 }}
          />
          <Space style={{ width: '100%', justifyContent: 'space-between' }}>
            <Space size={8} wrap>
              {isGroup && <Tag icon={<AimOutlined />} color={mentionTarget ? 'blue' : 'default'}>{mentionTarget ? `将唤起 ${mentionTarget.name}` : '支持 @ Agent'}</Tag>}
              <Text type="secondary" style={{ fontSize: 12 }}>Enter 发送 · Shift + Enter 换行</Text>
            </Space>
            <Button type="primary" icon={<SendOutlined />} disabled={isDisabled || !input.trim()} onClick={handleSubmit}>
              {mentionTarget ? `@ ${mentionTarget.name}` : '发送'}
            </Button>
          </Space>
        </Space>
      </Card>
    </div>
  );
}
