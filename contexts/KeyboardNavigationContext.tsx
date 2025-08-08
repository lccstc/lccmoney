"use client";

/**
 * KeyboardNavigationContext - 全局键盘导航上下文
 * 管理全局键盘快捷键和导航状态
 */

import React, { createContext, useContext, useState } from "react";
import { useKeyboardNavigation } from "@/hooks/useKeyboardNavigation";
import { KeyboardShortcutsHelp } from "@/components/terminal/KeyboardShortcutsHelp";

interface KeyboardShortcut {
  key: string;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  action: () => void;
  description: string;
  category?: string;
}

interface KeyboardNavigationContextType {
  registerShortcut: (shortcut: KeyboardShortcut) => void;
  unregisterShortcut: (key: string) => void;
  showHelp: () => void;
  hideHelp: () => void;
  isHelpVisible: boolean;
}

const KeyboardNavigationContext = createContext<KeyboardNavigationContextType | null>(null);

interface KeyboardNavigationProviderProps {
  children: React.ReactNode;
}

export const KeyboardNavigationProvider: React.FC<KeyboardNavigationProviderProps> = ({
  children,
}) => {
  const [shortcuts, setShortcuts] = useState<KeyboardShortcut[]>([]);
  const [isHelpVisible, setIsHelpVisible] = useState(false);

  const showHelp = () => setIsHelpVisible(true);
  const hideHelp = () => setIsHelpVisible(false);

  // 全局快捷键
  const globalShortcuts: KeyboardShortcut[] = [
    {
      key: "F1",
      action: showHelp,
      description: "显示键盘快捷键帮助",
      category: "帮助",
    },
    {
      key: "?",
      action: showHelp,
      description: "显示键盘快捷键帮助",
      category: "帮助",
    },
    {
      key: "h",
      ctrlKey: true,
      action: showHelp,
      description: "显示键盘快捷键帮助",
      category: "帮助",
    },
  ];

  // 组合所有快捷键
  const allShortcuts = [...globalShortcuts, ...shortcuts];

  useKeyboardNavigation({
    shortcuts: allShortcuts,
    onEscape: () => {
      if (isHelpVisible) {
        hideHelp();
      }
    },
  });

  const registerShortcut = (shortcut: KeyboardShortcut) => {
    setShortcuts(prev => {
      // 移除同样key组合的旧快捷键
      const filtered = prev.filter(s => 
        !(s.key === shortcut.key && 
          s.ctrlKey === shortcut.ctrlKey &&
          s.shiftKey === shortcut.shiftKey &&
          s.altKey === shortcut.altKey)
      );
      return [...filtered, shortcut];
    });
  };

  const unregisterShortcut = (key: string) => {
    setShortcuts(prev => prev.filter(s => s.key !== key));
  };

  const contextValue: KeyboardNavigationContextType = {
    registerShortcut,
    unregisterShortcut,
    showHelp,
    hideHelp,
    isHelpVisible,
  };

  return (
    <KeyboardNavigationContext.Provider value={contextValue}>
      {children}
      <KeyboardShortcutsHelp
        shortcuts={allShortcuts}
        isOpen={isHelpVisible}
        onClose={hideHelp}
      />
    </KeyboardNavigationContext.Provider>
  );
};

export const useKeyboardNavigationContext = () => {
  const context = useContext(KeyboardNavigationContext);
  if (!context) {
    throw new Error(
      "useKeyboardNavigationContext must be used within a KeyboardNavigationProvider"
    );
  }
  return context;
};

export default KeyboardNavigationProvider;