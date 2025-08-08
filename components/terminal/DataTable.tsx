/**
 * DataTable - 专业交易终端数据表格组件
 * 设计切片验证: 大数据渲染性能和可读性优化
 * 
 * 核心功能:
 * - 虚拟化滚动(支持10k+行)
 * - 实时数据更新
 * - 列排序和筛选
 * - 行选择和高亮
 * - 响应式设计
 */

import React, { useMemo, useState, useEffect, useRef, useCallback } from 'react';
import { cn } from '@/lib/utils';

// 数据类型定义
export interface DataTableColumn<T> {
  key: string;
  header: string;
  accessor: keyof T | ((item: T) => any);
  width?: number;
  sortable?: boolean;
  filterable?: boolean;
  align?: 'left' | 'center' | 'right';
  formatter?: (value: any, item: T) => React.ReactNode;
  headerClassName?: string;
  cellClassName?: string | ((value: any, item: T) => string);
}

export interface DataTableProps<T> {
  data: T[];
  columns: DataTableColumn<T>[];
  className?: string;
  // 性能相关
  virtualized?: boolean;
  itemHeight?: number;
  maxHeight?: number;
  // 交互功能
  sortable?: boolean;
  filterable?: boolean;
  selectable?: boolean;
  onRowClick?: (item: T, index: number) => void;
  onSelectionChange?: (selectedItems: T[]) => void;
  // 状态控制
  loading?: boolean;
  selectedRows?: T[];
  highlightedRow?: T;
  // 实时数据
  enableRealTimeUpdates?: boolean;
  updateInterval?: number;
  // 样式定制
  density?: 'compact' | 'normal' | 'comfortable';
  showStripes?: boolean;
  showBorders?: boolean;
}

// 虚拟化Hook
const useVirtualization = (
  containerRef: React.RefObject<HTMLDivElement>,
  itemHeight: number,
  itemCount: number,
  maxHeight: number
) => {
  const [scrollTop, setScrollTop] = useState(0);
  const [containerHeight, setContainerHeight] = useState(maxHeight);

  const visibleRange = useMemo(() => {
    const visibleCount = Math.ceil(containerHeight / itemHeight);
    const startIndex = Math.floor(scrollTop / itemHeight);
    const endIndex = Math.min(startIndex + visibleCount + 2, itemCount); // +2 for buffer
    
    return { startIndex, endIndex, visibleCount };
  }, [scrollTop, containerHeight, itemHeight, itemCount]);

  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    setScrollTop(e.currentTarget.scrollTop);
  }, []);

  useEffect(() => {
    const updateHeight = () => {
      if (containerRef.current) {
        const rect = containerRef.current.getBoundingClientRect();
        setContainerHeight(Math.min(rect.height, maxHeight));
      }
    };

    updateHeight();
    window.addEventListener('resize', updateHeight);
    return () => window.removeEventListener('resize', updateHeight);
  }, [containerRef, maxHeight]);

  return { visibleRange, handleScroll, totalHeight: itemCount * itemHeight };
};

// 排序Hook
const useSorting = <T,>(data: T[], columns: DataTableColumn<T>[]) => {
  const [sortConfig, setSortConfig] = useState<{
    key: string;
    direction: 'asc' | 'desc';
  } | null>(null);

  const sortedData = useMemo(() => {
    if (!sortConfig) return data;

    const column = columns.find(col => col.key === sortConfig.key);
    if (!column) return data;

    return [...data].sort((a, b) => {
      let aValue: any, bValue: any;
      
      if (typeof column.accessor === 'function') {
        aValue = column.accessor(a);
        bValue = column.accessor(b);
      } else {
        aValue = a[column.accessor];
        bValue = b[column.accessor];
      }

      // 处理数字和字符串
      if (typeof aValue === 'number' && typeof bValue === 'number') {
        return sortConfig.direction === 'asc' ? aValue - bValue : bValue - aValue;
      }
      
      const aStr = String(aValue).toLowerCase();
      const bStr = String(bValue).toLowerCase();
      
      if (sortConfig.direction === 'asc') {
        return aStr < bStr ? -1 : aStr > bStr ? 1 : 0;
      } else {
        return aStr > bStr ? -1 : aStr < bStr ? 1 : 0;
      }
    });
  }, [data, sortConfig, columns]);

  const handleSort = useCallback((columnKey: string) => {
    setSortConfig(current => {
      if (current?.key === columnKey) {
        if (current.direction === 'asc') {
          return { key: columnKey, direction: 'desc' };
        } else {
          return null; // Reset sorting
        }
      } else {
        return { key: columnKey, direction: 'asc' };
      }
    });
  }, []);

  return { sortedData, sortConfig, handleSort };
};

// 主组件
export function DataTable<T>({
  data,
  columns,
  className,
  virtualized = false,
  itemHeight = 32,
  maxHeight = 400,
  sortable = true,
  selectable = false,
  onRowClick,
  onSelectionChange,
  loading = false,
  selectedRows = [],
  highlightedRow,
  enableRealTimeUpdates = false,
  updateInterval = 1000,
  density = 'normal',
  showStripes = true,
  showBorders = true,
}: DataTableProps<T>) {
  const containerRef = useRef<HTMLDivElement>(null);
  const tableBodyRef = useRef<HTMLDivElement>(null);
  
  // 排序功能
  const { sortedData, sortConfig, handleSort } = useSorting(data, columns);
  
  // 虚拟化功能  
  const { visibleRange, handleScroll, totalHeight } = useVirtualization(
    containerRef,
    itemHeight,
    sortedData.length,
    maxHeight
  );

  // 选择状态
  const [internalSelectedRows, setInternalSelectedRows] = useState<T[]>(selectedRows);
  
  useEffect(() => {
    setInternalSelectedRows(selectedRows);
  }, [selectedRows]);

  // 实时更新效果
  const [lastUpdateTime, setLastUpdateTime] = useState(Date.now());
  
  useEffect(() => {
    if (!enableRealTimeUpdates) return;
    
    const interval = setInterval(() => {
      setLastUpdateTime(Date.now());
    }, updateInterval);
    
    return () => clearInterval(interval);
  }, [enableRealTimeUpdates, updateInterval]);

  // 行点击处理
  const handleRowClick = useCallback((item: T, index: number) => {
    if (selectable) {
      const isSelected = internalSelectedRows.includes(item);
      const newSelection = isSelected
        ? internalSelectedRows.filter(row => row !== item)
        : [...internalSelectedRows, item];
      
      setInternalSelectedRows(newSelection);
      onSelectionChange?.(newSelection);
    }
    
    onRowClick?.(item, index);
  }, [selectable, internalSelectedRows, onRowClick, onSelectionChange]);

  // 获取单元格值
  const getCellValue = (item: T, column: DataTableColumn<T>) => {
    if (typeof column.accessor === 'function') {
      return column.accessor(item);
    }
    return item[column.accessor];
  };

  // 格式化单元格内容
  const formatCell = (value: any, item: T, column: DataTableColumn<T>) => {
    if (column.formatter) {
      return column.formatter(value, item);
    }
    
    // 默认格式化
    if (typeof value === 'number') {
      if (column.key.includes('price') || column.key.includes('value')) {
        return `$${value.toLocaleString()}`;
      }
      if (column.key.includes('change') || column.key.includes('percentage')) {
        const formatted = `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
        return (
          <span className={value >= 0 ? 'text-success' : 'text-danger'}>
            {formatted}
          </span>
        );
      }
      return value.toLocaleString();
    }
    
    return value;
  };

  // 渲染表头
  const renderHeader = () => (
    <div className={cn(
      "bg-terminal-elevated border-b border-border-primary sticky top-0 z-10",
      "grid gap-0",
      showBorders && "divide-x divide-border-secondary"
    )} style={{ 
      gridTemplateColumns: columns.map(col => col.width ? `${col.width}px` : '1fr').join(' ')
    }}>
      {columns.map((column) => (
        <div
          key={column.key}
          className={cn(
            "px-3 py-2 text-left text-xs font-bold text-text-secondary uppercase tracking-wide",
            "flex items-center justify-between",
            column.headerClassName,
            sortable && column.sortable !== false && "cursor-pointer hover:bg-terminal-panel transition-colors",
            density === 'compact' && "px-2 py-1",
            density === 'comfortable' && "px-4 py-3"
          )}
          onClick={() => sortable && column.sortable !== false && handleSort(column.key)}
        >
          <span>{column.header}</span>
          {sortable && column.sortable !== false && sortConfig?.key === column.key && (
            <span className="text-text-accent ml-1">
              {sortConfig.direction === 'asc' ? '↑' : '↓'}
            </span>
          )}
        </div>
      ))}
    </div>
  );

  // 渲染表行
  const renderRow = (item: T, index: number, actualIndex: number) => {
    const isSelected = internalSelectedRows.includes(item);
    const isHighlighted = highlightedRow === item;
    
    return (
      <div
        key={`row-${actualIndex}`}
        className={cn(
          "grid gap-0 border-b border-border-secondary cursor-pointer transition-colors",
          "hover:bg-terminal-elevated",
          showStripes && index % 2 === 0 && "bg-terminal-dark/30",
          isSelected && "bg-text-accent/10 border-l-2 border-l-text-accent",
          isHighlighted && "bg-warning/10 border-l-2 border-l-warning",
          showBorders && "divide-x divide-border-secondary"
        )}
        style={{
          height: `${itemHeight}px`,
          gridTemplateColumns: columns.map(col => col.width ? `${col.width}px` : '1fr').join(' ')
        }}
        onClick={() => handleRowClick(item, actualIndex)}
      >
        {columns.map((column) => {
          const value = getCellValue(item, column);
          const cellClassName = typeof column.cellClassName === 'function' 
            ? column.cellClassName(value, item)
            : column.cellClassName;
          
          return (
            <div
              key={`${actualIndex}-${column.key}`}
              className={cn(
                "px-3 py-2 flex items-center text-xs text-text-primary overflow-hidden",
                `text-${column.align || 'left'}`,
                cellClassName,
                density === 'compact' && "px-2 py-1 text-[10px]",
                density === 'comfortable' && "px-4 py-3 text-sm"
              )}
            >
              <div className="truncate w-full">
                {formatCell(value, item, column)}
              </div>
            </div>
          );
        })}
      </div>
    );
  };

  // 渲染虚拟化内容
  const renderVirtualizedContent = () => {
    const { startIndex, endIndex } = visibleRange;
    const visibleItems = sortedData.slice(startIndex, endIndex);
    
    return (
      <>
        <div style={{ height: `${startIndex * itemHeight}px` }} />
        {visibleItems.map((item, index) => 
          renderRow(item, startIndex + index, startIndex + index)
        )}
        <div style={{ height: `${(sortedData.length - endIndex) * itemHeight}px` }} />
      </>
    );
  };

  // 渲染常规内容
  const renderRegularContent = () => {
    return sortedData.map((item, index) => renderRow(item, index, index));
  };

  if (loading) {
    return (
      <div className={cn(
        "bg-terminal-panel border border-border-primary rounded-sm flex items-center justify-center",
        className
      )} style={{ height: maxHeight }}>
        <div className="text-text-muted text-sm">
          <div className="animate-pulse">正在加载数据...</div>
        </div>
      </div>
    );
  }

  return (
    <div className={cn(
      "bg-terminal-panel border border-border-primary rounded-sm overflow-hidden",
      className
    )}>
      {/* 性能指示器 */}
      {process.env.NODE_ENV === 'development' && (
        <div className="bg-info/20 text-info text-[8px] px-2 py-1 font-mono">
          PERF: {sortedData.length}行 | 
          {virtualized ? `虚拟化(显示${visibleRange.endIndex - visibleRange.startIndex}行)` : '完整渲染'} |
          密度: {density.toUpperCase()} |
          最后更新: {new Date(lastUpdateTime).toLocaleTimeString()}
        </div>
      )}
      
      {/* 表头 */}
      {renderHeader()}
      
      {/* 表体 */}
      <div
        ref={containerRef}
        className="overflow-auto"
        style={{ maxHeight: virtualized ? maxHeight : 'none' }}
        onScroll={virtualized ? handleScroll : undefined}
      >
        <div
          ref={tableBodyRef}
          style={{
            height: virtualized ? totalHeight : 'auto'
          }}
        >
          {virtualized ? renderVirtualizedContent() : renderRegularContent()}
        </div>
      </div>
      
      {/* 底部信息栏 */}
      <div className="bg-terminal-elevated border-t border-border-secondary px-3 py-1 flex justify-between items-center text-[10px] text-text-muted">
        <span>
          总计: {sortedData.length.toLocaleString()}行
          {selectable && internalSelectedRows.length > 0 && ` | 已选择: ${internalSelectedRows.length}行`}
        </span>
        <span>
          {enableRealTimeUpdates && `实时更新 • `}
          {sortConfig && `排序: ${sortConfig.key} ${sortConfig.direction === 'asc' ? '升序' : '降序'}`}
        </span>
      </div>
    </div>
  );
}

export default DataTable;