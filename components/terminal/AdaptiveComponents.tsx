"use client";

import React from 'react';
import { cn } from '@/lib/utils';
import { useResponsiveLayout } from '@/hooks/useResponsiveLayout';

// 自适应容器组件
interface AdaptiveContainerProps {
  children: React.ReactNode;
  className?: string;
  priority?: 'high' | 'medium' | 'low'; // 优先级决定在小屏幕上是否隐藏
}

export const AdaptiveContainer: React.FC<AdaptiveContainerProps> = ({
  children,
  className,
  priority = 'medium'
}) => {
  const { currentMode, layoutConfig } = useResponsiveLayout();

  const getVisibility = () => {
    if (currentMode === 'mobile') {
      return priority === 'high' ? 'block' : 'hidden';
    }
    if (currentMode === 'tablet') {
      return priority === 'low' ? 'hidden' : 'block';
    }
    return 'block';
  };

  return (
    <div
      className={cn(
        getVisibility(),
        className
      )}
      style={{ padding: `${layoutConfig.contentPadding}px` }}
    >
      {children}
    </div>
  );
};

// 自适应文本组件
interface AdaptiveTextProps {
  children: React.ReactNode;
  variant?: 'title' | 'body' | 'caption' | 'label';
  className?: string;
}

export const AdaptiveText: React.FC<AdaptiveTextProps> = React.memo(({
  children,
  variant = 'body',
  className
}) => {
  const { currentMode, densityMode } = useResponsiveLayout();

  const getTextSizeClass = () => {
    const sizes = {
      title: {
        mobile: 'text-base font-bold',
        tablet: 'text-lg font-bold',
        laptop: 'text-xl font-bold',
        desktop: 'text-xl font-bold',
        ultrawide: 'text-2xl font-bold'
      },
      body: {
        mobile: 'text-xs',
        tablet: 'text-sm',
        laptop: 'text-sm',
        desktop: 'text-sm',
        ultrawide: 'text-base'
      },
      caption: {
        mobile: 'text-[10px]',
        tablet: 'text-xs',
        laptop: 'text-xs',
        desktop: 'text-xs',
        ultrawide: 'text-sm'
      },
      label: {
        mobile: 'text-xs font-bold',
        tablet: 'text-sm font-bold',
        laptop: 'text-sm font-bold',
        desktop: 'text-sm font-bold',
        ultrawide: 'text-base font-bold'
      }
    };

    return sizes[variant][currentMode];
  };

  const getLineHeight = () => {
    switch (densityMode) {
      case 'compact': return 'leading-tight';
      case 'normal': return 'leading-normal';
      case 'comfortable': return 'leading-relaxed';
      default: return 'leading-normal';
    }
  };

  return (
    <span className={cn(
      getTextSizeClass(),
      getLineHeight(),
      'font-mono text-text-primary',
      className
    )}>
      {children}
    </span>
  );
});

// 自适应网格组件
interface AdaptiveGridProps {
  children: React.ReactNode;
  className?: string;
  minItemWidth?: number; // 每个网格项的最小宽度(px)
}

export const AdaptiveGrid: React.FC<AdaptiveGridProps> = ({
  children,
  className,
  minItemWidth = 200
}) => {
  const { dimensions } = useResponsiveLayout();

  const getGridColumns = () => {
    const availableWidth = dimensions.width - 100; // 留出边距空间
    const maxColumns = Math.floor(availableWidth / minItemWidth);
    return Math.max(1, Math.min(maxColumns, 6)); // 最少1列，最多6列
  };

  return (
    <div
      className={cn('grid gap-4', className)}
      style={{
        gridTemplateColumns: `repeat(${getGridColumns()}, 1fr)`
      }}
    >
      {children}
    </div>
  );
};

// 自适应按钮组件
interface AdaptiveButtonProps {
  children: React.ReactNode;
  onClick?: () => void;
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export const AdaptiveButton: React.FC<AdaptiveButtonProps> = React.memo(({
  children,
  onClick,
  variant = 'secondary',
  size = 'md',
  className
}) => {
  const { isTablet, isMobile } = useResponsiveLayout();

  const getButtonSize = () => {
    const isTouchDevice = isTablet || isMobile;
    
    if (isTouchDevice) {
      // 触摸设备使用更大的按钮
      switch (size) {
        case 'sm': return 'min-h-[40px] px-4 py-2 text-sm';
        case 'md': return 'min-h-[48px] px-6 py-3 text-sm';
        case 'lg': return 'min-h-[52px] px-8 py-4 text-base';
      }
    } else {
      // 桌面设备使用标准尺寸
      switch (size) {
        case 'sm': return 'h-8 px-3 py-1 text-xs';
        case 'md': return 'h-10 px-4 py-2 text-sm';
        case 'lg': return 'h-12 px-6 py-3 text-base';
      }
    }
  };

  const getVariantStyles = () => {
    const baseStyles = 'font-mono font-bold transition-colors rounded border';
    
    switch (variant) {
      case 'primary':
        return `${baseStyles} bg-text-accent text-terminal-black border-text-accent hover:bg-text-accent/90`;
      case 'secondary':
        return `${baseStyles} bg-terminal-panel text-text-primary border-border-primary hover:bg-terminal-elevated`;
      case 'ghost':
        return `${baseStyles} bg-transparent text-text-primary border-transparent hover:bg-terminal-elevated`;
      default:
        return baseStyles;
    }
  };

  return (
    <button
      onClick={onClick}
      className={cn(
        getButtonSize(),
        getVariantStyles(),
        isTablet || isMobile ? 'touch-button' : '',
        className
      )}
    >
      {children}
    </button>
  );
});

// 自适应间距组件
interface AdaptiveSpacingProps {
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  direction?: 'vertical' | 'horizontal' | 'both';
}

export const AdaptiveSpacing: React.FC<AdaptiveSpacingProps> = ({
  size = 'md',
  direction = 'vertical'
}) => {
  const { currentMode } = useResponsiveLayout();

  const getSpacing = () => {
    const spacingMap = {
      mobile: { xs: 2, sm: 4, md: 8, lg: 12, xl: 16 },
      tablet: { xs: 3, sm: 6, md: 12, lg: 18, xl: 24 },
      laptop: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
      desktop: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 },
      ultrawide: { xs: 6, sm: 12, md: 24, lg: 36, xl: 48 }
    };

    return spacingMap[currentMode][size];
  };

  const spacing = getSpacing();

  const getStyles = () => {
    switch (direction) {
      case 'vertical':
        return { height: spacing };
      case 'horizontal':
        return { width: spacing };
      case 'both':
        return { width: spacing, height: spacing };
      default:
        return { height: spacing };
    }
  };

  return <div style={getStyles()} />;
};

export default {
  AdaptiveContainer,
  AdaptiveText,
  AdaptiveGrid,
  AdaptiveButton,
  AdaptiveSpacing
};