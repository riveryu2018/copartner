import { Badge, Card, Empty, List, Space, Tag, Typography } from 'antd';
import { MessageOutlined, TeamOutlined, UserOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';
import type { Session } from '../../types';

const { Text } = Typography;

function SectionTitle({ icon, title, count }: { icon: React.ReactNode; title: string; count: number }) {
  return (
    <Space style={{ width: '100%', justifyContent: 'space-between' }}>
      <Space size={8}>
        {icon}
        <Text strong>{title}</Text>
      </Space>
      <Badge count={count} style={{ backgroundColor: '#EEF2FF', color: '#5B5FEF', boxShadow: 'none' }} />
    </Space>
  );
}

export function SessionList() {
  const { sessions, sessionMembers, currentUserId, currentSessionId, setCurrentSession } = useAppState();

  const personalSessions = sessions.filter((session) => (
    session.type === 'personal' && sessionMembers[session.id]?.some((member) => member.user_id === currentUserId)
  ));
  const groupSessions = sessions.filter((session) => session.type === 'group');

  const renderSession = (session: Session) => {
    const active = currentSessionId === session.id;
    return (
      <List.Item style={{ padding: 0, border: 'none' }}>
        <button
          type="button"
          onClick={() => setCurrentSession(session.id)}
          style={{
            width: '100%',
            border: active ? '1px solid rgba(91,95,239,0.34)' : '1px solid transparent',
            borderRadius: 18,
            background: active ? 'linear-gradient(135deg, rgba(91,95,239,0.12), rgba(6,182,212,0.08))' : 'transparent',
            padding: '11px 12px',
            cursor: 'pointer',
            textAlign: 'left',
            transition: 'all 160ms ease',
          }}
        >
          <Space size={10} style={{ width: '100%' }}>
            <AvatarLike active={active} type={session.type} />
            <div style={{ minWidth: 0, flex: 1 }}>
              <div style={{ color: '#172033', fontWeight: 700, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{session.name}</div>
              <Text type="secondary" style={{ fontSize: 12 }}>{session.type === 'group' ? '多人 × 多 Agent' : '一对一协作'}</Text>
            </div>
            {active && <Tag color="blue" style={{ marginInlineEnd: 0 }}>当前</Tag>}
          </Space>
        </button>
      </List.Item>
    );
  };

  if (!currentUserId) {
    return <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请先选择用户" />;
  }

  return (
    <div style={{ minHeight: 0, flex: 1, overflowY: 'auto', paddingRight: 2 }}>
      <Space direction="vertical" size={16} style={{ width: '100%' }}>
        <Card className="panel-card" styles={{ body: { padding: 14 } }}>
          <Space direction="vertical" size={10} style={{ width: '100%' }}>
            <SectionTitle icon={<UserOutlined style={{ color: '#5B5FEF' }} />} title="个人空间" count={personalSessions.length} />
            <List dataSource={personalSessions} renderItem={renderSession} split={false} locale={{ emptyText: '暂无个人会话' }} />
          </Space>
        </Card>
        <Card className="panel-card" styles={{ body: { padding: 14 } }}>
          <Space direction="vertical" size={10} style={{ width: '100%' }}>
            <SectionTitle icon={<TeamOutlined style={{ color: '#06B6D4' }} />} title="群组空间" count={groupSessions.length} />
            <List dataSource={groupSessions} renderItem={renderSession} split={false} locale={{ emptyText: '暂无群组会话' }} />
          </Space>
        </Card>
      </Space>
    </div>
  );
}

function AvatarLike({ active, type }: { active: boolean; type: Session['type'] }) {
  return (
    <span
      style={{
        width: 34,
        height: 34,
        flex: '0 0 auto',
        display: 'grid',
        placeItems: 'center',
        borderRadius: 14,
        color: active ? '#fff' : '#5B5FEF',
        background: active ? 'linear-gradient(135deg, #5B5FEF, #06B6D4)' : '#F1F4FF',
      }}
    >
      {type === 'group' ? <TeamOutlined /> : <MessageOutlined />}
    </span>
  );
}
