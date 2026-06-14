import { Alert, Card, Progress, Space, Spin, Typography } from 'antd';
import {
  CheckCircleOutlined,
  ExperimentOutlined,
  LoadingOutlined,
  RobotOutlined,
  ToolOutlined,
} from '@ant-design/icons';
import type { AgentWorkState } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';
import { MarkdownContent } from '../Markdown';

interface AgentWorkStreamProps {
  agentId?: string;
  work?: AgentWorkState;
  compact?: boolean;
}

const { Paragraph, Text } = Typography;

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

  const hasReasoning = currentWork.reasoningContent.trim().length > 0;
  const hasToolStatus = currentWork.currentToolStatus.trim().length > 0;
  const percent = currentWork.isActive ? (currentWork.answer ? 76 : hasReasoning || hasToolStatus ? 42 : 18) : 100;

  return (
    <Card className="panel-card agent-work-card" styles={{ body: { padding: compact ? 16 : 18 } }}>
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
          <>
            {hasReasoning && (
              <section className="agent-work-reasoning">
                <Space align="center" size={8} className="agent-work-section-title">
                  <span className="agent-work-status-icon"><ExperimentOutlined /></span>
                  <Text strong>已思考</Text>
                </Space>
                <Paragraph className="agent-work-reasoning-text">
                  {currentWork.reasoningContent}
                </Paragraph>
              </section>
            )}

            {hasToolStatus && (
              <section className="agent-work-tool-status">
                <Space align="center" size={8} className="agent-work-section-title">
                  <span className="agent-work-status-icon"><ToolOutlined /></span>
                  <Text strong>工具状态</Text>
                </Space>
                <Paragraph className="agent-work-status-text">{currentWork.currentToolStatus}</Paragraph>
              </section>
            )}

            <section className="agent-work-answer">
              <Text strong>最终回复</Text>
              {currentWork.answer ? (
                <MarkdownContent content={currentWork.answer} compact />
              ) : (
                <Paragraph style={{ margin: '6px 0 0' }} type="secondary">
                  {currentWork.isActive ? '等待最终回复...' : '暂无最终回复'}
                </Paragraph>
              )}
            </section>
          </>
        )}
      </Space>
    </Card>
  );
}
