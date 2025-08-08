"use client";

import React, { useState, useEffect } from "react";

interface MarketStatusData {
  isOpen: boolean;
  nextEvent: string;
  timeToNext: string;
  region: string;
  lastUpdated: number;
}

interface MarketStatusProps {
  className?: string;
}

export const MarketStatus: React.FC<MarketStatusProps> = ({ className }) => {
  const [marketStatus, setMarketStatus] = useState<MarketStatusData>({
    isOpen: false,
    nextEvent: "",
    timeToNext: "",
    region: "欧洲",
    lastUpdated: Date.now()
  });

  useEffect(() => {
    const updateMarketStatus = () => {
      const now = new Date();
      const utcHours = now.getUTCHours();
      
      // 简化的市场开放时间逻辑 (UTC时间)
      // 欧洲市场大致在UTC 8:00-20:00开放
      const isMarketOpen = utcHours >= 8 && utcHours < 20;
      
      let nextEvent: string;
      let timeToNext: string;
      
      if (isMarketOpen) {
        nextEvent = "市场关闭";
        const closeTime = new Date(now);
        closeTime.setUTCHours(20, 0, 0, 0);
        if (closeTime <= now) {
          closeTime.setUTCDate(closeTime.getUTCDate() + 1);
        }
        timeToNext = Math.ceil((closeTime.getTime() - now.getTime()) / (1000 * 60 * 60)) + "小时";
      } else {
        nextEvent = "市场开放";
        const openTime = new Date(now);
        openTime.setUTCHours(8, 0, 0, 0);
        if (openTime <= now) {
          openTime.setUTCDate(openTime.getUTCDate() + 1);
        }
        timeToNext = Math.ceil((openTime.getTime() - now.getTime()) / (1000 * 60 * 60)) + "小时";
      }

      setMarketStatus({
        isOpen: isMarketOpen,
        nextEvent,
        timeToNext,
        region: "欧洲",
        lastUpdated: Date.now()
      });
    };

    updateMarketStatus();
    const interval = setInterval(updateMarketStatus, 60000); // 每分钟更新

    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (isOpen: boolean) => {
    return isOpen ? "text-text-accent" : "text-text-muted";
  };

  const getStatusText = (isOpen: boolean) => {
    return isOpen ? "开放" : "关闭";
  };

  return (
    <div className={`flex gap-4 ${className}`}>
      <span className="text-text-muted">
        市场: <span className={getStatusColor(marketStatus.isOpen)}>
          {getStatusText(marketStatus.isOpen)}
        </span>
      </span>
      <span className="text-text-muted text-xs">
        {marketStatus.nextEvent}: {marketStatus.timeToNext}
      </span>
    </div>
  );
};

export default MarketStatus;