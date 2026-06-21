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
  const {
    setBootstrapData,
    addMessage,
    currentUserId,
    currentSessionId,
    startAgentWork,
    appendAgentReasoning,
    appendAgentAnswer,
    completeAgentWork,
    failAgentWork,
    setDiscussionOutcome,
    setSessionTaskActive,
  } = useAppState();
  const { addToast } = useToast();

  useEffect(() => {
    apiClient.getBootstrap().then((data) => {
      setBootstrapData(data);
    }).catch((error) => {
      console.error('Failed to load bootstrap data:', error);
      addToast('error', '数据加载失败，请刷新页面重试');
    });
  }, [setBootstrapData, addToast]);

  const handleWebSocketEvent = useCallback((event: WebSocketEvent) => {
    switch (event.type) {
      case 'message.created':
        addMessage({
          id: event.message_id,
          session_id: event.session_id || currentSessionId || '',
          turn_id: event.turn_id || '',
          author_type: event.author_type,
          author_id: event.author_id,
          content: event.content,
          created: event.created,
        });
        break;
      case 'agent.started':
        startAgentWork(event.agent_id, event.turn_id);
        break;
      case 'agent.thinking_delta':
        appendAgentReasoning(event.agent_id, event.turn_id, event.round_index, event.delta);
        break;
      case 'agent.tool_call':
      case 'agent.tool_result':
        break;
      case 'agent.answer_delta':
        appendAgentAnswer(event.agent_id, event.turn_id, event.delta);
        break;
      case 'agent.answer_completed':
        completeAgentWork(event.agent_id, event.turn_id, event.message_id);
        break;
      case 'discussion_outcome.updated':
        if (currentSessionId) {
          setDiscussionOutcome(currentSessionId, event.content);
        }
        break;
      case 'session_task.started':
        setSessionTaskActive(event.session_id, event.task_type, true);
        break;
      case 'session_task.completed':
        setSessionTaskActive(event.session_id, event.task_type, false);
        break;
      case 'error': {
        const agentId = typeof event.details?.agent_id === 'string' ? event.details.agent_id : '';
        if (agentId) failAgentWork(agentId, event.error);
        addToast('error', `错误: ${event.error}`, 5000);
        break;
      }
      default:
        break;
    }
  }, [
    addMessage,
    currentSessionId,
    startAgentWork,
    appendAgentReasoning,
    appendAgentAnswer,
    completeAgentWork,
    failAgentWork,
    setDiscussionOutcome,
    setSessionTaskActive,
    addToast,
  ]);

  const { send } = useWebSocket(currentSessionId, currentUserId, handleWebSocketEvent);

  const handleSendMessage = (content: string) => {
    if (!currentUserId || !currentSessionId) {
      addToast('warning', '请先选择用户和会话');
      return;
    }
    send({ type: 'send_message', session_id: currentSessionId, user_id: currentUserId, content });
  };

  const handleMentionAgent = (agentId: string, content: string) => {
    if (!currentUserId || !currentSessionId) return;
    send({ type: 'mention_agent', session_id: currentSessionId, user_id: currentUserId, agent_id: agentId, content });
  };

  const handleAskAgents = () => {
    if (!currentUserId || !currentSessionId) return;
    send({ type: 'ask_agents', session_id: currentSessionId, user_id: currentUserId });
  };

  const handleGenerateOutcome = () => {
    if (!currentUserId || !currentSessionId) return;
    send({ type: 'generate_outcome', session_id: currentSessionId, user_id: currentUserId });
  };

  return (
    <>
      <ThreeColumnLayout
        left={<LeftSidebar />}
        center={(
          <ChatPanel
            onSendMessage={handleSendMessage}
            onMentionAgent={handleMentionAgent}
            onAskAgents={handleAskAgents}
          />
        )}
        right={<RightPanel onGenerateOutcome={handleGenerateOutcome} />}
      />
      <ToastContainer />
    </>
  );
}
