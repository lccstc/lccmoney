"use client";

import { useState, useEffect, useRef, useCallback } from "react";

interface APICallRecord {
  endpoint: string;
  method: string;
  responseTime: number;
  status: number;
  timestamp: number;
}

interface APIUsageStats {
  totalCalls: number;
  callsPerMinute: number;
  averageResponseTime: number;
  errorRate: number;
  quotaUsage: number;
  quotaLimit: number;
  lastUpdated: number;
}

interface UseAPIMonitoringReturn {
  stats: APIUsageStats;
  recentCalls: APICallRecord[];
  addCall: (call: Omit<APICallRecord, "timestamp">) => void;
  resetStats: () => void;
}

export const useAPIMonitoring = (): UseAPIMonitoringReturn => {
  const [stats, setStats] = useState<APIUsageStats>({
    totalCalls: 0,
    callsPerMinute: 0,
    averageResponseTime: 0,
    errorRate: 0,
    quotaUsage: 0,
    quotaLimit: 1000, // 默认限额
    lastUpdated: Date.now()
  });

  const [recentCalls, setRecentCalls] = useState<APICallRecord[]>([]);
  const callHistoryRef = useRef<APICallRecord[]>([]);

  const addCall = useCallback((call: Omit<APICallRecord, "timestamp">) => {
    const newCall: APICallRecord = {
      ...call,
      timestamp: Date.now()
    };

    callHistoryRef.current.push(newCall);
    setRecentCalls(prev => [...prev.slice(-9), newCall]); // 保留最近10个调用

    // 清理超过1小时的历史记录
    const oneHourAgo = Date.now() - 60 * 60 * 1000;
    callHistoryRef.current = callHistoryRef.current.filter(
      call => call.timestamp > oneHourAgo
    );
  }, []);

  const resetStats = useCallback(() => {
    callHistoryRef.current = [];
    setRecentCalls([]);
    setStats(prev => ({
      ...prev,
      totalCalls: 0,
      callsPerMinute: 0,
      averageResponseTime: 0,
      errorRate: 0,
      quotaUsage: 0,
      lastUpdated: Date.now()
    }));
  }, []);

  const calculateStats = useCallback(() => {
    const now = Date.now();
    const oneMinuteAgo = now - 60 * 1000;
    const calls = callHistoryRef.current;
    
    const recentCallsInMinute = calls.filter(call => call.timestamp > oneMinuteAgo);
    const totalCalls = calls.length;
    
    const averageResponseTime = totalCalls > 0 
      ? calls.reduce((sum, call) => sum + call.responseTime, 0) / totalCalls
      : 0;

    const errorCalls = calls.filter(call => call.status >= 400);
    const errorRate = totalCalls > 0 ? (errorCalls.length / totalCalls) * 100 : 0;

    setStats(prevStats => ({
      totalCalls,
      callsPerMinute: recentCallsInMinute.length,
      averageResponseTime: Math.round(averageResponseTime),
      errorRate: Math.round(errorRate * 100) / 100,
      quotaUsage: Math.min(totalCalls, prevStats.quotaLimit),
      quotaLimit: prevStats.quotaLimit,
      lastUpdated: now
    }));
  }, []);

  useEffect(() => {
    // 定期计算统计数据
    const interval = setInterval(calculateStats, 1000);
    return () => clearInterval(interval);
  }, [calculateStats]);

  useEffect(() => {
    // 模拟一些API调用用于演示
    const demoInterval = setInterval(() => {
      if (Math.random() < 0.3) { // 30%概率模拟API调用
        const endpoints = ["/api/players", "/api/cards", "/api/auctions", "/api/portfolio"];
        const methods = ["GET", "POST", "PUT"];
        const statuses = [200, 200, 200, 201, 400, 500]; // 大部分成功
        
        addCall({
          endpoint: endpoints[Math.floor(Math.random() * endpoints.length)],
          method: methods[Math.floor(Math.random() * methods.length)],
          responseTime: Math.random() * 1000 + 50, // 50-1050ms
          status: statuses[Math.floor(Math.random() * statuses.length)]
        });
      }
    }, 3000);

    return () => clearInterval(demoInterval);
  }, [addCall]);

  return {
    stats,
    recentCalls,
    addCall,
    resetStats
  };
};