import { useEffect, useState } from 'react';
import { Button, Card, Empty, Modal, Space, Tooltip, Typography } from 'antd';
import { ExpandAltOutlined, FileDoneOutlined, SyncOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';
import { MarkdownContent } from '../Markdown';
import { apiClient } from '../../api';

interface DiscussionOutcomeProps {
  onGenerateOutcome: () => void;
}

const { Text } = Typography;

export function DiscussionOutcome({ onGenerateOutcome }: DiscussionOutcomeProps) {
  const [modalOpen, setModalOpen] = useState(false);
  const { currentSessionId, sessions, discussionOutcomes, sessionTasks, setDiscussionOutcome } = useAppState();
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroupSession = currentSession?.type === 'group';
  const outcome = currentSessionId ? discussionOutcomes[currentSessionId] : '';
  const isGenerateOutcomeActive = Boolean(currentSessionId && sessionTasks[currentSessionId]?.generate_outcome);

  useEffect(() => {
    if (!currentSessionId || !isGroupSession) return;
    apiClient.getDiscussionOutcome(currentSessionId)
      .then((data) => {
        if (data?.content) setDiscussionOutcome(currentSessionId, data.content);
      })
      .catch((error) => console.error('Failed to load discussion outcome:', error));
  }, [currentSessionId, isGroupSession, setDiscussionOutcome]);

  const extra = isGroupSession ? (
    <Space size={6}>
      <Tooltip title="展开查看">
        <Button
          size="small"
          type="text"
          icon={<ExpandAltOutlined />}
          disabled={!outcome}
          onClick={() => setModalOpen(true)}
          aria-label="展开 Discussion Outcome"
        />
      </Tooltip>
      <Button size="small" type="primary" icon={<SyncOutlined />} disabled={isGenerateOutcomeActive} onClick={onGenerateOutcome}>
        {isGenerateOutcomeActive ? '整理中…' : '整理结论'}
      </Button>
    </Space>
  ) : null;

  return (
    <>
      <Card
        className="panel-card"
        title={<Space><FileDoneOutlined />Discussion Outcome</Space>}
        extra={extra}
        styles={{ body: { padding: 14 } }}
      >
        {!currentSessionId ? (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请选择会话" />
        ) : !isGroupSession ? (
          <Text type="secondary">个人空间不生成群组讨论结论。</Text>
        ) : outcome ? (
          <div className="discussion-outcome-preview">
            <MarkdownContent content={outcome} compact />
          </div>
        ) : (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无结论" />
        )}
      </Card>
      <Modal
        title="Discussion Outcome"
        open={modalOpen}
        footer={null}
        width={820}
        onCancel={() => setModalOpen(false)}
      >
        <div className="discussion-outcome-modal">
          <MarkdownContent content={outcome} />
        </div>
      </Modal>
    </>
  );
}
