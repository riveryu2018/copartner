import type { ReactNode } from 'react';
import { Layout, Space, Typography } from 'antd';
import { DesktopOutlined, StarOutlined } from '@ant-design/icons';

interface ThreeColumnLayoutProps {
  left: ReactNode;
  center: ReactNode;
  right: ReactNode;
}

const { Sider, Content } = Layout;
const { Text, Title } = Typography;

export function ThreeColumnLayout({ left, center, right }: ThreeColumnLayoutProps) {
  return (
    <>
      <div className="mobile-guard">
        <Space direction="vertical" size={18} align="center" className="soft-card" style={{ padding: 36, borderRadius: 28, maxWidth: 460 }}>
          <div className="gradient-brand" style={{ width: 64, height: 64, borderRadius: 24, display: 'grid', placeItems: 'center', color: '#fff', fontSize: 28 }}>
            <DesktopOutlined />
          </div>
          <Title level={3} style={{ margin: 0 }}>建议使用桌面浏览器访问</Title>
          <Text type="secondary">本 Demo 为 1280px 以上桌面三栏 AI 协作工作台设计。</Text>
        </Space>
      </div>

      <div className="app-shell">
        <Layout className="workspace-layout">
          <Sider width={288} className="sidebar-surface" theme="light">
            {left}
          </Sider>
          <Content className="center-surface">
            {center}
          </Content>
          <Sider width={360} className="right-surface" theme="light">
            {right}
          </Sider>
          <div aria-hidden className="gradient-brand" style={{ position: 'absolute', left: 26, top: 22, width: 28, height: 28, borderRadius: 10, display: 'grid', placeItems: 'center', color: '#fff' }}>
            <StarOutlined />
          </div>
        </Layout>
      </div>
    </>
  );
}
