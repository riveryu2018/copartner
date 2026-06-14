import { App as AntdApp, ConfigProvider, theme } from 'antd';
import { MainPage } from './pages/MainPage';
import './App.css';

function App() {
  return (
    <ConfigProvider
      theme={{
        algorithm: theme.defaultAlgorithm,
        token: {
          colorPrimary: '#5B5FEF',
          colorInfo: '#5B5FEF',
          colorSuccess: '#12B981',
          colorWarning: '#F59E0B',
          colorError: '#EF4444',
          colorTextBase: '#172033',
          colorBgBase: '#F6F8FC',
          borderRadius: 14,
          borderRadiusLG: 20,
          fontFamily:
            'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
          boxShadow:
            '0 20px 50px rgba(43, 52, 94, 0.10), 0 2px 10px rgba(43, 52, 94, 0.05)',
        },
        components: {
          Button: {
            borderRadius: 999,
            controlHeight: 38,
            fontWeight: 600,
          },
          Card: {
            borderRadiusLG: 22,
            boxShadowTertiary: '0 12px 34px rgba(43, 52, 94, 0.08)',
          },
          Input: {
            borderRadius: 18,
            controlHeight: 42,
          },
          Select: {
            borderRadius: 16,
            controlHeight: 42,
          },
        },
      }}
    >
      <AntdApp>
        <MainPage />
      </AntdApp>
    </ConfigProvider>
  );
}

export default App;
