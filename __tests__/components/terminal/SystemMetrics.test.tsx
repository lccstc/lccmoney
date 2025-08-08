import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import SystemMetrics from "../../../components/terminal/SystemMetrics";

// Mock fetch
global.fetch = vi.fn();

describe("SystemMetrics", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("应该显示加载状态", () => {
    render(<SystemMetrics />);
    expect(screen.getByText("CPU: --")).toBeInTheDocument();
    expect(screen.getByText("内存: --")).toBeInTheDocument();
  });

  it("应该渲染基础组件结构", () => {
    render(<SystemMetrics className="test-class" />);
    
    // 检查组件是否正确渲染
    const container = screen.getByText("CPU: --").closest("div");
    expect(container).toHaveClass("flex", "gap-4", "test-class");
  });

  it("应该显示CPU和内存标签", () => {
    render(<SystemMetrics />);
    expect(screen.getByText("CPU: --")).toBeInTheDocument();
    expect(screen.getByText("内存: --")).toBeInTheDocument();
  });

  it("应该有正确的初始状态", () => {
    render(<SystemMetrics />);
    
    // 在加载状态下应该显示占位符
    const cpuText = screen.getByText("CPU: --");
    const memoryText = screen.getByText("内存: --");
    
    expect(cpuText).toBeInTheDocument();
    expect(memoryText).toBeInTheDocument();
    expect(cpuText).toHaveClass("text-text-muted");
    expect(memoryText).toHaveClass("text-text-muted");
  });

  it("应该处理自定义className", () => {
    render(<SystemMetrics className="custom-class" />);
    
    const container = screen.getByText("CPU: --").closest("div");
    expect(container).toHaveClass("custom-class");
  });

  it("应该处理空className", () => {
    render(<SystemMetrics />);
    
    const container = screen.getByText("CPU: --").closest("div");
    expect(container).toHaveClass("flex", "gap-4");
  });
});