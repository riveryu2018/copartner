import { useEffect, useState } from 'react';
import { Avatar, Card, Empty, List, Space, Tag, Typography } from 'antd';
import { RobotOutlined, TeamOutlined, UserOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';
import { apiClient } from '../../api';
import type { SessionMember } from '../../types';

const { Text } = Typography;

export function MemberList() {
  const { currentSessionId, sessions, users, agents } = useAppState();
  const [members, setMembers] = useState<SessionMember[]>([]);
  const currentSession = sessions.find((session) => session.id === currentSessionId);
  const isGroup = currentSession?.type === 'group';

  useEffect(() => {
    if (!currentSessionId) {
      setMembers([]);
      return;
    }
    apiClient.getSessionMembers(currentSessionId)
      .then(setMembers)
      .catch((error) => console.error('Failed to load members:', error));
  }, [currentSessionId]);

  return (
    <Card className="panel-card" title={<Space><TeamOutlined />{isGroup ? 'Human-Agent Pair' : '当前 Agent'}</Space>} styles={{ body: { padding: 12 } }}>
      {!currentSessionId ? (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请选择会话" />
      ) : (
        <List
          dataSource={members}
          split={false}
          locale={{ emptyText: '暂无成员' }}
          renderItem={(member) => {
            const userName = member.user_name ?? users.find((user) => user.id === member.user_id)?.name ?? member.user_id;
            const agentName = member.agent_name ?? agents.find((agent) => agent.id === member.agent_id)?.name ?? member.agent_id;
            return (
              <List.Item style={{ padding: '8px 0', border: 'none' }}>
                <div style={{ width: '100%', borderRadius: 18, background: '#F7F9FE', padding: 12 }}>
                  <Space align="center" size={10} style={{ width: '100%' }}>
                    <Avatar style={{ background: '#172033' }} icon={<UserOutlined />}>{userName.charAt(0)}</Avatar>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <Text strong style={{ display: 'block' }}>{userName}</Text>
                      <Space size={6} style={{ minWidth: 0 }}>
                        <RobotOutlined style={{ color: '#5B5FEF' }} />
                        <Text type="secondary" style={{ fontSize: 12 }} ellipsis>{agentName}</Text>
                      </Space>
                    </div>
                    <Tag color={isGroup ? 'cyan' : 'geekblue'} style={{ marginInlineEnd: 0 }}>{isGroup ? 'Pair' : 'Mine'}</Tag>
                  </Space>
                </div>
              </List.Item>
            );
          }}
        />
      )}
    </Card>
  );
}
