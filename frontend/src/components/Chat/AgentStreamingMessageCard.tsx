import { useEffect, useState } from 'react';
import { Avatar, Card, Collapse, Space, Tag, Typography } from 'antd';
import { RobotOutlined } from '@ant-design/icons';
import type { AgentWorkState } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';
import { MarkdownContent } from '../Markdown';

interface AgentStreamingMessageCardProps {
  work: AgentWorkState;
}

const { Paragraph, Text } = Typography;

export function AgentStreamingMessageCard({ work }: AgentStreamingMessageCardProps) {
  const { agents } = useAppState();
  const agent = agents.find((item) => item.id === work.agent_id);
  const hasReasoning = work.reasoningContent.trim().length > 0;
  const hasAnswer = work.answer.trim().length > 0;
  const [openKeys, setOpenKeys] = useState<string[]>(hasReasoning && !hasAnswer ? ['reasoning'] : []);

  useEffect(() => {
    if (!hasReasoning || hasAnswer || !work.isActive) {
      setOpenKeys([]);
      return;
    }
    setOpenKeys(['reasoning']);
  }, [hasReasoning, hasAnswer, work.isActive]);

  return (
    <div className="message-row">
      <Card
        className="panel-card message-card message-card-agent-streaming"
        styles={{ body: { padding: 18 } }}
        style={{ borderColor: 'rgba(91,95,239,0.18)' }}
      >
        <Space align="start" size={14} style={{ width: '100%' }}>
          <Avatar
            size={42}
            icon={<RobotOutlined />}
            style={{
              flex: '0 0 auto',
              background: 'linear-gradient(135deg, #5B5FEF, #06B6D4)',
              boxShadow: '0 10px 24px rgba(91,95,239,0.22)',
            }}
          />
          <div style={{ minWidth: 0, maxWidth: 620, flex: 1, textAlign: 'left' }}>
            <Space size={8} wrap style={{ marginBottom: 8 }}>
              <Text strong style={{ color: '#172033' }}>{agent?.name ?? 'Personal Agent'}</Text>
              <Tag color="blue" style={{ marginInlineEnd: 0 }}>Personal Agent</Tag>
              {work.isActive && <Tag color="processing" style={{ marginInlineEnd: 0 }}>生成中</Tag>}
            </Space>

            {hasReasoning && (
              <Collapse
                ghost
                size="small"
                className="agent-reasoning-collapse"
                activeKey={openKeys}
                onChange={(keys) => setOpenKeys(Array.isArray(keys) ? keys.map(String) : [String(keys)])}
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
              <MarkdownContent content={work.answer} />
            ) : (
              <Text type="secondary">正在生成回复...</Text>
            )}
          </div>
        </Space>
      </Card>
    </div>
  );
}
