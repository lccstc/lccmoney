import { renderHook, act } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useKeyboardNavigation } from "@/hooks/useKeyboardNavigation";

// Mock document.addEventListener
const mockAddEventListener = vi.spyOn(document, "addEventListener");
const mockRemoveEventListener = vi.spyOn(document, "removeEventListener");

describe("useKeyboardNavigation", () => {
  beforeEach(() => {
    mockAddEventListener.mockClear();
    mockRemoveEventListener.mockClear();
  });

  it("registers event listeners on mount", () => {
    renderHook(() => useKeyboardNavigation());
    
    expect(mockAddEventListener).toHaveBeenCalledWith("keydown", expect.any(Function));
  });

  it("removes event listeners on unmount", () => {
    const { unmount } = renderHook(() => useKeyboardNavigation());
    
    unmount();
    
    expect(mockRemoveEventListener).toHaveBeenCalledWith("keydown", expect.any(Function));
  });

  it("does not register listeners when disabled", () => {
    renderHook(() => useKeyboardNavigation({ disabled: true }));
    
    expect(mockAddEventListener).not.toHaveBeenCalled();
  });

  it("handles escape key when enabled", () => {
    const onEscape = vi.fn();
    renderHook(() => useKeyboardNavigation({ onEscape }));
    
    // Simulate escape key press
    const keydownEvent = new KeyboardEvent("keydown", { key: "Escape" });
    act(() => {
      document.dispatchEvent(keydownEvent);
    });
    
    expect(onEscape).toHaveBeenCalled();
  });

  it("handles arrow navigation", () => {
    const onArrowNavigation = vi.fn();
    renderHook(() => useKeyboardNavigation({ onArrowNavigation }));
    
    // Test each arrow key
    const arrows = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"];
    const directions = ["up", "down", "left", "right"];
    
    arrows.forEach((key, index) => {
      const keydownEvent = new KeyboardEvent("keydown", { key });
      act(() => {
        document.dispatchEvent(keydownEvent);
      });
      
      expect(onArrowNavigation).toHaveBeenCalledWith(directions[index]);
    });
  });

  it("executes custom shortcuts", () => {
    const shortcutAction = vi.fn();
    const shortcuts = [
      {
        key: "s",
        ctrlKey: true,
        action: shortcutAction,
        description: "Save",
      },
    ];
    
    renderHook(() => useKeyboardNavigation({ shortcuts }));
    
    // Simulate Ctrl+S
    const keydownEvent = new KeyboardEvent("keydown", {
      key: "s",
      ctrlKey: true,
    });
    act(() => {
      document.dispatchEvent(keydownEvent);
    });
    
    expect(shortcutAction).toHaveBeenCalled();
  });

  it("ignores events when disabled", () => {
    const onEscape = vi.fn();
    const onArrowNavigation = vi.fn();
    
    renderHook(() =>
      useKeyboardNavigation({
        onEscape,
        onArrowNavigation,
        disabled: true,
      })
    );
    
    const escapeEvent = new KeyboardEvent("keydown", { key: "Escape" });
    const arrowEvent = new KeyboardEvent("keydown", { key: "ArrowUp" });
    
    act(() => {
      document.dispatchEvent(escapeEvent);
      document.dispatchEvent(arrowEvent);
    });
    
    expect(onEscape).not.toHaveBeenCalled();
    expect(onArrowNavigation).not.toHaveBeenCalled();
  });

  it("returns shortcuts in hook result", () => {
    const shortcuts = [
      {
        key: "s",
        action: () => {},
        description: "Save",
      },
    ];
    
    const { result } = renderHook(() => useKeyboardNavigation({ shortcuts }));
    
    expect(result.current.shortcuts).toEqual(shortcuts);
  });
});