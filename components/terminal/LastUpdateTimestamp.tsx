"use client";

import React, { useState, useEffect } from "react";

interface LastUpdateTimestampProps {
  className?: string;
  label?: string;
}

export const LastUpdateTimestamp: React.FC<LastUpdateTimestampProps> = ({ 
  className,
  label = "最后更新" 
}) => {
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  useEffect(() => {
    const timer = setInterval(() => {
      setLastUpdate(new Date());
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatTimestamp = (date: Date) => {
    return date.toISOString().slice(0, 19).replace('T', ' ') + " UTC";
  };

  const getTimeAgo = (date: Date) => {
    const now = new Date();
    const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000);
    
    if (diffInSeconds < 60) {
      return `${diffInSeconds}秒前`;
    } else if (diffInSeconds < 3600) {
      const minutes = Math.floor(diffInSeconds / 60);
      return `${minutes}分钟前`;
    } else {
      const hours = Math.floor(diffInSeconds / 3600);
      return `${hours}小时前`;
    }
  };

  return (
    <div className={`text-text-muted ${className}`}>
      <span title={getTimeAgo(lastUpdate)}>
        {label}: {formatTimestamp(lastUpdate)}
      </span>
    </div>
  );
};

export default LastUpdateTimestamp;