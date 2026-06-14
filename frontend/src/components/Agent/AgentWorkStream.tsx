import { Alert, Card, Progress, Space, Spin, Timeline, Typography } from 'antd';
import { CheckCircleOutlined, LoadingOutlined, RobotOutlined, ToolOutlined } from '@ant-design/icons';
import type { AgentWorkState, AgentWorkStep } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';
import { MarkdownContent } from '../Markdown';

interface AgentWorkStreamProps {
  agentId?: string;
  work?: AgentWorkState;
  compact?: boolean;
}

const { Paragraph, Text } = Typography;

function stepColor(kind: AgentWorkStep['kind']) {
  if (kind === 'tool_call') return 'blue';
  if (kind === 'tool_result') return 'green';
  if (kind === 'answer') return 'purple';
  if (kind === 'error') return 'red';
  return 'gray';
}

function stepDot(kind: AgentWorkStep['kind']) {
  if (kind === 'tool_call' || kind === 'tool_result') return <ToolOutlined />;
  return undefined;
}

export function AgentWorkStream({ agentId, work, compact = false }: AgentWorkStreamProps) {
  const { agentWork, agents } = useAppState();
  const currentWork = work ?? (agentId ? agentWork[agentId] : undefined);
  const agent = agents.find((item) => item.id === currentWork?.agent_id || item.id === agentId);

  if (!currentWork) {
    return (
      <Card className="panel-card" styles={{ body: { padding: compact ? 14 : 16 } }}>
        <Space direction="vertical" size={8} align="center" style={{ width: '100%' }}>
          <RobotOutlined style={{ color: '#9AA4B8', fontSize: 22 }} />
          <Text type="secondary">等待 Agent 工作...</Text>
        </Space>
      </Card>
    );
  }

  const percent = currentWork.isActive ? (currentWork.answer ? 76 : 42) : 100;
  const steps = currentWork.steps ?? [];

  return (
    <Card className="panel-card" styles={{ body: { padding: compact ? 16 : 18 } }}>
      <Space direction="vertical" size={14} style={{ width: '100%' }}>
        <Space style={{ width: '100%', justifyContent: 'space-between' }} align="center">
          <Space size={10}>
            <span className="gradient-brand" style={{ width: 34, height: 34, borderRadius: 14, display: 'grid', placeItems: 'center', color: '#fff' }}>
              <RobotOutlined />
            </span>
            <div>
              <Text strong>{agent?.name ?? 'Personal Agent'}</Text>
              <div><Text type="secondary" style={{ fontSize: 12 }}>Agent Work Stream</Text></div>
            </div>
          </Space>
          {currentWork.isActive ? <Spin indicator={<LoadingOutlined spin />} /> : <CheckCircleOutlined style={{ color: '#12B981', fontSize: 18 }} />}
        </Space>

        <Progress percent={percent} showInfo={false} strokeColor={{ '0%': '#5B5FEF', '100%': '#06B6D4' }} />

        {currentWork.error ? (
          <Alert type="error" showIcon message="Agent 执行失败" description={currentWork.error} />
        ) : (
          <Timeline
            style={{ marginTop: 4 }}
            items={[
              ...steps.map((step) => ({
                color: stepColor(step.kind),
                dot: stepDot(step.kind),
                children: (
                  <div>
                    <Text strong>{step.title}</Text>
                    <Paragraph style={{ margin: '4px 0 0', whiteSpace: 'pre-wrap' }} type={step.kind === 'answer' ? 'secondary' : undefined}>
                      {step.description}
                    </Paragraph>
                  </div>
                ),
              })),
              {
                color: currentWork.answer ? 'green' : 'gray',
                children: (
                  <div>
                    <Text strong>最终回复</Text>
                    {currentWork.answer ? (
                      <MarkdownContent content={currentWork.answer} compact />
                    ) : (
                      <Paragraph style={{ margin: '4px 0 0' }} type="secondary">
                        {currentWork.isActive ? '正在生成...' : '暂无最终回复'}
                      </Paragraph>
                    )}
                  </div>
                ),
              },
            ]}
          />
        )}
      </Space>
    </Card>
  );
}
