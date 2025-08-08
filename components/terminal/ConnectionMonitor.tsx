"use client";

import React from "react";
import { useTerminalWebSocket } from "../../hooks/useTerminalWebSocket";

interface ConnectionMonitorProps {
  className?: string;
}

export const ConnectionMonitor: React.FC<ConnectionMonitorProps> = ({ className }) => {
  const { status, connectionQuality, reconnect } = useTerminalWebSocket();

  const getStatusColor = (status: string) => {
    switch (status) {
      case "connected":
        return "text-text-accent";
      case "connecting":
        return "text-warning";
      case "disconnected":
        return "text-danger";
      default:
        return "text-text-muted";
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case "connected":
        return "已连接";
      case "connecting":
        return "连接中";
      case "disconnected":
        return "已断开";
      default:
        return "未知";
    }
  };

  const getQualityColor = (quality: string) => {
    switch (quality) {
      case "excellent":
        return "text-text-accent";
      case "good":
        return "text-warning";
      case "poor":
        return "text-danger";
      default:
        return "text-text-muted";
    }
  };

  const getQualityText = (quality: string) => {
    switch (quality) {
      case "excellent":
        return "优秀";
      case "good":
        return "良好";
      case "poor":
        return "差";
      default:
        return "未知";
    }
  };

  const handleReconnect = () => {
    if (status === "disconnected") {
      reconnect();
    }
  };

  return (
    <div className={`flex gap-4 items-center ${className}`}>
      <span className="text-text-muted">
        连接: <span className={getStatusColor(status)}>
          {getStatusText(status)}
        </span>
      </span>
      {status === "connected" && (
        <span className="text-text-muted text-xs">
          质量: <span className={getQualityColor(connectionQuality)}>
            {getQualityText(connectionQuality)}
          </span>
        </span>
      )}
      {status === "disconnected" && (
        <button
          onClick={handleReconnect}
          className="text-xs text-text-accent hover:text-text-primary cursor-pointer underline"
        >
          重连
        </button>
      )}
    </div>
  );
};

export default ConnectionMonitor;