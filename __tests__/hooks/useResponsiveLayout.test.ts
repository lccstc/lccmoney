/**
 * useResponsiveLayout Hook 单元测试
 * 测试响应式布局Hook的各种功能和边界条件
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useResponsiveLayout } from '@/hooks/useResponsiveLayout';

// Mock window.innerWidth和innerHeight
const mockWindowResize = (width: number, height: number = 1080) => {
  Object.defineProperty(window, 'innerWidth', {
    writable: true,
    configurable: true,
    value: width,
  });
  Object.defineProperty(window, 'innerHeight', {
    writable: true,
    configurable: true,
    value: height,
  });

  // 触发resize事件
  act(() => {
    window.dispatchEvent(new Event('resize'));
  });
};

describe('useResponsiveLayout Hook', () => {
  // 在每个测试前重置窗口尺寸
  beforeEach(() => {
    mockWindowResize(1920, 1080);
  });

  afterEach(() => {
    // 清理事件监听器
    window.removeEventListener('resize', vi.fn());
  });

  describe('响应式模式检测', () => {
    it('应该在移动端宽度下检测为mobile模式', () => {
      mockWindowResize(640);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.currentMode).toBe('mobile');
      expect(result.current.isMobile).toBe(true);
      expect(result.current.isTablet).toBe(false);
      expect(result.current.densityMode).toBe('compact');
    });

    it('应该在平板宽度下检测为tablet模式', () => {
      mockWindowResize(900);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.currentMode).toBe('tablet');
      expect(result.current.isTablet).toBe(true);
      expect(result.current.isMobile).toBe(false);
      expect(result.current.densityMode).toBe('compact');
    });

    it('应该在笔记本宽度下检测为laptop模式', () => {
      mockWindowResize(1200);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.currentMode).toBe('laptop');
      expect(result.current.isLaptop).toBe(true);
      expect(result.current.densityMode).toBe('normal');
    });

    it('应该在桌面宽度下检测为desktop模式', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.currentMode).toBe('desktop');
      expect(result.current.isDesktop).toBe(true);
      expect(result.current.densityMode).toBe('normal');
    });

    it('应该在超宽屏宽度下检测为ultrawide模式', () => {
      mockWindowResize(2800);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.currentMode).toBe('ultrawide');
      expect(result.current.isUltrawide).toBe(true);
      expect(result.current.densityMode).toBe('comfortable');
    });
  });

  describe('布局配置', () => {
    it('mobile模式应该有正确的布局配置', () => {
      mockWindowResize(640);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.layoutConfig).toEqual({
        leftPanel: 0,
        rightPanel: 0,
        contentPadding: 12,
        fontSize: 10
      });
    });

    it('tablet模式应该有正确的布局配置', () => {
      mockWindowResize(900);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.layoutConfig).toEqual({
        leftPanel: 240,
        rightPanel: 0,
        contentPadding: 16,
        fontSize: 10
      });
    });

    it('desktop模式应该有正确的布局配置', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.layoutConfig).toEqual({
        leftPanel: 280,
        rightPanel: 320,
        contentPadding: 20,
        fontSize: 11
      });
    });
  });

  describe('面板显示判断', () => {
    it('mobile模式下应该隐藏所有面板', () => {
      mockWindowResize(640);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.showLeftPanel).toBe(false);
      expect(result.current.showRightPanel).toBe(false);
      expect(result.current.showThreeColumns).toBe(false);
    });

    it('tablet模式下应该显示左面板但隐藏右面板', () => {
      mockWindowResize(900);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.showLeftPanel).toBe(true);
      expect(result.current.showRightPanel).toBe(false);
      expect(result.current.showThreeColumns).toBe(false);
    });

    it('desktop模式下应该显示所有面板', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      expect(result.current.showLeftPanel).toBe(true);
      expect(result.current.showRightPanel).toBe(true);
      expect(result.current.showThreeColumns).toBe(true);
    });
  });

  describe('工具函数', () => {
    beforeEach(() => {
      mockWindowResize(1920);
    });

    it('getBreakpoint应该返回正确的断点标识', () => {
      const { result } = renderHook(() => useResponsiveLayout());
      expect(result.current.getBreakpoint()).toBe('terminal-xl');
    });

    it('getGridColumns应该根据可用宽度计算列数', () => {
      const { result } = renderHook(() => useResponsiveLayout());
      const columns = result.current.getGridColumns(250);
      expect(columns).toBeGreaterThan(0);
      expect(columns).toBeLessThanOrEqual(6);
    });

    it('getVisibility应该根据优先级返回正确的可见性', () => {
      // Desktop模式下所有优先级都应该可见
      const { result } = renderHook(() => useResponsiveLayout());
      expect(result.current.getVisibility('high')).toBe(true);
      expect(result.current.getVisibility('medium')).toBe(true);
      expect(result.current.getVisibility('low')).toBe(true);
    });

    it('mobile模式下getVisibility应该只显示高优先级', () => {
      mockWindowResize(640);
      const { result } = renderHook(() => useResponsiveLayout());
      
      expect(result.current.getVisibility('high')).toBe(true);
      expect(result.current.getVisibility('medium')).toBe(false);
      expect(result.current.getVisibility('low')).toBe(false);
    });

    it('getAdaptiveFontSize应该返回正确的字体尺寸类名', () => {
      const { result } = renderHook(() => useResponsiveLayout());
      expect(result.current.getAdaptiveFontSize('base')).toBe('text-base');
      expect(result.current.getAdaptiveFontSize('lg')).toBe('text-lg');
    });

    it('getAdaptiveSpacing应该返回正确的间距值', () => {
      const { result } = renderHook(() => useResponsiveLayout());
      expect(result.current.getAdaptiveSpacing('md')).toBe(16);
      expect(result.current.getAdaptiveSpacing('lg')).toBe(24);
    });
  });

  describe('响应式类名工具', () => {
    it('getResponsiveClass应该根据当前模式返回对应类名', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      const classes = {
        mobile: 'mobile-class',
        tablet: 'tablet-class',
        laptop: 'laptop-class',
        desktop: 'desktop-class',
        ultrawide: 'ultrawide-class'
      };

      expect(result.current.getResponsiveClass(classes)).toBe('desktop-class');
    });

    it('getResponsiveClass应该在当前模式缺失时回退到desktop', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      const incompleteClasses = {
        mobile: 'mobile-class',
        desktop: 'desktop-class'
      } as any;

      expect(result.current.getResponsiveClass(incompleteClasses)).toBe('desktop-class');
    });
  });

  describe('信息密度设置', () => {
    it('应该允许手动设置信息密度', () => {
      mockWindowResize(1920);
      const { result } = renderHook(() => useResponsiveLayout());

      act(() => {
        result.current.setDensityMode('compact');
      });

      expect(result.current.densityMode).toBe('compact');
    });

    it('应该在不同设备模式间保持手动设置的信息密度', () => {
      const { result } = renderHook(() => useResponsiveLayout());

      // 先设置为紧凑模式
      act(() => {
        result.current.setDensityMode('compact');
      });

      // 切换到平板模式
      act(() => {
        mockWindowResize(900);
      });

      // 应该保持用户设置的密度模式（而不是自动设置）
      expect(result.current.densityMode).toBe('compact');
    });
  });

  describe('触摸设备检测', () => {
    it('mobile和tablet模式应该识别为触摸设备', () => {
      mockWindowResize(640);
      const { result: mobileResult } = renderHook(() => useResponsiveLayout());
      expect(mobileResult.current.isTouchDevice).toBe(true);

      mockWindowResize(900);
      const { result: tabletResult } = renderHook(() => useResponsiveLayout());
      expect(tabletResult.current.isTouchDevice).toBe(true);
    });

    it('laptop和desktop模式应该不是触摸设备', () => {
      mockWindowResize(1400);
      const { result: laptopResult } = renderHook(() => useResponsiveLayout());
      expect(laptopResult.current.isTouchDevice).toBe(false);

      mockWindowResize(1920);
      const { result: desktopResult } = renderHook(() => useResponsiveLayout());
      expect(desktopResult.current.isTouchDevice).toBe(false);
    });
  });

  describe('窗口尺寸变化响应', () => {
    it('应该在窗口尺寸变化时更新模式', () => {
      const { result } = renderHook(() => useResponsiveLayout());

      // 初始为桌面模式
      expect(result.current.currentMode).toBe('desktop');

      // 切换到平板尺寸
      act(() => {
        mockWindowResize(900);
      });

      expect(result.current.currentMode).toBe('tablet');

      // 切换到移动尺寸
      act(() => {
        mockWindowResize(400);
      });

      expect(result.current.currentMode).toBe('mobile');
    });

    it('应该在窗口尺寸变化时更新dimensions', () => {
      const { result } = renderHook(() => useResponsiveLayout());

      act(() => {
        mockWindowResize(1200, 800);
      });

      expect(result.current.dimensions).toEqual({
        width: 1200,
        height: 800
      });
    });
  });

  describe('边界值测试', () => {
    it('应该在768px边界正确切换模式', () => {
      // 767px应该是mobile
      mockWindowResize(767);
      const { result: mobileResult } = renderHook(() => useResponsiveLayout());
      expect(mobileResult.current.currentMode).toBe('mobile');

      // 768px应该是tablet
      mockWindowResize(768);
      const { result: tabletResult } = renderHook(() => useResponsiveLayout());
      expect(tabletResult.current.currentMode).toBe('tablet');
    });

    it('应该在1024px边界正确切换模式', () => {
      // 1023px应该是tablet
      mockWindowResize(1023);
      const { result: tabletResult } = renderHook(() => useResponsiveLayout());
      expect(tabletResult.current.currentMode).toBe('tablet');

      // 1024px应该是laptop
      mockWindowResize(1024);
      const { result: laptopResult } = renderHook(() => useResponsiveLayout());
      expect(laptopResult.current.currentMode).toBe('laptop');
    });
  });
});