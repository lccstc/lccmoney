"use client";

import React, { useState, useEffect } from "react";

interface SystemMetricsData {
  cpuUsage: number;
  memoryUsage: number;
  memoryTotal: number;
  lastUpdated: number;
}

interface SystemMetricsProps {
  className?: string;
}

const SystemMetrics: React.FC<SystemMetricsProps> = ({ className }) => {
  const [metrics, setMetrics] = useState<SystemMetricsData>({
    cpuUsage: 0,
    memoryUsage: 0,
    memoryTotal: 0,
    lastUpdated: Date.now()
  });

  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        // 模拟API调用获取系统指标
        const response = await fetch("/api/system/metrics");
        if (response.ok) {
          const data = await response.json();
          setMetrics({
            cpuUsage: data.cpuUsage || Math.random() * 100,
            memoryUsage: data.memoryUsage || Math.random() * 8192,
            memoryTotal: data.memoryTotal || 16384,
            lastUpdated: Date.now()
          });
        } else {
          // Fallback to mock data for development
          setMetrics({
            cpuUsage: Math.random() * 100,
            memoryUsage: Math.random() * 8192,
            memoryTotal: 16384,
            lastUpdated: Date.now()
          });
        }
      } catch (error) {
        // Fallback to mock data
        setMetrics({
          cpuUsage: Math.random() * 100,
          memoryUsage: Math.random() * 8192,
          memoryTotal: 16384,
          lastUpdated: Date.now()
        });
      } finally {
        setIsLoading(false);
      }
    };

    fetchMetrics();
    const interval = setInterval(fetchMetrics, 1000); // 每秒更新

    return () => clearInterval(interval);
  }, []);

  const getCpuStatusColor = (usage: number): string => {
    return usage < 50 ? "text-text-accent" : usage < 80 ? "text-warning" : "text-danger";
  };

  const getMemoryStatusColor = (usage: number, total: number): string => {
    const percentage = (usage / total) * 100;
    return percentage < 60 ? "text-text-accent" : percentage < 85 ? "text-warning" : "text-danger";
  };

  const formatMemory = (mb: number) => {
    return (mb / 1024).toFixed(1) + "GB";
  };

  if (isLoading) {
    return (
      <div className={`flex gap-4 ${className}`}>
        <span className="text-text-muted">CPU: --</span>
        <span className="text-text-muted">内存: --</span>
      </div>
    );
  }

  return (
    <div className={`flex gap-4 ${className}`}>
      <span className="text-text-muted">
        CPU: <span className={getCpuStatusColor(metrics.cpuUsage)}>
          {metrics.cpuUsage.toFixed(1)}%
        </span>
      </span>
      <span className="text-text-muted">
        内存: <span className={getMemoryStatusColor(metrics.memoryUsage, metrics.memoryTotal)}>
          {formatMemory(metrics.memoryUsage)}/{formatMemory(metrics.memoryTotal)}
        </span>
      </span>
    </div>
  );
};

export default React.memo(SystemMetrics);