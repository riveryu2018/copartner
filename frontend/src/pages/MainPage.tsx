// frontend/src/pages/MainPage.tsx

import { useEffect, useCallback } from 'react';
import { ThreeColumnLayout } from '../components/Layout/ThreeColumnLayout';
import { LeftSidebar } from '../components/Sidebar';
import { ChatPanel } from '../components/Chat';
import { RightPanel } from '../components/RightPanel';
import { useAppState, useWebSocket } from '../hooks';
import { apiClient } from '../api';
import type { WebSocketEvent } from '../types';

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

  // Handle WebSocket events
  const handleWebSocketEvent = useCallback((event: WebSocketEvent) => {
    console.log('[WebSocket Event]', event);

    switch (event.type) {
      case 'message.created':
        // Add new message to state
        const newMessage = {
          id: event.message_id,
          session_id: currentSessionId || '',
          turn_id: '',
          author_type: event.author_type,
          author_id: event.author_id,
          content: event.content,
          created: event.created,
        };
        addMessage(newMessage);
        break;

      case 'error':
        console.error('[WebSocket Error]', event.error, event.details);
        break;

      default:
        // Handle other events (agent.thinking_delta, tool_call, etc.)
        break;
    }
  }, [currentSessionId, addMessage]);

  // Connect WebSocket
  const { send } = useWebSocket(currentSessionId, currentUserId, handleWebSocketEvent);

  const handleSendMessage = (content: string) => {
    if (!currentUserId || !currentSessionId) {
      return;
    }

    // Send message via WebSocket
    send({
      type: 'send_message',
      session_id: currentSessionId,
      user_id: currentUserId,
      content,
    });
  };

  return (
    <ThreeColumnLayout
      left={<LeftSidebar />}
      center={<ChatPanel onSendMessage={handleSendMessage} />}
      right={<RightPanel />}
    />
  );
}
