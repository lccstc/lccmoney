"use client";

import { useState, useEffect, useMemo, useCallback } from 'react';

/**
 * 响应式布局模式类型定义
 */
export type ResponsiveMode = 'mobile' | 'tablet' | 'laptop' | 'desktop' | 'ultrawide';

/**
 * 信息密度模式类型定义  
 */
export type DensityMode = 'compact' | 'normal' | 'comfortable';

/**
 * 布局配置接口
 */
export interface LayoutConfig {
  leftPanel: number;
  rightPanel: number;
  contentPadding: number;
  fontSize: number;
}

/**
 * 响应式布局Hook返回值接口
 */
export interface ResponsiveLayoutReturn {
  currentMode: ResponsiveMode;
  dimensions: { width: number; height: number };
  densityMode: DensityMode;
  layoutConfig: LayoutConfig;
  setDensityMode: (mode: DensityMode) => void;
  // 便捷判断函数
  isMobile: boolean;
  isTablet: boolean;
  isLaptop: boolean;
  isDesktop: boolean;
  isUltrawide: boolean;
  isTouchDevice: boolean;
  // 显示相关判断
  showLeftPanel: boolean;
  showRightPanel: boolean;
  showThreeColumns: boolean;
  // 工具函数
  getResponsiveClass: (classes: Record<ResponsiveMode, string>) => string;
  getBreakpoint: () => string;
  getGridColumns: (minWidth?: number) => number;
  getVisibility: (priority?: 'high' | 'medium' | 'low') => boolean;
  getAdaptiveFontSize: (variant?: 'xs' | 'sm' | 'base' | 'lg' | 'xl') => string;
  getAdaptiveSpacing: (size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl') => number;
}

/**
 * 专业终端响应式布局Hook
 * 支持5种设备模式和3种信息密度级别
 */
export const useResponsiveLayout = (): ResponsiveLayoutReturn => {
  const [currentMode, setCurrentMode] = useState<ResponsiveMode>('desktop');
  const [dimensions, setDimensions] = useState({ width: 1920, height: 1080 });
  const [densityMode, setDensityMode] = useState<DensityMode>('normal');

  useEffect(() => {
    const handleResize = () => {
      const width = window.innerWidth;
      const height = window.innerHeight;
      setDimensions({ width, height });

      // 响应式断点检测 - 与Tailwind配置保持一致
      if (width < 768) {
        setCurrentMode('mobile');
        setDensityMode('compact');
      } else if (width >= 768 && width < 1024) {
        setCurrentMode('tablet');
        setDensityMode('compact');
      } else if (width >= 1024 && width < 1366) {
        setCurrentMode('laptop');
        setDensityMode('normal');
      } else if (width >= 1366 && width < 2560) {
        setCurrentMode('desktop');
        setDensityMode('normal');
      } else {
        setCurrentMode('ultrawide');
        setDensityMode('comfortable');
      }
    };

    // 初始化和事件监听
    handleResize();
    window.addEventListener('resize', handleResize, { passive: true });
    
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // 布局配置计算
  const layoutConfig = useMemo((): LayoutConfig => {
    const configs: Record<ResponsiveMode, LayoutConfig> = {
      mobile: { leftPanel: 0, rightPanel: 0, contentPadding: 12, fontSize: 10 },
      tablet: { leftPanel: 240, rightPanel: 0, contentPadding: 16, fontSize: 10 },
      laptop: { leftPanel: 240, rightPanel: 280, contentPadding: 16, fontSize: 11 },
      desktop: { leftPanel: 280, rightPanel: 320, contentPadding: 20, fontSize: 11 },
      ultrawide: { leftPanel: 300, rightPanel: 360, contentPadding: 24, fontSize: 12 }
    };
    
    return configs[currentMode];
  }, [currentMode]);

  // 便捷判断函数
  const isMobile = currentMode === 'mobile';
  const isTablet = currentMode === 'tablet';
  const isLaptop = currentMode === 'laptop';
  const isDesktop = currentMode === 'desktop';
  const isUltrawide = currentMode === 'ultrawide';

  // 显示相关判断
  const showLeftPanel = currentMode !== 'mobile';
  const showRightPanel = currentMode !== 'mobile' && currentMode !== 'tablet';
  const showThreeColumns = isLaptop || isDesktop || isUltrawide;

  // 响应式类名工具函数
  const getResponsiveClass = useCallback((classes: Record<ResponsiveMode, string>): string => {
    return classes[currentMode] || classes.desktop || '';
  }, [currentMode]);

  // 获取当前断点标识
  const getBreakpoint = useCallback((): string => {
    const breakpoints = {
      mobile: 'terminal-sm',
      tablet: 'terminal-sm',
      laptop: 'terminal-lg',
      desktop: 'terminal-xl',
      ultrawide: 'terminal-2xl'
    };
    return breakpoints[currentMode];
  }, [currentMode]);

  // 获取自适应的列数（用于网格布局）
  const getGridColumns = useCallback((minWidth: number = 200): number => {
    const availableWidth = dimensions.width - (layoutConfig.leftPanel + layoutConfig.rightPanel + layoutConfig.contentPadding * 2);
    const maxColumns = Math.floor(availableWidth / minWidth);
    return Math.max(1, Math.min(maxColumns, 6));
  }, [dimensions.width, layoutConfig]);

  // 获取组件可见性（基于优先级）
  const getVisibility = useCallback((priority: 'high' | 'medium' | 'low' = 'medium'): boolean => {
    switch (currentMode) {
      case 'mobile':
        return priority === 'high';
      case 'tablet':
        return priority !== 'low';
      default:
        return true;
    }
  }, [currentMode]);

  // 获取自适应字体大小
  const getAdaptiveFontSize = useCallback((variant: 'xs' | 'sm' | 'base' | 'lg' | 'xl' = 'base'): string => {
    const fontSizes = {
      mobile: { xs: 'text-[10px]', sm: 'text-xs', base: 'text-sm', lg: 'text-base', xl: 'text-lg' },
      tablet: { xs: 'text-xs', sm: 'text-sm', base: 'text-base', lg: 'text-lg', xl: 'text-xl' },
      laptop: { xs: 'text-xs', sm: 'text-sm', base: 'text-base', lg: 'text-lg', xl: 'text-xl' },
      desktop: { xs: 'text-xs', sm: 'text-sm', base: 'text-base', lg: 'text-lg', xl: 'text-xl' },
      ultrawide: { xs: 'text-sm', sm: 'text-base', base: 'text-lg', lg: 'text-xl', xl: 'text-2xl' }
    };
    return fontSizes[currentMode][variant];
  }, [currentMode]);

  // 获取自适应间距
  const getAdaptiveSpacing = useCallback((size: 'xs' | 'sm' | 'md' | 'lg' | 'xl' = 'md'): number => {
    const spacingMap = {
      mobile: { xs: 2, sm: 4, md: 8, lg: 12, xl: 16 },
      tablet: { xs: 3, sm: 6, md: 12, lg: 18, xl: 24 },
      laptop: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
      desktop: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
      ultrawide: { xs: 6, sm: 12, md: 24, lg: 36, xl: 48 }
    };
    return spacingMap[currentMode][size];
  }, [currentMode]);

  // 判断是否为触摸设备
  const isTouchDevice = isMobile || isTablet;

  return {
    currentMode,
    dimensions,
    densityMode,
    layoutConfig,
    setDensityMode,
    isMobile,
    isTablet,
    isLaptop,
    isDesktop,
    isUltrawide,
    isTouchDevice,
    showLeftPanel,
    showRightPanel,
    showThreeColumns,
    getResponsiveClass,
    getBreakpoint,
    getGridColumns,
    getVisibility,
    getAdaptiveFontSize,
    getAdaptiveSpacing
  };
};