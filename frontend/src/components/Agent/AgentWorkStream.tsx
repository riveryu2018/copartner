import { Alert, Card, Progress, Space, Spin, Typography } from 'antd';
import {
  CheckCircleOutlined,
  DownOutlined,
  ExperimentOutlined,
  LoadingOutlined,
  RobotOutlined,
  ToolOutlined,
} from '@ant-design/icons';
import type { AgentWorkState, AgentWorkStep } from '../../hooks/useAppState';
import { useAppState } from '../../hooks';
import { MarkdownContent } from '../Markdown';

interface AgentWorkStreamProps {
  agentId?: string;
  work?: AgentWorkState;
  compact?: boolean;
}

const { Paragraph, Text } = Typography;

function phaseLabel(kind: AgentWorkStep['kind']) {
  if (kind === 'tool_call') return '调用工具';
  if (kind === 'tool_result') return '工具进度';
  if (kind === 'answer') return '生成回复';
  if (kind === 'error') return '执行异常';
  return '简短思考';
}

function phaseIcon(kind: AgentWorkStep['kind']) {
  if (kind === 'tool_call' || kind === 'tool_result') return <ToolOutlined />;
  return <ExperimentOutlined />;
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

  const currentStep = currentWork.currentStep;
  const percent = currentWork.isActive ? (currentWork.answer ? 76 : 42) : 100;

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
            <section className="agent-work-status">
              <Space align="center" size={8} className="agent-work-status-title">
                <span className="agent-work-status-icon">{phaseIcon(currentStep.kind)}</span>
                <Text strong>工作状态 · {phaseLabel(currentStep.kind)}</Text>
                <DownOutlined style={{ color: '#7A8499', fontSize: 11 }} />
              </Space>
              <Paragraph className="agent-work-status-text">
                {currentStep.description || currentWork.status || '正在准备...' }
              </Paragraph>
            </section>

            <section className="agent-work-answer">
              <Text strong>最终回复</Text>
              {currentWork.answer ? (
                <MarkdownContent content={currentWork.answer} compact />
              ) : (
                <Paragraph style={{ margin: '6px 0 0' }} type="secondary">
                  {currentWork.isActive ? '等待 Agent 完成思考后开始输出...' : '暂无最终回复'}
                </Paragraph>
              )}
            </section>
          </>
        )}
      </Space>
    </Card>
  );
}
