import { useEffect } from 'react';
import { Avatar, Card, Empty, List, Space, Tag, Typography } from 'antd';
import { FileTextOutlined, FolderOpenOutlined, RobotOutlined } from '@ant-design/icons';
import { MemberList } from './MemberList';
import { DiscussionOutcome } from './DiscussionOutcome';
import { AgentWorkStream } from '../Agent';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';

interface RightPanelProps {
  onGenerateOutcome: () => void;
}

const { Text, Title } = Typography;

export function RightPanel({ onGenerateOutcome }: RightPanelProps) {
  const { currentUserId, currentSessionId, agents, users, workspaceFiles, setWorkspaceFiles } = useAppState();
  const currentAgent = agents.find((agent) => agent.user_id === currentUserId);
  const currentUser = users.find((user) => user.id === currentUserId);
  const files = currentAgent ? workspaceFiles[currentAgent.id] ?? [] : [];

  useEffect(() => {
    if (!currentAgent) return;
    apiClient.getWorkspaceFiles(currentAgent.id)
      .then((nextFiles) => setWorkspaceFiles(currentAgent.id, nextFiles))
      .catch((error) => console.error('Failed to load workspace files:', error));
  }, [currentAgent, currentSessionId, setWorkspaceFiles]);

  return (
    <div style={{ height: '100%', overflowY: 'auto', padding: 18 }}>
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Card className="panel-card" styles={{ body: { padding: 16 } }}>
          <Space align="center" size={12} style={{ width: '100%' }}>
            <Avatar size={46} className="gradient-brand" icon={<RobotOutlined />} />
            <div style={{ minWidth: 0, flex: 1 }}>
              <Title level={5} style={{ margin: 0 }}>{currentAgent?.name ?? '未选择 Agent'}</Title>
              <Text type="secondary" style={{ fontSize: 12 }}>
                {currentUser ? `${currentUser.name} 的数字分身` : '请选择用户'}
              </Text>
            </div>
            {currentAgent && <Tag color="blue" style={{ marginInlineEnd: 0 }}>Active</Tag>}
          </Space>
        </Card>

        <MemberList />

        <Card className="panel-card" title={<Space><FolderOpenOutlined />Workspace</Space>} styles={{ body: { padding: 12 } }}>
          {!currentAgent ? (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请选择用户" />
          ) : (
            <List
              dataSource={files}
              split={false}
              locale={{ emptyText: '暂无文件' }}
              renderItem={(file) => (
                <List.Item style={{ padding: '7px 0', border: 'none' }}>
                  <div style={{ width: '100%', borderRadius: 14, background: '#F7F9FE', padding: '9px 11px' }}>
                    <Space size={8}>
                      <FileTextOutlined style={{ color: '#5B5FEF' }} />
                      <Text style={{ fontSize: 13 }}>{file}</Text>
                    </Space>
                  </div>
                </List.Item>
              )}
            />
          )}
        </Card>

        <AgentWorkStream agentId={currentAgent?.id} />
        <DiscussionOutcome onGenerateOutcome={onGenerateOutcome} />
      </Space>
    </div>
  );
}
