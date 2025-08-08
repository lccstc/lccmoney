import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import APIUsageMonitor from "../../../components/terminal/APIUsageMonitor";

// Mock the useAPIMonitoring hook
vi.mock("../../../hooks/useAPIMonitoring", () => ({
  useAPIMonitoring: vi.fn()
}));

import { useAPIMonitoring } from "../../../hooks/useAPIMonitoring";
const mockedUseAPIMonitoring = useAPIMonitoring as any;

describe("APIUsageMonitor", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("应该显示基本API使用情况", () => {
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        totalCalls: 150,
        callsPerMinute: 12,
        averageResponseTime: 180,
        errorRate: 2.5,
        quotaUsage: 150,
        quotaLimit: 1000,
        lastUpdated: Date.now()
      }
    });

    render(<APIUsageMonitor />);

    expect(screen.getByText("API:")).toBeInTheDocument();
    expect(screen.getByText("15%")).toBeInTheDocument(); // 150/1000 = 15%
    expect(screen.getByText("调用:")).toBeInTheDocument();
    expect(screen.getByText("12/分")).toBeInTheDocument();
  });

  it("应该显示详细API使用情况", () => {
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        totalCalls: 750,
        callsPerMinute: 25,
        averageResponseTime: 320,
        errorRate: 4.2,
        quotaUsage: 750,
        quotaLimit: 1000,
        lastUpdated: Date.now()
      }
    });

    render(<APIUsageMonitor detailed={true} />);

    expect(screen.getByText("API配额:")).toBeInTheDocument();
    expect(screen.getByText("750/1000 (75%)")).toBeInTheDocument();
    expect(screen.getByText("调用率:")).toBeInTheDocument();
    expect(screen.getByText("25/分钟")).toBeInTheDocument();
    expect(screen.getByText("响应时间:")).toBeInTheDocument();
    expect(screen.getByText("320ms")).toBeInTheDocument();
    expect(screen.getByText("错误率:")).toBeInTheDocument();
    expect(screen.getByText("4.2%")).toBeInTheDocument();
  });

  it("应该根据配额使用率显示正确的颜色", () => {
    // 测试正常使用率 (< 70%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 600,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 150,
        errorRate: 1.0
      }
    });

    const { rerender } = render(<APIUsageMonitor />);
    expect(screen.getByText("60%")).toHaveClass("text-text-accent");

    // 测试警告使用率 (70-90%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 800,
        quotaLimit: 1000,
        callsPerMinute: 15,
        averageResponseTime: 200,
        errorRate: 2.0
      }
    });

    rerender(<APIUsageMonitor />);
    expect(screen.getByText("80%")).toHaveClass("text-warning");

    // 测试危险使用率 (> 90%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 950,
        quotaLimit: 1000,
        callsPerMinute: 20,
        averageResponseTime: 300,
        errorRate: 5.0
      }
    });

    rerender(<APIUsageMonitor />);
    expect(screen.getByText("95%")).toHaveClass("text-danger");
  });

  it("应该根据响应时间显示正确的颜色", () => {
    // 测试优秀响应时间 (< 200ms)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 150,
        errorRate: 1.0
      }
    });

    const { rerender } = render(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("150ms")).toHaveClass("text-text-accent");

    // 测试警告响应时间 (200-500ms)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 350,
        errorRate: 1.0
      }
    });

    rerender(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("350ms")).toHaveClass("text-warning");

    // 测试危险响应时间 (> 500ms)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 750,
        errorRate: 1.0
      }
    });

    rerender(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("750ms")).toHaveClass("text-danger");
  });

  it("应该根据错误率显示正确的颜色", () => {
    // 测试低错误率 (< 1%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 200,
        errorRate: 0.5
      }
    });

    const { rerender } = render(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("0.5%")).toHaveClass("text-text-accent");

    // 测试中等错误率 (1-5%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 200,
        errorRate: 3.0
      }
    });

    rerender(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("3%")).toHaveClass("text-warning");

    // 测试高错误率 (> 5%)
    mockedUseAPIMonitoring.mockReturnValue({
      stats: {
        quotaUsage: 100,
        quotaLimit: 1000,
        callsPerMinute: 10,
        averageResponseTime: 200,
        errorRate: 8.5
      }
    });

    rerender(<APIUsageMonitor detailed={true} />);
    expect(screen.getByText("8.5%")).toHaveClass("text-danger");
  });
});