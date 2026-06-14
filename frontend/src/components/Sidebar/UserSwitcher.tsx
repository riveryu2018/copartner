import { Avatar, Card, Select, Space, Tag, Typography } from 'antd';
import { UserOutlined } from '@ant-design/icons';
import { useAppState } from '../../hooks';

const { Text } = Typography;

export function UserSwitcher() {
  const { users, currentUserId, setCurrentUser } = useAppState();
  const currentUser = users.find((user) => user.id === currentUserId);

  return (
    <Card className="panel-card" styles={{ body: { padding: 14 } }}>
      <Space direction="vertical" size={12} style={{ width: '100%' }}>
        <Text type="secondary" style={{ fontSize: 12, fontWeight: 700, letterSpacing: 1.4 }}>当前用户</Text>
        <Space align="center" size={12} style={{ width: '100%' }}>
          <Avatar size={44} className="gradient-brand" icon={!currentUser ? <UserOutlined /> : undefined}>
            {currentUser?.name?.charAt(0)}
          </Avatar>
          <div style={{ minWidth: 0, flex: 1 }}>
            <Select
              value={currentUserId ?? undefined}
              placeholder="选择用户"
              onChange={(value) => setCurrentUser(value || null)}
              options={users.map((user) => ({ value: user.id, label: user.name }))}
              style={{ width: '100%' }}
            />
          </div>
        </Space>
        {currentUser?.role && <Tag color="geekblue" style={{ width: 'fit-content', marginInlineEnd: 0 }}>{currentUser.role}</Tag>}
      </Space>
    </Card>
  );
}
