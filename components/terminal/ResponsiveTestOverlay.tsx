"use client";

import React from 'react';
import { useResponsiveLayout } from '@/hooks/useResponsiveLayout';

interface ResponsiveTestOverlayProps {
  enabled?: boolean;
}

/**
 * 响应式测试覆盖层组件
 * 在开发阶段显示当前屏幕尺寸和响应式状态信息
 */
export const ResponsiveTestOverlay: React.FC<ResponsiveTestOverlayProps> = ({
  enabled = false
}) => {
  const {
    currentMode,
    dimensions,
    densityMode,
    layoutConfig,
    getBreakpoint
  } = useResponsiveLayout();

  if (!enabled) return null;

  return (
    <div className="fixed top-4 right-4 z-50 bg-warning text-terminal-black p-3 rounded border border-border-accent shadow-lg font-mono text-xs">
      <div className="font-bold mb-2">响应式调试信息</div>
      <div className="space-y-1">
        <div>当前模式: <span className="font-bold">{currentMode}</span></div>
        <div>屏幕尺寸: <span className="font-bold">{dimensions.width} × {dimensions.height}</span></div>
        <div>信息密度: <span className="font-bold">{densityMode}</span></div>
        <div>断点标识: <span className="font-bold">{getBreakpoint()}</span></div>
        <div className="border-t border-terminal-black pt-2 mt-2">
          <div>左面板: <span className="font-bold">{layoutConfig.leftPanel}px</span></div>
          <div>右面板: <span className="font-bold">{layoutConfig.rightPanel}px</span></div>
          <div>内容边距: <span className="font-bold">{layoutConfig.contentPadding}px</span></div>
          <div>字体大小: <span className="font-bold">{layoutConfig.fontSize}px</span></div>
        </div>
      </div>
    </div>
  );
};

export default ResponsiveTestOverlay;