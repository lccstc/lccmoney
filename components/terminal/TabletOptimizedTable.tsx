"use client";

import React from 'react';
import { cn } from '@/lib/utils';
import { useResponsiveLayout } from '@/hooks/useResponsiveLayout';

interface TabletOptimizedTableProps<T> {
  data: T[];
  columns: {
    key: keyof T;
    header: string;
    width?: string;
    align?: 'left' | 'center' | 'right';
    format?: (value: any) => string;
  }[];
  onRowClick?: (item: T) => void;
  selectedRow?: T;
  className?: string;
}

/**
 * 平板端优化的数据表格组件
 * 支持触摸友好的交互和响应式列宽调整
 */
export function TabletOptimizedTable<T>({
  data,
  columns,
  onRowClick,
  selectedRow,
  className
}: TabletOptimizedTableProps<T>) {
  const { isTablet, currentMode, densityMode } = useResponsiveLayout();

  // 平板模式下简化列显示
  const responsiveColumns = React.useMemo(() => {
    if (isTablet) {
      // 平板模式只显示最重要的3-4列
      return columns.slice(0, 4);
    }
    return columns;
  }, [columns, isTablet]);

  const getRowHeight = () => {
    if (isTablet) return 'min-h-[48px]'; // 触摸友好高度
    return densityMode === 'compact' ? 'min-h-[32px]' : 'min-h-[36px]';
  };

  const getCellPadding = () => {
    if (isTablet) return 'px-4 py-3'; // 平板端更大的内边距
    return densityMode === 'compact' ? 'px-2 py-1' : 'px-3 py-2';
  };

  const getHeaderHeight = () => {
    return isTablet ? 'min-h-[52px]' : 'min-h-[40px]';
  };

  return (
    <div className={cn(
      'bg-terminal-panel border border-border-primary overflow-hidden',
      className
    )}>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-terminal-elevated sticky top-0">
            <tr className={getHeaderHeight()}>
              {responsiveColumns.map((column) => (
                <th
                  key={String(column.key)}
                  className={cn(
                    'text-left text-text-secondary font-bold uppercase tracking-wide border-r border-border-secondary',
                    getCellPadding(),
                    isTablet ? 'text-sm' : 'text-xs',
                    column.align === 'center' && 'text-center',
                    column.align === 'right' && 'text-right'
                  )}
                  style={{ width: column.width }}
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, index) => (
              <tr
                key={index}
                onClick={() => onRowClick?.(row)}
                className={cn(
                  'border-b border-border-secondary transition-colors',
                  getRowHeight(),
                  onRowClick && 'cursor-pointer',
                  isTablet && onRowClick && 'touch-friendly hover:bg-terminal-elevated active:bg-terminal-elevated',
                  !isTablet && onRowClick && 'hover:bg-terminal-elevated',
                  selectedRow === row && 'bg-success/10 border-l-4 border-l-success'
                )}
              >
                {responsiveColumns.map((column) => {
                  const value = row[column.key];
                  const displayValue = column.format ? column.format(value) : String(value);

                  return (
                    <td
                      key={String(column.key)}
                      className={cn(
                        'border-r border-border-secondary text-text-primary',
                        getCellPadding(),
                        isTablet ? 'text-sm' : 'text-xs',
                        column.align === 'center' && 'text-center',
                        column.align === 'right' && 'text-right'
                      )}
                    >
                      {displayValue}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default TabletOptimizedTable;