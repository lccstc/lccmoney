"use client";

import React from "react";
import { cn } from "@/lib/utils";
import { useResponsiveLayout } from "@/hooks/useResponsiveLayout";

interface TerminalSidebarProps {
  children: React.ReactNode;
  position: "left" | "right";
  width?: string;
  className?: string;
}

export const TerminalSidebar: React.FC<TerminalSidebarProps> = ({
  children,
  position,
  width,
  className
}) => {
  const { layoutConfig, currentMode, densityMode } = useResponsiveLayout();

  const getResponsiveWidth = () => {
    if (width) return width;
    
    const baseWidth = position === "left" ? layoutConfig.leftPanel : layoutConfig.rightPanel;
    return `w-[${baseWidth}px]`;
  };

  const getResponsivePadding = () => {
    switch (currentMode) {
      case 'mobile': return 'p-2';
      case 'tablet': return 'p-3';
      case 'laptop': return 'p-3'; 
      case 'desktop': return 'p-4';
      case 'ultrawide': return 'p-5';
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
    <aside className={cn(
      "bg-terminal-dark overflow-y-auto flex-shrink-0 border-border-primary",
      getResponsiveWidth(),
      position === "left" ? "border-r" : "border-l",
      className
    )}>
      <div className={cn(
        "font-mono",
        getResponsivePadding(),
        getDensityClass()
      )}>
        {children}
      </div>
    </aside>
  );
};

export default TerminalSidebar;