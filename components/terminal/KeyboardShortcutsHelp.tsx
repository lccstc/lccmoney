"use client";

/**
 * KeyboardShortcutsHelp - 键盘快捷键帮助界面
 * 显示可用的键盘快捷键和导航选项
 */

import React from "react";
import { cn } from "@/lib/utils";

interface KeyboardShortcut {
  key: string;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  description: string;
  category?: string;
}

interface KeyboardShortcutsHelpProps {
  shortcuts: KeyboardShortcut[];
  isOpen: boolean;
  onClose: () => void;
  className?: string;
}

const DEFAULT_SHORTCUTS: KeyboardShortcut[] = [
  { key: "Tab", description: "在组件间导航", category: "导航" },
  { key: "Shift+Tab", shiftKey: true, description: "反向导航", category: "导航" },
  { key: "Escape", description: "关闭弹窗/模态框", category: "导航" },
  { key: "↑", description: "向上导航/选择", category: "导航" },
  { key: "↓", description: "向下导航/选择", category: "导航" },
  { key: "←", description: "向左导航", category: "导航" },
  { key: "→", description: "向右导航", category: "导航" },
  { key: "Enter", description: "确认选择", category: "操作" },
  { key: "Space", description: "选择/切换", category: "操作" },
];

export const KeyboardShortcutsHelp: React.FC<KeyboardShortcutsHelpProps> = ({
  shortcuts,
  isOpen,
  onClose,
  className,
}) => {
  const allShortcuts = [...DEFAULT_SHORTCUTS, ...shortcuts];
  
  // 按类别分组
  const groupedShortcuts = allShortcuts.reduce((groups, shortcut) => {
    const category = shortcut.category || "其他";
    if (!groups[category]) {
      groups[category] = [];
    }
    groups[category].push(shortcut);
    return groups;
  }, {} as Record<string, KeyboardShortcut[]>);

  const formatKeyCombo = (shortcut: KeyboardShortcut) => {
    const keys: string[] = [];
    
    if (shortcut.ctrlKey) keys.push("Ctrl");
    if (shortcut.shiftKey) keys.push("Shift");
    if (shortcut.altKey) keys.push("Alt");
    keys.push(shortcut.key);
    
    return keys.join(" + ");
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* 背景遮罩 */}
      <div 
        className="absolute inset-0 bg-terminal-black/80"
        onClick={onClose}
      />
      
      {/* 帮助面板 */}
      <div className={cn(
        "relative bg-terminal-panel border-2 border-text-accent rounded-sm",
        "max-w-2xl w-full max-h-[80vh] mx-4 overflow-hidden",
        "font-mono text-sm",
        className
      )}>
        {/* 标题栏 */}
        <div className="bg-terminal-elevated border-b border-border-primary px-4 py-3 flex items-center justify-between">
          <h2 className="text-text-accent font-bold uppercase tracking-wide">
            键盘快捷键
          </h2>
          <button
            onClick={onClose}
            className="text-text-muted hover:text-text-primary transition-colors"
            aria-label="关闭帮助"
          >
            ✕
          </button>
        </div>
        
        {/* 内容区域 */}
        <div className="p-4 overflow-y-auto max-h-[calc(80vh-4rem)]">
          {Object.entries(groupedShortcuts).map(([category, categoryShortcuts]) => (
            <div key={category} className="mb-6">
              <h3 className="text-text-accent font-bold text-xs uppercase tracking-wide mb-3 border-b border-border-secondary pb-1">
                {category}
              </h3>
              
              <div className="grid gap-2">
                {categoryShortcuts.map((shortcut, index) => (
                  <div key={`${category}-${index}`} className="flex items-center justify-between py-1">
                    <span className="text-text-primary flex-1">
                      {shortcut.description}
                    </span>
                    
                    <div className="flex items-center gap-1">
                      {formatKeyCombo(shortcut).split(" + ").map((key, keyIndex, keys) => (
                        <React.Fragment key={keyIndex}>
                          <kbd className="bg-terminal-elevated border border-border-primary px-2 py-1 rounded text-xs text-text-accent font-bold">
                            {key}
                          </kbd>
                          {keyIndex < keys.length - 1 && (
                            <span className="text-text-muted mx-1">+</span>
                          )}
                        </React.Fragment>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
          
          {/* 提示信息 */}
          <div className="mt-6 pt-4 border-t border-border-secondary">
            <p className="text-text-muted text-xs">
              按 <kbd className="bg-terminal-elevated border border-border-primary px-1 py-0.5 rounded text-text-accent">?</kbd> 或 
              <kbd className="bg-terminal-elevated border border-border-primary px-1 py-0.5 rounded text-text-accent ml-1">F1</kbd> 
              再次显示此帮助界面
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default KeyboardShortcutsHelp;