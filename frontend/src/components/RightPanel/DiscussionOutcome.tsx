import { useEffect } from 'react';
import { Button, Card, Empty, Space, Typography } from 'antd';
import { FileDoneOutlined, SyncOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

interface DiscussionOutcomeProps {
  onGenerateOutcome: () => void;
}

const { Paragraph, Text } = Typography;

export function DiscussionOutcome({ onGenerateOutcome }: DiscussionOutcomeProps) {
  const { currentSessionId, sessions, discussionOutcomes, setDiscussionOutcome } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroupSession = currentSession?.type === 'group';
  const outcome = currentSessionId ? discussionOutcomes[currentSessionId] : '';

  useEffect(() => {
    if (!currentSessionId || !isGroupSession) return;
    apiClient.getDiscussionOutcome(currentSessionId)
      .then((data) => {
        if (data?.content) setDiscussionOutcome(currentSessionId, data.content);
      })
      .catch((error) => console.error('Failed to load discussion outcome:', error));
  }, [currentSessionId, isGroupSession, setDiscussionOutcome]);

  return (
    <Card
      className="panel-card"
      title={<Space><FileDoneOutlined />Discussion Outcome</Space>}
      extra={isGroupSession ? <Button size="small" type="primary" icon={<SyncOutlined />} onClick={onGenerateOutcome}>整理结论</Button> : null}
      styles={{ body: { padding: 14 } }}
    >
      {!currentSessionId ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请选择会话" />
      ) : !isGroupSession ? (
        <Text type="secondary">个人空间不生成群组讨论结论。</Text>
      ) : outcome ? (
        <div style={{ borderRadius: 18, padding: 14, background: 'linear-gradient(135deg, rgba(91,95,239,0.10), rgba(6,182,212,0.08))', border: '1px solid rgba(91,95,239,0.16)' }}>
          <Paragraph style={{ margin: 0, whiteSpace: 'pre-wrap', lineHeight: 1.75 }}>{outcome}</Paragraph>
        </div>
      ) : (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无结论" />
      )}
    </Card>
  );
}
