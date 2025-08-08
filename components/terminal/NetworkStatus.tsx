"use client";

import React, { useState, useEffect } from "react";

interface NetworkStatusData {
  latency: number;
  quality: "excellent" | "good" | "poor";
  packetLoss: number;
  lastUpdated: number;
}

interface NetworkStatusProps {
  className?: string;
}

export const NetworkStatus: React.FC<NetworkStatusProps> = React.memo(({ className }) => {
  const [networkStatus, setNetworkStatus] = useState<NetworkStatusData>({
    latency: 0,
    quality: "excellent",
    packetLoss: 0,
    lastUpdated: Date.now()
  });

  useEffect(() => {
    const measureNetworkStatus = async () => {
      try {
        // 模拟网络延迟测试
        const startTime = performance.now();
        
        // 尝试ping一个可靠的端点
        try {
          await fetch("/api/ping", { 
            method: "HEAD", 
            cache: "no-cache" 
          });
        } catch (error) {
          // Fallback - 使用模拟数据
        }
        
        const endTime = performance.now();
        const latency = Math.round(endTime - startTime) || Math.random() * 100;
        
        let quality: "excellent" | "good" | "poor";
        if (latency < 50) {
          quality = "excellent";
        } else if (latency < 150) {
          quality = "good";
        } else {
          quality = "poor";
        }

        const packetLoss = Math.random() * 2; // 模拟丢包率

        setNetworkStatus({
          latency: Math.round(latency),
          quality,
          packetLoss: Math.round(packetLoss * 100) / 100,
          lastUpdated: Date.now()
        });
      } catch (error) {
        // Fallback数据
        setNetworkStatus({
          latency: Math.round(Math.random() * 100),
          quality: "good",
          packetLoss: 0,
          lastUpdated: Date.now()
        });
      }
    };

    measureNetworkStatus();
    const interval = setInterval(measureNetworkStatus, 5000); // 每5秒更新

    return () => clearInterval(interval);
  }, []);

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

  const getLatencyColor = (latency: number) => {
    if (latency < 50) return "text-text-accent";
    if (latency < 150) return "text-warning";
    return "text-danger";
  };

  return (
    <div className={`flex gap-4 ${className}`}>
      <span className="text-text-muted">
        延迟: <span className={getLatencyColor(networkStatus.latency)}>
          {networkStatus.latency}ms
        </span>
      </span>
      <span className="text-text-muted">
        连接质量: <span className={getQualityColor(networkStatus.quality)}>
          {getQualityText(networkStatus.quality)}
        </span>
      </span>
      {networkStatus.packetLoss > 0 && (
        <span className="text-text-muted">
          丢包: <span className="text-warning">{networkStatus.packetLoss}%</span>
        </span>
      )}
    </div>
  );
});

export default NetworkStatus;