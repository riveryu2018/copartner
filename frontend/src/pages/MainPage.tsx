// frontend/src/pages/MainPage.tsx

import { useEffect } from 'react';
import { ThreeColumnLayout } from '../components/Layout/ThreeColumnLayout';
import { LeftSidebar } from '../components/Sidebar';
import { ChatPanel } from '../components/Chat';
import { useAppState } from '../hooks';
import { apiClient } from '../api';

export function MainPage() {
  const { setBootstrapData, addMessage, currentUserId, currentSessionId } = useAppState();

  useEffect(() => {
    // Load bootstrap data on mount
    apiClient.getBootstrap().then((data) => {
      setBootstrapData(data);
    }).catch((error) => {
      console.error('Failed to load bootstrap data:', error);
    });
  }, [setBootstrapData]);

  const handleSendMessage = (content: string) => {
    if (!currentUserId || !currentSessionId) {
      return;
    }

    // TODO: Send via WebSocket in next task
    // For now, just add to local state
    const newMessage = {
      id: Date.now(),
      session_id: currentSessionId,
      turn_id: `turn_${Date.now()}`,
      author_type: 'human' as const,
      author_id: currentUserId,
      content,
      created: new Date().toISOString(),
    };

    addMessage(newMessage);
  };

  return (
    <ThreeColumnLayout
      left={<LeftSidebar />}
      center={<ChatPanel onSendMessage={handleSendMessage} />}
      right={
        <div className="p-4">
          <h2 className="text-lg font-semibold mb-4">Members</h2>
          <p className="text-sm text-gray-500">Right sidebar placeholder</p>
        </div>
      }
    />
  );
}
