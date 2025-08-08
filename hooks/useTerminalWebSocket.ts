"use client";

import { useState, useEffect, useRef, useCallback } from "react";

type ConnectionStatus = "connecting" | "connected" | "disconnected";
type MessageType = "price_update" | "ai_insight" | "portfolio_update" | "system_alert";

interface WebSocketMessage {
  type: MessageType;
  data: any;
  timestamp: number;
}

interface UseTerminalWebSocketOptions {
  url?: string;
  reconnectAttempts?: number;
  reconnectDelay?: number;
  timeout?: number;
}

interface UseTerminalWebSocketReturn {
  status: ConnectionStatus;
  isConnected: boolean;
  lastMessage: WebSocketMessage | null;
  connectionQuality: "excellent" | "good" | "poor";
  send: (message: any) => void;
  connect: () => void;
  disconnect: () => void;
  reconnect: () => void;
}

export const useTerminalWebSocket = (
  options: UseTerminalWebSocketOptions = {}
): UseTerminalWebSocketReturn => {
  const {
    url = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:3001",
    reconnectAttempts = 3,
    reconnectDelay = 1000,
    timeout = 5000
  } = options;

  const [status, setStatus] = useState<ConnectionStatus>("disconnected");
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);
  const [connectionQuality, setConnectionQuality] = useState<"excellent" | "good" | "poor">("excellent");
  
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>();
  const connectionTimeoutRef = useRef<NodeJS.Timeout>();
  const reconnectCountRef = useRef(0);
  const pingIntervalRef = useRef<NodeJS.Timeout>();
  const lastPingTimeRef = useRef<number>(0);

  const updateConnectionQuality = useCallback((latency: number) => {
    const quality = latency < 100 ? "excellent" : latency < 300 ? "good" : "poor";
    setConnectionQuality(quality);
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setStatus("connecting");

    try {
      wsRef.current = new WebSocket(url);

      connectionTimeoutRef.current = setTimeout(() => {
        if (wsRef.current?.readyState !== WebSocket.OPEN) {
          wsRef.current?.close();
          setStatus("disconnected");
        }
      }, timeout);

      wsRef.current.onopen = () => {
        setStatus("connected");
        reconnectCountRef.current = 0;
        
        if (connectionTimeoutRef.current) {
          clearTimeout(connectionTimeoutRef.current);
        }

        // 开始ping检测
        pingIntervalRef.current = setInterval(() => {
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            lastPingTimeRef.current = Date.now();
            wsRef.current.send(JSON.stringify({ type: "ping" }));
          }
        }, 10000);
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.type === "pong") {
            const latency = Date.now() - lastPingTimeRef.current;
            updateConnectionQuality(latency);
            return;
          }

          const message: WebSocketMessage = {
            type: data.type,
            data: data.data,
            timestamp: Date.now()
          };
          
          setLastMessage(message);
        } catch (error) {
          console.error("Failed to parse WebSocket message:", error);
        }
      };

      wsRef.current.onerror = () => {
        setStatus("disconnected");
        setConnectionQuality("poor");
      };

      wsRef.current.onclose = () => {
        setStatus("disconnected");
        
        if (pingIntervalRef.current) {
          clearInterval(pingIntervalRef.current);
        }

        if (reconnectCountRef.current < reconnectAttempts) {
          reconnectCountRef.current++;
          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, reconnectDelay * reconnectCountRef.current);
        }
      };

    } catch (error) {
      console.error("Failed to create WebSocket connection:", error);
      setStatus("disconnected");
    }
  }, [url, timeout, reconnectAttempts, reconnectDelay, updateConnectionQuality]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (connectionTimeoutRef.current) {
      clearTimeout(connectionTimeoutRef.current);
    }
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current);
    }

    reconnectCountRef.current = reconnectAttempts; // 防止自动重连
    wsRef.current?.close();
    setStatus("disconnected");
  }, [reconnectAttempts]);

  const reconnect = useCallback(() => {
    disconnect();
    reconnectCountRef.current = 0;
    setTimeout(connect, 100);
  }, [connect, disconnect]);

  const send = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  }, []);

  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    status,
    isConnected: status === "connected",
    lastMessage,
    connectionQuality,
    send,
    connect,
    disconnect,
    reconnect
  };
};