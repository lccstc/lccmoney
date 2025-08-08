"use client";

/**
 * MetricCard - 专业终端指标卡片组件
 * 用于显示关键性能指标和数据
 */

import React from "react";
import { cn } from "@/lib/utils";

interface MetricCardProps {
  title: string;
  value: string | number;
  change?: number;
  changeLabel?: string;
  status?: "positive" | "negative" | "neutral" | "warning";
  icon?: React.ReactNode;
  description?: string;
  loading?: boolean;
  className?: string;
  size?: "sm" | "md" | "lg";
  variant?: "default" | "outline" | "solid";
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  change,
  changeLabel,
  status = "neutral",
  icon,
  description,
  loading = false,
  className,
  size = "md",
  variant = "default",
}) => {
  const getStatusColor = () => {
    switch (status) {
      case "positive":
        return "text-success";
      case "negative":
        return "text-danger";
      case "warning":
        return "text-warning";
      default:
        return "text-text-accent";
    }
  };

  const getChangeColor = () => {
    if (change === undefined || change === null) return "text-text-muted";
    if (change > 0) return "text-success";
    if (change < 0) return "text-danger";
    return "text-text-muted";
  };

  const getSizeClasses = () => {
    switch (size) {
      case "sm":
        return "p-3 gap-2";
      case "lg":
        return "p-6 gap-4";
      default:
        return "p-4 gap-3";
    }
  };

  const getVariantClasses = () => {
    switch (variant) {
      case "outline":
        return "bg-transparent border-2 border-border-accent";
      case "solid":
        return "bg-terminal-elevated border border-border-primary";
      default:
        return "bg-terminal-panel border border-border-primary";
    }
  };

  const formatValue = (val: string | number) => {
    if (typeof val === "number") {
      return val.toLocaleString();
    }
    return val;
  };

  const formatChange = (changeVal: number) => {
    const sign = changeVal >= 0 ? "+" : "";
    return `${sign}${changeVal.toFixed(2)}%`;
  };

  if (loading) {
    return (
      <div className={cn(
        "font-mono rounded-sm flex flex-col",
        getSizeClasses(),
        getVariantClasses(),
        className
      )}>
        <div className="animate-pulse" data-testid="loading-skeleton">
          <div className="h-4 bg-terminal-dark rounded mb-2"></div>
          <div className="h-6 bg-terminal-dark rounded mb-2"></div>
          <div className="h-3 bg-terminal-dark rounded w-1/2"></div>
        </div>
      </div>
    );
  }

  return (
    <div className={cn(
      "font-mono rounded-sm flex flex-col transition-colors",
      "hover:bg-terminal-elevated cursor-pointer",
      getSizeClasses(),
      getVariantClasses(),
      className
    )}>
      {/* 标题行 */}
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold text-text-secondary uppercase tracking-wide truncate">
          {title}
        </h3>
        {icon && (
          <div className={cn("flex-shrink-0", getStatusColor())}>
            {icon}
          </div>
        )}
      </div>

      {/* 主要数值 */}
      <div className="flex items-end justify-between">
        <div className={cn(
          "font-bold truncate",
          getStatusColor(),
          size === "sm" ? "text-lg" : size === "lg" ? "text-3xl" : "text-2xl"
        )}>
          {formatValue(value)}
        </div>
        
        {/* 变化指标 */}
        {change !== undefined && (
          <div className="flex flex-col items-end text-right">
            <span className={cn(
              "text-xs font-mono",
              getChangeColor()
            )}>
              {formatChange(change)}
            </span>
            {changeLabel && (
              <span className="text-[10px] text-text-muted">
                {changeLabel}
              </span>
            )}
          </div>
        )}
      </div>

      {/* 描述信息 */}
      {description && (
        <div className="text-[10px] text-text-muted mt-2 line-clamp-2">
          {description}
        </div>
      )}
    </div>
  );
};

export default MetricCard;