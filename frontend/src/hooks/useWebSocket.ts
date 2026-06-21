// frontend/src/hooks/useWebSocket.ts

import { useEffect, useCallback, useRef } from 'react';
import type { WebSocketEvent } from '../types';
import type { WebSocketSendPayload } from '../websocket/client';
import { wsClient } from '../websocket/client';

export function useWebSocket(
  sessionId: string | null,
  userId: string | null,
  onEvent?: (event: WebSocketEvent) => void
) {
  const onEventRef = useRef(onEvent);

  // Keep onEvent ref up to date
  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  // Connect/disconnect WebSocket
  useEffect(() => {
    if (!sessionId || !userId) {
      return;
    }

    wsClient.connect(sessionId, userId);

    return () => {
      wsClient.disconnect();
    };
  }, [sessionId, userId]);

  // Subscribe to events
  useEffect(() => {
    if (!onEventRef.current) {
      return;
    }

    const handler = (event: WebSocketEvent) => {
      onEventRef.current?.(event);
    };

    const unsubscribe = wsClient.subscribe(handler);
    return unsubscribe;
  }, []);

  const send = useCallback((data: WebSocketSendPayload) => {
    wsClient.send(data);
  }, []);

  const isConnected = useCallback(() => {
    return wsClient.isConnected();
  }, []);

  return { send, isConnected };
}
