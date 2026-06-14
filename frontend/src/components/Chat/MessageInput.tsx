import { useMemo, useRef, useState } from 'react';
import { Button, Card, Input, List, Space, Tag, Typography } from 'antd';
import { SendOutlined, AimOutlined, RobotOutlined } from '@ant-design/icons';
import type { Agent } from '../../types';
import { useAppState } from '../../hooks';
import { findMentionTarget } from './mentionTarget';

interface MessageInputProps {
  onSendMessage: (content: string) => void;
  onMentionAgent: (agentId: string, content: string) => void;
  disabled?: boolean;
}

interface MentionOption {
  value: string;
  agent: Agent;
  alias?: boolean;
}

const { TextArea } = Input;
const { Text } = Typography;

function currentMentionToken(value: string, cursor: number) {
  const beforeCursor = value.slice(0, cursor);
  const atIndex = beforeCursor.lastIndexOf('@');
  if (atIndex < 0) return null;

  const textBeforeAt = beforeCursor.slice(0, atIndex);
  if (textBeforeAt && !/\s$/.test(textBeforeAt)) return null;

  const query = beforeCursor.slice(atIndex + 1);
  if (/\s/.test(query)) return null;

  return { start: atIndex, end: cursor, query };
}

export function MessageInput({ onSendMessage, onMentionAgent, disabled }: MessageInputProps) {
  const [input, setInput] = useState('');
  const [activeMentionToken, setActiveMentionToken] = useState<ReturnType<typeof currentMentionToken>>(null);
  const textAreaRef = useRef<HTMLTextAreaElement | null>(null);
  const { currentUserId, currentSessionId, sessions, agents, users } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  const mentionTarget = useMemo(
    () => findMentionTarget(input, agents, currentUserId, Boolean(isGroup)),
    [agents, currentUserId, input, isGroup],
  );

  const mentionToken = isGroup ? activeMentionToken : null;

  const mentionOptions = useMemo<MentionOption[]>(() => {
    if (!isGroup || !mentionToken) return [];
    const query = mentionToken.query.trim().toLowerCase();
    const currentAgent = currentUserId ? agents.find((agent) => agent.user_id === currentUserId) : null;
    const options: MentionOption[] = agents.map((agent) => ({ value: agent.name, agent }));
    const withAlias = currentAgent ? [{ value: '我的 Agent', agent: currentAgent, alias: true }, ...options] : options;
    if (!query) return withAlias;
    return withAlias.filter((option) => option.value.toLowerCase().includes(query) || option.agent.name.toLowerCase().includes(query));
  }, [agents, currentUserId, isGroup, mentionToken]);

  const updateCursor = (target: HTMLTextAreaElement, nextValue = target.value) => {
    const rawCursor = target.selectionStart ?? nextValue.length;
    const nextCursor = rawCursor > 0 || nextValue.length === 0 ? rawCursor : nextValue.length;
    setActiveMentionToken(currentMentionToken(nextValue, nextCursor));
    textAreaRef.current = target;
  };

  const selectMention = (option: MentionOption) => {
    if (!mentionToken) return;
    const nextValue = `${input.slice(0, mentionToken.start)}@${option.value} ${input.slice(mentionToken.end)}`;
    const nextCursor = mentionToken.start + option.value.length + 2;
    setInput(nextValue);
    setActiveMentionToken(null);
    requestAnimationFrame(() => {
      const target = textAreaRef.current;
      target?.focus();
      target?.setSelectionRange(nextCursor, nextCursor);
    });
  };

  const handleSubmit = () => {
    const content = input.trim();
    if (!content || !currentUserId || !currentSessionId || disabled) return;

    if (mentionTarget) {
      onMentionAgent(mentionTarget.id, content);
    } else {
      onSendMessage(content);
    }
    setInput('');
    setActiveMentionToken(null);
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && mentionOptions.length > 0) {
      event.preventDefault();
      selectMention(mentionOptions[0]);
      return;
    }

    if (event.key === 'Escape' && mentionOptions.length > 0) {
      setActiveMentionToken(null);
      return;
    }

    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSubmit();
    }
  };

  const isDisabled = disabled || !currentUserId || !currentSessionId;
  const placeholder = isDisabled
    ? '请先选择用户和会话'
    : isGroup
      ? '输入群聊消息，键入 @ 选择要唤起的 Agent'
      : '输入消息，与你的 Personal Agent 对话';

  const mentionPicker = (
    <List
      className="chat-mention-list"
      size="small"
      dataSource={mentionOptions}
      locale={{ emptyText: '没有可 @ 的 Agent' }}
      renderItem={(option) => {
        const owner = users.find((user) => user.id === option.agent.user_id);
        return (
          <List.Item className="chat-mention-option" onMouseDown={(event) => event.preventDefault()} onClick={() => selectMention(option)}>
            <Space size={10}>
              <span className="chat-mention-avatar"><RobotOutlined /></span>
              <span>
                <Text strong>{option.value}</Text>
                <br />
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {option.alias ? option.agent.name : owner ? `${owner.name} 的数字分身` : 'Personal Agent'}
                </Text>
              </span>
            </Space>
          </List.Item>
        );
      }}
    />
  );

  return (
    <div style={{ padding: '16px 28px 24px', borderTop: '1px solid rgba(220,226,240,0.88)', background: 'rgba(255,255,255,0.62)' }}>
      <Card className="panel-card" styles={{ body: { padding: 12 } }}>
        <Space direction="vertical" size={10} style={{ width: '100%' }}>
          <div className="chat-input-wrap">
            {mentionToken && <div className="chat-mention-inline">{mentionPicker}</div>}
            <TextArea
              value={input}
              onChange={(event) => {
                setInput(event.target.value);
                updateCursor(event.target, event.target.value);
              }}
              onInput={(event) => updateCursor(event.currentTarget)}
              onClick={(event) => updateCursor(event.currentTarget)}
              onFocus={(event) => updateCursor(event.currentTarget)}
              onKeyUp={(event) => updateCursor(event.currentTarget)}
              onSelect={(event) => updateCursor(event.currentTarget)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={isDisabled}
              autoSize={{ minRows: 3, maxRows: 6 }}
              variant="borderless"
              style={{ resize: 'none', fontSize: 14, lineHeight: 1.7 }}
              ref={(node) => {
                textAreaRef.current = node?.resizableTextArea?.textArea ?? null;
              }}
            />
          </div>
          <Space style={{ width: '100%', justifyContent: 'space-between' }}>
            <Space size={8} wrap>
              {isGroup && <Tag icon={<AimOutlined />} color={mentionTarget ? 'blue' : 'default'}>{mentionTarget ? `将唤起 ${mentionTarget.name}` : '键入 @ 选择 Agent'}</Tag>}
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
