import { Alert, Space } from 'antd';
import { useToast } from '../../hooks/useToast';

export function ToastContainer() {
  const { toasts, removeToast } = useToast();

  if (toasts.length === 0) return null;

  return (
    <Space direction="vertical" size={10} style={{ position: 'fixed', top: 18, right: 18, zIndex: 1000, minWidth: 320 }}>
      {toasts.map((toast) => (
        <Alert
          key={toast.id}
          type={toast.type}
          showIcon
          closable
          message={toast.message}
          onClose={() => removeToast(toast.id)}
          className="animate-slide-in"
          style={{ boxShadow: '0 14px 36px rgba(43,52,94,0.14)', borderRadius: 16 }}
        />
      ))}
    </Space>
  );
}
