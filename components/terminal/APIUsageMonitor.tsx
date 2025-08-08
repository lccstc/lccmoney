"use client";

import React from "react";
import { useAPIMonitoring } from "../../hooks/useAPIMonitoring";

interface APIUsageMonitorProps {
  className?: string;
  detailed?: boolean;
}

export const APIUsageMonitor: React.FC<APIUsageMonitorProps> = ({ 
  className, 
  detailed = false 
}) => {
  const { stats } = useAPIMonitoring();

  const getQuotaColor = (usage: number, limit: number) => {
    const percentage = (usage / limit) * 100;
    if (percentage < 70) return "text-text-accent";
    if (percentage < 90) return "text-warning";
    return "text-danger";
  };

  const getErrorRateColor = (errorRate: number) => {
    if (errorRate < 1) return "text-text-accent";
    if (errorRate < 5) return "text-warning";
    return "text-danger";
  };

  const getResponseTimeColor = (responseTime: number) => {
    if (responseTime < 200) return "text-text-accent";
    if (responseTime < 500) return "text-warning";
    return "text-danger";
  };

  const formatQuotaPercentage = (usage: number, limit: number) => {
    return Math.round((usage / limit) * 100);
  };

  if (detailed) {
    return (
      <div className={`flex gap-4 ${className}`}>
        <span className="text-text-muted">
          API配额: <span className={getQuotaColor(stats.quotaUsage, stats.quotaLimit)}>
            {stats.quotaUsage}/{stats.quotaLimit} ({formatQuotaPercentage(stats.quotaUsage, stats.quotaLimit)}%)
          </span>
        </span>
        <span className="text-text-muted">
          调用率: <span className="text-text-accent">
            {stats.callsPerMinute}/分钟
          </span>
        </span>
        <span className="text-text-muted">
          响应时间: <span className={getResponseTimeColor(stats.averageResponseTime)}>
            {stats.averageResponseTime}ms
          </span>
        </span>
        <span className="text-text-muted">
          错误率: <span className={getErrorRateColor(stats.errorRate)}>
            {stats.errorRate}%
          </span>
        </span>
      </div>
    );
  }

  return (
    <div className={`flex gap-4 ${className}`}>
      <span className="text-text-muted">
        API: <span className={getQuotaColor(stats.quotaUsage, stats.quotaLimit)}>
          {formatQuotaPercentage(stats.quotaUsage, stats.quotaLimit)}%
        </span>
      </span>
      <span className="text-text-muted">
        调用: <span className="text-text-accent">{stats.callsPerMinute}/分</span>
      </span>
    </div>
  );
};

export default APIUsageMonitor;