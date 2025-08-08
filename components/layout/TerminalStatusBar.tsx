"use client";

import React from "react";
import NetworkStatus from "../terminal/NetworkStatus";
import MemoryUsage from "../terminal/MemoryUsage";
import LastUpdateTimestamp from "../terminal/LastUpdateTimestamp";
import SystemVersion from "../terminal/SystemVersion";

interface TerminalStatusBarProps {
  testMode?: "desktop" | "tablet" | "mobile";
  className?: string;
}

export const TerminalStatusBar: React.FC<TerminalStatusBarProps> = ({ 
  testMode = "desktop",
  className 
}) => {
  return (
    <footer className={`
      bg-terminal-elevated border-t border-border-primary 
      flex items-center justify-between px-4 text-[10px] 
      text-text-muted h-[24px] font-mono
      ${className}
    `}>
      <div className="flex gap-4 items-center">
        <span className="flex items-center gap-1">
          <div className="w-1.5 h-1.5 rounded-full bg-success"></div>
          API已连接
        </span>
        <span className="flex items-center gap-1">
          <div className="w-1.5 h-1.5 rounded-full bg-success"></div>
          实时数据
        </span>
        {testMode !== "mobile" && (
          <>
            <NetworkStatus />
            <MemoryUsage />
          </>
        )}
      </div>
      
      {testMode !== "mobile" && (
        <div className="flex gap-4 items-center">
          <SystemVersion />
          <LastUpdateTimestamp />
        </div>
      )}
    </footer>
  );
};

export default TerminalStatusBar;