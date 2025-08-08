"use client";

/**
 * DataTable - 专业数据表格组件 (使用 TanStack Table)
 * 支持 TanStack Table 集成，提供专业终端体验
 */

import React from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  flexRender,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
import { cn } from "@/lib/utils";

interface DataTableProps<TData> {
  data: TData[];
  columns: ColumnDef<TData>[];
  className?: string;
  onRowClick?: (row: TData) => void;
  selectedRow?: TData;
  loading?: boolean;
  density?: "compact" | "normal" | "comfortable";
}

export function DataTable<TData>({
  data,
  columns,
  className,
  onRowClick,
  selectedRow,
  loading = false,
  density = "normal",
}: DataTableProps<TData>) {
  const [sorting, setSorting] = React.useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = React.useState("");

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    state: {
      sorting,
      globalFilter,
    },
  });

  const getDensityClasses = () => {
    switch (density) {
      case "compact":
        return "text-[10px] leading-tight";
      case "comfortable": 
        return "text-sm leading-relaxed";
      default:
        return "text-xs leading-normal";
    }
  };

  if (loading) {
    return (
      <div className={cn(
        "bg-terminal-panel border border-border-primary font-mono overflow-auto h-full",
        "flex items-center justify-center",
        className
      )}>
        <div className="text-text-muted animate-pulse">数据加载中...</div>
      </div>
    );
  }

  return (
    <div className={cn(
      "bg-terminal-panel border border-border-primary",
      "font-mono overflow-auto h-full",
      getDensityClasses(),
      className
    )}>
      <table className="w-full">
        <thead className="bg-terminal-elevated sticky top-0">
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <th
                  key={header.id}
                  className={cn(
                    "px-3 py-2 text-left font-bold text-text-secondary uppercase tracking-wide",
                    "border-r border-border-secondary",
                    header.column.getCanSort() && "cursor-pointer hover:bg-terminal-panel select-none",
                    density === "compact" && "px-2 py-1",
                    density === "comfortable" && "px-4 py-3"
                  )}
                  onClick={header.column.getToggleSortingHandler()}
                >
                  <div className="flex items-center justify-between">
                    {header.isPlaceholder ? null : (
                      <span>
                        {flexRender(
                          header.column.columnDef.header,
                          header.getContext()
                        )}
                      </span>
                    )}
                    {header.column.getCanSort() && (
                      <span className="ml-2 text-text-accent">
                        {{
                          asc: "↑",
                          desc: "↓",
                        }[header.column.getIsSorted() as string] ?? null}
                      </span>
                    )}
                  </div>
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows?.length ? (
            table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                onClick={() => onRowClick?.(row.original)}
                className={cn(
                  "border-b border-border-secondary",
                  "hover:bg-terminal-elevated transition-colors cursor-pointer",
                  selectedRow === row.original && 
                    "bg-success/10 border-l-4 border-l-success"
                )}
              >
                {row.getVisibleCells().map((cell) => (
                  <td
                    key={cell.id}
                    className={cn(
                      "px-3 py-2 border-r border-border-secondary",
                      density === "compact" && "px-2 py-1",
                      density === "comfortable" && "px-4 py-3"
                    )}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))
          ) : (
            <tr>
              <td
                colSpan={columns.length}
                className="h-24 text-center text-text-muted"
              >
                暂无数据
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export default DataTable;