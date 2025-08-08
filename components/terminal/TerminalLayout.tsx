"use client";

/**
 * TerminalLayout - 专业交易终端主布局组件
 * 实现三栏专业布局系统，支持响应式适配
 */

import React from "react";
import { cn } from "@/lib/utils";
import { TerminalHeader } from "@/components/layout/TerminalHeader";
import { TerminalSidebar } from "@/components/layout/TerminalSidebar";
import { TerminalContent } from "@/components/layout/TerminalContent";
import { TerminalStatusBar } from "@/components/layout/TerminalStatusBar";
import { useResponsiveLayout } from "@/hooks/useResponsiveLayout";

interface TerminalLayoutProps {
  children: React.ReactNode;
  leftPanel?: React.ReactNode;
  rightPanel?: React.ReactNode;
  className?: string;
}

export const TerminalLayout: React.FC<TerminalLayoutProps> = ({
  children,
  leftPanel,
  rightPanel,
  className
}) => {
  return (
    <div className={cn(
      "h-screen bg-terminal-black text-text-primary font-mono",
      "grid grid-rows-[40px_1fr_24px]",
      // 移动端: 单栏布局
      "grid-cols-1",
      // 平板端: 双栏布局 (240px + 主内容)
      "terminal-sm:grid-cols-[240px_1fr]",
      // 桌面端: 三栏布局 (280px + 主内容 + 320px)
      "terminal-md:grid-cols-[280px_1fr_320px]",
      // 笔记本端(1366px): 紧凑三栏布局 (240px + 主内容 + 280px) 
      "terminal-lg:grid-cols-[240px_1fr_280px]",
      // 大屏显示器(1920px): 标准三栏布局 (280px + 主内容 + 320px)
      "terminal-xl:grid-cols-[280px_1fr_320px]",
      // 超宽屏(2560px): 增强三栏布局 (300px + 主内容 + 360px)
      "terminal-2xl:grid-cols-[300px_1fr_360px]",
      className
    )}>
      {/* 顶部状态栏 - 40px */}
      <TerminalHeader className="col-span-full" />
      
      {/* 主工作区域 */}
      <div className="flex overflow-hidden col-span-full relative">
        {/* 左侧面板 - 响应式宽度: 隐藏(移动) / 240px(平板+笔记本) / 280px(桌面) / 300px(超宽屏) */}
        {leftPanel && (
          <div className="hidden terminal-sm:block w-full terminal-sm:w-[240px] terminal-xl:w-[280px] terminal-2xl:w-[300px] flex-shrink-0">
            <TerminalSidebar position="left">
              {leftPanel}
            </TerminalSidebar>
          </div>
        )}
        
        {/* 主内容区域 */}
        <TerminalContent className="flex-1">
          {children}
        </TerminalContent>
        
        {/* 右侧面板 - 响应式宽度: 隐藏(移动+平板) / 280px(笔记本) / 320px(桌面) / 360px(超宽屏) */}
        {rightPanel && (
          <div className="hidden terminal-md:block w-full terminal-md:w-[320px] terminal-lg:w-[280px] terminal-xl:w-[320px] terminal-2xl:w-[360px] flex-shrink-0">
            <TerminalSidebar position="right">
              {rightPanel}
            </TerminalSidebar>
          </div>
        )}
      </div>
      
      {/* 底部状态栏 - 24px */}
      <TerminalStatusBar className="col-span-full" />
    </div>
  );
};

// 重新导出useResponsiveLayout Hook以保持向后兼容
export { useResponsiveLayout } from '@/hooks/useResponsiveLayout';

export default TerminalLayout;