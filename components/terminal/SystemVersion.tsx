"use client";

import React from "react";

interface SystemVersionProps {
  className?: string;
}

export const SystemVersion: React.FC<SystemVersionProps> = ({ className }) => {
  // 从package.json获取版本信息
  const version = process.env.npm_package_version || "2.1.0";
  const buildDate = process.env.BUILD_DATE || new Date().toISOString().slice(0, 10);
  const buildHash = process.env.BUILD_HASH || "dev";

  return (
    <div className={`flex gap-4 text-text-muted ${className}`}>
      <span>v{version}</span>
      <span>构建: {buildDate}</span>
      <span className="text-xs">#{buildHash.slice(0, 8)}</span>
    </div>
  );
};

export default SystemVersion;