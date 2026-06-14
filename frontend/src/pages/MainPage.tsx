// frontend/src/pages/MainPage.tsx

import { useEffect, useCallback } from 'react';
import { ThreeColumnLayout } from '../components/Layout/ThreeColumnLayout';
import { LeftSidebar } from '../components/Sidebar';
import { ChatPanel } from '../components/Chat';
import { RightPanel } from '../components/RightPanel';
import { ToastContainer } from '../components/Toast';
import { useAppState, useWebSocket, useToast } from '../hooks';
import { apiClient } from '../api';
import type { WebSocketEvent } from '../types';

export function MainPage() {
  const { setBootstrapData, addMessage, currentUserId, currentSessionId } = useAppState();
  const { addToast } = useToast();

  useEffect(() => {
    // Load bootstrap data on mount
    apiClient.getBootstrap().then((data) => {
      setBootstrapData(data);
      addToast('success', '数据加载成功');
    }).catch((error) => {
      console.error('Failed to load bootstrap data:', error);
      addToast('error', '数据加载失败，请刷新页面重试');
    });
  }, [setBootstrapData, addToast]);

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
        addToast('error', `错误: ${event.error}`);
        break;

      case 'agent.started':
        addToast('info', 'Agent 开始思考...', 2000);
        break;

      case 'agent.answer_completed':
        addToast('success', 'Agent 回复完成', 2000);
        break;

      default:
        // Handle other events (agent.thinking_delta, tool_call, etc.)
        break;
    }
  }, [currentSessionId, addMessage, addToast]);

  // Connect WebSocket
  const { send } = useWebSocket(currentSessionId, currentUserId, handleWebSocketEvent);

  const handleSendMessage = (content: string) => {
    if (!currentUserId || !currentSessionId) {
      addToast('warning', '请先选择用户和会话');
      return;
    }

    try {
      // Send message via WebSocket
      send({
        type: 'send_message',
        session_id: currentSessionId,
        user_id: currentUserId,
        content,
      });
    } catch (error) {
      console.error('Failed to send message:', error);
      addToast('error', '消息发送失败，请重试');
    }
  };

  return (
    <>
      <ThreeColumnLayout
        left={<LeftSidebar />}
        center={<ChatPanel onSendMessage={handleSendMessage} />}
        right={<RightPanel />}
      />
      <ToastContainer />
    </>
  );
}
