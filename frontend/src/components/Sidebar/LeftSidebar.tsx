import { Divider, Space, Typography } from 'antd';
import { UserSwitcher } from './UserSwitcher';
import { SessionList } from './SessionList';

const { Text, Title } = Typography;

export function LeftSidebar() {
  return (
    <div style={{ height: '100%', padding: '24px 16px 18px', display: 'flex', flexDirection: 'column' }}>
      <div style={{ paddingLeft: 42, marginBottom: 20 }}>
        <Title level={4} style={{ margin: 0, letterSpacing: -0.4 }}>Personal Agents</Title>
        <Text type="secondary" style={{ fontSize: 12 }}>数字分身协作演示</Text>
      </div>
      <Space direction="vertical" size={16} style={{ width: '100%', minHeight: 0, flex: 1 }}>
        <UserSwitcher />
        <Divider style={{ margin: '2px 0' }} />
        <SessionList />
      </Space>
    </div>
  );
}
