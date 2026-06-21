import { Avatar, Collapse, Space, Tag, Typography } from 'antd';
import { RobotOutlined } from '@ant-design/icons';
import type { AgentWorkState } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';
import { ExpandableMarkdown, MarkdownContent } from '../Markdown';

interface AgentStreamingMessageCardProps {
  work: AgentWorkState;
}

const { Paragraph, Text } = Typography;

export function AgentStreamingMessageCard({ work }: AgentStreamingMessageCardProps) {
  const { agents } = useAppState();
  const agent = agents.find((item) => item.id === work.agent_id);
  const hasReasoning = work.reasoningContent.trim().length > 0;
  const hasAnswer = work.answer.trim().length > 0;
  const defaultReasoningOpen = hasReasoning && !hasAnswer && work.isActive;

  return (
    <div className="message-row">
      <Avatar
        size={34}
        icon={<RobotOutlined />}
        className="message-avatar"
        style={{
          background: 'linear-gradient(135deg, #5B5FEF, #06B6D4)',
          boxShadow: '0 8px 18px rgba(91,95,239,0.20)',
        }}
      />
      <div className="message-stack">
        <Space size={8} wrap className="message-meta">
          <Text strong>{agent?.name ?? 'Personal Agent'}</Text>
          <Tag color="blue" style={{ marginInlineEnd: 0 }}>Personal Agent</Tag>
          {work.isActive && <Tag color="processing" style={{ marginInlineEnd: 0 }}>生成中</Tag>}
        </Space>
        <div className="message-bubble message-bubble-agent message-bubble-streaming">
          {hasReasoning && (
            <Collapse
              ghost
              size="small"
              className="agent-reasoning-collapse"
              key={defaultReasoningOpen ? 'reasoning-open' : 'reasoning-closed'}
              defaultActiveKey={defaultReasoningOpen ? ['reasoning'] : []}
              items={[{
                key: 'reasoning',
                label: <Text type="secondary">已思考</Text>,
                children: <Paragraph className="agent-reasoning-inline-text">{work.reasoningContent}</Paragraph>,
              }]}
            />
          )}

          {work.error ? (
            <MarkdownContent content={`执行失败：${work.error}`} />
          ) : hasAnswer ? (
            <ExpandableMarkdown content={work.answer} forceExpandable={work.answer.split(/\r?\n/).length > 8} isStreaming={work.isActive} />
          ) : (
            <Text type="secondary">正在生成回复...</Text>
          )}
        </div>
      </div>
    </div>
  );
}
