"use client";

import React from "react";
import { cn } from "@/lib/utils";
import { useResponsiveLayout } from "@/hooks/useResponsiveLayout";

interface TerminalContentProps {
  children: React.ReactNode;
  className?: string;
  scrollable?: boolean;
}

export const TerminalContent: React.FC<TerminalContentProps> = ({
  children,
  className,
  scrollable = true
}) => {
  const { layoutConfig, currentMode, densityMode } = useResponsiveLayout();

  const getResponsivePadding = () => {
    switch (currentMode) {
      case 'mobile': return 'p-2';
      case 'tablet': return 'p-3';
      case 'laptop': return 'p-4';
      case 'desktop': return 'p-4';
      case 'ultrawide': return 'p-6';
      default: return 'p-4';
    }
  };

  const getDensityClass = () => {
    switch (densityMode) {
      case 'compact': return 'text-terminal-xs leading-tight';
      case 'normal': return 'text-terminal-sm leading-normal';
      case 'comfortable': return 'text-terminal-base leading-relaxed';
      default: return 'text-terminal-sm leading-normal';
    }
  };

  return (
    <main className={cn(
      "bg-terminal-black flex-1 font-mono",
      scrollable && "overflow-y-auto",
      className
    )}>
      <div className={cn(
        "text-text-primary",
        getResponsivePadding(),
        getDensityClass()
      )}>
        {children}
      </div>
    </main>
  );
};

export default TerminalContent;