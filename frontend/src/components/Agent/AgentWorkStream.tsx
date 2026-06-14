// frontend/src/components/Agent/AgentWorkStream.tsx

import { useState, useEffect } from 'react';
import type { WebSocketEvent } from '../../types';

interface AgentWorkItem {
  timestamp: string;
  type: string;
  content: string;
}

interface AgentWorkStreamProps {
  agentId: string;
  onEvent?: (event: WebSocketEvent) => void;
}

export function AgentWorkStream({ agentId }: AgentWorkStreamProps) {
  const [workItems, setWorkItems] = useState<AgentWorkItem[]>([]);
  const [isActive, setIsActive] = useState(false);

  useEffect(() => {
    // This would be connected to WebSocket events in a full implementation
    // For now, just reset when agent changes
    setWorkItems([]);
    setIsActive(false);
  }, [agentId]);

  const handleEvent = (event: WebSocketEvent) => {
    const timestamp = new Date().toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });

    switch (event.type) {
      case 'agent.started':
        setIsActive(true);
        setWorkItems([{ timestamp, type: 'started', content: '开始工作...' }]);
        break;

      case 'agent.thinking_delta':
        setWorkItems((prev) => [
          ...prev,
          { timestamp, type: 'thinking', content: event.delta },
        ]);
        break;

      case 'agent.tool_call':
        setWorkItems((prev) => [
          ...prev,
          {
            timestamp,
            type: 'tool_call',
            content: `调用工具: ${event.tool_name}`,
          },
        ]);
        break;

      case 'agent.tool_result':
        setWorkItems((prev) => [
          ...prev,
          { timestamp, type: 'tool_result', content: '工具执行完成' },
        ]);
        break;

      case 'agent.answer_completed':
        setIsActive(false);
        setWorkItems((prev) => [
          ...prev,
          { timestamp, type: 'completed', content: '完成回答' },
        ]);
        break;

      default:
        break;
    }
  };

  // Expose handler for parent component
  useEffect(() => {
    (window as any).__agentWorkStreamHandler = handleEvent;
  }, []);

  if (workItems.length === 0) {
    return (
      <div className="p-4 text-center text-gray-500 text-sm">
        等待 Agent 工作...
      </div>
    );
  }

  return (
    <div className="p-4 space-y-2">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-700">Agent 工作流</h3>
        {isActive && (
          <div className="flex items-center gap-1">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <span className="text-xs text-green-600">工作中</span>
          </div>
        )}
      </div>

      <div className="space-y-1 max-h-96 overflow-y-auto">
        {workItems.map((item, index) => (
          <div
            key={index}
            className={`text-xs p-2 rounded ${
              item.type === 'started'
                ? 'bg-blue-50 text-blue-700'
                : item.type === 'thinking'
                ? 'bg-purple-50 text-purple-700'
                : item.type === 'tool_call'
                ? 'bg-orange-50 text-orange-700'
                : item.type === 'tool_result'
                ? 'bg-green-50 text-green-700'
                : 'bg-gray-50 text-gray-700'
            }`}
          >
            <div className="flex items-start gap-2">
              <span className="text-gray-400 font-mono">{item.timestamp}</span>
              <span className="flex-1">{item.content}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
