import { render, screen } from "@testing-library/react";
import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { TerminalLayout, useResponsiveLayout } from "@/components/terminal/TerminalLayout";

// Mock useResponsiveLayout hook
vi.mock('@/hooks/useResponsiveLayout', () => ({
  useResponsiveLayout: vi.fn()
}));

const mockUseResponsiveLayout = useResponsiveLayout as any;

describe("TerminalLayout响应式测试", () => {
  beforeEach(() => {
    // 默认桌面模式配置
    mockUseResponsiveLayout.mockReturnValue({
      currentMode: 'desktop',
      dimensions: { width: 1920, height: 1080 },
      densityMode: 'normal',
      layoutConfig: { leftPanel: 280, rightPanel: 320, contentPadding: 20, fontSize: 11 },
      setDensityMode: vi.fn(),
      isMobile: false,
      isTablet: false,
      isLaptop: false,
      isDesktop: true,
      isUltrawide: false,
      isTouchDevice: false,
      showLeftPanel: true,
      showRightPanel: true,
      showThreeColumns: true,
      getResponsiveClass: vi.fn((classes) => classes.desktop || ''),
      getBreakpoint: vi.fn(() => 'terminal-xl'),
      getGridColumns: vi.fn(() => 4),
      getVisibility: vi.fn(() => true),
      getAdaptiveFontSize: vi.fn((variant = 'base') => `text-${variant}`),
      getAdaptiveSpacing: vi.fn(() => 16)
    });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("renders with default layout structure", () => {
    render(
      <TerminalLayout>
        <div data-testid="main-content">Main Content</div>
      </TerminalLayout>
    );

    expect(screen.getByTestId("main-content")).toBeInTheDocument();
  });

  it("renders left panel when provided", () => {
    render(
      <TerminalLayout 
        leftPanel={<div data-testid="left-panel">Left Panel</div>}
      >
        <div>Main Content</div>
      </TerminalLayout>
    );

    expect(screen.getByTestId("left-panel")).toBeInTheDocument();
  });

  it("renders right panel when provided", () => {
    render(
      <TerminalLayout 
        rightPanel={<div data-testid="right-panel">Right Panel</div>}
      >
        <div>Main Content</div>
      </TerminalLayout>
    );

    expect(screen.getByTestId("right-panel")).toBeInTheDocument();
  });

  it("applies custom className", () => {
    const { container } = render(
      <TerminalLayout className="custom-class">
        <div>Content</div>
      </TerminalLayout>
    );

    expect(container.firstChild).toHaveClass("custom-class");
  });

  it("has proper responsive grid layout classes", () => {
    const { container } = render(
      <TerminalLayout>
        <div>Content</div>
      </TerminalLayout>
    );

    const layoutElement = container.firstChild as HTMLElement;
    expect(layoutElement).toHaveClass("grid");
    expect(layoutElement).toHaveClass("grid-rows-[40px_1fr_24px]");
    // 检查包含新的响应式类
    expect(layoutElement).toHaveClass("terminal-md:grid-cols-[280px_1fr_320px]");
    expect(layoutElement).toHaveClass("terminal-lg:grid-cols-[240px_1fr_280px]");
    expect(layoutElement).toHaveClass("terminal-xl:grid-cols-[280px_1fr_320px]");
  });

  it("在平板模式下应该隐藏右侧面板", () => {
    mockUseResponsiveLayout.mockReturnValue({
      ...mockUseResponsiveLayout(),
      currentMode: 'tablet',
      isTablet: true,
      isDesktop: false,
      showRightPanel: false,
      showThreeColumns: false
    });

    const { container } = render(
      <TerminalLayout 
        leftPanel={<div data-testid="left-panel">Left Panel</div>}
        rightPanel={<div data-testid="right-panel">Right Panel</div>}
      >
        <div data-testid="main-content">Main Content</div>
      </TerminalLayout>
    );

    expect(screen.getByTestId('left-panel')).toBeInTheDocument();
    expect(screen.getByTestId('main-content')).toBeInTheDocument();
    expect(screen.getByTestId('right-panel')).toBeInTheDocument();
    
    // 检查是否应用了正确的响应式Grid类
    expect(container.firstChild).toHaveClass('terminal-sm:grid-cols-[240px_1fr]');
  });

  it("在移动模式下应该隐藏所有侧边面板", () => {
    mockUseResponsiveLayout.mockReturnValue({
      ...mockUseResponsiveLayout(),
      currentMode: 'mobile',
      isMobile: true,
      isDesktop: false,
      showLeftPanel: false,
      showRightPanel: false,
      showThreeColumns: false
    });

    const { container } = render(
      <TerminalLayout 
        leftPanel={<div data-testid="left-panel">Left Panel</div>}
        rightPanel={<div data-testid="right-panel">Right Panel</div>}
      >
        <div data-testid="main-content">Main Content</div>
      </TerminalLayout>
    );

    // 在移动模式下，侧边面板通过CSS类隐藏
    expect(container.firstChild).toHaveClass('grid-cols-1');
    expect(screen.getByTestId('main-content')).toBeInTheDocument();
  });

  it("在超宽屏模式下应该应用增强布局", () => {
    mockUseResponsiveLayout.mockReturnValue({
      ...mockUseResponsiveLayout(),
      currentMode: 'ultrawide',
      isUltrawide: true,
      isDesktop: false,
      layoutConfig: { leftPanel: 300, rightPanel: 360, contentPadding: 24, fontSize: 12 }
    });

    const { container } = render(
      <TerminalLayout 
        leftPanel={<div data-testid="left-panel">Left Panel</div>}
        rightPanel={<div data-testid="right-panel">Right Panel</div>}
      >
        <div data-testid="main-content">Main Content</div>
      </TerminalLayout>
    );

    // 检查超宽屏布局类
    expect(container.firstChild).toHaveClass('terminal-2xl:grid-cols-[300px_1fr_360px]');
  });

  it("应该包含正确的终端样式类", () => {
    const { container } = render(
      <TerminalLayout>
        <div>Test Content</div>
      </TerminalLayout>
    );

    const layoutElement = container.firstChild as Element;
    expect(layoutElement).toHaveClass('h-screen');
    expect(layoutElement).toHaveClass('bg-terminal-black');
    expect(layoutElement).toHaveClass('text-text-primary');
    expect(layoutElement).toHaveClass('font-mono');
    expect(layoutElement).toHaveClass('grid');
    expect(layoutElement).toHaveClass('grid-rows-[40px_1fr_24px]');
  });
});