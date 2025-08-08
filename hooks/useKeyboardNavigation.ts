"use client";

/**
 * 键盘导航Hook - 专业终端键盘交互系统
 * 支持Tab导航、方向键控制、快捷键映射
 */

import { useEffect, useCallback, useRef } from "react";

interface KeyboardShortcut {
  key: string;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  action: () => void;
  description: string;
}

interface KeyboardNavigationOptions {
  shortcuts?: KeyboardShortcut[];
  enableArrowNavigation?: boolean;
  enableTabNavigation?: boolean;
  enableEscapeHandling?: boolean;
  onEscape?: () => void;
  onArrowNavigation?: (direction: "up" | "down" | "left" | "right") => void;
  disabled?: boolean;
}

export const useKeyboardNavigation = ({
  shortcuts = [],
  enableArrowNavigation = true,
  enableTabNavigation = true,
  enableEscapeHandling = true,
  onEscape,
  onArrowNavigation,
  disabled = false,
}: KeyboardNavigationOptions = {}) => {
  const shortcutsRef = useRef(shortcuts);
  shortcutsRef.current = shortcuts;

  const handleKeyDown = useCallback((event: KeyboardEvent) => {
    if (disabled) return;

    // Escape键处理
    if (enableEscapeHandling && event.key === "Escape") {
      event.preventDefault();
      onEscape?.();
      return;
    }

    // 方向键处理
    if (enableArrowNavigation && ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(event.key)) {
      event.preventDefault();
      const direction = {
        "ArrowUp": "up",
        "ArrowDown": "down",
        "ArrowLeft": "left",
        "ArrowRight": "right",
      }[event.key] as "up" | "down" | "left" | "right";
      
      onArrowNavigation?.(direction);
      return;
    }

    // Tab键处理 (让浏览器处理，但可以监听)
    if (enableTabNavigation && event.key === "Tab") {
      // Tab键让浏览器原生处理，这里可以添加额外逻辑
      return;
    }

    // 快捷键处理
    for (const shortcut of shortcutsRef.current) {
      const ctrlMatch = !!shortcut.ctrlKey === event.ctrlKey;
      const shiftMatch = !!shortcut.shiftKey === event.shiftKey;
      const altMatch = !!shortcut.altKey === event.altKey;
      const keyMatch = shortcut.key.toLowerCase() === event.key.toLowerCase();

      if (ctrlMatch && shiftMatch && altMatch && keyMatch) {
        event.preventDefault();
        shortcut.action();
        break;
      }
    }
  }, [
    disabled,
    enableEscapeHandling,
    enableArrowNavigation,
    enableTabNavigation,
    onEscape,
    onArrowNavigation,
  ]);

  useEffect(() => {
    if (disabled) return;

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [handleKeyDown, disabled]);

  return {
    shortcuts: shortcutsRef.current,
  };
};

export default useKeyboardNavigation;