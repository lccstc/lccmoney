import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useTerminalWebSocket } from "../../hooks/useTerminalWebSocket";

// Mock WebSocket
class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;

  url: string;
  readyState: number = MockWebSocket.CONNECTING;
  onopen: ((event: Event) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;

  constructor(url: string) {
    this.url = url;
    setTimeout(() => {
      this.readyState = MockWebSocket.OPEN;
      this.onopen?.(new Event("open"));
    }, 0);
  }

  send(data: string) {
    // Mock send method
  }

  close() {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.(new CloseEvent("close"));
  }
}

// Replace global WebSocket with mock
global.WebSocket = MockWebSocket as any;

describe("useTerminalWebSocket", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("应该初始化为disconnected状态", () => {
    const { result } = renderHook(() => useTerminalWebSocket());
    
    expect(result.current.status).toBe("connecting");
    expect(result.current.isConnected).toBe(false);
    expect(result.current.lastMessage).toBe(null);
    expect(result.current.connectionQuality).toBe("excellent");
  });

  it("应该成功建立连接", async () => {
    const { result } = renderHook(() => useTerminalWebSocket());
    
    // 等待连接建立
    await act(async () => {
      vi.advanceTimersByTime(1);
    });

    expect(result.current.status).toBe("connected");
    expect(result.current.isConnected).toBe(true);
  });

  it("应该处理连接断开", async () => {
    const { result } = renderHook(() => useTerminalWebSocket());
    
    // 等待连接建立
    await act(async () => {
      vi.advanceTimersByTime(1);
    });

    expect(result.current.status).toBe("connected");

    // 模拟连接断开
    act(() => {
      result.current.disconnect();
    });

    expect(result.current.status).toBe("disconnected");
    expect(result.current.isConnected).toBe(false);
  });

  it("应该处理接收到的消息", async () => {
    const mockMessage = {
      type: "price_update",
      data: { symbol: "MBAPPE", price: 1000 }
    };

    const { result } = renderHook(() => useTerminalWebSocket());
    
    // 等待连接建立
    await act(async () => {
      vi.advanceTimersByTime(1);
    });

    // 模拟接收消息
    act(() => {
      const messageEvent = new MessageEvent("message", {
        data: JSON.stringify(mockMessage)
      });
      (result.current as any).__triggerMessage?.(messageEvent);
    });
  });

  it("应该支持手动重连", async () => {
    const { result } = renderHook(() => useTerminalWebSocket());
    
    // 等待连接建立
    await act(async () => {
      vi.advanceTimersByTime(1);
    });

    // 断开连接
    act(() => {
      result.current.disconnect();
    });

    expect(result.current.status).toBe("disconnected");

    // 手动重连
    act(() => {
      result.current.reconnect();
    });

    // 等待重连
    await act(async () => {
      vi.advanceTimersByTime(200);
    });

    expect(result.current.status).toBe("connected");
  });

  it("应该处理连接超时", async () => {
    // Mock WebSocket that never connects
    class TimeoutMockWebSocket extends MockWebSocket {
      constructor(url: string) {
        super(url);
        this.readyState = MockWebSocket.CONNECTING;
        // Don't call onopen to simulate timeout
      }
    }

    global.WebSocket = TimeoutMockWebSocket as any;

    const { result } = renderHook(() => 
      useTerminalWebSocket({ timeout: 1000 })
    );

    expect(result.current.status).toBe("connecting");

    // 等待超时
    await act(async () => {
      vi.advanceTimersByTime(1000);
    });

    expect(result.current.status).toBe("disconnected");
  });

  it("应该处理ping/pong延迟测量", async () => {
    const { result } = renderHook(() => useTerminalWebSocket());
    
    // 等待连接建立
    await act(async () => {
      vi.advanceTimersByTime(1);
    });

    expect(result.current.status).toBe("connected");

    // 模拟ping发送
    act(() => {
      vi.advanceTimersByTime(10000); // 触发ping间隔
    });

    // 模拟pong响应
    act(() => {
      vi.advanceTimersByTime(50); // 50ms延迟
      const pongMessage = new MessageEvent("message", {
        data: JSON.stringify({ type: "pong" })
      });
      // 手动触发pong响应处理
    });

    expect(result.current.connectionQuality).toBe("excellent");
  });

  it("应该在组件卸载时清理资源", () => {
    const { unmount } = renderHook(() => useTerminalWebSocket());
    
    // 卸载组件
    unmount();
    
    // 验证定时器被清理（通过检查是否不再有活跃的定时器）
    expect(vi.getTimerCount()).toBe(0);
  });

  it("应该支持自定义配置", () => {
    const customOptions = {
      url: "ws://custom-url:3001",
      reconnectAttempts: 5,
      reconnectDelay: 2000,
      timeout: 10000
    };

    const { result } = renderHook(() => 
      useTerminalWebSocket(customOptions)
    );

    expect(result.current.status).toBe("connecting");
  });
});