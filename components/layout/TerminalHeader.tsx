"use client";

import React from "react";
import SystemMetrics from "../terminal/SystemMetrics";
import MarketStatus from "../terminal/MarketStatus";
import ConnectionMonitor from "../terminal/ConnectionMonitor";
import RealTimeClock from "../terminal/RealTimeClock";
import APIUsageMonitor from "../terminal/APIUsageMonitor";

interface TerminalHeaderProps {
  testMode?: "desktop" | "tablet" | "mobile";
  className?: string;
}

export const TerminalHeader: React.FC<TerminalHeaderProps> = ({ 
  testMode = "desktop",
  className 
}) => {
  return (
    <header className={`
      bg-gradient-to-b from-terminal-elevated to-terminal-dark 
      border-b border-border-primary flex items-center justify-between 
      px-4 text-xs h-[40px] font-mono
      ${className}
    `}>
      <div className="flex items-center gap-6">
        <div className="text-text-accent font-bold tracking-wider">
          足球卡牌分析终端 v2.1.0
        </div>
        {testMode !== "mobile" && (
          <div className="flex gap-4">
            <SystemMetrics />
            <MarketStatus />
            <ConnectionMonitor />
            <APIUsageMonitor />
          </div>
        )}
      </div>
      
      <div className="flex items-center gap-6">
        {testMode !== "mobile" && (
          <div className="flex gap-6 text-text-muted">
            <span>投资组合: <span className="text-text-accent">€756,231.45</span></span>
            <span>盈亏: <span className="text-success">+€12,431.67</span></span>
            <span>收益率: <span className="text-success">+1.67%</span></span>
            <span>警报: <span className="text-warning">5</span></span>
          </div>
        )}
        <RealTimeClock />
      </div>
    </header>
  );
};

export default TerminalHeader;