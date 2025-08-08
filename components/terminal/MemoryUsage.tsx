"use client";

import React, { useState, useEffect } from "react";

interface MemoryUsageData {
  used: number;
  total: number;
  available: number;
  percentage: number;
  lastUpdated: number;
}

interface MemoryUsageProps {
  className?: string;
  detailed?: boolean;
}

export const MemoryUsage: React.FC<MemoryUsageProps> = ({ 
  className, 
  detailed = false 
}) => {
  const [memoryUsage, setMemoryUsage] = useState<MemoryUsageData>({
    used: 0,
    total: 0,
    available: 0,
    percentage: 0,
    lastUpdated: Date.now()
  });

  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchMemoryUsage = async () => {
      try {
        // 尝试获取真实内存数据
        const response = await fetch("/api/system/memory");
        if (response.ok) {
          const data = await response.json();
          setMemoryUsage({
            used: data.used,
            total: data.total,
            available: data.available,
            percentage: data.percentage,
            lastUpdated: Date.now()
          });
        } else {
          // Fallback到模拟数据
          const total = 16384; // 16GB
          const used = Math.random() * total * 0.8; // 最多使用80%
          const available = total - used;
          const percentage = (used / total) * 100;
          
          setMemoryUsage({
            used: Math.round(used),
            total,
            available: Math.round(available),
            percentage: Math.round(percentage * 100) / 100,
            lastUpdated: Date.now()
          });
        }
      } catch (error) {
        // Fallback数据
        const total = 16384;
        const used = Math.random() * total * 0.8;
        const available = total - used;
        const percentage = (used / total) * 100;
        
        setMemoryUsage({
          used: Math.round(used),
          total,
          available: Math.round(available),
          percentage: Math.round(percentage * 100) / 100,
          lastUpdated: Date.now()
        });
      } finally {
        setIsLoading(false);
      }
    };

    fetchMemoryUsage();
    const interval = setInterval(fetchMemoryUsage, 2000); // 每2秒更新

    return () => clearInterval(interval);
  }, []);

  const getUsageColor = (percentage: number) => {
    if (percentage < 60) return "text-text-accent";
    if (percentage < 85) return "text-warning";
    return "text-danger";
  };

  const formatMemory = (mb: number) => {
    if (mb > 1024) {
      return (mb / 1024).toFixed(1) + "GB";
    }
    return mb.toFixed(0) + "MB";
  };

  if (isLoading) {
    return (
      <div className={className}>
        <span className="text-text-muted">内存: --</span>
      </div>
    );
  }

  if (detailed) {
    return (
      <div className={`flex gap-4 ${className}`}>
        <span className="text-text-muted">
          内存: <span className={getUsageColor(memoryUsage.percentage)}>
            {formatMemory(memoryUsage.used)}/{formatMemory(memoryUsage.total)}
          </span>
        </span>
        <span className="text-text-muted">
          使用率: <span className={getUsageColor(memoryUsage.percentage)}>
            {memoryUsage.percentage.toFixed(1)}%
          </span>
        </span>
        <span className="text-text-muted">
          可用: <span className="text-text-accent">
            {formatMemory(memoryUsage.available)}
          </span>
        </span>
      </div>
    );
  }

  return (
    <div className={className}>
      <span className="text-text-muted">
        内存: <span className={getUsageColor(memoryUsage.percentage)}>
          {memoryUsage.percentage.toFixed(1)}%
        </span>
      </span>
    </div>
  );
};

export default MemoryUsage;