import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import ConnectionMonitor from "../../../components/terminal/ConnectionMonitor";

// Mock the useTerminalWebSocket hook
vi.mock("../../../hooks/useTerminalWebSocket", () => ({
  useTerminalWebSocket: vi.fn()
}));

import { useTerminalWebSocket } from "../../../hooks/useTerminalWebSocket";
const mockedUseTerminalWebSocket = useTerminalWebSocket as any;

describe("ConnectionMonitor", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("应该显示已连接状态", () => {
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connected",
      connectionQuality: "excellent",
      reconnect: vi.fn()
    });

    render(<ConnectionMonitor />);

    expect(screen.getByText("连接:")).toBeInTheDocument();
    expect(screen.getByText("已连接")).toBeInTheDocument();
    expect(screen.getByText("质量:")).toBeInTheDocument();
    expect(screen.getByText("优秀")).toBeInTheDocument();
  });

  it("应该显示连接中状态", () => {
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connecting",
      connectionQuality: "good",
      reconnect: vi.fn()
    });

    render(<ConnectionMonitor />);

    expect(screen.getByText("连接中")).toBeInTheDocument();
    expect(screen.queryByText("质量:")).not.toBeInTheDocument();
  });

  it("应该显示已断开状态和重连按钮", () => {
    const mockReconnect = vi.fn();
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "disconnected",
      connectionQuality: "poor",
      reconnect: mockReconnect
    });

    render(<ConnectionMonitor />);

    expect(screen.getByText("已断开")).toBeInTheDocument();
    expect(screen.getByText("重连")).toBeInTheDocument();
    expect(screen.queryByText("质量:")).not.toBeInTheDocument();

    // 测试重连按钮点击
    const reconnectButton = screen.getByText("重连");
    fireEvent.click(reconnectButton);
    expect(mockReconnect).toHaveBeenCalledTimes(1);
  });

  it("应该根据连接状态显示正确的颜色", () => {
    // 测试已连接状态的颜色
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connected",
      connectionQuality: "excellent",
      reconnect: vi.fn()
    });

    const { rerender } = render(<ConnectionMonitor />);
    
    expect(screen.getByText("已连接")).toHaveClass("text-text-accent");
    expect(screen.getByText("优秀")).toHaveClass("text-text-accent");

    // 测试连接中状态的颜色
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connecting",
      connectionQuality: "good",
      reconnect: vi.fn()
    });

    rerender(<ConnectionMonitor />);
    expect(screen.getByText("连接中")).toHaveClass("text-warning");

    // 测试已断开状态的颜色
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "disconnected",
      connectionQuality: "poor",
      reconnect: vi.fn()
    });

    rerender(<ConnectionMonitor />);
    expect(screen.getByText("已断开")).toHaveClass("text-danger");
  });

  it("应该根据连接质量显示正确的颜色", () => {
    // 测试良好连接质量
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connected",
      connectionQuality: "good",
      reconnect: vi.fn()
    });

    const { rerender } = render(<ConnectionMonitor />);
    expect(screen.getByText("良好")).toHaveClass("text-warning");

    // 测试差连接质量
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connected",
      connectionQuality: "poor",
      reconnect: vi.fn()
    });

    rerender(<ConnectionMonitor />);
    expect(screen.getByText("差")).toHaveClass("text-danger");
  });

  it("不应该在非断开状态下显示重连按钮", () => {
    mockedUseTerminalWebSocket.mockReturnValue({
      status: "connected",
      connectionQuality: "excellent",
      reconnect: vi.fn()
    });

    render(<ConnectionMonitor />);
    expect(screen.queryByText("重连")).not.toBeInTheDocument();
  });
});